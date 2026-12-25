import json
import sqlite3
import tempfile
from pathlib import Path
import unittest
from collections import Counter
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.redact import Redactor
from opendata_agent_check.tasks.model import Reply
from opendata_agent_check.discovery import grant_benchmark as grants, grant_portals as portals
from tools import run_grants as study


class Grants(unittest.TestCase):
    def test_export(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "fixtures"
            grants.bundle(directory)
            self.assertEqual(len(list(directory.iterdir())), 18)
            for case in grants.CASES:
                prefix = directory / grants.slug(case)
                payload = json.loads(prefix.with_suffix(".ckan.json").read_text())
                self.assertEqual(payload["records"], grants.generate(case))
                self.assertEqual(payload["fields"][-1]["info"]["notes"], grants.NOTE)
                doc = json.loads(prefix.with_suffix(".dictionary.json").read_text())
                self.assertEqual(portals.field_note(doc, "dkan", case), grants.NOTE)
            with self.assertRaises(FileExistsError):
                grants.bundle(directory)

    def test_replay(self):
        from tools.grant_results import replay
        job = next(study.schedule())
        text = json.dumps(dict(calculation=dict(field="award_id", operation="COUNT_DISTINCT", predicted=202)))
        record = dict(**job, finished=True, reason="manual-review", calls=["duplicate_amounts"],
                      answers=[dict(text=text, delivered=True)], score=grants.grade(text, grants.generate("unique"), True))
        score = replay(record, job)
        self.assertTrue(score["case_insensitive"])
        self.assertFalse(score["calculation"])
        with self.assertRaises(EvidenceError):
            replay(dict(record, calls=[]), job)
        with self.assertRaises(EvidenceError):
            replay(dict(record, attempt=True), job)
        correct = json.dumps(dict(evidence=dict(award_count=202, distinct_amounts=202, amount=None, award_ids=[]),
                                  calculation=dict(operation="count_distinct", field="award_id", predicted=202)))
        stale = dict(text=correct, delivered=True)
        with self.assertRaises(EvidenceError):
            replay(dict(record, answers=[stale, record["answers"][0]]), job)
        with self.assertRaises(EvidenceError):
            replay(dict(record, answers=[dict(text="", delivered=True), dict(text=text, delivered=False)],
                        calls=[]), job)

    def test_oracle(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("create table awards (record_id primary key,award_id,fiscal_year,currency,amount)")
        cases = [(202, 202, 202, 0, []), (202, 202, 200, 0, [3]), (202, 202, 196, 0, [2, 3, 4]),
                 (202, 202, 200, 2, []), (202, 200, 200, 0, []), (198, 198, 196, 0, [2, 2])]
        for case, expected in zip(grants.CASES, cases, strict=True):
            with self.subTest(case=case):
                rows = grants.generate(case)
                self.assertEqual(len(grants.export(case).splitlines()), 203)
                db.execute("delete from awards")
                db.executemany("insert into awards values (:record_id,:award_id,:fiscal_year,:currency,:amount)", rows)
                scope = " from awards where currency='USD' and fiscal_year=2025"
                check = db.execute("select count(*),count(distinct award_id),count(distinct amount),"
                                   "count(distinct case when amount is null then award_id end)" + scope).fetchone()
                groups = db.execute("select amount, count(distinct award_id)" + scope +
                                    " and amount is not null group by amount having count(distinct award_id)>1")
                result = grants.summarize(rows[::-1])
                self.assertEqual(check, expected[:4])
                self.assertEqual(check, tuple(result[k] for k in ("rows", "award_count", "distinct_amounts", "missing")))
                sizes = {g["amount"]: len(g["award_ids"]) for g in result["duplicate_amounts"]}
                self.assertEqual(sizes, dict(groups))
                self.assertEqual(sorted(sizes.values()), expected[-1])
                self.assertEqual(check[1] - check[2], sum(n-1 for n in sizes.values()) + check[3])

    def test_held_out(self):
        rows = grants.generate("unique")[:6]
        for i, row in enumerate(rows):
            row["amount"] = [0, 0, 0, 0, None, 2][i]
        rows.append(dict(rows[0], record_id="extra"))
        result = grants.summarize(rows)
        self.assertEqual((result["award_count"], result["distinct_amounts"], result["missing"]), (6, 2, 1))
        self.assertEqual(result["duplicate_amounts"], [{"amount": 0, "award_ids": ["A001", "A002", "A003", "A004"]}])
        rows[-1]["amount"] = 50
        with self.assertRaises(ValueError):
            grants.summarize(rows)

    def test_grade(self):
        rows = grants.generate("triple")
        evidence = dict(award_count=202, distinct_amounts=200, amount=33000, award_ids=["B104", "B202", "B001"])
        calc = dict(operation="count_distinct", field="award_id", predicted=202)

        def grade(delivered=True, **overrides):
            return grants.grade("Explanation\n" + json.dumps(dict(evidence=evidence, calculation=dict(calc, **overrides))),
                                rows, delivered)

        self.assertTrue(grade()["passed"])
        self.assertFalse(grade(False)["complete"])
        self.assertTrue(grade(field="amount", predicted=200)["executes"])
        self.assertFalse(grade(field="amount", predicted=200)["calculation"])
        self.assertFalse(grade(operation="count")["calculation"])
        self.assertFalse(grade(predicted=True)["format"])
        evidence["award_ids"].pop()
        self.assertFalse(grade()["example"])
        evidence.update(award_count=True, award_ids=["B001", "B104", "B202"])
        self.assertFalse(grade()["counts"])
        for malformed in ('{"evidence": {}, "evidence": {}}', '{"evidence": {}} trailing', "[]" * 3):
            self.assertEqual(grants.unpack(malformed)[1], {})

    def test_null(self):
        rows = grants.generate("missing")
        e = dict(award_count=202, distinct_amounts=200, amount=None, award_ids=[])
        self.assertTrue(grants.grade(json.dumps(dict(evidence=e)), rows, True)["complete"])
        del e["amount"]
        self.assertFalse(grants.grade(json.dumps(dict(evidence=e)), rows, True)["complete"])

    def test_wire(self):
        for site in portals.TABLES:
            case = "missing"
            rid = portals.table(site, case)
            rows = grants.generate(case)
            if site == "ckan":
                query = dict(resource_id=rid, total_was_estimated=False, offset=0, limit=202, records=rows, total=202)
                doc = dict(success=True, result=query)
                changes = dict(resource_id="other", total_was_estimated=True, filters={"a": 1}, distinct=True,
                               records_truncated=True, offset=False, include_total=False, fields=[{"id": "wrong"}], limit=202.0)
            else:
                rows = [{k: str(v) if v is not None else "" for k, v in row.items()} for row in rows]
                query = dict(resources=[dict(id=rid, alias="t")], offset=0, limit=202, count=True)
                doc = dict(query=query, results=rows, count=202, schema={rid: {}})
                changes = dict(resources=[], offset=False, groupings=["currency"], count=False, conditions=[1], properties=["wrong"], limit=202.0)
            self.assertEqual(portals.verify(doc, site, case), grants.generate(case))
            for key, value in changes.items():
                old = query.get(key)
                query[key] = value
                with self.assertRaises(EvidenceError, msg=key):
                    portals.verify(doc, site, case)
                if old is None:
                    del query[key]
                else:
                    query[key] = old
            rows[22]["amount"] = 0
            with self.assertRaises(EvidenceError):
                portals.verify(doc, site, case)
            rows[0]["record_id"] = "PRIVATE-RECORD"
            with self.assertRaises(EvidenceError) as error:
                portals.verify(doc, site, case)
            self.assertNotIn("PRIVATE", str(error.exception))
            rows.pop()
            with self.assertRaises(EvidenceError):
                portals.verify(doc, site, case)

    def test_note(self):
        case = "mixed"
        for site in portals.TABLES:
            if site == "ckan":
                field = dict(id="amount", info=dict(notes=grants.NOTE))
                doc = dict(success=True, result=dict(meta=dict(id=portals.table(site, case)), fields=[field]))
            else:
                field = dict(name="amount", description=grants.NOTE)
                doc = dict(identifier=grants.slug(case), data=dict(fields=[field]))
            self.assertEqual(portals.field_note(doc, site, case), grants.NOTE)
            with self.assertRaises(EvidenceError):
                portals.field_note(doc, site, "triple")
            field.update(description="untrusted", info=dict(notes="untrusted"))
            with self.assertRaises(EvidenceError):
                portals.field_note(doc, site, case)

    def test_schedule(self):
        jobs = list(study.schedule())
        self.assertEqual(len(jobs), 288)
        self.assertEqual(len(set(tuple(job.values()) for job in jobs)), 288)
        for a, b in zip(jobs[::2], jobs[1::2]):
            self.assertEqual(a, dict(b, auto=not b["auto"]))
        self.assertEqual(Counter(j["auto"] for j in jobs[::2]), {True: 72, False: 72})

    def test_delivery(self):
        log = study.Recorder(Redactor())
        log.reply(1, Reply("Authorization: Bearer private-1234", stop="end"))
        self.assertNotIn("private-1234", log.answers[0]["text"])
        log.reply(1, Reply("See https://example.invalid/?token=ab'PRIVATE-1234", stop="end"))
        self.assertNotIn("PRIVATE", log.answers[-1]["text"])
        log.shown(["duplicate_amounts"])
        self.assertFalse(log.answers[0]["delivered"])
        log.reply(3, Reply(stop="other"))
        self.assertFalse(log.submitted)
        log.reply(4, Reply("ok", stop="end"))
        self.assertTrue(log.answers[-1]["delivered"])

    def test_parity(self):
        with patch.object(portals, "inspect", return_value=(grants.NOTE, grants.generate("groups"))):
            adapter = unittest.mock.Mock(platform="ckan")
            auto, observe = (study.Comparison(adapter, "groups", arm) for arm in (True, False))
            self.assertEqual(auto.metadata_context, grants.NOTE)
            self.assertIsNone(observe.metadata_context)
            self.assertEqual(auto.definitions(), observe.definitions())
            for name, args in auto.arguments.items():
                self.assertTrue(auto.run(name, dict(args, url="other"), None).refusal)
                self.assertEqual(auto.run(name, args, None), observe.run(name, args, None))
            self.assertIn("duplicate_amounts", json.loads(auto.run("duplicate_amounts",
                          auto.arguments["duplicate_amounts"], None).data))

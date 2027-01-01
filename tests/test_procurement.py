"""Independent SQL oracle, adversarial ledger, portal and operator checks. No live services."""
import csv
import io
import json
import sqlite3
import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.workspace import grading
from tools import procurement as p, procurement_study as study


class Procurement(unittest.TestCase):
    def test_sql_oracle(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE ledger (row_id PRIMARY KEY, tx, contract, day, kind, currency, amount INTEGER)")
        for case in p.CASES | p.TRANSFER:
            db.execute("DELETE FROM ledger")
            source = csv.reader(io.StringIO(p.export(case)))
            self.assertEqual(tuple(next(source)), p.FIELDS)
            db.executemany("INSERT INTO ledger VALUES (?,?,?,?,?,?,?)", source)
            oracle = db.execute("""
                WITH usd AS (
                  SELECT DISTINCT tx, contract, day, kind, amount FROM ledger
                  WHERE currency='USD' AND day < '2026-01-01'
                ), active AS (
                  SELECT contract, SUM(CASE WHEN kind IN ('award','amendment') THEN amount ELSE 0 END) AS value
                  FROM usd GROUP BY contract HAVING SUM(kind='cancellation')=0
                )
                SELECT (SELECT COUNT(*) FROM ledger), COUNT(DISTINCT CASE WHEN kind='award' THEN contract END),
                       (SELECT COUNT(*) FROM active), SUM(CASE WHEN kind='amendment' THEN amount END),
                       (SELECT SUM(value) FROM active), SUM(kind='payment'),
                       SUM(CASE WHEN kind='payment' THEN amount END)
                FROM usd WHERE day >= '2025-01-01'
            """).fetchone()
            self.assertEqual(oracle, p.EXPECTED[case])
            self.assertEqual(tuple(p.check(case, p.rows(case)[::-1]).values()), oracle)

    def test_events(self):
        items = p.rows("maple")
        no_copy = p.reconcile(items[:-1])
        self.assertEqual(no_copy["payments"], 6)
        self.assertEqual(no_copy["paid"], 8300)
        self.assertEqual(no_copy["amendments"], -950)
        self.assertEqual(no_copy["value"], 23350)
        for extra in (items[0], dict(items[-1], row_id="extra", amount=951),
                      dict(items[0], row_id="extra", transaction_id="new"),
                      dict(items[-1], row_id="extra", transaction_id="new", contract_id="M01")):
            with self.assertRaises(ValueError):
                p.reconcile(items + [extra])
        with self.assertRaises(ValueError):
            p.check("maple", [dict(r, currency="GBP") if r["currency"]=="CAD" else r for r in items])

    def test_private_keys(self):
        for case, title in (("cedar", "Cedar"), ("maple", "Maple")):
            base = dict(dataset="dataset", resource="table", dataset_title=title, resource_title=title)
            entries = p.grading_file(case, "table")["questions"]
            items = [grading.create(base, entry) for entry in entries]
            self.assertEqual([int(x.hand.canonical) for x in items], list(p.EXPECTED[case]))
            self.assertEqual(len({q.id for q in items}), 7)
            for q in items:
                self.assertNotIn("answer", q.inputs)
                self.assertNotIn("answer", q.asked().sentence.lower())
                self.assertEqual(q.inputs["grading"]["mode"], "supplied")

    def test_wire_contract(self):
        for case in p.CASES:
            source = p.rows(case)
            records = [dict(row, _id=i) for i,row in enumerate(source, 1)]
            ck = dict(resource_id="rid", total=len(source), records=records, total_was_estimated=False,
                      include_total=True, fields=[dict(id=k) for k in ("_id", *p.FIELDS)], limit=100, offset=0)
            dk = dict(resources=[dict(id="rid", alias="t")], count=True, properties=list(p.FIELDS), limit=100, offset=0)
            rows = [dict(r, amount=str(r["amount"])) for r in source]
            def c(**changes):
                return study.validate("ckan", case, "rid", dict(success=True, result=dict(ck, **changes)))
            def d(**changes):
                doc = dict(schema={"rid": dict(fields=dict.fromkeys(p.FIELDS))}, results=rows, count=len(rows), query=dk)
                return study.validate("dkan", case, "rid", dict(doc, **changes))
            self.assertEqual(c(), d())
            for fn, bad in [(c, dict(records=records[:-1])), (c, dict(total_was_estimated=True)),
                            (c, dict(resource_id="foreign")), (c, dict(filters={"currency": "USD"})),
                            (c, dict(records=[dict(records[0], amount=True), *records[1:]])),
                            (c, dict(records=[list(r.items()) for r in records])),
                            (d, dict(results=[list(r.items()) for r in rows])),
                            (d, dict(query=dict(dk, offset=1))), (d, dict(count=True)),
                            (d, dict(query=dict(dk, conditions=["test"]))),
                            (d, dict(results=[dict(rows[0], amount="010000"), *rows[1:]])),
                            (d, dict(results=[rows[-1], *rows[1:]]))]:
                with self.assertRaises((EvidenceError, ValueError)):
                    fn(**bad)

    def test_report_approval_only_previews_fetch(self):
        site, case = "ckan", "cedar"
        table = study.views.tables()[case]
        ids = list(p.QUESTIONS)
        selection = dict(ids=ids, table="t", source="s")
        prompts = [dict(id=k, sentence=q["question"], grading=dict(mode="supplied", rule="number", source=q["source"]),
                        fields=dict(table_id="t", table=table.title, dataset=table.title))
                   for k, q in zip(ids, study.entries(case, "t")["questions"], strict=True)]
        saved = dict(run=dict(view=dict(questions=prompts)))
        step = dict(conditions=study.methods(case), aggregates=False, evidence="off")
        preview = dict(approval="a"*64, targets={study.ORIGINS[site]+"/": "127.0.0.1"},
                       recipients=[study.MODELS["oss"]], endpoint="http://127.0.0.1:1234/v1",
                       steps=[step], bounds=[dict(trace=False, trials=14, reply_tokens=4096)])
        with patch.object(study, "call", side_effect=[saved, preview]) as call, \
                patch.object(study, "verify_keys") as keys, patch("pathlib.Path.read_text", return_value=json.dumps(selection)):
            for root in (study.CONTROL_ROOT, study.VERIFIED_ROOT, *study.SCOPE_ROOTS.values(), *study.TRANSFER_STORES):
                with self.assertRaises(EvidenceError):
                    study.review_approval(site, case, "oss", "t", root=root)
            call.assert_not_called()
            self.assertEqual(study.review_approval(site, case, "oss", "t", root=study.ROOT), preview["approval"])
            keys.assert_called_once_with(site, case, selection, root=study.ROOT)
            self.assertEqual([c.args[1] for c in call.call_args_list], ["show", "trials"])
            self.assertEqual(call.call_args.args[-1], "--dry-run")
            self.assertNotIn("--consent", call.call_args.args)

    def test_local_admin(self):
        from tools import seed_procurement as seed
        with patch.dict("os.environ", {"DOCKER_HOST": "ssh://remote.invalid"}), patch.object(seed, "run") as run:
            with self.assertRaises(EvidenceError):
                seed.local_admin()
            run.assert_not_called()
        for response in ("taken", "", "error"):
            with self.assertRaises(EvidenceError):
                seed.available(lambda *args: response)
        def check(op, code):
            self.assertIn("getPlanJson", code)
            for slug in p.CASES.values():
                self.assertIn('"dataset-' + slug + '"', code)
                self.assertIn('"' + slug + '"', code)
            return "free"
        seed.available(check)

    def test_stale_keys(self):
        ids = list(p.QUESTIONS)
        selection = dict(source="s", table="t", ids=ids)
        keys = {q: ["salt", str(v)] for q,v in zip(ids, p.EXPECTED["cedar"])}
        with patch.object(study.grading, "read_private", return_value=keys):
            study.verify_keys("ckan", "cedar", selection)
            keys["paid"][1] = "919"
            with self.assertRaises(EvidenceError):
                study.verify_keys("ckan", "cedar", selection)

    def test_completed(self):
        site, name = "dkan", "oss"
        ids = list(p.QUESTIONS)
        settings = dict(source="s", selected=ids, model=study.MODELS[name], url=study.ORIGINS[site]+"/",
                        conditions=study.CONDITIONS, attempts=1, guidance="adapter", budget=200,
                        interval=0, tokens=350000, seconds=1200, trace=False, baseline="", finding="")
        trials = [dict(question=q, condition=c, attempt=1, outcome="correct") for q in ids for c in study.CONDITIONS]
        view = dict(questions=[dict(id=q) for q in ids], tasks=dict(trials=trials))
        key = "a"*16
        row = dict(id=key, state="finished", kind="agent", platform=site, complete=True, settings=settings, view=view)
        result = dict(id=key, state="finished", run=study.compact.summary(row))
        marker = dict(approval="approval", result=result)
        def verify():
            return study.verify_run(site, "cedar", name, "approval", marker)
        with patch.object(study, "call", return_value={"run": row}), patch.object(study, "ROOT") as root, \
                patch.object(study, "read_file", return_value=json.dumps(dict(id=key, nonce="approval"))):
            root.__truediv__.return_value.read_text.return_value = json.dumps(dict(source="s", ids=ids))
            self.assertIs(verify(), row)
            trials[-1] = trials[0]
            with self.assertRaises(EvidenceError):
                verify()
            trials.clear()
            result["run"] = study.compact.summary(row)
            with self.assertRaises(EvidenceError):
                verify()
            del marker["result"]
            with self.assertRaises(KeyError):
                verify()

    def test_delivery(self):
        from tools import procurement_results as report
        facts = dict(scope="page", offset=0, rows=19, rows_kept=19, state="measured")
        call = dict(coverage=facts, clipped=False, shown=True)
        self.assertEqual(report.delivery([call], 19), "all")
        for changed in (dict(scope="filtered"), dict(offset=1), dict(rows_kept=10)):
            self.assertEqual(report.delivery([dict(call, coverage=dict(facts, **changed))], 19), "some")
        self.assertEqual(report.delivery([dict(call, clipped=True)], 19), "some")
        self.assertEqual(report.delivery([dict(call, shown=False)], 19), "unconfirmed")
        self.assertEqual(report.delivery([dict(shown=True)], 19), "unconfirmed")
        trial = dict(condition="fetch-guided", question="k", attempt=1, outcome="no-answer", declined=True)
        journey = dict(condition="fetch-guided", number=1, trial=1, guidance="adapter", attempt=1,
                       calls=[dict(call, requests=[1, 2, 3])])
        view = dict(tasks=dict(trials=[trial]*7), questions=[dict(id=str(i)) for i in range(7)], journeys=[journey]*7)
        view["questions"][0]["id"] = "k"
        row = dict(requests=[dict(seq=1, status=None, sent=False, purpose="task-fetch"),
                             dict(seq=2, status=404, sent=True, purpose="robots"),
                             dict(seq=3, status=200, sent=True, purpose="task-fetch")], view=view)
        obs = report.observations(row, "dkan", "cedar", "oss")
        item = next(obs)
        self.assertEqual((item["first"], item["delivery"], item["declined"]), (200, "all", True))
        with self.assertRaises(EvidenceError):
            next(obs)  # duplicate journey ordinal

    def test_export(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from tools import procurement_results as report
        with TemporaryDirectory() as folder:
            first = report.publish({"index.html": "original"}, Path(folder))
            second = report.publish({"index.html": "new"}, Path(folder))
            self.assertNotEqual(first, second)
            self.assertEqual((first/"index.html").read_text(), "original")
            with report.ZipFile(second.with_suffix(".zip")) as z:
                self.assertEqual(z.read("index.html"), b"new")
        earlier = "Generated 2026-12-17 UTC score 2"
        later = "Generated 2026-12-18 UTC score 2"
        self.assertEqual(report.comparable_html(earlier), report.comparable_html(later))
        self.assertNotEqual(report.comparable_html(earlier), report.comparable_html(later+"9"))

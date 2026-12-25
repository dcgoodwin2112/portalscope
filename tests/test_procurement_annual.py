"""Independent offline checks of the annual-amendment experiment."""
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError, ORIGINS
from tools import procurement as raw, procurement_views as views, procurement_rounds as design
from tools import procurement_annual_results as report, seed_procurement as seed, run_procurement as study


def matrix():
    rows = []
    for i, (site, model, ledger, n) in enumerate(product(ORIGINS, study.MODELS, raw.CASES, design.ROUNDS)):
        for key in raw.QUESTIONS:
            arms = ("raw",) if key == "rows" else design.ARMS if key == "amendments" else ("raw","view")
            for arm in arms:
                rows.append(dict(site=site, model=model, ledger=ledger, round=n, representation=arm,
                                 question=key, outcome="correct", run=f"{i:016x}", method="guided",
                                 delivery="all", model_timeout=False, output_limit=False))
    return rows


class Annual(unittest.TestCase):
    def test_projection(self):
        ledgers = views.annual_tables()
        self.assertEqual([r["signed_change"] for r in ledgers["cedar-annual"].records], [1200,-500,650,-300])
        self.assertEqual([r["signed_change"] for r in ledgers["maple-annual"].records], [-1300,400,150,-300,100])
        for ledger, signed in (("cedar",1050),("maple",-950)):
            observed = ledgers[ledger+"-annual"].records
            self.assertEqual(views.annual_rows(raw.rows(ledger)[::-1]), observed)
            self.assertEqual(sum(x["signed_change"] for x in observed), signed)
            self.assertNotIn("net_amendments_to_date", observed[0])
        records = raw.rows("maple")
        copy = dict(records[10], row_id="added")
        self.assertEqual(views.annual_rows(records+[copy]), views.annual_rows(records))
        with self.assertRaises(ValueError):
            views.annual_rows(records+[dict(copy,amount=919)])
        for day in ("2025-01-01","2025-12-31"):
            extra = dict(copy, contract_id="M08", transaction_id="CAD1", currency="CAD", event_date=day)
            self.assertEqual(views.annual_rows(records+[extra])[0]["currency"], "CAD")

    def test_collision(self):
        def check(op, code):
            self.assertIn(seed.ANNUAL, code)
            self.assertNotIn(seed.VIEWS, code)
            for slug in views.ANNUAL_SLUGS.values():
                self.assertIn('"'+slug+'"', code)
                self.assertIn('"dataset-'+slug+'"', code)
            return "taken"
        with self.assertRaises(EvidenceError):
            seed.available(check, views="annual")
        with patch.object(seed,"run",return_value="CREATED-PROCUREMENT-OK") as admin:
            seed.ckan("annual")
            payload = admin.call_args.kwargs["text"]
            self.assertIn("signed_change", payload)
            self.assertNotIn("net_amendments_to_date", payload)

    def test_design(self):
        inventory = raw.CASES | views.SLUGS | views.ANNUAL_SLUGS
        mapping = study.bindings(inventory)
        self.assertEqual(len(mapping), 6)
        for ledger in raw.CASES:
            position = {a: set() for a in design.ARMS}
            for n in design.ROUNDS:
                case = f"{ledger}-round-{n}"
                self.assertEqual(study.methods(case), ["fetch-guided"])
                table_ids = mapping[case]
                entries = study.entries(case, table_ids)["questions"]
                self.assertEqual(len(entries),14)
                self.assertEqual(len({(e["table"],e["question"]) for e in entries}),14)
                labels = study.questions(case)
                self.assertEqual(labels[0], "raw-rows")
                for i, label in enumerate(k for k in labels if k.endswith("-amendments")):
                    position[label.split("-")[0]].add(i)
                for label, item in zip(labels,entries,strict=True):
                    arm,q = label.split("-")
                    self.assertEqual(item["question"],raw.QUESTIONS[q])
                    self.assertEqual(item["answer"],str(raw.EXPECTED[ledger][list(raw.QUESTIONS).index(q)]))
                    suffix = "" if arm=="raw" else "-annual" if arm=="annual" else (
                        "-payments" if q in ("payments","paid") else "-contracts")
                    self.assertEqual(item["table"],inventory[ledger+suffix])
            self.assertTrue(all(v == {0,1,2} for v in position.values()))

    def test_resume(self):
        records = raw.CASES | views.SLUGS | views.ANNUAL_SLUGS
        with TemporaryDirectory() as tmp, patch.object(study, "ANNUAL_ROOT", Path(tmp)), \
                patch.object(study, "plan", return_value=([], "a"*64)), patch.object(study, "call") as launch, \
                patch.object(study, "inspect", side_effect=[records, EvidenceError(), records, records]):
            with self.assertRaises(EvidenceError):
                study.run("dkan","cedar-round-1","gemma",records)
            with self.assertRaises(RuntimeError):
                study.run("dkan","cedar-round-1","gemma",records)
            self.assertEqual(launch.call_count,1)
        with TemporaryDirectory() as tmp, patch.object(study,"plan",return_value=([], "b"*64)), \
                patch.object(study,"verify_run",side_effect=EvidenceError()) as verify:
            root = Path(tmp)
            (root/"dkan-maple-round-3-oss.json").write_text("{}")
            with self.assertRaises(EvidenceError):
                study.preflight("dkan",records,root)
            verify.assert_called_once()
            (root/"dkan").mkdir()
            (root/"dkan"/("a"*16+".json")).write_text(json.dumps(dict(nonce="b"*32)))
            with self.assertRaises(RuntimeError):
                study.check_batch("dkan","cedar-round-1","gemma","b"*64,root)

            (root/"dkan-cedar-round-1.json").write_text(json.dumps(dict(source="s")))
            (root/"dkan"/("a"*16+".json")).write_text(json.dumps(dict(
                kind="agent", nonce="c"*32, settings=dict(source="s", model=study.MODELS["gemma"]))))
            with self.assertRaises(RuntimeError):
                study.check_batch("dkan","cedar-round-1","gemma","b"*64,root)

    def test_journeys(self):
        key = "q1"
        trial = dict(question=key, condition="fetch-guided", attempt=1)
        path = dict(number=1, trial=1, condition="fetch-guided", guidance="adapter", attempt=1, calls=[])
        view = dict(tasks=dict(trials=[trial]), journeys=[path])
        study.verify_journeys(view, [key])
        for paths in ([], [dict(path, number=2)], [dict(path, guidance=None)], [dict(path, trial=2)]):
            with self.assertRaises(EvidenceError):
                study.verify_journeys(dict(view, journeys=paths), [key])

    def test_matching(self):
        rows = matrix()
        tasks,controls = report.match(rows[::-1])
        self.assertEqual((len(rows),len(tasks),len(controls)),(336,144,24))
        self.assertEqual(report.index(rows).count("<a href="),12)
        for bad in (rows[:-1], rows+[rows[0]], [dict(rows[0],method="direct")]+rows[1:],
                    [dict(x,run="1"*16) for x in rows]):
            with self.assertRaises(EvidenceError):
                report.match(bad)

    def test_stability(self):
        rows = matrix()
        for item in rows:
            if item["question"] != "amendments" or item["ledger"] != "cedar":
                continue
            if item["round"] == 1 and item["representation"] == "view":
                item["outcome"] = "no-answer"
            if item["round"] == 2 and item["representation"] == "annual":
                item["outcome"] = "wrong"
            if item["round"] == 3 and item["representation"] == "raw":
                item["outcome"] = "other"
        tasks,_ = report.match(rows)
        annual = [p for p in tasks if p["question"]=="amendments"]
        self.assertEqual(report.changes(annual,"view","annual"),(4,4))
        self.assertEqual(report.score(annual,"annual"),"16/20")
        self.assertEqual(report.score(annual,"annual",all_attempts=True),"20/24")
        self.assertEqual(report.stability(annual,"annual"),(4,0,0,0,4))
        self.assertEqual(report.score(tasks,"annual"),"136/140")
        self.assertEqual(report.score(tasks,"raw"),"140/140")

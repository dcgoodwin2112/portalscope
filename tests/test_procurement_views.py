"""Offline acceptance for the local procurement view comparison."""
import csv
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.tasks.runner import order
from tools import procurement as raw
from tools import procurement_views as views
from tools import procurement_results as reports
from tools import procurement_view_results as results
from tools import run_procurement as study
from tools import seed_procurement as seed


class Views(unittest.TestCase):
    def test_snapshots(self):
        for ledger in raw.CASES:
            source = raw.rows(ledger)
            projected = views.project(source[::-1])
            self.assertEqual(projected, views.project(source))
            views.verify(ledger, source, projected)
            self.assertEqual(views.tables()[ledger].export(), raw.export(ledger))
            for name, rows in projected.items():
                table = views.tables(True)[ledger+"-"+name]
                exported = list(csv.DictReader(io.StringIO(table.export())))
                self.assertEqual(exported, [{k: str(v) for k,v in r.items()} for r in rows])
                self.assertTrue(any(r["currency"] != "USD" for r in rows))
            projected["contracts"][0]["original_award"] += 1
            with self.assertRaises(ValueError):
                views.verify(ledger, source, projected)
        maple = views.project(raw.rows("maple"))
        contracts = {r["contract_id"]: r for r in maple["contracts"]}
        self.assertEqual(len(contracts), 8)
        self.assertEqual(contracts["M02"]["net_amendments_2025"], 0)
        self.assertEqual(contracts["M02"]["net_amendments_to_date"], 500)
        self.assertEqual(contracts["M06"]["amended_value"], 5300)
        self.assertEqual(contracts["M07"]["status_at_year_end"], "cancelled")
        self.assertEqual(contracts["M04"]["amended_value"], 7900)
        self.assertEqual(contracts["M04"]["net_amendments_2025"], 400)
        payments = maple["payments"]
        self.assertEqual([(r["amount"], r["source_rows"]) for r in payments
                          if r["transaction_id"] == "P18"], [(950, 2)])
        self.assertEqual([r["transaction_id"] for r in payments if r["amount"] == 2600], ["P13", "P16"])
        self.assertEqual(len(payments), 7)
        cedar = views.project(raw.rows("cedar"))
        self.assertEqual(cedar["contracts"][1]["status_at_year_end"], "active")
        self.assertTrue(any(r["payment_date"] < "2025" for r in cedar["payments"]))

    def test_portals(self):
        for name, table in views.tables(True).items():
            records = table.records
            ck = dict(resource_id="t", include_total=True, total=len(records), total_was_estimated=False,
                      fields=[dict(id=k) for k in ("_id", *table.notes)], limit=100, offset=0,
                      records=[dict(r, _id=i) for i,r in enumerate(records, 1)])
            dk = dict(resources=[dict(id="t", alias="t")], count=True, properties=list(table.notes),
                      limit=100, offset=0)
            c = dict(result=ck, success=True)
            d = dict(query=dk, schema={"t":dict(fields=dict.fromkeys(table.notes))}, count=len(records),
                     results=[{k: str(v) for k,v in r.items()} for r in records])
            self.assertEqual(study.validate("dkan", name, "t", d), study.validate("ckan", name, "t", c))
            field = "source_rows" if "payments" in name else "net_amendments_2025"
            ck["records"][0][field] = True
            with self.assertRaises(EvidenceError):
                study.validate("ckan", name, "t", c)
            for bad in ["private-canary", "9"*5000, "-0", " 1", "2.0", "001"]:
                d["results"][0][field] = bad
                with self.assertRaises(EvidenceError) as e:
                    study.validate("dkan", name, "t", d)
                self.assertNotIn("canary", str(e.exception))
            d["results"][0][field] = "919"
            with self.assertRaises(EvidenceError):
                study.validate("dkan", name, "t", d)

    def test_preflight(self):
        def check(op, code):
            self.assertIn(seed.VIEWS, code)
            self.assertNotIn(seed.RAW, code)
            for slug in views.SLUGS.values():
                self.assertIn('"dataset-'+slug+'"', code)
                self.assertIn('"'+slug+'"', code)
            return "free"
        seed.available(check, views=True)
        with patch.object(seed, "run", return_value="CREATED-PROCUREMENT-OK") as run:
            seed.ckan(True)
            payload = run.call_args.kwargs["text"]
            for slug in views.SLUGS.values():
                self.assertIn(slug, payload)
            self.assertNotIn("package_update", payload)
        with TemporaryDirectory() as tmp, patch.object(study, "VIEW_ROOT", Path(tmp)), \
                patch.object(study, "inspect", return_value=raw.CASES | views.SLUGS):
            incomplete = dict(state="finished", platform="dkan", settings=dict(url=study.ORIGINS["dkan"]+"/"),
                              view=dict(questions=[]))
            with patch.object(study, "call", side_effect=[dict(id="sample"), dict(run=incomplete)]):
                with self.assertRaisesRegex(RuntimeError, "Missing benchmark tables"):
                    study.prepare("dkan", paired=True)
            self.assertFalse((Path(tmp)/"q-dkan.json").exists())

    def test_design(self):
        ids = raw.CASES | views.SLUGS
        binding = study.bindings(ids)
        def schedule(case):
            keys = study.questions(case)
            return {key: [method for _,i,method in order(len(keys), study.CONDITIONS, 1) if keys[i] == key]
                    for key in keys}
        for ledger in raw.CASES:
            case = ledger+"-views"
            earlier = schedule(ledger)
            del earlier["rows"]
            self.assertEqual(earlier, schedule(case))
            base = study.entries(ledger, binding[ledger])["questions"]
            basis = {q["question"]: q["answer"] for q in base[1:]}
            selected = study.entries(case, binding[case])["questions"]
            self.assertEqual({q["question"]: q["answer"] for q in selected}, basis)
            for key,q in zip(study.questions(case), selected, strict=True):
                self.assertEqual(q["question"], raw.QUESTIONS[key])
                kind = "payments" if key in ("payments", "paid") else "contracts"
                self.assertEqual(q["table"], ids[ledger+"-"+kind])
        with patch.object(study, "prepare", return_value=ids), patch.object(study, "run") as run, \
                patch.object(study, "plan") as plan, patch.object(study, "VIEW_ROOT"), patch("os.umask"), \
                patch("sys.stdout", io.StringIO()), patch("sys.argv", ["study", "--compare-views"]):
            study.main()
            self.assertEqual(plan.call_count, 16)
            run.assert_not_called()

    def test_pairs(self):
        rows = [dict(site=s, ledger=l, method=m, model=name, question=k, outcome="correct",
                     representation=arm, tokens=10, estimated=False, delivery="all", output_limit=False, model_timeout=False)
                for s in study.ORIGINS for l in raw.CASES for m in results.METHODS
                for name in study.MODELS for arm in ("raw","view") for k in raw.QUESTIONS
                if arm == "raw" or k != "rows"]
        rows[1]["outcome"] = "wrong"
        rows[-1]["outcome"] = "no-answer"
        pairs, controls = results.match(rows[::-1])
        self.assertEqual((len(rows),len(pairs),len(controls)), (208,96,16))
        self.assertEqual(results.summary(pairs), ("95/96","95/96",1,1))
        report = results.index(pairs,controls)
        self.assertEqual(report.count("<a href="), 8)
        self.assertIn("<td>Gain</td><td>Yes</td>", report)
        self.assertNotIn("<td>Loss</td>", report)  # only direct lost a pair
        rows[0]["outcome"] = "other"
        html = results.index(*results.match(rows))
        self.assertIn("Guided</th><td>8</td><td>7/7</td><td>1</td>", html)
        rows[1]["outcome"] = "other"
        ungraded, _ = results.match(rows)
        self.assertEqual(results.summary(ungraded), ("95/95","94/95",0,1))
        for bad in (rows[1:], rows[:-1], rows+[rows[2]], rows[:-1]+[dict(rows[-1], ledger="foreign")],
                    rows[1:]+[dict(rows[0], representation="view")]):
            with self.assertRaises(EvidenceError):
                results.match(bad)

    def test_relative_delivery(self):
        case = "maple-views"
        keys = study.questions(case)
        questions = [dict(id=k) for k in keys]
        trials, journeys = [], []
        for n,key in enumerate(keys, 1):
            size = 7 if key in ("payments","paid") else 8
            facts = dict(state="measured", scope="page", offset=0, rows=size, rows_kept=size)
            call = dict(shown=True, clipped=False, coverage=facts, requests=[])
            journeys.append(dict(trial=n, number=n, attempt=1, calls=[call], condition="fetch", guidance=None))
            trials.append(dict(question=key, attempt=1, condition="fetch", outcome="correct", declined=False))
        view = dict(questions=questions, journeys=journeys, tasks=dict(trials=trials))
        rows = list(reports.observations(dict(view=view, requests=[]), "dkan", case, "gemma"))
        self.assertEqual([r["question"] for r in rows], list(keys))
        self.assertEqual({r["ledger"] for r in rows}, {"maple"})
        self.assertEqual([r["delivery"] for r in rows], ["all"]*6)

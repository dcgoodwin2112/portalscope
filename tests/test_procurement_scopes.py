"""Scope guidance is independent of the right to run a calculation."""
from collections import Counter
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from opendata_agent_check import compare
from opendata_agent_check.workspace import procurement as p, experiments, reports
from opendata_agent_check.workspace.api import Actions
from tools import procurement_schedules as study
from .test_verified_procurement import archive


class Scope(unittest.TestCase):
    def test_archived_exports_require_the_matching_revision(self):
        import runpy
        from pathlib import Path
        for module in ("verified_procurement_results", "procurement_scope_results", "procurement_brief_results"):
            with self.subTest(module=module), patch.object(study.study, "call") as call, \
                    self.assertRaisesRegex(SystemExit, "v0.13.0 .*9f66f2ce"):
                runpy.run_path(str(Path(__file__).resolve().parents[1] / "tools" / (module + ".py")), run_name="__main__")
            call.assert_not_called()

    def test_design(self):
        rows = list(study.schedule())
        self.assertEqual(len(rows), 24)
        self.assertEqual(Counter(arm for _, _, pair in rows[::2] for arm in pair), dict.fromkeys(study.ARMS, 6))
        self.assertEqual(set(Counter(pair for _, _, pair in rows).values()), {4})
        for arm, root in study.ROOTS.items():
            self.assertEqual(study.study.treatment(root), (arm in ("original", "clear"), arm in ("guide", "clear")))
        self.assertEqual(len({(case, model, arm) for case, model, pair in rows for arm in pair}), 48)

    def test_rules(self):
        for kind, scopes in p.SCOPES.items():
            text = p.glossary(kind)
            self.assertEqual("transaction_id" in text, kind != "contracts")
            for scope in p.SCOPES["raw"]:
                self.assertEqual(scope in text, scope in scopes)
            if kind in ("contracts", "raw"):
                self.assertIn("first awarded in 2025", text)
                self.assertIn("including earlier awards", text)
                self.assertIn("amended values", text)

    def test_match(self):
        from .test_procurement_annual import matrix
        from tools import procurement_scope_results as report
        data = [dict(x, arm=arm, run=f'{int(x["run"],16)+i*100:016x}', calculations=[], requested=0)
                for i, arm in enumerate(study.ARMS) for x in matrix()]
        data[1]["outcome"] = "wrong"
        data[2]["outcome"] = "other"
        data[339]["outcome"] = "no-answer"
        data[677]["outcome"] = "wrong"
        data[677]["calculations"] = [dict(scope="awards_2025", shown=True, agrees=True, intended=False, scope_matches=False)]
        data[677]["question"], data[675]["question"] = data[675]["question"], data[677]["question"]
        tasks, controls = report.match(data[::-1])
        self.assertEqual((len(tasks), len(controls)), (312, 24))
        common = report.graded(tasks)
        self.assertEqual(len(common), 311)
        self.assertEqual(len(report.graded(tasks, ("original", "clear"))), 312)
        self.assertEqual(report.changes(common, "fetch", "guide"), (1, 1))
        self.assertEqual(report.award_confusion(common, "original"), 1)
        self.assertEqual(report.usage(common, "original")[-3:], (0, 1, 1))
        self.assertEqual(report.index(data).count("<a href="), 49)
        self.assertEqual(report.scope_choices(common, "original"), (96, 1, 0, 1, 1, 0))
        data[677]["calculations"].append(dict(scope="active_year_end", scope_matches=True, intended=True, shown=True))
        self.assertEqual(report.scope_choices(common, "original"), (96, 1, 0, 1, 1, 1))
        for bad in (data[:-1], data+[data[0]], [dict(data[0], arm="clear")]+data[1:],
                    [dict(x, run="0"*16) if x["run"] == f"{100:016x}" else x for x in data]):
            with self.assertRaises(p.EvidenceError):
                report.match(bad)

    def test_repeat(self):
        _, first, plain = archive(self)
        _, repeat, full = archive(self, guide=True)
        _, other, second = archive(self, guide=True, model="second-model")
        self.assertIn("procurement scope guidance", experiments.model_issues(first, other, plain, second))
        self.assertEqual(experiments.model_issues(repeat, other, full, second), [])
        self.assertIn("scope guidance changed", str(compare.compare(plain, full)["tasks"]["coverage"]))

    def test_guidance(self):
        from tools import verified_procurement_results as results
        for execute in (False, True):
            workspace, row, doc = archive(self, guide=True, execute=execute)
            lines = reports.agent_summary(Actions(workspace).read(row["id"])["run"])
            self.assertIn("Procurement scope guide v2", str(lines))
            self.assertEqual("Fetch only" in str(lines), not execute)
            self.assertNotIn("-950", str(lines))
            meta = dict(site="ckan", ledger="maple", question="amendments", representation="annual", round=1)
            journey = row["view"]["journeys"][0]
            trial = row["view"]["tasks"]["trials"][0]
            results.audit(meta, trial, journey, row)
            if not execute:
                with patch.dict(journey["calls"][0], requests=[1]), self.assertRaises(p.EvidenceError):
                    results.audit(meta, trial, journey, row)
            for bad in (dict(scope_guide="bad"), dict(aggregate_tools="grants-v1")):
                broken = deepcopy(doc)
                broken["tasks"].update(bad)
                with self.assertRaises(compare.CompareError):
                    compare.parse(json.dumps(broken).encode())
            del row["settings"]["scope_guide"]
            experiments.restore(workspace, row)
            self.assertEqual(row["state"], "failed")

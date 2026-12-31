"""Two glossary wordings, one constrained fetch-only interface."""
import hashlib
import json
import unittest

from opendata_agent_check import compare
from opendata_agent_check.workspace import procurement as p, experiments, reports
from opendata_agent_check.workspace.api import Actions
from opendata_agent_check.workspace.engine import Problem
from tools import run_procurement_scopes as design
from .test_verified_procurement import archive


class Brief(unittest.TestCase):
    def test_frozen(self):
        hashes = {"raw":"a1062707c6da12cc7f4b15366598bbf955156decb5ab357f6252b146be9417dd",
                  "contracts":"b8130e1c1e086140639e5ac4d99ce3f3bee5f2d72d18cc38c557b30ae3b75e51",
                  "annual":"ca5f46d5adbf50976675cc48b55fbf8672c7acd1fb1eba3c0fe49efeb563ec14",
                  "payments":"7bbdc92fc9aae8f784b0a4f2a0d9051bcfdc9fc1620759c2f87e9547e833e56b"}
        brief = {
            "raw": "85f8460b8e221b1727f346d2145a9a6a3192a6284bd422ead829a3ecbf6b40c2",
            "contracts": "4e74a24cad656749ce8c133e9325bf63e9b38fc8e0d4594e0db49126ba65ac80",
            "payments": "e9913e248987ee3442dcdeec711b2dcfe86b2e560e6128ecfa6b52cf4fe10ea0",
            "annual": "cd49b0e722e27177490d5c38d0585a03faed066c832e95ee751fc6151259f310",
        }
        for kind, scopes in p.SCOPES.items():
            original, short = p.glossary(kind), p.brief_glossary(kind)
            self.assertEqual(hashlib.sha256(original.encode()).hexdigest(), hashes[kind])
            self.assertEqual(hashlib.sha256(short.encode()).hexdigest(), brief[kind])
            self.assertLess(len(short), len(original)*0.65)
            self.assertIn("USD", short)
            self.assertIn("contract_id" if kind=="contracts" else "transaction_id", short)
            for scope in p.SCOPES["raw"]:
                self.assertEqual(scope in short, scope in scopes)
        for value in ("full", 1, 0, None, [], "Brief"):
            with self.assertRaises(Problem):
                p.guide_version(value)

    def test_archived_guide(self):
        _, _, full = archive(self, execute=False, guide=True)
        workspace, row, short = archive(self, execute=False, guide="brief")
        self.assertIn("scope guidance changed", str(compare.compare(full, short)["tasks"]["coverage"]))
        self.assertIn("Brief procurement guide v1", str(reports.agent_summary(Actions(workspace).read(row["id"])["run"])))
        short["tasks"].update(aggregate_tools=p.VERSION, aggregate_questions=row["settings"]["selected"])
        with self.assertRaises(compare.CompareError):
            compare.parse(json.dumps(short).encode())
        row["settings"]["scope_guide"] = True
        experiments.restore(workspace, row)
        self.assertEqual(row["state"], "failed")

    def test_alias(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            (base/"full").mkdir()
            dirs = dict(full=base/"full", brief=base/"brief")
            design.check_stores(dirs)
            (base/"other").mkdir()
            dirs["brief"].symlink_to(base/"other", target_is_directory=True)
            with self.assertRaises(p.EvidenceError):
                design.check_stores(dirs)

    def test_fresh(self):
        study = design.study
        for arm, root in study.LENGTH_ROOTS.items():
            for marker in ({}, {"study": "procurement-brief-v1/"+("full" if arm=="brief" else "brief")}):
                with self.assertRaises(p.EvidenceError):
                    study.verify_run("dkan", "birch-round-1", "oss", "approval",
                                     dict(marker, approval="approval"), root=root)

    def test_revision(self):
        setup = dict(sample=18, per_template=20, sample_seed=1, parent="original")
        design.study.verify_revision(setup, "original")
        for field in setup:
            with self.assertRaises(p.EvidenceError):
                design.study.verify_revision(setup | {field: "bad"}, "original")

    def test_pairs(self):
        from .test_procurement_annual import matrix
        from tools import procurement_brief_results as report
        data = [dict(x, ledger={"cedar":"birch", "maple":"willow"}[x["ledger"]], arm=arm,
                     run=f'{int(x["run"],16)+i*100:016x}', calculations=[], declined=False)
                for i, arm in enumerate(report.ARMS) for x in matrix()]
        data[1].update(outcome="no-answer", declined=True)
        data[2].update(outcome="other", model_timeout=True)
        data[339].update(outcome="no-answer")
        group, controls = report.match(data)
        self.assertEqual(report.summary("test", group), ["test",311,310,310,1,0,1,1])
        self.assertEqual(len(controls),24)
        self.assertEqual(report.index(data).count("<a href="),25)
        self.assertEqual(report.flows(report.scope.graded(group, report.ARMS))["declined","correct"],1)
        for bad in (data[:-1], [dict(data[0],declined=True)]+data[1:],
                    [dict(data[0],calculations=[{}])]+data[1:],
                    [dict(d,run="0"*16) if d["run"]==f"{100:016x}" else d for d in data]):
            with self.assertRaises(p.EvidenceError):
                report.match(bad)

    def test_arms(self):
        s = design.study
        jobs = list(design.glossary_schedule())
        self.assertEqual(len(jobs), 12)
        for model in s.MODELS:
            self.assertEqual({case for case,m,_ in jobs if m==model}, set(s.rounds.TRANSFER_RUNS))
            for ledger in s.TRANSFER:
                self.assertEqual({arms[0] for case,m,arms in jobs if m==model and case.startswith(ledger)},
                                 {"brief", "full"})
            self.assertEqual(sum(m==model and arms[0]=="brief" for _,m,arms in jobs), 3)
        for name,root in s.LENGTH_ROOTS.items():
            self.assertIn(root, s.TRANSFER_STORES)
            self.assertNotIn(root, s.TRANSFER_ROOTS.values())
            execute, mode = s.treatment(root)
            self.assertFalse(execute)
            self.assertEqual(mode, "brief" if name=="brief" else True)
            self.assertEqual(s.expected_guide(mode), p.guide_version(mode))

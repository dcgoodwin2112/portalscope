"""Scope guidance is independent of the right to run a calculation."""
from collections import Counter
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from opendata_agent_check import compare
from opendata_agent_check.workspace import procurement as p, experiments
from opendata_agent_check.workspace.engine import Problem
from tools import run_procurement_scopes as study
from . import test_verified_procurement as previous
from .provider_fake import openai_reply


class Scope(unittest.TestCase):
    def test_launch(self):
        with patch("sys.argv", ["study", "--r"]), patch("sys.stderr"), patch.object(study.os, "umask"), \
                patch.object(study, "prepare") as prepare, self.assertRaises(SystemExit):
            study.main()
        prepare.assert_not_called()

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
        tools = p.Tools.__new__(p.Tools)
        tools.execute = False
        tools.blocked = lambda: False
        tools.kind = "raw"
        with patch.object(p, "read", side_effect=AssertionError):
            self.assertTrue(tools.run(p.NAME, dict(scope="active_year_end", operation="sum"), None).refusal)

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
        a, fake = previous.Verified.workspace(self)
        a.w.models.append("second-model")
        fake.script[:] = [openai_reply("ANSWER: -950")]
        first, repeat, current = [a.trial(scope_guide=x)["id"] for x in (False, True, True)]
        other = a.trial(scope_guide=True, model="second-model")["id"]
        self.assertIn("procurement scope guidance", a.api.read(other, first, models=True)["delta"]["why"])
        self.assertTrue(a.api.read(other, repeat, models=True)["delta"]["comparable"])
        self.assertIn("scope guidance changed", str(a.api.read(current, first)["delta"]["coverage"]))
        with self.assertRaises(Problem):
            a.api.actions["repeatComparison"](baseline=first, repeat=repeat, id=current)
        self.assertTrue(a.api.actions["repeatComparison"](baseline=current, repeat=repeat, id=first)["methods"])

    def test_guidance(self):
        a, fake = previous.Verified.workspace(self)
        for extras in (dict(model="scripted"), dict(selected=[a.q["id"]]), dict(trace=True),
                       dict(selected=[a.q["id"], *a.settings["selected"]]), dict(scope_guide=1)):
            with self.assertRaises(Problem):
                a.trial(**(dict(scope_guide=True, aggregates=False) | extras))
        args = dict(scope="amendments_2025", operation="sum")
        fake.script.clear()
        rows = []
        for execute in (False, True):
            fake.script.extend([openai_reply(calls=[("a", p.NAME, args)], stop="tool_calls"),
                              openai_reply("ANSWER: -950")])
            start = len(fake.requests)
            row = a.trial(scope_guide=True, aggregates=execute)
            rows.append(row)
            body = fake.requests[start][2]
            self.assertNotIn(b"-950", body)
            defs = [d["function"] for d in json.loads(body)["tools"]]
            self.assertEqual([d["name"] for d in defs], ["fetch", p.NAME] if execute else ["fetch"])
            self.assertTrue(defs[-1]["description"].endswith(p.glossary("annual")))
            tasks = row["view"]["tasks"]
            self.assertEqual(tasks["scope_guide"], p.GUIDE)
            self.assertEqual("aggregate_tools" in tasks, execute)
            call, = row["view"]["journeys"][0]["calls"]
            self.assertEqual(call["state"], "returned" if execute else "refused")
            self.assertEqual(len(call["requests"]), int(execute))
            self.assertEqual("calculation" in call, execute)
            from tools import verified_procurement_results as results
            meta = dict(site="ckan", ledger="maple", question="amendments", representation="annual", round=1)
            journey = row["view"]["journeys"][0]
            results.audit(meta, tasks["trials"][0], journey, row)
            if not execute:
                with patch.dict(call, requests=[1]), self.assertRaises(p.EvidenceError):
                    results.audit(meta, tasks["trials"][0], journey, row)
            doc = json.loads((a.root / row["id"] / "results.json").read_bytes())
            for bad in (dict(scope_guide="bad"), dict(aggregate_tools="grants-v1")):
                broken = deepcopy(doc)
                broken["tasks"].update(bad)
                with self.assertRaises(compare.CompareError):
                    compare.parse(json.dumps(broken).encode())
            changed = json.loads((a.root / (row["id"]+".json")).read_text())
            del changed["settings"]["scope_guide"]
            experiments.restore(a.w, changed)
            self.assertEqual(changed["state"], "failed")
        a.w.close()
        a.open()
        self.assertTrue(all(a.api.read(row["id"])["run"]["state"] == "finished" for row in rows))

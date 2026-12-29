"""Comparison plans use operator intent and durable repeat records only."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from opendata_agent_check.workspace import decision, planning, regression, reports, studies
from opendata_agent_check.workspace.engine import Problem


class Planning(unittest.TestCase):
    def test_limits(self):
        fields = ["title", 1, 1, 100, 0]
        self.assertEqual(planning.sequence(*fields), ["control", "edited", "restored"])
        self.assertEqual(planning.sequence("other", 0, 0, 1, 45), ["edited"])
        for index, bad in enumerate((["unknown", []], [-1, False, 3], [-1, True, 3],
                                     [0, 101, True], [-1, 46, False])):
            for value in bad:
                changed = fields.copy()
                changed[index] = value
                with self.assertRaises(Problem):
                    planning.sequence(*changed)

    def test_plan_headline(self):
        w = SimpleNamespace(lookup=lambda _: {"evaluationRun": "evaluation"})
        for state in ("pending", "running", "interrupted", "failed", "stopped", "omitted", "finished"):
            complete = state == "finished"
            slots = [dict(number=1, role="edited", run="a", state="finished", label="Edited"),
                     dict(number=2, role="restored", run="b", state=state, label="Restored")]
            info = dict(change="title", label="Dataset title", min_coverage=100, max_losses=0,
                        prior=0, extras=0, slots=slots, complete=complete)
            with patch.object(planning.evaluations, "find", return_value=({}, {})), patch.object(
                    planning, "status", return_value=info):
                for matches in (False, True):
                    note = planning.describe(w, "a", [], ["b"] if complete else [],
                                             "title" if matches else "other", (100, 0))
                    self.assertEqual(note["matches"], matches)
                    if not matches:
                        self.assertIn("Separate selection", note["lines"][0])
                        self.assertIn("only the selected runs", note["lines"][1])
                        self.assertEqual("new evaluation" in note["lines"][1],
                                         state in ("omitted", "interrupted", "stopped", "failed"))
                    elif complete:
                        self.assertEqual(note["lines"][0], "All planned runs finished")
                    else:
                        self.assertEqual(note["lines"][0], "Comparison incomplete · 1 of 2 steps finished")
                        self.assertEqual("new evaluation" in note["lines"][1], state not in ("pending", "running"))
                    for key in ("within-limits", "insufficient", "regression"):
                        verdict = regression.TITLES[key]
                        result = dict(platform="DKAN", runner="Scripted", change="Title", comparison=note,
                                      verdict=verdict, gate=dict(reason="Reason", decision=key), caution="Caution",
                                      limits="Limits", evidence="Evidence", notice="Notice", roles=["Baseline", "Edited"],
                                      selected=1, finished=1, manual=0, methods=[])
                        for text in reports.render(decision.lines(result)).values():
                            self.assertLess(text.index(note["lines"][0]), text.index("Baseline vs edited only"))
                            self.assertIn(verdict + " · Reason", text)
                            self.assertLess(text.index(verdict + " · Reason"), text.index("Control evidence · All selected runs"))
                            self.assertLess(text.index("Control evidence · All selected runs"), text.index("Evidence"))
                            self.assertNotIn("Regression check · " + verdict, text)
                            self.assertIn("Caution", text)

    def test_gaps(self):
        options = dict(change="title", before=0, restored=1, min_coverage=80, max_losses=1)
        plan = dict(prior=[], created="private", options=options)
        sig = studies.digest(["schedule/1", "id", "pin", plan])
        item = dict(id="id", pin="pin", comparison=plan, comparisonDigest=sig)
        records = {}
        for i, role in enumerate(("edited", "restored"), 1):
            slot = planning._slot(item, i, role, 0, str(i))
            records[str(i)] = dict(id=str(i), evaluationRun="id", state="finished",
                                   nonce=str(i), comparisonSlot=slot)
        w = SimpleNamespace(records=records, lookup=records.__getitem__, keys={})
        with patch.object(planning.evaluations, "find", return_value=({}, item)):
            info = planning.status(w, item)
            self.assertTrue(info["complete"])
            self.assertEqual(planning.planned(w, "id"), ("1", [], ["2"], "title", 80, 1))
            for state in ("failed", "stopped", "interrupted"):
                records["2"]["state"] = state
                note = planning.describe(w, "1", [], [], "title", (80, 1))
                self.assertFalse(note["complete"])
                self.assertTrue(note["matches"])
                self.assertIn("new evaluation", note["lines"][1])
            records["1"]["state"] = "failed"
            records["extra"] = dict(id="extra", evaluationRun="id", state="finished")
            with self.assertRaises(Problem):
                planning.planned(w, "id")
            for invalid in [0, True, "1", 3]:
                with self.assertRaises(Problem):
                    planning.binding(w, item, invalid, False, "not-bound")
            records["2"]["comparisonSlot"]["number"] = 1
            with self.assertRaises(Problem):
                planning.status(w, item)

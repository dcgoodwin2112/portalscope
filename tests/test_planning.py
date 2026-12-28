"""Comparison plans use operator intent and durable repeat records only."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from opendata_agent_check.workspace import planning, studies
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

"""Cross-version named evaluations remain readable without wasting a new trial."""
import unittest
from unittest.mock import patch

from opendata_agent_check.workspace import compact, evaluations
from opendata_agent_check.workspace.engine import Problem
from . import test_workspace_agents


class PublisherUpgrade(unittest.TestCase):
    def test_preflight(self):
        a = test_workspace_agents.LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        base = a.trial()["id"]
        named = evaluations.save(a.w, base, "Original")["id"]
        nonce = "1" * 32
        plan = evaluations.preview(a.w, named, nonce)
        trial = evaluations.launch(a.w, named, nonce, plan["approval"])["id"]
        a.finish(trial)
        gate = a.api.regression(trial, 100, 0)
        self.assertEqual(gate["decision"], "within-limits")
        before = list(a.w.records)
        hits = len(a.portal.hits)
        self.assertNotIn("needsNewBaseline", a.api.index()["evaluations"][0])
        # Stand in for installing a new writer between a preview and a launch.
        fresh = evaluations.preview(a.w, named, "2" * 32)
        with patch.object(evaluations.record, "__version__", "different-version"):
            index = a.api.index()
            self.assertTrue(index["evaluations"][0]["needsNewBaseline"])
            self.assertTrue(compact.result(index)["evaluations"][0]["needsNewBaseline"])
            self.assertEqual({r["id"] for r in index["runs"] if r.get("needsNewBaseline")}, {base, trial})
            self.assertEqual(gate, a.api.regression(trial, 100, 0))
            with self.assertRaisesRegex(Problem, "new baseline"):
                evaluations.save(a.w, trial, "Another")
            with self.assertRaisesRegex(Problem, "new baseline"):
                evaluations.preview(a.w, named, "3" * 32)
            with self.assertRaisesRegex(Problem, "new baseline"):
                evaluations.launch(a.w, named, "2" * 32, fresh["approval"])
            self.assertEqual(list(a.w.records), before)
            self.assertEqual(len(a.portal.hits), hits)
        index = a.api.index()
        self.assertNotIn("needsNewBaseline", index["evaluations"][0])
        self.assertTrue(all("needsNewBaseline" not in r for r in index["runs"]))
        tasks = a.w.docs[base]["tasks"]
        for value in ("untrusted-version", None, 1):
            with patch.dict(tasks, tool_version=value), self.assertRaisesRegex(Problem, "new baseline") as err:
                evaluations.preview(a.w, named, "4" * 32)
            self.assertNotIn("untrusted-version", str(err.exception))
        with patch.dict(a.w.docs[base]):
            del a.w.docs[base]["tasks"]
            with self.assertRaisesRegex(Problem, "new baseline"):
                evaluations.preview(a.w, named, "5" * 32)
        self.assertFalse(evaluations.needs_new_baseline(a.w, base))
        self.assertEqual(len(a.portal.hits), hits)
        self.assertEqual(list(a.w.records), before)

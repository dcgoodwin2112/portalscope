"""Direction, thresholds and chronology of an operator-declared intervention."""
import unittest
from types import SimpleNamespace

from opendata_agent_check.workspace import intervention
from opendata_agent_check.workspace.engine import Problem


class Intervention(unittest.TestCase):
    def contrast(self, *changes, coverage="complete", identical=False):
        runs = [dict(gained=None, lost=None)]
        runs.extend(dict(gained=max(0, n), lost=max(0, -n)) for n in changes)
        return intervention._contrast(dict(coverage=coverage, common=4, runs=runs), 1, identical)

    def test_magnitudes(self):
        tied = self.contrast(2, -2, 0)
        self.assertFalse(tied["larger"])
        self.assertEqual((tied["edited_net"], tied["max_control_magnitude"]), (2, 2))
        down = self.contrast(-3, 1, -2)
        self.assertTrue(down["larger"])
        self.assertIn("-3", down["summary"])
        self.assertFalse(self.contrast(1, 2, -3)["larger"])
        self.assertFalse(self.contrast(0, 0, 0)["larger"])
        self.assertIsNone(self.contrast(1, 0)["larger"])
        for flags in (dict(identical=True), dict(coverage="inconclusive")):
            result = self.contrast(2, 0, 0, **flags)
            self.assertIsNone(result["larger"])
            self.assertIsNone(result["edited_net"])

    def test_control_interval(self):
        flat = self.contrast(0, 3, 3)
        self.assertEqual(flat["gap"], -3)
        self.assertFalse(flat["larger"])
        self.assertIn("3 below", flat["summary"])
        self.assertEqual(self.contrast(4, 2, 3)["gap"], 1)
        self.assertEqual(self.contrast(-1, -2, 3)["gap"], 0)
        self.assertEqual(self.contrast(-2, -2, 3)["gap"], 0)
        self.assertIsNone(self.contrast(1, 0)["gap"])
        missing = dict(coverage="complete", common=4, runs=[dict(gained=None, lost=None)]*3)
        self.assertIsNone(intervention._contrast(missing, 1, False)["larger"])

    def test_times(self):
        row = dict(started="2026-12-25T00:00:00Z", elapsed=3)
        doc = dict(started=row["started"], finished="2026-12-25T00:00:01Z")
        w = SimpleNamespace(lookup=lambda key: row, docs={"run": {"run": doc}})
        start, end = intervention._interval(w, "run")
        self.assertEqual((end-start).total_seconds(), 3)
        doc["finished"] = "2026-12-25T00:00:06Z"
        self.assertEqual(intervention._interval(w, "run")[1].second, 6)
        for value in ("2026-12-24T00:00:01Z", "2026-12-25T00:00:06", None):
            doc["finished"] = value
            with self.assertRaises(Problem):
                intervention._interval(w, "run")

    def test_inputs(self):
        for pre, post in ((None, []), ("id", []), ([], ["a"]*4), ([], []), ([None], []),
                          (["e"], []), (["a"], ["a"]), (list("abcd"), [])):
            with self.assertRaises(Problem):
                intervention.assess(None, "e", pre, post, "title")

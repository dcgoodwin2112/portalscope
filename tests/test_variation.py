"""Coverage and method boundaries for the offline variation view."""
from copy import deepcopy
import unittest

from opendata_agent_check.workspace import variation
from opendata_agent_check.workspace.engine import Problem


class Variation(unittest.TestCase):
    def setUp(self):
        self.tasks = dict(profile=None, questions=[dict(id="q", fingerprint="key", status="asked")],
                          conditions={"fetch": {"available": True}, "mcp": {"available": True}},
                          trials=[dict(question="q", condition=method, attempt=1, outcome="correct")
                                  for method in ("fetch", "mcp")])
        self.docs = [dict(tasks=deepcopy(self.tasks), mcp=dict(command=dict(id="private-program", args=1,
                                                                         passed=["PRIVATE"]))) for _ in range(2)]

    def measure(self, method="fetch"):
        return variation._method(method, self.docs, {"q": "key"}, 1)

    def test_mcp(self):
        row = self.measure("mcp")
        self.assertEqual(row["reason"], variation.MCP_IDENTITY)
        self.assertNotIn("private-program", str(row))
        self.assertNotIn("PRIVATE", str(row))
        self.assertIsNone(row["switched"])
        self.assertIsNone(row["runs"][0]["correct"])
        self.assertEqual(row["common"], 0)
        self.assertEqual(self.measure()["common"], 1)
        self.docs.append(deepcopy(self.docs[1]))
        self.docs[2]["tasks"]["conditions"]["mcp"]["available"] = False
        self.assertIn(variation.MCP_IDENTITY, self.measure("mcp")["reason"])
        self.assertIn("unavailable", self.measure("mcp")["reason"])

    def test_missing(self):
        trial = self.docs[1]["tasks"]["trials"][0]
        trial["outcome"] = "no-answer"
        r = self.measure()
        self.assertEqual((r["common"], r["runs"][1]["lost"]), (1, 1))
        trial["outcome"] = "limit"
        r = self.measure()
        self.assertEqual((r["common"], r["runs"][1]["missing"]), (0, 1))
        self.assertIsNone(r["runs"][1]["lost"])
        self.assertIsNone(r["runs"][1]["gained"])
        for d in self.docs:
            d["tasks"]["questions"][0]["fingerprint"] = "wrong"
        trial["outcome"] = "correct"
        self.assertEqual(self.measure()["common"], 0)
        self.assertEqual(self.measure()["runs"][1]["correct"], 0)
        self.assertIn("No automatically", variation._method("fetch", self.docs, {}, 1)["reason"])

    def test_invalid(self):
        for args in (None, [], {}, "a", ["a"] * 2, list("abcde"), [None]):
            with self.assertRaises(Problem):
                variation.assess(None, args)
        for data in (dict(attempt=True), dict(attempt=2), dict(question="extra"), dict(condition="unknown")):
            task = deepcopy(self.tasks)
            task["trials"][0].update(data)
            with self.assertRaises(Problem):
                variation._validate(task, {"q"}, ("fetch","mcp"), 1)
        self.tasks["questions"] *= 2
        with self.assertRaises(Problem):
            variation._validate(self.tasks, {"q"}, ("fetch","mcp"), 1)

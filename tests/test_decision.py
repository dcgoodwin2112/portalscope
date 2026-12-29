"""Decision evidence stays separate from the baseline versus edited gate."""
import unittest
from unittest.mock import patch

from opendata_agent_check.workspace import decision, variation
from opendata_agent_check.workspace.engine import Problem


class Decision(unittest.TestCase):
    def test_evidence(self):
        method = dict(planned=2, coverage="complete", runs=[dict(correct=0)] * 4)
        for count, status in enumerate(("unassessed", "single", "observed", "observed")):
            self.assertEqual(decision._evidence(method, count, False)[0], status)
        self.assertEqual(decision._evidence(method, 2, True)[0], "duplicate")
        self.assertEqual(decision._evidence(dict(method, coverage="inconclusive"), 2, False)[0], "incomplete")
        self.assertEqual(decision._evidence(dict(method, planned=0), 2, False)[0], "excluded")

    def test_pair(self):
        pair = dict(planned=3, matched=0, covered=False, exceeded=True, reasons=[], unmatched_correct=2)
        lines = decision._pair_lines(pair)
        self.assertIn("Previously correct without a match · 2", lines)
        self.assertEqual(decision._pair_lines(dict(pair, planned=1))[0], "0 of 1 attempt matched · 1 unmatched")
        self.assertIn("Below required coverage.", lines)
        self.assertIn("Loss limit exceeded.", lines)
        self.assertFalse(any("gained" in s for s in lines))
        self.assertIn("Coverage unavailable", decision._pair_lines(dict(pair, planned=0))[0])

    def test_mixed_methods(self):
        rows = [dict(correct=1, shared_correct=1, missing=0, net=None)] * 4
        direct = dict(method="Direct", planned=1, common=1, switched=0, excluded=0, coverage="complete",
                      runs=rows, contrast=dict(edited_net=0, summary="Observed"), reason="")
        mcp = dict(direct, method="MCP", common=0, switched=None, excluded=1, coverage="inconclusive",
                   runs=[dict(r, correct=None, shared_correct=None) for r in rows],
                   contrast=dict(edited_net=None), reason=variation.MCP_IDENTITY)
        base = dict(method="Direct", planned=1, matched=1, covered=True, exceeded=False,
                    before=1, after=1, gained=0, lost=0, unmatched_correct=0, reasons=[])
        gate = dict(baseline="source-sentinel", id="repeat-sentinel", fingerprint="digest-sentinel",
                    decision="insufficient", methods=[base, dict(base, method="MCP",
                    matched=0, covered=False)], reason="Every method needs enough matched attempts.")
        data = dict(platform="CKAN", runner="Local model", fingerprint="private", manual=0, selected=3,
                    finished=3, change="Dataset title", notice="Notice", baseline="source-sentinel", controls=2,
                    identical=False, methods=[direct, mcp], roles=["Baseline", "Control 1", "Control 2", "Edited"])
        with patch.object(decision.intervention, "assess", return_value=data), patch.object(
                decision.regression, "assess", return_value=gate):
            args = (None, "key", [], [], "title", 100, 0)
            report = decision.assess(*args)
            self.assertEqual([m["evidence"] for m in report["methods"]], ["observed", "excluded"])
            text = "\n".join(decision.lines(report))
            for label in ("1 of 2 methods", variation.MCP_IDENTITY, "Insufficient coverage", "Method excluded"):
                self.assertIn(label, text)
            self.assertIn("1 of 1 planned attempt shared", text)
            with patch.dict(data, methods=[direct], finished=1, selected=1), patch.dict(gate, methods=[base]):
                single = decision.lines(decision.assess(*args))
                self.assertIn("Observed control range available for 1 of 1 method.", single)
                self.assertIn("Selected 1 of 1 finished repeat in history.", single)
            for secret in ("source-sentinel", "repeat-sentinel", "digest-sentinel", report["fingerprint"][:16]):
                self.assertNotIn(secret, text)
            with patch.dict(data, identical=True):
                duplicate = decision.assess(*args)
                self.assertIn("independent", duplicate["caution"])
                self.assertIn(duplicate["caution"], decision.lines(duplicate))
            for changes in (dict(baseline="wrong"), dict(methods=[]), dict(decision="incompatible")):
                with patch.dict(gate, changes), self.assertRaises(Problem):
                    decision.assess(*args)
            for changes in (dict(method="Guided"), dict(planned=3)):
                with patch.dict(base, changes), self.assertRaises(Problem):
                    decision.assess(*args)

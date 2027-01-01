"""Saved paging studies remain inspectable without granting permission to rerun them."""
from copy import deepcopy
from types import SimpleNamespace
import unittest

from opendata_agent_check import compare
from opendata_agent_check.workspace import experiments, pagination, reports, studies


class Fixed(unittest.TestCase):
    def test_scope(self):
        workspace = SimpleNamespace(models=["scripted"])
        for method, mode in [(["alone"], False), (["fetch"], "fixed"), (["alone"], True),
                             (["mcp"], "fixed-retain"), (None, "fixed")]:
            with self.assertRaisesRegex(experiments.Problem, "Unsupported trial option"):
                experiments.validate_options(workspace, ["x"], conditions=method, page_guidance=mode)
        for mode in ("fixed-pages-v1", "fixed-pages-retain-v1"):
            for methods in (["fetch"], ["alone", "mcp"], []):
                with self.assertRaisesRegex(compare.CompareError, "pagination guidance"):
                    compare._protocols(dict(conditions=dict.fromkeys(methods), questions=[], page_guidance=mode))
        with self.assertRaisesRegex(compare.CompareError, "pagination guidance"):
            compare._protocols(dict(conditions={"alone": {}}, questions=[], page_guidance=pagination.VERSION))

    def test_checkpoints(self):
        # A correct start followed by a miss and recovery, then a second attempt cut after its first reply.
        first = dict(calls=[], fixedSizes=[100, 200, 202], fixedDigests=["PRIVATE"] * 3,
                     fixedPages=[dict(rows=100, outcome="correct"), dict(rows=200, outcome="wrong"),
                                 dict(rows=202, outcome="correct")])
        second = dict(first, fixedPages=first["fixedPages"][:1])
        for mode, version in (("fixed", "fixed-pages-v1"), ("fixed-retain", "fixed-pages-retain-v1")):
            self.assertEqual(pagination.version(mode), version)
            settings = dict(model="scripted", selected=["q"], attempts=2, conditions=["alone"],
                            page_guidance=mode, budget=120, seconds=600, tokens=100000)
            tasks = dict(conditions={"alone": {}}, page_guidance=version, questions=[dict(template="maximum")],
                         trials=[dict(question="q", outcome=outcome) for outcome in ("correct", "limit")],
                         prompt_version="1")
            compare._protocols(tasks)
            row = dict(id="saved", state="finished", settings=settings, requestsSent=dict(portal=3),
                       view=dict(tasks=tasks, journeys=[first, second]))
            original = deepcopy(row)
            text = "\n".join(reports.agent_summary(row))
            self.assertIn("Final replies scored for 1/2", text)
            self.assertIn("Of 2 correct starts, 1 ended correct and 1 were interrupted", text)
            self.assertIn("200 rows · 0/2 correct · 1 replies", text)
            self.assertIn("202 rows · 1/2 correct · 1 replies", text)
            self.assertEqual("Running minimum or maximum reminder" in text, mode == "fixed-retain")
            self.assertNotIn("PRIVATE", text)
            self.assertNotIn("Fetch only", text)
            self.assertIsNone(pagination.summary(row))
            with self.assertRaisesRegex(experiments.Problem, "Unsupported trial option"):
                studies.check_operations(studies.recipe(dict(op="trials", **settings)))
            self.assertEqual(row, original)

    def test_saved_guidance(self):
        for key, mode, method, template, version, label in (
                ("page_guidance", "retain", "fetch", "minimum", "running-extreme-v1", "Running extreme v1"),
                ("count_guidance", "minimal", "mcp", "row-count", "mcp-count-minimal-v1", "Minimal MCP count v1")):
            settings = dict(model="scripted", selected=["q"], attempts=1, conditions=[method],
                            budget=120, seconds=600, tokens=100000)
            settings[key] = mode
            tasks = dict(conditions={method: {}}, questions=[dict(template=template)], trials=[], prompt_version="1")
            tasks[key] = version
            compare._protocols(tasks)
            row = dict(id="saved", state="finished", settings=settings, requestsSent=dict(portal=3, mcp=0),
                       view=dict(tasks=tasks, journeys=[]))
            self.assertIn(label, "\n".join(reports.agent_summary(row)))
            if method == "fetch":
                self.assertEqual(pagination.summary(row)["version"], version)
            else:
                self.assertEqual(pagination.count_version(mode), version)
            with self.assertRaisesRegex(experiments.Problem, "Unsupported trial option"):
                studies.check_operations(studies.recipe(dict(op="trials", **settings)))

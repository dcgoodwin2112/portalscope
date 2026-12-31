"""Count guidance preserves the tool schema, access limits and refusal diagnostics."""
from copy import deepcopy
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from opendata_agent_check import compare
from opendata_agent_check.workspace import experiments, pagination as p
from opendata_agent_check.workspace.journey import query_shape


class Retention(TestCase):
    def test_descriptions(self):
        base = Mock()
        menu = [dict(name=n, description="original", schema={"properties": {"resource": {}}})
                for n in ("query_rows", "get_schema", "sample_rows")]
        orig = deepcopy(menu)
        base.definitions.return_value = menu
        tool = p.CountTools(base)
        result = tool.definitions()
        self.assertEqual(menu, orig)
        self.assertEqual(result[1], orig[1])
        self.assertNotIn("limit", result[0]["description"])
        self.assertNotIn("columns", result[0]["description"])
        self.assertIn("sample", result[2]["description"])
        menu[0]["schema"]["properties"].update(limit={}, columns={})
        both = tool.definitions()[0]
        self.assertIn("limit=1.", both["description"])
        self.assertIn("Omit columns", both["description"])
        self.assertNotIn("202", both["description"])
        self.assertIs(tool.run("query_rows", {}, 123), base.run.return_value)
        base.run.assert_called_once_with("query_rows", {}, 123)
        self.assertIsNone(p.count_version(False))
        with self.assertRaises(ValueError):
            p.count_version("bad")
        self.assertIsNone(p.version(False))
        with self.assertRaises(ValueError):
            p.version(1)

    def test_count_guidance_wraps_only_mcp_row_counts(self):
        trial = object.__new__(p.CountRun)
        with patch.object(p.runner.TaskRun, "_trial_tools") as base:
            for method in ("fetch", "fetch-guided", "mcp"):
                for template in ("row-count", "maximum"):
                    tools = trial._trial_tools(SimpleNamespace(template=template), method)
                    if method == "mcp" and template == "row-count":
                        self.assertIsInstance(tools, p.CountTools)
                        self.assertIs(tools.tools, base.return_value)
                    else:
                        self.assertIs(tools, base.return_value)

    def test_diagnostics(self):
        self.assertEqual(query_shape({}), dict(projection="all", size="default", offsetSet=False))
        self.assertEqual(query_shape(dict(columns=["private"], limit=1, offset=200)),
                         dict(projection="single", size="one", offsetSet=True))
        self.assertEqual(query_shape(dict(columns=["a", "b"], limit=2)),
                         dict(projection="multiple", size="many", offsetSet=False))
        self.assertEqual(query_shape(dict(columns=[], limit=True)),
                         dict(projection="invalid", size="invalid", offsetSet=False))

    def test_refusals(self):
        from opendata_agent_check.workspace.journey import Journey, refused_shape
        from opendata_agent_check.tasks import mcptool, solver
        valid = dict(resource="private")
        self.assertEqual(refused_shape({}), "missing-resource")
        for extra, expected in ((dict(secret=True), "extra-argument"), (dict(resource=1), "invalid-resource"),
                                (dict(columns=[]), "empty-columns"), (dict(columns=[""]), "invalid-columns"),
                                (dict(offset=-1), "invalid-offset"), (dict(limit=0), "invalid-limit"),
                                (dict(limit=1), "other")):
            self.assertEqual(refused_shape(valid | extra), expected)
        j = Journey(SimpleNamespace(log=SimpleNamespace(entries=[])), None, lambda _: None)
        j.row = dict(condition="mcp", trial=1, number=1, calls=[])
        j.tracker = SimpleNamespace(table="private")
        j.row_resources, j.names = {}, []
        calls = [solver.Call("", "query_rows", dict(valid, columns=[])) for _ in range(4)]
        calls.append(solver.Call("", "sample_rows", valid))
        j.reply(1, SimpleNamespace(calls=calls))
        for i, word in enumerate((mcptool.BAD, mcptool.SECRET, mcptool.LOCKED, mcptool.BAD, mcptool.BAD), 1):
            j.not_run(1, i, "stopped" if i == 4 else "refused", word)
        self.assertEqual([x.get("queryRefusal") for x in j.row["calls"]], ["empty-columns"]+[None]*4)
        self.assertEqual([x.get("columnsSupplied") for x in j.row["calls"]], [True]+[None]*4)
        self.assertNotIn("private", str(j.row))

    def test_protocol(self):
        base = dict(count_guidance=p.COUNT, conditions={"mcp": {}}, questions=[dict(template="row-count")])
        for bad in (dict(count_guidance="other"), dict(conditions={"fetch": {}}),
                    dict(page_guidance=p.VERSION), dict(aggregate_tools="v1"),
                    dict(questions=[dict(template="maximum")])):
            with self.assertRaisesRegex(compare.CompareError, "count guidance"):
                compare._protocols(base | bad)
        for case in (dict(count_guidance=1), dict(count_guidance="minimal"), dict(count_guidance=True, page_guidance="retain"),
                     dict(count_guidance=True, evidence="lookup"), dict(count_guidance=True, scope_guide=True)):
            with self.assertRaisesRegex(experiments.Problem, "Unsupported trial option"):
                experiments.validate_options(SimpleNamespace(models=["scripted"]), ["q"], conditions=["mcp"], **case)
        for option in (dict(conditions=["fetch"]), dict(conditions=["mcp"], page_guidance=True),
                       dict(conditions=["mcp"], trace=True)):
            with self.assertRaisesRegex(experiments.Problem, "count guidance"):
                experiments.validate_options(SimpleNamespace(models=["scripted"]), ["q"], count_guidance=True, **option)
        for sites, platform in (({}, "ckan"), ({"x": 1}, "other")):
            with patch.object(experiments.netpolicy, "portal_url", return_value=("x", "")), self.assertRaisesRegex(
                    experiments.Problem, "Count guidance"):
                experiments.validate_selection(SimpleNamespace(sites=sites),
                                               [SimpleNamespace(id="q", template="row-count")],
                                               dict(platform=platform), "", ["q"], "scripted", False, count_guidance=True)

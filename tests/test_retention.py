"""Offline controls for running extrema and count-specific descriptions."""
from collections import Counter
from copy import deepcopy
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from opendata_agent_check import compare
from opendata_agent_check.workspace import experiments, pagination as p
from opendata_agent_check.workspace.journey import query_shape
from tools import grant_retention


class Retention(TestCase):
    def test_schedule(self):
        pages, counts = grant_retention.schedule()
        self.assertEqual(len(set(n.casefold() for n in pages+counts)), 88)
        self.assertEqual((len(pages), len(counts)), (24, 64))
        orders = set()
        for arm in ("BA", "BZ"):
            codes = [n.split("-")[2] for n in pages if n.endswith(arm)]
            for i in range(3):
                self.assertEqual(sorted(Counter(codes[i::3]).values()), [1, 1, 2])
            orders.update(tuple(codes[i:i+3]) for i in range(0, 12, 3))
        self.assertEqual(len(orders), 6)
        for i in range(0, 24, 6):
            self.assertEqual([n.split("-")[2] for n in pages[i:i+3]],
                             [n.split("-")[2] for n in pages[i+3:i+6]][::-1])
        first = {}
        for i in range(0, 64, 2):
            a, b = (n.split("-") for n in counts[i:i+2])
            self.assertEqual(a[:2]+a[3:], b[:2]+b[3:])
            self.assertEqual({a[2], b[2]}, set("CX" if i < 32 else "DY"))
            key = tuple(a[:2]+a[3:])
            if i < 32:
                first[key] = a[2] == "C"
            else:
                self.assertNotEqual(first[key], a[2] == "D")
        self.assertEqual(sum(first.values()), 8)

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
        self.assertEqual(p.version(False), None)
        with self.assertRaises(ValueError):
            p.version(1)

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
        for case in (dict(count_guidance=1), dict(count_guidance=True, page_guidance="retain"),
                     dict(count_guidance=True, evidence="lookup"), dict(count_guidance=True, scope_guide=True)):
            with self.assertRaisesRegex(experiments.Problem, "count guidance"):
                experiments.validate_options(None, ["q"], conditions=["mcp"], **case)
        for sites, platform in (({}, "ckan"), ({"x": 1}, "other")):
            with patch.object(experiments.netpolicy, "portal_url", return_value=("x", "")), self.assertRaisesRegex(
                    experiments.Problem, "Count guidance"):
                experiments.validate_selection(SimpleNamespace(sites=sites),
                                               [SimpleNamespace(id="q", template="row-count")],
                                               dict(platform=platform), "", ["q"], "scripted", False, "off", False,
                                               count_guidance=True)

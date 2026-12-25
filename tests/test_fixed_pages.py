"""Reduced count signatures and fixed delivery for local agent tests."""
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from opendata_agent_check.tasks import mcptool
from opendata_agent_check.workspace import pagination as p


class Fixed(unittest.TestCase):
    def test_minimal(self):
        base = Mock()
        fields = {"resource": {}, "columns": {}, "limit": {}, "offset": {}}
        menu = [dict(name="query_rows", description="rows", schema=dict(properties=fields, required=["resource"])),
                dict(name="sample_rows", description="sample", schema={})]
        before = deepcopy(menu)
        base.definitions.return_value = menu
        reference = p.CountTools(base).definitions()
        minimal = p.MinimalCountTools(base)
        reduced = minimal.definitions()
        self.assertEqual(menu, before)
        self.assertEqual(reduced[1], reference[1])
        self.assertEqual(reduced[0]["description"], reference[0]["description"])
        self.assertEqual(set(reduced[0]["schema"]["properties"]), {"resource", "limit", "offset"})
        self.assertEqual(reduced[0]["schema"]["required"], ["resource"])
        for value in ([], None, ["anything"], "*"):
            self.assertEqual(minimal.run("query_rows", dict(resource="table", columns=value), 5).refusal, mcptool.BAD)
        base.run.assert_not_called()
        args = dict(resource="table", limit=1)
        self.assertIs(minimal.run("query_rows", args, 5), base.run.return_value)
        base.run.assert_called_once_with("query_rows", args, 5)
        self.assertIsNone(p.count_version(False))
        self.assertEqual(p.count_version("minimal"), "mcp-count-minimal-v1")
        with self.assertRaises(ValueError):
            p.count_version("bad")

    def test_scope(self):
        from opendata_agent_check import compare
        from opendata_agent_check.workspace import experiments as e
        for method, mode in [(["alone"], False), (["fetch"], "fixed"), (["alone"], True),
                             (["mcp"], "fixed-retain"), (None, "fixed")]:
            with self.assertRaises(e.Problem):
                e.validate_options(None, ["x"], conditions=method, page_guidance=mode)
        for mode in ("fixed-pages-v1", "fixed-pages-retain-v1"):
            for methods in (["fetch"], ["alone", "mcp"], []):
                with self.assertRaisesRegex(compare.CompareError, "pagination guidance"):
                    compare._protocols(dict(conditions=dict.fromkeys(methods), questions=[], page_guidance=mode))
        with self.assertRaisesRegex(compare.CompareError, "pagination guidance"):
            compare._protocols(dict(conditions={"alone": {}}, questions=[], page_guidance=p.VERSION))

    def test_frames(self):
        from opendata_agent_check.redact import Redactor
        from opendata_agent_check.workspace import fixed_pages as f
        q = SimpleNamespace(template="minimum", inputs=dict(column="n"))
        def frames(n, value="0.25", redactor=None):
            return f.prepare(q, [dict(n="1.00") for _ in range(n-1)]+[dict(n=value)], redactor or Redactor(), True)
        self.assertEqual([x[0] for x in frames(101)], [100, 101])
        self.assertEqual([x[0] for x in frames(300)], [100, 200, 300])
        for size, value in [(301, 0), (100, 1), (101, None), (101, "1\ntext"), (101, True)]:
            with self.assertRaises(f.Problem):
                frames(size, value)
        for key in ("0.25", "["):
            redact = Redactor()
            redact.secrets = lambda v: "*" if v == key or v.startswith(key) and key == "[" else v
            with self.assertRaises(f.Problem):
                frames(101, redactor=redact)
        row = {}
        tools = f.Checkpoints(frames(102), row)
        for turn, stop, calls in [(1, "length", []), (2, "end", [1]), (2, "other", []), (2, "end", [])]:
            tools.checkpoint(turn, SimpleNamespace(stop=stop, calls=calls, text="ANSWER: 0.2500001"))
        self.assertEqual([x["outcome"] for x in row["fixedPages"]], ["limit", "limit", "no-answer", "wrong"])
        self.assertNotIn("0.25", str(row))

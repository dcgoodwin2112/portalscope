"""MCP observations must come from the exact profile reading and message that were sent."""
import json
import unittest
from types import SimpleNamespace

from opendata_agent_check import access, observatory, tracepage
from opendata_agent_check.observatory import data_visibility
from opendata_agent_check.redact import Redactor
from opendata_agent_check.tasks import mcp_visibility as counts, mcptool, scripted, shown
from opendata_agent_check.tasks.model import Call
from opendata_agent_check.tasks.solver import Result
from opendata_agent_check.workspace import experiments

from . import test_task_command as commands, test_task_mcp as tools


class Pages(unittest.TestCase):
    def setUp(self):
        self.header = dict(version=1, column=True, field_limit=shown.FIELD_MAX)
        self.tracker = SimpleNamespace(table="T", column="Amount", header=self.header)
        self.req = dict(trial=1, condition="mcp", seq=1, method="STDIO", status=None, sent=True,
                        truncated=False, outcome="answered", purpose="mcp:tools/call")
        self.entry = dict(trial=1, requests=[1])
        self.call = Call("a", "query_rows", dict(resource="T", limit=10, offset=0))
        self.result = mcptool.RowResult(data=json.dumps(dict(rows=[
            dict(Amount=v) for v in (False, 0, "", None)] + [dict(amount=5)])), returned=6, total=21, partial=True)

    def measure(self, result=None, owner=str):
        return counts.observe(self.tracker, self.entry, self.call, result or self.result, [self.req], Redactor(), owner)

    def test_counts(self):
        page = self.measure()
        self.assertEqual(page, dict(rows=6, rows_kept=5, total=21, partial=True, tool="query_rows", limit=10,
                                    offset=0, chars=len(self.result.data), values_kept=3, missing=1, nulls=1))
        self.assertNotIn("Amount", str(page))
        self.assertTrue(counts.preview(page)["clipped"])
        self.call = Call("b", "sample_rows", dict(resource="T"))
        sample = self.measure(mcptool.RowResult(data='{"rows": []}', returned=0))
        self.assertEqual(counts.preview(sample), dict(rows=0, rows_kept=0, scope="sample", clipped=False,
                                                     missing=0, nulls=0, values_kept=0, partial=False))
        omitted = self.measure(mcptool.RowResult(data='{"rows": [{"x": 1}]}', returned=1))
        self.assertEqual((omitted["values_kept"], omitted["missing"]), (0, 1))
        self.assertFalse(counts.valid(dict(sample, offset=0), self.header, "sample_rows"))

    def test_guard(self):
        self.assertIsNotNone(self.measure())
        self.assertIsNone(self.measure(Result(data=self.result.data)))
        self.assertIsNone(self.measure(mcptool.RowResult(data=self.result.data, returned=6, error=True)))
        self.assertIsNone(self.measure(owner=lambda s: s.replace("Amount", "masked")))
        self.assertIsNone(self.measure(owner=lambda s: "masked" if s == "21" else s))
        for obj, key, bad in ((self.call.arguments, "resource", "U"), (self.req, "trial", 2),
                              (self.req, "purpose", "mcp:tools/list"), (self.req, "sent", False),
                              (self.req, "truncated", True), (self.req, "status", 500),
                              (self.req, "outcome", "error"), (self.req, "condition", "fetch"),
                              (self.entry, "requests", [2])):
            old = obj[key]
            obj[key] = bad
            self.assertIsNone(self.measure(), key)
            obj[key] = old
        for key, bad in (("tool", "sample_rows"), ("total", True), ("rows", 4), ("values_kept", 4),
                         ("nulls", -1), ("partial", 0), ("secret", "x"), ("chars", 30000)):
            self.assertFalse(counts.valid(self.measure() | {key: bad}, self.header, "query_rows"), key)

    def test_workspace(self):
        trial = dict(question="q", condition="mcp", attempt=1, turns=2, tool_calls=1, outcome="correct")
        tasks = dict(admission=[dict(id="q", status="asked")], conditions=dict(mcp=dict(available=True),
                     fetch=dict(available=True)), skipped=[], trials=[trial, dict(trial, condition="fetch", outcome="wrong")])
        call = dict(self.entry, tool="query_rows", call=1, turn=1, data=True, clipped=False, chars=len(self.result.data),
                    shown=True, state="returned", mcp_page=self.measure())
        path = dict(trial=1, number=1, condition="mcp", attempt=1, turns=2, calls=[call], coverageHeader=self.header)
        view = dict(questions=[dict(id="q", fields=dict(column="Amount"))], tasks=tasks, journeys=[path, None])
        record = dict(settings=dict(conditions=["fetch", "mcp"], attempts=1, model="scripted"), requests=[self.req],
                      view=view, state="finished")
        def read():
            return experiments.mcp_visibility(record)
        self.req["seq"] = 8
        call["requests"] = [8]
        self.assertEqual(read()["confirmed"], 1)
        self.assertEqual(read()["withValues"], 1)
        summary = experiments.access_summary(record)
        preview = summary["changes"][0]["alternative"]["previews"][0]
        self.assertEqual(preview, dict(counts.preview(call["mcp_page"]), tool="query_rows", call=1))
        text = " ".join(access.inspect(summary))
        for word in ("3 tracked values", "server marked partial", "21 total", "clipped"):
            self.assertIn(word, text)
        for obj, key, bad in ((path, "number", 2), (path, "attempt", 2), (call, "trial", 3),
                              (call, "requests", []), (call, "state", "error"), (call, "chars", 0),
                              (self.req, "trial", 2), (self.req, "purpose", "mcp:initialize"), (call, "clipped", True),
                              (self.header, "column", False), (call, "mcp_page", None)):
            old = obj[key]
            obj[key] = bad
            self.assertIsNone(read(), key)
            obj[key] = old
        for key, value in (("turn", 2), ("shown", False)):
            old = call[key]
            call[key] = value
            self.assertEqual(read()["confirmed"], 0)
            self.assertFalse(experiments.access_summary(record)["changes"][0]["alternative"]["previews"])
            call[key] = old

    def test_excerpt(self):
        page = self.measure()
        from opendata_agent_check.tasks.trace import TEXT
        note = ("The server answered. 5 of the 6 rows it returned are shown: the rest did not fit. Ask for fewer."
                " It gives a total of 21. It says its answer is partial.")
        entry = dict(note=note, data=self.result.data, arguments=json.dumps(self.call.arguments))
        self.assertTrue(counts.matches(page, entry, TEXT))
        duplicate = note.replace("answered.", "answered. It gives a total of 5.")
        self.assertFalse(counts.matches(page, dict(entry, note=duplicate), TEXT))
        self.assertFalse(counts.matches(dict(page, chars=page["chars"]+1), entry, TEXT))
        self.assertFalse(counts.matches(dict(page, rows_kept=4, rows=4), entry, TEXT))
        self.assertFalse(counts.matches(dict(page, missing=2, values_kept=2), entry, TEXT))
        self.assertFalse(counts.matches(page, dict(entry, data='{"rows": []}'), TEXT))
        self.assertTrue(counts.matches(page, dict(entry, data=entry["data"][:20], cut=["data"]), 20))
        self.assertFalse(counts.matches(page, dict(entry, data=entry["data"][:20]), 20))

    def test_sessions(self):
        from opendata_agent_check.workspace.journey import Journey
        journey = Journey(None, None, None)
        journey.also(lambda t: t.replace("First", ""))
        journey.also(lambda t: t.replace("Second", ""))
        self.assertEqual(journey.clean_session("FirstSecond"), "")

    def test_formatter(self):
        fake = tools.walk_tools()
        rows = [{"n": n, "text": "x" * 300} for n in range(100)]
        fake[3]["handler"] = lambda args: tools._text({"results": rows, "total_rows": 100})
        site = tools.Base("setUp")
        self.addCleanup(site.doCleanups)
        site.start(tools=fake)
        result = site.run_tool("query_rows", resource=tools.R1, limit=100)
        self.tracker.column = "n"
        page = self.measure(result)
        self.assertEqual(page["rows"], 100)
        self.assertEqual(page["values_kept"], len(json.loads(result.data)["rows"]))
        self.assertLess(page["rows_kept"], 100)
        site.tools._clean = lambda text: "MASKED" if text == "12" else text
        masked = site.run_tool("query_rows", resource=tools.R1, limit=100)
        self.assertNotIsInstance(masked, mcptool.RowResult)

    def test_replay(self):
        for platform in ("dkan", "ckan"):
            case = commands.Command("setUp")
            case.setUp()
            self.addCleanup(case.doCleanups)
            case.start(platform)
            path = case.dir / "spec"
            path.write_text(json.dumps(dict(table_id=commands.STATIONS, column="reading")))
            call = dict(name="query_rows", arguments=dict(resource=commands.STATIONS, limit=2, offset=0))
            calls = [call]
            if platform == "dkan":
                calls += [dict(name="sample_rows", arguments=dict(resource=commands.STATIONS, limit=1)),
                          dict(name="query_rows", arguments=dict(resource=commands.STATIONS, columns=["city"], limit=2))]
            script = case.script(dict(format=scripted.FORMAT, default=[dict(calls=calls), dict(answer="7")]))
            q = case.questions(hand=[dict(text="How many stations?", kind="integer", answer=7)], generated=False)
            code = case.tasks("--provider", "scripted", "--model", script, "--trace", "--conditions", "mcp",
                              "--track-data", str(path), *case.mcp, questions=q)
            self.assertIn(code, (0, 1), case.stderr)
            view = observatory.project(task_dir=str(case.out), include_trace=True)["tasks"]
            evidence = " ".join(data_visibility.lines(view))
            self.assertIn("2 of 2 returned rows fit", evidence)
            self.assertIn("2 tracked values", evidence)
            self.assertIn("Reply recorded", evidence)
            if platform == "dkan":
                self.assertIn("Sample · 1 of 1 returned rows fit", evidence)
                self.assertIn("0 tracked values · 0 null · 2 missing", evidence)
            trace = case.out / "trace.jsonl"
            original = trace.read_text()
            lines = list(map(json.loads, original.splitlines()))
            step = next(s for s in lines if "mcp_page" in s)
            for key, bad in (("data", '{"rows": []}'), ("arguments", '{"resource":"r","limit":9}'),
                             ("note", "The server answered. It gives a total of 50.")):
                old = step[key]
                step[key] = bad
                trace.write_text("".join(json.dumps(x)+"\n" for x in lines))
                with self.assertRaises(tracepage.TraceError):
                    tracepage.read(str(case.out))
                step[key] = old
            if platform == "dkan":
                later = next(s for s in lines if s.get("name") == "sample_rows")
                step["requests"], later["requests"] = later["requests"], step["requests"]
                trace.write_text("".join(json.dumps(x)+"\n" for x in lines))
                with self.assertRaisesRegex(tracepage.TraceError, "out of order"):
                    tracepage.read(str(case.out))
                step["requests"], later["requests"] = later["requests"], step["requests"]
            step["mcp_page"]["missing"] = 2
            trace.write_text("".join(json.dumps(x)+"\n" for x in lines))
            with self.assertRaises(tracepage.TraceError):
                tracepage.read(str(case.out))
            trace.write_text(original)
            (case.out / "requests.jsonl").rename(case.out / "unlinked")
            self.assertNotIn("mcp_page", str(tracepage.read(str(case.out))["trials"]))

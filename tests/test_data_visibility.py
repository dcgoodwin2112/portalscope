"""Exercise both grant layouts through the real fetch, prompt, trace and scripted reply paths."""

import copy
import json
import re
import unittest
from unittest.mock import patch

from opendata_agent_check import tracepage
from opendata_agent_check.netpolicy import parse_url
from opendata_agent_check.redact import Redactor
from opendata_agent_check.tasks import coverage, scripted, shown
from opendata_agent_check.tasks.model import Call
from opendata_agent_check.tasks.solver import Result

from . import ckan_guidance as grants, fixtures, test_task_command as commands

TABLE = grants.RESOURCE
COLUMN = "amount_usd"
NOTE = "Awards are whole dollars. Use every award."
DKAN = "/api/1/datastore/query/" + TABLE


def response(platform, limit):
    rows, _ = grants.sample()
    if platform == "ckan":
        return dict(success=True, result=dict(resource_id=TABLE, records=[
            dict(_id=i, **row) for i, row in enumerate(rows[:limit], 1)],
            fields=[dict(id=COLUMN, info=dict(notes=NOTE))], total=len(rows), total_was_estimated=False))
    # Match the study's schema-first envelope size without needing a recording.
    doc = dict(schema={TABLE: {COLUMN: {"description": NOTE}}}, results=[])
    prefix = len(json.dumps(doc)) - 2
    doc["schema"][TABLE][COLUMN]["description"] += " " * (1003 - prefix)
    doc["results"] = [dict(row, amount_usd=str(row[COLUMN])) for row in rows[:limit]]
    query = dict(limit=limit, offset=0, resources=[TABLE], count=True, results=True, schema=True,
                 keys=True, format="json", properties=list(rows[0]), description="")
    # Reproduce the size of the query metadata after the last row, too.
    query["description"] = " " * (298 + len(str(limit)) - 2 - len(json.dumps(query)))
    doc.update(count=len(rows), query=query)
    return doc


def fetch_url(platform, limit):
    return (grants.SEARCH + "&" if platform == "ckan" else DKAN + "?") + f"limit={limit}&offset=0"


class Replay(unittest.TestCase):
    def site(self, platform):
        case = commands.Command("setUp")
        case.setUp()
        self.addCleanup(case.doCleanups)
        endpoint = DKAN if platform == "dkan" else grants.STORE

        def page(query):
            limit = int(query["limit"][0])
            if limit > 500:
                return 400, {"error": "limit"}
            return 200, response(platform, limit)

        case.start(platform, routes={endpoint: fixtures.route(page)})
        return case

    def play(self, case, name, limits, *extra, condition="fetch-guided", final=None):
        history = []
        complete = scripted.Scripted.complete

        def capture(model, system, messages, tools, tokens, **kwargs):
            history.append((system, copy.deepcopy(messages), tools, tokens))
            return complete(model, system, messages, tools, tokens, **kwargs)

        question = dict(text="What is the smallest grant in whole dollars?", kind="integer", answer=13000)
        steps = []
        for group in limits:
            batch = group if isinstance(group, tuple) else (group,)
            steps.append(dict(calls=[dict(name="fetch", arguments=dict(url=fetch_url(case.platform, n)))
                                     for n in batch], usage=[35, 15]))
        steps.append(final or dict(answer="16500", usage=[45, 10]))
        folder = case.dir / name
        with patch.object(scripted.Scripted, "complete", capture):
            code = case.tasks("--provider", "scripted", "--model", case.script(dict(format=scripted.FORMAT, default=steps)),
                              "--conditions", condition, "--trace", *extra, out=folder,
                              questions=case.questions(hand=[question], generated=False))
        self.assertIn(code, (0, 1), case.stderr)
        doc = tracepage.read(str(folder))
        trial = doc["trials"][0]
        calls = [s for s in trial["steps"] if s["kind"] == "call"]
        requests = [tuple(r.get(k) for k in ("method", "url", "purpose", "status", "bytes", "sent"))
                    for r in map(json.loads, (folder / "requests.jsonl").read_text().splitlines())]
        return history, requests, trial["result"], calls

    def test_scripted_boundaries(self):
        for platform in ("dkan", "ckan"):
            case = self.site(platform)
            history, _, trial, calls = self.play(case, "baseline", [10, 500])
            self.assertEqual(trial["outcome"], "wrong")
            self.assertEqual(len(history), 3)
            for index, limit in enumerate((10, 500), 1):
                message = history[index][1][-1]
                self.assertEqual(message["role"], "tool")
                raw = json.loads(message["text"].splitlines()[-1])
                data = json.dumps(response(platform, limit), ensure_ascii=False)
                self.assertEqual(raw, data[:shown.FIELD_MAX])
                self.assertTrue(calls[index-1]["shown"])
                self.assertNotIn("coverage", calls[index-1])
                amounts = list(re.finditer(r'"amount_usd": (?:"[0-9]+"|[0-9]+(?=,))', raw))
                if platform == "dkan":
                    self.assertEqual(len(data), 3015 if limit == 10 else 35213)
                if limit == 10:
                    self.assertEqual(len(amounts), 10)
                    self.assertEqual(len(raw), len(data))
                else:
                    self.assertEqual(len(raw), 20000)
                    self.assertEqual(len(calls[1]["data"]), 4000)
                    if platform == "dkan":
                        self.assertEqual(len(amounts), 113)
                        self.assertEqual(data.index('"13000"') + 7, 32524)
                    else:
                        self.assertEqual(len(amounts), 112)

    def options(self, case, *, column=True, guidance=False):
        path = case.dir / "data.json"
        spec = dict(table_id=TABLE)
        if column:
            spec["column"] = COLUMN
        path.write_text(json.dumps(spec))
        args = ["--track-data", str(path)]
        if guidance:
            note = case.dir / "note.json"
            note.write_text(json.dumps(dict(source="table", phrase=NOTE)))
            args += ["--track-guidance", str(note)]
        return args

    def test_tracking_parity(self):
        for platform in ("dkan", "ckan"):
            case = self.site(platform)
            baseline = self.play(case, "baseline", [10, 500])
            for mode in ("rows", "column", "both"):
                with self.subTest(platform=platform, mode=mode):
                    options = self.options(case, column=mode != "rows", guidance=mode == "both")
                    result = self.play(case, mode, [10, 500], *options)
                    self.assertEqual(result[:3], baseline[:3])
                    for i, call in enumerate(result[3]):
                        facts = call["coverage"]
                        self.assertEqual(facts["state"], "measured")
                        self.assertEqual(facts["scope"], "page")
                        self.assertEqual(facts["limit"], [10, 500][i])
                        self.assertEqual(facts["offset"], 0)
                        self.assertEqual(facts["rows"], [10, 202][i])
                        self.assertEqual(facts["total"], 202)
                        self.assertEqual(facts["total_status"], "reported")
                        self.assertEqual(facts["total_kept"], i == 0)
                        raw = json.loads(result[0][i+1][1][-1]["text"].splitlines()[-1])
                        self.assertEqual(facts["kept"], len(raw))
                        self.assertEqual(facts["length"], len(json.dumps(response(platform, [10, 500][i]))))
                        self.assertEqual(facts["rows_kept"], len(re.findall(r'"recipient_type": "[^"]+"}', raw)))
                        self.assertEqual(facts.get("applied_limit"), [10, 500][i] if platform == "dkan" else None)
                        if mode == "rows":
                            self.assertNotIn("values", facts)
                        else:
                            self.assertEqual(facts["values"], facts["rows"])
                            self.assertEqual(facts["values_kept"], [10, 113 if platform == "dkan" else 112][i])
                        self.assertEqual("observation" in call, mode == "both")
                        if mode == "both":
                            self.assertEqual(call["observation"]["match"], "located")
                        for private in (TABLE, COLUMN, NOTE, "award_id"):
                            self.assertNotIn(private, json.dumps(facts))

    def test_retry_and_delivery(self):
        case = self.site("dkan")
        options = self.options(case)
        _, _, _, calls = self.play(case, "retry", [10000, 500], *options, condition="fetch")
        self.assertEqual([c["coverage"]["state"] for c in calls], ["unavailable", "measured"])
        self.assertEqual([c["coverage"]["limit"] for c in calls], [10000, 500])
        _, _, trial, calls = self.play(case, "failed", [10], *options, final={"error": "network"})
        self.assertEqual(trial["outcome"], "provider-error")
        self.assertTrue(calls[0]["shown"])
        self.assertEqual(trial["turns"], calls[0]["turn"])
        _, _, trial, calls = self.play(case, "budget", [500] * 4, *options)
        self.assertEqual((trial["outcome"], trial["reason"]), ("limit", "data"))
        self.assertEqual([c["shown"] for c in calls], [True, True, True, False])
        self.assertEqual(calls[-1]["coverage"]["values_kept"], 113)

    def test_calls_on_same_turn_keep_separate_counts(self):
        case = self.site("ckan")
        history, _, trial, calls = self.play(case, "batch", [(10, 500)], *self.options(case),
                                              final=dict(answer="13000"))
        self.assertEqual([c["turn"] for c in calls], [1, 1])
        self.assertEqual([c["coverage"]["rows"] for c in calls], [10, 202])
        self.assertEqual([c["shown"] for c in calls], [True, True])
        self.assertEqual((trial["outcome"], len(history)), ("correct", 2))
        self.assertEqual(len({c["requests"][0] for c in calls}), 2)

    def test_failed_measurement_preserves_guidance(self):
        case = self.site("ckan")
        with patch.object(coverage.Tracker, "observe", side_effect=RuntimeError("DO-NOT-WRITE")):
            _, _, _, calls = self.play(case, "failed", [10], *self.options(case, guidance=True))
        self.assertNotIn("coverage", calls[0])
        self.assertEqual(calls[0]["observation"]["match"], "located")
        self.assertNotIn("DO-NOT-WRITE", (case.dir / "failed" / "trace.jsonl").read_text())

    def test_invalid_config_before_requests(self):
        case = self.site("dkan")
        path = case.dir / "data.json"
        for args, content in (([], b'{"table_id":"valid"}'), (["--trace"], b'{"table_id":"x","column":false}'),
                              (["--trace"], b"x" * 4097)):
            path.write_bytes(content)
            code = case.tasks("--provider", "scripted", "--model", case.script(), "--track-data", str(path),
                              *args, questions=case.questions(hand=[{}], generated=False))
            self.assertEqual(code, 2)
            self.assertIn("--track-data", case.stderr)
            if not args:
                self.assertIn("requires --trace", case.stderr)
            self.assertFalse(case.out.exists())
        self.assertEqual(case.portal.hits, [])

    def test_reader_rejects_invented_facts(self):
        case = self.site("ckan")
        self.play(case, "capture", [10], *self.options(case))
        folder = case.dir / "capture"
        path = folder / "trace.jsonl"
        lines = list(map(json.loads, path.read_text().splitlines()))
        self.assertEqual(lines[0]["data_tracking"], dict(version=1, column=True, field_limit=20000))
        for key, value in (("rows", True), ("rows_kept", 11), ("total_status", "estimated!"),
                           ("total", -1), ("missing", 5), ("length", 0), ("values_kept", 9),
                           ("kept", 1000), ("name", "private"), ("scope", "global"), ("total_kept", False),
                           ("version", 0), ("column", 1), ("field_limit", False), ("header", None)):
            with self.subTest(key=key):
                changed = copy.deepcopy(lines)
                if key == "header":
                    del changed[0]["data_tracking"]
                elif key in changed[0]["data_tracking"]:
                    changed[0]["data_tracking"][key] = value
                else:
                    next(e["coverage"] for e in changed if "coverage" in e)[key] = value
                path.write_text("".join(json.dumps(e) + "\n" for e in changed))
                with self.assertRaises(tracepage.TraceError):
                    tracepage.read(str(folder))


class Measurement(unittest.TestCase):
    def test_configuration(self):
        for bad in (b'{"table_id":"a","table_id":"b"}', b'{"table_id":"../a"}', b'{"table_id":3}',
                    b'{"table_id":"a","column":""}', b'{"table_id":"a","other":true}',
                    b'{"table_id":"a","column":"x\\ny"}', b'[]', b'\xff', b'1' * 4500):
            self.assertIsNone(coverage.configuration(bad))
        self.assertEqual(coverage.configuration(b'{"table_id":"a","column":"Grant amount"}'),
                         {"table_id": "a", "column": "Grant amount"})

    def observe(self, data, *, url=DKAN, platform="dkan", base="", **overrides):
        redactor = Redactor()
        redactor.register_secret("731429")
        note = overrides.pop("note", "HTTP 200, media type application/json.")
        origin = "https://portal.example"
        canonical, target = parse_url(origin + url if url.startswith("/") else url)
        req = dict(seq=7, trial=2, condition="fetch", sent=True, method="GET", purpose="task-fetch",
                   origin=origin, url=redactor.url(str(canonical) + target), status=200, outcome="response", truncated=False)
        req.update(overrides)
        tracker = coverage.Tracker(dict(table_id=TABLE, column=COLUMN), platform, base, parse_url(origin)[0])
        result = Result(note=note, data=data)
        return tracker.observe(dict(trial=2, requests=[7]), Call("a", "fetch", {"url": url}),
                               result, [req], "fetch", redactor)

    def test_request_scope(self):
        data = json.dumps(response("dkan", 10))
        for change in (dict(url=DKAN + "2"), dict(url=DKAN + "?limit=1&limit=2"), dict(url=DKAN + "/more"),
                       dict(url="/api/1/datastore/sql"), dict(url=DKAN, base="/data"), dict(origin="https://other"),
                       dict(seq=1), dict(trial=4), dict(condition="alone"), dict(sent=False), dict(method="POST"),
                       dict(purpose="questions"), dict(platform="ckan", url=grants.STORE + "?resource_id=other"),
                       dict(platform="ckan", url=grants.SEARCH + "&resource_id=x")):
            self.assertIsNone(self.observe(data, **change))
        page = self.observe(data, url="/data" + DKAN, base="/data")
        self.assertNotIn("limit", page)
        self.assertNotIn("offset", page)
        self.assertEqual(page["applied_limit"], 10)
        for suffix, expected in (("?conditions[0][value]=a", "filtered"), ("?group_by=region", "unknown"),
                                 ("?limit=-1", "unknown"), ("?offset=9", "page")):
            self.assertEqual(self.observe(data, url=DKAN + suffix)["scope"], expected)
        for suffix, expected in (("&filters=abcd", "filtered"), ("&distinct=true", "unknown")):
            self.assertEqual(self.observe(json.dumps(response("ckan", 10)), url=grants.SEARCH+suffix,
                                          platform="ckan")["scope"], expected)

    def test_canonical_request_and_protected_counts(self):
        data = json.dumps(response("dkan", 10))
        self.assertEqual(self.observe(data, url="https://PORTAL.EXAMPLE:443" + DKAN)["rows"], 10)
        self.assertIsNone(self.observe(data, url=DKAN + "?limit=5&limit%5B0%5D=10"))
        self.assertIsNone(self.observe(data, url=DKAN + "?limit=731429"))
        self.assertIsNone(self.observe(data, url="https://other.example" + DKAN))
        escaped = r'{"results": [], "count": "\u0037\u0033\u0031\u0034\u0032\u0039"}'
        for text in (data, escaped):
            self.assertEqual(self.observe(text, note="HTTP 200, media type text/plain.")["state"], "unknown")
        self.assertEqual(self.observe(escaped)["state"], "unknown")

    def test_unknown_bodies(self):
        data = json.dumps(response("dkan", 10))
        self.assertEqual(self.observe(data, truncated=True), dict(scope="page", state="body-cut"))
        for body in ('{"results": [{"x": NaN}]}', '{"results": [], "error": "oops"}',
                     '{"results": [], "schema": {"other": {}}}', data[:-1], '{"results": [], "results": []}', '{"results": [false]}',
                     '{"results": [{"a": 1, "a": 2}]}', '{"results": ["REDACTED"]}', "[]", None):
            self.assertEqual(self.observe(body), dict(scope="page", state="unknown"))
        for bad in (dict(success=False), dict(success=True, result=dict(resource_id="wrong", records=[]))):
            self.assertEqual(self.observe(json.dumps(bad), platform="ckan", url=grants.SEARCH)["state"], "unknown")

    def test_totals_and_empty_page(self):
        self.assertEqual(self.observe('{"results": []}')["total_status"], "missing")
        self.assertEqual(self.observe('{"results": [], "count": "0"}')["total"], 0)
        for total in (True, -1, 10**16, None, 0):
            facts = self.observe(json.dumps(dict(count=total, results=[{}])))
            self.assertEqual(facts["total_status"], "inconsistent")
        doc = response("ckan", 10)
        doc["result"]["total_was_estimated"] = True
        facts = self.observe(json.dumps(doc), url=grants.SEARCH, platform="ckan")
        self.assertEqual(facts["total_status"], "estimated")
        self.assertTrue(facts["total_kept"])

    def test_structural_boundaries(self):
        for value in (12345, -1.257e-15, '👓 "hello" \\ } ]', "value\nline"):
            rows = [{COLUMN: None}, {"nested": {COLUMN: 5}}, {COLUMN: value, "other": "later"}]
            data = json.dumps(dict(count=3, results=rows), ensure_ascii=False)
            end = data.index(', "other"')
            for delta in (-1, 0):
                with patch.object(shown, "FIELD_MAX", end + delta):
                    facts = self.observe(data)
                self.assertEqual((facts["rows"], facts["rows_kept"]), (3, 2))
                self.assertEqual((facts["missing"], facts["nulls"], facts["values"]), (1, 1, 1))
                self.assertEqual(facts["values_kept"], delta + 1)
                self.assertTrue(facts["total_kept"])

    def test_trace_owner_masks(self):
        from types import SimpleNamespace
        from opendata_agent_check.mcpclient import McpClient
        from opendata_agent_check.tasks.trace import Trace
        from opendata_agent_check.tasks.visibility import Tracker

        origin = parse_url("https://portal.example")[0]
        for session in ("731429", "fetch", "10", "unrelated"):
            with self.subTest(session=session):
                redactor = Redactor()
                client = McpClient(None, redactor)
                client._remember(session)
                url = DKAN + "?limit=10"
                req = dict(seq=1, trial=1, condition="fetch", sent=True, method="GET", purpose="task-fetch",
                           origin=str(origin), url=str(origin) + url, status=200, outcome="response", truncated=False)
                tracker = coverage.Tracker(dict(table_id=TABLE), "dkan", "", origin)
                notes = Tracker(dict(source="table", control=True), "dkan", "")
                trace = Trace(redactor, SimpleNamespace(entries=[req]), tracker=notes, data_tracker=tracker)
                trace.also(client.without_sessions)
                trace.asked(1, 1, "fetch", 1, SimpleNamespace(sentence="Awards", fields=[]))
                result = Result(note="HTTP 200, media type application/json.", data='{"results": [], "count": 731429}')
                entry = trace.ran(1, 1, Call("a", "fetch", {"url": url}), result, 0)
                self.assertFalse(trace.failed)
                self.assertEqual("observation" in entry, session != "fetch")
                self.assertEqual("coverage" in entry, session == "unrelated")

"""A fixture-only Digital Twin. Tampering must never turn unverified data into highlighted rows."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from opendata_agent_check import observatory
from opendata_agent_check.observatory import twin

from . import guidance_demo
from .test_cli import run
from .test_observatory import payload


class Grants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name) / "demo"
        guidance_demo.demo(cls.root)

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        for name in ("trace.jsonl", "requests.jsonl", "results.json"):
            (self.folder / name).write_bytes((self.root / "run" / name).read_bytes())
        self.file = self.folder / "source.json"
        self.source = json.loads((self.root / "grant-source.json").read_text())
        self.events = list(map(json.loads, (self.folder / "trace.jsonl").read_text().splitlines()))
        self.log = list(map(json.loads, (self.folder / "requests.jsonl").read_text().splitlines()))

    def view(self):
        self.file.write_text(json.dumps(self.source))
        return observatory.project(None, self.folder, True, self.file)["tasks"]

    def unavailable(self, reason=None):
        view = self.view()
        self.assertEqual(set(view["twin"]), {"reason"})
        if reason:
            self.assertIn(reason, view["twin"]["reason"])
        self.assertTrue(view["rows"][0]["replay"]["calls"])
        self.assertTrue(all("sourceCalls" not in row for row in view["rows"]))

    def rebind(self):
        # A self-consistent set of files is still required to agree on the evidence.
        log = self.folder / "requests.jsonl"
        log.write_text("".join(json.dumps(r)+"\n" for r in self.log))
        self.events[0]["requests_sha256"] = hashlib.sha256(log.read_bytes()).hexdigest()
        trace = self.folder / "trace.jsonl"
        trace.write_text("".join(json.dumps(e)+"\n" for e in self.events))
        self.source["trace_sha256"] = hashlib.sha256(trace.read_bytes()).hexdigest()

    def test_verified_counts_and_links(self):
        view = self.view()
        t = view["twin"]
        self.assertEqual([t[k] for k in ("awards", "distinct", "page", "pageDistinct", "singles")], [202, 200, 100, 100, 198])
        self.assertEqual([(p["amount"], [a["row"] for a in p["awards"]]) for p in t["pairs"]],
                         [(439250, [108, 173]), (590750, [119, 153])])
        for r in view["rows"]:
            calls = r["sourceCalls"]
            self.assertEqual(calls[0]["query"], "page" if r["condition"] == "fetch-guided" else "all")
            self.assertEqual([x["seq"] for x in calls], [c["requests"][0]["seq"] for c in r["replay"]["calls"]])
            if r["question"] == 1:
                self.assertEqual(calls[1]["query"], "distinct")
        self.assertEqual(t, payload((self.root / "twin.html").read_text())["tasks"]["twin"])
        self.assertNotIn("G-2025-0202", json.dumps(view))
        self.assertNotIn("trace_sha256", json.dumps(view))
        self.assertNotIn("twin", payload((self.root / "guidance.html").read_text())["tasks"])

    def test_opt_in_cli_and_static(self):
        page = self.folder / "private.html"
        self.view()
        args = ["observe", "--tasks", str(self.folder), "--grant-source", str(self.file), "--out", str(page)]
        self.assertEqual(run(args)[0], 2)
        self.assertFalse(page.exists())
        code, out, _ = run(args + ["--include-trace"])
        self.assertEqual(code, 0)
        self.assertEqual(page.stat().st_mode & 0o777, 0o600)
        expected = twin.summary(self.view()["twin"])
        self.assertIn(expected, out)
        self.assertIn(expected, page.read_text().split("</noscript>")[0])
        self.assertEqual(run(args + ["--include-trace"])[0], 2)
        self.assertNotIn("twin", observatory.project(None, self.folder, True)["tasks"])

    def test_version_order_resource_and_recording(self):
        for key, target in (("order", "order"), ("resource", "resource"), ("trace_sha256", "recording"),
                            ("format", "format")):
            original = self.source[key]
            self.source[key] = "wrong"
            with self.subTest(key=key):
                self.unavailable(target)
            self.source[key] = original
        self.source["rows"].reverse()
        self.unavailable("version")
        self.source["rows"].reverse()
        self.source["rows"][-1]["amount_usd"] = 1
        self.unavailable("version")

    def test_malformed_source_is_not_echoed(self):
        for raw in (b'{"format":1,"format":2}', b'{"url":"</script>PRIVATE"}', b'[', b'\xff', b' '*(twin.MAX_SOURCE+1)):
            self.file.write_bytes(raw)
            view = observatory.project(None, self.folder, True, self.file)
            self.assertEqual(set(view["tasks"]["twin"]), {"reason"})
            self.assertNotIn("PRIVATE", observatory.render(view))
        self.source["rows"][107]["region"] = "</script>PRIVATE"
        self.unavailable("version")
        self.assertNotIn("PRIVATE", json.dumps(self.view()))

    def test_missing_log_or_wrong_query(self):
        entries = self.source["requests"]
        original = entries[0].copy()
        for entry in (dict(original, query="distinct"), dict(original, seq=True), entries[1], dict(original, private="x")):
            entries[0] = entry
            self.unavailable()
        entries[0] = original
        entries.pop()
        self.unavailable()
        (self.folder / "requests.jsonl").rename(self.folder / "hidden")
        self.unavailable("request log")

    def test_inconsistent_trace_and_transport(self):
        row = next(e for e in self.events if e["kind"] == "call")
        log = self.log[row["requests"][0]-1]
        before = log.copy()
        for key, value in (("bytes", 0), ("origin", "unrelated"), ("truncated", True), ("url", log["url"].replace("limit=100&", "limit=99&"))):
            log[key] = value
            self.rebind()
            self.unavailable()
            log.update(before)
        data = row["data"]
        row["data"] = data.replace("G-2025-0001", "G-2025-0002")
        self.rebind()
        self.unavailable()
        row["data"] = data
        last = next(e for e in self.events if e.get("observation", {}).get("distinct"))
        last["data"] = last["data"].replace('"total": 200', '"total": 202')
        self.rebind()
        self.unavailable()

    def test_reserialized_snapshot_and_conflicting_grade(self):
        self.source = json.loads(json.dumps(self.source, sort_keys=True))
        self.assertEqual(self.view()["twin"]["distinct"], 200)
        path = self.folder / "results.json"
        doc = json.loads(path.read_text())
        doc["tasks"]["questions"][1]["fingerprint"] = "a"*64
        path.write_text(json.dumps(doc))
        self.events[0]["results_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.rebind()
        self.unavailable("grade")

    def test_stale_question_or_decline(self):
        path = self.folder / "results.json"
        doc = json.loads(path.read_text())
        for stale in (True, False):
            doc["tasks"]["questions"][1]["status"] = "stale" if stale else "asked"
            doc["tasks"]["trials"][0]["declined"] = not stale
            next(e for e in self.events if e["kind"] == "end")["declined"] = not stale
            path.write_text(json.dumps(doc))
            self.events[0]["results_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            self.rebind()
            self.unavailable()

    def test_short_response(self):
        row = next(e for e in self.events if e["kind"] == "call")
        log = self.log[row["requests"][0]-1]
        log["bytes"] = 4000
        row["observation"].update(length=4000, kept=4000, start=100, end=110)
        self.rebind()
        self.unavailable()

    def test_contradictory_reply(self):
        next(e for e in self.events if e.get("stop") == "end")["text"] = "NO ANSWER"
        self.rebind()
        self.unavailable()

    def test_wrong_answer_link(self):
        next(e for e in self.events if e.get("stop") == "end")["text"] = "ANSWER: 200"
        next(e for e in self.events if e["kind"] == "end")["answer"] = "200"
        self.rebind()
        self.unavailable()

    def test_query_projection_conflict(self):
        last = next(e for e in self.events if e.get("observation", {}).get("distinct"))
        data = json.loads(last["data"])
        data["result"]["fields"][0]["id"] = "region"
        last["data"] = json.dumps(data)
        self.rebind()
        self.unavailable()
        data["result"]["fields"][0]["id"] = "amount_usd"
        data["result"]["sort"] = "amount_usd desc"
        last["data"] = json.dumps(data)
        self.rebind()
        self.unavailable()

    def test_missing_source_and_conflicting_question(self):
        view = observatory.project(None, self.folder, True, self.file)["tasks"]
        self.assertIn("missing", view["twin"]["reason"])
        for e in self.events:
            if e["kind"] == "asked" and e["question"] == 2:
                e["fields"].append(dict(label="column", value="amount_usd"))
        self.rebind()
        self.unavailable()

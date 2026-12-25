"""The Observatory consumes saved results offline, even when the input is hostile."""

import base64
import hashlib
import json
import re
import stat
import unittest
from unittest import mock

from opendata_agent_check import observatory, tracepage

from . import test_task_command as commands
from .test_cli import run


def payload(page):
    return json.loads(page.split('<script id="run" type="application/json">')[1].split("</script>")[0])


class Observatory(unittest.TestCase):
    def fixture(self, platform="ckan", routes=None):
        site = commands.Command("setUp")
        site.setUp()
        self.addCleanup(site.doCleanups)
        site.start(platform, routes=routes)
        self.out = site.dir / "observe.html"
        self.checks = site.dir / "checks"
        code, _, err = run(["check", site.base + "/", "--allow-private", "--interval", "0",
                            "--out", str(self.checks)])
        self.assertIn(code, (0, 1), err)
        return site

    def export(self, *args):
        code, _, err = run(["observe", *map(str, args), "--out", str(self.out)])
        self.assertEqual(code, 0, err)
        return self.out.read_text()

    def test_check_and_task_counts_match_fixtures(self):
        for platform in ("ckan", "dkan"):
            with self.subTest(platform=platform):
                site = self.fixture(platform)
                self.assertEqual(site.tasks("--provider", "scripted", "--model", site.script(), *site.mcp), 0)
                page = self.export("--checks", self.checks, "--tasks", site.out)
                self.assertIn("<title>PortalScope · AI Agent Observatory</title>", page)
                header = page.split('<div class="tabs"', 1)[0].split('<div class="brand">')[1]
                self.assertIn("PortalScope", header)
                self.assertIn("AI Agent Observatory", header)
                data = payload(page)
                checks = json.loads((self.checks / "results.json").read_text())
                self.assertEqual(data["checks"]["platform"], platform)
                self.assertEqual([r["status"] for r in data["checks"]["rows"]], [r["status"] for r in checks["findings"]])
                self.assertEqual(data["checks"]["sample"]["size"], len(checks["sample"]["datasets"]))
                tasks = site.document()["tasks"]
                self.assertEqual(len(data["tasks"]["rows"]), len(tasks["trials"]))
                for col in data["tasks"]["conditions"]:
                    for key in ("correct", "completed", "wrong", "skipped", "ungraded"):
                        self.assertEqual(col[key], tasks["counts"][col["name"]][key])

    def test_independent_inputs_and_coverage(self):
        blocked = (200, {"Content-Type": "text/plain"}, b"User-agent: *\nDisallow: /api/\n")
        self.fixture(routes={"/robots.txt": blocked})
        view = payload(self.export("--checks", self.checks))
        self.assertNotIn("tasks", view)
        self.assertTrue(any(r["status"] == "not-tested" and r["reason"] == "robots-disallowed"
                            for r in view["checks"]["rows"]))

    def test_summary_never_invents_a_route(self):
        site = self.fixture()
        self.assertEqual(site.tasks("--provider", "scripted", "--model", site.script(), "--trace"), 0)
        (site.out / "trace.jsonl").write_text("not even a trace")
        page = self.export("--tasks", site.out)
        view = payload(page)
        self.assertNotIn("checks", view)
        self.assertNotIn("sentence", view["tasks"]["questions"][0])
        self.assertNotIn("replay", view["tasks"]["rows"][0])
        self.assertNotIn(site.document()["tasks"]["questions"][0]["id"], page)
        self.assertIn("scripted", view["tasks"]["model"].values())

    def test_rejects_invalid_input_without_output(self):
        self.fixture()
        for args in ([], ["--tasks", str(self.checks)], ["--checks", "missing"]):
            self.assertEqual(run(["observe", *args, "--out", str(self.out)])[0], 2)
            self.assertFalse(self.out.exists())
        with mock.patch.object(tracepage, "PAGE_BYTES", 100):
            self.assertEqual(run(["observe", "--checks", str(self.checks), "--out", str(self.out)])[0], 2)
            self.assertFalse(self.out.exists())
        (self.checks / "results.json").write_text('{"credential": "CANARY"}')
        code, _, err = run(["observe", "--checks", str(self.checks), "--out", str(self.out)])
        self.assertEqual(code, 2)
        self.assertNotIn("CANARY", err)
        self.assertFalse(self.out.exists())

    def test_payload_is_inert_and_minimal(self):
        self.fixture()
        path = self.checks / "results.json"
        document = json.loads(path.read_text())
        item = document["findings"][0]
        item["summary"] = '</script><img src=x> & "password":"CANARY"'
        item["evidence"]["hidden"] = "NOT_FOR_DISPLAY"
        path.write_text(json.dumps(document))
        page = self.export("--checks", self.checks)
        self.assertNotIn("<img", page)
        self.assertIn("</script>", payload(page)["checks"]["rows"][0]["summary"])
        for forbidden in ("NOT_FOR_DISPLAY", "CANARY", "unsafe-inline", ".innerHTML", "eval("):
            self.assertNotIn(forbidden, page)
        for tag in ("style", "script"):
            source = re.search(f"<{tag}>(.*?)</{tag}>", page, re.S)[1]
            digest = base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{digest}'", page)
        for part in ("default-src", "base-uri", "form-action", "connect-src"):
            self.assertIn(part + " 'none'", page)

    def test_quoted_query_and_hidden_characters(self):
        self.assertEqual(observatory.clean("/api?limit=321"), "/api?REDACTED")
        for value in ('https://example.invalid/private?api_key="CANARY"', '/private?api_key="CANARY"', "CAN\u200bARY"):
            self.assertNotIn("CANARY", observatory.clean(value))

    def test_consistent_counts_and_judge_estimate(self):
        site = self.fixture()
        self.assertEqual(site.tasks("--provider", "scripted", "--model", site.script()), 0)
        doc = site.document()
        trial = doc["tasks"]["trials"][0]
        trial.update(judge_requests=1, judge_tokens_estimated=90, usage_estimated=True)
        row = observatory.tasks(doc)["rows"][0]
        self.assertEqual(row["tokens_estimated"], 90)
        self.assertEqual(row["requests"], trial["requests"] + 1)
        doc["tasks"]["counts"]["fetch"]["correct"] = 999
        with self.assertRaises(ValueError):
            observatory.tasks(doc)

    def test_private_exclusive_output(self):
        self.fixture()
        page = self.export("--checks", self.checks)
        self.assertEqual(stat.S_IMODE(self.out.stat().st_mode), 0o600)
        link = self.out.with_suffix(".link")
        link.symlink_to(self.out)
        for dest in (self.out, link):
            self.assertEqual(run(["observe", "--checks", str(self.checks), "--out", str(dest)])[0], 2)
            self.assertEqual(self.out.read_text(), page)

    def recorded(self, stop=False):
        site = self.fixture()
        call = {"name": "fetch", "arguments": {"url": "/"}}
        refused = {"name": "fetch", "arguments": {"url": "https://elsewhere.test/REFUSED-CANARY"}}
        steps = [{"calls": [call] * 9 if stop else [call, refused]}, {"answer": "red"}]
        script = site.script(dict(commands.SCRIPT, default=steps))
        code = site.tasks("--provider", "scripted", "--model", script, "--trace", "--conditions", "fetch",
                          questions=site.questions(hand=[{}], generated=False))
        self.assertEqual(code, 0, site.stderr)
        self.task_dir = site.out
        self.trace = site.out / "trace.jsonl"
        self.events = [json.loads(line) for line in self.trace.read_text().splitlines()]
        self.args = ["--tasks", str(site.out), "--include-trace"]

    def rewrite(self, events):
        self.trace.write_text("".join(json.dumps(event) + "\n" for event in events))

    def test_replay_groups_calls_and_keeps_only_display_evidence(self):
        self.recorded()
        log = self.task_dir / "requests.jsonl"
        requests = [json.loads(line) for line in log.read_text().splitlines()]
        for req in requests:
            req["url"] = "https://example.invalid/URL-CANARY"
            req["headers"] = {"private": "HEADER-CANARY"}
        log.write_text("".join(json.dumps(req) + "\n" for req in requests))
        self.events[0]["requests_sha256"] = hashlib.sha256(log.read_bytes()).hexdigest()
        ran = next(e for e in self.events if e["kind"] == "call")
        ran.update(data='</script><img src=x> {"password":"DATA-CANARY"}', cut=["data"])
        self.rewrite(self.events)
        with mock.patch("opendata_agent_check.compare.load", side_effect=AssertionError("second read")):
            page = self.export(*self.args)
        for value in ("REFUSED-CANARY", "URL-CANARY", "HEADER-CANARY", "DATA-CANARY", "<img"):
            self.assertNotIn(value, page)
        view = payload(page)["tasks"]
        self.assertEqual(view["questions"][0]["sentence"], commands.HAND["text"])
        replay = view["rows"][0]["replay"]
        first, second = replay["calls"]
        self.assertEqual((first["state"], first["shown"], second["state"]), ("ran", True, "refused"))
        self.assertEqual((first["number"], second["number"], first["turn"], second["turn"]), (1, 2, 1, 1))
        self.assertEqual(first["requests"][0]["status"], 200)
        self.assertIn("[truncated]", first["data"])
        self.assertNotIn("arguments", second)
        self.assertEqual(replay["answer"], "red")
        self.assertNotIn(commands.HAND["answer"], json.dumps(view))

    def test_returned_but_never_delivered(self):
        self.recorded(stop=True)
        row = payload(self.export(*self.args))["tasks"]["rows"][0]
        calls = row["replay"]["calls"]
        self.assertEqual((row["outcome"], row["tool_calls"], calls[-1]["state"]), ("limit", 8, "stopped"))
        self.assertTrue(all(c["state"] == "ran" and c["shown"] is False for c in calls[:-1]))

    def test_file_and_trial_cuts_and_missing_requests(self):
        self.recorded()
        (self.task_dir / "requests.jsonl").unlink()
        view = observatory.project(None, self.task_dir, True)["tasks"]
        self.assertFalse(view["log"])
        first = view["rows"][0]["replay"]["calls"][0]
        self.assertEqual(first["requests"], [])
        self.assertIsNone(first["note"])
        for events in (self.events[:1], self.events[:3], self.events[:4]):
            self.rewrite(events + [{"kind": "cut", "why": "size"}])
            view = observatory.project(None, self.task_dir, True)["tasks"]
            self.assertTrue(view["cut"])
            self.assertEqual(len(view["rows"]), 1)
            replay = view["rows"][0].get("replay")
            if len(events) == 1:
                self.assertIsNone(replay)
            else:
                self.assertTrue(replay["cut"])
                self.assertEqual(len(replay["calls"]), len(events) - 3)
        self.rewrite(self.events[:4] + [{"kind": "cut", "why": "trial", "trial": 1}, self.events[-1]])
        view = observatory.project(None, self.task_dir, True)["tasks"]
        self.assertFalse(view["cut"])
        self.assertTrue(view["rows"][0]["replay"]["cut"])
        self.assertEqual(view["rows"][0]["replay"]["answer"], "red")

    def test_mixed_files_and_invalid_call_order_fail_closed(self):
        self.recorded()
        call = next(e for e in self.events if e["kind"] == "call")
        call["call"] = 10**9
        self.rewrite(self.events)
        code, _, err = run(["observe", *self.args, "--out", str(self.out)])
        self.assertIn("Private export", err)
        self.assertEqual(code, 2)
        self.assertFalse(self.out.exists())
        call["call"] = 1
        self.rewrite(self.events)
        for name in ("requests.jsonl", "results.json"):
            path = self.task_dir / name
            original = path.read_bytes()
            path.write_bytes(original + b"\n")
            self.assertEqual(run(["observe", *self.args, "--out", str(self.out)])[0], 2)
            self.assertFalse(self.out.exists())
            path.write_bytes(original)
        self.assertEqual(run(["observe", "--include-trace", "--checks", str(self.checks), "--out", str(self.out)])[0], 2)
        self.assertFalse(self.out.exists())

    def test_nested_secrets_and_unverified_dispatch_are_masked(self):
        from opendata_agent_check.observatory.replay import event
        for value in ('/private?api_key="a SECRET-CANARY"', '/private?api_key= "SECRET-CANARY"',
                      json.dumps({"text": '{"password":"SECRET-CANARY"}'}), 'search?q=a"SECRET-CANARY'):
            self.assertNotIn("SECRET-CANARY", observatory.clean(value))
        call = dict(turn=1, call=1, name="fetch", state="ran", requests=[4], shown=False, error=True,
                    arguments='{"url":"/UNSENT-CANARY"}')
        for log in (None, {4: dict(sent=False, method="GET", status=None, outcome="robots")}):
            self.assertNotIn("UNSENT-CANARY", json.dumps(event(call, log)))
        self.assertNotIn("UNSENT-CANARY", json.dumps(event(dict(call, requests=[]), {})))

    def test_unmarked_gaps_and_contradictory_delivery_are_rejected(self):
        self.recorded()
        for changed in ([dict(e, judged=True) if e["kind"] == "end" else e for e in self.events],
                        [dict(e, state="stopped") if e.get("state") == "refused" else e for e in self.events],
                        self.events[:2] + self.events[-1:],
                        [e for e in self.events if e.get("call") != 2],
                        [dict(e, shown=False) if e.get("state") == "ran" else e for e in self.events],
                        [dict(e, turn=99) if e.get("turn") == 2 else e for e in self.events]):
            self.rewrite(changed)
            with self.assertRaises(tracepage.TraceError):
                observatory.project(None, self.task_dir, True)

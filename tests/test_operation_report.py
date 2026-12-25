"""Exercise the two disclosure levels of the aggregate Observatory."""
import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from opendata_agent_check import tracepage
from opendata_agent_check.tasks import paths
from .aggregate_paths import record
from .test_cli import run
from .test_observatory import payload


class OperationReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.dirs = {p: record(Path(tmp.name) / p, p) for p in paths.TABLES}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "paths.html"

    def export(self, *args):
        code, text, warning = run([*map(str, args), "--out", str(self.out)])
        self.assertEqual(code, 0, warning)
        self.assertEqual(self.out.stat().st_mode & 0o777, 0o600)
        page = self.out.read_text()
        self.assertIn("connect-src 'none'", page)
        for tag in ("script", "style"):
            src = page.split("<"+tag+">")[1].split("</"+tag+">")[0]
            digest = base64.b64encode(hashlib.sha256(src.encode()).digest()).decode()
            self.assertIn(tag+"-src 'sha256-"+digest+"'", page)
        self.assertIn("function renderOperations()", page)
        self.assertIn("correct of scheduled", page.split("</noscript>")[0])
        return payload(page), text, warning

    def test_summary_matches_cli_and_excludes_recordings(self):
        dirs = self.dirs["ckan"]
        args = [word for setup, path in dirs.items() for word in ("--"+setup, path)]
        data, text, warning = self.export("agent-paths", *args, "--json")
        self.assertEqual(data, {"operations": json.loads(text)})
        self.assertEqual(data["operations"], paths.analyze(dirs))
        self.assertFalse(warning)
        for token in ("127.0.0.1", paths.TABLES["ckan"], "amount_usd", "991500", "ANSWER:", "SELECT ", "/api/"):
            self.assertNotIn(token, self.out.read_text())
        self.assertEqual(run(["agent-paths", *map(str, args), "--out", str(self.out)])[0], 2)
        self.assertEqual(data, payload(self.out.read_text()))

    def test_two_maximums_and_unconfirmed_minimum(self):
        report = paths.analyze(self.dirs["dkan"])
        maximums = [s for s in report["schedules"] if s["operation"] == "maximum"]
        self.assertEqual([s["table_id"] for s in maximums], ["supplied", "withheld"])
        self.assertEqual([s["question"] for s in maximums], [4, 6])
        group = next(s for s in report["schedules"] if s["operation"] == "minimum")
        self.assertEqual({k: v for k, v in group["sides"][-1].items() if k != "quality"},
                         dict(setup="tools", correct=0, scheduled=1, confirmed=0, unknown=1))
        self.assertEqual(group["sides"][-1]["quality"]["facts"]["unknown"], 1)
        self.assertEqual(group["sides"][0]["confirmed"], 1)
        self.assertEqual(group["sides"][0]["correct"], 1)
        text = paths.render(report)
        self.assertIn("retry true", text)
        self.assertIn("metadata ID turn 2", text)
        self.assertIn("0/1 correct of scheduled", text)

    def test_replay_matches_same_snapshot(self):
        runs = self.dirs["dkan"]
        dirs = {k: runs[k] for k in ("native", "tools")}
        with patch.object(tracepage, "read", wraps=tracepage.read) as read:
            data, text, warning = self.export("observe", "--include-trace", "--tasks", dirs["native"],
                                              "--agent-paths", "native", "--after-tasks", dirs["tools"],
                                              "--after-paths", "tools")
            self.assertEqual(read.call_count, 2)
        self.assertIn("sensitive", warning)
        self.assertEqual(data["operations"], paths.analyze(dirs))
        self.assertIn(paths.render(data["operations"]), text)
        for item in data["operations"]["trials"]:
            view = data["replays"][item["setup"]]
            self.assertTrue(view["trace"])
            row = next(r for r in view["rows"] if (r["question"], r["attempt"]) == (item["question"], item["attempt"]))
            for key in ("requests", "tokens_in", "tokens_out", "estimated", "tokens_estimated"):
                self.assertEqual(item[key], row[key])
            self.assertEqual(item["grade"], row["outcome"])
            self.assertEqual(item["calls"], row["tool_calls"])
            self.assertEqual(item["portal_requests"], sum(int(r["sent"]) for c in row["replay"]["calls"] for r in c["requests"]))
            self.assertIn("scripted completions", paths.detail(item, True))
            self.assertIn("model requests", paths.detail(item, False))

    def test_no_trace_or_missing_costs(self):
        data, _, _ = self.export("agent-paths", "--guided", self.dirs["ckan"]["guided"] / "results.json")
        for row in data["operations"]["trials"]:
            self.assertIsNone(row["portal_requests"])
            self.assertIsNone(row["delivered"])
            self.assertIsNone(row["first_choice"])
            self.assertIn("unknown portal requests", paths.detail(row, True))
        row = paths.measure("ckan", "", "native", dict(question=2, attempt=1, outcome="skipped"),
                            None, None, ("average", False, None))
        for name in ("requests", "portal_requests", "tokens_estimated", "tokens_in", "tokens_out", "calls"):
            self.assertIsNone(row[name])
        self.assertEqual(paths.schedules([row])[0]["sides"][0]["scheduled"], 1)

    def test_explicit_disclosure_and_setup(self):
        a, b = self.dirs.values()
        base = ["observe", "--tasks", str(a["guided"]), "--agent-paths", "guided"]
        after = ["--after-paths", "tools", "--after-tasks", str(a["tools"])]
        for flags in [base, base + after,
                      base + ["--include-trace", "--after-tasks", str(a["guided"]), "--after-paths", "guided"], base + ["--include-trace", "--after-paths", "tools"],
                      base + ["--include-trace", "--change", "other"] + after,
                      base + ["--include-trace", "--after-tasks", str(b["tools"]), "--after-paths", "tools"],
                      base + ["--include-trace", "--after-tasks", str(a["tools"]), "--after-paths", "guided"],
                      ["observe", "--after-paths", "guided", "--include-trace"],
                      ["observe", "--maximum-demo", "--agent-paths", "native"]]:
            self.assertEqual(run([*flags, "--out", str(self.out)])[0], 2)
            self.assertFalse(self.out.exists())

    def test_excluded_control_never_enters_evidence(self):
        directory = self.dirs["ckan"]["native"]
        trace = tracepage.read(directory)
        trace["results"]["tasks"]["questions"][0]["template"] = "row-count"
        trace["trials"][0]["asked"]["sentence"] = "CONTROL-CANARY"
        trace["trials"][0]["steps"][1]["data"] = "CONTROL-CANARY"
        with patch.object(tracepage, "read", return_value=trace):
            data, _, _ = self.export("observe", "--tasks", directory, "--agent-paths", "native", "--include-trace")
        self.assertNotIn("CONTROL-CANARY", self.out.read_text())
        self.assertEqual([r["question"] for r in data["replays"]["native"]["rows"]], list(range(1, 7)))
        self.assertEqual(data["operations"]["schedules"][0]["question"], 1)

    def test_unrelated_requests_cannot_inflate_portal_costs(self):
        directory = self.dirs["ckan"]["guided"]
        for change in (dict(purpose=None, method="POST"), dict(local=False),
                       dict(condition="fetch"), dict(url="https://other.invalid/")):
            trace = tracepage.read(directory)
            call = trace["trials"][0]["steps"][1]
            seq = call["requests"][0]
            trace["requests"][0] = dict(trace["requests"][seq], **change)
            call["requests"].insert(0, 0)
            with patch.object(tracepage, "read", return_value=trace):
                item = paths.analyze({"guided": directory})["trials"][0]
            self.assertIsNone(item["portal_requests"])

    def test_missing_link_never_becomes_zero(self):
        directory = self.dirs["ckan"]["tools"]
        trace = tracepage.read(directory)
        trace["trials"][0]["steps"][1]["requests"] = []
        with patch.object(tracepage, "read", return_value=trace):
            item = paths.analyze({"tools": directory})["trials"][0]
        self.assertIsNone(item["portal_requests"])
        self.assertIsNone(item["delivered"])

    def test_unverified_arguments_and_dispatch_stay_private(self):
        directory = self.dirs["ckan"]["native"]
        trace = tracepage.read(directory)
        call = trace["trials"][0]["steps"][1]
        call["arguments"] = '{"url":"/UNSENT-CANARY"}'
        with patch.object(tracepage, "read", return_value=trace):
            self.export("observe", "--tasks", directory, "--agent-paths", "native", "--include-trace")
        self.assertNotIn("UNSENT-CANARY", self.out.read_text())

    def test_uncertain_dispatch_has_no_portal_count(self):
        directory = self.dirs["dkan"]["native"]
        trace = tracepage.read(directory)
        request = trace["trials"][0]["steps"][1]["requests"][0]
        # The trace reader treats missing or malformed sent flags as unconfirmed.
        trace["requests"][request]["sent"] = False
        with patch.object(tracepage, "read", return_value=trace):
            item = paths.analyze({"native": directory})["trials"][0]
        self.assertIsNone(item["portal_requests"])

    def test_single_journey(self):
        runs = self.dirs["ckan"]
        data, _, _ = self.export("observe", "--tasks", runs["tools"], "--agent-paths", "tools", "--include-trace")
        self.assertEqual(set(data["replays"]), {"tools"})
        self.assertEqual(data["operations"], paths.analyze({"tools": runs["tools"]}))

"""Exercise the saved-run measurement using real solver, trace, and loopback HTTP."""

import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from opendata_agent_check import tracepage
from opendata_agent_check.tasks import paths

from .aggregate_paths import record
from .test_cli import run


class AgentPaths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.dirs = {p: record(Path(temp.name) / p, p) for p in paths.TABLES}
        cls.reports = {p: paths.analyze(dirs) for p, dirs in cls.dirs.items()}

    def test_matched_routes(self):
        for platform, report in self.reports.items():
            self.assertTrue(report["scripted"])
            self.assertEqual(report["platform"], platform)
            self.assertEqual(len(report["trials"]), 21)
            for row in report["trials"]:
                if row["table_id"] == "withheld":
                    self.assertEqual(row["first_action"], "metadata")
                    self.assertEqual(row["metadata_turn"], 2)
                    self.assertFalse(row["direct"])
                    continue
                op, setup = row["operation"], row["setup"]
                self.assertEqual(row["offered"], setup == "tools")
                self.assertIsNone(row["metadata_turn"])
                self.assertIs(row["selected"], True)
                self.assertEqual(row["guidance_turn"], 2 if setup == "guided" else None)
                self.assertEqual(row["first_action"], {"native": "native", "guided": "page", "tools": "tool"}[setup])
                retry = setup == "tools" and op == "average"
                self.assertIs(row["retry"], retry)
                self.assertEqual(row["first_operation"], "sum" if retry else op)
                self.assertEqual(row["verified_call"], 2 if retry or setup == "guided" else 1)
                if setup == "tools" and op == "minimum":
                    self.assertEqual(row["events"][0]["dispatch"], "unconfirmed")
                    self.assertEqual(row["grade"], "provider-error")
                    for key in ("delivered", "before_answer", "received_turn"):
                        self.assertIsNone(row[key])
                else:
                    self.assertTrue(row["before_answer"])
                    self.assertEqual(row["received_turn"], row["verified_call"] + 1)
                    self.assertIs(row["direct"], setup != "guided" and not retry)
                    self.assertEqual(row["grade"], "correct")

    def test_cli_gives_only_bounded_facts(self):
        for platform, dirs in self.dirs.items():
            flags = [word for k, path in dirs.items() for word in ("--" + k, str(path))]
            code, text, err = run(["agent-paths", *flags, "--json"])
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(json.loads(text), self.reports[platform])
            for token in (paths.TABLES[platform], "127.0.0.1", "amount_usd", "991500", "SELECT ", "ANSWER:", "/api/"):
                self.assertNotIn(token, text)
            code, out, err = run(["agent-paths", *flags])
            self.assertIn("scripted", out)
            self.assertIn("unknown", out)
            self.assertIn("maximum", out)
            self.assertIn("sum", out)

    def test_rejects_mismatched_setups(self):
        a, b = self.dirs.values()
        for flags in ([], ["--native", "private-value"], ["--guided", a["tools"]],
                      ["--guided", a["guided"], "--tools", a["guided"]],
                      ["--guided", a["guided"], "--tools", b["tools"]]):
            code, out, err = run(["agent-paths", *map(str, flags)])
            self.assertEqual((code, out), (2, ""))
            self.assertNotIn("private-value", err)

    def test_scripted_origin_must_be_a_loopback_origin(self):
        source = self.dirs["ckan"]["native"] / "results.json"
        for origin in ("http://127.0.0.1:0", "http://127.0.0.1:1234/path", "http://localhost:1234"):
            doc = json.loads(source.read_text())
            doc["run"]["origin"] = origin
            with patch.object(paths.compare, "load", return_value=doc):
                self.assertRaises(ValueError, paths.analyze, {"native": source})

    def test_missing_recordings_preserve_schedule(self):
        for platform, dirs in self.dirs.items():
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for name in ("results.json", "trace.jsonl"):
                    (folder / name).write_bytes((dirs["tools"] / name).read_bytes())
                    rows = paths.analyze({"tools": folder})["trials"]
                    self.assertEqual(len(rows), 7)
                    for row in rows:
                        self.assertEqual(row["path"], "unknown")
                        self.assertEqual(row["first_action"], "unknown")
                        self.assertIsNone(row["selected"])
                        self.assertIsNone(row["direct"])
                        self.assertIsNone(row["delivered"])
                        self.assertIn(row["grade"], ("correct", "provider-error"))
                (folder / "requests.jsonl").write_text("private-value")
                self.assertRaises(tracepage.TraceError, paths.analyze, {"tools": folder})

    def test_cannot_pair_different_budgets_models_guides_or_questions(self):
        dirs = self.dirs["dkan"]
        guided = tracepage.read(dirs["guided"])
        tools = tracepage.read(dirs["tools"])
        for edit in (
                lambda t: t["results"]["run"]["limits"].update(max_bytes=4),
                lambda t: t["results"]["tasks"]["limits"].update(tool_calls=2),
                lambda t: t["results"]["tasks"]["model"].update(id="0" * 64),
                lambda t: t["results"]["tasks"]["questions"][0].update(fingerprint="0" * 64),
                lambda t: t["trials"][0]["asked"].update(guidance="different"),
                lambda t: t["trials"][0]["asked"].update(sentence="private-value"),
                lambda t: t.update(prompt_version="another")):
            copy = deepcopy(tools)
            edit(copy)
            with patch.object(tracepage, "read", side_effect=[deepcopy(guided), copy]):
                self.assertRaises(ValueError, paths.analyze, {"guided": dirs["guided"], "tools": dirs["tools"]})

    def changed(self, edit, platform="ckan", setup="tools"):
        folder = self.dirs[platform][setup]
        trace = tracepage.read(folder)
        trial = trace["trials"][4]  # maximum, supplied
        step = trial["steps"][1]
        edit(trial, step, trace["requests"][step["requests"][0]])
        with patch.object(tracepage, "read", return_value=trace):
            return paths.analyze({setup: folder})["trials"][4]

    def test_wrong_value_is_not_delivery(self):
        def edit(trial, step, request):
            step["data"] = '{"field":"amount_usd","max":977000}'
        row = self.changed(edit)
        self.assertEqual(row["grade"], "correct")
        self.assertTrue(row["selected"])
        self.assertFalse(row["events"][0]["exact"])
        self.assertFalse(row["delivered"])
        self.assertIsNone(row["verified_call"])

    def test_untrusted_call_evidence(self):
        for edit in (lambda t, s, r: r.update(method="POST"), lambda t, s, r: r.update(local=False),
                     lambda t, s, r: r.update(url="https://other.invalid/api/3/action/datastore_search_sql"),
                     lambda t, s, r: s.update(arguments='{"table_id":"other"}'),
                     lambda t, s, r: s.update(cut=["arguments"])):
            row = self.changed(edit)
            self.assertIsNone(row["selected"])
            self.assertIsNone(row["delivered"])
        for edit in (lambda t, s, r: r.update(status=400), lambda t, s, r: r.update(whole=False),
                     lambda t, s, r: s.update(cut=["data"]),
                     lambda t, s, r: s.update(data='{"field":"amount_usd","max":0,"max":991500}')):
            row = self.changed(edit)
            self.assertTrue(row["selected"])
            self.assertIsNone(row["delivered"])
            self.assertIsNone(row["verified_call"])

    def test_response_does_not_prove_a_final_answer(self):
        row = self.changed(lambda t, s, r: t["steps"][-1].update(text="NO ANSWER"))
        self.assertTrue(row["delivered"])
        self.assertIsNone(row["before_answer"])

    def test_unreceived_and_simultaneous_calls(self):
        row = next(t for t in self.reports["dkan"]["trials"] if t["retry"])
        first, second = row["events"]
        same = paths.summarize("average", [first, dict(second, turn=first["turn"])], True, True)
        self.assertFalse(same["retry"])
        unsent = paths.summarize("average", [dict(second, dispatch="unsent")], True, False)
        self.assertIs(unsent["delivered"], False)
        self.assertIsNone(unsent["before_answer"])
        self.assertIsNone(paths.summarize("average", [], False, False)["selected"])

    def test_wrong_operation_regression(self):
        # GPT-OSS on DKAN. A valid sum, failed request and two single-row pages.
        items = self.reports["dkan"]["trials"]
        first = next(t for t in items if t["retry"])["events"][0]
        page = next(t for t in items if t["setup"] == "guided")["events"][0]
        events = [first, dict(page, action="fetch", result="failed", turn=2, call=2),
                  dict(page, turn=3, call=3), dict(page, turn=4, call=4)]
        result = paths.summarize("average", events, True, True)
        self.assertEqual(result["first_choice"], "sum")
        self.assertIs(first["exact"], True)
        self.assertIsNone(result["verified_call"])
        self.assertIsNot(result["before_answer"], True)

    def test_native_identity(self):
        for change in ("//another.invalid/api/3/action/datastore_search_sql", "/api/3/action/datastore_search_sql?limit=2",
                       "/api/3/action/datastore_search_sql?sql=select+min%28award_id%29"):
            row = self.changed(lambda t, s, r: s.update(arguments=json.dumps({"url": change})), setup="native")
            self.assertIsNone(row["selected"])
        self.assertTrue(paths.masked_query('/api/3/action/datastore_search_sql?sql=REDACTED"'))
        self.assertFalse(paths.masked_query('/api/3/action/datastore_search?fields=award_type&distinct=false'))
        self.assertIsNone(paths.native("ckan", paths.CKAN_SEARCH, {"success": True, "result": {
            "resource_id": paths.TABLES["ckan"], "distinct": True,
            "fields": [{"id": "award_type"}], "records": [{"award_type": "Formula"}]}}))
        self.assertIsNone(paths.native("dkan", paths.DKAN_STORE + paths.TABLES["dkan"], {"query": {
            "groupings": ["region"], "properties": ["award_type", {"expression": {
                "operator": "count", "operands": ["award_id"]}}]}}))

    def test_missing_log_still_checks_identity(self):
        dirs = self.dirs["ckan"]
        trace = tracepage.read(dirs["tools"])
        trace["requests"] = None
        trace["trials"][0]["asked"]["sentence"] = "another question"
        with patch.object(tracepage, "read", return_value=trace):
            self.assertRaises(ValueError, paths.analyze, {"tools": dirs["tools"]})
        trace = tracepage.read(dirs["guided"])
        for trial in trace["trials"]:
            trial["asked"]["guidance"] += paths.TABLES["ckan"]
        with patch.object(tracepage, "read", return_value=trace):
            self.assertRaises(ValueError, paths.analyze, {"guided": dirs["guided"]})

    def test_duplicate_and_incomplete_runs(self):
        dirs = self.dirs["ckan"]
        same = dirs["guided"] / "results.json"
        self.assertRaises(ValueError, paths.analyze, {"guided": same, "tools": same})
        self.assertRaises(ValueError, paths.analyze, {"guided": dirs["guided"], "tools": same})
        doc = json.loads(same.read_text())
        doc["tasks"]["guidance"] = "portal"
        with patch.object(paths.compare, "load", return_value=doc):
            self.assertRaises(ValueError, paths.analyze, {"guided": same, "tools": dirs["tools"]})
        left, right = [tracepage.read(dirs[k]) for k in ("guided", "tools")]
        right["trace_sha256"] = left["trace_sha256"]
        with patch.object(tracepage, "read", side_effect=[left, right]):
            self.assertRaises(ValueError, paths.analyze, {"guided": dirs["guided"], "tools": dirs["tools"]})

    def test_missing_call_cannot_prove_first_choice(self):
        row = self.changed(lambda t, s, r: t["steps"][0].update(calls=2))
        self.assertEqual(row["path"], "unknown")
        self.assertIsNone(row["first_choice"])
        self.assertIsNone(row["direct"])

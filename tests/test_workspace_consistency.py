"""A publisher should see the same counts when reopening a run in any client."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from opendata_agent_check.workspace.api import Actions
from opendata_agent_check.workspace.engine import Workspace, save
from . import fixtures
from .mcp_fake import McpFake
from .support import Portal
from .test_cli import run
from .test_mcp_profiles import dkan_tools


class Surfaces(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.portal = Portal(tls=False)
        self.addCleanup(self.portal.close)
        self.url = f"http://127.0.0.1:{self.portal.port}"
        self.datasets = deepcopy(fixtures.DATASETS)
        self.portal.routes = fixtures.dkan_routes(self.url, datasets=self.datasets)
        self.flags = ["--local", self.url]

    def cli(self, *args, status=0):
        code, out, err = run(["workspace", "--workspace", str(self.root), *self.flags, *args])
        self.assertEqual(code, status, (out[-300:], err))
        result = json.loads(out.splitlines()[-1])
        return result.get("data", result)

    def questions(self):
        return self.cli("questions", self.url, "--interval", "0")["id"]

    def trial(self, source, *args):
        command = ["trials", source, "--first", "1", "--interval", "0", *args]
        approval = self.cli(*command, "--dry-run")["approval"]
        start = self.portal.count()
        key = self.cli(*command, "--approve", approval)["id"]
        # Count server receipts independently of the client's budget and request log.
        paths = self.portal.paths()[start:]
        return key, dict(portal=len(paths)-paths.count("/mcp"), mcp=paths.count("/mcp"))

    def mcp(self, available=True):
        fake = McpFake(tools=dkan_tools() if available else [], session=True)
        self.portal.routes["/mcp"] = fake.route
        self.flags.extend(["--dkan-mcp", self.url])

    def read(self, key, baseline=""):
        self.flags = []  # inspection after restart, no portal or MCP grants
        before = self.portal.count()
        args = ["--baseline", baseline] if baseline else []
        full = self.cli("show", key)["run"]
        compact = self.cli("show", key, "--compact")["run"]
        store = Workspace(self.root)
        try:
            api = Actions(store)
            dashboard = api.read(key, baseline)["run"]
            preview = api.preview(key, baseline)
        finally:
            store.close()
        self.assertEqual(full, dashboard)
        for field in ("id", "state", "access"):
            self.assertEqual(full.get(field), compact.get(field))
        saved = self.cli("report", key, *args, "--save")
        self.assertEqual(saved["content"], preview["markdown"])
        for fmt, text in preview.items():
            self.assertEqual(self.cli("saved-report", saved["report_id"], "--format", fmt)["content"], text)
            self.assertNotIn(self.url, text)
            self.assertNotIn("PRIVATE-CHECK", text)
        self.assertEqual(self.portal.count(), before)
        return full, compact, preview.values()

    def test_mcp_counts(self):
        source = self.questions()
        self.mcp()
        key, sent = self.trial(source, "--with-mcp", "--trace")
        full, compact, reports = self.read(key)
        self.assertGreater(sent["mcp"], 1)
        for report in reports:
            self.assertIn(f"- {sent['portal']} direct portal requests · {sent['mcp']} MCP protocol requests sent", report)
            self.assertIn("- 3 results delivered to a later turn", report)
            self.assertIn("MCP on 1 matched · 1 correct", report)
        for row in (full, compact):
            self.assertEqual(row["requestsSent"], sent)
        self.assertEqual(compact["mcp"]["mcp_calls"], 1)
        self.assertEqual([x["correct"] for x in full["access"]["methods"]], [1, 1, 1])
        code, text, err = run(["access", str(self.root/key), "--trace", "--json", "--details"])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(text), full["access"])

    def test_baseline_tools(self):
        source = self.questions()
        self.mcp()
        first, _ = self.trial(source, "--with-mcp")
        second, _ = self.trial(source, "--with-mcp")
        _, _, reports = self.read(second, first)
        for report in reports:
            self.assertIn("Baseline tools · Direct + Guided + MCP", report)
            self.assertNotIn("Baseline tools · Fetch only", report)
            self.assertIn("MCP · 1 matched · 0 gained · 0 lost", report)

    def test_unavailable(self):
        source = self.questions()
        self.mcp(available=False)
        key, _ = self.trial(source, "--with-mcp")
        full, compact, reports = self.read(key)
        comparison = full["access"]
        self.assertEqual(comparison["matched"], 0)
        self.assertEqual([item["outside_correct"] for item in comparison["methods"]], [1, 1, 0])
        self.assertFalse(compact["mcp"]["available"])
        for item in comparison["methods"]:
            self.assertNotIn("correct", item)
        for report in reports:
            self.assertIn("No shared completions. Scores withheld.", report)
            self.assertIn("MCP · Unavailable", report)

    def test_ckan_interruption_and_legacy(self):
        self.portal.routes = fixtures.ckan_routes(self.url)
        source = self.questions()
        key, sent = self.trial(source, "--attempts", "2")
        path = self.root/(key+".json")
        record = json.loads(path.read_bytes())
        # Older private journeys can lack the acknowledgement of a later turn.
        for journey in record["view"]["journeys"]:
            for call in journey["calls"]:
                call.pop("shown", None)
        save(path, record)
        full, compact, reports = self.read(key)
        self.assertEqual(full["requestsSent"], sent)
        self.assertEqual(compact["access"]["matched"], 2)
        self.assertEqual([m["delivery"]["unknown"] for m in full["access"]["methods"]], [2, 2])
        for report in reports:
            self.assertIn("Guided tool delivery unknown", report)
            self.assertIn("Delivery unknown · Missing acknowledgements · 4", report)
            self.assertNotIn("MCP protocol", report)
        # Simulate a restart between the last trial and publication of final grades.
        record["state"] = "running"
        save(path, record)
        full, compact, reports = self.read(key)
        self.assertEqual(full["state"], "interrupted")
        self.assertNotIn("access", compact)
        for report in reports:
            self.assertIn("No final verdict is available", report)
            self.assertNotIn("planned attempts matched", report)

    def test_incomplete_aggregate_evidence(self):
        from opendata_agent_check.workspace import reports
        source = self.questions()
        key, _ = self.trial(source)
        row = self.cli("show", key)["run"]
        row["settings"]["aggregates"] = True
        row["view"]["tasks"]["aggregate_tools"] = "procurement-v1"
        call = row["view"]["journeys"][0]["calls"][0]
        call.update(tool="row_count", calculation={"operation": "count"}, verified=True, clipped=False)
        call.pop("shown")
        delta = dict(models=["First", "Second"], conditions=[], coverage=[])
        self.assertIn("Verified result delivery unknown.", " ".join(reports.agent_summary(row)))
        self.assertIn("Complete delivery unknown.", " ".join(reports.model_summary(row, row, delta)))

    def test_stale_retest(self):
        source = self.questions()
        baseline, _ = self.trial(source)
        eid = self.cli("save-evaluation", baseline, "PRIVATE-CHECK")["id"]
        first = self.cli("show", source)["run"]["view"]["questions"][0]
        table = first["fields"]["table_id"]
        target = next(r for d in self.datasets for r in d["resources"] if r["id"] == table)
        target["table"]["rows"].pop()
        self.portal.routes = fixtures.dkan_routes(self.url, datasets=self.datasets)
        plan = self.cli("evaluate", eid, "--dry-run")
        repeat = self.cli("evaluate", eid, "--request-id", plan["request_id"], "--approve", plan["approval"])
        key = repeat["id"]
        changed, _ = self.trial(self.questions())
        full, compact, reports = self.read(key)
        self.assertEqual(full["view"]["tasks"]["admission"][0]["status"], "stale")
        self.assertEqual([m["unadmitted"] for m in compact["access"]["methods"]], [1, 1])
        for report in reports:
            self.assertIn("0 admitted · 1 stale", report)
            self.assertIn("Scores withheld", report)
        hits = self.portal.count()
        decision = self.cli("regression", key, "--min-coverage", "100", "--max-losses", "0", "--save")
        self.assertEqual(decision["decision"], "insufficient")
        store = Workspace(self.root)
        try:
            api = Actions(store)
            self.assertEqual(api.regression(key, 100, 0)["methods"], decision["methods"])
            snapshot = api.report(decision["report_id"])
        finally:
            store.close()
        for fmt, text in snapshot.items():
            self.assertEqual(self.cli("saved-report", decision["report_id"], "--format", fmt)["content"], text)
            self.assertIn("Insufficient coverage", text)
            self.assertIn("Guided · 0 of 1 matched", text)
            self.assertNotIn("PRIVATE-CHECK", text)
        # Same question ID, freshly verified different answer. Both runs were
        # correct in isolation, but no change in score is attributable.
        _, compact, reports = self.read(changed, baseline)
        self.assertEqual(compact["access"]["matched"], 1)
        for report in reports:
            self.assertIn("No shared graded completions. No change verdict.", report)
        self.assertEqual(self.portal.count(), hits)

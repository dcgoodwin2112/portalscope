"""End-to-end terminal operations against disposable loopback fixtures."""
import contextlib
import io
import json
import os
from pathlib import Path
import secrets
import tempfile
import unittest

from opendata_agent_check import cli
from opendata_agent_check.workspace import studies
from opendata_agent_check.workspace.engine import Workspace, allowed_sites
from opendata_agent_check.workspace.api import Actions
from . import fixtures
from .support import Portal


class Terminal(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.root = self.folder/"store"
        self.portal = Portal(tls=False)
        self.addCleanup(self.portal.close)
        self.url = f"http://127.0.0.1:{self.portal.port}"
        self.portal.routes = fixtures.dkan_routes(self.url)
        self.flags = ["--workspace", str(self.root), "--local", self.url]
        self.executed = set()

    def tearDown(self):
        required = self.scenarios.get(self._testMethodName.removeprefix("test_"), {})
        self.assertFalse(set(required.values()) - self.executed)

    def call(self, *args, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = cli.main(["workspace", *map(str, args), *self.flags])
        self.assertEqual(status, code, out.getvalue()[:500])
        lines = list(map(json.loads, out.getvalue().splitlines()))
        self.assertTrue(all(x["event"] == "progress" for x in lines[:-1]))
        self.assertIn(lines[-1]["event"], ("result", "error"))
        self.assertTrue(all(x["protocol"] == "portalscope/workspace/1" for x in lines))
        if code == 0:
            self.executed.add(lines[-1]["operation"])
        self.progress = lines[:-1]
        return lines[-1].get("data", lines[-1])

    def plan(self, *steps):
        file = self.folder/"study.json"
        file.write_text(json.dumps(studies.recipe(*steps)))
        return file

    def test_study(self):
        for name in ("dkan", "ckan"):
            self.portal.routes = getattr(fixtures, name+"_routes")(self.url)
            plan = self.plan(dict(op="scan", interval=0), dict(op="questions", originRun="@scan", interval=0),
                             dict(op="trials", selected=2, interval=0))
            n = len(self.portal.hits)
            preview = self.call("plan", plan, "--target", self.url)
            self.assertEqual(preview["bounds"][0]["trials"], 4)
            self.assertEqual(self.call("run", plan, "--target", self.url, "--dry-run"), preview)
            self.assertEqual(preview["bounds"][0]["max_model_requests"], 0)
            self.call("run", plan, "--target", self.url, "--approve", "wrong", code=2)
            self.assertEqual(len(self.portal.hits), n)
            args = ["run", plan, "--target", self.url, "--approve", preview["approval"],
                    "--jsonl", "--request-id", secrets.token_hex(16)]
            r = self.call(*args)
            self.assertTrue(self.progress)
            self.assertEqual(len(r["run"]["view"]["tasks"]["trials"]), 4)
            count = len(self.portal.hits)
            self.assertEqual(self.call(*args)["steps"], r["steps"])
            self.assertEqual(len(self.portal.hits), count)
            file = self.folder/(name+".html")
            saved = self.call("report", r["id"], "--save", "--format", "html", "--out", file)
            self.assertFalse(file.stat().st_mode & 0o077)
            self.call("report", r["id"], "--out", file, code=2)
            w = Workspace(self.root, allowed_sites([self.url], 0))
            try:
                api = Actions(w)
                self.assertEqual(api.report(saved["report_id"])["html"], file.read_text())
                self.assertEqual(api.read(r["id"])["run"]["view"], r["run"]["view"])
                self.call("list", code=3)
                old = r["steps"][0]["id"]
                after = w.start(secrets.token_hex(16), url=self.url, interval=0, baseline=old, reuse=True)["id"]
                w.worker.join(10)
            finally:
                w.close()
            self.assertTrue(self.call("compare", old, after)["delta"]["paired"])
            self.assertEqual(self.call("show", after)["run"]["state"], "finished")

    def test_safety(self):
        self.call("scan", "http://127.0.0.1:1", code=2)
        for step in [dict(op="scan", consent=True), dict(op="remove"), dict(op="scan", budget=True),
                     dict(op="questions", url="CANARY")]:
            self.assertNotIn("CANARY", str(self.call("plan", self.plan(step), "--target", self.url, code=2)))
        self.assertFalse(self.portal.hits)
        source = self.call("questions", self.url, "--interval", 0)["id"]
        before = len(self.portal.hits)
        self.call("trials", source, "--model", "local", "--agent-model", "local", code=2)
        args = ["trials", source, "--model", "local", "--agent-model", "local"]
        approval = self.call(*args, "--dry-run")["approval"]
        self.call(*args, "--consent", approval, "--tokens", 50000, code=2)
        self.call("scan", self.url, "--out", self.root/".lock", code=2)
        self.assertEqual(len(self.portal.hits), before)
        r = self.call("trials", source, "--interval", 0)
        plan = self.folder/"export.json"
        self.call("export", r["id"], "--out", plan)
        self.assertNotIn(self.url, plan.read_text())
        self.assertEqual(self.call("plan", plan)["bounds"][0]["trials"], 2)
        self.assertEqual(len(self.call("list")["runs"]), 2)
        self.assertEqual(self.call("capabilities")["models"], ["scripted"])

    def test_direct(self):
        nonce = secrets.token_hex(16)
        args = ["scan", self.url, "--request-id", nonce, "--interval", 0]
        r = self.call(*args)
        self.assertEqual(self.call(*args)["id"], r["id"])
        self.call(*args, "--budget", 20, code=2)
        self.assertTrue(self.call("report", r["id"])["content"].startswith("#"))
        path = self.root/(r["id"]+".json")
        path.write_text(json.dumps(dict(json.loads(path.read_text()), state="running")))
        hits = len(self.portal.hits)
        self.assertEqual(self.call(*args, code=1)["state"], "interrupted")
        self.assertEqual(hits, len(self.portal.hits))
        finished = self.call("scan", self.url, "--interval", 0)["id"]
        child = self.call("scan", self.url, "--baseline", finished, "--interval", 0)["id"]
        path = self.root/(child+".json")
        path.write_text(json.dumps(dict(json.loads(path.read_text()), state="interrupted")))
        self.assertEqual(self.call("repeat", child, "--dry-run")["steps"][0]["baseline"], finished)
        destination = self.folder/"retry.md"
        self.call("report", "unknown", "--out", destination, code=2)
        self.assertFalse(destination.exists())
        self.assertTrue(self.call("report", finished, "--out", destination)["written"])


    def test_owner(self):
        from opendata_agent_check.workspace.owner import listen
        from unittest.mock import patch
        w = Workspace(self.root, allowed_sites([self.url], 0))
        self.flags = ["--workspace", str(self.root), "--attach"]
        try:
            with listen(Actions(w)):
                r = self.call("scan", self.url, "--interval", 0, "--detach")
                job = self.call("watch", r["id"], "--jsonl")
                self.assertEqual(job["state"], "finished")
                self.assertEqual(self.call("watch", r["id"], "--cursor", job["run"]["seq"])["state"], "finished")
                self.call("list", "--local", self.url, code=2)
                import threading
                def client_rejects(sock):
                    return -1 if threading.current_thread() == threading.main_thread() else os.getuid()
                with patch("opendata_agent_check.workspace.owner.peer", side_effect=client_rejects):
                    self.assertIn("Unexpected workspace owner", self.call("list", code=2)["error"])
                def server_rejects(sock):
                    return os.getuid() if threading.current_thread() == threading.main_thread() else -1
                with patch("opendata_agent_check.workspace.owner.peer", side_effect=server_rejects):
                    self.call("list", code=2)
                self.assertEqual(len(self.call("list")["runs"]), 1)
                self.assertEqual(self.call("repeat", r["id"], "--dry-run")["steps"][0]["baseline"], r["id"])
                self.assertTrue(self.call("report", r["id"])["content"])
                second = self.call("scan", self.url, "--interval", 1, "--detach")
                self.call("stop", second["id"])
                self.assertEqual(self.call("watch", second["id"], code=1)["state"], "stopped")
        finally:
            w.close()
        self.assertFalse((self.root/".control").exists())
        self.assertIn("No attachable", self.call("list", code=2)["error"])
        self.flags = ["--workspace", str(self.root)]
        self.assertEqual(self.call("stop", second["id"])["state"], "stopped")

    def test_discovery(self):
        from opendata_agent_check.workspace.discovery import ORIGINS, study
        from .test_workspace_discovery import sample
        from unittest.mock import patch
        model = study.MODELS["qwen"]
        self.flags.extend(["--agent-model", model])
        for origin in ORIGINS.values():
            self.flags.extend(["--local", origin+"=127.0.0.1"])
        base = ["discover", "--model", model, "--site", "ckan", "--site", "dkan", "--timeout", 240, "--case", "all"]
        with patch.object(study,"run",side_effect=sample) as runner:
            for tokens in (4096,8192):
                for arm in ("guided","optimized"):
                    args = base+["--reply-tokens", tokens, "--arm", arm]
                    pv = self.call(*args, "--dry-run")
                    self.assertEqual(pv["bounds"][0]["trials"], 12)
                    self.assertEqual(pv["bounds"][0]["reply_tokens"], tokens)
                    self.assertEqual(pv["bounds"][0]["call_seconds"], 240)
                    self.assertEqual(pv["bounds"][0]["tokens_per_trial"], study.TRIAL_TOKENS)
            runner.assert_not_called()
            self.call(*args, "--consent", "unbound", code=2)
            r = self.call(*args, "--consent", pv["approval"])
            self.assertEqual(runner.call_count, 12)
            self.assertEqual(r["run"]["settings"]["reply_tokens"],8192)
            one = self.call("repeat", r["id"], "--cell", 2, "--dry-run")
            self.assertEqual(one["bounds"][0]["trials"],1)
            self.assertIn("sites", one["changes"][0]["fields"])
            self.assertEqual(self.call("repeat",r["id"],"--cell",2,"--consent",one["approval"])["state"],"finished")
        self.assertFalse(self.portal.hits)


    def test_revisions(self):
        source = self.call("questions", self.url, "--interval", 0)
        first = source["run"]["view"]["questions"][0]
        base = ["build", source["id"], first["id"]]
        self.assertEqual(self.call(*base)["state"], "ready")
        args = base + ["--template", "row-count", "--wording", "How many transactions are there?"]
        preview = self.call(*args)
        self.assertNotIn("references", preview)
        from unittest.mock import patch
        path = self.folder/"private.json"
        meta = self.call(*args, "--private", "--out", path)
        self.assertNotIn("references", meta)
        self.assertEqual(json.loads(path.read_text())["references"], ["7"])
        with patch("opendata_agent_check.workspace.builder.Draft.reference", return_value="8"):
            self.call(*args, "--save", "--approve", preview["approval"], code=2)
        saved = self.call(*args, "--private", "--save", "--approve", preview["approval"])
        self.assertEqual(saved["references"], ["7"])
        self.assertEqual(self.call("show", saved["id"])["run"]["settings"]["parent"], source["id"])
        table = first["fields"]["table_id"]
        file = self.folder/"import.json"
        entry = dict(table=table, operation="row-count", question="How many items are present?")
        file.write_text(json.dumps(dict(format="portalscope/questions/1", questions=[entry, {"url": "CANARY"}])))
        before = len(self.portal.hits)
        args = ["import", saved["id"], file, "--row", 1]
        receipt = self.call(*args)
        self.assertNotIn("CANARY", str(receipt))
        self.assertNotIn("approval", receipt)
        self.assertEqual(before, len(self.portal.hits))
        receipt = self.call(*args, "--verify")
        before = len(self.portal.hits)
        self.call(*args, "--row", 2, "--save", "--approve", receipt["approval"], code=2)
        self.assertEqual(before, len(self.portal.hits))
        batch = self.call(*args, "--save", "--approve", receipt["approval"])
        self.assertEqual(len(batch["rows"]), 1)
        self.assertNotIn("references", batch)
        self.assertEqual(self.call(*args, "--verify", "--private")["references"], ["7"])
        answer = dict(table=table, question="Who manages the fund?", kind="text", answer="Lake County",
                      author="Finance team", source="Approved ledger", reviewed="2026-12-16")
        manual = dict(table=table, kind="manual", question="Why are these payments important?")
        file.write_text(json.dumps(dict(format="portalscope/grading/1", questions=[answer, manual])))
        args = ["grade", batch["id"], file]
        preview = self.call(*args)
        self.assertNotIn(answer["answer"], str(preview))
        orig = file.read_text()
        file.write_text(orig.replace("Lake County", "Other County"))
        self.call(*args, "--save", "--approve", preview["approval"], code=2)
        file.write_text(orig)
        graded = self.call(*args, "--save", "--approve", preview["approval"])
        self.assertEqual(len(graded["rows"]), 2)
        self.call("trials", graded["id"], "--select", graded["rows"][0]["question"]["id"],
                  "--trace", "--dry-run", code=2)
        self.assertNotIn(answer["answer"], str(self.call("show", graded["id"])))
        self.call(*args, "--private", code=2)
        self.assertNotIn(answer["answer"], str(graded))

    def test_private(self):
        from .test_workspace_claims import ClaimChecks
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace.owner import listen
        a, fake = ClaimChecks.mixed(self)
        fake.script[:] = [openai_reply(text) for n in (202, 200, 202)
                          for text in (f"ANSWER: {n}", "Later rows repeat values such as 323500")]
        first, repeat, current = [a.trial()["id"] for _ in range(3)]
        hits = len(a.portal.hits)
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            self.call("review", first, 2, code=2)
            self.call("claims", first, 2, code=2)
            self.assertIn("323500", self.call("review", first, 2, "--private")["reply"])
            proof = self.call("claims", first, 2, "--kind", "duplicate", "--value", 323500, "--private")
            self.assertFalse(proof["probe"]["supported"])
            a.api.actions["review"](first, 2, "accepted")
            before = a.api.read(first)["run"]["view"]
            self.call("review", first, 2, "--private", "--decision", "needs-work")
            after = self.call("show", first)["run"]["view"]
            self.assertEqual(after["reviews"], {"2": "accepted"})
            self.assertEqual(after["cliReviews"]["2"]["decision"], "needs-work")
            self.assertEqual(after["cliReviews"]["2"]["actor"], "cli")
            path = self.folder/"private.json"
            self.assertNotIn("323500", str(self.call("review", first, 2, "--private", "--out", path)))
            self.assertIn("323500", path.read_text())
            self.call("remove", first, "--confirm", first, code=2)
            self.assertEqual(after["tasks"], before["tasks"])
            comparison = self.call("compare-three", first, repeat, current)
            self.assertEqual(comparison["methods"][0]["correct"], [1, 0, 1])
            self.assertEqual(self.call("compare", first, current)["delta"], a.api.read(current, first)["delta"])
            result = self.call("report", first, "--save")
            self.assertEqual(result["content"], a.api.preview(first)["markdown"])
            self.assertIn("CLI assessments", result["content"])
            self.assertNotIn("323500", str([after, result, comparison]))
            self.call("configure", first, "First test")
            self.assertEqual(self.call("show", first)["run"]["configuration"], "First test")
            self.assertTrue(self.call("grant-case")["pages"])
            self.call("guidance", first, "--private", code=2)
            path = a.root/first/"requests.jsonl"
            path.write_bytes(path.read_bytes()+b" ")
            self.assertFalse(self.call("claims", first, 2, "--private")["available"])
        self.assertEqual(len(a.portal.hits), hits)
        self.assertEqual(len(fake.requests), 6)

    def test_manage(self):
        key = self.call("scan", self.url, "--interval", 0)["id"]
        self.call("edit", key, "--pin", "--label", "Personal note")
        self.call("edit", key, "--unpin")
        row = self.call("show", key)["run"]
        self.assertFalse(row["pinned"])
        self.assertEqual(row["label"], "Personal note")
        report = self.call("report", key, "--save")
        rid = report["report_id"]
        self.assertNotIn("Personal note", report["content"])
        self.assertIn("Check totals", report["content"])
        self.call("remove", key, "--confirm", rid, code=2)
        self.call("remove", key, "--confirm", key)
        self.assertFalse(self.call("list")["runs"])
        self.assertEqual(self.call("saved-report", rid)["content"], report["content"])
        self.call("delete-report", rid, "--confirm", key, code=2)
        self.call("delete-report", rid, "--confirm", rid)
        self.assertFalse(self.call("list")["reports"])

    def test_native_guidance(self):
        from .test_workspace_claims import ClaimChecks
        from .provider_fake import openai_reply
        from .support import page
        from opendata_agent_check.workspace import operations as ops
        from opendata_agent_check.workspace.owner import listen
        a, fake = ClaimChecks.mixed(self)
        args = ops.arguments("ckan", ops.DUPLICATES)
        doc = dict(success=True, result=dict(meta=dict(id=args["table_id"]),
                   fields=[dict(id="amount_usd", info=dict(notes=ops.native_note("ckan")))]))
        a.portal.routes["/api/3/action/datastore_info"] = page(json.dumps(doc).encode(), content_type="application/json")
        fake.script[:] = [openai_reply(calls=[("one", ops.DUPLICATES, args)], stop="tool_calls"),
                          openai_reply(ClaimChecks.split_reply())]
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            cmd = ["trials", a.settings["source"], "--select", a.settings["selected"][1], "--condition", "fetch",
                   "--interval", 0, "--model", "local-test", "--evidence", "execute-align-skeleton-operation"]
            receipt = self.call(*cmd, "--dry-run")
            self.assertFalse(fake.requests)
            run = self.call(*cmd, "--consent", receipt["approval"])
            self.assertNotIn("G-2025-0173", str(run))
            flags = self.call("guidance", run["id"], "--private")
            self.assertEqual(flags, a.api.guidance_review(run["id"]))
            self.assertTrue(flags["checks"]["1"]["passed"])
            self.assertEqual(len(fake.requests), 2)

    def test_entry_points(self):
        guide = self.call("guide")["content"]
        self.assertIn("workspace capabilities", guide)
        skill = self.folder/"SKILL.md"
        self.call("skill", "--out", skill)
        self.assertIn("workspace guide", skill.read_text())
        path = self.folder/"example.json"
        self.call("example", "--out", path)
        self.assertFalse(self.root.exists())
        self.assertEqual(self.call("plan", path, "--target", self.url)["bounds"][0]["trials"], 4)
        caps = self.call("capabilities")
        for name, key in (("import", "bulk"), ("grade", "grading")):
            self.assertEqual(self.call("example", "--kind", name)["format"], caps[key])
        self.assertFalse(self.portal.hits)
        self.assertIn("sum", caps["templates"])
        self.assertIn("execute-align-skeleton-operation", caps["evidence"])
        questions = self.call("questions", self.url, "--interval", 0)
        table = questions["run"]["view"]["questions"][0]["fields"]["table_id"]
        for op in ("import", "grade"):
            doc = self.call("example", "--kind", op)
            for item in doc["questions"]:
                item["table"] = table
            path.write_text(json.dumps(doc))
            result = self.call(op, questions["id"], path)
            self.assertTrue(all(not r.get("issue") and "error" not in r for r in result["rows"]))
        plan = self.call("trials", questions["id"], "--seconds", 101, "--tokens", 22222, "--dry-run")
        self.assertEqual(plan["bounds"][0]["run_seconds"], 101)
        self.assertEqual(plan["bounds"][0]["run_tokens"], 22222)

    # Add the corresponding terminal scenario whenever a new dashboard action ships.
    scenarios = {
        "study": {"start": "run", "generate": "run", "read": "compare",
                  "preview": "report", "report": "report"},
        "safety": {"index": "list", "studyPlan": "export"},
        "owner": {"stop": "stop"},
        "discovery": {"discover": "discover"},
        "revisions": {"build": "build", "draft": "build", "reveal": "build", "saveQuestion": "build",
                      "previewImport": "import", "checkImport": "import", "stageGrading": "grade"},
        "private": {"review": "review", "assess": "review", "checkClaims": "claims",
                    "grantCase": "grant-case", "repeatComparison": "compare-three", "configuration": "configure"},
        "native_guidance": {"guidanceReview": "guidance", "trials": "trials"},
        "manage": {"edit": "edit", "remove": "remove", "deleteReport": "delete-report"},
    }

    def test_registry(self):
        cases = self.scenarios
        commands = self.call("capabilities")["operations"]
        w = Workspace(self.root)
        try:
            self.assertEqual(set(Actions(w).actions), {action for row in cases.values() for action in row})
            for test, row in cases.items():
                self.assertTrue(callable(getattr(self, "test_"+test)))
                self.assertTrue(set(row.values()) <= set(commands))
        finally:
            w.close()

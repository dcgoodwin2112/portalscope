"""Process grants, model tools and cancellation on disposable local portals."""
from contextlib import contextmanager
from pathlib import Path
import json
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from opendata_agent_check import netpolicy
from opendata_agent_check.workspace import local_mcp, terminal
from opendata_agent_check.workspace.api import Actions
from opendata_agent_check.workspace.engine import Problem, Workspace, allowed_sites

from . import fixtures
from .mcp_fake import McpFake
from .provider_fake import Provider, openai_reply
from .support import Portal
from .test_mcp_profiles import dkan_tools


class LocalMCP(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def grants(self, *args):
        a = terminal.options(["capabilities", *map(str, args)])
        return local_mcp.register(a, allowed_sites(a.local, 0))

    def test_registration(self):
        address = "https://localhost:8443"
        for args in (["--dkan-mcp", address], ["--local", address, "--dkan-mcp", address+"/other"],
                     ["--local", address+"=10.0.0.1", "--dkan-mcp", address],
                     ["--local", address, "--local", address, "--dkan-mcp", address],
                     ["--local", address, "--ckan-mcp", address],
                     ["--local", address, "--ckan-mcp-entry", "relative"]):
            with self.assertRaises(Problem):
                self.grants(*args)
        node = self.root/"node"
        node.write_text("unused")
        node.chmod(0o700)
        package_root = self.root/"node_modules"/"@aborruso"/"ckan-mcp-server"
        entry = package_root/"dist"/"index.js"
        entry.parent.mkdir(mode=0o700, parents=True)
        for d in (package_root, package_root.parent, package_root.parent.parent):
            d.chmod(0o700)
        entry.write_text("unused")
        entry.chmod(0o600)
        package = package_root/"package.json"
        flags = ["--local", address, "--ckan-mcp", address, "--ckan-mcp-entry", entry]
        package.write_text("{}")
        with patch("shutil.which", return_value=str(node)), patch.dict(os.environ, NODE_OPTIONS="secret"):
            with self.assertRaises(Problem):
                self.grants(*flags)
            package.chmod(0o600)
            package.write_text(json.dumps(dict(name="@aborruso/ckan-mcp-server", version="0.4.147")))
            grant = self.grants(*flags)[address]
            self.assertEqual(grant.command.env, dict(CKAN_PRIVATE_HOSTS="localhost", CKAN_ALLOWED_DOMAINS="localhost"))
            self.assertNotIn("CKAN_PRIVATE_HOSTS", grant.command.passed)
            self.assertNotIn(str(self.root), str(grant.describe()))
            grant.verify()
            package.write_text("{}")
            with self.assertRaises(Problem):
                grant.verify()

    def setup_site(self):
        self.portal = Portal(tls=False)
        self.addCleanup(self.portal.close)
        url = self.url = f"http://127.0.0.1:{self.portal.port}"
        self.portal.routes = fixtures.dkan_routes(url)
        self.fake = McpFake(tools=dkan_tools(), session=True)
        self.portal.routes["/mcp"] = self.fake.route
        grants = self.grants("--local", url, "--dkan-mcp", url)
        self.w = Workspace(self.root, allowed_sites([url], 0), models=["local-test"], mcp=grants)
        self.addCleanup(self.w.close)
        self.api = Actions(self.w)
        key = self.launch("generate", url=url)
        q = self.finish(key)["view"]["questions"][0]
        self.options = dict(source=key, selected=[q["id"]], conditions=["mcp"],
                            mcp_review=dict(grants[url].describe(), **local_mcp.limits(1, 1)))
        return q

    def launch(self, action, **options):
        return self.api.actions[action](nonce=secrets.token_hex(16), interval=0, **options)["id"]

    def finish(self, key, state="finished"):
        self.w.worker.join(12)
        row = self.api.read(key)["run"]
        self.assertEqual(row["state"], state, row["error"])
        return row

    def test_model(self):
        q = self.setup_site()
        args = dict(resource=q["fields"]["table_id"], limit=2)
        provider = Provider([openai_reply(calls=[("r", "query_rows", args)], stop="tool_calls"),
                             openai_reply("ANSWER: 7")], tls=False)
        self.addCleanup(provider.close)

        def dial(address, port, timeout):
            self.assertIn(port, (1234, self.portal.port))
            return netpolicy.dial(address, provider.port if port == 1234 else port, timeout)
        self.w.wiring = type("Wiring", (), {"dial": staticmethod(dial)})()
        with self.assertRaises(Problem):
            self.launch("trials", model="local-test", **self.options)
        row = self.finish(self.launch("trials", model="local-test", consent=True, **self.options))
        self.assertEqual(row["view"]["tasks"]["counts"]["mcp"]["correct"], 1)
        self.assertEqual(row["view"]["journeys"][0]["calls"][0]["tool"], "query_rows")
        tools = json.loads(provider.requests[0][2])["tools"]
        self.assertEqual({t["function"]["name"] for t in tools},
                         {"search", "get_dataset", "get_schema", "sample_rows", "query_rows"})
        self.assertEqual(len(self.fake.calls()), 1)

    @contextmanager
    def stdio_site(self):
        """Expose the disposable CKAN command and its process controls."""
        from opendata_agent_check import mcpstdio
        self.portal = Portal(tls=False)
        self.addCleanup(self.portal.close)
        url = f"http://127.0.0.1:{self.portal.port}"
        self.portal.routes = fixtures.ckan_routes(url)
        node = self.root/"node"
        node.write_text("unused")
        node.chmod(0o700)
        folder = self.root/"node_modules"/"@aborruso"/"ckan-mcp-server"
        (folder/"dist").mkdir(parents=True)
        for d in (folder, folder.parent, folder.parent.parent, folder/"dist"):
            d.chmod(0o700)
        package = folder/"package.json"
        package.write_text(json.dumps(dict(name="@aborruso/ckan-mcp-server", version="0.4.147")))
        entry = folder/"dist"/"index.js"
        entry.write_text("unused")
        for file in (entry, package):
            file.chmod(0o600)
        with patch("shutil.which", return_value=str(node)):
            grants = self.grants("--local", url, "--ckan-mcp", url, "--ckan-mcp-entry", entry)
        self.w = Workspace(self.root/"store", allowed_sites([url], 0), mcp=grants)
        self.addCleanup(self.w.close)
        self.api = Actions(self.w)
        key = self.launch("generate", url=url)
        q = self.finish(key)["view"]["questions"][0]
        args = dict(source=key, selected=[q["id"]], conditions=["mcp"],
                    mcp_review=dict(grants[url].describe(), **local_mcp.limits(1, 1)))
        entered, release = threading.Event(), threading.Event()
        real = subprocess.Popen
        processes = []
        program = (
            "import sys;sys.path.insert(0,sys.argv[1]);from tests.mcp_fake import McpFake;"
            "from tests.test_mcp_profiles import ckan_tools;"
            "McpFake(tools=ckan_tools(), session=False).serve_stdio(sys.stdin,sys.stdout,sys.stderr)"
        )
        def start(argv, **options):
            self.assertEqual(argv, grants[url].command.argv)
            child = real([sys.executable, "-I", "-B", "-c", program, str(Path(__file__).resolve().parents[1])], **options)
            processes.append(child)
            entered.set()
            release.wait(5)
            return child
        with patch.object(mcpstdio.subprocess, "Popen", start):
            yield args, entered, release, processes

    def test_stdio_stop(self):
        """Cancel after spawn and verify the child is reaped."""
        with self.stdio_site() as (args, entered, release, processes):
            trial = self.launch("trials", **args)
            try:
                self.assertTrue(entered.wait(5))
                self.w.stop(trial)
            finally:
                release.set()
            self.finish(trial, "stopped")
            self.assertIsNotNone(processes[0].poll())
            row = self.finish(self.launch("trials", **args))
            self.assertEqual(row["view"]["tasks"]["used"]["mcp_calls"], 1)
            self.assertEqual(row["view"]["tasks"]["counts"]["mcp"]["correct"], 1)
            self.assertIsNotNone(processes[1].poll())

    def check_identity(self, options, eligible):
        from opendata_agent_check.workspace import variation
        actions = self.api.actions
        base = self.finish(self.launch("trials", **options))
        self.assertEqual(base["view"]["tasks"]["counts"]["mcp"]["correct"], 1)
        eid = actions["saveEvaluation"](baseline=base["id"], name="Identity check")["id"]
        nonce = secrets.token_hex(16)
        plan = actions["evaluationPlan"](id=eid, nonce=nonce)
        self.assertEqual("identityNotice" in plan, not eligible)
        with patch.dict(self.w.docs[base["id"]]["tasks"], tool_version=None):
            setup = actions["baselinePlan"](id=eid, nonce=nonce, purpose="future")
            self.assertEqual(setup.get("identityNotice"), plan.get("identityNotice"))
            self.assertEqual(setup["bounds"], plan["bounds"])
        key = actions["runEvaluation"](id=eid, nonce=nonce, approval=plan["approval"])["id"]
        repeated = self.finish(key)
        self.assertEqual(repeated["view"]["tasks"]["counts"]["mcp"]["correct"], 1)
        gate = self.api.regression(key, 100, 0)
        self.assertEqual(gate["decision"], "within-limits" if eligible else "insufficient")
        self.assertEqual(gate["methods"][0]["matched"], int(eligible))
        self.assertEqual(gate["methods"][0]["lost"], 0)
        method, = self.api.variation([key])["methods"]
        self.assertEqual(method["common"], int(eligible))
        if not eligible:
            self.assertEqual(method["reason"], variation.MCP_IDENTITY)

    def test_portable_http(self):
        self.setup_site()
        self.check_identity(self.options, True)

    def test_portable_stdio(self):
        with self.stdio_site() as (args, _, release, processes):
            release.set()
            self.check_identity(args, False)
            self.assertEqual(len(processes), 2)

    def test_stop(self):
        self.setup_site()
        entered, release = threading.Event(), threading.Event()
        def hold(handler):
            if "tools/list" in self.fake.methods() and handler.command == "POST":
                entered.set()
                release.wait(6)
            self.fake.route(handler)
        self.portal.routes["/mcp"] = hold
        with self.assertRaises(Problem):
            self.launch("trials", attempts=3, **self.options)
        limits = local_mcp.limits(1, 3)
        key = self.launch("trials", attempts=3, **dict(self.options, mcp_review=self.options["mcp_review"] | limits))
        try:
            self.assertTrue(entered.wait(6))
            self.w.stop(key)
        finally:
            release.set()
        row = self.finish(key, "stopped")
        self.assertNotIn("access", row)
        self.assertEqual(len(self.fake.calls()), 1)
        self.assertIsNone(self.w.active)
        self.assertTrue(self.fake.deleted)
        self.finish(self.launch("trials", **self.options))

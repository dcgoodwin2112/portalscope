"""Live agent tests use only test portals and the loopback provider double."""

from copy import deepcopy
import json
from pathlib import Path
import secrets
import tempfile
import threading
import unittest

from opendata_agent_check import compare, netpolicy
from opendata_agent_check.tasks import scripted
from opendata_agent_check.workspace import experiments
from opendata_agent_check.workspace.api import Actions
from opendata_agent_check.workspace.engine import Problem, Workspace, allowed_sites, save
from . import fixtures
from .provider_fake import Provider, openai_reply, OPENAI_PATH
from .support import Portal
from .test_cli import run


class LiveAgents(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.portal = Portal(tls=False)
        self.addCleanup(self.portal.close)
        self.url = f"http://127.0.0.1:{self.portal.port}"
        self.data = deepcopy(fixtures.DATASETS)
        self.sites = allowed_sites([self.url], 0)
        self.open()
        self.addCleanup(lambda: self.w.close())

    def open(self):
        self.w = Workspace(self.root, self.sites, models=["local-test"])
        self.api = Actions(self.w)

    def start(self, action, **values):
        values.setdefault("nonce", secrets.token_hex(16))
        values.setdefault("interval", 0)
        return self.api.actions[action](**values)["id"]

    def finish(self, key, state="finished"):
        self.w.worker.join(12)
        row = self.api.read(key)["run"]
        self.assertEqual(row["state"], state, row["error"])
        return row

    def generate(self, platform="dkan", **values):
        self.portal.routes = getattr(fixtures, platform+"_routes")(self.url, datasets=self.data)
        row = self.finish(self.start("generate", url=self.url, **values))
        self.assertNotIn("fingerprint", json.dumps(row))
        self.q = row["view"]["questions"][0]
        self.settings = dict(source=row["id"], selected=[self.q["id"]])
        return row

    def trial(self, **options):
        return self.finish(self.start("trials", **(self.settings | options)))

    def parity(self, platform):
        src = self.generate(platform)
        key = src["id"]
        nonce = secrets.token_hex(16)
        row = self.trial(nonce=nonce, trace=True, attempts=2)
        self.assertEqual(self.trial(nonce=nonce, trace=True, attempts=2)["id"], row["id"])
        v = row["view"]
        self.assertEqual(v["trace"], "saved")
        self.assertEqual(v["tasks"]["pairs"][0]["both"], 2)
        self.assertEqual(len(v["journeys"]), 4)
        self.assertTrue(all(j["calls"][0]["shown"] and j["sent"] for j in v["journeys"]))
        self.assertTrue(all(j["calls"][0]["coverage"]["rows_kept"] == 7 for j in v["journeys"]))
        self.assertEqual(sum(j["guidance"] == "adapter" for j in v["journeys"]), 2)
        self.assertNotIn("fingerprint", json.dumps(row))
        folder = self.root / row["id"]
        self.assertEqual((folder/"trace.jsonl").stat().st_mode & 0o077, 0)
        # An equivalent CLI script on this fixture makes the same call and returns the visible total.
        table = self.q["fields"]["table_id"]
        url = ("/api/3/action/datastore_search?resource_id=" + table + "&limit=10&offset=0"
               if platform == "ckan" else "/api/1/datastore/query/" + table + "?limit=10&offset=0")
        script = self.root / "fixture-script"
        script.write_text(json.dumps(dict(format=scripted.FORMAT, default=[
            {"calls": [{"name": "fetch", "arguments": {"url": url}}]}, {"answer": "7"}])))
        out = self.root / "cli"
        code, _, err = run(["tasks", self.url+"/", "--provider", "scripted", "--model", str(script),
                            "--questions", str(folder / "questions.json"), "--conditions", "fetch,fetch-guided",
                            "--allow-private", "--interval", "0", "--trials", "2", "--out", str(out)])
        self.assertEqual((code, err), (0, ""))
        cli = compare.parse((out/"results.json").read_bytes())["tasks"]
        for name in ("counts", "trials", "pairs", "used", "skipped"):
            self.assertEqual(v["tasks"][name], cli[name])
        self.assertEqual(cli["counts"]["fetch"]["correct"], 2)
        again = self.trial(baseline=row["id"])
        self.assertFalse((self.root/again["id"]/"trace.jsonl").exists())
        pair = self.api.read(again["id"], row["id"])["delta"]
        self.assertEqual(len(pair["matched"]), 2)
        self.assertTrue(all(n == 1 for _, _, n in pair["matched"]))
        self.assertEqual(pair["conditions"][0]["pairs"], 1)
        self.assertNotIn("fingerprint", json.dumps(pair))
        self.api.edit(again["id"], "Private run label", True)
        saved = self.api.preview(again["id"], row["id"], True)["id"]
        report = self.api.report(saved)
        for artifact in report.values():
            for hidden in (self.url, self.q["sentence"], table, self.q["id"], "Private run label", "ANSWER:"):
                self.assertNotIn(hidden, artifact)
            self.assertIn("matched completions", artifact)
        self.w.close()
        (folder/"trace.jsonl").unlink()
        self.open()
        restored = self.api.read(row["id"])["run"]
        self.assertEqual(restored["view"]["trace"], "missing")
        self.assertEqual(restored["view"]["tasks"]["counts"], cli["counts"])
        self.assertEqual(self.api.report(saved), report)
        self.api.remove(key)
        self.api.remove(row["id"])
        self.assertFalse(folder.exists())

    def test_dkan_cli_parity(self):
        self.parity("dkan")

    def test_ckan_cli_parity(self):
        self.parity("ckan")

    def test_stale_and_changed_answer_not_compared(self):
        self.generate()
        first = self.trial()
        table = self.q["fields"]["table_id"]
        resource = next(r for d in self.data for r in d["resources"] if r["id"] == table)
        resource["table"]["rows"].pop()
        self.portal.routes = fixtures.dkan_routes(self.url, datasets=self.data)
        stale = self.trial()
        self.assertEqual(stale["view"]["tasks"]["admission"][0]["status"], "stale")
        self.assertFalse(stale["view"]["journeys"])
        self.generate()
        self.assertEqual(first["settings"]["selected"], self.settings["selected"])
        current = self.trial()
        delta = self.api.read(current["id"], first["id"])["delta"]
        self.assertEqual(delta["matched"], [])
        self.assertEqual(delta["conditions"][0]["pairs"], 0)

    def test_isolation_limits_and_replaced_set(self):
        row = self.generate()
        n = self.portal.count()
        for invalid in (dict(model="cloud", consent=True), dict(model="local-test"), dict(selected=[]),
                        dict(selected=["qfake"]), dict(tokens=9999), dict(seconds=3601), dict(attempts=True),
                        dict(budget=201), dict(trace=1), dict(conditions=["mcp"]), dict(guidance="file"),
                        dict(base_url=self.url), dict(url=self.url), dict(questions="/tmp/x")):
            with self.subTest(invalid=invalid), self.assertRaises((Problem, TypeError)):
                self.start("trials", **(self.settings | invalid))
        with self.assertRaises(Problem):
            self.start("start", url=self.url, baseline=row["id"])
        with self.assertRaises(Problem):
            self.api.preview(row["id"])
        path = self.root/row["id"]/"questions.json"
        path.write_bytes(path.read_bytes()+b" ")
        with self.assertRaises(Problem):
            self.start("trials", **self.settings)
        self.assertEqual(n, self.portal.count())
        with self.assertRaises(Problem):
            experiments.model_choices(["http://127.0.0.1"])
        with self.assertRaises(Problem):
            allowed_sites(["http://127.0.0.1:1234"], 0)

    def provider(self):
        path = "/api/1/datastore/query/"+self.q["fields"]["table_id"]+"?limit=2&offset=0"
        fake = Provider([openai_reply(calls=[("r", "fetch", {"url": path})], stop="tool_calls"),
                         openai_reply("ANSWER: 7")], tls=False)
        self.addCleanup(fake.close)
        # Route the dedicated model port to our ephemeral provider, never to a developer service.
        def dial(address, port, timeout):
            self.assertIn(port, (1234, self.portal.port))
            return netpolicy.dial(address, fake.port if port == 1234 else port, timeout)
        self.w.wiring = type("Wiring", (), {"dial": staticmethod(dial)})()
        self.settings.update(model="local-test", consent=True, conditions=["fetch"])
        return fake

    def test_local_provider_and_allowance(self):
        self.generate()
        fake = self.provider()
        row = self.trial()
        self.assertEqual(len(fake.requests), 2)
        self.assertTrue(all(path==OPENAI_PATH and "authorization" not in headers for path, headers, _ in fake.requests))
        self.assertNotIn(b"fingerprint", fake.requests[0][2])
        self.assertEqual(row["view"]["tasks"]["counts"]["fetch"]["correct"], 1)
        self.assertEqual(row["view"]["tokens"], 36)
        self.assertNotIn("ANSWER:", json.dumps(row))
        self.assertNotIn("127.0.0.1:1234", json.dumps(row))
        self.assertNotIn("local-test", self.api.preview(row["id"])["html"])
        scripted_row = self.trial(model="scripted", baseline=row["id"])
        report = self.api.preview(scripted_row["id"], row["id"])["markdown"]
        self.assertIn("Baseline method · Local model test", report)
        self.assertIn("the model", report)
        self.assertNotIn("local-test", report)
        fake.requests.clear()
        fake.script[0]["usage"]["prompt_tokens"] = 20000
        limited = self.trial(tokens=10000)
        self.assertEqual(len(fake.requests), 1)
        self.assertEqual(limited["view"]["tasks"]["ended"], "tokens")
        self.assertFalse(limited["view"]["journeys"][0]["calls"][0]["shown"])

    def test_stop_in_flight_and_late_delivery(self):
        self.generate()
        old = self.trial()
        fake = self.provider()
        waiting, release = threading.Event(), threading.Event()
        def block_second(handler):
            if fake.requests:
                waiting.set()
                release.wait(5)
            fake._serve(handler)
        fake.portal.routes[OPENAI_PATH] = block_second
        key = self.start("trials", **self.settings, baseline=old["id"], trace=True, attempts=2)
        try:
            self.assertTrue(waiting.wait(5))
            live = self.api.read(key, old["id"])
            self.assertTrue(live["delta"]["provisional"])
            self.assertFalse(live["delta"]["matched"])
            self.assertFalse(live["run"]["view"]["journeys"][0]["calls"][0]["shown"])
            self.assertEqual(live["run"]["activity"], "Waiting for local model")
            with self.assertRaises(Problem):
                self.api.remove(self.settings["source"])
            with self.assertRaises(Problem):
                self.start("generate", url=self.url)
            self.w.stop(key)
        finally:
            release.set()
        row = self.finish(key, "stopped")
        self.assertTrue(row["view"]["journeys"][0]["calls"][0]["shown"])
        self.assertEqual(len(fake.requests), 2)
        self.assertEqual(row["view"]["trace"], "not-saved")
        self.assertEqual(row["view"]["tokens"], 36)
        self.assertIn("Partial record", self.api.preview(key)["markdown"])
        self.assertFalse(self.api.read(key, old["id"])["delta"]["comparable"])

    def test_masked_prompt_requires_visible_fields(self):
        for dataset in self.data:
            dataset["title"] = r"Operations\Internal"
        self.generate()
        self.assertIn("masked", self.q["fields"]["dataset"])
        n = self.portal.count()
        with self.assertRaisesRegex(Problem, "masked"):
            self.start("trials", **self.settings, model="local-test", consent=True)
        self.assertEqual(self.portal.count(), n)

    def test_first_request_sent_before_retry(self):
        self.generate()
        fake = self.provider()
        fake.script[:] = [{"status": 503, "body": {}, "headers": [("Retry-After", "2")]}]
        waiting, release = threading.Event(), threading.Event()

        def hold(seconds):
            waiting.set()
            release.wait(5)

        self.w.wiring.sleep = hold
        key = self.start("trials", **self.settings)
        try:
            self.assertTrue(waiting.wait(5))
            self.assertTrue(self.api.read(key)["run"]["view"]["journeys"][0]["sent"])
            self.w.stop(key)
        finally:
            release.set()
        self.finish(key, "stopped")

    def test_stop_during_provider_retry(self):
        self.generate()
        fake = self.provider()
        fake.script[1] = {"status": 503, "body": {}, "headers": [("Retry-After", "2")]}
        waiting, release = threading.Event(), threading.Event()
        def hold(seconds):
            waiting.set()
            release.wait(5)
        self.w.wiring.sleep = hold
        key = self.start("trials", **self.settings)
        try:
            self.assertTrue(waiting.wait(5))
            self.assertIn(b'"role": "tool"', fake.requests[1][2])
            self.w.stop(key)
        finally:
            release.set()
        row = self.finish(key, "stopped")
        self.assertEqual(len(fake.requests), 2)
        self.assertTrue(row["view"]["journeys"][0]["calls"][0]["shown"])

    def test_interrupted_and_replaced_results(self):
        self.generate()
        first = self.trial()
        second = self.trial()
        self.w.close()
        key = first["id"]
        path = self.root/(key+".json")
        record = json.loads(path.read_bytes())
        record["state"] = "running"
        record["view"]["trace"] = "pending"
        save(path, record)
        path = self.root/second["id"]/"results.json"
        path.write_bytes(path.read_bytes()+b" ")
        n = self.portal.count()
        self.open()
        self.assertEqual(self.w.lookup(key)["state"], "interrupted")
        self.assertEqual(self.w.lookup(key)["view"]["trace"], "not-saved")
        self.assertEqual(self.w.lookup(second["id"])["state"], "failed")
        self.assertEqual(n, self.portal.count())

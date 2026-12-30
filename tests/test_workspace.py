"""The live workspace uses loopback fixtures, even when exercising public HTTPS policy."""

import json
import secrets
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path

from opendata_agent_check import compare
from opendata_agent_check.workspace.api import Actions
from opendata_agent_check.workspace.engine import Workspace, Problem, allowed_sites, target_url, save
from opendata_agent_check.workspace.server import ASSETS, Server
from . import fixtures
from .support import Portal, PUBLIC_IP, Wiring, tls_files
from .test_cli import run


class ColdStart(unittest.TestCase):
    def test_asset_burst(self):
        with Server() as server:
            self.assertGreaterEqual(server.request_queue_size, len(ASSETS))
            server.timeout = 3
            # Hold off accepting until a full page of asset requests is queued.
            clients = []
            try:
                for path in ASSETS:
                    client = socket.create_connection(server.server_address, timeout=3)
                    clients.append(client)
                    client.sendall(f"GET {path} HTTP/1.0\r\nHost: {server.authority}\r\n\r\n".encode())
                for client in clients:
                    server.handle_request()
                    with client.makefile("rb") as response:
                        self.assertIn(b" 200 ", response.readline())
                        self.assertTrue(response.read().partition(b"\r\n\r\n")[2])
            finally:
                for client in clients:
                    client.close()


class Live(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.portal = Portal(tls=False)
        self.addCleanup(self.portal.close)
        self.url = f"http://127.0.0.1:{self.portal.port}"
        self.sites = allowed_sites([self.url], 0)
        self.open()
        self.addCleanup(lambda: self.w.close())

    def open(self, **kwargs):
        self.w = Workspace(self.root, self.sites, **kwargs)
        self.api = Actions(self.w)

    def start(self, **kwargs):
        return self.w.start(**(dict(url=self.url, interval=0, nonce=secrets.token_hex(16)) | kwargs))["id"]

    def finish(self, **kwargs):
        key = self.start(**kwargs)
        self.w.worker.join(12)
        row = self.w.lookup(key)
        self.assertEqual(row["state"], "finished", row.get("error"))
        return key

    def test_dkan_reuse_parity_and_reports(self):
        self.portal.routes.update(fixtures.dkan_routes(self.url, state="bare"))
        nonce = secrets.token_hex(16)
        a = self.finish(nonce=nonce)
        count = self.portal.count()
        self.assertEqual(self.start(nonce=nonce), a)
        self.assertEqual(self.portal.count(), count)
        with self.assertRaises(Problem):
            self.start(nonce=nonce, budget=10)
        self.portal.routes.update(fixtures.dkan_routes(self.url, state="home"))
        b = self.finish(baseline=a, reuse=True)
        data = self.api.read(b, a)
        self.assertEqual(data["delta"]["unchanged"], 25)
        self.assertEqual(list(data["delta"]["changes"]), ["access.api-link"])
        self.assertEqual(data["run"]["view"]["rows"][2]["requests"], [2])
        self.assertEqual(data["run"]["view"]["rows"][2]["evidence"]["links"], 2)
        self.assertFalse(data["run"]["view"]["complete"])
        self.assertTrue(self.w.docs[b]["sample"]["reused"])
        self.assertNotIn("nonce", data["run"])
        directory = self.root / "cli"
        code, _, _ = run(["check", self.url, "--allow-private", "--interval", "0", "--same-sample",
                          str(self.root / a), "--out", str(directory)])
        self.assertEqual(code, 0)
        self.assertEqual(self.w.docs[b]["findings"], compare.load(directory)["findings"])
        self.api.edit(b, "sensitive-project", True)
        out = self.api.preview(b, a)
        for text in out.values():
            self.assertIn("1 changed · 25 unchanged", text)
            self.assertIn("required authentication", text)
            self.assertLess(text.index("home page now links"), text.index("Evidence appendix"))
            self.assertIn("access.api-link · fail → pass", text)
            self.assertIn("does not verify its destination", text)
            self.assertNotIn("CKAN API description check", text)
            for secret in ("127.0.0.1", "sensitive-project", "<script", "http://", "final_url", "00000000-"):
                self.assertNotIn(secret, text)
        key = self.api.preview(b, a, True)["id"]
        self.w.close()
        self.open(imports=[directory])
        self.assertTrue(self.w.lookup(b)["pinned"])
        self.assertEqual(self.api.report(key), out)
        self.api.delete_report(key)
        self.assertFalse(self.api.index()["reports"])
        imported = next(r["id"] for r in self.api.index()["runs"] if r["imported"])
        with self.assertRaises(Problem):
            self.api.remove(imported)
        self.assertEqual(self.api.read(imported, a)["delta"]["unchanged"], 25)
        self.api.remove(b)
        self.assertFalse((self.root / b).exists())
        self.assertTrue((directory / "results.json").exists())

    def test_ckan_item_and_partial_comparison(self):
        self.portal.routes.update(fixtures.ckan_routes(self.url))
        a = self.finish()
        self.portal.routes.update(fixtures.ckan_routes(self.url, sql=True))
        b = self.finish(baseline=a, reuse=True)
        delta = self.api.read(b, a)["delta"]
        self.assertEqual(delta["changes"]["api.sql"]["kind"], "changed")
        for text in self.api.preview(b, a).values():
            self.assertIn("No request was recorded for the CKAN API description check. A document may still exist.", text)
        from opendata_agent_check.workspace import reports
        recorded = self.api.read(b)["run"]
        description, = [row for row in recorded["view"]["rows"] if row["id"] == "api.description"]
        description["requests"] = [1]
        self.assertNotIn("CKAN API description check", " ".join(reports.summary(recorded)))
        self.assertEqual(len(delta["changes"]["api.sql"]["items"]), 1)
        self.assertEqual(delta["unchanged"], 25)
        from opendata_agent_check.workspace.engine import comparison
        partial = dict(self.w.docs[b], findings=self.w.docs[b]["findings"][:5])
        live = comparison(self.w.docs[a], partial, True)
        self.assertTrue(live["provisional"])
        self.assertEqual(live["changes"], {})
        self.assertEqual(live["unchanged"], 5)
        other = self.finish(url=self.url + "/another", budget=4)
        self.assertFalse(self.api.read(other, a)["delta"]["paired"])
        with self.assertRaises(Problem):
            self.start(url=self.url + "/another", baseline=a, reuse=True)

    def test_cancel_pacing_cursor_and_restart(self):
        self.portal.routes.update(fixtures.ckan_routes(self.url))
        key = self.start(interval=10)
        deadline = time.monotonic()+4
        while not self.w.lookup(key)["requests"] and time.monotonic() < deadline:
            time.sleep(.01)
        time.sleep(.05)
        row = self.api.read(key)["run"]
        self.assertEqual(row["state"], "running")
        self.assertEqual(row["requests"][0]["seq"], 1)
        self.assertNotIn("run", self.api.read(key, cursor=row["seq"]))
        with self.assertRaises(Problem):
            self.start()
        with self.assertRaises(Problem):
            self.api.preview(key)
        with self.assertRaises(Problem):
            Workspace(self.root)
        self.w.stop(key)
        self.w.worker.join(2)
        self.assertEqual(self.w.lookup(key)["state"], "stopped")
        self.assertEqual(self.portal.count(), 1)
        self.assertIn("Partial record", self.api.preview(key)["html"])
        baseline = self.finish()
        self.assertFalse(self.api.read(key, baseline)["delta"]["paired"])
        count = self.portal.count()
        save(self.root / (key+".json"), dict(self.w.lookup(key), state="running"))
        self.w.close()
        self.open()
        self.assertEqual(self.w.lookup(key)["state"], "interrupted")
        self.assertFalse(self.api.read(key, baseline)["delta"]["paired"])
        self.assertEqual(self.portal.count(), count)

    def test_origin_limits_and_import(self):
        for value in ("http://localhost", "http://127.0.0.1:1", "https://127.0.0.1", "https://user@portal.test",
                      "https://portal.test/%74oken=ABCDEF", "https://portal.test?key=xxx", "https://portal.test#fragment", "file:///tmp/results"):
            with self.assertRaises(Problem, msg=value):
                target_url(value, self.sites)
        for origin in ("http://127.0.0.1:1234", "http://127.0.0.1:9000", "https://portal.test", "http://portal.test="+PUBLIC_IP):
            with self.assertRaises(Problem):
                allowed_sites([origin], 9000)
        self.assertEqual(list(allowed_sites(["https://portal.test=127.0.0.1"], 0).values()), ["127.0.0.1"])
        for values in (dict(sample=True), dict(interval=-1), dict(budget=201), dict(reuse=True)):
            with self.assertRaises(Problem):
                self.start(**values)
        self.assertFalse(self.portal.hits)
        from opendata_agent_check.workspace.engine import import_check
        (self.root / "results.json").symlink_to(self.root / ".lock")
        with self.assertRaises(OSError):
            import_check(self.root)

    def test_public_https_and_redirect(self):
        portal = Portal(tls=True)
        self.addCleanup(portal.close)
        wiring = Wiring({"portal.test": [PUBLIC_IP]}, {PUBLIC_IP: portal.port})
        self.w.close()
        self.open(wiring=wiring, ca_file=tls_files()[0])
        url = "https://portal.test"
        portal.routes.update(fixtures.ckan_routes(url))
        key = self.finish(url=url)
        self.assertEqual(self.w.docs[key]["platform"]["name"], "ckan")
        self.assertTrue(wiring.dials)
        wiring.dials.clear()
        wiring.names["portal.test"] = ["127.0.0.1"]
        self.finish(url=url)
        self.assertFalse(wiring.dials)
        self.w.close()
        self.open()
        self.portal.routes["/"] = (302, {"Location": url + "/private"}, b"")
        self.finish()
        self.assertFalse(wiring.dials)
        self.assertNotIn("/private", portal.paths())

    def test_robots_and_unsupported(self):
        key = self.finish()
        self.assertIsNone(self.w.docs[key]["platform"])
        from opendata_agent_check.workspace.engine import comparison
        doc = self.w.docs[key]
        for live in (True, False):
            diff = comparison(doc, doc, live)
            self.assertFalse(diff["paired"])
            self.assertEqual(diff["changes"], {})
            self.assertEqual(diff["unchanged"], 0)
        self.portal.routes["/robots.txt"] = (200, {}, b"User-agent: *\nDisallow: /\n")
        self.portal.hits.clear()
        key = self.finish()
        self.assertEqual(self.portal.paths(), ["/robots.txt"])
        self.assertFalse(self.w.docs[key]["run"]["complete"])

    def test_inbound_boundary(self):
        server = Server()
        self.addCleanup(server.server_close)
        server.api = self.api
        threading.Thread(target=server.serve_forever, args=(.01,), daemon=True).start()
        self.addCleanup(server.shutdown)

        def post(action="index", token="", host=server.authority, origin=None, **more):
            body = json.dumps(dict(action=action, **more))
            text = (f"POST /api HTTP/1.0\r\nHost: {host}\r\nOrigin: {origin or 'http://'+server.authority}\r\n"
                    f"Authorization: Bearer {token}\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n{body}")
            with socket.create_connection(server.server_address, timeout=3) as client:
                client.sendall(text.encode())
                response = client.makefile("rb").read().decode()
                return int(response.split()[1]), json.loads(response.partition("\r\n\r\n")[2])

        code = server.code
        self.assertEqual(post()[0], 401)
        status, data = post("unlock", code=code)
        self.assertEqual(status, 200)
        token = data["token"]
        self.assertEqual(post("unlock", code=code)[0], 403)
        self.assertEqual(post(token=token)[0], 200)
        self.assertEqual(post(host="elsewhere.test", token=token)[0], 403)
        self.assertEqual(post(origin="http://localhost", token=token)[0], 403)
        self.assertEqual(post("start", token, nonce="0"*32, url=self.url, mcp_command="bad")[0], 400)
        self.assertEqual(post("starter")[0], 401)
        self.assertEqual(post("starter", token, origin="http://localhost")[0], 403)
        self.assertEqual(post("starter", token, url=self.url)[0], 400)
        self.assertEqual(post("starter", token, stage="unknown")[0], 400)
        self.assertEqual(post("starter", token, stage="after")[1]["after"]["status"], "pass")
        self.assertFalse(self.portal.hits)
        server.sessions["Bearer "+token] = 0
        self.assertEqual(post(token=token)[0], 401)

    def test_unknown_catalogue_size_and_import(self):
        self.portal.routes.update(fixtures.dkan_routes(self.url))
        key = self.finish(budget=3)
        self.assertIsNone(self.w.lookup(key)["view"]["sample"]["enumerated"])
        self.w.close()
        self.open(imports=[self.root / key])
        self.assertEqual(len(self.api.index()["runs"]), 2)

    def test_remove_checks_folder_before_deleting(self):
        key = self.finish()
        folder = self.root / key
        (folder / "notes.txt").write_text("keep me")
        with self.assertRaises(Problem):
            self.api.remove(key)
        self.assertEqual(compare.load(folder), self.w.docs[key])
        self.assertEqual((folder / "notes.txt").read_text(), "keep me")

    def test_digest_guards_unprojected_sample_keys(self):
        self.portal.routes.update(fixtures.ckan_routes(self.url))
        key = self.finish()
        rerun = self.finish(baseline=key, reuse=True)
        self.w.close()
        saved = self.root / key / "results.json"
        doc = json.loads(saved.read_bytes())
        doc["sample"]["seed"] = "replaced"
        saved.write_text(json.dumps(doc))
        self.open()
        self.assertEqual(self.w.lookup(key)["state"], "failed")
        self.assertEqual(self.api.read(rerun)["run"]["state"], "finished")
        self.assertIn("Findings", self.api.preview(rerun)["markdown"])

    def test_reject_replaced_baseline(self):
        self.portal.routes.update(fixtures.ckan_routes(self.url))
        key = self.finish()
        doc = self.w.docs[key]
        self.w.close()
        doc["run"]["target"] = "https://other.test/"
        (self.root / key / "results.json").write_text(json.dumps(doc))
        self.open()
        self.assertEqual(self.w.lookup(key)["state"], "failed")
        with self.assertRaises(Problem):
            self.start(baseline=key, reuse=True)

    def test_redacted_identity_and_evidence(self):
        from opendata_agent_check.workspace.engine import comparison, projection
        self.portal.routes.update(fixtures.dkan_routes(self.url))
        key = self.finish()
        doc = self.w.docs[key]
        self.assertTrue(comparison(doc, doc, False)["paired"])
        doc["findings"][0]["evidence"] = {"api_key": "secret-string", "password": "secret-string"}
        self.assertNotIn("secret-string", json.dumps(projection(doc)))
        doc["run"]["target"] = "https://portal.test/token=REDACTED"
        self.assertFalse(comparison(doc, doc, False)["paired"])

    def test_no_work_during_drain(self):
        self.w.shutdown()
        self.assertTrue(self.w.cancel.is_set())
        with self.assertRaises(Problem):
            self.start()
        with self.assertRaises(Problem):
            Workspace(self.root)

    def test_no_work_after_close(self):
        self.w.close()
        with self.assertRaises(Problem):
            self.start()

    def test_import_bounds_and_version_masking(self):
        from opendata_agent_check.workspace.engine import comparison, import_check
        key = self.finish()
        source = self.root / key / "results.json"
        doc = json.loads(source.read_bytes())
        doc["tool"]["version"] = "HIDDEN\u200bVALUE"
        diff = comparison(self.w.docs[key], doc, False)
        self.assertNotIn("HIDDEN", str(diff["notes"]))
        doc["run"]["limits"]["min_interval_seconds"] = float("inf")
        source.write_text(json.dumps(doc))
        with self.assertRaises(Problem):
            import_check(self.root / key)
        doc["run"]["limits"]["min_interval_seconds"] = 1
        doc["findings"][0].update(id="mcp.connect", layer=5)
        source.write_text(json.dumps(doc))
        with self.assertRaises(Problem):
            import_check(self.root / key)

    def test_international_name_and_full_item_count(self):
        import copy
        from opendata_agent_check.workspace.engine import comparison
        with self.assertRaises(Problem):
            target_url("https://faß.example.org/", allowed_sites(["https://fass.example.org=127.0.0.1"], 0))
        with self.assertRaises(Problem):
            allowed_sites(["https://faß.example.org=127.0.0.1"], 0)
        self.assertEqual(target_url("https://xn--fa-hia.example.org/", {}), "https://xn--fa-hia.example.org/")
        self.portal.routes.update(fixtures.ckan_routes(self.url))
        first = self.w.docs[self.finish()]
        second = copy.deepcopy(first)
        for doc, outcome in [(first, "fail"), (second, "pass")]:
            finding = next(f for f in doc["findings"] if f["id"] == "api.datastore")
            finding.update(status=outcome, items=[dict(key=str(i), status=outcome, detail="", reason=None)
                                                 for i in range(60)])
            compare.parse(json.dumps(doc).encode())
        self.assertEqual(len(compare.compare(first, second)["changed"][0]["items"]), 50)
        changes = comparison(first, second, False)["changes"]
        self.assertEqual(len(changes["api.datastore"]["items"]), 60)

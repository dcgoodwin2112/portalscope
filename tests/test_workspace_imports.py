"""Bulk imports use raw, bounded local previews and a shared portal-only worker."""

import json
import secrets
import socket
import threading
import unittest
from unittest.mock import patch

from opendata_agent_check.workspace import imports
from opendata_agent_check.workspace.engine import Problem
from opendata_agent_check.workspace.server import Server
from . import fixtures, test_workspace_builder as author, test_workspace_calculations as calculations
from .ckan_guidance import sample
from .provider_fake import openai_reply


def document(rows):
    return json.dumps(dict(format=imports.FORMAT, questions=rows))


class Bulk(unittest.TestCase):
    def setup_table(self, platform="ckan"):
        author.Builder.setup_table(self, platform)
        self.table = self.a.q["fields"]["table_id"]
        self.entry = dict(table=self.table, operation="sum", column="outlays_usd", question="How much was paid?")
        self.other = dict(table=self.table, operation="grouped-counts", column="status", question="How many per status?")
        self.a.portal.hits.clear()

    def preview(self, entries):
        return self.api["previewImport"](source=self.source, file=document(entries))

    def specs(self, entries):
        return [dict(number=i, **{k: r[k] for k in ("anchor", "operation", "column", "question")})
                for i, r in enumerate(self.preview(entries)["rows"], 1)]

    def check(self, rows):
        args = dict(nonce=secrets.token_hex(16), source=self.source, rows=rows)
        self.id = self.api["checkImport"](**args)["id"]
        self.assertEqual(self.api["checkImport"](**args)["id"], self.id)
        self.a.w.worker.join(8)
        self.assertIsNone(self.a.w.active)
        return self.api["draft"](id=self.id)

    def save(self, ids):
        args = dict(nonce=secrets.token_hex(16), id=self.id, selected=ids)
        key = self.api["saveQuestion"](**args)["id"]
        self.assertEqual(self.api["saveQuestion"](**args)["id"], key)
        return self.a.api.read(key)["run"]

    def test_local_only(self):
        self.setup_table()
        before = self.a.api.index()
        fake = self.a.provider()
        for data in ('{"format":"portalscope/questions/1","questions":[{"table":"x","ta\\u0062le":"y"}]}',
                     '{"format":"bad","format":"portalscope/questions/1","questions":[{}]}',
                     document([self.entry]) + " " * 32768, document([]), document([self.entry] * 16),
                     document([float("nan")]), "[" * 2000, document([self.entry]).replace("/1", "/2"),
                     '{"format":"portalscope/questions/1","questions":[{}],"url":"bad"}'):
            with self.assertRaises(Problem):
                self.api["previewImport"](source=self.source, file=data)
        cases = [dict(answer="123"), dict(column="password"), dict(question="=SUM(A1:A2)"),
                 dict(question="<script>alert(1)</script>"), dict(table="https://bad.example/"),
                 dict(table="//bad.example/path"), dict(question="javascript:alert(1)"),
                 dict(question="Bearer private-value"), dict(question="foo? token=secret"),
                 dict(question="DROP TABLE tests"), dict(question="Total? $(curl example.com)"),
                 dict(question="Use example.org/logs"), dict(question="Can you check 192.168.1.20/test?"),
                 dict(question="ssh:foo"), dict(question="api_token private-value"),
                 dict(question="Client_Secret private-value"), dict(question="private_key private-value"),
                 dict(question="SELECT SUM(price)"), dict(column=["x"]), dict(operation="sql")]
        for patch_row in cases:
            row = self.preview([self.entry | patch_row])["rows"][0]
            self.assertTrue(row["issue"], patch_row)
            self.assertNotIn("private-value", str(row))
        rejected = self.preview([self.entry | dict(operation="row-count", column="password")])["rows"][0]
        self.assertEqual((rejected["column"], rejected["operation"]), ("", ""))
        self.assertIn("Rejected field", rejected["issue"])
        self.assertEqual(before, self.a.api.index())
        self.assertFalse(self.a.portal.hits or fake.requests)
        self.assertIsNone(self.a.w.draft)

    def test_mapping(self):
        self.setup_table()
        base = dict(dataset="one", resource="r1", dataset_title="Expenses", resource_title="Payments")
        tables = {"a": base, "b": dict(base, dataset="two", resource="r2")}
        with patch.object(imports, "tables", return_value=tables):
            rows = self.preview([self.entry | dict(table="Payments", **opts)
                                 for opts in ({}, dict(dataset="two"))] + [self.entry])["rows"]
            self.assertEqual([r["anchor"] for r in rows], ["", "b", ""])
            self.assertIn("Multiple", rows[0]["issue"])
            self.assertFalse(rows[1]["issue"])
            self.assertIn("No match", rows[2]["issue"])
        fixed = self.specs([self.entry | dict(table="unknown")])
        fixed[0]["anchor"] = self.a.q["id"]
        self.assertFalse(self.a.portal.hits)
        self.assertEqual(self.check(fixed)["state"], "verified")

    def test_revalidate(self):
        self.setup_table()
        row = self.specs([self.entry])[0]
        for change in (dict(anchor="invalid"), dict(operation="eval"), dict(question="https://example.invalid"),
                       dict(question="=1+2"), dict(question="Check example.org/logs"), dict(column="private_key"), dict(column=""),
                       dict(operation="row-count"), dict(number=True), dict(answer="1"), dict(question=None)):
            with self.assertRaises(Problem, msg=change):
                self.check([row | change])
        for bad in ([], [row, row], [row] * 16):
            with self.assertRaises(Problem):
                self.check(bad)
        self.assertFalse(self.a.portal.hits)

    def test_shared_check(self):
        for platform in ("ckan", "dkan"):
            self.setup_table(platform)
            single = self.check(self.specs([self.entry]))
            count = len(self.a.portal.hits)
            self.assertGreater(count, 0)
            self.a.portal.hits.clear()
            result = self.check(self.specs([self.entry, self.other, self.entry, self.entry | dict(column="gone")]))
            self.assertEqual(len(self.a.portal.hits), count)
            self.assertEqual(result["requests"], single["requests"])
            first, second, duplicate, missing = result["rows"]
            self.assertIn("Duplicate", duplicate["error"])
            self.assertIn("Field missing", missing["error"])
            ids = [r["question"]["id"] for r in (first, second)]
            self.assertNotIn("123461.69", json.dumps(result))
            self.assertEqual(self.api["reveal"](id=self.id, question=ids[0])["answer"], "123461.69")
            self.assertEqual(self.api["reveal"](id=self.id, question=ids[1])["answer"], "2 1")
            with self.assertRaises(Problem):
                self.api["reveal"](id=self.id, question=self.a.q["id"])
            for bad in (None, [], ids*2, [self.a.q["id"]]):
                with self.assertRaises(Problem):
                    self.save(bad)
            saved = self.save(ids)
            self.assertEqual(saved["settings"]["addedIds"], ids)
            self.assertEqual(saved["view"]["questions"][:-2], self.src["view"]["questions"])
            self.assertEqual(saved["aggregateIds"], [])
            self.assertNotIn("123461.69", json.dumps([saved, self.a.api.index()]))
            with self.assertRaises(Problem):
                self.save(ids[:1])
            self.a.api.remove(self.source)
            self.a.w.close()
            self.a.open()
            run = self.a.trial(source=saved["id"], selected=ids)
            self.assertEqual(run["view"]["tasks"]["counts"]["fetch"]["correct"], 2)
            self.a.api.remove(saved["id"])
            self.assertFalse((self.a.root/saved["id"]).exists())

    def test_grant_eligibility(self):
        for platform in ("ckan", "dkan"):
            self.a = calculations.Calculations.workspace(self, platform, sample()[0], grant=True)
            self.api, self.source = self.a.api.actions, self.src["id"]
            data = dict(table=self.a.q["fields"]["table_id"], column="amount_usd",
                        operation="sum", question="How much was awarded in total?")
            fake = self.a.provider()
            draft = self.check(self.specs([data]))
            selected = [draft["rows"][0]["question"]["id"]]
            saved = self.save(selected)
            self.assertIn(selected[0], saved["aggregateIds"])
            self.assertFalse(fake.requests)
            fake.script[:] = [openai_reply("ANSWER: 0")]
            run = self.a.trial(source=saved["id"], selected=selected, trace=True, aggregates=True)
            payload = fake.requests[0][2]
            self.assertEqual(len(json.loads(payload)["tools"]), 8)
            self.assertIn(data["question"].encode(), payload)
            for value in (payload, (self.a.root / run["id"] / "trace.jsonl").read_bytes(),
                          self.a.api.preview(run["id"])["markdown"].encode()):
                self.assertNotIn(b"96494500", value)

    def test_budget_across_tables(self):
        self.setup_table()
        self.a.data = fixtures.DATASETS
        self.src = self.a.generate("ckan")
        self.source = self.src["id"]
        entries = [dict(table=q["fields"]["table_id"], operation="row-count", question="How many records?")
                   for q in self.src["view"]["questions"] if q["template"] == "row-count"][:2]
        self.assertEqual(len(entries), 2)
        self.a.portal.hits.clear()
        self.check(self.specs(entries[:1]))
        budget = len(self.a.portal.hits)
        self.a.w.records[self.source]["settings"]["budget"] = budget
        self.a.portal.hits.clear()
        checked = self.check(self.specs(entries))
        self.assertEqual(len(self.a.portal.hits), budget)
        self.assertIn("question", checked["rows"][0])
        self.assertIn("error", checked["rows"][1])

    def test_subset_and_admission(self):
        self.setup_table()
        fake = self.a.provider()
        result = self.check(self.specs([self.entry, self.other]))
        key = result["rows"][0]["question"]["id"]
        saved = self.save([key])
        self.assertEqual(saved["questionCount"], self.src["questionCount"]+1)
        args = dict(source=saved["id"], selected=[key], model="local-test")
        with self.assertRaises(Problem):
            self.a.start("trials", **args)
        with self.assertRaises(Problem):
            self.a.start("trials", **args, consent=True, aggregates=True)
        self.rows[0]["outlays_usd"] = "0"
        self.a.portal.routes = fixtures.ckan_routes(self.a.url, datasets=self.a.data)
        run = self.a.trial(**args, consent=True)
        self.assertEqual(run["view"]["tasks"]["admission"][0]["status"], "stale")
        self.assertFalse(fake.requests)

    def test_bulk_then_single(self):
        self.setup_table()
        batch = self.check(self.specs([self.entry, self.other]))
        saved = self.save([r["question"]["id"] for r in batch["rows"]])
        self.args["source"] = saved["id"]
        single = author.Builder.build(self, **self.spec)
        revision = author.Builder.save(self)
        self.assertEqual(revision["settings"]["added"], single["question"]["id"])
        self.assertNotIn("addedIds", revision["settings"])

    def test_cancel_and_digest(self):
        self.setup_table()
        rows = self.specs([self.entry, self.other])
        gate = threading.Event()
        with patch.object(imports.Batch, "inspect", lambda job: gate.wait(4) and dict(state="verified")):
            key = self.api["checkImport"](nonce=secrets.token_hex(16), source=self.source, rows=rows)["id"]
            try:
                with self.assertRaises(Problem):
                    self.a.api.remove(self.source)
                self.api["stop"](id=key)
            finally:
                gate.set()
                self.a.w.worker.join(5)
        self.assertEqual(self.api["draft"](id=key)["state"], "stopped")
        with self.assertRaises(Problem):
            self.api["saveQuestion"](id=key, nonce=secrets.token_hex(16), selected=["unverified"])
        result = self.check(rows)
        self.assertEqual(self.api["stop"](id=self.id), {})
        self.assertFalse(self.a.w.cancel.is_set())
        self.assertEqual(self.api["draft"](id=self.id)["state"], "verified")
        p = self.a.root / self.source / "questions.json"
        p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaises(Problem):
            self.save([result["rows"][0]["question"]["id"]])
        self.assertEqual(len(self.a.api.index()["runs"]), 1)

    def test_transport(self):
        self.setup_table()
        server = Server()
        self.addCleanup(server.server_close)
        server.api = self.a.api
        threading.Thread(target=server.serve_forever, args=(.01,), daemon=True).start()
        self.addCleanup(server.shutdown)
        token = server.unlock(server.code)

        def post(path="/api/import", action="previewImport", auth=token, pad=9000):
            body = json.dumps(dict(action=action) if action == "index" else
                              dict(action=action, source=self.source, file=document([self.entry]) + " " * pad))
            request = (f"POST {path} HTTP/1.0\r\nHost: {server.authority}\r\nOrigin: http://{server.authority}\r\n"
                       f"Authorization: Bearer {auth}\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n{body}")
            with socket.create_connection(server.server_address, timeout=3) as client:
                client.sendall(request.encode())
                return int(client.makefile("rb").readline().split()[1])

        self.assertEqual(post(), 200)
        self.assertEqual(post(auth="bad"), 401)
        self.assertEqual(post(action="index"), 400)
        self.assertEqual(post(path="/api"), 413)
        self.assertEqual(post(pad=74000), 413)
        self.assertFalse(self.a.portal.hits)

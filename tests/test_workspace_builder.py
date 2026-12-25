"""Portal-only question editing, admission and private reference isolation."""

import json
import secrets
import threading
import unittest
from unittest.mock import patch

from opendata_agent_check.tasks import questions as q
from opendata_agent_check.workspace import builder
from opendata_agent_check.workspace.engine import Problem
from . import fixtures, test_workspace_calculations as calculations
from .provider_fake import openai_reply


class Builder(unittest.TestCase):
    def setup_table(self, platform="ckan"):
        self.a = calculations.Calculations.workspace(self, platform, [
            dict(id=i, price="1", outlays_usd=v, status=s, password="123", invalid="x")
            for i, (v, s) in enumerate([("123456", "B"), ("3.19", "A"), ("2.50", "A")])])
        self.api = self.a.api.actions
        self.source = self.src["id"]
        self.args = dict(source=self.source, anchor=self.a.q["id"])
        self.spec = dict(template="sum", column="outlays_usd", wording="What did we pay out?")

    def build(self, **spec):
        nonce = secrets.token_hex(16)
        args = self.args | spec
        self.id = self.api["build"](nonce=nonce, **args)["id"]
        self.assertEqual(self.api["build"](nonce=nonce, **args)["id"], self.id)
        self.a.w.worker.join(8)
        self.assertIsNone(self.a.w.active)
        return self.api["draft"](id=self.id)

    def save(self):
        nonce = secrets.token_hex(16)
        result = self.api["saveQuestion"](id=self.id, nonce=nonce)
        self.assertEqual(self.api["saveQuestion"](id=self.id, nonce=nonce), result)
        return self.a.api.read(result["id"])["run"]

    def test_revision_and_restore(self):
        for platform in ("ckan", "dkan"):
            self.setup_table(platform)
            original = self.a.root / self.source / "questions.json"
            before = original.read_bytes()
            fields = self.build()
            self.assertNotIn("rows", fields)
            self.assertIn("sum", fields["fields"]["outlays_usd"])
            self.assertNotIn("password", fields["fields"])
            self.assertNotIn("sum", fields["fields"]["id"])
            with self.assertRaises(Problem):
                self.save()
            draft = self.build(**self.spec)
            self.assertEqual(draft["state"], "verified", draft)
            self.assertEqual(self.api["reveal"](id=self.id), {"answer": "123461.69"})
            row = self.save()
            self.assertEqual(original.read_bytes(), before)
            self.assertEqual(row["view"]["questions"][:-1], self.src["view"]["questions"])
            self.assertEqual(row["settings"]["parent"], self.source)
            item = row["view"]["questions"][-1]
            self.assertEqual(item, draft["question"])
            self.assertTrue(item["custom"])
            run = self.a.trial(source=row["id"], selected=[item["id"]])
            self.assertEqual(run["view"]["tasks"]["pairs"][0]["both"], 1)
            self.args["source"] = row["id"]
            self.build(**self.spec)
            with self.assertRaises(Problem):
                self.save()
            changed = self.build(**(self.spec | dict(wording="How much in total?")))
            self.assertNotEqual(changed["question"]["id"], item["id"])
            self.a.api.remove(self.source)
            self.a.w.close()
            self.a.open()
            self.assertEqual(self.a.api.read(row["id"])["run"]["state"], "finished")

    def test_private(self):
        self.setup_table("dkan")
        fake = self.a.provider()
        draft = self.build(**self.spec)
        row = self.save()
        self.assertFalse(fake.requests)
        fake.script[:] = [openai_reply("ANSWER: 0")]
        run = self.a.trial(source=row["id"], selected=[row["settings"]["added"]], trace=True)
        payload = fake.requests[0][2]
        self.assertIn(self.spec["wording"].encode(), payload)
        for data in (payload, json.dumps([draft, self.a.api.index(), row, run]).encode(),
                     (self.a.root / row["id"] / "questions.json").read_bytes(),
                     (self.a.root / run["id"] / "trace.jsonl").read_bytes(),
                     self.a.api.preview(run["id"])["markdown"].encode()):
            self.assertNotIn(b"123461.69", data)
        self.assertNotIn("fingerprint", json.dumps(draft))
        self.assertNotIn(b"fingerprint", payload)

    def test_limits(self):
        self.setup_table()
        for bad in (dict(anchor="bad"), dict(template="hand"), dict(wording="a\nb"), dict(wording="a"*301),
                    dict(wording="https://example.org"), dict(wording="password=secret"), dict(wording="")):
            with self.assertRaises(Problem):
                self.api["build"](nonce=secrets.token_hex(16), **(self.args | self.spec | bad))
        with self.assertRaises(TypeError):
            self.api["build"](nonce=secrets.token_hex(16), **self.args, **self.spec, answer="0")
        for field in ("password", "missing", "invalid", "id"):
            self.assertEqual(self.build(**(self.spec | dict(column=field)))["state"], "failed")
            with self.assertRaises(Problem):
                self.api["reveal"](id=self.id)
        self.build(**self.spec)
        old = self.id
        self.build(**self.spec)
        with self.assertRaises(Problem):
            self.api["reveal"](id=old)
        self.assertTrue(0 < self.api["draft"](id=self.id)["remainingMs"] <= 600000)
        self.a.w.draft.expires = 1
        with self.assertRaises(Problem):
            self.api["reveal"](id=self.id)
        with self.assertRaises(Problem):
            self.save()

    def test_calculations(self):
        self.setup_table()
        for template, answer in zip(q.CUSTOM, ("3", "3", "123461.69", "41153.90", "2.5", "123456", "2 1"), strict=True):
            column = {"row-count": "", "grouped-counts": "status"}.get(template, "outlays_usd")
            draft = self.build(template=template, column=column, wording="What is the result?")
            self.assertEqual(draft["state"], "verified", draft)
            self.assertNotIn("rows", draft)
            self.assertNotIn("answer", draft)
            self.assertEqual(self.api["reveal"](id=self.id)["answer"], answer)
            if template == "average":
                self.assertIn("two decimal places", draft["prompt"])
            if template == "grouped-counts":
                self.assertIn("separated by spaces", draft["prompt"])
                self.assertEqual(draft["question"]["fields"]["category 1"], "A")
            self.assertIn("untrusted data", draft["prompt"])

    def test_stale(self):
        self.setup_table()
        self.build(**self.spec)
        row = self.save()
        for value, status in (("0", "stale"), ("bad", "ungradable")):
            self.rows[0]["outlays_usd"] = value
            self.a.portal.routes = fixtures.ckan_routes(self.a.url, datasets=self.a.data)
            run = self.a.trial(source=row["id"], selected=[row["settings"]["added"]])
            self.assertEqual(run["view"]["tasks"]["admission"][0]["status"], status)
            self.assertFalse(run["view"]["tasks"]["trials"])

    def test_changed_source(self):
        self.setup_table()
        self.build(**self.spec)
        path = self.a.root / self.source / "questions.json"
        path.write_bytes(path.read_bytes()+b" ")
        with self.assertRaises(Problem):
            self.save()
        with self.assertRaises(Problem):
            self.build(**self.spec)

    def test_missing_table(self):
        self.setup_table()
        self.a.data[0]["resources"] = []
        self.a.portal.routes = fixtures.ckan_routes(self.a.url, datasets=self.a.data)
        result = self.build(**self.spec)
        self.assertEqual(result["state"], "failed")
        self.assertIn("complete table in this dataset", result["error"])
        with self.assertRaises(Problem):
            self.save()

    def test_stop(self):
        self.setup_table()
        gate = threading.Event()
        with patch.object(builder.Draft, "inspect", lambda d: gate.wait(5) and dict(state="verified")):
            key = self.api["build"](nonce=secrets.token_hex(16), **self.args, **self.spec)["id"]
            try:
                self.assertEqual(self.api["index"]()["building"]["id"], key)
                with self.assertRaises(Problem):
                    self.a.api.remove(self.source)
                with self.assertRaises(Problem):
                    self.a.start("trials", **self.a.settings)
                self.api["stop"](id=key)
            finally:
                gate.set()
                self.a.w.worker.join(5)
        self.assertEqual(self.api["draft"](id=key)["state"], "stopped")
        with self.assertRaises(Problem):
            self.api["reveal"](id=key)

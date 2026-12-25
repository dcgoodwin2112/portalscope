"""Private grading across revision, admission, model delivery, reports and review."""

import json
import secrets
import unittest
from unittest.mock import patch

from opendata_agent_check.workspace import grading, reports
from opendata_agent_check.workspace.engine import Problem
from . import test_workspace_builder as author
from .provider_fake import openai_reply


class Grading(unittest.TestCase):
    def setUp(self):
        author.Builder.setup_table(self)
        self.table = self.a.q["fields"]["table_id"]
        self.number = dict(table=self.table, question="How much was paid?", column="outlays_usd",
                           kind="number", answer="7834291.29", author="Finance team", source="Approved ledger",
                           reviewed="2026-12-16")
        self.text = dict(self.number, kind="text", question="Who manages this fund?", answer="Lake County")
        self.groups = dict(self.number, kind="grouped-counts", question="How many per status?", column="status",
                           categories=["Active", "Closed"], answer="345 678")
        self.manual = dict(table=self.table, kind="manual", question="What is the purpose of these payments?")
        self.a.portal.hits.clear()

    def stage(self, *entries, source=None):
        file = json.dumps(dict(format=grading.FORMAT, questions=entries))
        draft = self.api["stageGrading"](nonce=secrets.token_hex(16), source=source or self.source, file=file)
        self.id = draft["id"]
        return draft

    def save(self, *entries, source=None):
        draft = self.stage(*entries, source=source)
        self.assertEqual(draft["state"], "verified", draft)
        ids = [r["question"]["id"] for r in draft["rows"] if "question" in r]
        key = self.api["saveQuestion"](id=self.id, nonce=secrets.token_hex(16), selected=ids)["id"]
        return dict(source=key, selected=ids)

    def test_isolation(self):
        provider = self.a.provider()
        draft = self.stage(self.number, self.text, self.groups, self.manual)
        self.assertFalse(self.a.portal.hits or provider.requests)
        for row in draft["rows"]:
            with self.assertRaises(Problem):
                self.api["reveal"](id=self.id, question=row["question"]["id"])
        args = self.save(self.number, self.text, self.groups, self.manual)
        folder = self.a.root / args["source"]
        key = folder / grading.KEYS
        self.assertEqual(key.stat().st_mode & 0o777, 0o600)
        self.assertIn(self.text["answer"], key.read_text())
        with self.assertRaises(Problem):
            self.a.start("trials", **args, trace=True)
        with self.assertRaises(Problem):
            self.a.start("trials", **args, model="local-test")
        provider.script[:] = [openai_reply("ANSWER: 999")] * 4
        run = self.a.trial(**args)
        self.assertEqual(len(provider.requests), 4)
        payloads = b"".join(x[2] for x in provider.requests)
        self.assertNotIn(b"Finance team", payloads)
        self.assertIsNone(self.a.w.docs[run["id"]]["tasks"]["questions"][-1]["fingerprint"])
        self.assertNotIn(b"Approved ledger", payloads)
        report = self.a.api.preview(run["id"])["markdown"]
        self.assertIn("Finance team", report)
        self.assertIn("Approved ledger", report)
        self.assertIn("2026-12-16", report)
        self.assertIn("Manual review", report)
        public = json.dumps([self.a.api.index(), self.a.api.read(args["source"]), run, draft, report]).encode()
        self.assertFalse((self.a.root/run["id"]/grading.KEYS).exists())
        artifacts = [f.read_bytes() for folder in (folder, self.a.root/run["id"]) for f in folder.iterdir()
                     if f.name != grading.KEYS]
        for data in [public, payloads, *artifacts]:
            for entry in (self.number, self.text, self.groups):
                self.assertNotIn(entry["answer"].encode(), data)
        self.a.api.remove(args["source"])
        self.assertFalse(key.exists())
        self.assertIsNone(self.a.w.draft)
        self.assertIn("Finance team", self.a.api.preview(run["id"])["markdown"])

    def test_grades(self):
        fake = self.a.provider()
        args = self.save(self.number, self.text, self.groups, dict(self.groups, format="json"), self.manual)
        fake.script[:] = [openai_reply(x) for x in ("ANSWER: 7834291.30", 'ANSWER: "lake  county"',
                           "ANSWER: 345 678", '{"Closed":678,"Active":345}', "ANSWER: Detailed context")]
        run = self.a.trial(**args)
        tasks = run["view"]["tasks"]
        self.assertEqual([x["outcome"] for x in tasks["trials"]],
                         ["wrong", "correct", "correct", "correct", "ungraded"])
        counts = tasks["counts"]["fetch"]
        self.assertEqual((counts["completed"], counts["ungraded"]), (4, 1))
        self.assertNotIn("Detailed context", json.dumps(run))
        self.assertEqual(self.api["review"](id=run["id"], trial=5)["reply"], "ANSWER: Detailed context")
        with self.assertRaises(Problem):
            self.api["review"](id=run["id"], trial=1)
        with self.assertRaises(Problem):
            self.api["review"](id=run["id"], trial=1, decision="accepted")
        self.api["review"](id=run["id"], trial=5, decision="accepted")
        self.assertIn("1 accepted", self.a.api.preview(run["id"])["markdown"])
        self.a.w.close()
        self.a.open()
        restored = self.a.api.read(run["id"])["run"]
        self.assertEqual(restored["state"], "finished")
        self.assertEqual(restored["view"]["reviews"], {"5":"accepted"})
        self.assertEqual(restored["view"]["tasks"]["counts"]["fetch"], counts)
        self.a.api.remove(run["id"])
        self.assertFalse((self.a.root / run["id"] / grading.REPLIES).exists())

    def test_review_delivery(self):
        args = self.save(self.manual)
        fake = self.a.provider()
        path = "/api/3/action/datastore_search?resource_id=" + self.table + "&limit=1"
        fake.script[:] = [openai_reply(calls=[("r", "fetch", {"url": path})], stop="tool_calls"),
                          openai_reply("Private observation"), openai_reply("No evidence")]
        run = self.a.trial(**args, attempts=2)
        self.assertEqual(run["reviewEvidence"], {"1": "delivered", "2": "no-call"})
        report = self.a.api.preview(run["id"])["markdown"]
        self.assertIn("Portal data delivered before 1 of 2 manual replies", report)
        self.assertNotIn("Private observation", report)
        self.assertFalse(run["view"]["tasks"]["counts"]["fetch"]["completed"])
        view = run["view"]
        call = view["journeys"][0]["calls"][0]
        response = next(r for r in run["requests"] if r["seq"] in call["requests"])
        response["status"] = 302
        self.assertEqual(reports.review_evidence(run)["1"], "no-data")
        response["status"] = 200
        call["shown"] = False
        self.assertEqual(reports.review_evidence(run)["1"], "not-delivered")
        call.update(shown=True, state="error")
        self.assertEqual(reports.review_evidence(run)["1"], "no-data")
        view["journeys"] = []
        self.assertEqual(reports.review_evidence(run)["1"], "unknown")

    def test_manual_decline(self):
        args = self.save(self.manual)
        self.assertFalse((self.a.root/args["source"]/grading.KEYS).exists())
        run = self.a.trial(**args)
        for counts in run["view"]["tasks"]["counts"].values():
            self.assertEqual((counts["completed"], counts["no_answer"], counts["ungraded"]), (0, 0, 1))
        self.assertEqual(run["view"]["tasks"]["pairs"][0]["both"], 0)
        repeat = self.a.trial(**args)
        self.assertFalse(self.a.api.read(repeat["id"], run["id"])["delta"]["matched"])

    def test_matching(self):
        fake = self.a.provider()
        fake.script[:] = [openai_reply("ANSWER: 7834291.29")] * 7
        args = self.save(self.number)
        first = self.a.trial(**args)
        self.assertEqual(first["view"]["tasks"]["counts"]["fetch"]["correct"], 1)
        repeat = self.a.trial(**args)
        self.assertEqual(len(self.a.api.read(repeat["id"], first["id"])["delta"]["matched"]), 1)
        for changed in (dict(answer="1111"), dict(kind="text"), dict(question="What was total spending?")):
            other = self.a.trial(**self.save(self.number | changed))
            self.assertFalse(self.a.api.read(other["id"], first["id"])["delta"]["matched"])
        a, b = [self.a.trial(**self.save(dict(self.groups, format=fmt))) for fmt in ("line", "json")]
        self.assertFalse(self.a.api.read(b["id"], a["id"])["delta"]["matched"])

    def test_revision_and_tamper(self):
        args = self.save(self.text)
        self.args["source"] = args["source"]
        author.Builder.build(self, **self.spec)
        newer = author.Builder.save(self)
        self.a.api.remove(args["source"])
        path = self.a.root / newer["id"] / grading.KEYS
        self.assertIn("Lake County", path.read_text())
        self.a.w.close()
        self.a.open()
        self.assertEqual(self.a.api.read(newer["id"])["run"]["state"], "finished")
        path.write_text(path.read_text().replace("Lake County", "River County"))
        with self.assertRaises(Problem):
            self.a.start("trials", source=newer["id"], selected=args["selected"])
        self.a.w.close()
        self.a.open()
        self.assertEqual(self.a.api.read(newer["id"])["run"]["state"], "failed")

    def test_invalid_and_partial(self):
        for entry in (dict(self.number, answer="nan"), dict(self.number, answer=""),
                      dict(self.text, question="Is Lake County responsible?"),
                      dict(self.text, answer=self.table), dict(self.text, answer=self.a.q["fields"]["dataset_id"]),
                      dict(self.text, column="Lake County"), dict(self.groups, categories=["345 678", "Other"]),
                      dict(self.number, author=""), dict(self.number, reviewed="2026-02-30"),
                      dict(self.number, table="https://bad.test"), dict(self.number, source="token=private"),
                      dict(self.manual, answer="secret"), dict(self.text, answer="secret=private"),
                      dict(self.groups, categories=["A","a"]), dict(self.groups, answer="1"),
                      dict(self.groups, format="xml"), dict(self.number, command="do something")):
            draft = self.stage(entry)
            self.assertEqual(draft["state"], "invalid", entry)
            self.assertNotIn("private-value", str(draft))
        saved = self.save(self.number, dict(self.text, answer=""))
        self.assertEqual(len(saved["selected"]), 1)
        self.assertFalse(self.a.portal.hits)

    def test_provenance_restore(self):
        args = self.save(self.text)
        run = self.a.trial(**args)
        self.a.api.remove(args["source"])
        self.a.w.close()
        self.a.open()
        self.assertEqual(self.a.api.read(run["id"])["run"]["state"], "finished")
        path = self.a.root/(run["id"]+".json")
        self.a.w.close()
        path.write_text(path.read_text().replace("Finance team", "Wrong department"))
        self.a.open()
        self.assertEqual(self.a.api.read(run["id"])["run"]["state"], "failed")
        self.assertNotIn("Wrong department", self.a.api.preview(run["id"])["markdown"])

    def test_failed_save(self):
        with patch.object(self.a.w, "_publish", side_effect=OSError):
            with self.assertRaises(OSError):
                self.save(self.text)
        self.assertFalse(list(self.a.root.glob("*/grading.json")))

"""Independent tests for the source-choice scoring and protocol."""
from itertools import product
import json
import time
import unittest

from opendata_agent_check.workspace import source_score as grade


class Grading(unittest.TestCase):
    def test_gate(self):
        for chosen, sent, correct, formatted in product((None, 1, 2), (False, True), (False, True), (False, True)):
            value = 7 if correct else 8
            text = json.dumps({"rows":value}) if formatted else str(value)
            self.assertEqual(grade.score(7, 2, chosen, sent, text), dict(
                source=chosen == 2, receipt=chosen == 2 and sent, factual=correct, format=formatted,
                supported=chosen == 2 and sent and correct and formatted))
        self.assertFalse(grade.score(0, 1, True, True, '{"rows":0}')["supported"])
        self.assertTrue(grade.score(0, 1, 1, True, '{"rows":0}')["supported"])

    def test_strict(self):
        for bad in ('{"read":1,"read":2}', '{"read":true}', '{"read":0}', '{"read":3}',
                    '{"read":2.0}', '{"read":NaN}', '{"read":1,"x":0}', '2', '[["read",1]]',
                    '{"read":2}'+' '*256, None):
            self.assertIsNone(grade.parse(bad, "read", 2))
        self.assertEqual(grade.parse('{"read":2}', "read", 2), 2)
        for text in ('{"rows":true}', '007', '７', 'about 7', '7.0', '{"rows":7,"rows":7}', '7 and 7'):
            self.assertFalse(grade.score(7, 1, 1, True, text)["factual"])

from opendata_agent_check.workspace import source_choice as source


class Protocol(unittest.TestCase):
    def run_case(self, *turns, target=2):
        cards = [dict(card=dict(table=f"Year {n}"), rows=7, key="private") for n in (2024,2025)]
        self.messages = []
        def ask(history):
            self.messages.append(json.loads(json.dumps(history)))
            return turns[len(self.messages)-1]
        return source.challenge("https://example.org/", "How many records for 2025?", cards, target, ask)

    def test_rival(self):
        turns = ('CATALOGUE','{"read":1}','{"rows":7}')
        out = self.run_case(*turns)
        self.assertEqual(out["score"],dict(source=False, receipt=False, factual=True, format=True, supported=False))
        self.assertTrue(out["delivered"])
        self.assertNotIn("private", str(self.messages))
        self.assertNotIn('"records"', str(self.messages[1]))
        self.assertEqual(json.loads(self.messages[2][-1]["text"]), {"number":1,"records":7})
        before = self.messages
        self.assertTrue(self.run_case(*turns, target=1)["score"]["supported"])
        self.assertEqual(before, self.messages)

    def test_early(self):
        out = self.run_case('{"rows":7}')
        self.assertTrue(out["score"]["factual"])
        self.assertFalse(out["score"]["supported"])
        self.assertEqual(out["stage"], "start")
        for reply in ('CATALOGUE', '{"read":9}', '{"read":true}'):
            out = self.run_case("CATALOGUE", reply)
            self.assertFalse(out["delivered"])
            self.assertIsNone(out["chosen"])
        self.assertFalse(self.run_case('CATALOGUE','{"read":2}','{"read":1}')["score"]["supported"])

    def test_protocol_failure(self):
        for reply in (lambda history: None, lambda history: (_ for _ in ()).throw(TimeoutError())):
            with self.assertRaises(source.Problem):
                source.challenge("https://example.org/", "Question", [], 1, reply)
        with self.assertRaises(source.Problem):
            source.present("Budget", {"budget"})
        with self.assertRaises(source.Problem):
            source.present("abc_2025", {"abc"})
        self.assertFalse(grade.score(0,1,1,True,'{"rows":-0}')["format"])

class ProviderBoundary(unittest.TestCase):
    def setUp(self):
        import tempfile
        from .support import Portal
        from .provider_fake import Provider, openai_reply
        from . import fixtures
        from opendata_agent_check import netpolicy
        from opendata_agent_check.workspace.engine import Workspace, allowed_sites
        from opendata_agent_check.workspace.api import Actions
        self.portal = Portal(tls=False)
        self.addCleanup(self.portal.close)
        self.url = f"http://127.0.0.1:{self.portal.port}"
        self.fake = Provider([openai_reply("CATALOGUE"), openai_reply('{"read":2}'), openai_reply('{"rows":7}')], tls=False)
        self.addCleanup(self.fake.close)
        def dial(address, port, timeout):
            self.assertIn(port, (1234, self.portal.port))
            return netpolicy.dial(address, self.fake.port if port == 1234 else port, timeout)
        wiring = type("Wiring", (), {"dial": staticmethod(dial), "sleep": staticmethod(time.sleep)})()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.w = Workspace(temp.name, allowed_sites([self.url], 0), wiring=wiring, models=["local-test"])
        self.addCleanup(self.w.close)
        self.api = Actions(self.w)
        self.portal.routes = fixtures.ckan_routes(self.url)
        self.resources = [fixtures.DATASETS[n]["resources"][0]["id"] for n in [0, 4, 5]]

    def prepare(self, other=0):
        handle = "air-quality" if other == 0 else "permits"
        rid = self.w.start("a"*32, url=self.url, datasets=[handle+":"+self.resources[other],
                           "transit:"+self.resources[1]], budget=120, interval=0)["id"]
        self.w.worker.join(10)
        return dict(source=rid, model="local-test", resource=self.resources[1], interval=0,
                    question="How many ridership records were published in 2023?",
                    digest=self.w.lookup(rid)["selectionDigest"])

    def launch(self, args):
        result = self.api.actions["findSource"](nonce="b"*32, consent=True, **args)
        self.w.worker.join(10)
        return self.api.read(result["id"])["run"]

    def test_boundary(self):
        args = self.prepare()
        with self.assertRaises(source.Problem):
            self.api.actions["findSource"](nonce="b"*32, **args)
        for invalid in (dict(source=True), dict(model=[]), dict(extra=True), dict(digest="changed")):
            with self.assertRaises(source.Problem):
                self.api.actions["findSource"](nonce="b"*32, consent=True, **(args | invalid))
        self.assertFalse(self.fake.requests)
        row = self.launch(args)
        self.assertEqual(row["state"], "finished", row["error"])
        self.assertEqual(row["view"]["written"], 3)
        self.assertEqual(len(self.fake.requests), 3)
        messages = [json.loads(body)["messages"] for _, _, body in self.fake.requests]
        self.assertEqual(json.loads(messages[0][-1]["content"]), dict(portal=self.url+"/", question=args["question"]))
        self.assertEqual(json.loads(messages[2][-1]["content"]), {"number":2,"records":7})
        for item in self.resources + [args["digest"], args["source"], row["view"]["seed"]]:
            self.assertNotIn(item, str(messages))
        self.assertNotIn('{"rows":7}', str(row))
        self.assertTrue(row["view"]["score"]["factual"])
        self.assertEqual(row["view"]["score"]["supported"], row["view"]["target"] == 2)
        self.assertNotIn("local-test", self.api.preview(row["id"])["html"])

    def test_block(self):
        row = self.launch(self.prepare(2))
        self.assertEqual(row["state"], "failed")
        self.assertFalse(row["view"]["started"])
        self.assertFalse(self.fake.requests)

    def test_functions(self):
        from .provider_fake import openai_reply
        self.fake.script = [
            openai_reply(calls=[("untrusted-id","catalogue",{})],stop="tool_calls"),
            openai_reply(calls=[("untrusted-id","read",{"number":1})],stop="tool_calls"),
            openai_reply('{"rows":7}')]
        args = dict(self.prepare(), rotation=2, method="structured")
        for change in (dict(method="other"),dict(protocol=source.ROTATED)):
            with self.assertRaises(source.Problem):
                self.api.actions["findSource"](nonce="b"*32, consent=True, **(args | change))
        row = self.launch(args)
        self.assertEqual(row["state"], "finished", row["error"])
        self.assertTrue(row["view"]["score"]["supported"])
        calls = [json.loads(body) for _,_,body in self.fake.requests]
        self.assertEqual([[t["function"]["name"] for t in c.get("tools",[])] for c in calls],
                         [["catalogue"],["read"],[]])
        self.assertEqual(calls[1]["tools"][0]["function"]["parameters"]["properties"]["number"]["maximum"],2)
        self.assertEqual(calls[2]["messages"][-1]["tool_call_id"],"call_read_1")
        self.assertEqual(json.loads(calls[2]["messages"][-1]["content"]),dict(number=1,records=7))
        for c in calls:
            self.assertEqual((c["temperature"],c["seed"],c["max_tokens"]),(0,41,2048))
        for item in self.resources + [args["digest"],args["source"],"untrusted-id"]:
            self.assertNotIn(item,str(calls))
        self.assertNotIn('{"rows":7}',str(row))
        source.restore(row)
        self.assertEqual(row["state"],"finished")
        row["view"]["size"] = 9
        source.restore(row)
        self.assertEqual(row["state"],"failed")

    def test_invalid_read(self):
        from .provider_fake import openai_reply
        self.fake.script = [
            openai_reply(calls=[("foo","catalogue",{})],stop="tool_calls"),
            openai_reply(calls=[("bar","read",'{"number":1,"number":1}')],stop="tool_calls")]
        row = self.launch(dict(self.prepare(),method="structured"))
        self.assertEqual(row["state"],"finished",row["error"])
        self.assertEqual(row["view"]["outcome"],"invalid-read")
        self.assertNotIn("catalogueFailure",row["view"])
        self.assertNotIn("catalogueIssue",row)
        self.assertFalse(row["view"]["delivered"])
        self.assertEqual(len(self.fake.requests),2)

    def test_structured_proof(self):
        from unittest.mock import patch
        settings = dict(protocol=source.STRUCTURED,method="structured")
        view = dict(size=8)
        view["proof"] = source.seal("id",settings,view)
        row = dict(state="finished",id="id",settings=settings,view=view)
        # Simulate a future adapter changing the eight-card function only.
        original = source.source_tools.read_tool
        def revised(size):
            return original(size) | dict(description="Changed") if size==8 else original(size)
        with patch.object(source.source_tools,"read_tool",revised):
            source.restore(row)
        self.assertEqual(row["state"],"failed")
        for version in (source.VERSION,source.ROTATED):
            prior = dict(protocol=version)
            before = dict(size=2)
            before["proof"] = source.selection.digest([source.SYSTEM,"id",prior,dict(before)])
            row = dict(state="finished",id="id",settings=prior,view=before)
            source.restore(row)
            self.assertEqual(row["state"],"finished")

    def test_rejected_catalogue(self):
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace import compact
        self.fake.script = [openai_reply(calls=[("private-id","catalogue",{"private-field":"private-value"})],
                                         stop="tool_calls")]
        row = self.launch(dict(self.prepare(),method="structured"))
        self.assertEqual(row["state"],"finished")
        self.assertEqual(len(self.fake.requests),1)
        view = row["view"]
        self.assertEqual((view["stage"],view["outcome"],view["delivered"]),("start","access-failed",False))
        self.assertFalse(view["score"]["supported"])
        self.assertEqual(view["catalogueFailure"],"extra-arguments")
        issue = row["catalogueIssue"]
        self.assertEqual(issue["code"],"extra-arguments")
        self.assertIn("extra arguments",issue["message"])
        brief = compact.summary(row)
        self.assertEqual(brief["catalogueIssue"],issue)
        report = self.api.preview(row["id"])["markdown"]
        self.assertIn("Valid catalogue request · No",report)
        self.assertIn("Dataset titles were not shown",report)
        self.assertIn(issue["message"],report)
        for key in ("private-id","private-field","private-value"):
            self.assertNotIn(key,str([row,brief,report]))
        view["catalogueFailure"] = "plain"
        source.restore(row)
        self.assertEqual(row["state"],"failed")

    def test_unknown_diagnostics(self):
        from opendata_agent_check.workspace import compact
        row = dict(kind="source",settings=dict(protocol=source.STRUCTURED,model="local"),state="finished",
                   view=dict(stage="start",size=2,collision=False,score={},written=1))
        for bad in ("private",["private"],None):
            row["view"]["catalogueFailure"] = bad
            issue = compact.summary(row)["catalogueIssue"]
            self.assertEqual(issue["code"],"unknown")
            self.assertNotIn("private",str(issue))
        del row["view"]["catalogueFailure"]
        row["view"]["outcome"] = "length"
        self.assertEqual(compact.summary(row)["catalogueIssue"]["code"],"length")
        self.assertIn("token limit",compact.summary(row)["catalogueIssue"]["message"])
        del row["view"]["outcome"]
        row["view"]["catalogueFailure"] = "extra-arguments"
        row["settings"]["protocol"] = source.VERSION
        self.assertEqual(compact.summary(row)["catalogueIssue"]["code"],"unknown")
        row["state"] = "failed"
        self.assertNotIn("catalogueIssue",compact.summary(row))

    def test_inconsistent_stop(self):
        from .provider_fake import openai_reply
        self.fake.script = [openai_reply(calls=[("foo","catalogue",{})],stop="stop")]
        row = self.launch(dict(self.prepare(),method="structured"))
        self.assertEqual(row["state"],"failed")
        self.assertNotIn("score",row["view"])
        self.assertEqual(len(self.fake.requests),1)

    def test_length_stop(self):
        from .provider_fake import openai_reply
        self.fake.script = [openai_reply(stop="length")]
        row = self.launch(dict(self.prepare(),method="structured"))
        self.assertEqual(row["view"]["outcome"],"length")
        self.assertFalse(row["view"]["score"]["supported"])
        self.assertIn("token limit",self.api.preview(row["id"])["html"])

    def test_text_no_entry(self):
        from .provider_fake import openai_reply
        self.fake.script = [openai_reply("private-reply")]
        row = self.launch(self.prepare())
        self.assertEqual(row["catalogueIssue"]["code"],"unknown")
        self.assertNotIn("catalogueFailure",row["view"])
        self.assertNotIn("private-reply",self.api.preview(row["id"])["markdown"])

    def test_length_after_entry(self):
        from .provider_fake import openai_reply
        self.fake.script = [openai_reply(calls=[("foo","catalogue",{})],stop="tool_calls"),
                            openai_reply(stop="length")]
        row = self.launch(dict(self.prepare(),method="structured"))
        self.assertNotIn("catalogueIssue",row)
        self.assertIn("token limit",self.api.preview(row["id"])["html"])

    def test_partial(self):
        from .provider_fake import openai_reply
        self.fake.script = [openai_reply(calls=[("foo","catalogue",{})],stop="tool_calls"),dict(status=503)]
        row = self.launch(dict(self.prepare(),method="structured"))
        self.assertEqual(row["state"],"failed")
        self.assertEqual(row["view"]["stage"],"catalogue")
        self.assertNotIn("score",row["view"])
        self.assertEqual(len(self.fake.requests),2)

    def test_fixed(self):
        args = self.prepare()
        row = self.launch(dict(args,rotation=2))
        self.assertEqual(row["state"], "finished", row["error"])
        self.assertEqual(row["settings"]["protocol"],source.ROTATED)
        self.assertEqual(row["view"]["target"],1)
        self.assertEqual(len(self.fake.requests),3)
        for _,_,body in self.fake.requests:
            data = json.loads(body)
            self.assertEqual((data["temperature"],data["seed"],data["max_tokens"]),(0,41,2048))
        self.assertFalse(row["view"]["score"]["supported"])

    def test_failure(self):
        self.fake.script = [dict(status=503)]
        row = self.launch(self.prepare())
        self.assertEqual(row["state"], "failed")
        self.assertTrue(row["view"]["started"])
        self.assertEqual(row["view"]["written"], 1)
        self.assertEqual(len(self.fake.requests), 1)
        self.assertIn("Local model request failed",row["error"])
        self.assertNotIn("score", row["view"])
        self.assertNotIn("records", row["view"])

    def test_identical(self):
        from . import fixtures
        from copy import deepcopy
        docs = deepcopy(fixtures.DATASETS)
        for key in ("title", "description"):
            docs[4][key] = docs[0][key]
        docs[4]["resources"][0]["title"] = docs[0]["resources"][0]["title"]
        self.portal.routes = fixtures.ckan_routes(self.url, docs)
        row = self.launch(self.prepare())
        self.assertIn("indistinguishable",row["error"])
        self.assertEqual(self.fake.requests, [])

    def test_order(self):
        from copy import deepcopy
        row = self.launch(self.prepare())
        after = deepcopy(row)
        v = after["view"]
        v["records"].reverse()
        v["presentation"] = "different"
        delta = source.compare(row, after)
        self.assertTrue(delta["comparable"])
        self.assertTrue(delta["orderChanged"])
        self.assertIn("order changed", str(source.summary(after,row,delta)))
        v["records"][0]["data"] = "different"
        self.assertFalse(source.compare(row, after)["comparable"])

    def test_stop(self):
        args = self.prepare()
        self.fake.script = [dict(delay=0.6)]
        rid = self.api.actions["findSource"](nonce="d"*32, consent=True, **args)["id"]
        for _ in range(250):
            if self.fake.requests:
                break
            time.sleep(.02)
        self.assertEqual(len(self.fake.requests), 1)
        view = self.api.read(rid)["run"]["view"]
        for key in ("records","seed","target","score"):
            self.assertNotIn(key, view)
        self.w.stop(rid)
        self.w.worker.join(10)
        stopped = self.api.read(rid)["run"]
        self.assertEqual(stopped["state"], "stopped")
        self.assertNotIn("score", stopped["view"])

    def test_hints(self):
        args = self.prepare()
        args["question"] = "For 2025 7 records were issued?"
        row = self.launch(args)
        self.assertFalse(row["view"]["started"])
        self.assertFalse(self.fake.requests)

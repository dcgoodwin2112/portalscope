"""No model or portal connections. Exercise the fixed catalogue study through its provider adapter."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from opendata_agent_check.fetcher import ModelHop
from opendata_agent_check.tasks.model import Call, Reply
from tools import catalogue_qualification as q


def response(text="", calls=(), stop="stop"):
    message = dict(content=text, tool_calls=[dict(id=c.id, type="function",
                   function=dict(name=c.name, arguments=json.dumps(c.arguments))) for c in calls])
    data = dict(choices=[dict(message=message, finish_reason=stop)],
                usage=dict(prompt_tokens=20, completion_tokens=2))
    return ModelHop("answered", body=json.dumps(data).encode(), sent=True)


class Channel:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.sent = []

    def post(self, body, deadline):
        self.sent.append(json.loads(body))
        return next(self.replies)

    def holds_key(self, text):
        return False


class Qualification(unittest.TestCase):
    def run_one(self, method, replies, rotation=1):
        slot = dict(site="dkan", model="gemma", method=method, rotation=rotation, case="Elm")
        self.channel = Channel(replies)
        return q.trial(slot, q.cases(), q.source.FixedModel(self.channel, "test", retries=0))

    def test_catalogue(self):
        call = Call("private-id", "catalogue", {})
        row = self.run_one("tool", [response(calls=[call], stop="tool_calls"),
                                    response('{"read":2}'), response('{"rows":11}')])
        self.assertTrue(row["supported"])
        self.assertEqual((row["requests"],row["tokens"],row["entry"]), (3,66,"accepted"))
        self.assertNotIn(call.id, str(row))
        a,b,c = self.channel.sent
        self.assertEqual(a["tools"][0]["function"]["name"], "catalogue")
        self.assertNotIn("tool_choice", a)
        self.assertNotIn("tools", b)
        self.assertNotIn("tools", c)
        self.assertEqual(b["messages"][-1]["tool_call_id"], "call_catalogue_1")
        self.assertNotIn(call.id, str(b))
        self.assertNotIn("catalogue", json.loads(a["messages"][-1]["content"]))
        self.assertNotIn("rows", b["messages"][-1]["content"])
        self.assertEqual(json.loads(c["messages"][-1]["content"]), dict(number=2, records=11))
        for r in self.channel.sent:
            self.assertEqual((r["temperature"], r["seed"], r["max_tokens"]), (0,41,2048))

    def test_invalid(self):
        ok = Call("id","catalogue",{})
        for calls, text, status in [([ok,ok],"","wrong-call"), ([ok],"Here","mixed"),
                                    ([Call("id","read",{})],"","wrong-call"),
                                    ([Call("id","catalogue",None)],"","invalid-arguments"),
                                    ([Call("id","catalogue",dict(extra=1))],"","invalid-arguments")]:
            row = self.run_one("tool",[response(text,calls,"tool_calls")])
            self.assertEqual(row["entry"],status)
            self.assertFalse(row["exposed"])
        for raw in ("","{"):
            hop = response(calls=[ok],stop="tool_calls")
            hop.body = hop.body.replace(b'"arguments": "{}"',b'"arguments": "'+raw.encode()+b'"')
            self.assertEqual(self.run_one("tool",[hop])["entry"], "invalid-arguments")
        for text,status in [("catalogue","other-text"),("", "empty"),(" CATALOGUE.","other-text")]:
            self.assertEqual(self.run_one("text",[response(text)])["entry"],status)
        row = self.run_one("text",[response("CATALOGUE",stop="length")])
        self.assertEqual(row["entry"],"length")
        self.assertFalse(row["read"])
        row = self.run_one("tool",[ModelHop("answered",body=b"{}",sent=True)])
        self.assertEqual((row["error"],row["missing"]),("malformed",1))

    def test_parity(self):
        slot = dict(site="dkan", model="gemma", method="text", rotation=1, case="Elm")
        payload, records, target = q.prepare(slot,q.cases())
        for turns in [(" CATALOGUE ",'{"read":3}','{"rows":11}'), ("11",),
                      ("CATALOGUE",'{"read":2}','{"rows":11}'), ("CATALOGUE",'{"read":0}')]:
            row = self.run_one("text",map(response,turns))
            history = []
            def ask(msg):
                history.append([dict(role=r["role"],content=r["text"]) for r in msg])
                return turns[len(history)-1]
            old = q.source.challenge(payload["portal"],payload["question"],records,target,ask)
            self.assertFalse(any("tools" in r for r in self.channel.sent))
            self.assertEqual([r["messages"][1:] for r in self.channel.sent],history)
            self.assertEqual({k:row[k] for k in old["score"]},old["score"])
        row = self.run_one("direct",[response('{"read":3}'),response('{"rows":11}')])
        self.assertEqual(row["entry"],"assisted")
        self.assertTrue(row["factual"] and row["read"] and row["exposed"])
        self.assertFalse(row["supported"])
        self.assertIn("catalogue",json.loads(self.channel.sent[0]["messages"][-1]["content"]))

    def test_schedule(self):
        fixtures = q.cases()
        slots = list(q.schedule(fixtures))
        self.assertEqual(len(slots),96)
        self.assertEqual(len(set(tuple(s.values()) for s in slots)),96)
        self.assertEqual(len({(s["model"],s["method"],json.dumps(q.prepare(s,fixtures)[:2])) for s in slots}),96)
        for j in range(3):
            self.assertEqual(sorted(Counter(s["method"] for s in slots[j::3]).values()),[10,11,11])
        plan = q.plan(fixtures,slots,{})
        fixtures["Elm"]["target"] = 1
        with self.assertRaises(ValueError):
            q.plan(fixtures,slots,{})
        fixtures = q.cases()
        self.assertEqual(plan["maxRequests"],256)
        self.assertEqual(plan["endpoint"],"http://127.0.0.1:1234/v1")
        self.assertNotEqual(plan["consent"],q.plan(fixtures,slots[::-1],{})["consent"])
        for method in q.METHODS:
            subset = [s for s in slots if s["method"] == method]
            self.assertEqual(Counter(q.prepare(s,fixtures)[2] for s in subset), {n:8 for n in range(1,5)})
        for site in q.study.SITES:
            for model in q.study.MODELS:
                for index in range(3):
                    visits = Counter(s["method"] for s in slots[index::3] if s["model"]==model and s["site"]==site)
                    self.assertEqual(sorted(visits.values()),[2,3,3])

    def test_qualification(self):
        slots = list(q.schedule(q.cases()))
        rows = []
        for s in slots:
            calls = [response('{"read":2}'),response('{"rows":11}')]
            if s["method"]=="text":
                calls.insert(0,response("CATALOGUE"))
            elif s["method"]=="tool":
                calls.insert(0,response(calls=[Call("id","catalogue",{})],stop="tool_calls"))
            rows.append(self.run_one(s["method"],calls) | s)
        self.assertEqual(q.summary(rows,slots)["qualified"],["text","tool"])
        self.assertEqual(q.summary(rows[:-1],slots)["qualified"],[])
        with self.assertRaises(ValueError):
            q.summary(rows[::-1],slots)
        sample = [r for r in rows if r["method"]=="text" and r["site"]=="dkan" and r["model"]=="gemma"]
        for key, limit in q.RULE.items():
            for r in sample[:8-limit]:
                r[key] = False
            self.assertIn("text",q.summary(rows,slots)["qualified"])
            sample[8-limit][key] = False
            self.assertNotIn("text",q.summary(rows,slots)["qualified"])
            for r in sample:
                r[key] = True
        sample[0]["error"] = "timeout"
        self.assertNotIn("text",q.summary(rows,slots)["qualified"])

    def test_consent(self):
        with tempfile.TemporaryDirectory() as d, patch.object(q,"installation",return_value={}), patch.object(q,"local_model") as live:
            dest = Path(d)/"study"
            preview = q.plan(q.cases(),list(q.schedule(q.cases())),{})
            with patch("sys.argv", ["lab","--out",str(dest),"--consent","bad"]), patch("sys.stderr"):
                with self.assertRaises(SystemExit):
                    q.main()
            self.assertFalse(dest.exists())
            dest.write_text("untouched")
            with patch("sys.argv", ["lab","--out",str(dest),"--consent",preview["consent"]]):
                with self.assertRaises(FileExistsError):
                    q.main()
            self.assertEqual(dest.read_text(),"untouched")
            live.assert_not_called()

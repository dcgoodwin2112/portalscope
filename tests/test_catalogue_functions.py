from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from opendata_agent_check.tasks.model import Call
from tools import catalogue_functions as f
from .test_catalogue_qualification import response, Channel


class Functions(unittest.TestCase):
    def perform(self,second,answer='{"rows":11}'):
        first = response(calls=[Call("abc","catalogue",{})],stop="tool_calls")
        self.channel = Channel([first,second,response(answer)])
        model = f.FunctionModel(self.channel,"model",retries=0)
        slot = dict(site="ckan",model="oss",case="Elm",rotation=1,method="functions")
        return f.trial(slot,f.q.cases(),model)

    def read(self,n):
        return response(calls=[Call("def","read",dict(number=n))],stop="tool_calls")

    def test_chain(self):
        row = self.perform(self.read(2))
        self.assertTrue(row["supported"])
        a,b,c = self.channel.sent
        self.assertEqual((row["tokens"],row["requests"],row["entry"]),(66,3,"accepted"))
        self.assertEqual([t["function"]["name"] for t in a["tools"]],["catalogue"])
        self.assertEqual([t["function"]["name"] for t in b["tools"]],["read"])
        self.assertNotIn("catalogue", json.loads(a["messages"][-1]["content"]))
        self.assertNotIn("tools",c)
        self.assertNotIn("def",str(c))
        self.assertNotIn("abc",str(c))
        self.assertNotIn("records",str(b["messages"][-1]))
        self.assertEqual(json.loads(c["messages"][-1]["content"]),dict(number=2,records=11))
        row = self.perform(self.read(3))
        self.assertTrue(row["factual"])
        self.assertFalse(row["supported"])
        self.assertFalse(self.perform(self.read(2),"11")["supported"])
        self.assertFalse(self.perform(self.read(1),"20")["supported"])
        self.assertEqual(json.loads(self.channel.sent[-1]["messages"][-1]["content"])["records"],20)

    def test_bad_reads(self):
        call = Call("id","read",dict(number=1))
        for hop in [response("prose",[call],"tool_calls"),response(calls=[call,call],stop="tool_calls"),
                    response(calls=[call]),response('{"read":2}'),self.read(1.0),self.read(True),
                    self.read(0),self.read(5),self.read("1"),self.read(None),
                    response(calls=[Call("id","read",dict(number=2,other=1))],stop="tool_calls"),
                    response(calls=[Call("id","run",dict(number=1))],stop="tool_calls")]:
            row = self.perform(hop)
            self.assertFalse(row["read"])
            self.assertEqual(row["requests"],2)
            self.assertTrue(row["exposed"])
        for raw in ['{"number":2,"number":2}', '{"number":', '[]','', ' '*260+'{"number":2}']:
            hop = self.read(2)
            data = json.loads(hop.body)
            data["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = raw
            hop.body = json.dumps(data).encode()
            self.assertEqual(self.perform(hop)["outcome"],"invalid-call")

    def test_positions(self):
        fixtures = f.q.cases()
        slots = f.schedule(fixtures)
        self.assertEqual(len(slots),32)
        self.assertEqual(len({tuple(s.values()) for s in slots}),32)
        for i in range(0,32,8):
            self.assertEqual(Counter(f.q.prepare(s,fixtures)[2] for s in slots[i:i+8]),dict.fromkeys(range(1,5),2))
        for j in range(0,32,2):
            self.assertNotEqual(slots[j]["rotation"],slots[j+1]["rotation"])
        for model in f.q.study.MODELS:
            for site in f.q.study.SITES:
                cell = [s for s in slots if s["model"]==model and s["site"]==site]
                self.assertEqual(Counter(f.q.prepare(s,fixtures)[2] for s in cell),dict.fromkeys(range(1,5),2))
        plan = f.preview({})
        self.assertEqual((plan["trials"],plan["maxRequests"]),(32,96))
        self.assertNotEqual(plan["consent"],f.preview(dict(other=True))["consent"])
        row = self.perform(self.read(2))
        rows = [row | s for s in slots]
        self.assertEqual(f.summarize(rows,slots)["qualified"],[f.METHOD])
        self.assertEqual(f.summarize(rows[:-1],slots)["qualified"],[])
        rows[-1]["error"]="malformed"
        self.assertEqual(f.summarize(rows,slots)["qualified"],[])

    def test_no_write(self):
        with tempfile.TemporaryDirectory() as root, patch.object(f.q,"installation",return_value={}), patch.object(f,"local_model") as live:
            path = Path(root)/"study"
            with patch.object(sys,"argv",["lab","--out",str(path),"--consent","bad"]),patch("sys.stderr"):
                with self.assertRaises(SystemExit):
                    f.main()
            self.assertFalse(path.exists())
            path.write_text("untouched")
            with patch.object(sys,"argv",["lab","--out",str(path),"--consent",f.preview({})["consent"]]):
                with self.assertRaises(FileExistsError):
                    f.main()
            self.assertEqual(path.read_text(),"untouched")
            live.assert_not_called()

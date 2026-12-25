"""Offline checks for the eight-card experiment. No portal or provider traffic."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from opendata_agent_check.tasks.model import Call
from tools import catalogue_eight as e
from tools import continuation_ledgers,grouped_ledgers
from .test_catalogue_qualification import Channel,response


def sources():
    return {"ash":continuation_ledgers.tables()["ash-payments"].records,
            "alder":grouped_ledgers.tables()["alder-payments"].records}


def snapshots():
    return {site:dict(records=e.project(sources()),proof="fixed") for site in ("dkan","ckan")}


def fake(replies):
    chan = Channel(replies)
    return e.native.FunctionModel(chan,"test",retries=0),chan


def catalogue():
    return response(calls=[Call("c","catalogue",{})],stop="tool_calls")


def read(n):
    return response(calls=[Call("r","read",dict(number=n))],stop="tool_calls")


class Eight(unittest.TestCase):
    def test_views(self):
        records = e.project(sources())
        self.assertEqual([r["rows"] for r in records],[6,3,7,3,7,5,8,5])
        for index,r in enumerate(records):
            card = r["card"]
            self.assertEqual(set(card),{"dataset","description","table"})
            expected = ("Ash" if index<4 else "Alder", "01 Jan 2025" if index%4<2 else "01 Jul 2024",
                        "outgoing transfer" if index%2==0 else "agreement")
            for field in expected:
                self.assertIn(field,card["description"])
            self.assertEqual(sum(all(x in s["card"]["description"] for x in expected) for s in records),1)
            self.assertEqual(sum(sum(x in s["card"]["description"] for x in expected)==2 for s in records),3)
        data = deepcopy(sources())
        data["ash"].append(data["ash"][-1])
        with self.assertRaises(ValueError):
            e.project(data)
        with self.assertRaises(ValueError):
            e.project(dict(sources(),ash=[]))

    @patch.object(e,"CA",__file__)
    @patch.object(e.portal,"adapter")
    @patch.object(e.portal,"metadata",return_value={})
    @patch.object(e.portal,"rows")
    def test_capture(self,rows,meta,adapter):
        refs = sources()
        rows.side_effect = lambda a,k,t: refs[k.split("-")[0]]
        got = e.capture()
        self.assertEqual(got["ckan"]["records"],e.project(refs))
        self.assertEqual([c.args[0] for c in adapter.call_args_list],["dkan","ckan"])
        self.assertEqual([c.args[1] for c in meta.call_args_list],["ash-payments","alder-payments"]*2)
        meta.side_effect = [{},{},{},dict(title="drift")]
        with self.assertRaises(ValueError):
            e.capture()

    def test_balance(self):
        slots = list(e.schedule())
        self.assertEqual(slots,list(e.schedule()))
        self.assertEqual(len(slots),256)
        for a,b in zip(slots[::2],slots[1::2]):
            self.assertEqual(a|dict(method=b["method"]),b)
            self.assertEqual(set([a["method"],b["method"]]),{"functions","tool"})
            self.assertEqual(sorted(a["order"]),list(range(8)))
        for model,site in e.CELLS:
            group = [s for s in slots[::2] if s["model"]==model and s["site"]==site]
            for j in range(8):
                sub = [s for s in group if s["question"]==j]
                self.assertEqual(len({s["order"].index(j) for s in sub}),4)
                self.assertEqual(Counter(s["method"] for s in sub),{"functions":2,"tool":2})
                at = [s for s in group if s["order"][j]==s["question"]]
                self.assertEqual(Counter(s["method"] for s in at),{"functions":2,"tool":2})
            for k in range(1,5):
                self.assertEqual(sorted(s["order"].index(s["question"]) for s in group if s["block"]==k),list(range(8)))

    def one(self,method,replies,question=7):
        provider,self.channel = fake(replies)
        slot = dict(method=method,order=list(range(8)),model="gemma",site="ckan",block=1,question=question)
        return e.trial(slot,snapshots(),provider)

    def test_actions(self):
        for method in e.METHODS:
            native = method=="functions"
            def choose(n):
                return read(n) if native else response(json.dumps(dict(read=n)))
            good = self.one(method,[catalogue(),choose(8),response('{"rows":5}')])
            a,b,c = self.channel.sent
            self.assertEqual(good["position"],8)
            self.assertTrue(good["supported"])
            self.assertEqual(a["tools"][0]["function"]["name"],"catalogue")
            self.assertEqual(set(json.loads(a["messages"][-1]["content"])),{"portal","question"})
            self.assertEqual("tools" in b,native)
            if native:
                self.assertEqual(b["tools"][0]["function"]["parameters"]["properties"]["number"]["maximum"],8)
            cards = json.loads(b["messages"][-1]["content"])["catalogue"]
            self.assertEqual(len(cards),8)
            self.assertTrue(all(set(r)=={"dataset","table","description","number"} for r in cards))
            self.assertNotIn("tools",c)
            self.assertEqual(c["messages"][-1]["role"],"tool" if native else "user")
            self.assertEqual(json.loads(c["messages"][-1]["content"]),dict(number=8,records=5))
            wrong = self.one(method,[catalogue(),choose(6),response('{"rows":5}')])
            self.assertEqual(wrong["missed"],["period"])
            self.assertTrue(wrong["factual"])
            self.assertFalse(wrong["supported"])
            self.assertEqual(e.tally([wrong])["unsupportedCorrect"],1)
            self.one(method,[catalogue(),choose(1),response("6")])
            self.assertEqual(json.loads(self.channel.sent[-1]["messages"][-1]["content"])["records"],6)
            for n in (0,9,True,2.0):
                invalid = self.one(method,[catalogue(),choose(n)])
                self.assertFalse(invalid["read"])
                self.assertEqual(invalid["requests"],2)
            early = self.one(method,[response('{"rows":5}')])
            self.assertTrue(early["factual"])
            self.assertFalse(early["exposed"] or early["supported"])
            row = self.one(method,[catalogue(),choose(8),response('{"rows":5}',stop="length")])
            self.assertTrue(row["truncated"])
            self.assertFalse(row["supported"])

    def test_read_boundary(self):
        call = Call("r","read",dict(number=8))
        for hop in [read(7),read(8)]:
            data = json.loads(hop.body)
            data["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"]='{"number":1,"number":8}'
            hop.body=json.dumps(data).encode()
            self.assertFalse(self.one("functions",[catalogue(),hop])["read"])
        for hop in [response("yes",[call],"tool_calls"),response(calls=[call]),response(calls=[call,call],stop="tool_calls"),
                    response(calls=[Call("x","other",dict(number=8))],stop="tool_calls"),
                    response(calls=[Call("x","read",dict(number=8,bad=0))],stop="tool_calls")]:
            self.assertFalse(self.one("functions",[catalogue(),hop])["read"])
        self.assertFalse(self.one("tool",[catalogue(),read(8)])["read"])

    def test_gate(self):
        self.assertEqual(e.decision(4,[2,1,1],[0,4]),"gain")
        self.assertEqual(e.decision(-4,[-2,-1,-1],[-1,-3]),"harm")
        for n,qs,orders in [(3,[1,1,1],[1,2]),(4,[2,2],[1,3]),(4,[3,1,1,-1],[2,2]),(4,[2,1,1],[5,-1])]:
            self.assertEqual(e.decision(n,qs,orders),"inconclusive")

    def test_rehearsal(self):
        store = snapshots()
        plan = e.preview(store,{})
        self.assertEqual(plan["maxRequests"],768)
        self.assertNotEqual(plan["consent"],e.preview(store,dict(changed=True))["consent"])
        def blind(s):
            first = e.inputs(s,store)[1][0]["rows"]
            return fake([catalogue(), read(1) if s["method"]=="functions" else response('{"read":1}'),
                         response(json.dumps(dict(rows=first)))])[0]
        with tempfile.TemporaryDirectory() as td, patch.object(e,"capture",return_value=store), patch.object(
             e.q,"installation",return_value={}), patch.object(e.native,"local_model",side_effect=blind) as model:
            dest = Path(td)/"runs"
            argv = ["run","--out",str(dest),"--consent"]
            with patch("sys.argv",argv+["bad"]),patch("sys.stderr"),self.assertRaises(SystemExit):
                e.main()
            model.assert_not_called()
            with patch("sys.argv",argv+[plan["consent"]]),patch("sys.stdout"):
                e.main()
                with self.assertRaises(FileExistsError):
                    e.main()
            data = list(map(json.loads,dest.read_text().splitlines()))
            rows = data[1:-1]
            self.assertEqual(len(rows),256)
            self.assertEqual(data[-1]["decision"],"inconclusive")
            for cell in data[-1]["groups"]:
                self.assertEqual((cell["gain"],cell["loss"],cell["net"]),(0,0,0))
                for result in cell["methods"].values():
                    self.assertEqual(result["supported"],4)
                    self.assertEqual(result["requests"],96)
            stronger = [r | dict(source=True,receipt=True,factual=True,supported=True,missed=[])
                        if r["method"]=="functions" else r for r in rows]
            improved = e.summarize(stronger)
            self.assertEqual(improved["decision"],"gain")
            for cell in improved["groups"]:
                self.assertEqual((cell["gain"],cell["loss"],cell["net"]),(28,0,28))
                self.assertEqual(cell["byOrder"],[14,14])
            for bad in (rows[:-2], rows[::-1], [rows[0]|dict(block=99)]+rows[1:], [rows[0]|dict(error="timeout")]+rows[1:]):
                with self.assertRaises(ValueError):
                    e.summarize(bad)

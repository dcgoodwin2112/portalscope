import unittest
from opendata_agent_check.aggregates import EvidenceError
from collections import Counter
from tools import description_discovery as d
from tests.test_catalogue_eight import Call, response, read
from tests.test_catalogue_qualification import Channel


def fake(replies):
    channel = Channel(replies)
    return d.staged.Model(channel, "test", retries=0), channel


class DescriptionDiscovery(unittest.TestCase):
    def setUp(self):
        self.task = dict(site="dkan", model="gemma", office=1, wording=0, block="T1")
        self.target = d.native.target("dkan", "ash")
        self.right = dict(identity=d.lab.selection.digest(self.target), rows=6, card={"title":"Right"})
        self.wrong = dict(identity="other", rows=6, card={"title":"Wrong"})

    def trial(self, rows, replies, query="Ash"):
        provider, channel = fake(replies)
        search = dict(results=rows) if query else None
        result = d.complete(self.task, query, search, 6, provider)
        return result, channel.sent

    def test_arms(self):
        self.assertEqual([len(t) for t in d.SENTENCES.values()], [44,44])
        self.assertEqual(d.description("x","N1",1),"x These records describe illustrative entries.")
        self.assertEqual(d.description("x","T2",7),"x These records describe payment transactions.")
        for b in d.BLOCKS:
            self.assertEqual(d.description("x",b,0),"x")
        self.assertEqual(d.description("x","S1",1),"x")
        for site in d.native.SITES:
            slots=list(d.schedule(site))
            self.assertEqual(len(slots),256)
            self.assertEqual(Counter(r["block"] for r in slots),dict.fromkeys(d.BLOCKS,32))
            for model in ("gemma","oss"):
                for i in range(8):
                    a,b=[[r["block"] for r in slots if (r["office"],r["wording"],r["model"])==(i,w,model)]
                         for w in (0,1)]
                    self.assertEqual(set(a),set(d.BLOCKS))
                    self.assertEqual(a,b[::-1])

    def test_query(self):
        for query in ["basic payments","Ash+OR", "ash or ledger", "x"*25,"A "*8+"Z","A\n","A  b",3]:
            self.assertIsNone(d.checked_query({"query":query}))
        self.assertIsNone(d.checked_query({"query":"Ash","url":"private"}))
        self.assertEqual(d.keywords("Ash illustrative"),dict(T=False,N=True,shared=False))
        self.assertEqual(d.keywords("Records"),dict(T=False,N=False,shared=True))
        def start(args):
            provider,channel=fake([response(calls=[Call("hidden","search",args)],stop="tool_calls")])
            row=d.begin(self.task,provider)
            self.assertNotIn("hidden",str(row))
            self.assertNotIn("Distinct payments",str(channel.sent))
            return row["query"]
        self.assertEqual(start({"query":"Ash payments"}),"Ash payments")
        self.assertIsNone(start({"query":"Ash:records"}))

    def test_invalid_replay_and_truncated_calls(self):
        for item in (self.right, self.wrong):
            for value in (True, -1, d.source_score.CAP + 1):
                provider, channel = fake([])
                with self.assertRaises(EvidenceError):
                    d.complete(self.task, "Ash", {"results": [item | {"rows": value}]}, 1, provider)
                self.assertFalse(channel.sent)
        provider, _ = fake([response(calls=[Call("s","search",dict(query="Ash"))],stop="length")])
        start = d.begin(self.task, provider)
        self.assertTrue(start["truncated"])
        self.assertIsNone(start["query"])
        result, _ = self.trial([self.right], [
            response(calls=[Call("r","read",dict(number=1))],stop="length")])
        self.assertEqual(result["outcome"], "length")
        self.assertFalse(result["supported"])

    def test_native(self):
        row=dict(identifier=self.target,title="Title",description="Text")
        doc=dict(total="1",results=[row])
        inventory={self.target:("Title","Text",6)}
        data=d.candidates("dkan",doc,inventory)
        self.assertEqual(data["results"][0]["rows"],6)
        self.assertNotIn(self.target,str(data))
        long_text="x"*900
        with self.assertRaises(EvidenceError):
            d.candidates("dkan",dict(total="1",results=[row | dict(description=long_text)]),
                         {self.target:("Title",long_text,6)})
        for invalid in ({},{self.target:("Title","Different",6)},{self.target:("Title","Text",True)}):
            with self.assertRaises(EvidenceError):
                d.candidates("dkan",doc,invalid)

    def test_evidence(self):
        for rows,q,reason in [([],None,"invalid-search"),([],"Ash","empty")]:
            r,requests=self.trial(rows,[],q)
            self.assertFalse(r["source"] or r["supported"] or requests)
            self.assertEqual(r["outcome"],reason)
        r,_=self.trial([self.right],[read(1),response('{"rows":6}',stop="length")])
        self.assertEqual(r["outcome"],"length")
        self.assertFalse(r["supported"] or r["factual"])
        r,sent=self.trial([self.right],[read(1),response('{"rows":6}')])
        self.assertTrue(r["supported"] and r["first"])
        self.assertNotIn(self.right["identity"],str(sent))
        self.assertNotIn('"records"',str(sent[0]))
        self.assertEqual(sent[0]["tools"][0]["function"]["parameters"]["properties"]["number"]["maximum"],1)
        r,_=self.trial([self.wrong,self.right],[read(1),response('{"rows":6}')])
        self.assertTrue(r["factual"] and r["visible"] and r["collision"])
        self.assertFalse(r["supported"] or r["first"] or r["source"])
        r,_=self.trial([self.right],[read(1),response("6")])
        self.assertTrue(r["factual"] and not r["supported"])
        r,_=self.trial([self.wrong | dict(rows=None)],[read(1),response('{"rows":6}')])
        self.assertTrue(r["factual"] and not r["delivered"] and not r["supported"])
        for x in (True,0,2):
            r,sent=self.trial([self.right],[read(x)])
            self.assertEqual((r["outcome"],len(sent)),("invalid-read",1))
        with self.assertRaises(EvidenceError):
            self.trial([self.right | dict(rows=4)],[])

    def test_decision(self):
        v={(i,0):dict.fromkeys(d.BLOCKS,False) for i in range(8)}
        judge=lambda:d.assessment(v,"T")["decision"]
        self.assertEqual(judge(),"inconclusive")
        for i in (1,3):
            v[i,0].update(T1=True,T2=True)
        self.assertEqual(judge(),"gain")
        self.assertEqual(d.assessment(v,"T")["gainRoom"],[4,4])
        v[0,0]["T1"]=True
        self.assertEqual(judge(),"inconclusive")
        v[0,0]["T1"]=False
        v[3,0]["T2"]=False
        self.assertEqual(judge(),"inconclusive")
        v[3,0]["T2"]=True
        v[6,0]["N1"]=True
        self.assertEqual(judge(),"inconclusive")
        v[6,0]["N1"]=False
        v[1,0]["A2"]=v[3,0]["A2"]=True
        self.assertEqual(judge(),"inconclusive")
        v[1,0]["A2"]=v[3,0]["A2"]=False
        for row in v.values():
            for k in row:
                row[k]=not row[k]
        self.assertEqual(judge(),"harm")
        v[0,0].pop("N2")
        with self.assertRaises(EvidenceError):
            judge()

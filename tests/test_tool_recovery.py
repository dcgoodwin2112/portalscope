"""Offline payment tool-name recovery, using the real provider and solver."""
import json
from types import SimpleNamespace as Obj
import unittest

from .test_neutral_payments import ROOT, DATASET, TARGET, GOOD, CONTROL, NEUTRAL, config, live, reader, run, openai_reply
from opendata_agent_check.aggregates import EvidenceError

ACTIVE = "titles-recover-late"
BAD = openai_reply("private response", [("private-id","private.name",dict(url="private link"))],"tool_calls")
PREFIX = [[ROOT],[DATASET]]


class Recovery(unittest.TestCase):
    def setUp(self):
        self.s = config(ledgers=["ash"],models=["oss"],sites=["ckan"],catalogues=["titles"],timings=["late","recover"])

    def test_fresh(self):
        for site in ("dkan","ckan"):
            r,requests = run(PREFIX+[BAD,[TARGET],GOOD],ACTIVE,site)
            self.assertTrue(r["final"]["correct"] and r["evidence"] and r["selected"])
            self.assertEqual((r["calls"],r["requests"],r["tokens"],r["fault"]),(3,5,90,None))
            self.assertEqual(r["recovery"],dict(turn=3,fault="call-name",tokens=54,estimated=0,sent=True,retryEstimated=0,
                                                    reservation=r["recovery"]["reservation"]))
            self.assertEqual([s["turn"] for s in r["steps"]],[1,2,4])
            self.assertEqual(requests[3]["messages"],requests[2]["messages"]+[dict(role="user",content=reader.RECOVER)])
            self.assertEqual(requests[2]["tools"],requests[3]["tools"])
            self.assertNotIn("private",json.dumps([requests,r]))
        for condition in (CONTROL,NEUTRAL,"titles"):
            r,calls = run(PREFIX+[BAD],condition)
            self.assertEqual(r["fault"],"call-name")
            self.assertNotIn("recovery",r)
        r,_ = run([BAD,[TARGET],GOOD],ACTIVE)
        self.assertEqual(r["refusals"],["link"])
        self.assertFalse(r["selected"] or r["evidence"])
        r,_ = run([[ROOT],BAD,"NO ANSWER"],ACTIVE)
        self.assertEqual(r["stop"]["turn"],3)
        self.assertFalse(r["stop"]["sent"])

    def test_guards(self):
        for name,args,stop in (("",{},"tool_calls"),(None,{},"tool_calls"),("bad.name",{},"length"),
                               ("bad.name",{},"other"),("bad.name",'{"n":1e500}',"tool_calls"),
                               ("bad.name",'{"x":1,"x":2}',"tool_calls"),("bad.name",{"v":"\ud800"},"tool_calls")):
            r,_ = run([openai_reply(calls=[("id",name,args)],stop=stop)],ACTIVE)
            self.assertIsNone(r["recovery"])
            self.assertEqual(r["final"]["reason"],"malformed")
        for calls in ([("bad id","bad.name",{})],[("ok","bad.name",{}),("id","read",{})]):
            r,_ = run([openai_reply(calls=calls,stop="tool_calls")],ACTIVE)
            self.assertEqual((r["recovery"],r["calls"]),(None,0))
        for match in (lambda v:isinstance(v,bytes),lambda v:v=="private link",lambda v:v=="private.name",lambda v:False):
            model = reader.Model(Obj(holds_key=match),"model",retries=0)
            for name in ("model","wrong"):
                doc = BAD|dict(model=name)
                with self.assertRaises(reader.ProviderError):
                    model._read(json.dumps(doc).encode(),doc,1)
                self.assertEqual(model.safe_name_error,name=="model" and not any(map(match,[b"","private link","private.name"])))
        r,_ = run([openai_reply(calls=[("id","unknown",{})],stop="tool_calls"),GOOD],ACTIVE)
        self.assertEqual((r["refusals"],r["recovery"]),(["tool"],None))
        r,_ = run(PREFIX+[[TARGET],"5 2",BAD],ACTIVE)
        self.assertTrue(r["sent"] and r["fault"]=="call-name")
        self.assertIsNone(r["recovery"])
        self.assertEqual(live.diagnostics.phase(r),"format")

    def test_ambiguous(self):
        for key,value in (("choices",2),("index",1),("role","user"),("type","other")):
            doc = json.loads(json.dumps(BAD))
            choice = doc["choices"][0]
            if key=="choices":
                doc["choices"].append(openai_reply(GOOD)["choices"][0])
            else:
                item = dict(index=choice,role=choice["message"],type=choice["message"]["tool_calls"][0])
                item[key][key] = value
            r,_ = run([doc],ACTIVE)
            self.assertIsNone(r["recovery"])

    def test_accounting(self):
        a,_ = run([BAD,GOOD],ACTIVE)
        with self.assertRaises(EvidenceError):
            live.validate(a|dict(recovery=a["recovery"]|dict(turn=True)),a)
        b,_ = run([BAD,True],ACTIVE)
        blocked,_ = run([BAD,False],ACTIVE)
        with self.assertRaises(EvidenceError):
            live.validate(blocked|dict(recovery=blocked["recovery"]|dict(reservation=reader.TOKENS)),blocked)
        for reason in ("auth","rate-limit","tokens"):
            failed = blocked["first"]|dict(reason=reason)
            with self.assertRaises(EvidenceError):
                live.validate(blocked|dict(first=failed,final=failed),blocked)
        with self.assertRaises(EvidenceError):
            live.validate(a|dict(tokens=95922,recovery=a["recovery"]|dict(tokens=95904)),a)
        for reason in ("tokens","model-requests"):
            failed = b["first"]|dict(reason=reason)
            with self.assertRaises(EvidenceError):
                live.validate(b|dict(first=failed,final=failed),b)
        estimated,_ = run([BAD|dict(usage=None),GOOD],ACTIVE)
        for count in (reader.LIMITS.max_tokens,93000):
            with self.assertRaises(EvidenceError):
                live.validate(estimated|dict(estimated=count,recovery=estimated["recovery"]|dict(estimated=count)),estimated)
        for row in (b|dict(tokens=36,estimated=0),a|dict(tokens=18,estimated=100000),
                    a|dict(tokens=3000000018),a|dict(estimated=1),a|dict(estimated=99000),
                    a|dict(estimated=5000,recovery=a["recovery"]|dict(estimated=5000))):
            with self.assertRaises(EvidenceError):
                live.validate(row,a)
        for item in (True,openai_reply(GOOD,usage=None)):
            r,_ = run(PREFIX+[BAD,[TARGET],"5 2",item],ACTIVE)
            self.assertEqual(r["recovery"]["retryEstimated"],r["estimated"])
            self.assertGreater(r["estimated"],0)
        r,_ = run(PREFIX+[BAD,[TARGET],"5 2",GOOD],ACTIVE)
        with self.assertRaises(EvidenceError):
            live.validate(r|dict(estimated=5000,tokens=92000,recovery=r["recovery"]|dict(estimated=5000)),r)

    def test_caps(self):
        r,_ = run([BAD,BAD],ACTIVE)
        self.assertEqual((r["requests"],r["fault"],live.diagnostics.phase(r)),(2,"call-name","recovered"))
        r,_ = run([["denied"]*reader.LIMITS.tool_calls,BAD],ACTIVE)
        self.assertIsNone(r["recovery"])
        for sent in (True,False):
            r,_ = run(PREFIX+[BAD,sent],ACTIVE)
            self.assertIs(r["recovery"]["sent"],sent)
            self.assertEqual(r["requests"],3+sent)
            self.assertEqual(r["estimated"]>0,sent)
        r,_ = run([BAD|dict(usage=dict(prompt_tokens=reader.TOKENS,completion_tokens=3))],ACTIVE)
        self.assertEqual((r["requests"],r["final"]["reason"],r["recovery"]["sent"]),(1,"tokens",False))

    def test_summary(self):
        a,_ = run(PREFIX+[BAD],CONTROL)
        b,_ = run(PREFIX+[BAD,[TARGET],"5 2",GOOD],ACTIVE)
        c = live.results(self.s,[a,b])["recovery"]
        self.assertEqual((c["pairs"],c["attempted"],c["sent"],c["newSelection"],c["newEvidence"]),(1,1,1,1,1))
        self.assertEqual((c["beforeCorrect"],c["viaFormat"],c["after"]["supported"],c["extraRequests"],c["extraTokens"]),(0,1,1,3,54))
        self.assertEqual(c["supported"],dict(gained=1,lost=0))
        self.assertEqual(c["control"]["invalid"],c["treatment"]["invalid"])
        self.assertEqual(c["treatment"]["terminalNames"],0)
        self.assertEqual(live.results(self.s,[a,b],matched=True)["recovery"]["pairs"],0)
        r,_ = run(PREFIX+[[TARGET],BAD|dict(usage=None),GOOD],ACTIVE)
        c = live.results(self.s,[r])["recovery"]
        self.assertGreater(r["recovery"]["estimated"],0)
        self.assertEqual((c["newSelection"],c["newEvidence"],c["after"]["supported"],c["extraEstimated"]),(0,0,1,0))
        self.assertEqual(c["pairs"],0)
        r,_ = run([BAD,GOOD],ACTIVE)
        c = live.results(self.s,[r])["recovery"]
        self.assertEqual((c["after"]["correct"],c["after"]["supported"]),(1,0))
        r,_ = run(PREFIX+[[TARGET],GOOD],ACTIVE)
        self.assertEqual(live.results(self.s,[r])["recovery"]["beforeCorrect"],1)

    def test_replay(self):
        r,_ = run(PREFIX+[BAD,[TARGET],GOOD],ACTIVE)
        for changes in (dict(turn=2),dict(turn=4),dict(turn=True),dict(sent=False),dict(sent=1),
                        dict(fault="other"),dict(estimated=-1),dict(tokens=91),dict(extra=True)):
            with self.assertRaises(EvidenceError):
                live.validate(r|dict(recovery=r["recovery"]|changes),r)
        with self.assertRaises(EvidenceError):
            live.validate(r|dict(recovery=None),r)
        with self.assertRaises(EvidenceError):
            live.validate(r,r,live.DETAIL_VERSION)
        with self.assertRaises(live.Problem):
            live.restore(dict(settings=self.s|dict(version=live.DETAIL_VERSION),state="interrupted",view=None))
        for other in ("original","continue"):
            with self.assertRaises(live.Problem):
                config(timings=[other,"recover"])
        a,_ = run(PREFIX+[BAD],CONTROL)
        s = self.s|dict(version=live.DETAIL_VERSION,timings=["late"])
        live.restore(dict(settings=s,state="finished",view=live.snapshot(s,[a],[])))
        s = self.s|dict(rounds=2,catalogues=list(live.CATALOGUES))
        order = [b[0]["condition"] for b in live.batches(s)]
        self.assertEqual(len(order),16)
        for i in range(0,len(order),2):
            self.assertEqual(order[i].split("-")[0],order[i+1].split("-")[0])
            self.assertEqual("recover" in order[i],i<8)

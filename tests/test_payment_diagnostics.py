"""Payment failure diagnostics never replay an invalid reply or its contents."""
import json
from types import SimpleNamespace as Obj
import unittest
from opendata_agent_check.aggregates import EvidenceError
from unittest.mock import patch

from .test_neutral_payments import ROOT, DATASET, TARGET, GOOD, config, live, reader, run, openai_reply

MISSING = openai_reply(stop="tool_calls")


class Diagnostics(unittest.TestCase):
    def setUp(self):
        self.s = config(ledgers=["ash"],models=["oss"],sites=["ckan"],catalogues=["titles"],timings=["continue"])

    def test_protocol(self):
        invalid_id = openai_reply(calls=[("bad id","read",{})],stop="tool_calls")
        cases = [(MISSING,"missing-calls"),
                 (openai_reply("private payload",stop="tool_calls"),"missing-calls-text"),
                 (openai_reply("private payload",stop="private stop"),"unsupported-stop"),
                 (dict(choices=[]),"structure"),(invalid_id,"call-id")]
        for doc,code in cases:
            with self.subTest(code=code):
                row,requests = run([[ROOT],[DATASET],doc])
                self.assertEqual((row["fault"],row["final"]["reason"]),(code,"malformed"))
                self.assertEqual((len(requests),row["requests"],row["calls"]),(3,3,2))
                self.assertTrue(row["offered"] and not row["selected"] and not row["stop"])
                self.assertEqual(row["refusals"],[])
                self.assertNotIn("private",json.dumps(row))
                self.assertEqual(live.diagnostics.phase(row),"initial")

    def test_validation(self):
        for ident,name,args,code in [
            ("", "read", {}, "call-id"),
            ("x","",{},"empty-name"),
            ("x","private name",{},"call-name"),
            ("x","read",'{"n":1e500}',"argument-values"),
        ]:
            r,_ = run([openai_reply(calls=[(ident,name,args)],stop="tool_calls")])
            self.assertEqual(r["fault"],code)
            self.assertNotIn("private",str(r))
        r,_ = run([openai_reply(calls=[("x","read",{})]*17,stop="tool_calls")])
        self.assertEqual(r["fault"],"call-limit")
        r,_ = run([openai_reply(text=["private"])])
        self.assertEqual(r["fault"],"content")
        self.assertNotIn("private",str(r))

    def test_containers(self):
        for value in (None,[],False,0,"",{},True,1,{"x":1}):
            doc = openai_reply(stop="tool_calls")
            doc["choices"][0]["message"]["tool_calls"] = value
            r,_ = run([doc])
            self.assertEqual(r["fault"],"missing-calls" if value is None or type(value) is list else "structure")
        doc = openai_reply(GOOD)
        doc["choices"][0]["message"]["tool_calls"] = False
        r,_ = run([doc])
        self.assertTrue(r["final"]["correct"] and r["fault"] is None)

    def test_appendix(self):
        a,_ = run([[ROOT],["not-issued"],MISSING])
        b,_ = run([[ROOT],"NO ANSWER",MISSING])
        s = self.s|dict(rounds=2)
        def summary(x,y):
            row = dict(state="finished",settings=s,id="a"*16,view=live.snapshot(s,[x,y|dict(round=2)],[]))
            live.restore(row)
            return live.summary(row)
        lines = summary(a,b)
        self.assertNotEqual(lines,summary(b,a))
        first,second = [line for line in lines if "GPT-OSS 20B · CKAN · Ash · round" in line]
        self.assertIn("round 1",first)
        self.assertIn("Turn 2 refused · Link was not available",first)
        self.assertIn("Before any follow-up",first)
        self.assertIn("After neutral continuation",second)
        self.assertNotIn("not-issued",str(lines))
        self.assertIn("Incomplete · malformed",second)

    def test_precedence(self):
        for body,holds,reason,code in [
            (b'{"model":"untrusted","model":"m"}',False,"malformed","envelope"),
            (b'not-json',False,"malformed","envelope"),
            (json.dumps(MISSING|dict(model="wrong")).encode(),False,"model-identity",None),
            (json.dumps(MISSING|dict(model=reader.MODELS["oss"])).encode(),True,"malformed","validation")]:
            from .test_payment_live import adapter
            a = adapter("ckan")
            a.fetcher.model_channel = lambda:Obj(post=lambda *_:Obj(sent=True,outcome="answered",body=body),
                                                holds_key=lambda x:holds)
            job = next(live.batches(self.s))[0]
            with patch.object(reader,"connect",return_value=a):
                row = reader.trial(job,None,None)
            live.validate(row,job)
            self.assertEqual((row["final"]["reason"],row["fault"]),(reason,code))

    def test_recovery_phases(self):
        r,_ = run([[ROOT],"NO ANSWER",MISSING])
        self.assertEqual(live.diagnostics.summary([r])["phases"],{"continued":1})
        r,_ = run([[ROOT],"NO ANSWER",[DATASET],[TARGET],"5 2",[TARGET]])
        self.assertEqual(r["fault"],"retry-call")
        self.assertEqual(live.diagnostics.summary([r])["phases"],{"format":1})
        self.assertEqual((r["requests"],r["calls"],r["refusals"]),(6,3,[]))
        r,_ = run([[ROOT],[DATASET],[TARGET],"5 2",MISSING])
        self.assertEqual((r["fault"],live.diagnostics.phase(r)),("missing-calls","format"))
        r,_ = run([[ROOT],"NO ANSWER",False])
        self.assertIsNone(r["fault"])
        self.assertFalse(r["stop"]["sent"])

    def test_refusals(self):
        calls = [("a","read","private invalid"),("b","private",{}),
                 ("c","read",dict(url="private",extra=True)),("d","read",dict(url=TARGET)),
                 ("e","read",'{"url":"x","url":"private"}')]
        r,requests = run([[ROOT],openai_reply(calls=calls,stop="tool_calls"),[DATASET],[TARGET],GOOD])
        self.assertEqual(r["refusals"],["arguments","tool","schema","link","arguments"])
        self.assertTrue(r["final"]["correct"])
        self.assertIsNone(r["fault"])
        self.assertNotIn("private",json.dumps([requests,r]))
        d = live.results(self.s,[r])["diagnostics"]
        self.assertEqual((d["refusedTrials"],d["refusedCalls"],d["correctAfterRefusal"]),(1,5,1))
        self.assertEqual(d["refusals"],dict(arguments=2,tool=1,schema=1,link=1))
        r,_ = run([[ROOT],openai_reply(calls=calls*2,stop="tool_calls")])
        self.assertEqual(len(r["refusals"]),7)
        self.assertEqual(r["final"]["reason"],"tool-calls")
        r,_ = run([[ROOT],openai_reply(calls=calls,stop="length")])
        self.assertEqual(r["refusals"],[])

    def test_pre_charge_diagnostics(self):
        r,_ = run([[ROOT],["not-issued"],MISSING])
        r.pop("charges")
        live.validate(r,r,live.RECOVERY_VERSION)
        for reason in ("model-identity","overloaded","malformed"):
            grade = r["final"]|dict(reason=reason)
            with self.assertRaises(EvidenceError):
                live.validate(r|dict(requests=2,first=grade,final=grade,
                                     fault=r["fault"] if reason=="malformed" else None),r,live.RECOVERY_VERSION)
        with self.assertRaises(EvidenceError):
            live.validate(r|dict(requests=0,calls=0,steps=[],refusals=[],catalogue=False),r,live.RECOVERY_VERSION)

    def test_replay(self):
        def restore(s,r):
            live.restore(dict(state="finished",settings=s,view=live.snapshot(s,[r],[])))
        bad,_ = run([[ROOT],[DATASET],MISSING])
        good,_ = run([[ROOT],[DATASET],[TARGET],GOOD])
        restore(self.s,bad)
        coarse = self.s|dict(version=live.COARSE_VERSION)
        legacy = {k:v for k,v in bad.items() if k!="charges"}
        restore(coarse,legacy|dict(fault="validation"))
        with self.assertRaises(live.Problem):
            restore(coarse,legacy|dict(fault="call-id"))
        self.assertEqual(live.results(coarse,[bad])["diagnostics"]["malformed"],1)
        restore(self.s,good)
        for r in (bad|dict(fault="private"),bad|dict(fault=None),bad|dict(fault="retry-call"),
                  bad|dict(refusals=["tool"]),bad|dict(refusals=""),good|dict(fault="validation"),
                  bad|dict(requests=0,calls=0,steps=[],offered=False,found=False,catalogue=False),
                  bad|dict(requests=2,offered=False,found=False,steps=[bad["steps"][0],bad["steps"][1]|dict(sent=False)])):
            with self.assertRaises(live.Problem):
                restore(self.s,r)
        refused,_ = run([[ROOT],["not-issued"],MISSING])
        with self.assertRaises(live.Problem):
            restore(self.s,refused|dict(refusals=["private"]))
        for reason in ("model-identity","overloaded"):
            grade = refused["final"]|dict(reason=reason)
            with self.assertRaises(live.Problem):
                restore(self.s,refused|dict(requests=2,first=grade,final=grade,fault=None))
        old = {k:v for k,v in legacy.items() if k not in ("fault","refusals")}
        earlier = self.s|dict(version=live.STOP_VERSION)
        restore(earlier,old)
        self.assertIsNone(live.results(earlier,[old])["diagnostics"])
        for s,r in ((self.s,old),(earlier,bad)):
            with self.assertRaises(live.Problem):
                restore(s,r)
        d = live.results(self.s,[bad])
        self.assertEqual(d["diagnostics"]["failures"],{"missing-calls":1})
        self.assertEqual(d["diagnostics"],d["conditions"][bad["condition"]]["diagnostics"])
        self.assertEqual(live.results(self.s,[bad],matched=True)["diagnostics"]["malformed"],0)

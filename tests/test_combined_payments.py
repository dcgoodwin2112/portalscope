"""Offline combined payment interventions, chronology and accounting."""
from copy import deepcopy
import json
import unittest

from .test_tool_recovery import BAD, GOOD, NEUTRAL, PREFIX, ROOT, DATASET, TARGET, reader, live, run, config, openai_reply
from opendata_agent_check.aggregates import EvidenceError

BOTH = "titles-combined-late"
EARLY = "NO ANSWER"


class Combined(unittest.TestCase):
    def setUp(self):
        self.s = config(ledgers=["ash"],models=["oss"],sites=["ckan"],catalogues=["titles"],timings=["continue","combined"])

    def test_orders(self):
        for first,second,order,kind in ((EARLY,BAD,"stop-recovery","recovered"),(BAD,EARLY,"recovery-stop","continued")):
            for site in ("dkan","ckan"):
                r,requests = run(PREFIX+[first,second,[TARGET],"5 2",GOOD],BOTH,site)
                self.assertEqual([s["turn"] for s in r["steps"]],[1,2,5])
                self.assertTrue(r["final"]["correct"] and r["selected"] and r["evidence"])
                self.assertEqual((r["requests"],r["calls"],r["sent"]),(7,3,True))
                self.assertNotIn("tools",requests[-1])
                self.assertNotIn("private",json.dumps([requests,r]))
                self.assertEqual([m["content"] for m in requests[4]["messages"][-2:]],
                                 [reader.CONTINUE,reader.RECOVER][::1 if first==EARLY else -1])
                v = live.payment_sequence.summary([r])
                self.assertEqual(v["order"],{order:1})
                self.assertEqual((v["early"],v["continued"],v["reached"],v["gained"],v["lost"]),(1,1,1,1,0))
                self.assertEqual(v["total"],dict(requests=4,measured=72,estimated=0))
                self.assertEqual([v["costs"][k]["requests"] for k in (*order.split("-"),"format")],[1,2,1])
                t,_ = run(PREFIX+[first,second,BAD],BOTH,site)
                self.assertEqual((t["fault"],live.diagnostics.phase(t)),("call-name",kind))
                t,_ = run(PREFIX+[first,second,[TARGET],"5 2",BAD],BOTH,site)
                self.assertEqual(live.diagnostics.phase(t),"format")
                self.assertEqual(t["requests"],7)
        r,_ = run([[ROOT],EARLY,[DATASET],BAD,[TARGET],GOOD],BOTH)
        self.assertEqual([x["turn"] for x in r["steps"]],[1,3,5])
        r,_ = run([BAD,[ROOT],EARLY,[DATASET],[TARGET],GOOD],BOTH)
        self.assertEqual(r["recovery"]["turn"],1)
        self.assertEqual(r["stop"]["turn"],3)
        r,_ = run(PREFIX+[BAD,GOOD,EARLY],BOTH)
        self.assertEqual(live.payment_sequence.summary([r])["lost"],1)
        self.assertEqual((r["requests"],r["calls"]),(5,2))

    def test_blocked(self):
        for a,b in ((BAD,EARLY),(EARLY,BAD)):
            for sent in (True,False):
                r,_ = run(PREFIX+[a,b,sent],BOTH)
                v = live.payment_sequence.summary([r])
                self.assertEqual(v["total"],dict(requests=1+sent,measured=18,estimated=r["estimated"]))
                self.assertEqual(v["blocked"],int(b==EARLY and not sent))
                self.assertEqual(r["requests"],4+sent)
                self.assertTrue(r["final"]["incomplete"])
            r,_ = run(PREFIX+[a,b,[TARGET],"5 2",False],BOTH)
            self.assertFalse(r["sent"])
            self.assertTrue(r["eligible"])
        r,_ = run(PREFIX+[openai_reply(EARLY,usage=None),BAD|dict(usage=None),[TARGET],GOOD],BOTH)
        self.assertEqual(live.payment_sequence.summary([r])["total"]["estimated"],r["charges"][3]["reserved"])
        r,_ = run(PREFIX+[EARLY,BAD|dict(usage=dict(prompt_tokens=99999,completion_tokens=1))],BOTH)
        self.assertEqual((r["final"]["reason"],r["recovery"]["sent"]),("tokens",False))
        r,_ = run(PREFIX+[BAD,[TARGET],"5 2",GOOD],BOTH)
        self.assertEqual(live.payment_sequence.summary([r])["order"],{"recovery":1})

    def test_prior_correct(self):
        r,_ = run(PREFIX+[GOOD,False],BOTH)
        self.assertEqual(live.payment_sequence.summary([r])["blockedCorrect"],1)
        a,_ = run(PREFIX+[GOOD,BAD,GOOD],BOTH)
        c = live.results(self.s,[a])["recovery"]
        self.assertEqual((c["sequence"]["treatment"]["gained"],c["after"]["correct"]),(0,1))
        self.assertIn("1 correct after a reminder"," ".join(live.payment_recovery.describe(c)))

    def test_validation(self):
        r,_ = run(PREFIX+[EARLY,BAD,[TARGET],GOOD],BOTH)
        def invalid(x):
            with self.assertRaises(EvidenceError):
                live.validate(x,r)
        for i,patch in [(0,dict(sent=1)),(1,dict(measured=-1)),(1,dict(reserved=1)),
                        (2,dict(measured=19)),(3,dict(estimated=4)),(4,dict(reserved=99999)),(4,dict(extra="raw"))]:
            x = deepcopy(r)
            x["charges"][i].update(patch)
            invalid(x)
        for key,patch in (("stop",dict(tokens=53)),("recovery",dict(tokens=71)),("recovery",dict(turn=3)),
                          ("recovery",dict(retryEstimated=8)),("recovery",dict(reservation=5000))):
            invalid(r|{key:r[key]|patch})
        invalid(r|dict(tokens=r["tokens"]+1))
        inflated = deepcopy(r)
        inflated["charges"][-1]["estimated"] = inflated["estimated"] = 1
        invalid(inflated)
        invalid(r|dict(charges=r["charges"][:-1]))
        invalid(r|dict(charges=r["charges"]+[dict(sent=False,measured=0,estimated=0,reserved=7777)]))
        invalid(r|dict(recovery=None))
        invalid(r|dict(stop=None))
        invalid(r|dict(steps=r["steps"][:2]+[r["steps"][2]|dict(turn=4)]))
        with self.assertRaises(EvidenceError):
            live.validate(r,r,live.RECOVERY_VERSION)
        for key in ("original","late","recover"):
            with self.assertRaises(live.Problem):
                config(timings=["combined",key])
        with self.assertRaises(live.Problem):
            live.restore(dict(state="interrupted",view=None,settings=self.s|dict(version=live.RECOVERY_VERSION)))
        a,_ = run(PREFIX+[EARLY,GOOD],NEUTRAL)
        s = self.s|dict(timings=["continue"],version=live.RECOVERY_VERSION)
        old = {k:v for k,v in a.items() if k!="charges"}
        live.restore(dict(state="finished",settings=s,view=live.snapshot(s,[old],[])))

    def test_chronology(self):
        r,_ = run(PREFIX+[EARLY,BAD,["not-issued"],GOOD],BOTH)
        report = live.diagnostics.appendix([r],live.labels(self.s),live.payments.MODELS)[1]
        self.assertLess(report.index("Request 3"),report.index("Request 4"))
        self.assertLess(report.index("Request 4"),report.index("Turn 5 refused"))
        for delta in (-600,9000):
            x,_ = run([[ROOT],EARLY,openai_reply(GOOD,usage=None)],BOTH)
            for c in x["charges"][1:]:
                c["reserved"] += delta
            x["charges"][-1]["estimated"] += delta
            x["estimated"] += delta
            with self.assertRaises(EvidenceError):
                live.validate(x,x)

    def test_written_deadline(self):
        r,_ = run(PREFIX+[EARLY,BAD,[TARGET],"5 2",True],BOTH)
        r["final"]["reason"] = "time"
        live.validate(r,r)
        r["charges"][-1].update(measured=24,estimated=0)
        r["retry_tokens"] = 24
        r["tokens"] += 24
        r["recovery"]["retryEstimated"] = r["estimated"] = 0
        with self.assertRaises(EvidenceError):
            live.validate(r,r)

    def test_growth(self):
        direct,_ = run([GOOD],BOTH)
        direct["charges"][0]["reserved"] += 1
        with self.assertRaises(EvidenceError):
            live.validate(direct,direct)
        r,_ = run([False],BOTH)
        r["first"]["reason"] = r["final"]["reason"] = "time"
        with self.assertRaises(EvidenceError):
            live.validate(r|dict(charges=[]),r)
        for reply in (False,openai_reply(GOOD,usage=None)):
            r,_ = run(PREFIX+[BAD,[TARGET],reply],BOTH)
            last = r["charges"][-1]
            if reply:
                last["reserved"] = last["estimated"] = r["estimated"] = 95000
            else:
                last["reserved"] = 100000
                r["first"]["reason"] = r["final"]["reason"] = "tokens"
            with self.assertRaises(EvidenceError):
                live.validate(r,r)
        r,_ = run(PREFIX+[EARLY,BAD,openai_reply(GOOD,usage=None)],BOTH)
        r["charges"][3]["reserved"] = 5530
        r["charges"][4]["reserved"] = r["charges"][4]["estimated"] = 5575
        r["estimated"] = r["recovery"]["reservation"] = 5575
        with self.assertRaises(EvidenceError):
            live.validate(r,r)

    def test_reservations(self):
        r,_ = run(PREFIX+[EARLY,BAD,False],BOTH)
        with self.assertRaises(EvidenceError):
            live.validate(r|dict(recovery=None),r)
        forged,_ = run(PREFIX+[BAD,["not-issued"],False],BOTH)
        grade = forged["first"]|dict(reason="time")
        with self.assertRaises(EvidenceError):
            live.validate(forged|dict(selected=True,first=grade,final=grade),forged)
        paid,_ = run(PREFIX+[BAD,[TARGET],"5 2",GOOD],BOTH)
        paid["charges"][-1]["measured"] = paid["retry_tokens"] = 1_999_999_999
        paid["tokens"] += 1_999_999_999-18
        with self.assertRaises(EvidenceError):
            live.validate(paid,paid)
        a,_ = run([BAD,GOOD],BOTH)
        for charge in a["charges"]:
            charge["reserved"] += 30000
        a["recovery"]["reservation"] += 30000
        with self.assertRaises(EvidenceError):
            live.validate(a,a)
        b,_ = run(PREFIX+[BAD,[TARGET],"5 2",False],BOTH)
        oversized = deepcopy(b)
        oversized["charges"][-1]["reserved"] = reader.TOKENS
        oversized["final"]["reason"] = "tokens"
        with self.assertRaises(EvidenceError):
            live.validate(oversized,b)
        previous = b["charges"][-2]
        previous.update(measured=0,estimated=previous["reserved"])
        b["charges"][-3]["measured"] += 90500
        b.update(tokens=b["tokens"]+90500-18,estimated=previous["reserved"])
        b["final"]["reason"] = "tokens"
        with self.assertRaises(EvidenceError):
            live.validate(b,b)

    def test_pairs(self):
        a,_ = run(PREFIX+[EARLY,BAD],NEUTRAL)
        b,_ = run(PREFIX+[EARLY,BAD,[TARGET],GOOD],BOTH)
        d = live.results(self.s,[a,b])
        c = d["recovery"]
        self.assertIsNone(d["continuation"])
        self.assertEqual((c["control"]["invalid"],c["treatment"]["invalid"],c["pairs"]),(1,1,1))
        self.assertEqual(c["supported"],dict(gained=1,lost=0))
        self.assertEqual(c["sequence"]["control"]["order"],{"stop":1})
        self.assertEqual(c["sequence"]["treatment"]["order"],{"stop-recovery":1})
        self.assertEqual(live.results(self.s,[a,b],matched=True)["recovery"]["pairs"],0)
        self.assertEqual(live.results(self.s,[b])["recovery"]["pairs"],0)
        solo = self.s|dict(timings=["combined"])
        self.assertEqual(live.results(solo,[b])["recovery"]["treatment"]["starts"],1)
        self.assertEqual(live.DEFAULTS["timings"],["original","late"])
        s = self.s|dict(rounds=4,catalogues=list(live.CATALOGUES),models=["gemma","oss"],
                        ledgers=list(reader.FRESH),sites=["dkan","ckan"],workers=4)
        self.assertEqual(len(live.planned(s)),512)
        for model in s["models"]:
            for ledger in s["ledgers"]:
                for site in s["sites"]:
                    order = [j["condition"] for batch in live.batches(s) for j in batch
                             if (j["model"],j["ledger"],j["site"])==(model,ledger,site)]
                    self.assertEqual(sum("combined" in x for x in order[::2]),8)
                    for x,y in zip(order[::2],order[1::2]):
                        self.assertEqual(x.split("-")[0],y.split("-")[0])
                        self.assertNotEqual(x,y)

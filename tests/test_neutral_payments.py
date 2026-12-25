"""Scripted end-to-end neutral continuation and replay. No live provider."""
import json
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import continuation_ledgers as fresh, seed_procurement
from .test_payment_live import adapter, config, live, openai_reply, pins, reader, sample

GOOD = '{"H1":5,"H2":2}'
CONTROL = "titles-late"
NEUTRAL = "titles-continue-late"
ROOT = "root"
DATASET = "dataset"
TARGET = "/calculate/ash/payments_2025/count_by_half_year"


def run(script,condition=NEUTRAL,site="ckan"):
    a = adapter(site)
    a.enumerate().value.handles = [reader.handle(site,t) for t in reader.all_tables().values()]
    j = dict(model="oss",site=site,ledger="ash",round=1,condition=condition)
    urls = {ROOT:a.base+"/",DATASET:"/dataset/"+reader.handle(site,reader.all_tables()["ash"])}
    sequence = iter(script)
    requests = []
    def post(body,until):
        requests.append(json.loads(body))
        item = next(sequence)
        if type(item) is bool:
            return Obj(sent=item,outcome="deadline",detail="timeout")
        if type(item) is dict:
            reply = item
        elif type(item) is list:
            reply = openai_reply(calls=[(str(i),"read",dict(url=urls.get(x,x))) for i,x in enumerate(item)],stop="tool_calls")
        else:
            reply = openai_reply(item)
        return Obj(sent=True,outcome="answered",body=json.dumps(dict(reply,model=reader.MODELS["oss"])).encode())
    a.fetcher.model_channel = lambda: Obj(post=post,holds_key=lambda _:False)
    with patch.object(reader,"connect",return_value=a),patch.object(reader,"metadata",side_effect=lambda *_:{}), \
         patch.object(reader,"rows",side_effect=lambda a,n,t:fresh.tables()[n].records):
        row = reader.trial(j,None,None)
        live.validate(row,j)
        return row,requests


class Neutral(unittest.TestCase):
    def test_inventories(self):
        self.assertEqual(seed_procurement.collection("continuation"),(fresh.COLLECTION,fresh.tables()))
        self.assertEqual(reader.all_tables(),pins.fixtures(True))
        self.assertEqual(set(reader.tables(True)) & set(reader.tables()),set(reader.tables())-{
            k for k in reader.tables() if reader.suitable(k)})
        for site in reader.ORIGINS:
            a = adapter(site)
            with self.assertRaises(EvidenceError):
                reader.catalogue(a,"titles",True)
            a.enumerate().value.handles = [reader.handle(site,t) for t in reader.all_tables().values()]
            for mode in live.CATALOGUES:
                data,links = reader.catalogue(a,mode,True)
                self.assertEqual(len(data["datasets"]),20)
                self.assertEqual({n for _,n in links.values()},set(reader.tables(True)))
            for n,t in fresh.tables().items():
                self.assertEqual(reader.calculate(n,t.records,"payments_2025",reader.HALVES),reader.KEYS[n.split("-")[0]])
                self.assertEqual(sum(len(m["links"]) for m in reader.menu(n).values()),4)
                ds,rid = fresh.PINS[site][n]
                if site=="dkan":
                    res = dict(format="CSV",downloadURL=a.base+"/sites/default/files/"+fresh.COLLECTION+"/"+t.slug+".csv")
                    doc = dict(title=t.title,description=t.description,identifier=ds,accessLevel="public",
                               distribution=[dict(identifier=rid,data=res)])
                else:
                    res = dict(id=rid,package_id=ds,datastore_active=True,format="CSV",state="active",url=a.base+"/datastore/dump/"+rid)
                    doc = dict(success=True,result=dict(title=t.title,notes=t.description,id=ds,name=t.slug,private=False,
                                                       state="active",resources=[res]))
                with patch.object(reader,"read",return_value=doc):
                    self.assertEqual(reader.metadata(a,n,1)["title"],t.title)
                    res["format"] = "drift"
                    with self.assertRaises(EvidenceError):
                        reader.metadata(a,n,1)
        with self.assertRaises(EvidenceError):
            fresh.check_samples("dkan",[])
        with self.assertRaises(EvidenceError),patch.dict(reader.KEYS,ash=dict(H1=6,H2=2)):
            fresh.tables.__wrapped__()

    def test_seeder_guards(self):
        labels = {"com.docker.compose."+k:v for k,v in dict(project="oac-ckan",service="ckan",
                  working_dir=str(seed_procurement.SITE.parent/"oac-ckan")).items()}
        labels["com.docker.compose.project.working_dir"] = labels.pop("com.docker.compose.working_dir")
        with patch.object(seed_procurement,"run",return_value="{}"),patch.object(reader,"admit") as admit:
            with self.assertRaises(EvidenceError):
                seed_procurement.preflight_fresh("ckan")
            admit.assert_not_called()
        found = Obj(ok=True,value=Obj(handles=[],truncated=False,skipped=False))
        with patch.object(seed_procurement,"connect") as connect,patch.object(reader,"admit"), \
             patch.object(fresh,"check_samples"),patch.object(seed_procurement,"run") as call:
            connect.return_value.enumerate.return_value = found
            call.side_effect = [json.dumps(labels),"collision"]
            with self.assertRaises(EvidenceError):
                seed_procurement.preflight_fresh("ckan")
            self.assertEqual(call.call_count,2)
            found.value.handles = [fresh.SLUGS["oak"]]
            call.side_effect = [json.dumps(labels)]
            with self.assertRaises(EvidenceError):
                seed_procurement.preflight_fresh("ckan")

    def test_discovery(self):
        for site in reader.ORIGINS:
            for start,more in (([[ROOT]],[[DATASET],[TARGET]]),([[ROOT],[DATASET]],[[TARGET]])):
                script = start+["private guess"]
                a,control = run(script,CONTROL,site)
                b,treated = run(script+more+["5 2",GOOD],NEUTRAL,site)
                self.assertEqual(control,treated[:len(control)])
                self.assertEqual(a["stop"]["turn"],len(control))
                self.assertFalse(a["stop"]["attempted"] or a["stop"]["sent"])
                self.assertTrue(b["stop"]["attempted"] and b["stop"]["sent"])
                self.assertEqual(b["stop"]["grade"],a["final"])
                self.assertEqual(b["stop"]["tokens"],a["tokens"])
                self.assertNotIn("private guess",str(b)+str(treated))
                follow = treated[len(control)]
                self.assertEqual(follow["messages"][-1]["content"],reader.CONTINUE)
                self.assertEqual(follow["tools"],control[-1]["tools"])
                self.assertNotIn(reader.NOTE,str(follow))
                self.assertTrue(b["offered"] and b["selected"] and b["evidence"] and b["exposed"])
                self.assertIn(reader.NOTE,str(treated[-2]))
                self.assertEqual(b["first"],reader.grade("5 2",reader.KEYS["ash"]))
                self.assertTrue(b["sent"] and b["final"]["correct"])
                self.assertFalse(treated[-1].get("tools"))
                self.assertEqual(len(treated),6)
                self.assertEqual(b["requests"],6)

    def test_limits(self):
        r,_ = run([[ROOT],"NO ANSWER",[DATASET],[TARGET],"5 2",GOOD])
        self.assertTrue(r["sent"] and r["final"]["correct"])
        for start in ("NO ANSWER",GOOD,"wrong"):
            r,sent = run([[ROOT],start,"NO ANSWER"])
            self.assertEqual(len(sent),3)
            self.assertTrue(r["stop"]["sent"])
            self.assertFalse(r["evidence"] or r["sent"] or r["final"]["correct"])
        for seq in ([],[[ROOT],[DATASET],["/rows/ash"]],[[ROOT],[DATASET],[TARGET]],
                    [[ROOT],[DATASET],["/calculate/ash/payments_2025/count"]]):
            r,sent = run(seq+[GOOD])
            self.assertIsNone(r["stop"])
            self.assertEqual(len(sent),len(seq)+1)
        r,sent = run([[ROOT],["bad"]*7,"NO ANSWER"])
        self.assertFalse(r["stop"]["attempted"])
        self.assertEqual(len(sent),3)
        for written in (False,True):
            r,sent = run([[ROOT],"NO ANSWER",written])
            self.assertTrue(r["stop"]["attempted"] and r["final"]["incomplete"])
            self.assertIs(r["stop"]["sent"],written)
            self.assertEqual(r["requests"],2+written)
            r,_ = run([[ROOT],[DATASET],"NO ANSWER",[TARGET],written])
            self.assertTrue(r["selected"] and r["final"]["incomplete"])
            self.assertIs(r["evidence"],written)

    def test_replay(self):
        s = config(models=["oss"],sites=["ckan"],ledgers=["ash"],catalogues=["titles"],timings=["continue"])
        def restore(row):
            live.restore(dict(settings=s,state="finished",view=live.snapshot(s,[row],[])))
        r,_ = run([[ROOT],"NO ANSWER",[DATASET],[TARGET],GOOD])
        restore(r)
        for change in (dict(turn=1),dict(turn=3),dict(sent=1),dict(sent=False),dict(tokens=-1),dict(attempted=False),
                       dict(grade=r["first"]|dict(raw="private")),dict(raw="private")):
            with self.assertRaises(live.Problem):
                restore(r|dict(stop=r["stop"]|change))
        with self.assertRaises(live.Problem):
            restore(r|dict(stop=None))
        a,_ = run([[ROOT],[DATASET],[TARGET],GOOD])
        with self.assertRaises(live.Problem):
            restore(a|dict(stop=dict(turn=4,attempted=True,sent=False,tokens=a["tokens"],grade=a["final"])))
        blocked,_ = run([[ROOT],"NO ANSWER",False])
        restore(blocked)
        with self.assertRaises(live.Problem):
            restore(blocked|dict(stop=blocked["stop"]|dict(attempted=1)))
        for reason in ("model-identity","output-tokens","malformed","overloaded"):
            forged = blocked["first"] | dict(reason=reason)
            with self.assertRaises(live.Problem):
                restore(blocked|dict(first=forged,final=forged))
        s.update(version=live.PATH_VERSION)
        with self.assertRaises(live.Problem):
            live.restore(dict(settings=s,state="interrupted",view=None))
        s = config(catalogues=["titles"],timings=["late"],sites=["ckan"],models=["oss"])
        old = sample(next(live.batches(s))[0])
        for k in ("stop","fault","refusals"):
            old.pop(k)
        s.update(version=live.PATH_VERSION)
        restore(old)
        self.assertEqual(live.results(s,[old])["catalogues"]["titles"]["operations"]["evidence"],1)

    def test_pre_charge_guards(self):
        # Version 5 has no request charges. Its independent checks must
        # still reject impossible histories after the version 6 upgrade.
        def previous(script):
            row,_ = run(script)
            row.pop("charges")
            live.validate(row,row,live.RECOVERY_VERSION)
            return row

        def reject(row):
            with self.assertRaises(EvidenceError):
                live.validate(row,row,live.RECOVERY_VERSION)

        r = previous([[ROOT],"NO ANSWER",[DATASET],[TARGET],GOOD])
        reject(r|dict(stop=r["stop"]|dict(sent=1)))
        blocked = previous([[ROOT],"NO ANSWER",False])
        forged = blocked["first"]|dict(reason="malformed")
        reject(blocked|dict(first=forged,final=forged,fault="structure"))
        r = previous([[ROOT],"NO ANSWER",GOOD])
        reject(r|dict(stop=r["stop"]|dict(tokens=reader.TOKENS),tokens=reader.TOKENS))
        r = previous([[ROOT],"NO ANSWER",[DATASET],[TARGET],"5 2",GOOD])
        reject(r|dict(tokens=reader.TOKENS))
        r = previous([[ROOT],"NO ANSWER",[DATASET],[TARGET],"5 2",False])
        reject(r|dict(final=r["final"]|dict(reason="malformed"),fault="structure"))
        r = previous([[ROOT],"NO ANSWER",[DATASET],[TARGET]+["bad"]*5,"5 2"])
        reject(r|dict(eligible=True,sent=True,requests=r["requests"]+1,
                      final=reader.grade(GOOD,reader.KEYS["ash"])))

    def test_retry_limits(self):
        r,_ = run([[ROOT],"NO ANSWER",[DATASET],[TARGET]+["bad"]*5,"5 2"])
        self.assertEqual((r["calls"],r["eligible"]),(8,False))
        with self.assertRaises(EvidenceError):
            live.validate(r|dict(eligible=True,sent=True,requests=r["requests"]+1,
                                 final=reader.grade(GOOD,reader.KEYS["ash"])),r)
        for written in (True,False):
            r,_ = run([[ROOT],"NO ANSWER",[DATASET],[TARGET],"5 2",written])
            self.assertTrue(r["eligible"])
            self.assertIs(r["sent"],written)
            for reason in ("portal","data","tool-calls","turns") if written else ("malformed","model-identity"):
                with self.assertRaises(EvidenceError):
                    live.validate(r|dict(final=r["final"]|dict(reason=reason)),r)

    def test_reservations(self):
        r,_ = run([[ROOT],"NO ANSWER",GOOD])
        with self.assertRaises(EvidenceError):
            live.validate(r|dict(stop=r["stop"]|dict(tokens=reader.TOKENS),tokens=reader.TOKENS),r)
        r,_ = run([[ROOT],"NO ANSWER",[DATASET],[TARGET],"5 2",GOOD])
        with self.assertRaises(EvidenceError):
            live.validate(r|dict(tokens=reader.TOKENS),r)
        s = config(models=["oss"],sites=["ckan"],ledgers=["ash"],catalogues=["titles"],timings=["continue"])
        totals = live.results(s,[r])["continuation"]["neutral"]
        self.assertEqual((totals["newlyCorrect"],totals["viaFormatRetry"]),(1,1))

    def test_stages(self):
        s = config(models=["oss"],sites=["ckan"],ledgers=["ash"],catalogues=["titles"],timings=["continue"])
        r,_ = run([[ROOT],[DATASET],[ROOT],GOOD,False])
        stats = live.results(s,[r])["continuation"]["neutral"]
        self.assertEqual((stats["blockedCorrect"],stats["lostCorrect"]),(1,0))
        self.assertEqual(live.stage(r),"dataset")
        r,_ = run([[ROOT],[TARGET],"NO ANSWER",GOOD])
        self.assertTrue(r["stop"]["sent"])
        self.assertEqual(live.stage(r),"catalogue")
        self.assertFalse(r["selected"])

    def test_pairs(self):
        s = config(models=["oss"],sites=["ckan"],ledgers=["ash"],catalogues=["titles"],timings=["late","continue"])
        control,_ = run([[ROOT],[DATASET],"NO ANSWER"],CONTROL)
        treat,_ = run([[ROOT],[DATASET],"NO ANSWER",[TARGET],GOOD])
        c = live.results(s,[control,treat])["continuation"]
        self.assertEqual((c["pairs"],c["bothOffered"],c["evidence"],c["selection"]),(1,1,dict(gained=1,lost=0),dict(gained=1,lost=0)))
        self.assertEqual(c["neutral"]["stages"]["dataset"],dict(stops=1,sent=1,evidence=1))
        self.assertEqual(c["neutral"]["additionalTokens"],treat["tokens"]-control["tokens"])
        self.assertEqual(c["neutral"]["afterCorrect"],1)
        self.assertEqual(c["neutral"]["newlyCorrect"],1)
        self.assertEqual(c["correct"],dict(gained=1,lost=0))
        self.assertEqual(c["tokenDelta"],treat["tokens"]-control["tokens"])
        self.assertEqual(c["control"]["sent"],0)
        failed,_ = run([[ROOT],"NO ANSWER",True])
        c = live.results(s,[control,failed])["continuation"]
        self.assertEqual((c["pairs"],c["bothOffered"],c["neutral"]["incomplete"]),(1,0,1))
        self.assertEqual(live.results(s,[control,failed],matched=True)["continuation"]["pairs"],0)
        self.assertEqual(live.results(s,[control])["continuation"]["pairs"],0)
        self.assertEqual(live.results(s,[treat])["continuation"]["pairs"],0)
        lost,_ = run([[ROOT],GOOD,"NO ANSWER"])
        self.assertEqual(live.results(s,[lost])["continuation"]["neutral"]["lostCorrect"],1)

    def test_design(self):
        for bad in (dict(ledgers=["ash","alder"]),dict(timings=["original","continue"])):
            with self.assertRaises(live.Problem):
                config(**bad)
        s = config(models=["gemma","oss"],sites=["dkan","ckan"],ledgers=list(reader.FRESH),
                   rounds=4,workers=4,timings=["late","continue"])
        self.assertEqual(len(live.planned(s)),512)
        for model in s["models"]:
            for site in s["sites"]:
                jobs = [j for b in live.batches(s) for j in b if j["model"]==model and j["site"]==site and j["ledger"]=="ash"]
                for i in range(0,len(jobs),2):
                    a,b = (j["condition"] for j in jobs[i:i+2])
                    self.assertEqual(a.split("-")[0],b.split("-")[0])
                    self.assertNotEqual(a,b)
                self.assertEqual(sum("continue" in j["condition"] for j in jobs[::2]),8)

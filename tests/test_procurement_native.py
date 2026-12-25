"""Local fixture administrator and delivery boundary tests. Never contact a portal."""
from copy import deepcopy
import json
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import publish_procurement as pub
from .test_operation_discovery import fake_adapter, fixture as job_for
from tools import run_native_procurement as study
from .provider_fake import openai_reply


def fixture(site, name, published=True):
    h, k, rid = pub.api.identity(site, name)
    t = pub.api.tables()[name]
    a = fake_adapter(site)
    a.url = lambda path, *args: a.base+path
    value = pub.pair(site,name)[int(published)]
    if site=="dkan":
        note = a.url("/api/1/metastore/schemas/data-dictionary/items/"+t.slug)
        data = dict(format="CSV", describedBy=note,
                    downloadURL=a.base+"/sites/default/files/portalscope-procurement-transfer-v1/"+t.slug+".csv")
        ds = dict(identifier=h, accessLevel="public", distribution=[dict(identifier=rid,data=data)])
        return a, [ds,value]
    resource = dict(id=rid,package_id=k,state="active",datastore_active=True,name=t.title,
                    format="CSV",url=a.base+"/datastore/dump/"+rid,description=value)
    return a,[dict(success=True,result=resource)]


class Publication(unittest.TestCase):
    def test_public(self):
        for s in pub.ORIGINS:
            for name in pub.NAMES:
                for state in [False, True]:
                    a, docs = fixture(s,name,state)
                    with patch.object(pub,"read",side_effect=docs):
                        self.assertEqual(pub.current(a,name),pub.manifest(name) if state else None)
        with self.assertRaises(EvidenceError):
            pub.manifest("maple")

    def test_drift(self):
        for s,path in [("ckan",("result","package_id")),("ckan",("result","url")),
                       ("ckan",("result","description")),("dkan",("distribution",0,"data","downloadURL")),
                       ("dkan",("distribution",0,"data","describedBy"))]:
            a,docs = fixture(s,"birch")
            target = docs[0]
            for k in path[:-1]:
                target = target[k]
            target[path[-1]]="different"
            with patch.object(pub,"read",side_effect=docs) as get,self.assertRaises(EvidenceError):
                pub.current(a,"birch")
            self.assertEqual(get.call_count,1)
        a,docs=fixture("dkan","willow")
        docs[1]["data"]["portalscope"]["links"][0]="https://other.example/"
        with patch.object(pub,"read",side_effect=docs),self.assertRaises(EvidenceError):
            pub.current(a,"willow")

    def test_patch(self):
        import contextlib,io
        items,resources,packages,changes=[],{},{},[]
        for n in pub.NAMES:
            h,k,rid=pub.api.identity("ckan",n)
            _,docs=fixture("ckan",n,False)
            r=resources[rid]=docs[0]["result"]
            packages[k]=dict(id=k,name=h,private=False,state="active",title=r["name"],resources=[r])
            items.append((h,k,rid,r["name"],pub.pair("ckan",n)[1]))
        def get_action(op):
            def act(ctx,p):
                if op=="package_show":
                    return packages[p["id"]]
                if op=="resource_show":
                    return resources[p["id"]]
                self.assertEqual(op,"resource_patch")
                self.assertEqual(set(p),{"id","description"})
                changes.append(p["id"])
                resources[p["id"]]["description"]=p["description"]
            return act
        def exercise(restore=False,check=False):
            with contextlib.redirect_stdout(io.StringIO()):
                exec(pub.CKAN,dict(toolkit=Obj(get_action=get_action),items=items,restore=restore,check_only=check))
        exercise(check=True)
        for prop in ("description","url"):
            with patch.dict(r,{prop:"other"}),self.assertRaises(ValueError):
                exercise()
        self.assertFalse(changes)
        original=deepcopy(resources)
        exercise()
        exercise()
        self.assertEqual(len(changes),8)
        exercise(restore=True)
        self.assertEqual(len(changes),16)
        self.assertEqual(resources,original)



def simulate(job, steps, *, missing=False, runner=study.run):
    a=fake_adapter(job["site"])
    table=pub.api.tables()[job["ledger"]]
    replies=iter(steps)
    requests=[]
    def post(body,until):
        requests.append(json.loads(body))
        step=next(replies)
        if step=="timeout":
            return Obj(sent=True,outcome="deadline",body=b"",detail="timeout")
        if step=="offline":
            return Obj(sent=False,outcome="error",detail="connection",body=b"")
        if step=="start":
            step=a.base+"/"
        if step=="table":
            step="/dataset/"+pub.api.identity(a.platform,job["ledger"])[0]
        if step.startswith(("/","https://")):
            doc=openai_reply(calls=[("id","read",dict(url=step))],stop="tool_calls")
        else:
            doc=openai_reply(step)
        return Obj(sent=True,outcome="answered",body=json.dumps(dict(doc,model=study.base.MODELS[job["model"]])).encode())
    a.fetcher.model_channel=lambda:Obj(post=post,holds_key=lambda _:False)
    with patch.object(study,"connect",return_value=a),patch.object(pub.api,"metadata",side_effect=lambda *args:{}), \
         patch.object(pub,"current",side_effect=lambda a,n,t:None if missing else pub.manifest(n)), \
         patch.object(pub.api,"verified",return_value=table.records):
        return runner(job),requests


COUNT="/calculate/birch/awards_2025/count"


class Continuation(unittest.TestCase):
    def test_paths(self):
        prompts=[]
        for arm in study.ARMS:
            steps=["start","table"]
            if arm=="linked": steps.append("/operations/birch")
            steps.extend([COUNT if arm!="rows" else "/rows/birch","ANSWER: 2"])
            r,sent=simulate(job_for(arm),steps)
            self.assertIsNone(r["recovery"])
            self.assertEqual(r["initial"]["outcome"],"correct")
            self.assertEqual(bool(r["publication"]),arm=="native")
            prompts.append(sent[0])
            if arm=="inline": reference=sent[2]
            if arm=="native": self.assertEqual(sent[2],reference)
        self.assertEqual(prompts,[prompts[0]]*4)
        with self.assertRaises(EvidenceError):
            simulate(job_for("native"),["start","table"],missing=True)

    def test_recovery(self):
        j=job_for("native")
        for text in ("ANSWER: 2","ANSWER: 999","NO ANSWER","unusable"):
            r,sent=simulate(j,["start","table",text,COUNT,"ANSWER: 2"])
            self.assertEqual(r["recovery"],"continue")
            self.assertFalse(r["initial"]["progress"]["evidence"])
            self.assertTrue(r["followup"]["progress"]["intended"])
            self.assertEqual(r["followup"]["outcome"],"correct")
            self.assertEqual(r["followup"]["calls"],3)
            self.assertEqual(r["followup"]["turns"],5)
            self.assertEqual(sent[3]["messages"][-1]["content"],study.REMINDERS["continue"])
            self.assertNotIn("999",sent[3]["messages"][-1]["content"])
        for arm in ("rows","linked"):
            r,_=simulate(job_for(arm),["start","table","NO ANSWER"])
            self.assertIsNone(r["recovery"])
        r,_=simulate(job_for("inline"),["start","table","NO ANSWER","NO ANSWER"])
        self.assertEqual(r["followup"]["outcome"],"no-answer")

    def test_distractors(self):
        old="/dataset/"+pub.api.identity("dkan","cedar")[0]
        for arm in study.ARMS:
            r,sent=simulate(job_for(arm),["start",old,"NO ANSWER"])
            self.assertIsNone(r["recovery"])
            self.assertNotIn("calculations",sent[-1]["messages"][-1]["content"])
            self.assertFalse(r["publication"])

    def test_agnostic(self):
        wrong="/dataset/"+pub.api.identity("dkan","willow")[0]
        r,_=simulate(job_for("native"),["start",wrong,"NO ANSWER","NO ANSWER"])
        self.assertFalse(r["initial"]["progress"]["listed"])
        self.assertEqual(r["recovery"],"continue")
        r,_=simulate(job_for("inline",question="paid"),["start","table",COUNT,"ANSWER: 2"])
        self.assertFalse(r["initial"]["progress"]["evidence"])
        self.assertIsNone(r["recovery"])
        r,_=simulate(job_for("native"),["start","table","/rows/birch","NO ANSWER"])
        self.assertIsNone(r["recovery"])

    def test_format(self):
        j=job_for("native")
        for reply in ("NO ANSWER","ANSWER: 3"):
            r,_=simulate(j,["start","table",COUNT,reply])
            self.assertIsNone(r["recovery"])
        for reply,outcome in [("ANSWER: 2","correct"),("/rows/birch","provider-error")]:
            r,sent=simulate(j,["start","table",COUNT,"no line",reply])
            self.assertEqual(r["recovery"],"format")
            self.assertEqual(r["followup"]["outcome"],outcome)
            self.assertNotIn("tools",sent[-1])
            self.assertEqual(r["followup"]["calls"],r["initial"]["calls"])
            self.assertEqual(r["followup"]["events"],r["initial"]["events"])
            self.assertEqual(len(sent),5)

    def test_interrupt(self):
        for kind in ("timeout","offline"):
            r,_=simulate(job_for("native"),["start","table","NO ANSWER",COUNT,kind])
            self.assertEqual(r["followup"]["outcome"],"provider-error")
            self.assertEqual(r["followup"]["events"][-1]["delivered"],kind=="timeout")
            self.assertEqual(r["initial"]["outcome"],"no-answer")

    def test_no_reply(self):
        j=job_for("native")
        r,_=simulate(j,["start","table","NO ANSWER","offline"])
        for reason in ("tool-calls","output-tokens","data"):
            corrupt=deepcopy(r)
            corrupt["followup"].update(outcome="limit",reason=reason)
            with self.assertRaises(EvidenceError):
                study.validate(corrupt,j)

    def test_budget(self):
        start=["start"]+["table"]*6
        r,_=simulate(job_for("native"),start+["NO ANSWER",COUNT,"ANSWER: 2"])
        self.assertEqual(r["followup"]["events"][-1]["turn"],9)
        self.assertEqual(r["followup"]["calls"],8)
        r,_=simulate(job_for("native"),start+["table","NO ANSWER"])
        self.assertIsNone(r["recovery"])

    def test_audit(self):
        j=job_for("native")
        r,_=simulate(j,["start","table","NO ANSWER",COUNT,"ANSWER: 2"])
        for path,value in [(("initial","protocol"),"x"),(("followup","id"),"0"*32),
                           (("recovery",),"format"),(("followup",),None),(("publication",),[]),
                           (("publication",0,"digest"),"changed"),(("followup","events",2,"turn"),3),
                           (("followup","tokens"),0),(("followup","answer"),3)]:
            d=deepcopy(r)
            target=d
            for k in path[:-1]: target=target[k]
            target[path[-1]]=value
            with self.subTest(path=path),self.assertRaises(EvidenceError):
                study.validate(d,j)

    def test_schedule(self):
        batches=list(study.schedule())
        self.assertEqual(len(batches),168)
        self.assertEqual(len({study.base.filename(j) for batch in batches for j in batch}),672)
        for batch in batches:
            self.assertEqual({j["arm"] for j in batch},set(study.ARMS))
            self.assertEqual(len({(j["ledger"],j["site"]) for j in batch}),4)

    def test_counters(self):
        j=job_for("native")
        for terminal,edits in [("offline",dict(tokens=900)),("offline",dict(reason="malformed")),
                               ("NO ANSWER",dict(calls=8,refused=6))]:
            r,_=simulate(j,["start","table","NO ANSWER",terminal])
            r["followup"].update(edits)
            with self.assertRaises(EvidenceError):
                study.validate(r,j)

    def test_match(self):
        from tools import native_procurement_results as report
        records=[]
        template,_=simulate(job_for("rows"),["NO ANSWER"])
        for batch in study.schedule():
            for j in batch:
                r=deepcopy(template)
                r["initial"].update(job=j,id=f"{len(records):032x}",first_request=study.base.initial(j))
                records.append(r)
        records[0]["initial"].update(outcome="limit",declined=False,reason="output-tokens")
        records[3],_=simulate(records[3]["initial"]["job"],["start","table","NO ANSWER",COUNT.replace("birch","willow"),"ANSWER: 6"])
        self.assertEqual(records[3]["initial"]["job"]["arm"],"native")
        groups=report.match(records)
        self.assertEqual(len(report.common(groups)),167)
        docs=report.export(records)
        self.assertEqual(len(docs),6)
        self.assertIn("143 of 144",docs["index.html"])
        for field in ("id","answer","protocol","first_request"):
            self.assertNotIn('"'+field+'":',docs["trials.json"])
        for bad in (records[1:],records[16:],records+[records[1]]):
            with self.assertRaises(EvidenceError):
                report.match(bad)
        records[0]["initial"]["id"]=records[1]["initial"]["id"]
        with self.assertRaises(EvidenceError):
            report.match(records)

    def test_recovery_stats(self):
        from tools import native_procurement_results as report
        cases=[simulate(job_for("native"),["start","table",start,COUNT,end])[0]
               for start,end in (("NO ANSWER","ANSWER: 2"),("ANSWER: 2","ANSWER: 4"),("NO ANSWER","timeout"))]
        self.assertEqual(report.recover("test",cases,"continue")[2:10],[3,3,3,1,1,1,6,3])
        self.assertEqual(report.recover("test",cases,"format")[2:10],[0]*8)

    def test_reserved(self):
        j=job_for("native")
        fake_reply=openai_reply
        sizes=[]
        actual=study.solver._size
        def track(messages,definitions,system):
            n=actual(messages,definitions,system)
            if not definitions:
                sizes.append(n//3+4096)
            return n
        with patch.object(study.solver,"_size",side_effect=track), \
             patch(__name__+".openai_reply",side_effect=lambda *a,**kw:fake_reply(*a,usage=None,**kw)):
            r,sent=simulate(j,["start","table",COUNT,"no line","ANSWER: 2"])
        self.assertEqual([r["followup"]["estimated"]-r["initial"]["estimated"]],sizes)
        self.assertNotIn("tools",sent[-1])

    def test_limits(self):
        j=job_for("native")
        for steps in [[COUNT,"no line"],["NO ANSWER",COUNT]]:
            r,_=simulate(j,["start","table",*steps,"ANSWER: 2"])
            r["followup"].update(outcome="limit",reason="tokens",answer=None)
            with self.assertRaises(EvidenceError):
                study.validate(r,j)

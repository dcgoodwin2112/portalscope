"""Exercise the discovery boundary through the real solver without a live model."""
from copy import deepcopy
from itertools import groupby
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.redact import Redactor
from tools import run_procurement_discovery as study
from .provider_fake import openai_reply

api = study.api


def fake_adapter(site="dkan"):
    log = Obj(entries=[dict(purpose="home", status=200)])
    f = Obj(allow_private=True, portal_api_disallowed=False, limits=Obj(max_redirects=0),
            log=log, redactor=Redactor())
    handles = [api.identity(site,n)[0] for n in api.tables()]
    got = Obj(ok=True, value=Obj(handles=handles, truncated=False, skipped=0))
    return Obj(platform=site, base=study.ORIGINS[site], fetcher=f, enumerate=lambda: got,
               url=lambda *args: "fixed")


def fixture(arm="linked", **kw):
    return next(study.schedule())[0] | dict(arm=arm, **kw)


def simulate(job, replies=None):
    a = fake_adapter(job["site"])
    data = api.tables()[job["ledger"]]
    pages = [a.base+"/", "/dataset/"+api.identity(a.platform,job["ledger"])[0]]
    if job["arm"] == "linked":
        pages.append("/operations/"+job["ledger"])
    pages.append(("/rows/"+job["ledger"]) if job["arm"] == "rows" else
                 ("/calculate/"+job["ledger"]+"/awards_2025/count"))
    script = iter(replies or ([openai_reply(calls=[("a","read",dict(url=url))],stop="tool_calls")
                               for url in pages]+[openai_reply("ANSWER: "+str(study.expected(job)))]))
    sent = []

    def post(body, until):
        sent.append(json.loads(body))
        return Obj(sent=True, outcome="answered", body=json.dumps(dict(next(script),model=study.MODELS[job["model"]])).encode())
    a.fetcher.model_channel = lambda: Obj(post=post,holds_key=lambda _:False)
    with patch.object(study,"connect",return_value=a), patch.object(api,"metadata",return_value={}), \
         patch.object(api,"verified",return_value=data.records):
        return study.run(job), sent


class Discovery(unittest.TestCase):
    def test_prompts(self):
        initial = []
        for arm in study.ARMS:
            r,sent = simulate(fixture(arm))
            self.assertEqual(r["outcome"],"correct")
            self.assertTrue(r["progress"]["evidence"])
            self.assertEqual(r["progress"]["intended"],arm!="rows")
            self.assertEqual(r["progress"]["rows"],arm=="rows")
            initial.append(sent[0])
        self.assertEqual(initial,[initial[0]]*3)
        request = initial[0]
        self.assertEqual([t["function"]["name"] for t in request["tools"]], ["read"])
        self.assertIn("Birch", request["messages"][1]["content"])
        self.assertIn(study.ORIGINS["dkan"],request["messages"][1]["content"])
        for secret in ("awards_2025","transaction_id","table_id","/dataset/","/calculate/","/operations/","ANSWER: 2"):
            self.assertNotIn(secret,json.dumps(request))

    def test_schedule(self):
        jobs = [job for block in study.schedule() for job in block]
        self.assertEqual(len(set(map(study.filename,jobs))),504)
        self.assertEqual(len(jobs),504)
        for key, items in groupby(sorted(jobs,key=lambda j: tuple(j[k] for k in study.FIELDS[1:])),
                                  key=lambda j: tuple(j[k] for k in study.FIELDS[1:])):
            self.assertEqual([j["round"] for j in items],[1,2,3])
        for pos in range(4):
            for task in study.QUESTIONS:
                for model in study.MODELS:
                    blocks = [b for b in study.schedule() if b[0]["question"]==task and b[0]["model"]==model]
                    for idx in range(pos,12,4):
                        self.assertEqual({b[idx]["arm"] for b in blocks},set(study.ARMS))

    def test_capability(self):
        a = fake_adapter()
        b = api.Browser(a,"linked")
        pending = b.run("read",dict(url=a.base),None)
        path = "/dataset/"+api.identity("dkan","birch")[0]
        for url in (path,"/rows/birch","/operations/birch",a.base+"/dataset/other","https://other.example/",[],None):
            self.assertTrue(b.run("read",dict(url=url),None).refusal)
        self.assertTrue(b.run("read",dict(url=a.base+path),None).refusal)
        b.shown([b.ran(1,1,None,pending,None)])
        with patch.object(api,"metadata",return_value={}):
            item = b.run("read",dict(url=path),None)
            absolute = b.run("read",dict(url=a.base+path),None)
            self.assertTrue(absolute.event["absolute"])
            self.assertEqual(absolute.data,item.data)
            for invalid in ("https://other.example"+path,a.base+".example"+path,a.base+path+"?x",a.base+"/.."+path):
                self.assertTrue(b.run("read",dict(url=invalid),None).refusal)
        b.shown([b.ran(2,2,None,item,None)])
        self.assertTrue(b.run("read",dict(url="/calculate/birch/awards_2025/count"),None).refusal)
        self.assertTrue(b.run("read",dict(url="/rows/willow"),None).refusal)
        a.fetcher.portal_api_disallowed = True
        with self.assertRaises(EvidenceError):
            b.run("read",dict(url=a.base),None)

    def test_catalogue(self):
        a = fake_adapter()
        a.enumerate().value.handles.append("irrelevant")
        self.assertEqual(len(api.catalogue(a)),16)
        a.enumerate().value.handles.pop(0)
        with self.assertRaises(EvidenceError):
            api.catalogue(a)
        a = fake_adapter()
        a.enumerate().value.truncated = True
        with self.assertRaises(EvidenceError):
            api.catalogue(a)

    def test_metadata(self):
        for site in study.ORIGINS:
            a = fake_adapter(site)
            h, key, rid = api.identity(site,"birch")
            t = api.tables()["birch"]
            if site == "dkan":
                body = dict(identifier=key,title=t.title,description=t.description,accessLevel="public",
                            distribution=[dict(identifier=rid)])
                doc = body
                changes = dict(identifier="bad",title="wrong",description="bad",accessLevel="private",
                               distribution=[dict(identifier="wrong")])
            else:
                body = dict(id=key,title=t.title,notes=t.description,private=False,state="active",name=h,
                            resources=[dict(id=rid,datastore_active=True)])
                doc = dict(success=True,result=body)
                changes = dict(id="wrong",name="bad",private=True,state="deleted",resources=[dict(id=rid,datastore_active=False)])
            with patch.object(api,"read",return_value=doc):
                self.assertEqual(api.metadata(a,"birch",None)["title"],t.title)
                for k,v in changes.items():
                    with patch.dict(body,{k:v}),self.assertRaises(EvidenceError):
                        api.metadata(a,"birch",None)

    def test_proof(self):
        job = fixture()
        r,_ = simulate(job)
        same_turn = deepcopy(r["events"])
        same_turn[-1]["turn"]=same_turn[-2]["turn"]
        with self.assertRaises(EvidenceError):
            study.metrics(job,same_turn)
        for path,value in [(("job","site"),"ckan"),(("protocol",),"old"),(("first_request",),"other"),
                           (("progress","evidence"),False),(("answer",),23),(("requests",),1),
                           (("events",3,"delivered"),False),(("events",3,"turn"),3),
                           (("events",3,"receipt","result"),999),(("events",3,"receipt","selected"),[]),
                           (("events",1,"source"),"willow"),(("events",2,"kind"),"rows")]:
            copy = deepcopy(r)
            target = copy
            for k in path[:-1]:
                target = target[k]
            target[path[-1]]=value
            with self.subTest(path=path), self.assertRaises(EvidenceError):
                study.validate(copy,job)
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            path = root/study.filename(job)
            path.write_text(json.dumps(r))
            self.assertEqual(study.load(root,job),r)
            path.write_text('{"answer":123,'+json.dumps(r)[1:])
            with self.assertRaises(EvidenceError):
                study.load(root,job)

    def test_coincidence(self):
        r,_ = simulate(fixture(question="active"), [openai_reply("ANSWER: 5")])
        self.assertEqual(r["outcome"], "correct")
        self.assertFalse(r["progress"]["evidence"])
        r,_ = simulate(fixture(), [openai_reply("ANSWER: 2.000001")])
        self.assertEqual(r["outcome"], "wrong")
        r,_ = simulate(fixture(), [openai_reply("NO ANSWER")])
        self.assertTrue(r["declined"])
        self.assertFalse(r["progress"]["found"])
        r,_ = simulate(fixture())
        for job in (fixture(ledger="willow"),fixture(question="active")):
            progress = study.metrics(job,r["events"])
            self.assertTrue(progress["executed"])
            self.assertFalse(progress["intended"] or progress["evidence"])
        with self.assertRaises(EvidenceError):
            study.metrics(fixture("rows"),r["events"])

    def test_guard(self):
        j = fixture()
        r,_ = simulate(j)
        with patch.object(api,"choices",return_value=[]), self.assertRaises(EvidenceError):
            study.validate(r,j)
        r["events"][1]["turn"]=1
        with self.assertRaises(EvidenceError):
            study.validate(r,j)
        with TemporaryDirectory() as tmp, patch.object(study,"ROOT",Path(tmp).resolve()), \
             patch.object(study,"run",return_value=dict(outcome="provider-error",reason="auth")):
            with self.assertRaises(RuntimeError):
                study.resume(j)

    def test_order(self):
        a = fake_adapter()
        rows = api.tables()["willow"].records
        with patch.object(api.calc,"read",return_value=rows[::-1]):
            self.assertEqual(api.verified(a,"willow",None),rows)
        with patch.object(api.calc,"read",return_value=rows[1:]),self.assertRaises(EvidenceError):
            api.verified(a,"willow",None)
        _,sent = simulate(fixture())
        self.assertNotIn("selected",sent[-1]["messages"][-1]["content"])

    def test_interrupted(self):
        j = fixture()
        r,_ = simulate(j)
        for outcome,reason in (("limit","output-tokens"),("provider-error","malformed"),("limit","turns")):
            invalid = dict(r,turns=12,requests=12,answer=None,outcome=outcome,reason=reason)
            with self.assertRaises(EvidenceError):
                study.validate(invalid,j)
        # A sent request carrying tool output can fail before receiving a reply.
        interrupted = dict(r,turns=4,requests=5,answer=None,outcome="provider-error",reason="timeout")
        study.validate(interrupted,j)
        interrupted["requests"]=4
        interrupted["events"][-1]["delivered"]=False
        interrupted["progress"]=study.metrics(j,interrupted["events"])
        study.validate(interrupted,j)
        self.assertFalse(interrupted["progress"]["intended"])

    def test_identity(self):
        m = study.Observed(None,"expected",retries=0)
        for doc in (dict(model="other"),{}):
            with self.assertRaisesRegex(RuntimeError,"identity"):
                m._reply(doc)

    def test_export(self):
        from tools import procurement_discovery_results as report
        template,_ = simulate(fixture(),[openai_reply("NO ANSWER")])
        records = []
        for batch in study.schedule():
            for job in batch:
                r = dict(template,job=job,id=f"{len(records):032x}",first_request=study.initial(job))
                records.append(r)
        records[0].update(outcome="limit",reason="output-tokens",declined=False)
        j = records[1]["job"]
        records[1].update(outcome="correct",answer=study.expected(j),declined=False)
        groups = report.match(records)
        self.assertEqual(len(report.graded(groups)),167)
        self.assertFalse(report.supported(records[1]))
        docs = report.export(records)
        self.assertEqual(len(docs),6)
        self.assertIn("143 of 144 business",docs["index.html"])
        self.assertNotIn("each model chose",docs["index.html"])
        self.assertIn("timed out",docs["index.html"])
        self.assertIn("24",docs["index.html"])
        for raw in json.loads(docs["trials.json"]):
            self.assertFalse({"id","protocol","first_request","answer"} & set(raw))
        for invalid in (records[:-1], [dict(records[0],id=records[1]["id"])]+records[1:]):
            with self.assertRaises(EvidenceError):
                report.match(invalid)
        a = {k:dict(template,outcome="correct" if k=="linked" else "wrong") for k in study.ARMS}
        self.assertEqual(report.changes([a],"rows","linked")[2:4],[1,0])
        self.assertEqual(report.summary("",[a]),["",1,1,0,1,0,0,0,0])

    def test_turns(self):
        r,_ = simulate(fixture())
        r.update(turns=6,requests=6,refused=1,calls=5)
        r["events"][2]["turn"]=4
        r["events"][3]["turn"]=5
        study.validate(r,r["job"])
        # No link from a different dataset should authorize a calculation.
        r["events"][2]["source"]="willow"
        with self.assertRaises(EvidenceError):
            study.validate(r,r["job"])

    def test_final(self):
        j = fixture()
        r,_ = simulate(j,[openai_reply("NO ANSWER")])
        for invalid in (dict(r,calls=8,refused=8),dict(r,outcome="limit",reason="data",declined=False),
                        dict(r,outcome="limit",reason="output-tokens",declined=False,calls=1,refused=1)):
            with self.assertRaises(EvidenceError):
                study.validate(invalid,j)
        r,_ = simulate(j,[openai_reply("ANSWER: 2",stop="length")])
        self.assertEqual(r["reason"],"output-tokens")

    def test_breakdown(self):
        from tools import procurement_discovery_results as report
        r,_ = simulate(fixture("inline"))
        self.assertEqual(report.stage(r),"supported")
        r["outcome"]="no-answer"
        self.assertEqual(report.stage(r),"after calculation")
        r["progress"]["intended"]=False
        self.assertEqual(report.stage(r),"other calculation")
        r["progress"]["executed"]=False
        self.assertEqual(report.stage(r),"menu only")
        r["progress"]["listed"]=False
        self.assertEqual(report.stage(r),"metadata only")
        r["progress"]["rows"]=True
        self.assertEqual(report.stage(r),"after rows")
        r["outcome"]="limit"
        self.assertEqual(report.stage(r),"incomplete")

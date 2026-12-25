"""Live payment discovery through a scripted model channel. No network."""
from copy import deepcopy
import json
import tempfile
from types import SimpleNamespace as Obj
from threading import Event
import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.workspace import payment_live as live, payment_reader as reader
from opendata_agent_check.workspace.engine import Problem, Workspace, allowed_sites
from tools import payment_fixtures as pins, run_catalogue_payments as old
from .test_operation_discovery import fake_adapter
from .test_procurement_native import fixture
from .provider_fake import openai_reply


def config(**kw):
    return live.settings(**(live.DEFAULTS | dict(models=["gemma"],sites=["dkan"],ledgers=["birch"]) | kw))


def sample(j,*args):
    score = reader.grade('{"H1":3,"H2":4}',reader.KEYS["birch"])
    return dict(**j,stop=None,fault=None,refusals=[],first=score,final=score,catalogue=True,found=True,delivered=True,evidence=True,
                grouped=True,exposed=j["condition"].endswith("-late"),eligible=False,sent=False,tokens=60,
                estimated=0,retry_tokens=0,requests=4,calls=3,offered=True,selected=True,
                steps=[dict(turn=i,action=a,sent=True) for i,a in enumerate(("catalogue","menu","halves"),1)])


def adapter(site):
    a = fake_adapter(site)
    a.enumerate().value.handles = [reader.handle(site,t) for t in reader.tables().values()]
    return a


GOOD = '{"H1":3,"H2":4}'


def simulate(condition="titles-late",site="ckan",name="birch",ops=(reader.HALVES,),answers=("3 4",GOOD),drift=False):
    a = adapter(site)
    j = dict(model="gemma",site=site,ledger="birch",round=1,condition=condition)
    h = reader.handle(site,reader.tables()[name])
    urls = [a.base+"/","/dataset/"+h]+[f"/calculate/{name}/payments_2025/{op}" for op in ops]
    script = iter([openai_reply(calls=[("a","read",dict(url=u))],stop="tool_calls") for u in urls]
                  +[openai_reply(x) if isinstance(x,str) else x for x in answers])
    sent = []
    def post(body,until):
        sent.append(json.loads(body))
        reply = dict(next(script),model=reader.MODELS["gemma"])
        return Obj(sent=True,outcome="answered",body=json.dumps(reply).encode())
    a.fetcher.model_channel = lambda: Obj(post=post,holds_key=lambda _:False)
    records = pins.g.api.tables()[name].records
    with patch.object(reader,"connect",return_value=a), patch.object(reader,"metadata",side_effect=EvidenceError if drift else lambda *_:{}), \
         patch.object(reader,"rows",return_value=records):
        row = reader.trial(j,None,None)
        live.validate(row,j)
        return row,sent


class Reader(unittest.TestCase):
    def test_fixtures(self):
        self.assertEqual(reader.tables(),pins.fixtures())
        for site in reader.ORIGINS:
            a = adapter(site)
            for mode in ("links","titles","summaries"):
                data,links = reader.catalogue(a,mode)
                expected = old.catalogue(site,mode!="links")
                if mode=="titles":
                    for obj in expected["summaries_in_dataset_order"]:
                        obj.pop("description")
                self.assertEqual(data,expected)
                self.assertEqual(list(links),data["datasets"])
            a.enumerate().value.handles.pop()
            with self.assertRaises(EvidenceError):
                reader.catalogue(a,"links")
        for name,t in (pins.g.api.tables() | pins.g.data.tables()).items():
            if reader.suitable(name):
                for op in (reader.HALVES,reader.DISTINCT):
                    expected = pins.g.pay.calculate(reader.kind(name),t.records,op)["result"]
                    self.assertEqual(reader.calculate(name,t.records,"payments_2025",op),expected)

    def test_binding(self):
        for site in reader.ORIGINS:
            name = "birch"
            a,docs = fixture(site,name)
            t = reader.tables()[name]
            if site=="dkan":
                doc = docs[0]
                doc.update(title=t["title"],description=t["description"])
            else:
                doc = docs[0]["result"] = dict(resources=[docs[0]["result"]])
                doc.update(title=t["title"],notes=t["description"],id=t["pins"][site]["dataset"],
                           name=reader.handle(site,t),private=False,state="active")
            def read(ds):
                with patch.object(reader,"read",side_effect=ds):
                    return reader.metadata(a,name,1)
            self.assertEqual(read(docs)["title"],t["title"])
            for key in ("title","identifier" if site=="dkan" else "id"):
                with patch.dict(doc,{key:"drift"}),self.assertRaises(EvidenceError):
                    read(docs)
            changed = deepcopy(docs)
            if site=="dkan":
                changed[1] = {}
            else:
                changed[0]["result"]["resources"][0]["description"] = "drift"
            with self.assertRaises(EvidenceError):
                read(changed)

    def test_wire(self):
        for site in reader.ORIGINS:
            initial = []
            for arm in live.labels(config()):
                r,sent = simulate(arm,site)
                initial.append(sent[0])
                self.assertEqual((r["found"],r["delivered"],r["exposed"]),(True,True,arm.endswith("-late")))
                self.assertFalse(r["first"]["correct"])
                self.assertTrue(r["sent"] and r["final"]["correct"])
                self.assertNotIn(reader.NOTE,str(sent[:3]))
                self.assertEqual(str(sent[3]).count(reader.NOTE),int(arm.endswith("-late")))
                self.assertFalse(sent[-1].get("tools"))
                self.assertNotIn("3 4",str(sent[-1]))
                self.assertIn(reader.RETRY,str(sent[-1]))
            self.assertEqual(initial,[initial[0]]*8)
        r,sent = simulate(name="willow",ops=(reader.DISTINCT,reader.HALVES,reader.HALVES))
        self.assertFalse(r["found"] or r["delivered"] or r["evidence"])
        self.assertTrue(r["exposed"])
        self.assertNotIn(reader.NOTE,str(sent[3]))
        self.assertEqual(str(sent[-1]).count(reader.NOTE),1)
        r,sent = simulate(ops=("count",),answers=("3 4",))
        self.assertFalse(r["eligible"] or r["exposed"])
        r,sent = simulate(answers=(GOOD,))
        self.assertFalse(r["eligible"])
        r,sent = simulate(answers=("3 4",openai_reply(calls=[("b","read",dict(url="/"))],stop="tool_calls")))
        self.assertEqual(r["final"]["reason"],"malformed")
        self.assertEqual(len(sent),5)

    def test_drift(self):
        r,sent = simulate(drift=True)
        self.assertEqual((len(sent),r["requests"],r["tokens"]),(2,2,36))
        self.assertEqual(r["final"]["reason"],"portal")
        self.assertTrue(r["catalogue"] and r["final"]["incomplete"] and not r["found"])

    def test_identity(self):
        a = adapter("ckan")
        body = json.dumps(dict(openai_reply(GOOD),model="unexpected")).encode()
        a.fetcher.model_channel = lambda: Obj(holds_key=lambda _:False,
                                              post=lambda *args:Obj(sent=True,outcome="answered",body=body))
        job = next(live.batches(config(sites=["ckan"])))[0]
        with patch.object(reader,"connect",return_value=a):
            r = reader.trial(job,None,None)
        live.validate(r,job)
        self.assertEqual((r["requests"],r["final"]["reason"]),(1,"model-identity"))
        self.assertNotIn("unexpected",str(r))

    def test_refuse(self):
        with patch.object(reader,"adapter") as conn,self.assertRaises(EvidenceError):
            reader.trial({"model":"qwen","site":"dkan"},None,None)
        conn.assert_not_called()
        a = adapter("ckan")
        t = reader.Reader(a,dict(condition="titles",ledger="birch"),None,0)
        page = t.run("read",dict(url=a.base),0)
        for u in (next(iter(page.links)),a.base+"/guess","https://example.invalid/"):
            self.assertTrue(t.run("read",dict(url=u),0).refusal)
        a.fetcher.limits.max_redirects = 1
        with patch.object(reader,"connect",return_value=a),self.assertRaises(EvidenceError):
            reader.adapter("ckan",0,None,None)


class OperationPath(unittest.TestCase):
    def test_concise(self):
        for site in reader.ORIGINS:
            a = adapter(site)
            compact,links = reader.catalogue(a,"concise")
            full,_ = reader.catalogue(a,"summaries")
            self.assertEqual(compact["datasets"],full["datasets"])
            self.assertLess(len(json.dumps(compact)),len(json.dumps(full)))
            for item,(_,name) in zip(compact["summaries_in_dataset_order"],links.values(),strict=True):
                self.assertEqual(item,dict(title=reader.tables()[name]["title"],description=reader.CONCISE[reader.kind(name)]))
                self.assertLess(len(item["description"]),len(reader.tables()[name]["description"]))
                self.assertNotRegex(item["description"],r"H[12]|/|[0-9]")
            r,sent = simulate("concise",site,answers=(GOOD,))
            self.assertTrue(r["offered"] and r["selected"] and r["delivered"])
            self.assertIn(reader.CONCISE["payments"],str(sent[1]))
            self.assertEqual([v["action"] for v in r["steps"]],["catalogue","menu","halves"])
            self.assertEqual(sent[2]["messages"][-1],simulate("titles",site,answers=(GOOD,))[1][2]["messages"][-1])

    def test_selection(self):
        r,_ = simulate(ops=(reader.DISTINCT,reader.HALVES),answers=(GOOD,))
        self.assertEqual([s["action"] for s in r["steps"]],["catalogue","menu","distinct","halves"])
        self.assertTrue(r["selected"])
        self.assertEqual(live.payment_path.summarize([r])["firstChoice"],{"distinct":1})
        other,_ = simulate(name="willow",answers=(GOOD,))
        self.assertFalse(other["offered"] or other["selected"] or other["delivered"])
        self.assertTrue(other["grouped"] and other["exposed"])
        self.assertEqual(other["steps"][-1]["action"],"other-halves")
        scalar,_ = simulate(ops=("count",),answers=(GOOD,))
        self.assertTrue(scalar["offered"] and not scalar["selected"])
        self.assertEqual(live.payment_path.summarize([other,scalar])["gaps"],dict(noDataset=1,unselected=1))
        with patch.object(reader,"menu",return_value={}) as build:
            missing,_ = simulate(answers=(GOOD,))
            build.assert_called_once()
        self.assertTrue(missing["found"] and not missing["offered"] and not missing["selected"])
        self.assertEqual(missing["steps"][-1]["action"],"refused")
        self.assertEqual(live.payment_path.summarize([missing])["gaps"],dict(unavailable=1))

    def test_missing_other_link(self):
        menu = reader.menu
        def partial(name):
            groups = menu(name)
            for g in groups.values():
                g["links"] = [path for path in g["links"] if not path.endswith(reader.HALVES)]
            return groups
        with patch.object(reader,"menu",side_effect=partial):
            r,_ = simulate(name="willow",ops=(reader.DISTINCT,),answers=(GOOD,))
        self.assertEqual([x["action"] for x in r["steps"]],["catalogue","other-dataset","distinct"])
        self.assertFalse(r["offered"] or r["selected"])

    def test_boundaries(self):
        a = adapter("ckan")
        j = dict(model="gemma",site="ckan",ledger="birch",round=1,condition="concise-late")
        h = "/dataset/"+reader.handle("ckan",reader.tables()["birch"])
        target = "/calculate/birch/payments_2025/"+reader.HALVES
        def run(script,*,failed=False):
            sequence = iter(script)
            def post(body,until):
                item = next(sequence)
                if isinstance(item,bool):
                    return Obj(sent=item,outcome="deadline",detail="timeout")
                reply = openai_reply(calls=[(str(i),"read",dict(url=url)) for i,url in enumerate(item)],stop="tool_calls") if item else openai_reply(GOOD)
                return Obj(sent=True,outcome="answered",body=json.dumps(dict(reply,model=reader.MODELS["gemma"])).encode())
            a.fetcher.model_channel = lambda: Obj(post=post,holds_key=lambda _:False)
            records = pins.g.api.tables()["birch"].records
            with patch.object(reader,"connect",return_value=a),patch.object(reader,"metadata",side_effect=lambda *_:{}), \
                 patch.object(reader,"rows",side_effect=EvidenceError if failed else None,return_value=records):
                r = reader.trial(j,None,None)
                live.validate(r,j)
                return r
        for written in (True,False):
            r = run([[a.base],[h],written])
            self.assertEqual((r["found"],r["offered"],r["selected"]),(written,written,False))
            r = run([[a.base],[h],[target],written])
            self.assertEqual((r["selected"],r["delivered"],r["exposed"]),(True,written,written))
        r = run([[a.base],[h],[target]],failed=True)
        self.assertTrue(r["selected"] and not r["delivered"])
        self.assertEqual(live.payment_path.summarize([r])["gaps"],dict(unsent=1))
        r = run([[a.base],[h],["/rows/birch",target]],failed=True)
        self.assertTrue(r["selected"] and not r["delivered"])
        self.assertEqual(live.payment_path.summarize([r])["gaps"],dict(notDispatched=1))
        r = run([[a.base],[h],["invalid"]*6+[target]])
        self.assertTrue(r["selected"] and not r["delivered"])
        self.assertEqual(r["final"]["reason"],"tool-calls")
        r = run([[a.base],[h,target],[]])
        self.assertTrue(r["offered"] and not r["selected"])
        self.assertEqual(r["steps"][-1],dict(turn=2,action="refused",sent=False))
        r = run([[a.base],[h],["/rows/birch"],[]])
        self.assertTrue(r["evidence"] and not r["selected"])
        r = run([[a.base],[h],[a.base+target,target],[]])
        self.assertEqual([s["action"] for s in r["steps"]][-2:],["halves","halves"])
        self.assertEqual(live.payment_path.summarize([r])["selected"],1)

    def test_versions(self):
        s = config(catalogues=["links"],timings=["original"])
        j = next(live.batches(s))[0]
        row = sample(j)
        def load(settings,r):
            live.restore(dict(settings=settings,state="finished",view=live.snapshot(settings,[r],[])))
        old = {k:v for k,v in row.items() if k not in live.TRACKING | {"stop","fault","refusals"}}
        v1 = s|dict(version=live.LEGACY)
        load(v1,old)
        # V1 has no path from which to recover impossible counters.
        for change in (dict(calls=9),dict(requests=12),
                       dict(delivered=False,grouped=False,calls=2,requests=3)):
            with self.assertRaises(Problem):
                load(v1,old|change)
        with self.assertRaises(Problem):
            live.restore(dict(settings=v1|dict(catalogues=["concise"]),state="interrupted",view=None))
        self.assertIsNone(live.results(v1,[old])["conditions"]["links"]["operations"])
        for bad,r in [(s,old),(v1,row),(s|dict(version="future"),row),
                      (v1|dict(catalogues=["concise"]),old|dict(condition="concise"))]:
            with self.assertRaises(Problem):
                load(bad,r)
        bad = deepcopy(row)
        bad.update(delivered=False,grouped=False,evidence=False,requests=3)
        bad["steps"][-1]["sent"] = False
        with self.assertRaises(Problem):
            load(s,bad)
        v = dict(incomplete=True,reason="output-tokens",correct=False,compliant=None,shape=None,facts=None)
        with self.assertRaises(Problem):
            load(s,bad|dict(first=v,final=v))
        for reason in ("portal","data","tool-calls","turns"):
            v = dict(incomplete=True,reason=reason,correct=False,compliant=None,shape=None,facts=None)
            bad.update(steps=row["steps"][:2],calls=2,first=v,final=v)
            with self.assertRaises(Problem):
                load(s,bad)
        for change in (dict(offered=1),dict(selected=0),dict(offered=False),dict(selected=False),
                       dict(steps=[]),dict(steps=row["steps"]*2)):
            with self.assertRaises(Problem):
                load(s,row|change)
        for change in (dict(turn=2),dict(action="other-halves"),dict(action="private"),dict(sent=1),
                       dict(sent=False),dict(raw="untrusted")):
            bad = deepcopy(row)
            bad["steps"][-1].update(change)
            with self.assertRaises(Problem):
                load(s,bad)


class Runs(unittest.TestCase):
    def test_matrix(self):
        s = config(models=["gemma","oss"],sites=["ckan","dkan"],ledgers=list(live.payments.LEDGERS),rounds=4,workers=4)
        rows = [sample(j) for b in live.batches(s) for j in b]
        self.assertEqual(len(rows),512)
        self.assertEqual(len(live.planned(s)),512)
        self.assertTrue(all(len(b)==4 and len({j["model"] for j in b})==1 for b in live.batches(s)))
        rows[0]["final"] = dict(shape=None,facts=None,correct=False,incomplete=True,compliant=None,reason="timeout")
        data = live.results(s,rows,matched=True)
        self.assertEqual((data["comparable"],len(data["trials"])),(63,504))
        self.assertEqual(data["catalogues"]["concise"]["starts"],126)
        self.assertEqual(data["catalogues"]["titles"]["operations"]["selected"],126)
        self.assertEqual(live.results(s,rows,"oss","ckan","birch")["catalogues"]["links"]["starts"],8)
        self.assertEqual(len(live.results(s,rows[:-1],matched=True)["trials"]),496)
        self.assertEqual(len(live.results(s,rows,"oss","ckan","birch")["trials"]),32)
        self.assertEqual(live.paired(rows,rows[:-1]),dict(count=510,gained=0,lost=0))
        rows[1]["evidence"] = False
        metrics = live.results(s,rows)["conditions"]
        self.assertEqual(metrics[rows[0]["condition"]]["failures"],{"timeout":1})
        self.assertEqual(metrics[rows[1]["condition"]]["unsupported"],1)
        for kw in (dict(models=["qwen"]),dict(ledgers=[]),dict(rounds=True),dict(workers=5),dict(sites=["ckan"]*2)):
            with self.assertRaises(Problem):
                config(**kw)

    def test_delivery_pairs(self):
        s = config(catalogues=["links","titles","summaries"])
        rows = [sample(j) for b in live.batches(s) for j in b]
        rows[0].update(first=reader.grade("3 4",reader.KEYS["birch"]),sent=True,eligible=True,requests=5)
        rows[1].update(delivered=False)
        rows[5].update(final=dict(incomplete=True,reason="timeout",correct=False,shape=None,compliant=None,facts=None))
        pairs = live.results(s,rows)["deliveryPairs"]
        self.assertEqual(pairs,dict(count=1,original=dict(first=0,retries=1,final=1),
                                    late=dict(first=1,retries=0,final=1)))
        self.assertEqual(live.results(s,rows,matched=True)["deliveryPairs"]["count"],0)
        self.assertEqual(live.results(s,rows[:3])["deliveryPairs"]["count"],0)
        self.assertEqual(live.results(s,rows[:1]+rows[4:])["deliveryPairs"]["count"],0)
        self.assertEqual(live.results(s,rows[:1]+[dict(rows[3],round=1,delivered=False)])["deliveryPairs"]["count"],0)

    def test_restore(self):
        s = config()
        rows = [sample(j) for b in live.batches(s) for j in b]
        def record(group):
            return dict(settings=s,state="finished",view=live.snapshot(s,group,[]))
        live.restore(record(rows))
        with self.assertRaises(Problem):
            live.restore(dict(state="interrupted",settings=s|dict(baseline="https://example.invalid"),view=None))
        bad = record(rows)
        bad["view"]["digest"] = "x"
        for r in (record(rows[1:]),record(rows[:-1]),record(rows+rows[:1]),bad,
                  *(record([rows[0]|v]+rows[1:]) for v in (dict(exposed=True),dict(calls=9),dict(requests=0),
                      dict(grouped=False),dict(requests=12),dict(delivered=False,grouped=False,calls=2,requests=3),
                      dict(text="secret"),dict(ledger="alder")))):
            with self.assertRaises(Problem):
                live.restore(r)

    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as root:
            w = Workspace(root,allowed_sites([reader.ORIGINS["dkan"]+"=127.0.0.1"],0),models=[reader.MODELS["gemma"]])
            self.addCleanup(w.close)
            opts = dict(models=["gemma"],sites=["dkan"])
            for kw in ({},{"consent":1},{"consent":True,"sites":["ckan"]},{"consent":True,"models":["oss"]}):
                with self.assertRaises(Problem):
                    live.start(w,"b"*32,**(opts|kw))
            entered,release = Event(),Event()
            def pause(*args):
                entered.set()
                release.wait(5)
            with patch.object(reader,"admit",side_effect=pause),patch.object(reader,"trial") as run:
                key = live.start(w,"c"*32,consent=True,**opts)["id"]
                self.assertTrue(entered.wait(3))
                w.stop(key)
                release.set()
                w.worker.join(5)
                self.assertEqual(w.lookup(key)["state"],"stopped")
                run.assert_not_called()
            with patch.object(reader,"admit",side_effect=ValueError("private")),patch.object(reader,"trial") as run:
                key = live.start(w,"d"*32,consent=True,**opts)["id"]
                w.worker.join(5)
                self.assertEqual(w.lookup(key)["state"],"failed")
                self.assertNotIn("private",str(w.lookup(key)))
                run.assert_not_called()

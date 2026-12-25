"""Synthetic inspection source and publisher placement tests. No network or admin clients."""
import json
import random
import unittest
from copy import deepcopy
from types import SimpleNamespace as Obj
from unittest.mock import patch

from opendata_agent_check.workspace import inspections as files
from tools import fed_sample, continuation_ledgers, publisher_profiles as admin
from .test_payment_live import EvidenceError, Problem, live, reader, adapter, config, openai_reply


def records(year):
    rng = random.Random(f"{fed_sample.SEED} facility-inspections-{year}")
    return fed_sample.inspections(rng,int(year))[0]


def simulate(mode,site="ckan",*,year="2024",op=reader.HALVES,early=False):
    visit = mode in files.PROFILES
    source = year if visit else "ash"
    a = adapter(site)
    published = ({n:files.fields(n,mode) for n in files.handles().values()} if visit else
                 {n:reader.profile_fields(n,"reference") for n in reader.tables(True)})
    handles = files.handles() if visit else {reader.handle(site,t):n for n,t in reader.tables(True).items()}
    a.enumerate().value.handles = list(handles)
    h, = [h for h,n in handles.items() if n==source]
    scope = files.SCOPE if visit else "payments_2025"
    url = f"/rows/{source}" if op=="rows" else f"/calculate/{source}/{scope}/{op}"
    script = [a.base+"/","/dataset/"+h,url]
    if early:
        script.insert(1,None)
    key = files.KEYS[source] if visit else reader.KEYS[source]
    requests = []
    def post(body,until):
        requests.append(json.loads(body))
        n = len(requests)-1
        if n==len(script):
            reply = openai_reply(json.dumps(key))
        elif script[n] is None:
            reply = openai_reply("NO ANSWER")
        else:
            reply = openai_reply(calls=[(str(n),"read",dict(url=script[n]))],stop="tool_calls")
        return Obj(sent=True,outcome="answered",body=json.dumps(reply|dict(model=reader.MODELS["oss"])).encode())
    a.fetcher.model_channel = lambda:Obj(post=post,holds_key=lambda _:False)
    j = dict(ledger=source,model="oss",site=site,condition=mode+"-combined-late",round=1)
    def metadata(a,name,*args):
        return published[name].copy()
    with patch.object(reader,"adapter",return_value=a), patch.object(reader,"metadata",side_effect=metadata), \
         patch.object(files,"metadata",side_effect=metadata),patch.object(files,"rows",return_value=records(year)), \
         patch.object(reader,"rows",return_value=continuation_ledgers.tables()["ash"].records):
        before = deepcopy(published)
        row = reader.trial(j,None,None,published)
        live.validate(row,j)
        assert published==before
    return row,requests


class Placement(unittest.TestCase):
    def test_inspections(self):
        for site in ("dkan","ckan"):
            for year,key in files.KEYS.items():
                data = records(year)
                self.assertEqual(files.calculate(year,data,reader.HALVES),key)
                self.assertEqual(files.calculate(year,data,"count"),sum(key.values()))
                self.assertEqual(files.calculate(year,data,"sum"),sum(r["violations"] for r in data if r["result"]=="Fail"))
                for mode in files.PROFILES:
                    r,wire = simulate(mode,site,year=year)
                    self.assertTrue(r["delivered"] and r["first"]["correct"] and r["selected"])
                    self.assertIn("Fail",str(wire[0]))
                    self.assertNotIn("payments",str(wire))
                    self.assertEqual("by date and result" in str(wire[1]),mode=="descriptive")
                r,wire = simulate("inspections",site,year=year,op="rows")
                self.assertTrue(r["evidence"] and not r["selected"])
                self.assertNotIn("inspection_id",str(wire[-1]))
                self.assertEqual(str(wire[-1]).count(year+"-"),len(data))
        self.assertEqual(len(files.handles()),19)
        self.assertEqual(files.menu("doe-strategic-plan"),{})

    def test_pages(self):
        for site in reader.ORIGINS:
            a = adapter(site)
            for year in files.KEYS:
                _,rid,_ = files.identity(site,year)
                source = records(year)
                pages = []
                for n in range(0,len(source),100):
                    rows = source[n:n+100]
                    q = dict(offset=n,limit=100)
                    if site=="dkan":
                        q.update(count=True,resources=[dict(id=rid,alias="t")],properties=files.COLUMNS)
                        page = dict(query=q,results=[r|dict(violations=str(r["violations"])) for r in rows],
                                    schema={rid:{}},count=len(source))
                    else:
                        q.update(resource_id=rid,total=len(source),total_was_estimated=False,include_total=True,
                                 records=[r|dict(_id=i) for i,r in enumerate(rows,1)])
                        page = dict(success=True,result=q)
                    pages.append(page)
                def load():
                    with patch.object(files,"read",side_effect=pages):
                        return files.rows(a,year,1)
                self.assertEqual(load(),source)
                with patch.dict(q,offset=0),self.assertRaises(EvidenceError):
                    load()
                last = page["results"] if site=="dkan" else q["records"]
                with patch.dict(last[-1],result="drift"),self.assertRaises(EvidenceError):
                    load()
                last.pop()
                with self.assertRaises(EvidenceError):
                    load()

    def test_placement(self):
        self.assertEqual(len(reader.REFERENCE),len(reader.NEUTRAL))
        for site in reader.ORIGINS:
            opening = None
            for mode in reader.PLACEMENTS:
                r,requests = simulate(mode,site)
                self.assertTrue(r["evidence"] and r["delivered"] and r["first"]["correct"])
                self.assertEqual(requests[0],opening or requests[0])
                opening = requests[0]
                self.assertEqual(str(requests[1]).count(reader.REFERENCE),8 if mode in ("listing","twice") else 0)
                self.assertEqual(str(requests[1]).count(reader.NEUTRAL),8 if mode=="length" else 0)
                self.assertEqual(str(requests[2]["messages"][-1]).count(reader.REFERENCE),int(mode in ("detail","beside","twice")))
                v = live.placement(mode,[r])
                self.assertEqual(v,dict(catalogue=int(mode in ("listing","twice")),neutral=int(mode=="length"),
                                         dataset=int(mode in ("detail","twice")),operation=int(mode=="beside")))
                r,_ = simulate(mode,site,early=True)
                self.assertTrue(r["stop"]["sent"] and live.readiness.observe(r)["assisted"])
                self.assertEqual(live.placement(mode,[r]),v|dict(operation=0,dataset=0))
        r,_ = simulate("silent")
        for mode in ("detail","beside"):
            forged = r|dict(condition=mode+"-combined-late")
            with self.assertRaises(EvidenceError):
                live.validate(forged,forged)

    def test_invalid(self):
        for mode,ledger in (("beside","2024"),("descriptive","ash"),("titles","2025"),("inspections","birch")):
            with self.assertRaises(Problem):
                config(catalogues=[mode],ledgers=[ledger],timings=["combined"])
        for mode,ledger in (("silent","ash"),("descriptive","2025")):
            s = config(catalogues=[mode],ledgers=[ledger],timings=["combined"])
            with self.assertRaises(Problem):
                live.restore(dict(state="interrupted",settings=s|dict(version=live.PUBLISHER_VERSION),view=None))
            r,_ = simulate(mode)
            with self.assertRaises(EvidenceError):
                live.validate(r,r,live.PUBLISHER_VERSION)
        r,_ = simulate("descriptive",op="rows")
        r["steps"][1]["action"]="dataset"
        with self.assertRaises(EvidenceError):
            live.validate(r|dict(offered=False),r)
        r,_ = simulate("inspections",op="count")
        for action in ("count","other-rows","sum"):
            f = deepcopy(r)
            f["steps"][1]["action"]="other-dataset"
            f["steps"][2]["action"]=action
            with self.assertRaises(EvidenceError):
                live.validate(f|dict(offered=False,found=False),f)
        r["steps"][2]["action"]="distinct"
        with self.assertRaises(EvidenceError):
            live.validate(r,r)
        for op in ("rows",reader.DISTINCT):
            r,_ = simulate("beside",op=op)
            target = op=="rows"
            r["steps"][1].update(action="dataset" if target else "other-dataset",placement="none")
            with self.assertRaises(EvidenceError):
                live.validate(r|dict(offered=False,found=target),r)
        r,_ = simulate("inspections")
        a,_ = simulate("detail")
        b,_ = simulate("beside")
        self.assertEqual(live.paired([a],[b])["readiness"]["starts"],1)
        self.assertEqual(live.paired([r],[b])["readiness"]["starts"],0)
        self.assertEqual(live.paired([a],[a|dict(condition="published-combined-late")])["readiness"]["starts"],0)

    def test_pins(self):
        for site in reader.ORIGINS:
            items = list(admin.fixtures(site,"descriptive",False))
            undo = list(admin.fixtures(site,"descriptive",True))
            self.assertEqual(len(items),3)
            for (h,ds,rid,old,new,url,owner,only),rev in zip(items,undo,strict=True):
                self.assertTrue(only and old["title"]!=new["title"] and old["description"]==new["description"])
                self.assertEqual(rev,(h,ds,rid,new,old,url,owner,True))
                year=h[-4:]
                a=adapter(site)
                if site=="dkan":
                    res=dict(identifier=rid,data=dict(format="CSV",downloadURL=url))
                    doc=dict(identifier=h,accessLevel="public",distribution=[res],**new)
                    obj=doc
                else:
                    res=dict(id=rid,package_id=ds,format="CSV",state="active",datastore_active=True,url=url)
                    obj=dict(id=ds,name=h,private=False,state="active",resources=[res],title=new["title"],notes=new["description"])
                    doc=dict(success=True,result=obj)
                with patch.object(files,"read",return_value=doc):
                    self.assertEqual(files.metadata(a,year,1,"descriptive"),new)
                    with self.assertRaises(EvidenceError):
                        files.metadata(a,year,1,"inspections")
                    with patch.dict(res,identifier="drift",id="drift"),self.assertRaises(EvidenceError):
                        files.metadata(a,year,1,"descriptive")
        with patch.object(admin,"exclusive"),patch.object(admin,"administer") as apply,patch.object(reader,"admit") as check:
            with self.assertRaises(RuntimeError),admin.temporary("descriptive"):
                raise RuntimeError
            self.assertEqual([c.args[-1] for c in check.call_args_list],["inspections"]*2+["descriptive"]*2+["inspections"]*2)
            self.assertEqual([c.kwargs for c in apply.call_args_list[-2:]],[dict(restore=True)]*2)

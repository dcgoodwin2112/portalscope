"""Verified procurement menus and signed results with no live portal or model."""
from copy import deepcopy
import json
import secrets
import unittest
from unittest.mock import patch

from opendata_agent_check import compare
from opendata_agent_check.workspace import procurement as p
from opendata_agent_check.workspace.engine import Problem
from tools import procurement as raw, procurement_views as views, procurement_rounds as rounds
from tools import run_verified_procurement as paired
from . import test_workspace_agents as agents
from .provider_fake import openai_reply

TARGETS = dict(rows=("physical_rows","count"), awards=("awards_2025","count"),
               active=("active_year_end","count"), amendments=("amendments_2025","sum"),
               value=("active_year_end","sum"), payments=("payments_2025","count"), paid=("payments_2025","sum"))


class Verified(unittest.TestCase):
    def test_all_scopes(self):
        tables = views.tables() | views.tables(True) | views.annual_tables()
        tables.update(views.transfer_tables())
        self.assertEqual({k:p.source_hash(t.records[::-1]) for k,t in tables.items()}, p.SOURCES)
        for site, pins in p.TABLES.items():
            self.assertEqual(len(pins),16)
            self.assertEqual({name for name,_ in pins.values()},set(tables))
            for rid, (name,dataset) in pins.items():
                prompt = dict(template="hand", grading=dict(mode="supplied",rule="number"),
                              fields=dict(dataset_id=dataset, table_id=rid))
                self.assertTrue(p.eligible(p.ORIGINS[site]+"/",site,prompt))
                self.assertFalse(p.eligible(p.ORIGINS[site]+"/sub/",site,prompt))
                self.assertFalse(p.eligible(p.ORIGINS[site]+"/",site,dict(prompt,grading={"mode":"manual"})))
                prompt["fields"]["dataset_id"] = "wrong"
                self.assertFalse(p.eligible(p.ORIGINS[site]+"/",site,prompt))
        for ledger in raw.CASES:
            case = ledger+"-round-1"
            for label in rounds.order(case):
                key = label.split("-")[1]
                name = rounds.resource(case,label)
                kind = name.partition("-")[2] or "raw"
                receipt = p.calculate(kind, tables[name].records[::-1], *TARGETS[key])
                self.assertEqual(receipt["result"], raw.EXPECTED[ledger][list(raw.QUESTIONS).index(key)])
                if key=="amendments" and kind!="contracts":
                    self.assertEqual(receipt["selected"], (["P11","P12","P14","P17","P19"] if ledger=="maple"
                                                           else ["T07","T09","T11","T17"]))
        self.assertFalse(p.allowed("contracts","amendments_2025","count"))
        self.assertFalse(p.allowed("annual","payments_2025","sum"))
        self.assertFalse(p.allowed("raw","physical_rows","sum"))

    def test_page(self):
        table = views.annual_tables()["maple-annual"]
        for site in p.TABLES:
            rid = next(k for k,(v,_) in p.TABLES[site].items() if v=="maple-annual")
            columns = list(table.notes)
            if site=="dkan":
                data = dict(query=dict(limit=100,offset=0,properties=columns,count=True,resources=[dict(id=rid,alias="t")]),
                            schema={rid:dict(fields=columns)}, count=5,
                            results=[dict(r,signed_change=str(r["signed_change"])) for r in table.records])
                query,rows = data["query"],data["results"]
                bad = dict(conditions=["x"],offset=1,limit=99,count=1,resources=[],properties=columns[:-1])
            else:
                data = dict(success=True,result=dict(limit=100,offset=0,resource_id=rid,include_total=True,
                            total_was_estimated=False,total=5,fields=[dict(id=k) for k in ["_id",*columns]],
                            records=[dict(r,_id=n) for n,r in enumerate(table.records)]))
                query,rows = data["result"],data["result"]["records"]
                bad = dict(filters={"x":1},offset=False,limit=90,include_total=1,total=True,records_truncated=True,
                           total_was_estimated=True,resource_id="other")
            self.assertEqual(p.validate_page(site,rid,data),table.records)
            for k,v in bad.items():
                with patch.dict(query,{k:v}), self.assertRaises(p.EvidenceError):
                    p.validate_page(site,rid,data)
            for value in (True,0,0.0,"001","-1300.0",None):
                with patch.dict(rows[0],signed_change=value), self.assertRaises(p.EvidenceError):
                    p.validate_page(site,rid,data)
            rows.pop()
            with self.assertRaises(p.EvidenceError):
                p.validate_page(site,rid,data)

    def workspace(self):
        a = agents.LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        self.enterContext(patch.dict(p.ORIGINS,ckan=a.url))
        a.data = a.data[:1]
        resource = a.data[0]["resources"][0]
        a.data[0]["resources"] = [resource]
        t = views.annual_tables()["maple-annual"]
        rid = next(k for k,(v,_) in p.TABLES["ckan"].items() if v=="maple-annual")
        resource.update(id=rid,table=dict(fields=list(t.notes),rows=t.records))
        a.generate("ckan")
        self.enterContext(patch.dict(p.TABLES["ckan"],{rid:("maple-annual",a.q["fields"]["dataset_id"])}))
        file = raw.grading_file("maple",rid)
        file["questions"] = [dict(file["questions"][3],column="currency")]
        draft = a.api.actions["stageGrading"](nonce=secrets.token_hex(16), source=a.settings["source"],file=json.dumps(file))
        hand = draft["rows"][0]["question"]["id"]
        source = a.api.actions["saveQuestion"](id=draft["id"],nonce=secrets.token_hex(16),selected=[hand])["id"]
        self.assertEqual(a.api.read(source)["run"]["procurementIds"],[hand])
        fake = a.provider()
        a.settings.update(source=source, selected=[hand], aggregates=True,conditions=["fetch-guided"])
        return a, fake

    def test_run(self):
        a,fake = self.workspace()
        with self.assertRaises(Problem):
            a.trial(selected=[a.q["id"],*a.settings["selected"]])
        with self.assertRaises(Problem):
            a.trial(trace=True)
        args = {"scope":"amendments_2025","operation":"sum"}
        fake.script[:] = [openai_reply(calls=[("x",p.NAME,dict(args,url="http://other"))],stop="tool_calls"),
                          openai_reply(calls=[("y",p.NAME,args)],stop="tool_calls"),openai_reply("ANSWER: -950")]
        row = a.trial()
        tasks = row["view"]["tasks"]
        self.assertEqual(tasks["aggregate_tools"],p.VERSION)
        self.assertEqual(tasks["trials"][0]["outcome"],"correct")
        invalid, valid = row["view"]["journeys"][0]["calls"]
        self.assertEqual((invalid["state"],invalid["requests"]),("refused",[]))
        self.assertTrue(valid["shown"] and valid["verified"] and valid["answerAgrees"])
        self.assertEqual(valid["calculation"]["result"],-950)
        self.assertEqual(len(valid["requests"]),1)
        self.assertNotIn(b"-950",fake.requests[0][2])
        from opendata_agent_check.workspace import reports
        lines = reports.model_summary(row,row,dict(models=["A","B"],conditions=[],coverage=[]))
        self.assertIn("optional PortalScope counts",str(lines))
        self.assertIn("Results delivered in 1 of 1",str(lines))
        self.assertNotIn("-950",str(lines))
        self.assertNotIn("http://other",json.dumps(row))
        doc = json.loads((a.root / row["id"] / "results.json").read_bytes())
        for bad in [{"aggregate_questions":[]},{"aggregate_tools":"grants-v1"},{"aggregate_questions":["bad"]}]:
            copy = deepcopy(doc)
            copy["tasks"].update(bad)
            with self.assertRaises(compare.CompareError):
                compare.parse(json.dumps(copy).encode())
        doc["tasks"]["questions"][0].update(answer_format=p.shown.LINE,prompt_version=p.shown.version(p.shown.LINE))
        doc["tasks"]["trials"][0]["answer_quality"] = dict(facts=True,format=True)
        with self.assertRaises(compare.CompareError):
            compare.parse(json.dumps(doc).encode())
        a.w.close()
        a.open()
        self.assertEqual(a.api.read(row["id"])["run"]["state"],"finished")

        a.w.close()
        path = a.root / (row["id"] + ".json")
        saved = json.loads(path.read_text())
        from opendata_agent_check.workspace import experiments
        for what in ("requests","sentence","table"):
            copy = deepcopy(saved)
            if what=="requests":
                copy["requests"] = []
            elif what=="sentence":
                copy["view"]["questions"][0]["sentence"] = "Changed"
            else:
                copy["view"]["questions"][0]["fields"]["table"] = "Changed"
            experiments.restore(a.w,copy)
            self.assertEqual(copy["state"],"failed")
        saved["view"]["journeys"][0]["calls"][-1]["calculation"]["result"] = 0
        path.write_text(json.dumps(saved))
        a.open()
        self.assertEqual(a.api.read(row["id"])["run"]["state"],"failed")
        a.api.remove(row["id"])
        self.assertFalse((a.root/row["id"]).exists())

    def test_exact(self):
        from opendata_agent_check.workspace.journey import Journey
        j = Journey(None,None,None)
        c = dict(calculation=dict(result=27900), shown=True, clipped=False)
        j.row = dict(calls=[c])
        j.answer("27900.01")
        self.assertFalse(c["answerAgrees"])
        j.answer("27,900.00")
        self.assertTrue(c["answerAgrees"])
        del c["answerAgrees"]
        c["shown"] = False
        j.answer("27900")
        self.assertNotIn("answerAgrees", c)

    def test_refusal(self):
        from types import SimpleNamespace
        from opendata_agent_check.tasks.questions import Refused
        rid, (_,dataset) = next((k,v) for k,v in p.TABLES["ckan"].items() if v[0]=="cedar")
        adapter = SimpleNamespace(platform="ckan",base=p.ORIGINS["ckan"],
                                  fetcher=SimpleNamespace(allow_private=True,portal_api_disallowed=False))
        fetch = SimpleNamespace(refused=Refused())
        fields = dict(table_id=rid,dataset_id=dataset)
        with patch.object(p,"read",return_value=raw.rows("cedar")) as read:
            tool = p.Tools(adapter,fetch,fields,None)
            fetch.refused.add(raw.CASES["cedar"])
            self.assertTrue(tool.run(p.NAME,dict(scope="awards_2025",operation="count"),None).stop)
            with self.assertRaises(Problem):
                p.Tools(adapter,fetch,fields,None)
            self.assertEqual(read.call_count,1)

    def test_audit(self):
        from tools import verified_procurement_results as results
        tables = views.tables() | views.tables(True) | views.annual_tables()
        for name,table in tables.items():
            ledger,_,kind = name.partition("-")
            kind = kind or "raw"
            for scope in p.SCOPES[kind]:
                for operation in ("count","sum"):
                    if p.allowed(kind,scope,operation):
                        self.assertEqual(p.calculate(kind,table.records,scope,operation),
                                         results.oracle(ledger,kind,scope,operation))
        a,fake = self.workspace()
        args = dict(scope="amendments_2025",operation="sum")
        fake.script[:] = [openai_reply(calls=[("r",p.NAME,args)],stop="tool_calls"),openai_reply("ANSWER: -950")]
        row = a.trial()
        trial, = row["view"]["tasks"]["trials"]
        path, = row["view"]["journeys"]
        meta = dict(site="ckan",ledger="maple",question="amendments",representation="annual",round=1)
        results.audit(meta,trial,path,row)
        self.assertTrue(meta["calculations"][0]["intended"])
        c = path["calls"][0]
        for change in [dict(requests=[]), dict(shown=False), dict(answerAgrees=False), dict(verified=False),
                       dict(calculation=dict(c["calculation"],selected=["only"])),
                       dict(calculation=dict(c["calculation"],result=950))]:
            with patch.dict(c,change), self.assertRaises((ValueError,p.EvidenceError)):
                results.audit(meta,trial,path,row)

    def test_pairs(self):
        from .test_procurement_annual import matrix
        from tools import verified_procurement_results as results
        data = [dict(x,arm=arm, run=f'{int(x["run"],16)+i*100:016x}', calculations=[],
                     first_choice=False, requested=0, estimated=False, tokens=0, calls=0)
                for i,arm in enumerate(results.ARMS) for x in matrix()]
        data[1]["outcome"] = "wrong"
        data[2]["outcome"] = "other"
        data[339]["outcome"] = "no-answer"
        pairs,controls = results.match(data[::-1])
        self.assertEqual(results.counts(pairs),(310,310,311,1,1))
        self.assertEqual(len(controls),24)
        self.assertEqual(results.stability(pairs),dict(improved=1,declined=1,tied=101,incomplete=1))
        html = results.index(data)
        self.assertEqual(html.count("<a href="),24)
        self.assertIn("Gemma 4 E2B · Contract snapshot",html)
        self.assertIn("CKAN · 3",html)
        self.assertIn("DKAN · 3",html)
        for bad in (data[:-1],data+[data[0]],[dict(data[0],round=99)]+data[1:]):
            with self.assertRaises(p.EvidenceError):
                results.match(bad)

    def test_fresh_page(self):
        from types import SimpleNamespace
        from opendata_agent_check.redact import Redactor
        from opendata_agent_check.tasks.questions import Refused
        rid,(name,dataset) = next(iter(p.TABLES["ckan"].items()))
        adapter = SimpleNamespace(platform="ckan",base=p.ORIGINS["ckan"],
                                  fetcher=SimpleNamespace(allow_private=True,portal_api_disallowed=False,
                                                          redactor=Redactor()))
        fields = dict(table_id=rid,dataset_id=dataset)
        args = dict(scope="amendments_2025",operation="sum")
        fetch = SimpleNamespace(refused=Refused())
        with patch.object(p,"read",side_effect=[raw.rows(name),p.EvidenceError(),p.EvidenceError(reason="auth-required")]) as read:
            with self.assertRaises(Problem):
                p.Tools(adapter,fetch,dict(fields,dataset_id="wrong"),None)
            self.assertFalse(read.called)
            tools = p.Tools(adapter,fetch,fields,None)
            for bad in (dict(args,table_id="other"),dict(args,scope=["x"]),dict(args,operation="eval"),
                        dict(args,sql="select"),{},dict(args,scope="physical_rows")):
                self.assertTrue(tools.run(p.NAME,bad,None).refusal)
            self.assertEqual(read.call_count,1)
            self.assertTrue(tools.run(p.NAME,args,12).error)
            self.assertTrue(tools.run(p.NAME,args,12).stop)
            self.assertTrue(tools.run(p.NAME,args,12).stop)
            self.assertEqual(read.call_count,3)
            self.assertEqual(read.call_args.args,(adapter,rid,12,"task-fetch"))
        adapter.fetcher.allow_private = False
        with self.assertRaises(Problem):
            p.Tools(adapter,SimpleNamespace(refused=Refused()),fields,None)

    def test_digests(self):
        record = dict(view=dict(journeys=[dict(calls=[])]),requests=[])
        digest = paired.study.evidence_digest(record)
        record["requests"].append(dict(seq=1))
        self.assertNotEqual(digest,paired.study.evidence_digest(record))
        record["requests"].clear()
        record["view"]["journeys"][0]["calls"].append(dict(calculation=dict(result=123)))
        self.assertNotEqual(digest,paired.study.evidence_digest(record))

    def test_misses(self):
        from tools import verified_procurement_results as results
        other = dict(scope="awards_2025",operation="sum",agrees=True,intended=False,shown=True)
        hit = dict(scope="active_year_end",operation="sum",agrees=False,intended=True,shown=True)
        def trial(outcome,calls):
            return dict(question="value",verified=dict(outcome=outcome,calculations=calls,requested=len(calls)))
        group = [trial("wrong",[other,other]),trial("no-answer",[hit]),trial("no-answer",[]),
                 trial("other",[]),trial("correct",[hit])]
        self.assertEqual(results.choices(group),[("Active contract value","awards 2025","sum",1)])
        missed = results.misses(group)
        self.assertEqual(sum(missed.values()),3)
        self.assertEqual(missed["Answer matched a different operation or scope"],1)
        self.assertEqual(missed["Intended result delivered, final answer missed"],1)
        self.assertEqual(missed["No calculation requested"],1)

    def test_schedule(self):
        pairs = list(paired.schedule())
        self.assertEqual(len(set(pairs)),24)
        self.assertEqual(len(pairs),24)
        self.assertEqual(sum(r==paired.ROOTS[0] for _,_,r in pairs[::2]),6)
        for left,right in zip(pairs[::2],pairs[1::2],strict=True):
            self.assertEqual(left[:2],right[:2])
            self.assertNotEqual(left[-1],right[-1])

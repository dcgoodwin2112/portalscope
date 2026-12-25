"""Checks for grouped payment controls, offline grading and replay."""
import unittest
import json
from copy import deepcopy
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import run_grouped_payments as study, grouped_sources as src
from .test_procurement_native import simulate
from .test_operation_discovery import fake_adapter
from tools import grouped_ledgers as ledgers, seed_procurement as seed, run_payment_discovery as pay


class Fixtures(unittest.TestCase):
    def test_ledgers(self):
        folder, tables=seed.collection("grouped")
        self.assertEqual(folder,"portalscope-grouped-payments-v1")
        self.assertEqual(len(tables),4)
        for name,values in (("alder",(6,2,4)),("linden",(1,5,3))):
            ids,counts=ledgers.sql(ledgers.rows(name))
            self.assertEqual((counts["halves"]["H1"],counts["halves"]["H2"],counts["distinct"]),values)
            for source in (name,name+"-payments"):
                for key,op in pay.OPS.items():
                    got=pay.calculate(pay.api.kind(source),tables[source].records,op)
                    self.assertEqual(got["result"],counts[key])
                    self.assertEqual(got["selected"],ids)

    def test_samples(self):
        for site in ("dkan","ckan"):
            with self.assertRaises(EvidenceError):
                ledgers.check_samples(site,[])
            with patch.object(ledgers,"choose",side_effect=[(),(),(),("other",)]),self.assertRaises(EvidenceError):
                ledgers.check_samples(site,["original"])
            with patch.object(ledgers,"choose",return_value=()),self.assertRaises(EvidenceError):
                ledgers.check_samples(site,[str(i) for i in range(497)])
            with self.assertRaises(EvidenceError):
                seed.available(lambda *args:"taken",views="grouped")


def job(**overrides):
    return next(study.schedule())[0] | dict(ledger="birch",variant="extended",question="halves") | overrides


def scripted(j,steps,run=study.run):
    site,key=j["site"],j["ledger"]
    catalog={src.api.identity(site,k)[0]:k for k in src.api.tables()}
    catalog.update({ledgers.handle(site,k):k for k in ledgers.SLUGS})
    handle=next(h for h,k in catalog.items() if k==key)
    seq=["/dataset/"+handle if s=="table" else s for s in steps]
    def meta(a,n,t):
        table=(ledgers.tables() if n in ledgers.SLUGS else src.api.tables())[n]
        return dict(title=table.title,description=table.description)
    def runner(_):
        with patch.object(src.api,"metadata",side_effect=meta):
            return run(j)
    with patch.object(src,"catalogue",return_value=dict(sorted(catalog.items()))),patch.object(src,"metadata",side_effect=meta), \
         patch.object(src,"verified",side_effect=lambda a,k,t:ledgers.tables()[k].records):
        return simulate(j if key in src.api.tables() else j | dict(ledger="birch"),seq,runner=runner)


HALF="/calculate/birch/payments_2025/count_by_half_year"
GOOD='{"H1":3,"H2":4}'


class Grouped(unittest.TestCase):
    def test_grades(self):
        for text,valid,facts in [(GOOD,True,True),('{"H2":3,"H1":4}',True,False),
                ("H2:4 H1:3",False,True),("ANSWER: 4 3",False,False),
                ("ANSWER: "+GOOD,False,True),(" ```json\n"+GOOD+"\n```",False,True),
                ('{"H1":3,"H2":3,"H2":4}',False,None),("NO ANSWER",False,None),
                ("3 4.0",False,None),("3 4 extra",False,None),("",False,None),
                ('{"H1":true,"H2":4}',False,None),("x"*4001,False,None)]:
            g=study.assess(text,study.expected(job()))
            self.assertIs(g["compliant"],valid)
            self.assertIs(g["facts"],facts)

    def test_recovery(self):
        for answer in ("H1=3,H2=4","H1=4,H2=3","invalid private prose",""):
            r,sent=scripted(job(),["start","table",HALF,answer,GOOD])
            self.assertEqual(len(sent),5)
            self.assertIn("tools",sent[-2])
            self.assertNotIn("tools",sent[-1])
            self.assertEqual(sent[-1]["messages"],sent[-2]["messages"]+[dict(role="user",content=study.PROMPT)])
            self.assertNotIn("private prose",str(r)+str(sent))
            self.assertEqual(r["initial"]["outcome"],"no-answer")
            self.assertEqual(r["followup"]["outcome"],"correct")
            self.assertEqual(r["initial"]["events"],r["followup"]["events"])
            self.assertEqual(r["recovery"],"format")
            self.assertEqual(len(r["grades"]),2)
            self.assertLess(r["charges"][-1][0],r["charges"][-2][0])

    def test_eligibility(self):
        for steps in [[HALF,GOOD],[HALF,'{"H1":4,"H2":3}'],[HALF,"NO ANSWER"],
                      [HALF,"x"*4001],[HALF,"\u0085"],[HALF,"\x0b"],[HALF,"\u2028"],["unusable"],["/rows/birch","invalid"],
                      ["/calculate/birch/payments_2025/count","invalid"]]:
            r,_=scripted(job(),["start","table",*steps])
            self.assertIsNone(r["followup"])
        r,_=scripted(job(),["start","table",HALF,"invalid","still invalid"])
        self.assertEqual(r["followup"]["outcome"],"no-answer")
        self.assertEqual(len(r["grades"]),2)
        r,_=scripted(job(),["start","table",HALF,"3 4",'{"H1":4,"H2":3}'])
        self.assertEqual([g["facts"] for g in r["grades"]],[True,False])
        self.assertEqual(r["followup"]["outcome"],"wrong")

    def test_blocked(self):
        for step in ("offline","timeout",HALF):
            r,sent=scripted(job(),["start","table",HALF,"invalid",step])
            self.assertEqual(r["followup"]["outcome"],"provider-error")
            self.assertEqual(r["followup"]["requests"],4 if step=="offline" else 5)
            self.assertEqual(r["followup"]["calls"],3)
            self.assertEqual(len(r["grades"]),1)
            self.assertNotIn("tools",sent[-1])

    def test_sources(self):
        for name in ledgers.SLUGS:
            for site in ("dkan","ckan"):
                j=job(ledger=name.partition("-")[0],site=site)
                steps=["start","/dataset/"+ledgers.handle(site,name),
                       f"/calculate/{name}/payments_2025/count_by_half_year",json.dumps(study.expected(j))]
                r,s=scripted(j,steps)
                self.assertTrue(r["initial"]["progress"]["intended"])
                self.assertEqual(r["initial"]["outcome"],"correct")
                self.assertEqual(r["publication"],[])
                self.assertNotIn("count_by_half_year",str(s[:2]))
                r2,s2=scripted(j|dict(variant="existing"),steps)
                self.assertEqual(s[0],s2[0])
                self.assertEqual(r2["initial"]["refused"],1)
                self.assertFalse(r2["initial"]["progress"]["evidence"])
                self.assertNotIn("count_by_half_year",str(s2[2]))
                scalar=j|dict(question="distinct")
                r,_=scripted(scalar,steps[:2]+[steps[2].replace("count_by_half_year","count_distinct_contracts"),
                                              "ANSWER: "+str(study.expected(scalar))])
                self.assertEqual(r["initial"]["outcome"],"correct")
                self.assertEqual(r["grades"],[])

    def test_wrong_ledger(self):
        j=job()
        r,_=scripted(j,["start","/dataset/"+ledgers.handle(j["site"],"alder"),
                        "/calculate/alder/payments_2025/count_by_half_year","invalid",GOOD])
        self.assertEqual(r["recovery"],"format")
        self.assertFalse(r["followup"]["progress"]["evidence"])

    def test_per_turn(self):
        # Rounding permits a one-token shift in the running total. It
        # must not let the next identical page cost more than its ceiling.
        j=job(site="ckan")
        r,_=scripted(j,["start","table","table","table",HALF,GOOD])
        r["charges"][3][0]-=1
        with self.assertRaises(EvidenceError):
            study.validate(r,j)

    def test_tamper(self):
        r,_=scripted(job(),["start","table",HALF,"3 4",GOOD])
        for change in (lambda d:d["grades"][0].update(facts=False),
                       lambda d:d["grades"][0].update(counts={"H1":True,"H2":4}),
                       lambda d:d["grades"][1].update(shape="labeled",compliant=False),
                       lambda d:d["charges"][-1].__setitem__(0,d["charges"][-2][0]+1),
                       lambda d:d.update(recovery=None),lambda d:d.update(reminder=None),
                       lambda d:d["initial"]["job"].update(variant="existing"),
                       lambda d:d["followup"].update(calls=4,refused=1)):
            bad=deepcopy(r)
            change(bad)
            with self.assertRaises(EvidenceError):
                study.validate(bad,job())

    def test_schedule(self):
        batches=list(study.schedule())
        self.assertEqual(len(batches),64)
        self.assertEqual(len({study.study.filename(j) for b in batches for j in b}),256)
        for b in batches:
            self.assertEqual(sorted(j["variant"] for j in b),["existing"]*2+["extended"]*2)

    def test_oracle(self):
        name="alder"
        rows=ledgers.rows(name)
        with self.assertRaises(EvidenceError):
            src.calculate(name,rows[:-5],pay.Payments.EXTRA[1])
        with self.assertRaises(EvidenceError):
            src.Operations.verify(job(variant="existing"),name,pay.Payments.EXTRA[0])

    def test_binding(self):
        key="alder-payments"
        table=ledgers.tables()[key]
        for site in ("dkan","ckan"):
            adapter=fake_adapter(site)
            ds,rid=src.PINS[site][key]
            if site=="dkan":
                res=dict(identifier=rid,data=dict(format="CSV",downloadURL=adapter.base+
                         "/sites/default/files/"+ledgers.COLLECTION+"/"+table.slug+".csv"))
                doc=dict(identifier=ds,accessLevel="public",distribution=[res],title=table.title,description=table.description)
                field="identifier"
            else:
                res=dict(id=rid,state="active",format="CSV",datastore_active=True,package_id=ds,
                         url=adapter.base+"/datastore/dump/"+rid)
                doc=dict(success=True,result=dict(id=ds,name=table.slug,state="active",private=False,
                         resources=[res],title=table.title,notes=table.description))
                field="package_id"
            with patch.object(src,"read",return_value=doc):
                self.assertEqual(src.metadata(adapter,key,None)["title"],table.title)
                res[field]="changed"
                with self.assertRaises(EvidenceError):
                    src.metadata(adapter,key,None)
            with patch.object(ledgers,"check_samples"),self.assertRaises(EvidenceError):
                src.catalogue(adapter)
            adapter.enumerate().value.handles.extend(ledgers.handle(site,n) for n in ledgers.SLUGS)
            with patch.object(ledgers,"check_samples"):
                self.assertEqual(len(src.catalogue(adapter)),20)
            with patch.object(src,"read",return_value={}),patch.object(src.source,"validate_table",return_value=[]),self.assertRaises(EvidenceError):
                src.verified(adapter,key,None)

    def test_exhausted(self):
        from .provider_fake import openai_reply
        def expensive(*args,**kwargs):
            if args and args[0]=="invalid":
                kwargs["usage"]=(100000,10)
            return openai_reply(*args,**kwargs)
        with patch("tests.test_procurement_native.openai_reply",side_effect=expensive):
            r,sent=scripted(job(),["start","table",HALF,"invalid"])
        self.assertIsNone(r["recovery"])
        self.assertEqual(len(sent),4)
        self.assertFalse(study.eligible(r["initial"]|dict(tokens=100,milliseconds=360000),r["grades"][0]))

    def test_row_drift(self):
        key="linden-payments"
        t=ledgers.tables()[key]
        for site in ("ckan","dkan"):
            a=fake_adapter(site)
            rid=src.PINS[site][key][1]
            cols=list(t.notes)
            if site=="ckan":
                records=[dict(_id=i,**row) for i,row in enumerate(t.records)]
                page=dict(resource_id=rid,records=records,fields=[{"id":k} for k in ["_id"]+cols],
                          total=len(records),total_was_estimated=False,include_total=True,offset=0,limit=100)
                doc=dict(success=True,result=page)
                flag="records_truncated"
            else:
                records=[{k:str(v) for k,v in row.items()} for row in t.records]
                page=dict(resources=[dict(id=rid,alias="t")],properties=cols,count=True,offset=0,limit=100)
                doc=dict(query=page,schema={rid:dict(fields=cols)},results=records,count=len(records))
                flag="conditions"
            with patch.object(src,"read",return_value=doc):
                self.assertEqual(src.verified(a,key,None),t.records)
                page[flag]=True
                with self.assertRaises(EvidenceError):
                    src.verified(a,key,None)
                page.pop(flag)
                records[0]["contract_id"]="different"
                with self.assertRaises(EvidenceError):
                    src.verified(a,key,None)

    def test_cost(self):
        j=job()
        from .provider_fake import openai_reply
        with patch("tests.test_procurement_native.openai_reply",
                   side_effect=lambda *a,**kw:openai_reply(*a,usage=None,**kw)):
            r,_=scripted(j,["start","table",HALF,"bad",GOOD])
        for charge in r["charges"][-2:]:
            charge[0]+=10000
            charge[3]+=10000
        r["initial"]["estimated"]+=10000
        r["followup"]["estimated"]+=20000
        with self.assertRaises(EvidenceError):
            study.validate(r,j)


class Reports(unittest.TestCase):
    def test_export(self):
        from tools import grouped_payment_results as report
        records=[]
        for batch in study.schedule():
            for j in batch:
                r,_=scripted(j,['{"H1":921138,"H2":921139}'])
                records.append(r)
        docs=report.export(records)
        self.assertEqual(len(docs),6)
        self.assertEqual(len(json.loads(docs["trials.json"])),256)
        self.assertEqual(docs["gemma-dkan.html"].count('class="path"'),64)
        for needle in ("921138","921139",'"answer":','"id":','"counts":','"protocol":','"charges":','"receipt":'):
            self.assertNotIn(needle,"".join(docs.values()))
        for bad in (records[:-16],records+[records[0]]):
            with self.assertRaises(EvidenceError):
                report.match(bad)
        r=records[0]["initial"]
        r["id"]=records[1]["initial"]["id"]
        r["protocol"]=study.base.digest([study.protocol(),r["job"],r["id"]])
        with self.assertRaises(EvidenceError):
            report.match(records)

    def test_scores(self):
        from tools import grouped_payment_results as report
        a,b,c,d=[scripted(job(),["start","table",HALF,*steps])[0] for steps in
                 [["3 4",GOOD],["invalid",GOOD],["3 4",'{"H1":4,"H2":3}'],["3 4","offline"]]]
        rs=[a,b,c,d]
        self.assertEqual(report.scores(rs,report.first),[3,0,0])
        self.assertEqual(report.scores(rs,report.last),[2,3,2])
        self.assertEqual(report.recovery("test",rs)[:9],["test",4,3,3,3,2,1,1,0])
        self.assertEqual(report.coverage("test",rs,report.last),["test",4,4,2,1,0,3,2,2,1])
        self.assertEqual(report.common([dict(existing=a,extended=d)]),[])

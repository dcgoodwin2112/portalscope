"""Real solver, fake portals and scripted local model replies."""
from copy import deepcopy
from unittest.mock import patch
import unittest

from opendata_agent_check.aggregates import EvidenceError
from tools import run_procurement_receipts as study, run_payment_discovery as pay
from .test_procurement_native import simulate

SUM = "/calculate/birch/amendments_2025/sum"


def job(variant, question="amendments"):
    return next(study.schedule())[0] | dict(variant=variant,question=question)


class Receipts(unittest.TestCase):
    def test_slots(self):
        batches = list(study.schedule())
        self.assertEqual(len(batches),96)
        self.assertEqual(len({study.filename(j) for b in batches for j in b}),384)
        for batch in batches:
            self.assertEqual({j["variant"] for j in batch},set(study.ARMS))
        for i in range(4):
            jobs = [j for b in batches[i::4] for j in b]
            self.assertEqual(len({tuple(j[k] for k in ("site","ledger","model","question","variant"))
                                  for j in jobs}),96)

    def test_variants(self):
        requests = []
        for v in study.ARMS:
            j=job(v)
            record,sent=simulate(j,["start","table","NO ANSWER",SUM,"ANSWER: 1185"],runner=study.run)
            requests.append(sent[:3])
            self.assertEqual(record["initial"]["outcome"],"no-answer")
            self.assertEqual(record["followup"]["outcome"],"correct")
            self.assertEqual(record["recovery"],v.split("-")[1])
            self.assertEqual(sent[3]["messages"][-1]["content"],study.PROMPTS[record["recovery"]])
            self.assertEqual("Signed net change" in str(sent[4]),v.startswith("net"))
            self.assertEqual("birch/USD/amendments_2025/net" in str(sent[4]),v.startswith("net"))
            self.assertNotIn("1185",str(sent[:4]))
            self.assertEqual(len(record["presented"]),1)
            self.assertEqual(len(record["publication"]),1)
            for key in ("presented","publication","reminder","recovery"):
                with self.assertRaises(EvidenceError):
                    study.validate(record | {key:None}, j)
        self.assertTrue(all(req==requests[0] for req in requests))

    def test_boundary(self):
        j=job("net-generic","paid")
        r,sent=simulate(j,["start","table","/calculate/birch/payments_2025/sum","unusable"],runner=study.run)
        self.assertNotIn("Signed net change",str(sent))
        self.assertIsNone(r["recovery"])
        r,sent=simulate(j,["start","table","ANSWER: 4150",SUM,"unusable"],runner=study.run)
        self.assertIn("Signed net change",str(sent))
        self.assertEqual(r["initial"]["outcome"],"correct")
        self.assertEqual(r["followup"]["outcome"],"no-answer")
        self.assertEqual(len(sent),5)
        with self.assertRaises(EvidenceError):
            study.validate(r,j | dict(variant="plain-generic"))
        with self.assertRaises(EvidenceError):
            simulate(j,["start","table"],missing=True,runner=study.run)

    def test_replay(self):
        j=job("net-targeted")
        r,_=simulate(j,["start","table","unusable",SUM,"ANSWER: 1185"],runner=study.run)
        for row in (r["initial"],r["followup"]):
            row.update(calls=row["calls"]+1,refused=1)
        study.validate(r,j)
        f=r["followup"]
        f.update(requests=6,turns=6)
        r["charges"].insert(3,[r["charges"][3][0],1,0,0])
        r["charges"][4][0]+=1
        with self.assertRaises(EvidenceError):
            study.validate(r,j)

    def test_budget(self):
        j=job("net-targeted")
        r,_=simulate(j,["start","table","unusable",SUM,"ANSWER: 1185"],runner=study.run)
        for key,value in (("tokens",99999),("estimated",100001)):
            bad=deepcopy(r)
            bad["initial"][key]=value
            bad["followup"][key]=value+10
            with self.assertRaises(EvidenceError):
                study.validate(bad,j)
        for step,reason in (("unusable","tokens"),("unusable","model-requests"),("offline","malformed")):
            bad,_=simulate(j,[step],runner=study.run)
            bad["initial"].update(outcome="provider-error" if reason=="malformed" else "limit",reason=reason)
            with self.assertRaises(EvidenceError):
                study.validate(bad,j)



    def test_reservations(self):
        j=job("net-generic")
        r,_=simulate(j,["start","table","NO ANSWER","timeout"],runner=study.run)
        for n in (0,1,2):
            bad=deepcopy(r)
            if n==0:
                bad["charges"][-1][0]=bad["charges"][-1][3]=bad["followup"]["estimated"]=95000
            elif n==1:
                bad["initial"]["milliseconds"]=bad["followup"]["milliseconds"]=360001
            else:
                bad["charges"][0][0]+=1
            with self.assertRaises(EvidenceError):
                study.validate(bad,j)

    def test_meter(self):
        j=job("net-targeted")
        r,_=simulate(j,["start","table","NO ANSWER","offline"],runner=study.run)
        f=r["followup"]
        f.update(outcome="limit",reason="time")
        study.validate(r,j)
        bad=deepcopy(r)
        bad["charges"].pop()
        with self.assertRaises(EvidenceError):
            study.validate(bad,j)
        f["requests"]+=1
        r["charges"][-1][1]=1
        with self.assertRaises(EvidenceError):
            study.validate(r,j)
        r,_=simulate(j,["start","table","NO ANSWER",SUM,"ANSWER: 1185"],runner=study.run)
        for index,value in ((0,10**9),(2,10**12)):
            bad=deepcopy(r)
            if index==2:
                bad["followup"]["tokens"]+=value-bad["charges"][-1][2]
            bad["charges"][-1][index]=value
            with self.assertRaises(EvidenceError):
                study.validate(bad,j)


class Payments(unittest.TestCase):
    def test_schedule(self):
        jobs=[j for b in pay.schedule() for j in b]
        self.assertEqual(len(set(map(study.filename,jobs))),128)
        self.assertEqual(len(jobs),128)
        for source in study.api.tables():
            active=source in study.pub.NAMES and study.api.kind(source) in ("raw","payments")
            self.assertEqual(len(pay.links(source)),2 if active else 0)
            for _,_,scope,op in pay.links(source).values():
                receipt=pay.calculate(study.api.kind(source),study.api.tables()[source].records,op)
                self.assertEqual(receipt,pay.Payments.oracle(source.split("-")[0],(scope,op)))

    def test_calendar(self):
        def row(tx,date,cid="C1",currency="USD"):
            return dict(transaction_id=tx,payment_date=date,contract_id=cid,currency=currency)
        rows=[row("a","2025-06-30"),row("a","2025-06-30"),row("b","2025-07-01"),
              row("c","2025-01-01","C2"),row("d","2025-12-31"),row("e","2024-12-31","C3"),
              row("f","2026-01-01","C4"),row("g","2025-02-01","C5","CAD")]
        def counts(rows):
            return pay.calculate("payments",rows,pay.OPS["halves"])["result"]
        self.assertEqual(counts(rows),dict(H1=2,H2=2))
        self.assertEqual(counts(rows[:2]),dict(H1=1,H2=0))
        self.assertEqual(pay.calculate("payments",rows,pay.OPS["distinct"])["result"],2)
        for field in rows[0]:
            with self.assertRaises(EvidenceError):
                counts([rows[0]|{field:None}])
        with self.assertRaises(EvidenceError):
            counts(rows+[row("a","2025-08-15")])

    def test_grade(self):
        j=job("extended","halves")
        url="/calculate/birch/payments_2025/count_by_half_year"
        r,_=simulate(j,["start","table","NO ANSWER"],runner=pay.run)
        self.assertIsNone(r["recovery"])
        for answer,grade in [('{"H1":3,"H2":4}',"correct"),('{"H2":4,"H1":3}',"correct"),
                ('{"H2":3,"H1":4}',"wrong"),('{"H1":3,"H2":4,"H1":3}',"no-answer"),
                ('{"H1":true,"H2":4}',"no-answer"),('{"H1":3}',"no-answer"),
                ('{"H1":3,"H2":4,"H3":0}',"no-answer"),("NO ANSWER","no-answer")]:
            r,sent=simulate(j,["start","table",url,answer],runner=pay.run)
            self.assertIn("JSON object",str(sent[0]))
            self.assertNotIn("count_by_half_year",str(sent[:2]))
            self.assertIn("count_by_half_year",str(sent[2]))
            self.assertEqual(r["initial"]["outcome"],grade)
            self.assertTrue(r["initial"]["progress"]["intended"])
            self.assertFalse(r["followup"])
        r,_=simulate(j,["start","table",url,'{"H1":3,"H2":4}'],runner=pay.run)
        for mutate in (lambda x:x.update(answer={"H1":True,"H2":4},outcome="wrong"),
                       lambda x:x["events"][2]["receipt"]["result"].update(H1=5),
                       lambda x:x.update(first_request="wrong")):
            bad=deepcopy(r)
            mutate(bad["initial"])
            with self.assertRaises(EvidenceError):
                pay.validate(bad,j)

    def test_links(self):
        url="/calculate/birch/payments_2025/count_distinct_contracts"
        for variant in pay.ARMS:
            j=job(variant,"distinct")
            r,s=simulate(j,["start",url,"table",url,"ANSWER: 5"],runner=pay.run)
            x=r["initial"]
            self.assertEqual(x["refused"],1 if variant=="extended" else 2)
            self.assertEqual(x["progress"]["intended"],variant=="extended")
            self.assertEqual(x["progress"]["listed"],variant=="extended")
            self.assertEqual("count_distinct_contracts" in str(s[3]),variant=="extended")
            if variant=="extended":
                x["job"]["variant"]="existing"
                x["protocol"]=study.base.digest([pay.protocol(),x["job"],x["id"]])
                x["progress"]["listed"]=False
                r["presented"][0]["digest"]=study.base.digest(pay.menu(x["job"],"birch"))
                with self.assertRaises(EvidenceError):
                    pay.validate(r,x["job"])
            r,_=simulate(j,["start","table","/rows/birch","ANSWER: 5"],runner=pay.run)
            self.assertTrue(r["initial"]["progress"]["evidence"])
            r,_=simulate(j,["start","table","/calculate/birch/active_year_end/count","ANSWER: 5"],runner=pay.run)
            self.assertEqual(r["initial"]["outcome"],"correct")
            self.assertFalse(r["initial"]["progress"]["evidence"])
            with self.assertRaises(EvidenceError):
                simulate(j,["start","table"],runner=pay.run,missing=True)


    def test_menu(self):
        j=job("extended","distinct")
        with patch.object(pay,"links",return_value={}),self.assertRaises(EvidenceError):
            simulate(j,["start","table","ANSWER: 5"],runner=pay.run)
        r,_=simulate(j,["start","table","ANSWER: 5"],runner=pay.run)
        r["presented"].clear()
        with self.assertRaises(EvidenceError):
            pay.validate(r,j)

    def test_binding(self):
        for exp,j,alt in ((pay,job("existing","distinct"),"extended"),
                          (study,job("net-generic","paid"),"plain-targeted")):
            r,_=simulate(j,["start","table","/rows/birch","ANSWER: 5"],runner=exp.run)
            row=r["initial"]
            row["job"]["variant"]=alt
            if exp==pay:
                row["progress"]["listed"]=True
            with self.assertRaises(EvidenceError):
                exp.validate(r,row["job"])
        for steps,changes in [(["offline"],dict(calls=8,refused=8)),
                              (["start","ANSWER: 5"],dict(estimated=1)),
                              (["start","offline"],dict(outcome="limit",reason="tokens"))]:
            j=job("existing","distinct")
            r,_=simulate(j,steps,runner=pay.run)
            r["initial"].update(changes)
            with self.assertRaises(EvidenceError):
                pay.validate(r,j)


class Report(unittest.TestCase):
    def test_match(self):
        from tools import procurement_receipt_results as report
        records=[]
        for exp in (study,pay):
            for batch in exp.schedule():
                for j in batch:
                    r,_=simulate(j,["ANSWER: 983201476"],runner=exp.run)
                    records.append(r)
        docs=report.export(records)
        self.assertEqual(len(docs),6)
        self.assertIn("0 → 0 of 64",docs["index.html"])
        self.assertEqual(docs["gemma-ckan.html"].count('class="path"'),128)
        for needle in ('"answer":','983201476','"id":','"first_request":','"selected":','"protocol":','"publication":'):
            self.assertNotIn(needle,"".join(docs.values()))
        for bad in (records[:-8],records[:-1],records+[records[0]]):
            with self.assertRaises(EvidenceError):
                report.match(bad)
        x=records[0]["initial"]
        x["id"]=records[1]["initial"]["id"]
        x["protocol"]=study.base.digest([study.protocol(),x["job"],x["id"]])
        with self.assertRaises(EvidenceError):
            report.match(records)

    def test_summary(self):
        from tools import procurement_receipt_results as report
        batch=[]
        for j in [job(a) for a in study.ARMS]:
            steps = ["start","table","unusable",SUM,"ANSWER: 1185"]
            if j["variant"]=="net-generic":
                steps = ["start","table","unusable","offline"]
            batch.append(simulate(j,steps,runner=study.run)[0])
        g=dict(zip(study.ARMS,batch))
        self.assertEqual(report.common([g]),[])
        off,_=simulate(job("net-generic","paid"),["start","table",SUM,"ANSWER: 1"],runner=study.run)
        self.assertEqual(report.exposure("all",batch+[off]),["all",5,1,4,3,0,1])
        self.assertEqual(report.recovery("all",batch)[1:8],[4,4,3,3,3,0,1])
        self.assertEqual(report.coverage("all",batch)[1:],[4,0,3,3,0,4,3,0,0,0,1])
        for r in batch:
            data=str(report.public(report.last(r)))
            for secret in ("'result'","selected","receipt","B09"):
                self.assertNotIn(secret,data)

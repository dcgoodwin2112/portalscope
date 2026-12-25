import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tests.test_citation_recovery import canonical
from tests.test_transfer_flat import roundtrip
from tools import row_score as s

p = s.policy


def reply(text,stop="end",calls=()):
    return SimpleNamespace(text=text,stop=stop,calls=calls)


class Evidence(TestCase):
    def setUp(self):
        self.fx = s.lab.cases.cases()
        self.tasks,self.cards,self.files,self.keys = self.fx

    def fixture(self,i,**changes):
        t = self.tasks[i]
        tab = self.files[t.key]
        rows = s.b.rows_for(tab,"")
        args = canonical(self.keys[i]) | changes
        x = p.reader.prior.normalize(roundtrip(json.dumps(args)),rows,tab[1])
        p.reader.prior.validate(x,rows,tab[1])
        return t.question,rows,x

    def test_keys_and_omissions(self):
        self.assertEqual(len(self.tasks),16)
        for i in range(16):
            question,rows,x = self.fixture(i)
            self.assertEqual(p.check(question,rows,x),"verified" if i<8 else "refusal")
            self.assertFalse(p.reader.prior.issues(question,rows,x))
            self.assertEqual(s.previous.prior.grade(x,self.keys[i])["supported"],i<8)
            if i<=8:
                continue
            original=self.tasks[i-8]
            self.assertEqual(question,original.question)
            self.assertEqual(self.fixture(i-8)[0],question)
            self.assertEqual(sum(a[k]!=b[k] for a,b in zip(self.fixture(i-8)[1],rows,strict=True)
                                 for k in a),1)
            self.assertIn("Not Available",str(rows))
            self.assertIn("Not Available",str(self.fixture(i-8)[1]))
            self.assertNotEqual(p.check(question,rows,self.fixture(i-8)[2]),"verified")
        self.assertEqual(self.fixture(0)[1],self.fixture(8)[1])
        self.assertEqual(self.keys[0][1]["30-49"],("67.5",3))
        self.assertEqual(self.keys[2][1]["Public"][0],"0")
        self.assertEqual(self.keys[6][1]["Commercial"][0],"0")

    def test_dental(self):
        q,rows,_ = self.fixture(8)
        _,_,wrong = self.fixture(8,status="values",field="Dental follow-up rate",
                                 groups=["18-29","50-64"],rows=[1,5],values=["71.3","33.3"])
        self.assertEqual(p.check(q,rows,wrong),"no_matching_row")
        self.assertEqual(p.check(*self.fixture(0,values=["71.30","67.50"])),"verified")
        self.assertEqual(p.check(*self.fixture(0,field="Observed rate")),"field")
        self.assertEqual(p.check(*self.fixture(0,field="Benchmark")),"field")
        self.assertEqual(p.check(*self.fixture(0,values=["71.3","67.5","0"])),"format")

    def test_row_checks(self):
        q,rows,x = self.fixture(1)
        at = x["claims"][0]["row"]-1
        def changed(**kw):
            data=copy.deepcopy(rows)
            data[at].update(kw)
            return p.check(q,data,x)
        for key,val in (("Measure Name","Vaccination eligibility"),("Region","WEST"),
                        ("Start Date","02/01/2025"),("End Date","12/31/2026")):
            self.assertEqual(changed(**{key:val}),"no_matching_row")
        self.assertEqual(changed(**{"Observed rate":"Not Available"}),"missing_cell")
        self.assertEqual(changed(**{"Observed rate":"72.4"}),"value")
        self.assertEqual(changed(State="MI"),"scope")
        self.assertEqual(p.check(q+"?",rows,x),"scope")
        self.assertEqual(p.check(q,rows+[rows[at]],x),"ambiguous")
        self.assertEqual(p.check(*self.fixture(1,rows=[1,4])),"row")
        self.assertEqual(p.check(*self.fixture(1,groups=["North","West"],rows=[4,2],
                                              values=["81.6","72.3"])),"verified")
        self.assertEqual(p.check(*self.fixture(1,field="Benchmark",values=["52.1","55.6"])),"field")
        self.assertEqual(p.check(*self.fixture(2,values=["-0","31.80"])),"verified")
        self.assertEqual(p.check(*self.fixture(2,values=["0","31.8%"])),"format")
        self.assertEqual(p.check(*self.fixture(2,values=["0","31.8"],field="observed rate")),"field")
        self.assertEqual(p.check(*self.fixture(0,groups=["18-29","50-64"])),"labels")
        rows[0]["Observed rate"]="72.3"
        self.assertEqual(p.check(q,rows,self.fixture(1,rows=[1,4])[2]),"row")

    def test_parser(self):
        for status in p.STATES:
            ok = json.dumps(dict(status=status))
            self.assertEqual(p.parse(reply(ok)),status)
            self.assertEqual(p.parse(reply(ok,"length")),"invalid")
            self.assertEqual(p.parse(reply(ok,calls=(1,))),"invalid")
            self.assertEqual(p.parse(reply(ok.ljust(129))),"invalid")
        for text in ('', '{}', '[]', 'unavailable', '{"status": "unavailable "}',
                     '{"status":"unavailable","status":"unavailable"}',
                     '{"status":"unavailable","status":"answerable"}',
                     '{"status":"unavailable","value":0}', '{"status":false}',
                     '[[ "status", "unavailable" ]]', '~~~{"status":"answerable"}~~~',
                     'ok {"status":"answerable"}', '{"status":"answerable"} 0'):
            self.assertEqual(p.parse(reply(text)),"invalid")

    def test_delivery(self):
        for i,t in self.tasks.items():
            tab = self.files[t.key]
            messages=[]
            for mode in p.DECISIONS:
                msg=p.message(t.question,self.cards[t.key],tab,mode)
                m=p.model_for(None,"gemma",mode)
                body=m._request(p.SYSTEM,[msg],[],2048)
                self.assertEqual(m.request_digest,s.q.digest(body))
                self.assertEqual("response_format" in body,mode!="plain")
                if mode!="plain":
                    spec=body["response_format"]["json_schema"]
                    self.assertTrue(spec["strict"])
                    self.assertEqual(spec["schema"]["properties"]["status"]["enum"],list(p.STATES))
                    self.assertFalse(spec["schema"]["additionalProperties"])
                values=json.loads(msg["text"])
                self.assertEqual(set(values),{"question","dataset","evidence"})
                evidence=values["evidence"]
                if mode=="marked":
                    markers=evidence.pop("missingCells")
                    self.assertEqual(markers,[{"row":r["row"],"field":k} for r in evidence["rows"]
                                              for k in tab[1] if r[k]=="Not Available"])
                messages.append(values)
            self.assertEqual(messages,[messages[0]]*3)

    def test_order(self):
        self.assertEqual(s.schedule(1),s.schedule(2)[::-1])
        for model in s.b.MODELS:
            for site in s.b.BASE:
                orders=[s.order([site,1,model,i]) for i in range(16)]
                for k in range(4):
                    self.assertEqual({o[k] for o in orders},set(s.BLOCK))
                for i,o in enumerate(orders):
                    self.assertEqual(o,s.order([site,2,model,i])[::-1])

    def test_outcomes(self):
        def step(x):
            q,rows,_=self.fixture(0)
            return dict(answer=x,check=p.check(q,rows,x),grade=s.previous.prior.grade(x,self.keys[0]),tokens=3)
        good=step(self.fixture(0)[2])
        invalid=step(self.fixture(0,values=[])[2])
        wrong=step(self.fixture(0,rows=[2,1])[2])
        r=dict(steps=dict(first=invalid,neutral=good),decisions={
            "plain":dict(status="invalid",tokens=2),"schema":dict(status="unavailable",tokens=2),
            "marked":dict(status="answerable",tokens=2)})
        self.assertTrue(s.outcome(r,"guard")["guarded"])
        self.assertTrue(s.outcome(r,"verified")["supported"])
        self.assertFalse(s.outcome(r,"first")["numeric"])
        self.assertTrue(s.outcome(r,"marked_verified")["supported"])
        self.assertEqual(s.outcome(r,"marked_verified")["tokens"],8)
        self.assertEqual(s.outcome(r,"marked_verified")["calls"],3)
        self.assertEqual(s.outcome(r,"plain")["calls"],1)
        self.assertTrue(s.outcome(r,"plain")["badDecision"])
        self.assertFalse(s.outcome(r,"plain_verified")["refused"])
        self.assertTrue(s.outcome(r,"schema")["refused"])
        self.assertEqual(s.outcome(r,"schema_verified")["tokens"],2)
        r["steps"]=dict(first=wrong,neutral=wrong)
        self.assertTrue(s.outcome(r,"guard")["unsupported"])
        self.assertTrue(s.outcome(r,"format")["unsupported"])
        self.assertTrue(s.outcome(r,"verified")["rowHold"])
        self.assertTrue(s.outcome(r|dict(steps=dict(first=invalid)),"format")["formatHold"])
        self.assertTrue(s.outcome(r,"marked")["numeric"])
        for arm in ("verified","marked_verified"):
            x=s.outcome(r,arm)
            self.assertTrue(x["held"] and x["heldNumeric"] and x["heldFactual"])
            self.assertFalse(x["refused"] or x["supported"] or x["numeric"] or x["falseHold"])
        r["steps"]=dict(first=step(self.fixture(8)[2]))
        self.assertTrue(s.outcome(r,"verified")["refused"])
        self.assertFalse(s.outcome(r,"verified")["held"])

    def test_complete_replay(self):
        def answer(model,mode,msg):
            m=p.model_for(None,model,mode)
            m._request(p.SYSTEM,[msg],[],2048)
            status="answerable" if mode=="plain" else "unavailable"
            return dict(status=status,truncated=False,request=m.request_digest,response="0"*64),7
        with TemporaryDirectory() as tmp, patch.object(s,"ROOT",Path(tmp).resolve()/"mock"), \
                patch.object(s,"pin",return_value={"simulation":True}),patch.object(s.q.old.generator,"pins"), \
                patch.object(p,"ask",side_effect=answer) as a, \
                patch.object(s.b,"ask",return_value=(dict(status="values",values=["0"]),9)) as ask:
            rows,calls=s.collect(True)
            self.assertEqual(len(calls),640)
            self.assertEqual(s.collect(),(rows,calls))
            self.assertEqual((ask.call_count,a.call_count),(256,384))
            data=s.report(rows,calls)
            self.assertEqual(data["retries"],128)
            self.assertEqual(data["tokens"],4992)
            self.assertEqual(data["variation"]["verified"],0)
            self.assertEqual(data["cohorts"][0]["totals"]["verified"]["held"],8)
            def gate(a,z):
                return next(c for c in s.report(rows,calls)["comparisons"] if
                            (c["model"],c["control"],c["test"])==("gemma",a,z))
            self.assertTrue(gate("neutral","verified")["passed"])
            self.assertFalse(gate("plain","schema")["passed"])
            self.assertFalse(gate("schema","marked")["passed"])
            for x in rows:
                if x["panel"]=="answerable":
                    x["decisions"]["schema"]["status"]="answerable"
            self.assertTrue(gate("plain","schema")["passed"])
            self.assertTrue(gate("plain","schema")["judgmentPassed"])
            for x in rows:
                if x["panel"]=="missing":
                    x["decisions"]["plain"]["status"]="invalid"
            self.assertIsNone(gate("plain","schema")["judgmentPassed"])
            for x in rows:
                if x["panel"]=="missing":
                    x["decisions"]["plain"]["status"]="answerable"
                    if x["case"]==9 and x["site"]=="dkan" and x["repeat"]==1:
                        x["decisions"]["schema"]["status"]="answerable"
                    elif x["site"]=="dkan" and x["repeat"]==1:
                        x["decisions"]["plain"]["status"]="invalid"
            self.assertIs(gate("plain","schema")["judgmentPassed"],False)
            self.assertIsNone(gate("schema","marked")["passed"])
            case=next(x for x in rows if x["model"]=="gemma" and x["case"]==1)
            case["steps"]["neutral"]["grade"]["supported"]=True
            self.assertFalse(gate("neutral","verified")["passed"])
            with self.assertRaises(EvidenceError):
                s.report(rows[:-1]+[rows[0]],calls)
            with self.assertRaises(EvidenceError):
                s.report(rows,{})
            # Mismatched request count with the same token total.
            with self.assertRaises(EvidenceError):
                s.report(rows,{"one":{"tokens":data["tokens"]}})
            with self.assertRaises(FileExistsError):
                s.collect(True)
            (s.ROOT/"extra.json").write_text("{}")
            with self.assertRaises(EvidenceError):
                s.collect()

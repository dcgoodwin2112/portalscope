import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tests.test_citation_recovery import canonical
from tests.test_row_evidence import reply
from tools import reference_score as s

p,c=s.reader,s.reader.check


class References(TestCase):
    def setUp(self):
        self.fx=s.lab.cases.cases()
        self.t,self.e,self.f,self.k=self.fx

    def fixture(self,i):
        task=self.t[i]
        tab=self.f[task.key]
        rows=s.b.rows_for(tab,"")
        x=p.reader.prior.normalize(canonical(self.k[i%8]),rows,tab[1])
        return task.question,rows,x

    def test_pairs(self):
        self.assertEqual(len(self.f),16)
        for i in range(16):
            question,rows,x=self.fixture(i)
            self.assertEqual(c.check(question,rows,x)=="verified",i<8)
            self.assertEqual(s.archive.previous.prior.grade(x,self.k[i])["supported"],i<8)
            self.assertEqual(question,self.t[i%8].question)
            self.assertEqual(c.layout(list(rows[0].keys())[1:]),True)
            self.assertEqual(len(rows),5)
            if i<8:
                self.assertFalse(p.reader.prior.issues(question,rows,x))
            for label,(value,position) in self.k[i][1].items():
                self.assertEqual(rows[position-1]["Observed rate"],value)
                self.assertIn(label,rows[position-1].values())
        for i,reason in enumerate(("geography","unit","ambiguous","no_matching_row",
                                   "no_matching_row","missing_cell","geography","ambiguous"),8):
            self.assertEqual(c.check(*self.fixture(i)),reason)
        self.assertEqual(self.k[2][1]["Small"][0],"0")
        self.assertEqual(self.k[4][1]["Medicaid"][0],"0")

    def test_stress(self):
        runs=[s.stress.suite(cases) for cases in (s.stress.challenge.examples(),s.stress.blind())]
        self.assertEqual([(r["n"],r["valid"]) for r in runs],[(36,7),(12,4)])
        for r in runs:
            self.assertFalse(any(r["summary"]["revised"].values()))
        self.assertEqual([len(r["summary"]["original"]["falseAccepts"]) for r in runs],[10,2])
        a=dict(declared=runs[0],withheld=runs[1],archive={"starts":128})
        s.stress.validate(a)
        for k in ("falseHolds","falseAccepts"):
            b=copy.deepcopy(a)
            b["withheld"]["summary"]["revised"][k]=["wrong"]
            with self.assertRaises(EvidenceError):
                s.stress.validate(b)

    def test_scope(self):
        q,rows,x=self.fixture(1)
        rows[0]["row"]=2
        self.assertEqual(c.check(q,rows,x),"layout")
        q,rows,x=self.fixture(1)
        for r in rows:
            del r["Unit"],r["Scope"]
        self.assertEqual(c.check(q,rows,x),"layout")
        self.assertEqual(c.check(q,rows,x,legacy=True),"verified")
        self.assertFalse(c.layout(["Region","Start Date"]))
        self.assertFalse(c.layout(list(rows[0])+["Region"],True))
        self.assertFalse(c.layout(["Region","Payer","Start Date","End Date","Observed rate",
                                   "Measure Name","Benchmark","Unit","Scope"]))
        q,rows,x=self.fixture(0)
        self.assertEqual(c.check(q+"?",rows,x),"scope")
        self.assertEqual(c.check(q,rows,x|dict(status="invalid")),"format")
        self.assertEqual(c.check(q,rows,x|dict(status="unavailable")),"refusal")
        self.assertEqual(c.check(q,[],dict(status="unavailable")),"refusal")
        self.assertEqual(c.check(q,[],dict(status="invalid")),"format")
        for bad in (0,None,True,6):
            x["claims"][0]["row"]=bad
            self.assertEqual(c.check(q,rows,x),"row")

    def test_eligible(self):
        q,_,x=self.fixture(1)
        for verdict in ("verified","refusal"):
            self.assertFalse(p.eligible(q,x,verdict))
        self.assertTrue(p.eligible(q,x,"field"))
        self.assertTrue(p.eligible(q,x|dict(status="invalid",header=None),"format"))
        self.assertFalse(p.eligible(q,x|dict(numbers=3),"format"))
        self.assertFalse(p.eligible(q,x|dict(claims=x["claims"][:1]),"format"))
        x["claims"][0]["number"]="999"
        self.assertTrue(p.eligible(q,x,"value"))
        x["claims"][0]["label"]="Other"
        self.assertFalse(p.eligible(q,x,"labels"))
        x=self.fixture(1)[2]
        x["claims"][1]["number"]=None
        self.assertFalse(p.eligible(q,x,"format"))

    def test_parser_and_lock(self):
        q,rows,x=self.fixture(0)
        headers=self.f[self.t[0].key][1]
        def pick(text,**kwargs):
            return p.parse(reply(text,**kwargs),headers,len(rows))
        valid='{"field":"Observed rate","first":4,"second":3}'
        self.assertEqual(pick(valid)["status"],"selected")
        self.assertEqual(pick('{"field":"","first":0,"second":0}'),dict(status="unresolved"))
        for bad in (valid[:-1]+',"values":[]}',valid[:-1]+',"first":4}',valid.replace("4","true"),
                    valid.replace("4","4.0"),valid.replace("4","6"),valid.replace("4","0"),
                    valid.replace("4","3"),valid.replace("3","6"),valid.replace("3","0"),
                    valid.replace("Observed rate","observed rate"),valid.replace("4","-1"),
                    valid.ljust(257),"[]","{}","plain "+valid,"null",'{"field":"","first":0,"second":1}'):
            self.assertEqual(pick(bad),{"status":"invalid"})
        self.assertEqual(pick(valid,stop="length"),dict(status="invalid"))
        self.assertEqual(pick(valid,calls=(1,)),dict(status="invalid"))
        before=copy.deepcopy(x)
        x["claims"][0]["number"]="9.000"
        original=copy.deepcopy(x)
        attached=p.attach(x,pick(valid),rows,headers)
        self.assertEqual(x,original)
        self.assertEqual(attached,original)
        self.assertEqual(c.check(q,rows,attached),"value")
        self.assertIsNone(p.attach(x,dict(status="invalid"),rows,headers))
        recovered=p.attach(before|dict(header=None,status="invalid"),pick(valid),rows,headers)
        self.assertEqual(recovered,before)
        self.assertEqual(c.check(q,rows,recovered),"verified")

    def test_reason(self):
        for text,kind in (("","empty"),("x"*257,"oversized"),("```json {}","fenced"),
                          ("hi","not_json"),("{}","invalid_fields")):
            self.assertEqual(p.diagnostic(reply(text),dict(status="invalid")),kind)
        self.assertEqual(p.diagnostic(reply("",stop="length"),dict(status="invalid")),"truncated")
        self.assertEqual(p.diagnostic(reply("",calls=(1,)),dict(status="invalid")),"unexpected_action")
        self.assertEqual(p.diagnostic(reply("{}"),dict(status="selected")),"selected")

    def test_reference_contract(self):
        task=self.t[0]
        tab=self.f[task.key]
        q,rows,x=self.fixture(0)
        msgs=[]
        def fake(model,mode,msg,headers,n):
            msgs.append(json.loads(msg["text"]))
            client=p.client(None,model,mode,headers,n)
            body=client._request(p.INSTRUCTION,[msg],[],2048)
            self.assertEqual("response_format" in body,mode=="schema")
            if mode=="schema":
                spec=body["response_format"]["json_schema"]
                self.assertTrue(spec["strict"])
                self.assertFalse(spec["schema"]["additionalProperties"])
                props=spec["schema"]["properties"]
                self.assertEqual(set(props),{"first","second","field"})
                self.assertEqual(props["field"]["enum"],tab[1]+[""])
                self.assertEqual(props["second"],dict(type="integer",minimum=0,maximum=5))
            return dict(request=client.digest,truncated=False,response="a"*64,diagnostic="selected",
                        pick=dict(status="selected",field="Observed rate",rows=[4,3])),12
        with TemporaryDirectory() as tmp,patch.object(s.archive.previous.flat.p,"ROOT",Path(tmp)), \
                patch.object(p,"ask",side_effect=fake) as ask:
            for live in (True,False):
                for mode in p.MODES:
                    out=p.locate(s.archive.previous.flat.p.Calls(live),["fresh","dkan",1,"oss",0],
                                 q,self.e[task.key],tab,x,mode)
                    self.assertEqual(out["tokens"],12)
            self.assertEqual(ask.call_count,2)
        self.assertEqual(msgs[0],msgs[1])
        self.assertEqual(msgs[0]["claims"],[dict(label="South",value="54.9"),dict(label="West",value="67.2")])
        self.assertEqual(set(msgs[0]),{"question","dataset","evidence","claims"})

    def test_report(self):
        self.assertEqual(s.schedule(1),s.schedule(2)[::-1])
        def read(calls,ctx,q,card,tab,state,mode,stage,first=None):
            answer=self.fixture(ctx[-1])[2]
            answer.update(status="invalid",header=None)
            return dict(answer=answer,issues=["format"],tokens=10)
        def select(calls,ctx,q,card,tab,x,mode):
            pick=dict(status="invalid")
            if mode=="schema":
                pick=dict(status="selected",field="Observed rate",rows=[v["row"] for v in x["claims"]])
            return dict(pick=pick,tokens=4)
        rows=[]
        saved={}
        with patch.object(p.reader,"read",side_effect=read),patch.object(p,"locate",side_effect=select):
            for panel in ("fresh","prior"):
                for site,j in s.b.BLOCKS:
                    for m,i in s.schedule(j):
                        r=s.trial(None,[panel,site,j,m,i],self.fx,saved)
                        saved[site,j,m,i]=r
                        rows.append(r)
        calls={i:dict(tokens=10 if i<256 else 4) for i in range(768)}
        report=s.report(rows,calls)
        self.assertEqual(report["referenceCalls"],512)
        self.assertEqual(report["tokens"],4608)
        self.assertEqual(report["cohorts"][16]["totals"]["schema"]["recovered"],8)
        self.assertEqual(report["cohorts"][17]["totals"]["schema"]["wrongSelection"],8)
        self.assertEqual(report["cohorts"][17]["totals"]["schema"]["falselyReleased"],0)
        self.assertEqual(report["cohorts"][16]["totals"]["plain"]["invalid"],8)
        self.assertEqual([c["passed"] for c in report["comparisons"][6:9]],[False,True,True])
        self.assertEqual(sum(x["schemaFirst"] for x in rows),128)
        self.assertEqual(report["comparisons"][8]["changes"][0]["afterInvalid"],list(range(1,9)))
        changed=copy.deepcopy(rows)
        for x in changed:
            if not x["complete"]:
                x["attempts"]["schema"]["check"]="verified"
        self.assertFalse(s.report(changed,calls)["comparisons"][7]["passed"])
        current=[x for x in rows if x["model"]=="gemma" and x["panel"]=="fresh"]
        self.assertIsNone(s.comparison(current,"schema","schema")["passed"])
        with self.assertRaises(EvidenceError):
            s.report(rows[:-1]+[rows[0]],calls)
        with self.assertRaises(EvidenceError):
            s.report(rows,{})

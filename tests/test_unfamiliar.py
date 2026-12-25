from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from tools import unfamiliar_report as report

s = report.run
q, cap, b = s.q, s.cap, s.b


class Transfer(TestCase):
    def setUp(self):
        self.tasks, self.entries, self.files, self.partners = q.cases.cases()
        self.cited = q.cases.evidence(self.tasks, self.entries, self.files)
        self.t = self.tasks[0]
        self.good, self.bad = self.t.key, self.partners[0]

    def test_data(self):
        self.assertEqual(len(self.entries), 16)
        self.assertEqual(set(self.entries), set(self.files))
        self.assertEqual(len({t.question for t in self.tasks.values()}), 10)
        self.assertEqual([self.cited[i] for i in range(10)], [[2],[1]]*4 + [[],[]])
        self.assertEqual(q.cases.schedule(1), q.cases.schedule(2)[::-1])
        for i, t in self.tasks.items():
            if t.key:
                body, columns, rows = self.files[t.key]
                self.assertEqual((columns, rows), b.snap.table(body))
                evidence = b.rows_for(self.files[t.key], t.state)
                self.assertEqual(len(evidence), 2)
                answer = dict(status="value",value=t.expected,field="Score",rows=self.cited[i])
                self.assertTrue(b.grade(t, self.cited[i], t.key, answer)["supported"])
                self.assertFalse(b.grade(t, self.cited[i], self.partners[i], answer)["supported"])
        self.files[self.good][2][1][2] = "111"
        with self.assertRaises(EvidenceError):
            q.cases.evidence(self.tasks, self.entries, self.files)

    def test_inventory(self):
        for site in b.BASE:
            items = cap.catalogue(site)["dataset"]
            self.assertEqual(len(items), 16)
            for row in items:
                self.assertTrue(row["identifier"].startswith("lab-ps26-"))
                self.assertTrue(row["distribution"][0]["downloadURL"].startswith(b.BASE[site]+"/"))
        rows = [dict(identifier=cap.index_key(k)) for k in self.entries]
        cap.inventory("dkan",dict(total="16",results=rows),self.entries)
        cap.inventory("ckan",dict(success=True,result=dict(count=16,results=[
            dict(name=r["identifier"]) for r in rows])),self.entries)
        for doc in [dict(total="15",results=rows),dict(total=16,results=rows[1:]+rows[1:2])]:
            with self.assertRaises(EvidenceError):
                cap.inventory("dkan",doc,self.entries)
        self.assertEqual(cap.index_key("xxxx-yyyy"),"cms-xxxx-yyyy")
        item = self.entries[self.good]
        doc = dict(total="1",results=[dict(identifier="lab-"+self.good,title=item["title"],
                                           description=item["description"])])
        self.assertEqual(cap.parse("dkan",doc,self.entries),[self.good])
        for k in ("title","description","identifier"):
            other = deepcopy(doc)
            other["results"][0][k] = "cms-"+self.good
            with self.assertRaises(EvidenceError):
                cap.parse("dkan",other,self.entries)

    def test_route(self):
        fn = Mock(return_value=dict(verdict="accepted"))
        self.assertEqual(len(s.route(["a","b"],fn)),1)
        fn.assert_called_once_with("a")
        self.assertEqual(s.route([None,None],fn),[])
        fn.return_value = dict(verdict="uncertain")
        self.assertEqual(len(s.route(["a","b"],fn)),2)
        for raw in ("accepted","mismatch","uncertain"):
            check = dict(proposed=self.good,raw=raw,fixed=raw)
            for repair in (False,True):
                self.assertEqual(s.judge(self.t,check,self.entries,self.files,{},repair)["verdict"],raw)
            with self.assertRaises(EvidenceError):
                s.judge(self.t,check | dict(fixed="invalid"),self.entries,self.files,{},True)
        check = dict(proposed=self.good,raw="invalid",fixed="accepted")
        for repair, expected in [(False,"invalid"),(True,"accepted")]:
            self.assertEqual(s.judge(self.t,check,self.entries,self.files,{},repair)["verdict"],expected)
        skipped = dict(proposed=None,verdict="skipped")
        self.assertEqual(s.judge(self.t,skipped,self.entries,self.files,{},True),skipped)

    def test_retry(self):
        start = [dict(term="first",proposed=self.bad),dict(term="second",proposed=None)]
        self.assertTrue(s.held(self.t,start[0],self.entries))
        self.assertFalse(s.held(self.t,None,self.entries))
        self.assertFalse(s.held(self.t,dict(proposed=self.good),self.entries))
        step = dict(ids=[self.good],choice=1,proposed=self.good,verdict="accepted")
        def probe(result,term="readmissions"):
            return s.extra(self.t,start,lambda _:result,self.entries,term)
        self.assertEqual(probe(step),(step,"accepted",True))
        self.assertEqual(probe(step,"FIRST"),(None,"skipped",False))
        self.assertEqual(probe(step,None),(None,"skipped",False))
        self.assertEqual(probe(step|dict(verdict="mismatch")),(None,"mismatch",True))
        self.assertEqual(probe(step|dict(proposed=None,choice=None)),(None,"invalid_choice",True))
        self.assertEqual(probe(step|dict(proposed=None,choice=0)),(None,"declined",True))
        self.assertEqual(probe(dict(ids=[],proposed=None)),(None,"empty",False))
        start[0]["proposed"] = self.good
        self.assertEqual(probe(step),(None,"held",True))
        self.assertEqual(probe(step|dict(proposed=self.bad,ids=[self.bad])),(None,"held",False))

    def test_forced(self):
        ctx = ["dkan",1,"gemma",0]
        def invoke(m,t,prompt,tool,**kwargs):
            self.assertEqual(set(kwargs), {"candidate"})
            self.assertEqual(set(kwargs["candidate"]),{"title","description"})
            self.assertFalse(t.key)
            self.assertEqual(tool["name"],"repair")
            return dict(verdict="mismatch"),3
        with TemporaryDirectory() as tmp, patch.object(s,"ROOT",Path(tmp).resolve()), patch.object(b,"ask",invoke):
            def repair(calls):
                return s.forced_repair(calls,ctx,self.t.question,self.entries[self.good])
            calls = s.Calls(True)
            self.assertEqual(repair(calls),"mismatch")
            self.assertEqual(repair(calls),"mismatch")
            self.assertEqual(repair(s.Calls(False)),"mismatch")
            with self.assertRaises(EvidenceError):
                repair(s.Calls(True))
            with patch.object(s,"LIMIT",1), self.assertRaises(EvidenceError):
                calls.use("fix",ctx,Mock())
            for value, tokens in [("invented",1),("accepted",True),("invalid",0)]:
                with patch.object(q,"get",return_value=dict(value=value,tokens=tokens)),self.assertRaises(EvidenceError):
                    repair(s.Calls(False))

    def test_crossed(self):
        def ask(m,t,prompt,tool,**kwargs):
            if tool["name"] == "read":
                return dict(number=1),2
            if tool["name"] == "verify":
                return None,2
            if tool["name"] == "repair":
                return dict(verdict="accepted"),3
            self.assertEqual(tool["name"],"answer")
            return dict(status="value",field="Score",rows=[2],value=self.t.expected),4
        def trial(calls):
            return s.trial(calls, ["dkan",1,"gemma",0], ["diabetes","care"], self.t,
                           {"diabetes":[self.good],"care":[self.bad],"readmissions":[self.good]},
                           self.entries,self.files,s.p.first.frequencies(self.entries),self.cited[0],self.bad)
        with TemporaryDirectory() as tmp, patch.object(s,"ROOT",Path(tmp).resolve()), patch.object(b,"ask",ask):
            row = trial(s.Calls(True))
            with patch.object(b,"ask",side_effect=AssertionError):
                self.assertEqual(row,trial(s.Calls(False)))
        for arm in s.ARMS:
            self.assertEqual(row["results"][arm]["supported"],arm.startswith("repair"))
        self.assertEqual(len(row["history"]["strict"]),2)
        self.assertEqual(len(row["history"]["repair"]),1)
        yes, no = (report.assigned([row]*16,match) for match in (True,False))
        self.assertEqual(yes["keyword"]["retained"],16)
        self.assertEqual(no["keyword"]["recovered"],16)
        self.assertEqual(no["paired"]["keywordOnly"],16)
        self.assertEqual(no["admittedWrong"],16)
        self.assertEqual(no["screened"],0)
        self.assertEqual(report.metrics([row],"repair")["gained"],1)
        self.assertEqual(report.metrics([row],"strict")["none"],1)
        for c in row["controls"]:
            c["repair"] = "uncertain"
            with self.assertRaises(EvidenceError):
                report.assigned([row]*16,c["match"])
            c["repair"] = "accepted"
            for field in ("repairAccepted","repairRight","repairWrong"):
                c[field] = not c[field]
                with self.assertRaises(EvidenceError):
                    report.assigned([row]*16,c["match"])
                c[field] = not c[field]
            if c["match"]:
                c["keyword"]["supported"] = True
                with self.assertRaises(EvidenceError):
                    report.assigned([row]*16,True)
        with self.assertRaises(EvidenceError):
            report.report([],{},0)

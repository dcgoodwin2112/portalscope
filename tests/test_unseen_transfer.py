from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from tools import unseen_report as report

s = report.run
q, p = s.q, s.policy


class Unseen(TestCase):
    def setUp(self):
        self.source = q.cases.cases()
        self.tasks,self.entries,self.files,self.partners = self.source
        self.t = self.tasks[0]
        self.good,self.bad = self.t.key,self.partners[0]

    def test_extraction(self):
        question = "What was the 2025 national 30-day mortality rate after concussion, excluding infections?"
        self.assertEqual(p.subject(question),"concussion")
        self.assertIsNone(p.previous.subject(question))
        self.assertEqual(p.subject("Excluding burns, what was the national death rate after sepsis?"),"sepsis")
        self.assertEqual(p.subject("Mortality after sepsis rather than burns"),"sepsis")
        self.assertEqual(p.subject("Readmissions after sepsis. Burns patients are excluded."),"sepsis")
        self.assertEqual(p.subject("Mortality after sepsis and sepsis"),"sepsis")
        self.assertIsNone(p.subject("Death rate for injuries or infections"))
        self.assertIsNone(p.subject("Death rate for all adults"))
        self.assertEqual(p.fallback(question,"mortality","other","previous"),"other")
        self.assertEqual(p.fallback(question,"mortality","other","model"),"other")
        self.assertEqual(p.fallback(question,"mortality","other","revised"),"concussion")
        self.assertEqual(p.fallback(question,"CONCUSSION","other"),"other")
        self.assertEqual(p.fallback(question,"mortality","Concussion"),"Concussion")
        self.assertEqual(p.fallback(question,None,None),"concussion")
        self.assertIsNone(p.fallback("Injuries and infections","first",None))
        with self.assertRaises(ValueError):
            p.fallback(question,"mortality","other","bad")

    def test_screen(self):
        qn="Mortality after concussion"
        card=dict(title="Concussions",description="Mortality")
        self.assertEqual(s.review(qn,card,"accepted","explicit")["block"],"subject_unconfirmed")
        self.assertEqual(s.review(qn,card,"accepted","semantic")["verdict"],"accepted")
        self.assertEqual(s.review(qn,card|dict(title="CONCUSSION"),"accepted","explicit")["verdict"],"accepted")
        self.assertEqual(s.review("Injuries and infections",card,"accepted","explicit")["verdict"],"accepted")
        for v in ("mismatch","invalid","uncertain"):
            self.assertEqual(s.review(qn,card,v,"explicit")["verdict"],v)
        self.assertEqual(s.review("30-day mortality",card|dict(description="90 days"),"accepted","explicit")["block"],"conflict_interval")
        self.assertEqual(s.review("30-day mortality",card|dict(description="90 days"),"accepted","none")["verdict"],"accepted")

    def test_route(self):
        for method in s.METHODS:
            for assigned in (False,True):
                for verdict in ("accepted","mismatch","skipped","held"):
                    fn=Mock(return_value=dict(verdict=verdict))
                    path=s.route(["mortality","death"],"Mortality after trauma excluding injuries",method,fn,assigned)
                    word="trauma" if method=="revised" else "death"
                    expected=[word] if assigned else ["mortality"]+([] if verdict=="accepted" else [word])
                    self.assertEqual([a.args[0] for a in fn.call_args_list],expected)
                    self.assertEqual(path[-1]["changed"],expected[-1]=="trauma")
                    self.assertEqual(path[0]["slot"],int(assigned))
        self.assertEqual(s.route(["first",None],"Mortality","model",Mock(),True),[])

    def test_isolation(self):
        lab=q.lab
        original=lab.lab.NAME
        def active(*args):
            return b"running" if args[-1].endswith("=portalscope-coverage") else b""
        with patch.object(lab.lab.clone,"parked"), patch.object(lab.lab.clone,"docker",side_effect=active):
            with self.assertRaises(EvidenceError), lab.isolated():
                self.fail()
        with patch.object(lab.lab.clone,"parked"), patch.object(lab.lab.clone,"docker",return_value=b""):
            with lab.isolated() as c, lab.configured() as cap:
                self.assertEqual(c.NAME,"portalscope-unseen")
                self.assertEqual(c.LAB,lab.LAB)
                self.assertIs(cap.q,q)
                self.assertEqual(cap.ROOT,lab.RANKS)
                self.assertEqual(len(cap.catalogue("dkan")["dataset"]),16)
        self.assertEqual(original,lab.lab.NAME)
        self.assertEqual(lab.prior.NAME,"portalscope-coverage")

    def test_capture(self):
        c = Mock()
        c.capture.side_effect = lambda site,e,f,terms:dict.fromkeys(terms,[])
        words = [str(i) for i in range(168)]
        self.assertEqual(len(s.capture.batch(c,"dkan",{},{},words)),168)
        self.assertEqual([len(x.args[-1]) for x in c.capture.call_args_list],[40,40,40,40,8])
        for bad in (words+["999"],words[:3]+["1"],[]):
            with self.assertRaises(EvidenceError):
                s.capture.batch(c,"dkan",{},{},bad)
        c.capture.side_effect = None
        c.capture.return_value = {}
        with self.assertRaises(EvidenceError):
            s.capture.batch(c,"dkan",{},{},words)

    def test_archive(self):
        with TemporaryDirectory() as tmp, patch.object(s,"ROOT",Path(tmp).resolve()):
            fn = Mock(return_value=("invalid",2))
            calls = s.Calls(True)
            for j in (1,1,2):
                calls.use("verify",["dkan",j],fn)
            self.assertEqual(fn.call_count,2)
            self.assertEqual(s.Calls(False).use("verify",["dkan",2],fn),"invalid")
            self.assertEqual(fn.call_count,2)
            with patch.object(s,"CAP",2), self.assertRaises(EvidenceError):
                calls.use("order",[0],fn)
            with self.assertRaises(EvidenceError):
                s.Calls(True).use("verify",["dkan",2],fn)
            with self.assertRaises(EvidenceError):
                calls.use("verify",[3],lambda:("invalid",True))

    def test_panels(self):
        others = {str(k):{} for k in range(21)}
        with patch.object(q.old.generator,"verified",return_value=(others,{},None)):
            tasks,entries,files,partners,cited = q.collection()
        self.assertEqual(len(set(t.question for t in tasks.values())),28)
        self.assertEqual(len({k for k in partners.values()}),16)
        self.assertEqual(q.schedule(1),q.schedule(2)[::-1])
        self.assertEqual(len(set(q.schedule(1))),56)
        for i in range(8):
            self.assertEqual(tasks[i+14].key,partners[i])
            self.assertEqual(partners[i+14],tasks[i].key)
            self.assertNotEqual(cited[i],cited[i+14])
        self.assertEqual(sum(not t.key for t in tasks.values()),12)

    def test_replay(self):
        with patch.object(q.old.generator,"verified",return_value=({str(i):{} for i in range(21)},{},None)):
            tasks,_,files,partners,cited = q.collection()
        data = tasks,self.entries,files,partners,cited
        work = {(j,m,i):["heart","health"] for j in (1,2) for m,i in q.schedule(j)}
        ranks = {k:{w:[self.good,self.bad] for w in q.words(work,tasks,k[1])} for k in s.b.BLOCKS}
        def ask(model,t,prompt,tool,**kwargs):
            name = tool["name"]
            if name in ("verify","repair"):
                self.assertFalse(t.key)
                self.assertEqual(set(kwargs["candidate"]),{"title","description"})
                if name=="verify":
                    return None,1
                return dict(verdict="accepted"),1
            if name=="read":
                return dict(number=1),1
            self.assertEqual(name,"answer")
            return dict(status="value",field="Score",rows=[2],value=self.t.expected),1
        with TemporaryDirectory() as tmp, patch.object(s,"ROOT",Path(tmp).resolve()/"trial"), patch.object(
                q,"generate",return_value=(work,224)), patch.object(s.capture,"verify",return_value=ranks), patch.object(
                q,"collection",return_value=data), patch.object(s.b,"ask",ask),patch.object(s,"seal",return_value={}):
            rows,calls,cost=s.collect(True)
            with patch.object(s.b,"ask",side_effect=AssertionError):
                self.assertEqual((rows,calls,cost),s.collect())
            self.assertTrue((s.ROOT.parent/"trial-started.json").exists())
            with self.assertRaises(EvidenceError):
                s.collect(True)
            self.assertEqual(sum(k.startswith("forced_original-") for k in calls),256)
            result = report.report(rows,calls,cost)
            for name, n in (("oblique",2),("direct",0)):
                cell=result[name]["dkan"]["gemma"]
                self.assertEqual(cell["arms"]["original"]["supported"],n)
                self.assertEqual(cell["arms"]["original"]["starts"],16)
                self.assertEqual(cell["absent"]["semantic"]["starts"],12)
                self.assertEqual(cell["compatible"]["none"]["admitted"],16)
                self.assertEqual(cell["fallback"]["model"]["starts"],16)
                self.assertEqual(cell["fallback"]["model"]["changed"],0)
                self.assertEqual(cell["fallback"]["revised"]["available"],16)
                self.assertIn("priorBoth-combined",cell["effects"])
                self.assertLess(cell["competing"]["semantic"]["admitted"],16)
                self.assertEqual(cell["arms"]["original"]["changedFallback"],0)
                self.assertIn("semantic-combined",cell["effects"])
            with self.assertRaises(EvidenceError):
                report.report(rows[:-1]+rows[:1],calls,cost)
            (s.ROOT/"extra").touch()
            with self.assertRaises(EvidenceError):
                s.collect()
            (s.ROOT/"extra").unlink()
            (s.ROOT/"closed.json").write_text("{}")
            with self.assertRaises(EvidenceError):
                s.collect()

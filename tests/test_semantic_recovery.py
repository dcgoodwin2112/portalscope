from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from tools import semantic_report as report

s = report.run
q, p = s.q, s.policy


class Semantic(TestCase):
    def setUp(self):
        self.source = q.prior.cases.cases()
        self.tasks,self.entries,self.files,self.partners = self.source
        self.t = self.tasks[0]
        self.good,self.bad = self.t.key,self.partners[0]

    def test_concepts(self):
        for text,axis,expected in [
            ("aged eighteen and older","age",{"adult"}),
            ("under eighteen","age",{"child"}),
            ("children and adults combined","age",{"all"}),
            ("adults and children separately","age",{"adult","child"}),
            ("urban hospitals are excluded, rural only","setting",{"rural"}),
            ("aged eighteen or older, minors are not covered","age",{"adult"}),
            ("who died within thirty days","event",{"death"}),
            ("ninety-day","interval",{"90"}),
            ("Monday through Friday","day",{"weekday"}),
            ("Saturday or Sunday","day",{"weekend"}),
            ("Fridays only","day",{"friday"}),
            ("scheduled outpatient visits","schedule",{"planned"}),
            ("unscheduled visits","schedule",{"unplanned"}),
            ("all return visits including readmissions","event",{"visit"}),
            ("readmissions only, excluding other visits","event",{"readmission"}),
        ]:
            self.assertEqual(p.concepts(text,axis),expected,text)

    def test_holds(self):
        for question,description,tag in [
            ("deaths within 30 days","died within ninety days","conflict_interval"),
            ("scheduled visits","unplanned visits","conflict_schedule"),
            ("Fridays only","Monday through Friday","breakdown_day"),
            ("children","adults and children combined","breakdown_age"),
            ("adults","under eighteen","conflict_age"),
            ("teaching hospitals","rural hospitals","breakdown_setting"),
        ]:
            card = dict(title="Record",description=description)
            result = s.review(question,card,"accepted","semantic")
            self.assertEqual((result["block"],result["verdict"]),(tag,"held"))
            self.assertEqual(s.review(question,card,"accepted","none")["verdict"],"accepted")
            for v in ("invalid","uncertain","mismatch"):
                self.assertEqual(s.review(question,card,v,"semantic")["verdict"],v)
        card = dict(title="Care",description="People in the survey")
        result = s.review("children",card,"accepted","semantic")
        self.assertEqual(result["verdict"],"accepted")
        self.assertEqual(result["evidence"]["unknown"],["age"])
        self.assertEqual(s.review("children",card,"accepted","blanket")["verdict"],"held")
        self.assertEqual(p.assess("adults",dict(title="adults",description="survey"))["unknown"],[])
        self.assertEqual(p.assess("adults",dict(title="adults",description="children"))["hold"],["conflict_age"])

    def test_subject(self):
        self.assertEqual(p.subject("National 2025 30-day mortality after concussion?"),"concussion")
        self.assertEqual(p.subject("Death rate for injuries after injuries"),"injuries")
        self.assertIsNone(p.subject("Deaths after injuries or infection"))
        self.assertIsNone(p.subject("2025 national rate"))
        self.assertEqual(p.fallback("After Inflammation","inflammation mortality",None),"inflammation")
        self.assertEqual(p.fallback("After Inflammation","Inflammation","usual"),"usual")
        self.assertEqual(p.fallback("National 2025","first","usual"),"usual")
        self.assertEqual(p.fallback("Deaths after injury",None,"usual"),"injury")

    def test_routes(self):
        terms = ["injury mortality","mortality"]
        question = "Deaths after injury"
        for change, word in [(True,"injury"),(False,"mortality")]:
            for verdict in ("accepted","mismatch","skipped","held","uncertain","invalid"):
                fn = Mock(side_effect=[dict(verdict=verdict),dict(verdict="accepted")])
                steps = s.route(terms,question,change,fn)
                self.assertEqual([a.args[0] for a in fn.call_args_list],
                                 terms[:1] if verdict=="accepted" else [terms[0],word])
                self.assertEqual(steps[-1]["changed"],change and verdict!="accepted")
                self.assertEqual(steps[0]["slot"],0)
        self.assertEqual(s.route([None,None],question,False,Mock()),[])
        fn = Mock(return_value=dict(verdict="accepted"))
        self.assertEqual(s.route([None,None],question,True,fn)[0]["slot"],1)

    def test_capture(self):
        c = Mock()
        c.capture.side_effect = lambda site,e,f,terms:dict.fromkeys(terms,[])
        words = [str(i) for i in range(140)]
        self.assertEqual(len(s.capture.batch(c,"dkan",{},{},words)),140)
        self.assertEqual([len(x.args[-1]) for x in c.capture.call_args_list],[40,40,40,20])
        for bad in (words+["141"],words[:3]+["1"],[]):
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
            return dict(status="value",field="Score",rows=[2],value="3.8"),1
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
            for name, n in (("repeat",2),("fresh",0)):
                cell=result[name]["dkan"]["gemma"]
                self.assertEqual(cell["arms"]["original"]["supported"],n)
                self.assertEqual(cell["arms"]["original"]["starts"],16)
                self.assertEqual(cell["absent"]["semantic"]["starts"],12)
                self.assertEqual(cell["compatible"]["none"]["admitted"],16)
                self.assertEqual(cell["compatible"]["semantic"]["admitted"],16)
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

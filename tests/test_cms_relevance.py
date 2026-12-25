from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_relevance_score as score

s,p = score.s,score.p


class Relevance(TestCase):
    def test_design(self):
        self.assertEqual(s.schedule(1)[::-1],s.schedule(2))
        self.assertEqual(len(set(s.schedule(1))),48)
        self.assertEqual(len(s.TASKS),12)
        self.assertEqual(set(s.SEARCH),{"subject","slots"})

    def test_closed(self):
        for subject in p.VERDICTS:
            for geo in p.VERDICTS:
                v = p.decision(dict(subject=subject,geography=geo))
                self.assertEqual(v=="accepted",subject==geo=="match")
        for invalid in [None,{},dict(subject="match"),dict(subject="match",geography=True),
                        dict(subject="match",geography="match",extra=1)]:
            self.assertEqual(p.decision(invalid),"invalid")

    def test_amendment(self):
        ent = {"a":dict(description="Original"),"b":dict(description="No file")}
        out = p.descriptions(ent,{"a":(None,["Amount","Measure Name"],[["18","x"],["2","x"],["0","y"]])})
        self.assertEqual(out["a"]["description"],"Original Measures: x | y")
        self.assertEqual(out["b"],ent["b"])
        self.assertEqual(ent["a"]["description"],"Original")
        with self.assertRaises(EvidenceError):
            p.descriptions(ent,{"a":(None,["Measure Name"],[["z"*161]])})

    def job(self,key="oregon",arm="slots",wrong=False):
        ids = ["other" if wrong else s.TASKS[key].key]
        row = dict(first=dict(query="hospital"),retry=None,ids=ids,final=ids,method="none")
        return ("x","x","dkan",1,"gemma",key,arm,row,[dict(title="Hospital",description="verdict match",number=1,file=True)])

    def grade(self,verdict="accepted",right=True):
        return dict(choice=1,reused={},verdict=verdict,costs=dict(selection=1,verification=2,answer=3),
                    contract=True,factual=True,supported=right,cited=right)

    def test_gate(self):
        for v in ("uncertain","mismatch","invalid","accepted"):
            first,second = score.expand(self.job(),self.grade(v))
            self.assertTrue(first["supported"])
            self.assertEqual(second["supported"],v=="accepted")
            self.assertEqual(second["blocked"],v!="accepted")
            self.assertEqual(second["right"],v=="accepted")
            a,z = score.expand(self.job(wrong=True),self.grade(v,False))
            self.assertTrue(a["wrong"])
            self.assertEqual(z["wrong"],v=="accepted")
            self.assertFalse(z["supported"])
        a,z = score.expand(self.job("absent",wrong=True),self.grade("accepted",False))
        self.assertIsNone(z["supported"])
        self.assertTrue(z["wrong"])

    def test_verifier(self):
        job = self.job()
        key = s.TASKS["oregon"].key
        entries = {key:dict(title="original",description="old",file=None)}
        replies = [(dict(number=1),2),(dict(subject="match",geography="mismatch"),3),(None,4)]
        with patch.object(s.b,"ask",side_effect=replies) as ask:
            cache = {}
            out = score.run(job,entries,{},[],cache)
            ask.side_effect = [(dict(number=1),1)]
            other = score.run(job,entries,{},[],cache)
            self.assertEqual(other["reused"],dict(verification="x",answer="x"))
            self.assertEqual(other["costs"],dict(selection=1))
            self.assertEqual(ask.call_count,4)
            self.assertNotIn("number",ask.call_args_list[2].kwargs["dataset"])
        self.assertEqual(out["verdict"],"mismatch")
        check = ask.call_args_list[1]
        self.assertEqual(check.kwargs,dict(candidate=dict(title="Hospital",description="verdict match")))
        self.assertEqual(ask.call_args_list[2].kwargs["dataset"]["description"],"old")
        self.assertEqual(ask.call_args_list[2].args[3],s.b.ANSWER)
        self.assertEqual(out["costs"],dict(selection=2,verification=3,answer=4))

    def test_integrity(self):
        for change in [dict(choice=True),dict(choice=2),dict(costs={}),dict(verdict="skipped"),
                       dict(supported=False),dict(cited=False),dict(contract=False)]:
            with self.assertRaises(EvidenceError):
                list(score.expand(self.job(),self.grade()|change))
        with TemporaryDirectory() as d,patch.object(s,"ROOT",Path(d)):
            s.save("plan",{})
            with self.assertRaises(FileExistsError):
                s.save("plan",{})
            with patch.object(s,"freeze",return_value={"digest":"different"}),self.assertRaises(EvidenceError):
                s.initial()

    def test_shared(self):
        seen = {}
        job = self.job()
        grade = self.grade()
        score.check_reuse(job,grade,seen)
        changed = ("y",*job[1:])
        with self.assertRaises(EvidenceError):
            score.check_reuse(changed,grade,seen)
        changed[-1][0]["description"] += "!"
        shared = grade | dict(reused=dict(answer="x"))
        score.check_reuse(changed,shared,seen)
        with self.assertRaises(EvidenceError):
            score.check_reuse(changed,shared | dict(factual=False),seen)

    def test_pairs(self):
        from tools import cms_relevance_report as report
        rows = [dict(site="dkan",model="m",key=k,repeat=j,arm=a,
                     supported=a=="new",wrong=a=="original")
                for k,t in s.TASKS.items() if t.key for j in (1,2) for a in ("original","new")]
        for metric in ("wrong","supported"):
            self.assertEqual(report.compare(rows,"original","new",metric)["verdict"],"gain")
            self.assertEqual(report.compare(rows,"new","original",metric)["verdict"],"harm")
        rows[0]["supported"] = True
        rows[1]["supported"] = False
        self.assertEqual(report.compare(rows,"original","new","supported")["verdict"],"inconclusive")

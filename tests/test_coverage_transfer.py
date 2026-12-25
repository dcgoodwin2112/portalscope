from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from tools import coverage_report as report

s = report.run
policy, lab, q = s.policy, s.lab, s.q


class Coverage(TestCase):
    def setUp(self):
        self.tasks, self.entries, self.files, self.partners = q.cases.cases()
        self.t = self.tasks[0]
        self.good, self.bad = self.t.key, self.partners[0]

    def test_cases(self):
        self.assertEqual(len(self.tasks), 14)
        self.assertEqual(sorted(self.entries), [f"ps26-{i:04}" for i in range(201,217)])
        self.assertEqual(q.cases.schedule(1), q.cases.schedule(2)[::-1])
        self.assertEqual(len(set(q.cases.schedule(2))), 28)
        self.assertEqual(len(set(t.question for t in self.tasks.values())),14)
        self.assertEqual(q.cases.old.evidence(self.tasks,self.entries,self.files),
                         dict(enumerate([[2],[1]]*4+[[]]*6)))
        self.assertEqual(self.tasks[5].expected, "0")
        self.assertEqual(len(q.cases.old.PAIRS),8)
        self.assertNotEqual(q.cases.old.PAIRS,q.cases.PAIRS)
        with self.assertRaises(EvidenceError):
            q.cases.schedule(0)
        with self.assertRaises(EvidenceError):
            q.cases.schedule(3)

    def test_single_process(self):
        previous = lab.capture.q
        with patch.object(lab.capture, "capture", return_value={}) as fetch, lab.configured() as c:
            c.capture("dkan",{}, {}, ["term"]*70)
            self.assertEqual([len(x.args[-1]) for x in fetch.call_args_list], [40,30])
            with self.assertRaises(EvidenceError):
                c.capture("dkan",{}, {}, ["term"]*71)
        with self.assertRaises(ZeroDivisionError), lab.configured() as c:
            self.assertIs(c.q.collection,q.collection)
            self.assertIs(c.q.policy,s.p)
            self.assertEqual(c.ROOT,lab.RANKS)
            self.assertEqual(c.lab.NAME,"portalscope-coverage")
            self.assertEqual(c.lab.LAB,lab.LAB)
            self.assertEqual(len(c.catalogue("dkan")["dataset"]),16)
            with self.assertRaises(EvidenceError):
                c.capture("dkan", {}, {}, ["term"]*71)
            raise ZeroDivisionError
        self.assertIs(lab.capture.q,previous)
        self.assertEqual(lab.lab.NAME,"portalscope-unfamiliar")
        with patch.object(lab.lab.clone,"parked") as parked, patch.object(lab.lab.clone,"docker",return_value=b"running"):
            with self.assertRaises(EvidenceError), lab.separate():
                self.fail()
            parked.assert_called_once()

    def test_language(self):
        def check(question,text,level="National"):
            return policy.coverage("National 2025 "+question,dict(title="Rates - "+level,description=text))
        for question, text, expected in [
            ("readmissions","readmissions",None),
            ("rural","urban only, excluding all rural hospitals","setting"),
            ("urban","urban is excluded, rural only","setting"),
            ("all hospitals","rural hospitals","setting"),
            ("adults","all ages including adults","age"),
            ("adults","children and adults pooled","pooled_age"),
            ("adults","adults separately from children",None),
            ("children","combined for adults and children with separate figures",None),
            ("child","adults","age"), ("children","patients","unclear_age"),
            ("readmissions","unplanned visits","event"),
            ("deaths","mortality",None), ("rate","weekends","restricted_day"),
            ("rate","readmissions",None), ("weekday","weekend","day"),
            ("30-day mortality","deaths at 90 days","interval"),
            ("30-day mortality","deaths in 30 days",None),
        ]:
            self.assertEqual(check(question,text),expected,(question,text))
        self.assertEqual(check("rural","rural","State"),"geography")
        card = dict(title="Rates - National", description="urban")
        for verdict in ("mismatch","invalid","uncertain"):
            self.assertFalse(policy.admissible("urban",card,verdict,True))
        self.assertTrue(policy.admissible("rural",card,"accepted",False))
        self.assertFalse(policy.admissible("rural",card,"accepted",True))
        self.assertTrue(policy.admissible("urban",card,"accepted",True))

    def test_repair(self):
        def evaluate(raw, mode="scoped", screen=True):
            with patch.object(s,"decision",side_effect=[raw,"accepted"]) as fn, patch.object(
                    s,"select",return_value=1):
                result = s.evaluate(None,[],self.t,"epilepsy",[self.good],self.entries,self.files,s.p.first.frequencies(self.entries),mode,screen)
                self.assertEqual(fn.call_count, 2 if raw=="invalid" and mode else 1)
                self.assertEqual(fn.call_args.args[-1], mode if fn.call_count==2 else "verify")
                return result
        for raw in ("mismatch","uncertain","accepted"):
            self.assertEqual(evaluate(raw)["verdict"],raw)
        self.assertEqual(evaluate("invalid",None)["fixed"],"invalid")
        self.assertEqual(evaluate("invalid")["verdict"],"accepted")
        self.entries[self.good]["description"] = "Urban hospitals only. Patients readmitted after epilepsy."
        self.assertEqual(evaluate("accepted")["block"],"setting")
        self.assertEqual(evaluate("accepted",screen=False)["verdict"],"accepted")
        self.assertIsNone(evaluate("mismatch")["block"])

    def test_recovery(self):
        terms = ["a","b"]
        qn = "readmissions"
        held = dict(verdict="held",block="setting",proposed="x")
        accepted = dict(verdict="accepted",block=None,proposed="y")
        no = dict(verdict="mismatch",block=None,proposed="z")
        for steps,retry,status in [([accepted],True,"unused"), ([no,no],True,"unused"),
                                   ([held,accepted],True,"unused"), ([held,no],False,"unused"),
                                   ([held,no,accepted],True,"accepted")]:
            fn = Mock(side_effect=steps)
            self.assertEqual(s.route(terms,qn,fn,retry),(steps,status))
            self.assertEqual([c.args[0] for c in fn.call_args_list],["a","b","readmissions"][:len(steps)])
        self.assertEqual(s.route([None,qn], qn, Mock(return_value=held),True),([held],"no_new_term"))
        steps,status = s.route(terms,qn,Mock(side_effect=[held,no,accepted | dict(proposed="x")]), True)
        self.assertEqual((status,steps[-1]["block"]),("held","previous"))

    def test_cache(self):
        with TemporaryDirectory() as tmp, patch.object(s,"ROOT",Path(tmp).resolve()):
            fn = Mock(return_value=("invalid",4))
            calls = s.Calls(True)
            for stage in ("verify","verify","forced_original"):
                self.assertEqual(calls.use(stage, [1],fn),"invalid")
            self.assertEqual(fn.call_count,2)
            with self.assertRaises(EvidenceError):
                s.Calls(True).use("verify",[1],fn)
            self.assertEqual(s.Calls(False).use("verify",[1],fn),"invalid")
            self.assertEqual(fn.call_count,2)
            with patch.object(s,"CAP",2), self.assertRaises(EvidenceError):
                calls.use("order",[1],fn)
            for v in (True,0,-1):
                with self.assertRaises(EvidenceError):
                    calls.use("read",[v],lambda:(None,v))

    def test_assignment_direction(self):
        def control(matches):
            verdict = "accepted" if matches else "mismatch"
            return dict(match=matches, reason=None if matches else "setting",
                        check=dict(original=verdict,scoped=verdict),
                        admitted={a:matches for a in ("original","prompt","rule","combined")})
        rows = [dict(controls=[control(i%2==0),control(i%2==1)]) for i in range(16)]
        self.assertEqual(report.assigned(rows,True)["combined"]["admitted"],16)
        self.assertEqual(report.assigned(rows,False)["combined"]["admitted"],0)
        self.assertEqual(report.assigned(rows,False)["holds"],{"setting":16})

    def test_complete_replay(self):
        cited = q.cases.old.evidence(self.tasks,self.entries,self.files)
        data = self.tasks,self.entries,self.files,self.partners,cited
        work = {(j,m,i):["heart",None] for j in (1,2) for m,i in q.cases.schedule(j)}
        words = {"heart"} | {s.p.keyword(t.question,[]) for t in self.tasks.values()} - {None}
        ranking = {w:[self.good,self.bad] for w in words}
        ranks = {k:ranking for k in s.b.BLOCKS}
        seen = []
        def ask(model,t,prompt,tool,**kwargs):
            name = tool["name"]
            if name in ("verify","repair"):
                self.assertEqual(set(kwargs["candidate"]),{"title","description"})
                self.assertFalse(t.key)
                if name == "verify":
                    return None,1
                seen.append(prompt)
                return dict(verdict="accepted" if prompt == policy.PROMPT else "mismatch"),1
            if name == "read":
                return dict(number=1),1
            self.assertEqual(name,"answer")
            return dict(status="value",field="Score",rows=[2],value="3.8"),1
        with TemporaryDirectory() as tmp, patch.object(s,"ROOT",Path(tmp).resolve()/"trial"), patch.object(
                q,"generate",return_value=(work,112)), patch.object(lab,"verify",return_value=ranks), patch.object(
                q,"collection",return_value=data), patch.object(s.b,"ask",ask),patch.object(s,"seal",return_value={}):
            rows,calls,cost = s.collect(True)
            with patch.object(s.b,"ask",side_effect=AssertionError):
                self.assertEqual((rows,calls,cost),s.collect())
            self.assertTrue((s.ROOT.parent/"trial-started.json").exists())
            with self.assertRaises(EvidenceError):
                s.collect(True)
            extra = s.ROOT/"extra"
            extra.touch()
            with self.assertRaises(EvidenceError):
                s.collect()
            extra.unlink()
            (s.ROOT/"closed.json").write_text("{}")
            with self.assertRaises(EvidenceError):
                s.collect()
            self.assertEqual(len(rows),112)
            self.assertEqual(set(seen),set(s.PROMPTS.values()))
            self.assertEqual(sum(k.startswith("forced_scoped-") for k in calls),128)
            self.assertEqual(sum(k.startswith("order-") for k in calls),128)
            info = report.report(rows,calls,cost)
            cell = info["dkan"][rows[0]["model"]]
            self.assertEqual(cell["compatible"]["n"],16)
            self.assertEqual(cell["compatible"]["prompt"]["added"],16)
            self.assertNotEqual(cell["compatible"]["holds"],cell["competing"]["holds"])
            self.assertEqual(cell["competing"]["original"]["admitted"],0)
            self.assertEqual(cell["order"]["wrongFirst"]["wrong"],16)
            self.assertEqual(cell["order"]["rightFirst"]["right"],16)
            self.assertEqual(cell["arms"]["prompt"]["gained"],2)
            self.assertEqual(cell["arms"]["original"]["supported"],0)
            self.assertEqual(cell["absent"]["combined"]["starts"],12)
            self.assertEqual(cell["arms"]["prompt"]["visible"],2)
            self.assertEqual(cell["arms"]["prompt"]["offeredTogether"],2)
            self.assertEqual(cell["arms"]["original"]["malformed"],16)
            with self.assertRaises(EvidenceError):
                report.report(rows[:-1]+rows[:1],calls,cost)
            with self.assertRaises(EvidenceError):
                ranking.clear()
                s.collect()

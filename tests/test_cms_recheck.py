from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_recheck_report as report

s = report.run
p = s.policy


class Recheck(TestCase):
    def test_conflicts(self):
        question = "How many heart failure readmissions occurred in Virginia (VA)?"
        card = dict(title="Inpatient Psychiatric Facility Data - State",
                    description="Readmissions, including heart failure and pneumonia.")
        self.assertEqual(p.conflict(question, card), "restricted")
        self.assertIsNone(p.conflict(question.replace("heart", "psychiatric facility heart"), card))
        self.assertIsNone(p.conflict(question, card | dict(description="All hospitals including every outcome.")))
        self.assertIsNone(p.conflict(question, card | dict(description="All hospitals including psychiatric facilities.")))
        self.assertIsNone(p.conflict(question, card | dict(description="Readmissions including psychiatric facilities.")))
        self.assertEqual(p.conflict(question, card | dict(title="Returns - National")), "level")
        self.assertFalse(p.eligible(question, card | dict(title="All hospitals")))
        self.assertTrue(p.eligible(question, card | dict(title="Returns - State")))
        self.assertEqual(p.conflict("What was the national rate of unplanned visits?",
                                    dict(title="Care - National", description="Follow-up rates.")), "warning")
        self.assertEqual(p.conflict("How many national knee procedures?",
                                    dict(title="Hip - National", description="")), "procedure")

    def test_term(self):
        self.assertEqual(p.keyword("Postoperative respiratory failure", ["hospital"]), "complications")
        self.assertIsNone(p.keyword("Postoperative respiratory failure", ["COMPLICATIONS", "heart"]))
        self.assertIsNone(p.keyword("Mortality and readmissions", []))
        self.assertIsNone(p.keyword("Waiting time", []))
        self.assertIsNone(p.keyword("Hospital outcomes", []))

    def test_branches(self):
        checks = {"repeat":"invalid", "evidence":"accepted"}
        for ok in (True, False):
            a = p.decide("uncertain", None, ok, checks, False)
            self.assertEqual(set(a), set(p.ARMS))
            self.assertEqual(a["admit"], "proposal")
            for k in ("original","repeat","search","hold","repeat_search"):
                self.assertIsNone(a[k])
            for k in ("screen","screen_search","evidence","evidence_search"):
                self.assertEqual(a[k], "proposal" if ok else None)
        for ok in (True, False):
            a = p.decide("accepted", "level", False, {}, ok)
            self.assertIsNone(a["hold"])
            for k in ("original", *p.CHECKS):
                self.assertEqual(a[k], "original")
            for k in ("search","screen_search","repeat_search","evidence_search"):
                self.assertEqual(a[k], "replacement" if ok else None)
        self.assertEqual(set(p.decide("accepted", None, True, {}, False).values()), {"original"})
        for verdict in ("invalid","mismatch","skipped"):
            self.assertEqual(set(p.decide(verdict, "level", True, {}, True).values()), {None})

    def test_answer(self):
        task = s.q.TASKS["vahfr"]
        grade = {"supported":False,"contract":False}
        result = s.grade(task, task.key, {}, grade)
        self.assertEqual(result, dict(right=True, wrong=False, supported=False, reader=True,
                                      fileless=True, invalid=True))
        self.assertFalse(s.grade(task, task.key, {task.key:1}, grade)["reader"])
        self.assertFalse(s.grade(task, "wrong", {}, grade)["reader"])
        self.assertTrue(s.grade(task, "wrong", {}, grade)["wrong"])
        self.assertFalse(any(s.grade(task, None, {}, None).values()))
        with self.assertRaises(EvidenceError):
            s.grade(task, "wrong", {}, {"supported":True,"contract":True})

    def test_retry(self):
        task = s.q.TASKS["usvisit"]
        history = [dict(term="care", proposed="old"), dict(term="test", proposed="held")]
        cards = {k:dict(title="Visits - National", description="Unplanned colonoscopy visits.")
                 for k in ["held", "old", task.key]}
        def run(choice, candidate, ids=None, term="visits", verdict="accepted"):
            ids = list(cards) if ids is None else ids
            with patch.object(s.prior.previous,"attempt",return_value=dict(choice=choice, proposed=candidate)), \
                    patch.object(s.prior, "evaluate", return_value=dict(verdict=verdict)) as evaluate:
                info, selected = s.retry(None, [], task, history, {term:ids}, cards, {}, {}, "broad")
                if candidate:
                    self.assertEqual(evaluate.call_args.args[0], "broad")
                self.assertEqual(info["visible"], task.key in ids)
                self.assertEqual(selected is not None, info["status"] == "accepted")
                return info["status"]
        self.assertEqual(run(3, task.key), "accepted")
        self.assertEqual(run(3, task.key, verdict="uncertain"), "uncertain")
        self.assertEqual(run(1, "held"), "held")
        self.assertEqual(run(2, "old"), "held")
        self.assertEqual(run(0, None), "declined")
        self.assertEqual(run(None, None), "invalid_choice")
        self.assertEqual(run(None, None, []), "empty")
        with self.assertRaises(EvidenceError):
            run(3, task.key, term="other")
        cards[task.key]["title"] = "Visits - State"
        self.assertEqual(run(3, task.key), "held")
        history[0]["term"] = "visits"
        info, selected = s.retry(None, [], task, history, {}, cards, {}, {}, "rescue")
        self.assertEqual(info["status"], "no_new_term")
        self.assertIsNone(selected)

    def test_receipts(self):
        seen = []
        def ask(model, task, prompt, tool, **kw):
            self.assertEqual(set(kw), {"candidate"})
            self.assertEqual(set(kw["candidate"]), {"title","description"})
            self.assertFalse(task.key)
            seen.append(prompt)
            return (dict(subject="match", geography="match") if prompt == p.EVIDENCE else None), 3
        def run(calls,j):
            return s.checks(calls, ["dkan", j, "oss", "x"], "Question?",
                            {"title":"Name","description":"Text","key":"hidden","file":True})
        with TemporaryDirectory() as tmp, patch.object(s, "ROOT", Path(tmp).resolve()), patch.object(s.b, "ask", ask):
            calls = s.Calls(True)
            for j in (1,2):
                expected = {"repeat":"invalid", "evidence":"accepted"}
                self.assertEqual(run(calls,j),expected)
                self.assertEqual(run(calls,j),expected)
                self.assertEqual(run(s.Calls(False),j),expected)
            self.assertEqual(seen, [p.control.SCOPE,p.EVIDENCE,p.EVIDENCE,p.control.SCOPE])
            self.assertEqual(len(calls.data),4)
            with self.assertRaises(EvidenceError):
                run(s.Calls(True),1)
            with patch.object(s,"CAP",4), self.assertRaises(EvidenceError):
                calls.use("answer", [5], Mock())
            with patch.object(s,"get",return_value=dict(value="accepted",tokens=True)), self.assertRaises(EvidenceError):
                run(s.Calls(False),1)
            with patch.object(s,"get",return_value=dict(value="ok",tokens=1)), self.assertRaises(EvidenceError):
                run(s.Calls(False),1)

    def test_counts(self):
        no = s.grade(s.q.TASKS["usvisit"], None, {}, None)
        right = dict(no, right=True, supported=True, reader=True)
        wrong = dict(no, wrong=True)
        def count(x, y):
            return report.totals([dict(results=dict(original=x,search=y))],"search")
        gain = count(wrong,right)
        self.assertEqual([gain[k] for k in ("avoided","recovered","gained")], [1,1,1])
        loss = count(right,wrong)
        self.assertEqual([loss[k] for k in ("newWrong","lostRight","lost")], [1,1,1])
        self.assertEqual(count(wrong,no)["none"],1)
        with self.assertRaises(EvidenceError):
            count(no,dict(wrong,right=True))
        with self.assertRaises(EvidenceError):
            count(no,dict(no,reader=True))
        with self.assertRaises(EvidenceError):
            count(no,dict(right,reader=False))
        rows = [dict(match=i<16, accepted=dict(evidence=i<8 or i==16),
                     check=dict(evidence="invalid" if i==17 else "uncertain")) for i in range(32)]
        self.assertEqual(report.panel(rows, "evidence"),
                         dict(right=8, wrong=1, invalid=1, held=14, correct=22))
        with self.assertRaises(EvidenceError):
            report.report([], [], {})

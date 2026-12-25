"""Pairing and provenance checks for suitability and measured performance."""
from types import SimpleNamespace
import unittest

from opendata_agent_check.workspace import performance as p


class Performance(unittest.TestCase):
    def test_order(self):
        start = dict(started="2026-01-01T00:00:00Z", elapsed=5)
        end = dict(started="2026-01-01T00:00:06Z")
        finished = "2026-01-01T00:00:04Z"
        p._finished_before(start, end, finished)
        with self.assertRaises(ValueError):
            p._finished_before(start, end, end["started"])
        for changed in (dict(elapsed=6), dict(elapsed=-1), dict(elapsed=True), dict(started="bad"),
                        dict(started="2026-01-01T00:00:00+02:00")):
            with self.assertRaises(ValueError):
                p._finished_before(start | changed, end, finished)

    def test_pairs(self):
        def tasks(outcomes, fingerprint="verified"):
            return dict(questions=[dict(id="q", status="asked", fingerprint=fingerprint)],
                        trials=[dict(question="q", condition="fetch", attempt=i, outcome=o)
                                for i,o in enumerate(outcomes,1)])
        question = SimpleNamespace(id="q", fingerprint="verified", template="row-count",
                                   inputs=dict(dataset="ds", resource="csv"))
        left = tasks(["wrong", "correct", "correct", "no-answer"])
        def rows(right, selected=("q",)):
            return p._question_rows([question], selected, {("ds","csv"):"csv"}, left, right,
                                    ["fetch","fetch-guided"], 4)
        right = tasks(["correct","no-answer","error","no-answer"])
        results = rows(right)
        a,b = results[0]["methods"]
        self.assertTrue(results[0]["verified"])
        self.assertEqual(a, dict(method="Direct", planned=4, matched=3, before=1, after=1, gained=1, lost=1))
        self.assertEqual(b["matched"], 0)
        self.assertEqual(p._totals(results,[a,b]), [a,b])
        with self.assertRaises(ValueError):
            p._totals(results,[a | dict(matched=4),b])
        stale = rows(tasks(["correct"], "changed"))[0]
        self.assertFalse(stale["verified"])
        self.assertEqual(stale["methods"][0]["matched"], 0)
        with self.assertRaises(ValueError):
            rows(right, ["q","unknown"])
        question.inputs["dataset"] = "other"
        with self.assertRaises(ValueError):
            rows(right)
        question.inputs["dataset"] = "ds"
        question.template = p.questions.HAND
        with self.assertRaises(ValueError):
            rows(right)

    def test_coverage(self):
        task = dict(questions=[dict(id="q", status="asked", fingerprint="ok")],
                    trials=[dict(question="q", condition="fetch", attempt=n, outcome=o)
                            for n,o in enumerate(["correct","no-answer","limit"],1)])
        def check():
            return p._coverage(task,"fetch",{"q":"ok"},4)
        self.assertEqual(check(),dict(correct=1,completed=2,limited=1,other=1))
        task["questions"][0]["fingerprint"] = "stale"
        self.assertEqual(check(),dict(correct=0,completed=0,limited=0,other=4))
        task["trials"][2]["attempt"] = 1
        with self.assertRaises(ValueError):
            check()
        task["trials"][2]["attempt"] = 5
        with self.assertRaises(ValueError):
            check()

    def test_population(self):
        other = dict(questions=[], state="supported", before=dict(state="unknown"))
        tested = dict(questions=[1], state="contradicted", before=dict(state="contradicted"))
        self.assertEqual(p._tested([other]*9+[tested]),dict(count=1, before=0, after=0))

    def test_delivery(self):
        from unittest.mock import patch
        record = dict(view=dict(questions=[dict(id="other"),dict(id="q")]))
        trial = dict(condition="fetch", question="q", attempt=2, outcome="wrong")
        item = dict(trial=1, question=2, method="fetch", attempt=2, status="not-seen", unmeasured=0)
        key = ("q","fetch",2)
        def observed():
            with patch.object(p.targets,"summary",return_value=dict(trials=[item])):
                return p._delivery(record,dict(trials=[trial]))
        self.assertEqual(observed(), {key:dict(status="not-seen", outcome="wrong")})
        item.update(unmeasured=1)
        self.assertEqual(observed()[key]["status"],"unknown")
        item.update(status="row")
        self.assertEqual(observed()[key]["status"],"row")
        item.update(status="value")
        self.assertEqual(observed()[key]["status"],"value")
        for n in (0,2):
            item.update(trial=n)
            self.assertEqual(observed(), {})
        item.update(trial=1)
        trial.update(attempt=1)
        self.assertEqual(observed(),{})

    def test_confirmed_delivery(self):
        from .test_target_rows import Targets
        example = Targets()
        example.setUp()
        record = example.record()
        tasks = record["view"]["tasks"]
        tasks["trials"][0]["outcome"] = "wrong"
        self.assertEqual(p._delivery(record,tasks), {("q","fetch",1):dict(status="row",outcome="wrong")})
        record["view"]["journeys"][0]["calls"][0]["shown"] = False
        self.assertEqual(p._delivery(record,tasks)[("q","fetch",1)]["status"],"unknown")
        path = record["view"]["journeys"][0]
        for n in (0,2):
            path["number"] = n
            self.assertEqual(p._delivery(record,tasks), {})
        path["number"] = 1
        call = path["calls"][0]
        call.update(shown=True, targetState="unexpected")
        self.assertEqual(p._delivery(record,tasks)[("q","fetch",1)]["status"],"unknown")
        path["calls"].append(dict(call, call=2, requests=[3]))
        record["requests"].append(dict(record["requests"][0], seq=3))
        tasks["trials"][0]["tool_calls"] = 2
        for first, second in (("value","not-seen"), ("not-seen","value")):
            path["calls"][0]["targetState"] = first
            path["calls"][1]["targetState"] = second
            self.assertEqual(p._delivery(record,tasks), {("q","fetch",1):dict(status="value",outcome="wrong")})

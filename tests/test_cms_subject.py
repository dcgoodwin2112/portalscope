from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_subject as study

q = study.q
c = study.capture
b = study.b


class SearchTests(TestCase):
    def test_design(self):
        self.assertEqual(len(set(q.schedule(1))), 72)
        self.assertEqual(q.schedule(2), q.schedule(1)[::-1])
        self.assertEqual(c.prefixes("A rare Example word"), ["A","A rare","A rare Example"])
        self.assertEqual(c.prefixes("Just two"), [])
        with self.assertRaises(EvidenceError):
            c.prefixes("x OR y")

    def test_budget(self):
        # Each plain slot contributes <= 3 more queries than the other arms.
        jobs = q.schedule(1)
        terms = 1 + 2*len(jobs) + 3*sum(arm == "plain" for _,_,arm in jobs)
        self.assertEqual(2*terms,434)

    def test_prompt(self):
        task = b.TASKS["spending"]
        with patch.object(b,"ask",return_value=(dict(query="one two three four"),12)) as ask:
            base = None
            for arm in q.ARMS:
                result = q.proposal("gemma",task,arm)
                message = ask.call_args.args[2]
                if arm == "plain":
                    base = message
                self.assertEqual(message.split(q.SHORT)[0],base)
                self.assertEqual(q.SHORT in message, arm != "plain")
                self.assertEqual(q.TOPIC in message, arm == "subject")
                self.assertEqual(result["query"],"one two three four")
                self.assertIsNone(q.proposal("gemma",task,arm,result)["query"])
        with patch.object(b,"ask",return_value=(dict(query="A & B"),5)):
            self.assertIsNone(q.proposal("oss",task,"subject")["query"])

    def test_cache(self):
        first = c.Index("dkan",{}, {})
        with patch.object(b,"Portal") as portal:
            portal.return_value.search.side_effect = [["A"],["B"]]
            self.assertEqual(first.search("Name"),["A"])
            self.assertEqual(first.search("Name"),["A"])
            self.assertEqual(portal.return_value.search.call_count, 1)
            with self.assertRaises(EvidenceError):
                first.confirm()

    def test_retry(self):
        first = dict(query="medicare spending Score", tokens=2)
        retry = dict(query="Spending",tokens=4)
        def call(i, lookup, prev=None):
            return c.paired(i,"oss","spending","plain",first,lookup,prev)
        with patch.object(q,"proposal",return_value=retry) as ask, patch.object(q,"save"), patch.object(q,"get",return_value=retry):
            one = call(0,lambda term: ["A"] if term=="Spending" else [])
            self.assertEqual(one["final"], ["A"])
            two = call(1,lambda term: [],one)
            self.assertEqual(two["retry"],retry)
            three = call(1,lambda term:["wrong"],one)
            self.assertIsNone(three["retry"])
            self.assertEqual(ask.call_count,1)
            self.assertEqual(len(one["sweep"]),3)

    def test_validation(self):
        first = dict(query="hospital",tokens=1)
        row = dict(first=first, retry=None, ids=["x"],final=["x"],sweep=[])
        with patch.object(q,"get",return_value=first):
            study.validate(1,"x-short",row,{"x":{}})
            for change in (dict(final=[]),dict(ids=[]),dict(final=["y"]),dict(sweep=[[]]),
                           dict(ids=["x","x"],final=["x","x"]),dict(retry=first)):
                with self.assertRaises(EvidenceError):
                    study.validate(1,"x-short",row|change,{"x":{}})
        view = study.View({}, {}, row)
        with self.assertRaises(EvidenceError):
            view.search("guess")

    def test_reuse(self):
        a = dict(first=dict(query="test"), retry=None, final=["a","b"])
        data = {"gemma-survey-"+arm:a.copy() for arm in q.ARMS}
        data["gemma-survey-short"]["final"] = ["b","a"]
        data["gemma-survey-subject"]["first"] = dict(query="another")
        with patch.object(c,"closed",return_value={"paths":data}), patch.object(study,"validate"), \
                patch.object(q,"schedule",return_value=[("gemma","survey",arm) for arm in q.ARMS]):
            records = list(study.jobs({}))
            self.assertEqual(len(set(row[1] for row in records)),6)
            self.assertEqual(records[0][1],records[3][1])

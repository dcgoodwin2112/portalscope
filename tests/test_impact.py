"""Matched source tests reject drift and account for every scheduled slot."""
from copy import deepcopy
import unittest

from opendata_agent_check.workspace import impact, source_choice
from opendata_agent_check.workspace.engine import Problem
from tools import source_schedule


class Matching(unittest.TestCase):
    def setUp(self):
        self.plan = source_schedule.manifest({})
        self.plan["groups"] = self.plan["groups"][:1]
        self.records = {}
        for arm, seq in self.plan["groups"][0].items():
            for offset, ids in enumerate(seq):
                for block in range(4):
                    key = ids[block] = f"{len(self.records):016x}"
                    settings = dict(model="local-test", protocol=source_choice.ROTATED, rotation=offset+1,
                                    url="https://example.org", dataset=arm+"0", resource=arm+"0",
                                    question=arm, budget=100, interval=1)
                    changed = arm=="edit" and block in (1,2)
                    records = [dict(key=arm+str(n), resource=arm+str(n), rows=9, data="a", context="b",
                                    card=dict(dataset=self.plan["titles"][n][int(changed)] if n<2 else str(n),
                                              table="table",description="description")) for n in range(4)]
                    good = changed and offset in (0,1)
                    score = dict(source=good, receipt=good, factual=True, format=True, supported=good)
                    view = dict(records=records[offset:]+records[:offset], score=score, platform="ckan",
                                complete=True, started=True, size=4)
                    view["proof"] = source_choice.seal(key,settings,view)
                    self.records[key] = dict(started=str(block),kind="source",state="finished",settings=settings,view=view,id=key)

    def assess(self):
        return impact.assess(self,self.plan)["groups"][0]

    def test_gain(self):
        g = self.assess()
        self.assertEqual((g["decision"],g["threshold"]),("benefit",1))
        pair = g["edit"]["metrics"]["supported"]["pairs"][1]
        self.assertEqual(pair,dict(gained=[1,2], lost=[], net=2))
        self.assertEqual(g["edit"]["metrics"]["unsupportedCorrect"]["totals"],[4,2,2,4])
        self.assertEqual(g["control"]["assigned"],16)

    def test_structured(self):
        for n,(key,row) in enumerate(self.records.items()):
            row["settings"].update(method="structured",protocol=source_choice.STRUCTURED)
            row["view"]["proof"] = source_choice.seal(key,row["settings"],row["view"])
            if not n:
                self.assertEqual(self.assess()["decision"],"incomparable")
        g = self.assess()
        self.assertEqual((g["method"],g["decision"]),("structured","benefit"))
        self.assertIn("structured"," ".join(impact.lines(impact.assess(self,self.plan))))

    def test_mixed_methods(self):
        group = deepcopy(self.plan["groups"][0])
        for matrix in group.values():
            for ids in matrix:
                for i,key in enumerate(ids):
                    new = ids[i] = f"{len(self.records):016x}"
                    row = self.records[new] = deepcopy(self.records[key])
                    row["id"] = new
                    row["settings"].update(method="structured",protocol=source_choice.STRUCTURED)
                    row["view"]["proof"] = source_choice.seal(new,row["settings"],row["view"])
        self.plan["groups"].append(group)
        with self.assertRaisesRegex(Problem,"one source method"):
            self.assess()

    def test_drift(self):
        initial = deepcopy(self.records)
        for field in ("data","context","rows","key","resource","table","description","dataset","rotation","question","url","model"):
            with self.subTest(field=field):
                self.records = deepcopy(initial)
                row = list(self.records.values())[1]
                item = row["view"]["records"][0]
                holder = item if field in item else item["card"] if field in item["card"] else row["settings"]
                holder[field] = "different"
                row["view"]["proof"] = source_choice.seal(row["id"],row["settings"],row["view"])
                self.assertEqual(self.assess()["decision"],"incomparable")

    def test_gate(self):
        def metric(totals):
            return impact.tally([[dict(score=dict(supported=n<t)) for t in totals] for n in range(4)],"supported")
        unchanged = metric([1]*4)
        self.assertEqual(impact.verdict(metric([0,4,4,2]),unchanged),("inconclusive",2))
        self.assertEqual(impact.verdict(metric([1,2,2,1]),unchanged),("inconclusive",1))
        self.assertEqual(impact.verdict(metric([0,2,2,0]),metric([1,1,3,3])),("inconclusive",2))
        self.assertEqual(impact.verdict(metric([3,1,1,3]),unchanged),("harm",1))
        self.assertEqual(impact.verdict(metric([1,2,2,1]),metric([0,1,1,0])),("inconclusive",1))
        self.assertEqual(impact.verdict(metric([1,3,2,2]),unchanged),("inconclusive",1))
        self.assertEqual(impact.verdict(metric([1,2,3,1]),unchanged),("inconclusive",1))

    def test_missing(self):
        del self.records[next(iter(self.records))]
        self.assertEqual(impact.assess(self,self.plan)["decision"],"incomparable")
        g = self.assess()
        self.assertEqual(g["decision"],"incomparable")
        self.assertEqual((g["edit"]["graded"],g["edit"]["assigned"]),(15,16))
        self.plan["groups"] *= 2
        with self.assertRaises(Problem):
            self.assess()

    def test_protocol(self):
        self.assertEqual(len(source_schedule.schedule()),128)
        self.assertEqual(source_schedule.contract(),"0a46e1f26fdebda101ed55e6dc2f00a5a0fc98c469a98af85fbdad430198c351")
        obj = source_choice.FixedModel(None,"test")
        request = obj._request("test",[],[],2048)
        self.assertEqual((request["temperature"],request["seed"]),(0,41))

    def test_incomplete(self):
        row = next(iter(self.records.values()))
        row.update(state="failed",view=dict(started=True,written=2,tokens=23))
        g = self.assess()
        self.assertEqual(g["decision"],"incomparable")
        self.assertEqual([g["edit"][k] for k in ("requests","tokens","started","graded","uncertain")],[2,23,16,15,1])
        row["view"]["tokens"]="untrusted"
        self.assertEqual(self.assess()["edit"]["tokens"],0)

    def test_control_and_order(self):
        r = list(self.records.values())
        r[0]["started"] = "9"
        self.assertEqual(self.assess()["decision"],"incomparable")
        r[0]["started"] = "0"
        r[0]["view"]["size"]=3
        self.assertEqual(self.assess()["decision"],"incomparable")
        self.assertEqual(self.assess()["edit"]["uncertain"],1)
        self.plan["titles"][0][1] = self.plan["titles"][1][1]
        with self.assertRaises(Problem):
            self.assess()

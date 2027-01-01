"""Matched source tests reject drift and account for every scheduled slot."""
from copy import deepcopy
import unittest

from opendata_agent_check.workspace import source_choice
from tools import source_impact as impact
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

    def populate(self, size=4):
        for arm,matrix in self.plan["groups"][0].items():
            del matrix[size:]
            for rotation,ids in enumerate(matrix):
                for key in ids:
                    row = self.records[key]
                    v = row["view"]
                    base = impact.canonical(v,rotation+1)[:size]
                    target = (-rotation)%size + 1
                    v.update(records=base[rotation:]+base[:rotation],size=size,target=target)
                    self.mark(key,"good" if target==1 else "other")

    def mark(self, key, status):
        row = self.records[key]
        v = row["view"]
        p = v["target"]
        stage = {"blocked":"start","no-read":"catalogue"}.get(status,"answer")
        hit = status in ("good","wrong-count","wrong-format")
        chosen = p if hit else p%v["size"]+1 if stage=="answer" else None
        v.update(stage=stage,chosen=chosen,delivered=stage=="answer",
                 score=dict(source=hit,receipt=hit,supported=status=="good",
                            factual=status!="wrong-count",format=status!="wrong-format"))
        v["proof"] = source_choice.seal(key,row["settings"],v)

    def test_asymmetric(self):
        self.populate()
        ids = self.plan["groups"][0]["edit"][1]
        self.mark(ids[1],"good")
        self.mark(ids[3],"good")
        decision = impact.assess(self, self.plan)
        self.assertIn("## " + impact.DECISIONS[decision["decision"]], impact.lines(decision))
        d = self.assess()["edit"]["discovery"]
        self.assertEqual([(v["gained"],v["lost"]) for v in d["pairs"]],[(1,0),(0,1)])
        row = self.records[ids[1]]
        v = row["view"]
        for change in (dict(stage="invalid",delivered=False,chosen=None),
                       dict(chosen=None,stage="catalogue",delivered=True),
                       dict(chosen=0),dict(chosen=False),dict(chosen=1.0)):
            candidate = v|change|dict(score=dict(source=False,receipt=False,factual=True,format=True,supported=False))
            self.assertFalse(source_choice.reviewable(candidate,("edit0","edit0")))
        self.assertFalse(source_choice.reviewable(v,("edit0","edit1")))
        missed = v | dict(score=v["score"] | dict(receipt=False,supported=False))
        self.assertFalse(source_choice.reviewable(missed,("edit0","edit0")))
        for field in ("records","score","target"):
            self.assertFalse(source_choice.reviewable(v|{field:None},("edit0","edit0")))

    def test_positions(self):
        self.populate()
        g = self.assess()
        d = g["edit"]["discovery"]
        self.assertIn("Early and late",d["guidance"])
        self.assertEqual((d["positions"]["early"]["chosen"],d["positions"]["late"]["chosen"]),(4,0))
        self.assertEqual(d["positions"]["middle"]["assigned"],0)
        self.assertEqual((d["assigned"],d["wrongTable"],d["supported"]),(16,12,4))
        # The second rotation has its target last. Pair A2 with B2 in that order.
        matrix = self.plan["groups"][0]["edit"]
        for ids,statuses in zip(matrix,[
                ("good","other","good","other"), ("other","good","blocked","good"),
                ("wrong-count","wrong-format","no-read","other"), ("blocked","good","other","good")]):
            for key,status in zip(ids,statuses):
                self.mark(key,status)
        g = self.assess()
        d = g["edit"]["discovery"]
        self.assertEqual([d[k] for k in ("assigned","shown","beforeEntry","noRead","wrongTable","answerMiss","supported")],
                         [16,14,2,1,5,2,6])
        self.assertEqual(d["pairs"],[dict(assigned=4,shownBoth=3,gained=1,lost=1)]*2)
        self.assertEqual(d["positions"]["late"]["chosen"],4)
        self.assertEqual(d["positions"]["late"]["comparison"],dict(chosen=2,shown=3))
        self.assertEqual(d["positions"]["early"]["shown"],7)
        self.assertIn("Some pairs",d["guidance"])
        report = " ".join(impact.lines(impact.assess(self,self.plan)))
        self.assertIn("both catalogues shown in 3 of 4 pairs",report)
        self.assertIn("target chosen 4 of 7 shown",report)
        self.assertNotIn(self.plan["titles"][0][0],report)
        self.assertEqual(g["control"]["discovery"]["supported"],4)

    def test_middle(self):
        self.populate(3)
        d = self.assess()["edit"]["discovery"]
        self.assertEqual([v["assigned"] for v in d["positions"].values()],[4,4,4])
        self.assertEqual([v["chosen"] for v in d["positions"].values()],[4,0,0])
        self.assertIn("Middle · target chosen 0 of 4", " ".join(impact.diagnostic_lines(d)))

    def test_untested(self):
        self.populate()
        matrix = self.plan["groups"][0]["edit"]
        for status,message in [("blocked","No pair"),("no-read","rejected reads"),("other","competing tables"),
                               ("wrong-format","answer format"),("good","no room")]:
            for ids in matrix:
                for key in ids:
                    self.mark(key,status)
            self.assertIn(message,self.assess()["edit"]["discovery"]["guidance"])

    def test_invalid_history(self):
        self.populate()
        ids = self.plan["groups"][0]["control"][0]
        for change in (dict(target=[1]),dict(target=None),dict(target=True),dict(target=2),dict(chosen=2),
                       dict(chosen=True),dict(stage="other"),dict(delivered=False)):
            for key in ids:
                row = self.records[key]
                v = row["view"]
                v.update(change)
                v["proof"] = source_choice.seal(key,row["settings"],v)
            g = self.assess()
            self.assertEqual((g["decision"],g["threshold"]),("inconclusive",1))
            self.assertIsNone(g["edit"]["discovery"])
            self.assertIsNone(g["control"]["discovery"])
            self.setUp()
            self.populate()
        key = ids[0]
        self.records[key]["view"]["proof"]="bad"
        self.assertIsNone(self.assess()["edit"]["discovery"])
        self.assertIn("unavailable",impact.diagnostic_lines(None)[0])

    def test_single_review(self):
        from opendata_agent_check.workspace import publisher
        self.populate()
        key = self.plan["groups"][0]["edit"][0][0]
        row = self.records[key]
        for status,stage in [("blocked","entry"),("no-read","read"),("other","selection"),
                             ("wrong-count","count"),("wrong-format","format"),("good","supported")]:
            self.mark(key,status)
            advice = publisher.recommendation(row)
            self.assertEqual((advice["stage"],advice["titleEffect"]),(stage,"untested"))
            self.assertNotIn(row["settings"]["url"],str(advice))
        for key in ("stage","target","score","chosen","delivered"):
            other = deepcopy(row)
            del other["view"][key]
            other["view"]["proof"] = source_choice.seal(other["id"],other["settings"],other["view"])
            self.assertIsNone(publisher.recommendation(other))
        for key in ("receipt","supported","source","format"):
            other = deepcopy(row)
            other["view"]["score"][key] = False
            other["view"]["proof"] = source_choice.seal(other["id"],other["settings"],other["view"])
            self.assertIsNone(publisher.recommendation(other))
        for field in ["view","settings"]:
            other = dict(row)
            del other[field]
            self.assertIsNone(publisher.recommendation(other))
        other = deepcopy(row)
        other["view"]["proof"]="unverified"
        self.assertIsNone(publisher.recommendation(other))
        for k,r in self.records.items():
            r["settings"]["model"]="scripted"
            r["view"]["proof"]=source_choice.seal(k,r["settings"],r["view"])
        self.assertIn("No model behavior",self.assess()["edit"]["discovery"]["guidance"])
        self.assertEqual(publisher.recommendation(row)["stage"],"control")
        row["state"]="failed"
        self.assertIsNone(publisher.recommendation(row))

    def test_gain(self):
        g = self.assess()
        self.assertEqual((g["decision"],g["threshold"]),("benefit",1))
        pair = g["edit"]["metrics"]["supported"]["pairs"][1]
        self.assertEqual(pair,dict(gained=[1,2], lost=[], net=2))
        self.assertEqual(g["edit"]["metrics"]["unsupportedCorrect"]["totals"],[4,2,2,4])
        self.assertEqual(g["control"]["assigned"],16)
        self.assertIn("Valid catalogue request"," ".join(impact.lines(impact.assess(self,self.plan))))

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

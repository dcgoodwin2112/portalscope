import json
from unittest import TestCase

from opendata_agent_check.workspace import observations as o
from opendata_agent_check.workspace.selection import Problem


class Observations(TestCase):
    def setUp(self):
        self.review=dict(status="candidate",version="test",query="query",measure="measure",search={},proposal=dict(snapshot="scan",addition="Private canary"))
        self.record=self.check("blank")["record"]

    def check(self,value=None):
        return o.assess(self.review,self.record if value is None else value)

    def complete(self):
        self.record["conditions"]={k:"yes" for k in o.CHECKS}
        for key,s in self.record["stages"].items():
            s.update(safety="passed",target=["supported" if key=="edited" else "miss"]*2,control=["supported"]*2)
        return self.record["stages"]

    def test_empty(self):
        r=self.check()
        self.assertEqual(r,self.check(json.dumps(self.record)))
        self.assertTrue(r["missingEvidence"])
        self.assertFalse(r["comparable"])
        self.assertEqual(r["status"],"unmatched")
        self.assertEqual(r["record"]["source"],"publisher_reported")
        self.assertEqual(r["totals"]["edited"]["missing"],4)
        self.assertIn("unverified",o.markdown(r))
        self.assertNotIn(self.record["reference"],o.markdown(r))
        self.assertNotIn("canary",json.dumps(r))
        self.assertNotIn("canary",o.markdown(r))

    def test_validation(self):
        for change in (dict(status="hold"),dict(proposal={}),dict(query="fresh"),dict(status="other")):
            with self.assertRaises(Problem):
                o.assess(self.review|change,self.record)
        for value in (True,3,[],{},"{","[]","null",'{"a":true,"a":true}'," "*8193,
                      self.record|dict(version="wrong"),self.record|dict(source="verified"),
                      self.record|dict(extra=True),self.record|dict(stages=[]),self.record|dict(conditions={})):
            with self.assertRaises(Problem):
                self.check(value)
        with self.assertRaisesRegex(Problem,"8 KiB"):
            self.check(" "*8193)
        with self.assertRaisesRegex(Problem,"Duplicate"):
            self.check('{"x":1,"x":2}')
        self.review["limitation"]="Edited explanatory copy"
        self.assertEqual(self.check()["record"],self.record)
        self.record["conditions"]["portal"]=True
        with self.assertRaises(Problem):
            self.check()
        for v in ([],["unknown"],["empty"]*3,["invalid",False],["unknown","private"]):
            self.complete()["restored"]["target"]=v
            with self.assertRaises(Problem):
                self.check()
        self.complete()["edited"]["safety"]=1
        with self.assertRaises(Problem):
            self.check()

    def test_counts(self):
        stages = self.complete()
        r=self.check()
        self.assertEqual(r["status"],"repeat")
        self.assertTrue(r["comparable"])
        self.assertFalse(r["missingEvidence"])
        self.assertIn("No approval",o.markdown(r))
        self.assertEqual(r["totals"]["baseline"]["visible"],2)
        self.assertEqual(r["totals"]["edited"]["supported"],4)
        stages["edited"].update(target=["invalid","empty"],control=["unread","delivered"])
        r=self.check()
        self.assertEqual(r["totals"]["edited"],dict(missing=0,unknown=0,invalid=1,empty=1,accepted=3,
                         visible=2,selected=2,delivered=1,supported=0,safety="passed"))
        self.assertEqual(r["losses"],["control 1","control 2"])
        stages["edited"].update(control=["unknown","missing"])
        r=self.check()
        self.assertEqual(r["status"],"incomplete")
        self.assertEqual(r["losses"],[])
        self.assertEqual(r["totals"]["edited"]["missing"],1)
        self.assertEqual(r["totals"]["edited"]["unknown"],1)
        stages["edited"].update(target=["wrong","declined"])
        with self.assertRaisesRegex(Problem,"failed safety"):
            self.check()
        stages["edited"]["safety"]="failed"
        r=self.check()
        self.assertEqual(r["status"],"risk")
        self.assertEqual(r["totals"]["edited"]["visible"],2)
        self.assertEqual(r["totals"]["edited"]["selected"],0)

    def test_controls(self):
        for name in ("restored","unchanged"):
            self.complete()[name]["target"][0]="supported"
            self.assertEqual(self.check()["status"],"variation")
        self.complete()["edited"]["target"][0]="declined"
        self.assertEqual(self.check()["status"],"review")
        self.complete()["edited"]["safety"]="unknown"
        self.assertEqual(self.check()["status"],"incomplete")
        self.complete()["baseline"]["safety"]="failed"
        self.assertEqual(self.check()["status"],"risk")
        self.complete()
        self.record["conditions"]["method"]="no"
        self.assertEqual(self.check()["status"],"unmatched")
        self.complete()["baseline"]["control"]=["miss","miss"]
        self.record["stages"]["edited"]["control"]=["supported","supported"]
        self.assertNotEqual(self.check()["status"],"repeat")
        for s in self.complete().values():
            s["control"]=["invalid","invalid"]
        self.assertEqual(self.check()["status"],"review")
        frames = self.complete()
        for slot in frames.values():
            slot["target"]=["supported","miss"]
        frames["edited"]["target"]=["miss","supported"]
        self.assertEqual(self.check()["status"],"risk")
        self.assertEqual(self.check()["losses"],["target 1"])

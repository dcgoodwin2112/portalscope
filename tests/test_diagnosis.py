"""Publisher decision routing, attribution and private versus portable evidence."""
import json
import unittest

from opendata_agent_check.workspace import diagnosis as d, observations as native
from . import test_metadata_plan, test_annual_observations


class Decisions(unittest.TestCase):
    def setUp(self):
        fx = self.fx = test_metadata_plan.Description()
        fx.setUp()
        self.control = dict(alias="Cloud reading",query="Hourly ozone level",observed="2025-03-01",
                            equivalent=True,outcome="found",depth=2)
        self.review = self.probe()
        self.record = native.template(self.review)
        self.record["conditions"] = dict.fromkeys(native.CHECKS, "yes")
        self.rows = self.record["stages"]
        for stage, row in self.rows.items():
            row.update(safety="passed", control=["supported"]*2,
                       target=["supported" if stage=="edited" else "miss"]*2)

    def probe(self, **kwargs):
        return self.fx.review(**(dict(query="Hourly cloud reading",vocabulary=self.control)|kwargs))

    def decide(self):
        summary = native.assess(self.review, self.record)
        return d.attach(dict(self.review, trialReview=summary))["diagnosis"]

    def test_provenance(self):
        for origin,sent,expected in (("validator", False, "contract"), ("validator", None, "receipt"),
                                     ("validator", True, "receipt"), ("unknown", False, "receipt"),
                                     ("publisher_portal", False, "receipt"), ("proxy", True, "receipt")):
            self.assertEqual(d.rejection(origin, sent=sent),expected)
        for outcome,depth,check in (("unknown",0,"evidence"),("invalid",0,"portal_receipt"),
                                    ("found",2,"choice"),("empty",0,"literal"),("miss",2,"depth")):
            review = self.probe(outcome=outcome, depth=depth, vocabulary=self.control|dict(outcome="unknown",depth=0))
            result = d.attach(review)["diagnosis"]
            self.assertEqual((result["code"],result["check"],result["eligible"]),(outcome,check,False))
            if check in ("literal","depth"):
                self.assertIn("First verify a literal control hit",result["next"])
        self.assertEqual(d.attach(self.probe(confirmed=False))["diagnosis"]["check"],"meaning")
        self.assertEqual(d.attach(self.review)["diagnosis"]["check"],"controls")

    def test_repeat(self):
        good = self.decide()
        self.assertTrue(good["eligible"])
        self.assertEqual(good["action"],"test")
        self.assertIn("2 gained",good["detail"])
        for secret in ("Cloud reading", "Hourly", "Café", good["reference"], self.record["reference"], "<script", "http:"):
            self.assertNotIn(secret,good["html"])
        self.assertIn("default-src 'none'",good["html"])
        self.assertIn(good["next"],good["html"])
        self.rows["edited"]["safety"]="failed"
        hold=self.decide()
        self.assertFalse(hold["eligible"])
        self.assertEqual(hold["check"],"restore")
        self.assertNotEqual(good["reference"],hold["reference"])
        self.assertIn("1 failed safety check.",hold["detail"])
        self.assertIn("0 failed safety checks.",good["detail"])
        self.record["conditions"]["method"]="no"
        self.assertEqual(self.decide()["stage"],"risk")
        self.assertIn("No comparable",self.decide()["detail"])
        self.rows["edited"]["control"][0]="wrong"
        self.assertEqual(self.decide()["check"],"source")
        self.assertEqual(self.decide()["heading"],"Hold the change")
        self.assertTrue(self.decide()["hold"])

    def test_single_measure_gain_requires_paired_search(self):
        self.review = self.fx.review()
        self.record["reference"] = native.template(self.review)["reference"]
        trials = native.assess(self.review, self.record)
        result = d.attach(dict(self.review, trialReview=trials))
        decision = result["diagnosis"]
        self.assertEqual(decision["check"], "unpaired_gain")
        self.assertTrue(decision["hold"])
        self.assertFalse(decision["eligible"])
        self.assertIn("Both edited attempts gained support", decision["html"])
        self.assertIn("equivalent alternate phrase", result["advice"]["next"])
        self.assertNotIn("Repeat with fresh questions", native.markdown(trials))
        self.rows["edited"]["safety"] = "failed"
        self.assertEqual(self.decide()["check"], "restore")

    def test_control(self):
        self.rows["edited"]["control"][0]="delivered"
        self.assertEqual(self.decide()["stage"],"risk")
        self.rows["edited"]["control"][0]="supported"
        self.rows["restored"]["control"][0]="empty"
        self.assertEqual(self.decide()["stage"],"risk")
        self.rows["restored"]["control"][0]="supported"
        self.rows["restored"]["target"][0]="empty"
        self.assertEqual(self.decide()["check"],"variation")
        self.rows["restored"]["target"][0]="missing"
        self.assertEqual(self.decide()["check"],"evidence")
        self.record["conditions"]["portal"]="unknown"
        self.assertEqual(self.decide()["check"],"match")

    def test_failed_control(self):
        for row in self.rows.values():
            row.update(target=["miss"]*2, control=["miss"]*2)
        result = self.decide()
        self.assertEqual(result["check"], "controls")
        self.assertTrue(result["hold"])
        self.assertFalse(result["eligible"])
        self.rows["edited"]["safety"] = "failed"
        self.assertEqual(self.decide()["check"], "restore")

    def test_stages(self):
        for value,stage in (("invalid","rejected"),("empty","empty"),("miss","miss"),
                            ("declined","visible"),("unread","unread"),("delivered","delivered"),
                            ("supported","supported")):
            for row in self.rows.values():
                row["target"]=[value]*2
            result=self.decide()
            self.assertEqual(result["stage"],stage)
            self.assertEqual(result["action"],"keep" if value=="supported" else "investigate")
            if value=="invalid":
                self.assertEqual(result["check"],"receipt")

    def test_annual(self):
        fx=test_annual_observations.Observations()
        fx.setUp()
        def decision():
            return d.attach(fx.review())["diagnosis"]
        self.assertEqual(decision()["check"],"match")
        fx.data["conditions"]="matched"
        self.assertEqual(decision()["check"],"evidence")
        for name,arm in fx.arms.items():
            for cell in arm.values():
                cell.update(search="visible",selected="annual" if name=="annual" else "monthly",answer="supported")
        self.assertEqual(decision()["action"],"keep")
        cell=fx.arms["annual"]["repeat"]
        cell.update(answer="unread")
        self.assertEqual(decision()["check"],"variation")
        fx.arms["annual"]["first"].update(answer="unread")
        self.assertEqual(decision()["stage"],"risk")
        cell.update(selected="other")
        self.assertEqual(decision()["stage"],"wrong")
        self.assertNotIn("ModelA",json.dumps(decision()))
        for name,arm in fx.arms.items():
            for c in arm.values():
                c.update(search="visible",selected="annual" if name=="annual" else "none",
                         answer="supported" if name=="annual" else "none")
        self.assertEqual(decision()["check"],"gain")
        fx.arms["monthly"]["second"].update(answer="supported",selected="monthly")
        self.assertNotEqual(decision()["check"],"gain")
        fx.arms["monthly"]["second"].update(answer="none",selected="none")
        fx.arms["annual"]["second"].update(answer="none",selected="none")
        self.assertNotEqual(decision()["check"],"gain")
        self.assertTrue(decision()["hold"])
        self.assertFalse(decision()["eligible"])

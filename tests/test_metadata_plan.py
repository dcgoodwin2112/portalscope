"""A publisher observation is a hypothesis, never a graded model result."""
import json
import unittest

from opendata_agent_check.jsonio import intact_description
from opendata_agent_check.workspace import metadata, selection


class Description(unittest.TestCase):
    def setUp(self):
        self.evidence = dict(dataset="air", description="Café readings.", measure="Ozone level",
                             query="Hourly ozone level", observed="2025-03-01", depth=4,
                             outcome="miss", confirmed=True)
        self.row = dict(handle="air", fields={"description":selection.digest("Café readings.")},
                        descriptionComplete=True)
        self.receipt = dict(version=selection.VERSION, platform="ckan", targeted=True, items=[self.row])
        self.record = dict(id="0"*16, started="2025-03-01T00:00:00Z", digest="sample", settings={},
                           state="finished", imported=False, selection=self.receipt)

    def review(self, **changes):
        self.record["selectionDigest"] = selection.signature(self.record)
        return metadata.assess(self.record, dict(self.evidence, **changes))

    def test_candidate(self):
        data = self.review(description="Cafe\u0301\nreadings.")
        self.assertEqual(data["status"], "candidate")
        self.assertEqual([s["stage"] for s in data["worksheet"]["steps"]],
                         ["Baseline","Unchanged","Edited","Restored"])
        self.assertNotIn("readings", json.dumps(data))
        self.assertNotIn(self.row["fields"]["description"], json.dumps(data))
        self.assertTrue(data["inQuery"])
        self.assertFalse(data["inDescription"])
        self.assertIn("unmeasured",data["limitation"])
        self.assertIn("permission",data["worksheet"]["steps"][0]["action"])
        self.assertIn("Stop if",data["worksheet"]["steps"][-1]["action"])
        self.assertEqual(data["worksheet"]["change"], "Measures include Ozone level.")
        self.record["selectionDigest"] = ""
        with self.assertRaises(selection.Problem):
            metadata.assess(self.record, self.evidence)

    def test_holds(self):
        for changes in (dict(outcome="unknown",depth=0), dict(outcome="found"), dict(confirmed=False),
                        dict(query="ozone levels"), dict(measure="readings",query="readings")):
            data = self.review(**changes)
            self.assertEqual(data["status"], "hold")
            self.assertEqual(len(data["reasons"]), 1)
            self.assertNotIn("worksheet", data)
        self.assertTrue(metadata.contains("La TASA‑anual", "tasa anual"))
        self.assertFalse(metadata.contains("Corporate", "rate"))
        self.assertFalse(metadata.contains("Annual. Rate", "annual rate"))

    def test_public_labels(self):
        for value in ("Trips 2019 2020 2021","PM2.5 2019–2023","Trips 2019–2023","Trips 2020 2021","PM2.5", "% uninsured", "°C", "ओज़ोन स्तर", "ระดับโอโซน", "mg/L", "Alzheimer’s rate per 1,000", "Cafe\u0301 totals"):
            answer = self.review(query="How much "+value+"?", measure=value)
            self.assertEqual(answer["status"],"candidate")
        self.assertTrue(metadata.contains("5% unemployed", "% unemployed"))
        self.row["fields"]["description"] = selection.digest("Ozone level")
        self.assertEqual(self.review(measure="OZONE LEVELS",query="Ozone levels",
                                     description="Ozone level")["status"],"hold")
        for value in ("Ozone levels", "<b>Ozone</b> level", "Hourly **Ozone** level", "Ozone&nbsp;level"):
            self.row["fields"]["description"] = selection.digest(value)
            self.assertEqual(self.review(description=value)["status"],"hold")

    def test_inputs(self):
        self.assertFalse(intact_description("short "+"a"*2001))
        self.assertFalse(intact_description("hidden\u200dtext"))
        for changes in (dict(dataset="x"), dict(description="canary"), dict(description="\ud800"), dict(description="x"*2001),
                        dict(extra=True), dict(confirmed=1), dict(depth=True), dict(depth=0),
                        dict(depth=101), dict(outcome="error"), dict(observed="2024-01-01"),
                        dict(observed="9999-01-01"), dict(observed="2025-13-01"), dict(measure="the"),
                        dict(query="<script>"), dict(query="=2+2"), dict(query="a\u202eb"),
                        dict(query=" "), dict(query="example.org/path"), dict(query="example.org"), dict(query="call 555-010-0000"),
                        dict(query="example.测试"), dict(query="call 555,010,0000"), dict(query="id 000–00–0000"),
                        dict(query="id 000 00 0000"),dict(query="id 0000\u03010000"), dict(measure="the-of"), dict(query="example 123-45-6789"), dict(measure="X"*81), dict(query=None)):
            with self.subTest(changes=list(changes)), self.assertRaises(selection.Problem) as err:
                self.review(**changes)
            self.assertNotIn("canary", str(err.exception))

    def test_receipts(self):
        for attr, value in (("imported", True),("imported",None),("state","running"),("kind","agent")):
            with self.assertRaises(selection.Problem):
                metadata.assess(dict(self.record, **{attr:value}), self.evidence)
        self.receipt["items"].append(self.row)
        with self.assertRaises(selection.Problem):
            self.review()
        self.receipt["items"].pop()
        del self.row["descriptionComplete"]
        with self.assertRaises(selection.Problem):
            self.review()

    def test_vocabulary_pair(self):
        control = dict(query="Hourly ozone level", observed="2025-03-01", depth=2, outcome="found",
                       alias="Ozone concentration",equivalent=True)
        def check(pair=control,**changes):
            return self.review(**(dict(vocabulary=pair,query="Hourly ozone concentration")|changes))
        data = check()
        self.assertEqual(data["version"],"vocabulary-test/1")
        self.assertFalse(data["vocabulary"]["measureInDescription"])
        self.assertEqual(data["finding"],"possible_wording_gap")
        self.assertEqual(data["vocabulary"]["control"],control)
        self.assertEqual(data["worksheet"]["change"],"Other wording for Ozone level — Ozone concentration.")
        self.assertTrue(all("both searches" in s["action"] for s in data["worksheet"]["steps"]))
        self.assertEqual(check(outcome="empty",depth=0)["status"],"candidate")
        for change in (dict(outcome="miss"),dict(outcome="empty",depth=0),dict(depth=5),
                       dict(query="Daily ozone level"),dict(equivalent=False),dict(observed="2025-03-02"),
                       dict(query="Hourly ozone concentration",alias="Ozone level")):
            self.assertEqual(check(control|change)["status"],"hold")
        for change in (dict(confirmed=False),dict(outcome="invalid",depth=0),dict(outcome="unknown"),
                       dict(outcome="found"),dict(query="Ozone concentration")):
            result = check(**change)
            self.assertEqual(result["status"],"hold")
            self.assertNotIn("worksheet",result)
        for change in (dict(alias="https://example.org"),dict(equivalent=1),dict(extra=True),dict(depth=True),
                       dict(outcome="invalid"),dict(depth=0),dict(observed="2025-02-28")):
            with self.assertRaises(selection.Problem):
                check(control|change)
        for change in (dict(outcome="empty"),dict(outcome="miss",depth=0)):
            with self.assertRaises(selection.Problem):
                check(**change)
        self.assertNotIn("Café",json.dumps(data,ensure_ascii=False))
        self.assertFalse(metadata.substitution("car","private car","car","private car"))
        self.assertFalse(metadata.substitution("rail rail","bus bus","rail","bus"))
        self.assertFalse(metadata.substitution("roads","rail","car","bus"))
        self.assertFalse(metadata.substitution("co-op","co op","co-op","co op"))
        with self.assertRaises(selection.Problem):
            self.review(depth=0,outcome="empty")

    def test_proposal(self):
        review = self.review()
        self.assertEqual(selection.digest(review["worksheet"]),
                         "3e3babb4ed4634269d614f617e896c03daf49a12976d43aecfc5ce2b75927776")
        draft = review["proposal"]
        self.assertEqual(draft["version"], "publisher-draft/1")
        self.assertEqual(draft["target"], dict(scan="0"*16, platform="ckan", dataset="air", field="notes"))
        self.assertEqual(draft["snapshot"], selection.digest(
            ["publisher-draft/1", self.record["selectionDigest"], draft["target"]]))
        self.assertEqual(draft, self.review(description="Cafe\u0301\nreadings.")["proposal"])
        self.assertEqual(draft["addition"], review["worksheet"]["change"])
        self.assertEqual(draft["deployment"], "publisher_only")
        self.assertEqual(draft["freshness"], "unverified")
        self.assertIn("Save", draft["before"])
        self.assertIn("Stop", draft["restore"])
        self.assertIn("paraphrase", draft["verify"])
        self.assertIn("scope", draft["risk"])
        advice = review["advice"]
        self.assertEqual(advice["priority"], "test_measure")
        self.assertEqual(advice["evidence"], "publisher_reported")
        self.assertEqual(advice["agentEffect"], "unmeasured")
        self.record["id"] = "1"*16
        self.assertNotEqual(draft["snapshot"], self.review()["proposal"]["snapshot"])
        self.record["id"] = "0"*16
        self.row["fields"]["description"] = selection.digest("Other.")
        self.assertNotEqual(draft["snapshot"], self.review(description="Other.")["proposal"]["snapshot"])

    def test_hold_advice(self):
        for change, priority in ((dict(confirmed=False),"verify_meaning"),(dict(outcome="found"),"inspect_choice"),
                                 (dict(outcome="unknown"),"verify_search"),(dict(query="total"),"review_wording")):
            result = self.review(**change)
            self.assertEqual(result["advice"]["priority"],priority)
            self.assertNotIn("proposal",result)
            self.assertNotIn("Measures include",json.dumps(result))
        pair = dict(query="Hourly ozone level", observed="2025-03-01",depth=4,outcome="found",
                    alias="Trioxygen", equivalent=True)
        for outcome,depth,priority in (("invalid",0,"verify_search"),("empty",0,"test_alias"),
                                       ("miss",1,"match_depth"),("found",1,"inspect_choice")):
            result=self.review(vocabulary=pair,query="Hourly trioxygen",outcome=outcome,depth=depth)
            self.assertEqual(result["advice"]["priority"],priority)
            if priority == "test_alias":
                self.assertEqual(result["proposal"]["addition"],result["worksheet"]["change"])
            else:
                self.assertNotIn("proposal",result)
                self.assertNotIn("Other wording for",json.dumps(result))

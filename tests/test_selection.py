"""Adversarial cases for publisher-selected datasets."""
from dataclasses import replace
import json
import unittest

from opendata_agent_check.model import Dataset, DatasetRef, Distribution, ResourceRef
from opendata_agent_check.workspace import selection as s
from opendata_agent_check.workspace.engine import Problem


class Selection(unittest.TestCase):
    def setUp(self):
        self.a = Distribution(ResourceRef("alpha", "one", 0), title="Air",
                              download_url="https://example.org/data?api_key=SECRET")
        self.b = Distribution(ResourceRef("beta", "one", 1), title="Water")
        self.doc = Dataset(DatasetRef("one", "ckan", "slug"), title="Café", description="Public",
                           modified="old", distributions=(self.a, self.b))

    def test_fingerprint(self):
        before = s.fingerprint(self.doc)
        self.assertEqual(before, s.fingerprint(replace(self.doc, title="Cafe\u0301 ",
            ref=DatasetRef("one","ckan","renamed"), distributions=(self.b,replace(self.a, download_url="")))))
        self.assertEqual(before["metadata"], s.fingerprint(replace(self.doc,modified="new"))["metadata"])
        self.assertNotEqual(before["modified"], s.fingerprint(replace(self.doc,modified="new"))["modified"])
        self.assertNotIn("SECRET", json.dumps(before))
        self.assertNotIn("Public", json.dumps(before))
        self.assertNotIn("SECRET", json.dumps(s.fingerprint(replace(self.doc, description="password=SECRET"))))
        for edit in (dict(licence="new"), dict(title="new"), dict(description="public"),
                     dict(distributions=(self.a,)), dict(distributions=(self.a,replace(self.b,format="new"))),
                     dict(distributions=(replace(self.a,media_type="other"),self.b))):
            self.assertNotEqual(before["metadata"], s.fingerprint(replace(self.doc,**edit))["metadata"])
        self.assertNotEqual(s.fingerprint(replace(self.doc,title="a|b",description="c")),
                            s.fingerprint(replace(self.doc,title="a",description="b|c")))

    def test_targets(self):
        self.assertEqual(s.parse(["air:a,b","water"]), [("air",["a","b"],False),("water",None,False)])
        for bad in ([], [True], {}, "x", ["a","a:b"],["a:"],["a:b,b"],["a:b,c,d,e"],
                    ["a..b"],["a"+"1"*100],["-key"],["%2e%2e"],["a:b", "c:b"],["a:../x"],
                    ["a"]*21,["k"+str(n) for n in range(21)]):
            with self.subTest(bad=bad), self.assertRaises(Problem):
                s.parse(bad)

    def test_labels(self):
        for value in ("Who pays?", "A/B test", "grants.csv", "2025/26", "Public: transport"):
            self.assertEqual(s.label(value), value)
        for value in ("example.org/files", "WWW.example.org/x", "mailto:a@b.org",
                      "Click https://example.org", "data:text/plain,private", "index?token=example",
                      "/files/private", "www.example.org", "File at //host", "example.org/files?x"):
            with self.subTest(value=value):
                self.assertEqual(s.label(value), "")

    def test_bound(self):
        from opendata_agent_check.jsonio import text
        nfc, nfd = "é "*1100, "e\u0301 "*1100
        # The source fields were bounded by the adapters before hashing.
        self.assertNotEqual(s.fingerprint(replace(self.doc,description=text(nfc,2000))),
                            s.fingerprint(replace(self.doc,description=text(nfd,2000))))

    def test_identity(self):
        s.identify(self.doc,"slug",None)
        with self.assertRaises(Problem):
            s.identify(replace(self.doc,identity_verified=False),"slug",None)
        for handle,expected in (("wrong",None),("slug","reassigned")):
            with self.assertRaises(Problem):
                s.identify(self.doc,handle,expected)

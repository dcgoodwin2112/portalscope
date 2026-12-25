"""Offline synthetic evidence checks. No active portal, clock or model."""
from datetime import datetime
import itertools
from types import SimpleNamespace
import unittest

from opendata_agent_check.publication import publication
from opendata_agent_check.workspace import selection, suitability as fit


class Suitability(unittest.TestCase):
    at = datetime.fromisoformat("2030-03-01T00:00:00Z")
    request = dict(format="csv", access="api", age=10, interval=7, status="current",
                   subject="Roads", area="East", grain="Junction")

    def entry(self, **changes):
        facts = dict(format="CSV", mimetype="text/csv; charset=UTF-8", status="current",
                     last_modified="2030-02-19", accrualPeriodicity="weekly",
                     subject="Roads", spatial="East", row_grain="Junction")
        facts.update(changes)
        return dict(handle="roads", key="weekly", name="roads", facts=publication(facts, {}, "ckan"),
                    api="pass", download=None)

    def assess(self, entry, **q):
        return fit.describe(entry, q or self.request, self.at, True)

    def test_lattice(self):
        bad = dict(format="pdf", status="retired", subject="Homes", spatial="West",
                   row_grain="Town", last_modified="2030-02-18", accrualPeriodicity="P8D", api="fail")
        names = ("format","status","subject","area","grain","age","interval","api")
        for codes in itertools.product(range(3), repeat=8):
            changes = {k:None if x==1 else bad[k] for k,x in zip(bad,codes) if x}
            api = changes.pop("api", "pass")
            entry = self.entry(mimetype=None, **changes)
            entry["api"] = api
            result = self.assess(entry)
            self.assertEqual(result["state"],fit.STATES[max(codes)])
            self.assertEqual({c["field"]:c["state"] for c in result["conditions"]},
                             {k:fit.STATES[i] for k,i in zip(names,codes)})

    def test_dates(self):
        for value in ("2030-03-01T03:00:00Z","2030-03-02","2030-02-29","2030-02-28T09:00:00",None):
            self.assertEqual(self.assess(self.entry(last_modified=value),age=10)["state"],"unknown")
        offset = self.entry(last_modified="2030-02-19T01:00:00+03:00")
        self.assertEqual(self.assess(offset,age=10)["state"],"contradicted")
        self.assertEqual(self.assess(self.entry(),age=10)["state"],"supported")
        self.assertEqual(self.assess(self.entry(accrualPeriodicity="monthly"),interval=31)["state"],"unknown")
        self.assertEqual(self.assess(self.entry(accrualPeriodicity="R/P1D"),interval=1)["state"],"supported")

    def test_provenance(self):
        for platform in ("ckan","dkan"):
            raw={"mimetype":"text/csv","mediaType":"text/csv","is_retired":"false"}
            info=publication(raw,{"modified":"2030-01-01"},platform)
            self.assertEqual(info["media"],"csv")
            self.assertIsNone(info["modified"])
            self.assertEqual(info["status"],"current")
            self.assertIsNone(publication({"state":"active"},{"state":"active"},platform)["status"])
            self.assertEqual(publication({"is_retired":0},{},platform)["status"],"ambiguous")
            item=self.entry()
            item["facts"]=publication(raw,{"is_retired":True},platform)
            self.assertEqual(self.assess(item,format="csv")["state"],"contradicted")
        self.assertEqual(self.assess(self.entry(status="withdrawn"),format="csv")["state"],"contradicted")
        self.assertEqual(self.assess(self.entry(is_retired=1),format="csv")["state"],"unknown")
        self.assertEqual(self.assess(self.entry(mimetype="application/pdf"),format="csv")["state"],"contradicted")
        self.assertEqual(self.assess(self.entry(format="HTML"),format="csv")["state"],"unknown")
        self.assertEqual(self.assess(self.entry(),access="both")["state"],"unknown")
        self.assertEqual(self.assess(self.entry(),subject="roads")["state"],"supported")

    def test_no_stitching(self):
        items=[self.entry(),dict(self.entry(),key="other",api="fail",download="pass")]
        receipt=dict(platform="ckan",suitability=dict(version=fit.VERSION,at="2030-03-01T00:00:00Z",
                     run="scan",entries=items,unread=0,skipped=0,empty=0))
        rec=dict(id="scan",state="finished",selection=receipt,settings={},digest="a",started=receipt["suitability"]["at"])
        rec["selectionDigest"]=selection.signature(rec)
        result=fit.assess(rec,{"access":"both"})
        self.assertEqual(result["counts"],dict(unknown=1,supported=0,contradicted=1))
        for invalid in (dict(imported=True),dict(state="running"),dict(id="swap"),dict(selection={}),
                        dict(selectionDigest="altered"),dict(started="later")):
            with self.assertRaises(selection.Problem):
                fit.assess(dict(rec,**invalid),{"format":"csv"})
        with self.assertRaises(selection.Problem):
            evidence=receipt["suitability"]
            evidence["at"]=rec["started"]="wrong"
            rec["selectionDigest"]=selection.signature(rec)
            fit.assess(rec,{"format":"csv"})
        evidence["at"]=rec["started"]=self.at.isoformat()
        rec["selectionDigest"]=selection.signature(rec)
        items[1]["api"]="pass"
        with self.assertRaises(selection.Problem):
            fit.assess(rec,{"format":"csv"})

    def test_ambiguous_ids(self):
        dist=SimpleNamespace(ref=SimpleNamespace(key="file",dataset_key="a"),title="OK",publication={})
        def sample(key):
            ref=SimpleNamespace(key=key,name=key,platform="ckan")
            dataset=SimpleNamespace(ref=ref,identity_verified=True,distributions=[dist],skipped_distributions=0)
            return SimpleNamespace(handle=key,dataset=dataset,distributions=[dist],missing_distributions=[])
        record=dict(id="scan",started="now",view=dict(rows=[]))
        samples=[sample("a"),sample("b"),SimpleNamespace(dataset=None)]
        data=fit.capture(SimpleNamespace(sampled=samples),record)
        self.assertEqual(data["entries"],[None,None])
        self.assertEqual(data["unread"],1)
        pair=[dict(key="file",status="pass")]*2
        record["view"]["rows"]=[dict(id="api.datastore",items=pair)]
        self.assertIsNone(fit.capture(SimpleNamespace(sampled=samples[:1]),record)["entries"][0]["api"])

    def test_retirement_report(self):
        rows = [self.assess(self.entry(status=status), format="csv", access="api")
                for status in ("retired", "unclassified", "current")]
        summary = fit.lines(dict(at="2030-03-01", dataset=None, checked=3, unread=0, skipped=0, empty=0,
                                 unidentified=0, requirements={"format":"csv","access":"api"},
                                 counts=dict(contradicted=1,unknown=1,supported=1), resources=rows))
        self.assertIn("- Publication warnings · 1 retired · 1 ambiguous", summary)
        self.assertIn("- Declared format · CSV · 3 met · 0 conflicts · 0 unknown", summary)

    def test_status_opt_in(self):
        row = self.assess(self.entry(), format="csv")
        self.assertEqual([c["field"] for c in row["conditions"]], ["format"])
        report = dict(at="2030-03-01", dataset=None, checked=1, unread=0, skipped=0, empty=0,
                      unidentified=0, requirements={"format":"csv"},
                      counts=dict(contradicted=0,unknown=0,supported=1), resources=[row])
        self.assertNotIn("Publication warnings", str(fit.lines(report)))
        report["requirements"]["status"]="current"
        report["resources"]=[self.assess(self.entry(), **report["requirements"])]
        self.assertIn("- Publication status · Current · 1 met · 0 conflicts · 0 unknown", fit.lines(report))

    def test_inputs(self):
        for q in (None,{},{"access":"other"},{"format":[]},{"age":True},{"interval":0},{"age":10000},
                  {"area":"https://test.invalid/?token=x"},{"api":"pass"},{"subject":"x\u202ey"},
                  {"area":"a"*81},{"grain":"=1+1"},{"status":1}):
            with self.assertRaises(selection.Problem):
                fit.requirements(q)
        self.assertEqual(fit.requirements({"age":0,"area":" Town "}),{"age":0,"area":"Town"})

    def scan(self, later, *entries):
        at = "2030-03-02T00:00:00Z" if later else "2030-03-01T00:00:00Z"
        rid = "second" if later else "first"
        item = dict(handle="roads", key="package", selected=[x["key"] for x in entries], skipped=0)
        receipt = dict(version=selection.VERSION, platform="ckan", base="", items=[item],
                       suitability=dict(version=fit.VERSION, at=at, run=rid, entries=list(entries),
                                        unread=0, skipped=0, empty=0))
        record = dict(id=rid, state="finished", selection=receipt, settings=dict(url="private",budget=50,interval=1),
                      digest="example", started=at)
        record["selectionDigest"] = selection.signature(record)
        return record

    def test_pair(self):
        old = self.scan(False, self.entry(subject=None), dict(self.entry(), key="other"))
        new = self.scan(True, dict(self.entry(subject="Other"), key="other"), self.entry())
        data = fit.compare(old, new, dict(subject="Roads"))
        pair = data["comparison"]
        self.assertEqual(pair["changes"], {"verified":1, "regressed":1})
        self.assertEqual(pair["fields"]["subject"], pair["changes"])
        self.assertEqual(data["resources"][0]["conditions"][0]["before"]["observed"], "Roads")
        lines = "\n".join(fit.comparison_lines(data))
        for word in ("Roads", "Other", "roads", "weekly", "private", "package"):
            self.assertNotIn(word, lines)
        self.assertIn("## Resource changes\nUnknown to match 1", lines)
        self.assertIn("Match to conflict 1", lines)
        old = self.scan(False, self.entry(format="pdf", status="retired"))
        new = self.scan(True, self.entry(status="retired"))
        pair = fit.compare(old, new, dict(format="csv"))["comparison"]
        self.assertEqual(pair["changes"], {"unchanged":1})
        self.assertEqual(pair["fields"], {"format":{"resolved":1}})
        pair = fit.compare(old, new, dict(age=10))["comparison"]
        self.assertEqual(pair["fields"], {"age":{"regressed":1}})

    def test_rename_and_warning(self):
        old = self.scan(False, self.entry())
        new = self.scan(True, dict(self.entry(status="retired"),handle="renamed"))
        new["selection"]["items"][0]["handle"] = "renamed"
        new["selectionDigest"] = selection.signature(new)
        data = fit.compare(old, new, dict(format="csv"), "renamed")
        self.assertEqual(data["comparison"]["changes"], {"regressed":1})
        self.assertEqual(data["comparison"]["warnings"]["retired"], [0,1])
        lines = "\n".join(fit.comparison_lines(data))
        self.assertIn("Retired 0 → 1",lines)
        self.assertIn("00:00:00 UTC",lines)
        self.assertNotIn("renamed",lines)
        self.assertIn("One sampled dataset",lines)
        del new["selection"]["base"]
        new["selectionDigest"] = selection.signature(new)
        with self.assertRaises(selection.Problem):
            fit.compare(old,new,dict(format="csv"))

    def test_swapped_warnings(self):
        old = self.scan(False, self.entry(status="retired"), dict(self.entry(),key="second"))
        new = self.scan(True, self.entry(), dict(self.entry(status="retired"),key="second"))
        result = fit.compare(old, new, dict(format="csv"))
        self.assertEqual(result["comparison"]["warnings"]["retired"],[1,1])
        self.assertEqual(result["comparison"]["warningChanges"]["retired"],dict(added=1,removed=1))
        self.assertIn("Retired warnings added 1 · Removed 1",fit.comparison_lines(result))

    def test_transitions(self):
        expected = (("unchanged","lostEvidence","regressed"), ("verified","unchanged","newConflict"),
                    ("resolved","unresolved","unchanged"))
        for i, old in enumerate(fit.STATES):
            for j, new in enumerate(fit.STATES):
                self.assertEqual(fit._transition(old,new), expected[i][j])

    def test_pair_identity(self):
        old = self.scan(False, self.entry())
        def refused(new):
            new["selectionDigest"] = selection.signature(new)
            with self.assertRaises(selection.Problem):
                fit.compare(old, new, dict(format="csv"))
        refused(self.scan(False, self.entry()))
        tied = self.scan(False, self.entry())
        tied["selection"]["suitability"]["run"] = tied["id"] = "other"
        refused(tied)
        refused(self.scan(True, dict(self.entry(),key="replacement")))
        refused(self.scan(True, self.entry(), self.entry()))
        for path, value in [(("settings","url"), "elsewhere"), (("selection","base"), "/other"),
                            (("selection","platform"), "dkan"), (("selection","version"), "old"),
                            (("selection","items",0,"key"), "replacement"), (("selection","base"), "REDACTED"),
                            (("selection","suitability","unread"), 1), (("selection","suitability","entries",0), None),
                            (("selection","suitability","version"), "old"), (("selection","items",0,"selected"), [])]:
            new = self.scan(True, self.entry())
            node = new
            for part in path[:-1]:
                node = node[part]
            node[path[-1]] = value
            with self.subTest(path=path):
                refused(new)
        ref = SimpleNamespace(platform="ckan",key="package",name="roads")
        row = SimpleNamespace(handle="package",dataset=SimpleNamespace(ref=ref),requested=["weekly"])
        self.assertEqual(selection.receipt_handle(row,True),"roads")
        row.handle = "unexpected"
        self.assertEqual(selection.receipt_handle(row,True),"")
        self.assertEqual(selection.receipt_handle(row,False),"unexpected")

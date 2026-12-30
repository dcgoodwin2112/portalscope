"""Private monthly evidence. No publisher data or portal access."""
import copy
import json
import unittest
from opendata_agent_check.workspace import annual as a, selection


class Annual(unittest.TestCase):
    def setUp(self):
        self.r = dict(id="a"*16, state="finished", imported=False, started="2026-05-02T00:00:00Z",
                      settings={}, digest="fixture", selection=dict(version=selection.VERSION, platform="ckan",
                      targeted=True, items=[dict(handle="repairs"), dict(handle="sales")]))
        self.r["selectionDigest"] = selection.signature(self.r)
        self.e = a.assess(self.r, dataset="repairs")
        self.assertEqual(self.e["year"], 2025)
        self.assertTrue(all(r["count"] is None for r in self.e["rows"]))
        self.assertFalse(any(self.e["confirmations"].values()))
        self.e.update(confirmedOn=self.e["observed"], source="Public counts", measure="Repairs", unit="Events", revision="2026-02-01",
                      confirmations=dict.fromkeys(a.CONFIRM, True))
        for i, row in enumerate(self.e["rows"]):
            row.update(count=i, revision=self.e["revision"])

    def check(self, **changes):
        return a.assess(self.r, file=json.dumps(self.e | changes))

    def bad(self, **changes):
        with self.assertRaises(selection.Problem):
            self.check(**changes)

    def hold(self, **changes):
        out = self.check(**changes)
        self.assertEqual(out["status"], "hold")
        self.assertNotIn("proposal", out)
        self.assertTrue(out["reasons"])
        self.assertEqual(out["decision"], "gather_evidence")
        return out

    def test_arithmetic(self):
        result = self.check()
        self.assertEqual(result["status"], "candidate")
        self.assertEqual(result["notice"], a.NOTICE)
        self.assertIn("cannot verify", result["notice"])
        self.assertEqual(result["missing"], [])
        row = result["proposal"]["row"]
        self.assertEqual(row, dict(dataset="repairs", source="Public counts", measure="Repairs", unit="Events", year=2025,
                                   revision=self.e["revision"], inputRows=12, total=66,
                                   evidenceRef=selection.digest(self.e)))
        self.assertEqual(self.check(rows=self.e["rows"][::-1]), result)
        self.assertIn("restore", result["proposal"]["steps"])
        for key in ["measure", "unit"]:
            self.assertNotEqual(self.check(**{key:"Other"})["proposal"]["row"]["evidenceRef"],row["evidenceRef"])
        for count in (0, 999999999):
            rows = [dict(r, count=count) for r in self.e["rows"]]
            self.assertEqual(self.check(rows=rows)["proposal"]["row"]["total"], count*12)
        self.bad(total=66)

    def test_holds(self):
        rows = self.e["rows"]
        self.assertTrue(any("different revision" in s for s in self.hold(rows=[dict(rows[0],revision="2026-01-01")])["reasons"]))
        self.assertEqual(self.hold(rows=rows[1:])["missing"], [1])
        self.assertEqual(self.hold(rows=[])["missing"], list(range(1,13)))
        self.hold(rows=rows+[dict(rows[0], count=1)])
        for edit in (dict(count=None), dict(year=2024), dict(revision="2026-01-01")):
            self.assertEqual(self.hold(rows=[dict(rows[0], **edit), *rows[1:]])["missing"], [1])
            self.hold(rows=rows+[dict(rows[0], **edit)])
        self.hold(confirmedOn="2026-05-01")
        self.hold(confirmedOn="")
        self.bad(checks={})
        self.bad(source="")
        self.bad(evidence={})
        for stamp in ("2025-12-31","2025-12-30", "2026-05-03"):
            self.hold(rows=[dict(r, revision=stamp) for r in rows],revision=stamp)
        for k in ("complete", "public", "current", "additive"):
            self.hold(confirmations=dict(self.e["confirmations"], **{k:False}))
            self.bad(confirmations=dict(self.e["confirmations"], **{k:1}))

    def test_scan(self):
        self.bad(snapshot="x")
        self.bad(observed="2026-05-01")
        self.bad(version="bad")
        self.bad(dataset="sales")
        for dataset in ("other", {}, None):
            self.bad(dataset=dataset)
        for edit in [dict(imported=True), dict(imported=None), dict(state="running"),
                     dict(digest="drift"), dict(id="b"*16)]:
            with self.assertRaises(selection.Problem):
                a.assess(self.r | edit, file=json.dumps(self.e))
        for edit in [dict(targeted=False), dict(platform="other"), dict(items=self.r["selection"]["items"]*2)]:
            record = dict(self.r, selection=self.r["selection"] | edit)
            record["selectionDigest"] = selection.signature(record)
            with self.assertRaises(selection.Problem):
                a.assess(record, dataset="repairs")
        with self.assertRaises(selection.Problem):
            a.assess(self.r, dataset="repairs", file=json.dumps(self.e))

    def test_json(self):
        text = json.dumps(self.e)
        for s in ["[]", text[:-1], " "*a.LIMIT+text, "["*2000+"]"*2000, '{"unit":"Public",'+text[1:],
                  text.replace('"count": 0', '"count": 0, "count": 1'), text.replace('2025','NaN'),
                  text.replace("Events",r"\udc00")]:
            with self.assertRaises(selection.Problem):
                a.assess(self.r,file=s)
        for s in ("=foo","https://invalid.test","<img>","",True):
            self.bad(measure=s)
            self.bad(unit=s)
        for k,v in [("month",13), ("month",0), ("month",True), ("extra",None), ("count",False),
                    ("count",-1), ("count",1.0), ("count","0"), ("count",1000000000),
                    ("year",None), ("revision","20250504")]:
            self.bad(rows=[self.e["rows"][0] | {k:v}])
        self.bad(rows=self.e["rows"]*3)
        self.bad(rows={})
        self.bad(confirmations={})
        self.bad(revision="2026-02-29")

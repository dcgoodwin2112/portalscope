import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import real_snapshot as s, real_lab as lab, check_real_lab as check


HEADER = b"Measure ID,Measure Name,Start Date,End Date,Score\r\n"
ROW = b"01,Measure,01/01/2024,12/31/2024,Not Available\r\n"


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        items = []
        for key in sorted(s.REVIEWED) + ["abcd-000"+str(i) for i in range(9)]:
            f = None
            if key in s.REVIEWED:
                (self.root/(key+".csv")).write_bytes(HEADER+ROW)
                f = dict(sha256=s.digest(HEADER+ROW),captured=2,
                         url="https://data.cms.gov/provider-data/sites/default/files/resources/a/Test.csv")
            items.append(dict(id=key,title="Snapshot "+key,description="Example",
                              keywords=["Measures"],modified="2026-01-01",issued="2020-10-10",
                              publisher="Test",file=f))
        self.doc = dict(profile=s.PROFILE,catalogue=s.SOURCE,terms=s.TERMS,
                        captured=1,catalogue_hash="0"*64,entries=items)
        self.key = items[0]["id"]
        self.approved = self.save()

    def save(self):
        raw = s.encode(self.doc)
        (self.root/"source.json").write_bytes(raw)
        return s.digest(raw)

    def test_offline(self):
        out = self.root/"bundle"
        manifest = s.build(self.root,self.approved,out)
        self.assertEqual(manifest["entries"],15)
        self.assertEqual(len(manifest["tables"]),6)
        self.assertEqual((out/"snapshot"/(self.key+".csv")).read_bytes(),HEADER+ROW)
        for name,origin in (("ckan",s.CKAN),("dkan",s.DKAN)):
            text=(out/(name+".json")).read_text()
            self.assertNotIn("data.cms.gov",text)
            cards=json.loads(text)["dataset"]
            self.assertEqual(len(cards),15)
            self.assertEqual(sum("distribution" in r for r in cards),6)
            self.assertTrue(cards[0]["distribution"][0]["downloadURL"].startswith(origin+"/"))
        with self.assertRaises(FileExistsError):
            s.build(self.root,self.approved,out)
        with self.assertRaises(EvidenceError):
            s.catalogue(self.doc,{},"https://example.org")

    def test_pins(self):
        with self.assertRaises(EvidenceError):
            s.read(self.root,"0"*64)
        file=self.root/(self.key+".csv")
        file.write_bytes(HEADER+ROW*2)
        with self.assertRaises(EvidenceError):
            s.build(self.root,self.approved,self.root/"out")
        self.assertFalse((self.root/"out").exists())
        file.rename(self.root/"alias")
        file.symlink_to(self.root/"alias")
        with self.assertRaises(OSError):
            s.read_file(self.root,file.name,1024)
        with self.assertRaises(EvidenceError):
            s.read_file(self.root,"../alias",1024)
        with self.assertRaises(EvidenceError):
            s.read_file(self.root,"alias",1)

    def test_metadata(self):
        item=self.doc["entries"][0]
        for bad in (dict(id="../file"),dict(title="<b>link</b>"),dict(description="https://example.org"),
                    dict(id=self.doc["entries"][1]["id"]),dict(file=None),
                    dict(file=item["file"]|dict(url="http://localhost/evil")),
                    dict(keywords=["=formula"]),dict(description="a\u202eb")):
            self.doc["entries"][0]=item|bad
            with self.assertRaises(EvidenceError):
                s.read(self.root,self.save())

    def test_duplicate_metadata_only(self):
        self.doc["entries"][-1]["id"] = self.doc["entries"][-2]["id"]
        with self.assertRaises(EvidenceError):
            s.read(self.root,self.save())

    def test_table(self):
        fields,rows=s.table(HEADER+ROW*2)
        self.assertEqual(rows[0][0],"01")
        self.assertEqual(len(rows),2)
        for bad in (HEADER,HEADER+ROW*2001,HEADER+b"x,y\n",HEADER+ROW.replace(b"01,",b" =1,"),
                    HEADER.replace(b"Score",b"State Address")+ROW,HEADER.replace(b"Score",b"End Date")+ROW):
            with self.assertRaises(EvidenceError):
                s.table(bad)
        self.assertEqual(s.fingerprint([["x"],["z"]]),s.fingerprint([["z"],["x"]]))
        self.assertNotEqual(s.fingerprint(rows),s.fingerprint(rows[:1]))
        self.assertEqual(check.mapped(["Footnote - Score"]),["footnote__score"])
        with self.assertRaises(EvidenceError):
            check.mapped(["Score","score"])

    def test_switch_guard(self):
        with patch.object(lab,"compose") as compose, patch.object(lab.seed_procurement,"local_admin"):
            with self.assertRaises(EvidenceError):
                lab.switch("other")
            with patch.object(lab,"verify_files",side_effect=EvidenceError()):
                with self.assertRaises(EvidenceError):
                    lab.switch("ckan")
            compose.assert_not_called()

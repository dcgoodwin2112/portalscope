"""Rehearse bounded native queries and conditional backoff without touching real sites."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import catalogue_vocabulary as v
from .test_catalogue_native import response


class Vocabulary(unittest.TestCase):
    def exercise(self,site="dkan",sentinel=False):
        a = SimpleNamespace(platform=site,url=lambda path,params:(path,params))
        sent = []
        def read(adapter,url,purpose,*,task,until):
            self.assertTrue(task)
            path,p = url
            self.assertIs(adapter,a)
            if site=="ckan":
                self.assertEqual((path,p["rows"],p["start"]),("/api/3/action/package_search",8,0))
                query=p["q"]
            else:
                self.assertEqual((path,p["page-size"],p["page"]),("/api/1/search",8,1))
                query=p["fulltext"]
            sent.append(query)
            if query==v.SENTINEL:
                return response(site,["unexpected"] if sentinel else [])
            office,_,mode=query.partition(" ")
            if office.lower() not in v.native.OFFICES:
                return response(site,["top-secret"])
            i=v.native.OFFICES.index(office.lower())
            hit=v.native.target(site,office.lower())
            if mode=="transfers":
                # Do not use a fallback on a nonempty miss or a low-ranked target.
                return response(site,["wrong",hit] if i==0 else ["other"] if i==1 else [])
            if mode=="payment transactions" or (i==7 and not mode):
                return response(site,[])
            return response(site,[hit])
        with patch.object(v.native.portal,"adapter",return_value=a) as adapter,patch.object(
                v.native.aggregates,"read",side_effect=read),patch.object(Path,"read_bytes",return_value=b""),patch.object(
                v,"sha256",return_value=SimpleNamespace(hexdigest=lambda:v.native.cues.TRUST)):
            rows = v.collect(site)
            self.assertEqual(adapter.call_count,14)
            self.assertTrue(all(c.kwargs["model"] is False for c in adapter.call_args_list))
        self.assertEqual(len(sent),198)
        self.assertEqual(sent[:99],sent[99:][::-1])
        self.assertEqual(len(set(sent)),99)
        self.assertIn("Ash payment transactions",sent)
        self.assertIn("Willow transfers",sent)
        self.assertIn("payment",sent)
        self.assertIn("Ash",sent)
        self.assertNotIn("top-secret",str(rows))
        return rows

    def test_recovery(self):
        for site in v.native.SITES:
            rows=self.exercise(site)
            result=v.assess(rows)
            self.assertEqual(result["first"],result["repeat"])
            first=result["first"]
            self.assertEqual(first["standalone"]["transfers"],1)
            self.assertEqual(first["original"]["transfers"],dict(top1=0,top4=1,top8=1,empty=6,results=3))
            self.assertEqual(first["changes"]["transfers vs transfer"]["top1"],dict(gained=0,lost=8))
            self.assertEqual(first["changes"]["transfers vs transfer"]["top8"],dict(gained=0,lost=7))
            self.assertEqual(first["assisted"]["transfers"],dict(top1=5,top4=6,top8=6,empty=1,results=8,
                changes=dict(top1=dict(gained=5,lost=0),top8=dict(gained=5,lost=0)),extra=6))
            self.assertEqual(first["assisted"]["payment transactions"]["extra"],8)
            self.assertTrue(result["promising"]["transfers"]["top8"])
            for r in rows:
                if r["repeat"] and r["mode"]==5 and r["office"] is not None:
                    r.update(total=1,position=1)
            amended=v.assess(rows)
            self.assertFalse(amended["promising"]["transfers"]["top1"])
            self.assertEqual((amended["shifted"],amended["changed"]),(8,7))

    def test_exclusion(self):
        with self.assertRaises(v.native.aggregates.EvidenceError):
            self.exercise(sentinel=True)
        rows = self.exercise()
        for bad in (rows[:-1],rows[::-1],[dict(rows[0],position=1),*rows[1:]],
                    [dict(rows[0],mode=False),*rows[1:]],[dict(rows[0],raw="private"),*rows[1:]],
                    [dict(rows[0],total=True),*rows[1:]]):
            with self.assertRaises(v.native.aggregates.EvidenceError):
                v.assess(bad)
        with patch.object(v.native.aggregates,"read",side_effect=v.native.aggregates.EvidenceError()),patch.object(
                v.native.portal,"adapter"),patch.object(Path,"read_bytes",return_value=b""),patch.object(
                v,"sha256",return_value=SimpleNamespace(hexdigest=lambda:v.native.cues.TRUST)):
            with self.assertRaises(v.native.aggregates.EvidenceError):
                v.collect("ckan")

    def test_log(self):
        rows=self.exercise()
        with tempfile.TemporaryDirectory() as d,patch.object(v.native,"prepare",return_value=dict(snapshot="e"*64,inventory="f"*64,catalogue=53,disclosure="test")):
            path=Path(d)/"run"
            plan=v.prepare("dkan")
            self.assertEqual(plan["searches"],198)
            self.assertEqual(plan["overlap"][1]["title"],8)
            self.assertEqual(plan["overlap"][6]["description"],8)
            with patch.object(v.native,"ATTEMPTS",Path(d)/"markers"),patch.object(v,"collect",return_value=rows) as get:
                with patch("sys.argv",["lab","dkan","--consent","wrong","--out",str(path)]),patch("sys.stderr"),self.assertRaises(SystemExit):
                    v.main()
                get.assert_not_called()
                result=v.run("dkan",plan,path)
                self.assertEqual(v.verify(path,plan),result)
                self.assertEqual(path.stat().st_mode & 0o077,0)
                with self.assertRaises(FileExistsError):
                    v.run("dkan",plan,path)
                with self.assertRaises(FileExistsError):
                    v.run("dkan",plan|dict(consent="c"*64),Path(d)/"second")
                get.assert_called_once()
                path.write_text(path.read_text().replace('"shifted": 0','"shifted": 8'))
                with self.assertRaises(v.native.aggregates.EvidenceError):
                    v.verify(path,plan)
                with self.assertRaises(v.native.aggregates.EvidenceError):
                    v.run("ckan",plan|dict(consent="f"*64),Path(d)/"drift")
                self.assertEqual(json.loads((Path(d)/"drift").read_text()),dict(excluded=True))

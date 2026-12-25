"""Native search uses only fixed local targets, explicit result shapes and private aggregates."""
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from tools import catalogue_native as n


def response(site,ids):
    if site=="dkan":
        return dict(total=str(len(ids)),results={"dkan_dataset/"+key:dict(identifier=key) for key in ids})
    return dict(success=True,result=dict(count=len(ids),results=[dict(id=key,state="active",private=False) for key in ids]))


class Native(unittest.TestCase):
    def test_shape(self):
        for site in n.SITES:
            for values in ([],["source-a","source-b"]):
                self.assertEqual(n.parse(site,response(site,values)),(len(values),values))
            for values in [["../unsafe"],["x"]*9,list("abcdefghi")]:
                if site=="dkan" and values==["x"]*9:
                    continue
                with self.assertRaises(n.aggregates.EvidenceError):
                    n.parse(site,response(site,values))
        self.assertEqual(n.parse("dkan",dict(total="0",results=[])),(0,[]))
        c = response("ckan",["a"])
        for site,d in [
            ("ckan",dict(c,success=False)),("ckan",dict(c,success=1)),
            ("ckan",dict(c,result=dict(c["result"],count=True))),
            ("ckan",response("ckan",["x","x"])),
            ("ckan",dict(c,result=dict(count=1,results=[dict(id="a",state="active",private=True)]))),
            ("ckan",dict(c,result=dict(count=1,results=[dict(id="a",state="deleted",private=False)]))),
            ("dkan",dict(total="-1",results=[])),("dkan",dict(total=1,results=[])),
            ("dkan",dict(total=True,results=[dict(identifier="a")])),
            ("dkan",dict(total=1,results={"dkan_dataset/a":dict(identifier="x")}))]:
            with self.assertRaises(n.aggregates.EvidenceError):
                n.parse(site,d)

    def test_inventory(self):
        for site in n.SITES:
            a = SimpleNamespace(platform=site)
            targets = [n.target(site,office) for office in n.OFFICES]
            with patch.object(n,"search",side_effect=[(9,targets.copy()),(9,[targets[0]])]):
                with self.assertRaises(n.aggregates.EvidenceError):
                    n.inventory(a,None)
            for tail in (targets[-1],"missing","extra"):
                ids = targets[:-1]+["extra"]
                with patch.object(n,"search",side_effect=[(9,ids),(9,[tail])]):
                    if tail==targets[-1]:
                        self.assertEqual(n.inventory(a,None)[0],9)
                    else:
                        with self.assertRaises(n.aggregates.EvidenceError):
                            n.inventory(a,None)
        self.assertEqual(n.title_overlap({"ash":[None,dict(title="Distinct payments Ash")]}),
                         dict(office=1,payments=1,transactions=0,transfers=0))

    def test_request(self):
        slots = n.schedule()
        self.assertEqual(len(slots),64)
        self.assertEqual(slots[:32],[dict(s,repeat=False) for s in slots[32:][::-1]])
        for site in n.SITES:
            a = SimpleNamespace(platform=site,url=lambda path,p:(path,p))
            with patch.object(n.aggregates,"read",return_value=response(site,[])) as get:
                for s in slots:
                    n.search(a,77,s)
                    path,p = get.call_args.args[1]
                    term = s["office"].title()+dict(office="",payments=" payments",transfers=" transfers",
                                                   transactions=" payment transactions")[s["mode"]]
                    if site=="ckan":
                        self.assertEqual((path,p),("/api/3/action/package_search",dict(q=term,start=0,rows=8)))
                    else:
                        self.assertEqual((path,p),("/api/1/search",{"fulltext":term,"page-size":8,"page":1,"facets":"false"}))
                    self.assertEqual(get.call_args.kwargs,dict(task=True,until=77))
                with self.assertRaises(n.aggregates.EvidenceError):
                    n.search(a,77,dict(office="AND",mode="office"))
                self.assertEqual(get.call_count,64)

    def attempts(self,site):
        def fake(a,end,s):
            i = n.OFFICES.index(s["office"])
            pos = {"office":i+1 if i<6 else None,"payments":1,"transactions":8 if i<3 else None,
                   "transfers":2 if not s["repeat"] else None}[s["mode"]]
            ids = ["private"+str(j) for j in range(8)]
            if pos:
                ids[pos-1] = n.target(site,s["office"])
            if s["mode"]=="transfers" and s["repeat"]:
                return 0,[]
            return 14,ids
        with patch.object(n,"sha256",return_value=SimpleNamespace(hexdigest=lambda:n.cues.TRUST)),patch.object(Path,"read_bytes",return_value=b"test"),patch.object(n.portal,"adapter") as adapter,patch.object(n,"search",side_effect=fake):
            rows = list(n.collect(site))
            self.assertEqual(adapter.call_count,4)
            self.assertTrue(all(x.kwargs==dict(model=False) for x in adapter.call_args_list))
        return rows

    def test_outcomes(self):
        for site in n.SITES:
            rows = self.attempts(site)
            t = n.assess(rows)
            self.assertEqual(t["office"]["first"],dict(top1=1,top4=4,top8=6,empty=0))
            self.assertEqual(t["payments"]["decision"],"gain")
            self.assertEqual(t["office"]["gainRoom"],[2,2])
            self.assertEqual(t["transactions"]["decision"],"decline")
            self.assertEqual(t["transfers"]["decision"],"inconclusive")
            self.assertEqual(t["transfers"]["repeat"]["empty"],8)
            self.assertEqual([t["transfers"][k] for k in ("reordered","shifted","totalsChanged")],[8]*3)
            for bad in (rows[:-1],rows[::-1],[dict(rows[0],position=9),*rows[1:]],
                        [dict(rows[0],position=True),*rows[1:]],[dict(rows[0],fingerprint="private"),*rows[1:]]):
                with self.assertRaises((ValueError,n.aggregates.EvidenceError)):
                    n.assess(bad)

    def test_log(self):
        rows = self.attempts("ckan")
        plan = dict(consent="f"*64)
        with tempfile.TemporaryDirectory() as td,patch.object(n,"prepare",return_value=plan) as prepare,patch.object(
                n,"collect",return_value=rows) as collect:
            self.enterContext(patch.object(n,"ATTEMPTS",Path(td)/"attempts"))
            out = Path(td)/"run"
            with patch("sys.argv",["lab","ckan","--out",str(out),"--consent","bad"]),patch("sys.stderr"),self.assertRaises(SystemExit):
                n.main()
            collect.assert_not_called()
            result = n.run("ckan",plan,out)
            self.assertEqual(n.verify(out,plan),result)
            self.assertEqual(out.stat().st_mode & 0o077,0)
            self.assertNotIn("private",out.read_text())
            with self.assertRaises(FileExistsError):
                n.run("ckan",plan,out)
            with self.assertRaises(FileExistsError):
                n.run("ckan",plan,Path(td)/"again")
            out.write_text(out.read_text().replace('"gain"','"decline"'))
            with self.assertRaises(n.aggregates.EvidenceError):
                n.verify(out,plan)
            for reason in ("drift","search-failed"):
                folder=Path(td)/reason
                folder.mkdir()
                prepare.return_value = {}
                if reason=="search-failed":
                    collect.side_effect = n.aggregates.EvidenceError()
                with self.assertRaises(n.aggregates.EvidenceError):
                    n.run("ckan",dict(consent=n.digest(reason)),folder/"log")
                self.assertEqual(json.loads((folder/"log").read_text().splitlines()[-1])["excluded"],reason)

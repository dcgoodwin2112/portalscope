"""Rehearse all assigned slots offline with a first-item control."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import catalogue_shortlist as lab
from .test_catalogue_eight import snapshots, catalogue, read, response, Channel


class Shortlist(unittest.TestCase):
    def setUp(self):
        self.pool = lab.period.cards(snapshots(),"neutral")
        self.slots = list(lab.schedule(self.pool))

    def test_blind(self):
        cards = [dict(dataset=str(i),table="a",description="b") for i in range(4)]
        for query in ("all tied","A A 2 3"):
            selected = set()
            for perm in permutations(cards):
                indices = lab.select(query,perm,2)
                self.assertEqual(indices,sorted(indices))
                selected.add(tuple(sorted(perm[n]["dataset"] for n in indices)))
            self.assertEqual(len(selected),1)
        self.assertEqual(selected,{("2","3")})
        with self.assertRaises(ValueError):
            lab.select("q",cards*2,2)

    def test_schedule(self):
        self.assertEqual(len(self.slots),1280)
        self.assertEqual(lab.ARMS,("full","controlled","lexical4","lexical2"))
        for model,site in lab.old.CELLS:
            cell = [r for r in self.slots if (r["model"],r["site"])==(model,site)]
            slots = [r for r in cell if not r["repeat"]]
            self.assertEqual(len(slots),256)
            base = {(r["question"],r["original"],r["arm"]):r for r in slots}
            self.assertEqual(len(base),256)
            for arm in lab.ARMS:
                controls = [r for r in cell if r["repeat"] and r["arm"]==arm]
                self.assertEqual(Counter(r["original"] for r in controls),dict.fromkeys(range(1,9),2))
                self.assertEqual(Counter(r["style"] for r in controls),dict(prior=8,calendar=8))
                for r in controls:
                    self.assertIn(r|dict(repeat=False),cell[:cell.index(r)])
                for j in range(1,9):
                    first = 0
                    for i in range(8):
                        a = base[i,j,"full"]
                        b = base[i,j,arm]
                        first += slots.index(a)<slots.index(b)
                        self.assertEqual(a["style"],b["style"])
                        self.assertEqual(a["order"].index(i),j-1)
                        self.assertEqual([x for x in a["order"] if x in b["order"]],b["order"])
                        self.assertEqual(b["retained"],i in b["order"])
                        self.assertEqual(len(b["order"]),dict(full=8,controlled=4,lexical4=4,lexical2=2)[arm])
                        if arm=="controlled":
                            self.assertEqual(b["order"].index(i),(j-1)//2)
                            other = base[i,1+(j+3)%8,arm]
                            self.assertEqual([x for x in b["order"] if x!=i],[x for x in other["order"] if x!=i])
                    if arm!="full":
                        self.assertEqual(first,4)

    def test_gate(self):
        def changes(mode):
            rows = []
            for s in self.slots:
                if s["site"]!="dkan" or s["model"]!="gemma":
                    continue
                p = s["original"]
                good = s["arm"]=="controlled"
                if mode=="early":
                    good = good and p<=4
                if mode=="noise" and s["repeat"] and p<=4:
                    good = not good
                if mode=="harm":
                    good = not good
                if not s["retained"]:
                    rows.append(lab.trial(s,self.pool))
                    continue
                rows.append(s|dict(exposed=True,read=True,missed=[],source=good,factual=good,
                                   receipt=good,format=True,supported=good,position=s["order"].index(s["question"])+1,
                                   truncated=False))
            return lab.analyze(rows)["changes"]["controlled"]
        self.assertEqual(changes("clear")["decision"],"gain")
        self.assertEqual(changes("early")["decision"],"inconclusive")
        self.assertEqual(changes("harm")["decision"],"harm")
        self.assertEqual(changes("noise")["floor"],32)

    def test_rehearsal(self):
        def first(s):
            n = lab.old.COUNTS[s["order"][0]]
            return lab.period.staged.Model(Channel([catalogue(),read(1),response(json.dumps(dict(rows=n)))]),"test")
        with tempfile.TemporaryDirectory() as td, patch.object(lab.period.cues,"capture",return_value=snapshots()),patch.object(
                lab.q,"installation",return_value={}),patch.object(lab.period.scope,"local",side_effect=first) as local:
            pool, plan = lab.prepare()
            self.assertEqual(plan["maxRequests"],3792)
            self.assertEqual(len(plan["retention"]),16)
            out = Path(td)/"private"
            args = ["lab","--out",str(out),"--consent"]
            with patch("sys.argv",args+["wrong"]),patch("sys.stderr"),self.assertRaises(SystemExit):
                lab.main()
            local.assert_not_called()
            with patch("sys.argv",args+[plan["consent"]]),patch("sys.stdout"):
                lab.main()
                with self.assertRaises(FileExistsError):
                    lab.main()
            self.assertEqual(local.call_count,1264)
            self.assertEqual(out.stat().st_mode & 0o077,0)
            doc = out.read_text()
            result = lab.verify(out,pool,plan)
            self.assertEqual(result["eligible"],["lexical4"])
            self.assertEqual(result["totals"]["requests"],3792)
            _,*rows,footer = map(json.loads,doc.splitlines())
            self.assertEqual(footer,result)
            for g in result["groups"]:
                arms = g["arms"]
                self.assertEqual(arms["full"]["supported"],8)
                self.assertEqual([arms[a]["firstCard"] for a in lab.ARMS],[8,16,18,33])
                self.assertEqual([arms[a]["uniform"] for a in lab.ARMS],[8,16,16,30])
                self.assertEqual(arms["controlled"]["supported"],16)
                self.assertEqual(arms["controlled"]["late"]["supported"],0)
                self.assertEqual(arms["lexical2"]["filtered"],4)
                self.assertEqual(arms["lexical2"]["n"],60)
            for r in rows:
                if not r["retained"]:
                    self.assertEqual((r["requests"],r["supported"]),(0,False))
                    self.assertNotIn("factual",r)
            with self.assertRaises(ValueError):
                lab.assess(pool,rows[:-1])
            for change in (dict(error="failed"),dict(requests=2),dict(arm="other"),dict(source=not rows[0]["source"]),
                           dict(truncated=True),dict(position=99),dict(supported=not rows[0]["supported"])):
                with self.assertRaises(ValueError):
                    lab.assess(pool,[rows[0]|change,*rows[1:]])
            for text in (doc+json.dumps(footer),doc[:len(doc)//2],doc.replace("shortlist/1","stale")):
                out.write_text(text)
                with self.assertRaises((ValueError,KeyError)):
                    lab.verify(out,pool,plan)
            for failure in ("adapter-error","drift"):
                target = Path(td)/failure
                with patch("sys.argv",["lab","--out",str(target),"--consent",plan["consent"]]),patch.object(
                        lab,"trial",return_value=dict(error=failure=="adapter-error")),patch.object(
                        lab.q,"installation",side_effect=[{},{"drift":1}]),self.assertRaises((SystemExit,ValueError)):
                    lab.main()
                self.assertEqual(json.loads(target.read_text().splitlines()[-1])["excluded"],failure)

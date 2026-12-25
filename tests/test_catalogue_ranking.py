"""No portal traffic. Verify field provenance, schedules, decisions and complete replay."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from tools import catalogue_ranking as r
from .test_catalogue_eight import snapshots, Channel, catalogue, read, response


class Ranking(unittest.TestCase):
    def setUp(self):
        self.pool = r.period.cards(snapshots(),"neutral")
        self.cards = [row["card"] for row in self.pool["dkan"]["records"]]

    def test_parser(self):
        self.assertEqual(r.query_fields("unknown tokens"),{})
        self.assertEqual(r.query_fields("transfers or agreements in the full year ending in June 2025"),{})
        self.assertEqual(r.query_fields("transfers not quarterly"),{})
        self.assertEqual(r.query_fields("agreements transfers"),{})
        for i,(office,span,unit) in enumerate(r.old.KEYS):
            for style in r.period.STYLES:
                text = r.period.prompt(dict(study="rank",style=style,question=i))
                self.assertEqual(r.query_fields(text),dict(period=span,unit=unit))
            self.assertEqual(r.index_fields(self.cards[i]),dict(period=span,unit=unit))
        self.assertEqual(r.index_fields(dict(dataset="Unknown",description="Unknown")),{})
        self.assertEqual(r.index_fields(dict(dataset="Individual payment rows, Distinct paid contracts",
                                             description="Unknown")),{})

    def test_blind(self):
        for text in ("query without dates","transfers by Ash","Alder agreements in the first six months of 2025"):
            for mode in r.MODES:
                ranked,ties = r.ranked(text,self.cards,mode,1)
                blind = [dict(**x,ID="no",rows=7,answer=True) for x in reversed(self.cards)]
                order,other = r.ranked(text,blind,mode,1)
                self.assertEqual(ranked,[7-n for n in order])
                self.assertEqual(ties,other)
                if not r.query_fields(text):
                    self.assertEqual((ranked,ties),r.ranked(text,self.cards,"words",1))
        # Recognition breaks lexical ties only. It cannot demote a stronger word match.
        cards = deepcopy(self.cards)
        cards[1]["table"] = "unique word here"
        self.assertEqual(r.ranked("transfers unique word here",cards,"fields",0)[0][0],1)

    def test_design(self):
        for study,size in (("rank",960),("competition",320)):
            slots = list(r.schedule(study,self.pool))
            self.assertEqual(len(slots),size)
            self.assertEqual(slots,list(r.schedule(study,self.pool)))
            stats = r.preflight(study,slots)
            if study=="rank":
                self.assertEqual([stats[m]["uniqueFirst"] for m in r.MODES],[2,4,8,16])
                self.assertEqual([stats[m]["first"] for m in r.MODES],[30,40,48,64])
            for m,site in r.old.CELLS:
                cell = [s for s in slots if (s["model"],s["site"])==(m,site)]
                groups = r.grouped(study,cell)
                for a,b in r.pairs(study):
                    self.assertEqual(sum(list(g).index(a)<list(g).index(b) for g in groups),len(groups)//2)
                for g in groups:
                    self.assertEqual(set(g),set(r.ARMS[study]))
                    self.assertEqual(len({r.period.prompt(s) for s in g.values()}),1)
                    for arm,s in g.items():
                        i = s["question"]
                        order = s["order"]
                        if study=="rank":
                            self.assertEqual(sorted(order),list(range(8)))
                            if arm=="original":
                                self.assertEqual(order.index(i)+1,s["original"])
                            else:
                                self.assertEqual(s["retrieval"][arm]["position"],order.index(i)+1)
                        else:
                            self.assertEqual(len(set(order)),4)
                            self.assertEqual(order.index(i)+1,s["original"])
                            self.assertEqual([(i^j).bit_count() for j in order if j!=i],
                                             [1 if arm=="near" else 2]*3)
                for arm in r.ARMS[study]:
                    repeats = [s for s in cell if s["arm"]==arm and s["repeat"]]
                    self.assertEqual(len(repeats),len(groups)//4)
                    self.assertEqual(sum(x["style"]=="calendar" for x in repeats),len(repeats)//2)
                    for s in repeats:
                        self.assertIn(s|dict(repeat=False),cell[:cell.index(s)])
                if study=="rank":
                    for i in range(8):
                        for style in r.period.STYLES:
                            batch=[g["words"] for g in groups if g["words"]["question"]==i and g["words"]["style"]==style]
                            self.assertEqual(len(batch),4)
                            width=batch[0]["retrieval"]["words"]["top"]
                            for j in range(width):
                                self.assertEqual(sorted(Counter(s["order"][j] for s in batch).values()),[4//width]*width)

    def test_gate(self):
        for size in (32,64):
            strata=[(i%2,(i//2)%2,i%8) for i in range(size)]
            self.assertEqual(r.gate([0]*size,0,strata),"inconclusive")
            self.assertEqual(r.gate([1]*size,0,strata),"gain")
            self.assertEqual(r.gate([-1]*size,0,strata),"harm")
            self.assertEqual(r.gate([1]*size,size//4,strata),"inconclusive")
            for axis in (0,1):
                ds=[1 if not x[axis] else -1 if i<4 else 0 for i,x in enumerate(strata)]
                self.assertEqual(r.gate(ds,0,strata),"inconclusive")
            self.assertEqual(r.gate([int(i%8 in (0,3,4)) for i in range(size)],0,strata),"inconclusive")
            self.assertEqual(r.gate([-1 if i%8==0 else 1 for i in range(size)],0,strata),"inconclusive")

    def test_tied_count(self):
        slot = next(s for s in r.schedule("rank",self.pool) if s["question"]==1)
        def attempt(answer):
            provider = r.period.staged.Model(Channel([catalogue(),read(slot["order"].index(3)+1),response(answer)]),"test")
            with patch.object(r.period.scope,"local",return_value=provider):
                result = r.lab.trial(slot,self.pool)
            r.validate_row(result,slot)
            self.assertFalse(result["supported"])
            return result
        hit=attempt('{"rows":3}') | dict(missed=[],source=True,receipt=True,supported=True)
        with self.assertRaises(ValueError):
            r.validate_row(hit | dict(truncated=True,outcome="length"),slot)
        self.assertTrue(attempt('{"rows":3}')["factual"])
        self.assertFalse(attempt('{"rows":3} more')["format"])
        self.assertFalse(attempt('{"rows":3000}')["factual"])

    def test_cycle(self):
        def first(s):
            count = r.old.COUNTS[s["order"][0]]
            return r.period.staged.Model(Channel([catalogue(),read(1),response(json.dumps(dict(rows=count)))]),"test")
        with tempfile.TemporaryDirectory() as td, patch.object(r.period.cues,"capture",return_value=snapshots()),patch.object(
                r.q,"installation",return_value={}),patch.object(r.period.scope,"local",side_effect=first) as local:
            for study in r.ARMS:
                local.reset_mock()
                pool,plan = r.prepare(study)
                out = Path(td)/study
                args = ["lab",study,"--out",str(out),"--consent"]
                with patch("sys.argv",args+["wrong"]),patch("sys.stderr"),self.assertRaises(SystemExit):
                    r.main()
                local.assert_not_called()
                with patch("sys.argv",args+[plan["consent"]]),patch("sys.stdout"):
                    r.main()
                    with self.assertRaises(FileExistsError):
                        r.main()
                with patch("sys.argv",["lab",study,"--out",str(out)+"2","--consent",plan["consent"]]),self.assertRaises(FileExistsError):
                    r.main()
                self.assertEqual(local.call_count,plan["trials"])
                self.assertEqual(out.stat().st_mode & 0o077,0)
                result = r.verify(out,study,pool,plan)
                self.assertEqual(result["totals"]["requests"],plan["maxRequests"])
                for g in result["groups"]:
                    arms = g["arms"]
                    counts = [8,30,64] if study=="rank" else [8,8]
                    self.assertEqual([arms[k]["supported"] for k in r.ARMS[study]],counts)
                    self.assertEqual([arms[k]["first"] for k in r.ARMS[study]],counts)
                    self.assertTrue(all(x["net"]==0 for x in g["controls"].values()))
                header,*rows,footer=map(json.loads,out.read_text().splitlines())
                with self.assertRaises(ValueError):
                    r.assess(study,pool,rows[:-1])
                slot = next(r.schedule(study,pool))
                for change in (dict(source=not rows[0]["source"]),dict(position=99),dict(error="bad"),
                               dict(truncated=True),dict(supported=not rows[0]["supported"]),dict(read=False),
                               dict(tokens=-1),dict(free="never"),dict(missing=1),dict(arm="bad"),dict(requests=1),dict(missed=["bad"])):
                    with self.assertRaises(ValueError):
                        r.validate_row(rows[0]|change,slot)
                footer["totals"]["requests"]+=1
                out.write_text("\n".join(map(json.dumps,[header,*rows,footer])))
                with self.assertRaises(ValueError):
                    r.verify(out,study,pool,plan)
                for why in ("adapter-error","drift"):
                    file = Path(td)/(study+why)/"test"
                    file.parent.mkdir()
                    firstrow = rows[0]|dict(error="bad") if why=="adapter-error" else rows[0]
                    with patch("sys.argv",["lab",study,"--out",str(file),"--consent",plan["consent"]]),patch.object(
                            r.lab,"trial",side_effect=[firstrow,*rows[1:]]),patch.object(
                            r.q,"installation",side_effect=[{},{"changed":True}]),self.assertRaises((SystemExit,ValueError)):
                        r.main()
                    self.assertEqual(json.loads(file.read_text().splitlines()[-1])["excluded"],why)

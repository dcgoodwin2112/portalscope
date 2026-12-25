"""No provider or portal connections. Exercise complete study through a blind fake."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import catalogue_cues as lab
from .test_catalogue_eight import snapshots, catalogue, read, response, Channel


class Design(unittest.TestCase):
    def test_schedule(self):
        slots = list(lab.schedule())
        self.assertEqual(slots,list(lab.schedule()))
        self.assertEqual(len(slots),1152)
        for m,s in lab.old.CELLS:
            cell = [r for r in slots if (r["model"],r["site"])==(m,s)]
            base = [r for r in cell if not r["repeat"]]
            self.assertEqual(len(base),256)
            starts, transitions = [],[]
            for n in range(0,len(base),4):
                group = base[n:n+4]
                start = group[0]
                self.assertEqual(sorted(start["order"]),list(range(8)))
                self.assertTrue(all(r==start | dict(arm=r["arm"]) for r in group))
                arms = [r["arm"] for r in group]
                self.assertEqual(set(arms),set(lab.ARMS))
                transitions.extend(zip(arms,arms[1:]))
                starts.append((start["question"],start["order"].index(start["question"]),start["style"],arms[0]))
            self.assertEqual(sorted(Counter(transitions).values()),[16]*12)
            self.assertEqual(len({x[:2] for x in starts}),64)
            for axis in (0,1):
                self.assertEqual(len({(x[axis],*x[2:]) for x in starts}),64)
            for arm in lab.ARMS:
                repeats = [r for r in cell if r["repeat"] and r["arm"]==arm]
                self.assertEqual(sorted(r["question"] for r in repeats),list(range(8)))
                self.assertEqual(sorted(r["order"].index(r["question"]) for r in repeats),list(range(8)))
                self.assertEqual(sum(r["style"]=="direct" for r in repeats),4)
                for r in repeats:
                    self.assertIn(r | dict(repeat=False),cell[:cell.index(r)])

    def test_cards(self):
        pool = snapshots()
        titles = {}
        for arm in lab.ARMS:
            changed = lab.cards(pool,arm)
            for site in pool:
                for i,item in enumerate(changed[site]["records"]):
                    original = pool[site]["records"][i]
                    office,period,unit = lab.old.KEYS[i]
                    label = item["card"]["dataset"]
                    self.assertTrue(label.startswith(office.title()+" · "))
                    self.assertTrue(label.endswith(" · "+lab.old.LABELS[i]))
                    what,when = label.split(" · ")[1:3]
                    self.assertEqual((len(what),len(when)),(23,24))
                    self.assertEqual(what,lab.UNITS[unit] if arm in ("unit","both") else "Official ledger records")
                    self.assertEqual(when,lab.DATES[period] if arm in ("dates","both") else "Financial series archive")
                    day = "2025-01-01" if period=="half" else "2024-07-01"
                    self.assertEqual(lab.DATES[period],day+" to 2025-06-30")
                    self.assertNotIn(lab.DATES[period],original["card"]["description"])
                    self.assertIn(lab.UNITS[unit].lower(),lab.question(i,"direct"))
                    self.assertIn(lab.DATES[period],lab.question(i,"direct"))
                    self.assertNotIn(lab.UNITS[unit].lower(),lab.question(i,"paraphrase"))
                    self.assertIn(lab.PERIODS[period],lab.question(i,"paraphrase"))
                    self.assertIn("agreements" if unit=="contracts" else "transfers",lab.question(i,"paraphrase"))
                    titles[arm,i] = label
                    item["card"]["dataset"] = original["card"]["dataset"]
                    self.assertEqual(item,original)
        self.assertEqual(len(set(titles.values())),32)
        self.assertEqual(pool,snapshots())

    def test_pins(self):
        with patch.object(lab.old,"capture",return_value=snapshots()) as capture,patch.object(
                Path,"read_bytes",return_value=b"other"):
            with self.assertRaises(ValueError):
                lab.capture()
            capture.assert_not_called()
            with patch.object(lab,"TRUST",lab.hashlib.sha256(b"other").hexdigest()),self.assertRaises(ValueError):
                lab.capture()
            capture.assert_called_once()

    def test_contrasts(self):
        for checks in ((1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1)):
            arms = {k:{"supported":n} for k,n in zip(lab.ARMS,checks)}
            g,u,d,b = checks
            self.assertEqual(lab.effects(arms,"supported"),dict(unit=(u+b-g-d)/2,dates=(d+b-g-u)/2,interaction=g+b-u-d))
        self.assertEqual(lab.COMPARISONS,dict(unitOnly=("generic","unit"),datesOnly=("generic","dates"),
                       combined=("generic","both"),unitVsDates=("dates","unit"),
                       addUnit=("dates","both"),addDates=("unit","both")))


class Outcomes(unittest.TestCase):
    def simulate(self, good):
        rows = []
        for s in lab.schedule():
            ok = good(s)
            rows.append(dict(**s,position=s["order"].index(s["question"])+1, error=None,
                             exposed=True, read=True, requests=3, tokens=9, missing=0, truncated=False,
                             source=ok,receipt=ok,factual=True,format=True,supported=ok,outcome="answer",
                             missed=[] if ok else ["period"]))
        return rows

    def test_decisions(self):
        for winner in ("unit","dates"):
            rows = self.simulate(lambda s:s["arm"] in (winner,"both"))
            result = lab.assess(rows)
            self.assertEqual(result["winner"],winner)
            self.assertTrue(result["combinedGain"])
            for g in result["groups"]:
                direction = 1 if winner=="unit" else -1
                v = g["comparisons"]["unitVsDates"]
                self.assertTrue(v["ceiling"][winner])
                self.assertEqual(v["paraphraseNet"],32*direction)
                self.assertEqual(v["net"],64*direction)
                self.assertEqual(v["byTarget"],[8*direction]*8)
                self.assertEqual(v["byOrder"],[32*direction]*2)
                self.assertEqual(g["arms"]["generic"]["unsupportedCorrect"],64)
                self.assertEqual(g["effects"]["factual"]["unit"],0)
                self.assertEqual(g["effects"]["source"][winner],64)
                self.assertEqual(g["arms"][winner]["late"]["supported"],32)
            first = rows[0]
            for change in (dict(error="closed"),dict(position=1+((first['position']-1)^1)),dict(requests=4),dict(style="other"),dict(order=first["order"][::-1]),
                           dict(supported=not first["supported"]),dict(source=not first["source"])):
                with self.assertRaises(ValueError):
                    lab.assess([first|change]+rows[1:])
            with self.assertRaises(ValueError):
                lab.assess(rows[1:])

    def test_controls(self):
        rows = self.simulate(lambda s:s["arm"]=="unit" and (s["repeat"] or s["order"].index(s["question"])==0))
        result = lab.assess(rows)
        self.assertEqual(result["winner"],"unresolved")
        for g in result["groups"]:
            self.assertEqual(g["controls"]["unit"],dict(gained=7,lost=0,net=7))
            self.assertEqual(g["comparisons"]["unitOnly"]["floor"],56)
            self.assertEqual(g["comparisons"]["unitOnly"]["decision"],"inconclusive")
            self.assertEqual(g["comparisons"]["datesOnly"]["floor"],0)
            self.assertEqual(g["arms"]["unit"]["early"]["supported"],8)
            self.assertEqual(g["arms"]["unit"]["late"]["supported"],0)

    def test_rehearsal(self):
        pool = snapshots()
        channels = []
        def blind(slot):
            count = lab.old.COUNTS[slot["order"][0]]
            ch = Channel([catalogue(), read(1), response(json.dumps(dict(rows=count)))])
            channels.append(ch)
            return lab.scope.staged.Model(ch,"test",retries=0)
        with tempfile.TemporaryDirectory() as td,patch.object(lab,"capture",return_value=pool) as capture,patch.object(
                lab.q,"installation",return_value={}),patch.object(lab.scope,"local",side_effect=blind) as model:
            out = Path(td)/"trials"
            argv = ["lab","--out",str(out),"--consent"]
            plan = lab.preview(pool,{})
            with patch("sys.argv",argv+["bad"]),patch("sys.stderr"),self.assertRaises(SystemExit):
                lab.main()
            model.assert_not_called()
            with patch("sys.argv",argv+[plan["consent"]]),patch("sys.stdout"):
                lab.main()
                with self.assertRaises(FileExistsError):
                    lab.main()
            data = list(map(json.loads,out.read_text().splitlines()))
            self.assertEqual(out.stat().st_mode & 0o077,0)
            self.assertEqual(len(data),1154)
            self.assertEqual(data[0]["plan"],plan)
            self.assertEqual(data[-1]["totals"]["requests"],3456)
            self.assertEqual(plan["maxRequests"],3456)
            self.assertEqual(data[-1]["winner"],"unresolved")
            self.assertFalse(data[-1]["combinedGain"])
            for group in data[-1]["groups"]:
                for arm in group["arms"].values():
                    self.assertEqual(arm["supported"],8)
            for ch,row in zip(channels,data[1:-1],strict=True):
                self.assertEqual(json.loads(ch.sent[0]["messages"][-1]["content"])["question"],
                                 lab.question(row["question"],row["style"]))
                first = json.loads(ch.sent[1]["messages"][-1]["content"])["catalogue"][0]
                self.assertEqual(first,dict(number=1,**lab.cards(pool,row["arm"])[row["site"]]["records"][row["order"][0]]["card"]))
                self.assertNotIn("rows",first)
            capture.side_effect = [pool,{}]
            with patch("sys.argv",["lab","--out",str(out)+"2","--consent",plan["consent"]]),patch(
                    "sys.stdout"),patch.object(lab.scope,"run",return_value=dict(error=None)),self.assertRaises(SystemExit):
                lab.main()
            with patch("sys.argv",["lab","--out",str(out)+"3","--consent",plan["consent"]]),patch.object(
                    lab,"capture",return_value=pool),patch.object(lab.scope,"run",return_value=dict(error="closed")) as run,self.assertRaises(SystemExit):
                lab.main()
            run.assert_called_once()
            for suffix,reason in (("2","drift"),("3","adapter-error")):
                last = Path(str(out)+suffix).read_text().splitlines()[-1]
                self.assertEqual(json.loads(last)["excluded"],reason)

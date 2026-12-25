"""Offline first-turn and paired title experiments, including an end-to-end rehearsal."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import catalogue_period as lab
from .test_catalogue_eight import snapshots, catalogue, read, response, Channel, Call


class Design(unittest.TestCase):
    def test_inputs(self):
        pool = snapshots()
        for arm in lab.ARMS:
            records = lab.cards(pool,arm)["dkan"]["records"]
            for i,r in enumerate(records):
                office,span,unit = lab.old.KEYS[i]
                card = r["card"]
                when = {"neutral":"Financial series archive","iso":lab.cues.DATES[span],
                        "duration":("06" if span=="half" else "12")+" months to 30 Jun 2025"}[arm]
                self.assertEqual(len(when),24)
                self.assertEqual(card["dataset"]," · ".join([office.title(),lab.cues.UNITS[unit],when,lab.old.LABELS[i]]))
                card["dataset"] = pool["dkan"]["records"][i]["card"]["dataset"]
                self.assertEqual(r,pool["dkan"]["records"][i])
        self.assertEqual(pool,snapshots())
        self.assertEqual(lab.CONTRASTS,{"durationVsISO":("iso","duration"),
                         "durationVsNeutral":("neutral","duration"),"isoVsNeutral":("neutral","iso")})

    def test_period(self):
        slots = list(lab.schedule("period"))
        self.assertEqual(slots,list(lab.schedule("period")))
        self.assertEqual(len(slots),960)
        self.assertEqual(len(set(map(lab.prompt,slots))),16)
        for model,site in lab.old.CELLS:
            cell = [r for r in slots if (r["model"],r["site"])==(model,site)]
            base = [r for r in cell if not r["repeat"]]
            pairs = {}
            for k in range(0,len(base),3):
                group = base[k:k+3]
                first = group[0]
                self.assertEqual(set(s["arm"] for s in group),set(lab.ARMS))
                for s in group:
                    self.assertEqual(s,first | dict(arm=s["arm"]))
                q,order = first["question"],first["order"]
                self.assertEqual(sorted(order),list(range(8)))
                pairs[q,order.index(q)] = group
            self.assertEqual(len(pairs),64)
            for a,b in lab.CONTRASTS.values():
                for p in range(8):
                    seq = [[s["arm"] for s in pairs[i,p]] for i in range(8)]
                    self.assertEqual(sum(x.index(a)<x.index(b) for x in seq),4)
            for i in range(8):
                self.assertEqual(sum(pairs[i,p][0]["style"]=="prior" for p in range(4)),2)
                for j in range(4):
                    a,b = pairs[i,j][0],pairs[i,j+4][0]
                    self.assertEqual(lab.prompt(a),lab.prompt(b))
                    self.assertEqual([v for v in a["order"] if v!=i],[v for v in b["order"] if v!=i])
                    if a["style"]=="calendar":
                        self.assertIn("January 2025" if i%4<2 else "July 2024",lab.prompt(a))
                    else:
                        self.assertEqual(lab.prompt(a),lab.cues.question(i,"paraphrase"))
            for arm in lab.ARMS:
                control = [s for s in cell if s["repeat"] and s["arm"]==arm]
                self.assertEqual(Counter(r["question"] for r in control),dict.fromkeys(range(8),2))
                self.assertEqual(Counter(r["order"].index(r["question"]) for r in control),dict.fromkeys(range(8),2))
                self.assertEqual(Counter(r["style"] for r in control),dict(prior=8,calendar=8))
                for s in control:
                    self.assertIn(s|dict(repeat=False),cell[:cell.index(s)])

    def test_probe(self):
        rows = list(lab.schedule("access"))
        self.assertEqual(len(rows),256)
        self.assertEqual(len(set(map(lab.prompt,rows))),8)
        for s in rows:
            prompt = lab.prompt(s)
            self.assertEqual(s["repeat"],s["block"]>0)
            self.assertEqual("agreements" in prompt,s["arm"] in ("unit","both"))
            self.assertEqual("first half" in prompt,s["arm"] in ("time","both"))
            if s["arm"]=="original":
                self.assertEqual(prompt,lab.cues.question(s["question"],"direct"))
        s = next(s for s in rows if s["arm"]=="original" and s["question"]==1)
        ch = Channel([catalogue(),read(1),response('{"rows":6}')])
        lab.scope.run(dict(s,order=list(range(8))),snapshots(),lab.staged.Model(ch,"test"),question=lab.cues.question(1,"direct"))
        other = Channel([catalogue()])
        r = lab.probe(s,lab.staged.Model(other,"test"))
        self.assertTrue(r["access"])
        self.assertEqual(other.sent,[ch.sent[0]])
        self.assertNotIn("score",r)

    def test_categories(self):
        call = Call("x","catalogue",{})
        for text,calls,stop,label in [
            ("",[],"length","length"), ("",[],"end","empty"), ("oops",[],"end","plain"),
            ("",[call],"end","unexpected-stop"), ("",[call,call],"tool","multiple"), ("oops",[call],"tool","mixed"),
            ("",[Call("x","read",{})],"tool","wrong-action"),
            ("",[Call("x","catalogue",None)],"tool","invalid-arguments"),
            ("",[Call("x","catalogue",{"key":1})],"tool","extra-arguments")]:
            reply = lab.q.providers.Reply(text=text,calls=tuple(calls),stop=stop)
            self.assertEqual(lab.category(reply),label)
            self.assertEqual(lab.staged.catalogue_failure(reply),label)

    def test_bands(self):
        for a,b,label in [("00110000","11111100","gain"),("11111100","00110000","harm"),
                          ("11000000","01111111","inconclusive"),("00000000","11111000","inconclusive"),
                          ("11100000","11111111","inconclusive")]:
            v = lab.access_change(list(map(int,a)),list(map(int,b)))
            self.assertEqual(v["decision"],label)

    def test_gate(self):
        def change(deltas,noise=0):
            groups = []
            for i,d in enumerate(deltas):
                pair = dict(a=dict(question=i%8,supported=d<0,style=lab.STYLES[(i//2)%2]),b=dict(supported=d>0))
                groups.append(dict(reversed(list(pair.items()))) if i%2 else pair)
            return lab.compare(groups,dict(a=dict(net=0),b=dict(net=noise)),"a","b")
        self.assertEqual(change([1]*8,1)["decision"],"gain")
        self.assertEqual(change([-1]*8)["decision"],"harm")
        self.assertEqual(change([1]*8,-2)["decision"],"inconclusive")
        self.assertEqual(change([1]*7)["decision"],"inconclusive")
        # Isolate the style and order gates while every target still has net gains.
        for axis in (1,2):
            d = [1]*32
            for j in range(32):
                if (j//axis)%2:
                    d[j] = -1 if j//8==0 else 0
            self.assertEqual(change(d)["decision"],"inconclusive")
        for d in ([1,1,-1,0]*8,[1,-1,1,0]*8,[1,1,0,0,0,0,0,0]*4,[1]*7+[-1]+[1]*7+[-1]):
            self.assertEqual(change(d)["decision"],"inconclusive")


class Rehearsal(unittest.TestCase):
    def test_cycle(self):
        def blind(s):
            replies = [catalogue()]
            if s["study"]=="period":
                count=lab.old.COUNTS[s["order"][0]]
                replies.extend([read(1),response(json.dumps(dict(rows=count)))])
            return lab.staged.Model(Channel(replies),"test",retries=0)
        pool = snapshots()
        with tempfile.TemporaryDirectory() as td, patch.object(lab.cues,"capture",return_value=pool),patch.object(
                lab.q,"installation",return_value={}),patch.object(lab,"local",side_effect=blind) as local:
            for study,limit in [("access",256),("period",2880)]:
                local.reset_mock()
                plan = lab.preview(study,pool,{})
                self.assertEqual(plan["maxRequests"],limit)
                out = Path(td)/study
                argv = ["lab",study,"--out",str(out),"--consent"]
                with patch("sys.argv",argv+["bad"]),patch("sys.stderr"),self.assertRaises(SystemExit):
                    lab.main()
                local.assert_not_called()
                with patch("sys.argv",argv+[plan["consent"]]),patch("sys.stdout"):
                    lab.main()
                    with self.assertRaises(FileExistsError):
                        lab.main()
                header,*rows,result = map(json.loads,out.read_text().splitlines())
                self.assertEqual(out.stat().st_mode & 0o077,0)
                self.assertEqual(header["plan"],plan)
                self.assertEqual(result["totals"]["requests"],limit)
                for g in result["groups"]:
                    if study=="access":
                        self.assertEqual(len(g["variants"]),8)
                        self.assertEqual(g["ashToAlder"]["net"],0)
                        self.assertEqual(g["variants"]["ash-original"]["band"],"stable-access")
                        self.assertTrue(all(v["valid"]==8 and v["repeats"]==7 for v in g["variants"].values()))
                    else:
                        for a in g["arms"].values():
                            self.assertEqual((a["n"],a["supported"],a["lateChange"]["source"]["net"]),(64,8,-8))
                            self.assertEqual(a["tiedTarget"],48)
                            self.assertEqual(a["early"]["supported"],8)
                            self.assertEqual(a["late"]["supported"],0)
                            self.assertGreater(a["unsupportedCorrect"],0)
                        self.assertEqual(g["controls"]["duration"]["net"],0)
                if study=="period":
                    self.assertEqual(result["winner"],"unresolved")
                    for arm in lab.ARMS:
                        changed = [r|dict(supported=r["arm"]==arm,source=r["arm"]==arm,receipt=r["arm"]==arm,
                                         factual=True,missed=[] if r["arm"]==arm else ["period"]) for r in rows]
                        self.assertEqual(lab.assess(study,changed)["winner"],arm)
                for change in (dict(error="failed"),dict(requests=2),dict(arm="other"),
                               dict(access=False) if study=="access" else dict(source=not rows[0]["source"])):
                    with self.assertRaises(ValueError):
                        lab.assess(study,[rows[0]|change,*rows[1:]])
                with self.assertRaises(ValueError):
                    lab.assess(study,rows[:-1])
                for suffix,reason in (("1","adapter-error"),("2","drift")):
                    args = argv.copy()
                    args[3]+=suffix
                    with patch("sys.argv",args+[plan["consent"]]),patch.object(lab,"probe",return_value=dict(error="failed" if suffix=="1" else None)),patch.object(
                            lab.scope,"run",return_value=dict(error="failed" if suffix=="1" else None)),patch.object(
                            lab.q,"installation",side_effect=[{},{"changed":True}]),self.assertRaises(SystemExit):
                        lab.main()
                    self.assertEqual(json.loads(Path(args[3]).read_text().splitlines()[-1])["excluded"],reason)

import json
import tempfile
from collections import Counter
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import catalogue_scope as lab
from .test_catalogue_eight import snapshots, catalogue, read, response, Channel


class Scope(unittest.TestCase):
    def test_balance(self):
        for study,n in (("diagnostic",64),("titles",576)):
            slots = list(lab.schedule(study))
            self.assertEqual(slots,list(lab.schedule(study)))
            self.assertEqual(len(slots),n)
            for model,site in lab.old.CELLS:
                cell = [s for s in slots if (s["model"],s["site"])==(model,site)]
                primary = [s for s in cell if not s["repeat"]]
                self.assertEqual(len(primary),16 if n==64 else 128)
                for a,b in zip(primary[::2],primary[1::2]):
                    self.assertEqual(a|dict(arm=b["arm"]),b)
                    self.assertNotEqual(a["arm"],b["arm"])
                    self.assertEqual(sorted(a["order"]),list(range(8)))
                if study=="diagnostic":
                    self.assertEqual(sorted(Counter(s["arm"] for s in primary[::2]).values()),[4,4])
                    continue
                for arm in lab.ARMS[study]:
                    repeated = [s for s in cell if s["repeat"] and s["arm"]==arm]
                    self.assertEqual(sorted(s["question"] for s in repeated),list(range(8)))
                    self.assertEqual(sorted(s["order"].index(s["question"]) for s in repeated),list(range(8)))
                    for r in repeated:
                        self.assertIn(r | dict(repeat=False),cell[:cell.index(r)])
                for ncard in range(8):
                    first = primary[::2]
                    subset = [s for s in first if s["question"]==ncard]
                    self.assertEqual(sorted(s["order"].index(ncard) for s in subset),list(range(8)))
                    for sub in (subset,[s for s in first if s["order"][ncard]==s["question"]]):
                        self.assertEqual(Counter(s["arm"] for s in sub),dict(neutral=4,explicit=4))

    def test_projection(self):
        original = snapshots()
        changed = lab.explicit(original)
        self.assertEqual(original,snapshots())
        for i,row in enumerate(changed["ckan"]["records"]):
            title = row["card"]["dataset"]
            for text in ("Ash" if i<4 else "Alder","Jan" if i%4<2 else "Jul","contracts" if i%2 else "payment"):
                self.assertIn(text,title)
            row["card"]["dataset"] = original["ckan"]["records"][i]["card"]["dataset"]
            self.assertEqual(row, original["ckan"]["records"][i])
        self.assertNotEqual(lab.preview("titles",original,{})["consent"],lab.preview("diagnostic",original,{})["consent"])

    def test_gate(self):
        controls = {"first":{"net":0},"second":{"net":0}}
        for qs,order,expected in [([1,2,3,2],[8,0],"gain"),([1,2,3,1],[3,4],"inconclusive"),
             ([3,2,3],[4,4],"inconclusive"),([1,2,3,4,-2],[5,3],"inconclusive"),
             ([1,2,3,3,-1],[4,4],"gain"),([2,2,2,2],[9,-1],"inconclusive"),
             ([-2]*4,[-2,-6],"harm")]:
            self.assertEqual(lab.gate(sum(qs),qs,order,controls),expected)
        controls["second"]["net"]=-1
        self.assertEqual(lab.gate(8,[2]*4,[4,4],controls),"inconclusive")

    def test_categories(self):
        for text,expected in [('','empty'),('no','non-json'),('```json','fenced'),('{"n":2}','shape'),
              ('{"read":2}','accepted'),('{"read":false}','noninteger'),('{"read":9}','out-of-range'),
              ('{"read":2,"read":2}','encoding'),('{"','malformed')]:
            self.assertEqual(lab.classify(lab.q.providers.Reply(text=text,stop="end")),expected)

    def test_boundaries(self):
        pool = snapshots()
        for arm in ("typed","schema"):
            slot = next(s for s in lab.schedule("diagnostic") if s["arm"]==arm)
            ch = Channel([catalogue(),response('{"read":1}'),response('{"rows":5}')])
            row = lab.run(slot,pool,lab.Diagnostic(ch,"test",retries=0))
            self.assertEqual(row["category"],"accepted")
            self.assertEqual(["response_format" in b for b in ch.sent],[False,arm=="schema",False])
        for n in (2,8):
            records = pool["dkan"]["records"][:n]
            records[0]["card"]["key"] = "private"
            for value in (0,n+1,True,1.0,n):
                ch = Channel([catalogue(),read(value),response('{"rows":5}')])
                model = lab.staged.Model(ch,"test",retries=0)
                def ask(msg,tools):
                    return model.complete(lab.staged.SYSTEM,msg,tools,2048)
                result = lab.staged.challenge("https://example.org/","How many?",records,n,ask)
                self.assertEqual(result["delivered"],value==n)
                self.assertEqual(ch.sent[1]["tools"][0]["function"]["parameters"]["properties"]["number"]["maximum"],n)
                self.assertNotIn("rows",ch.sent[1]["messages"][-1]["content"])
                self.assertNotIn("private",ch.sent[1]["messages"][-1]["content"])
                if value==n:
                    self.assertNotIn("tools",ch.sent[-1])
                    self.assertEqual(json.loads(ch.sent[-1]["messages"][-1]["content"])["records"],records[n-1]["rows"])
            hop = read(1)
            doc = json.loads(hop.body)
            doc["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = '{"number":1,"number":1}'
            hop.body = json.dumps(doc).encode()
            ch = Channel([catalogue(),hop])
            model = lab.staged.Model(ch,"test")
            self.assertFalse(lab.staged.challenge("url","question",records,n,ask)["delivered"])

    def test_rehearsal(self):
        pool = snapshots()
        def blind(slot):
            count = lab.old.inputs(slot,pool)[1][0]["rows"]
            schema = slot["arm"] in lab.ARMS["diagnostic"]
            ch = Channel([catalogue(), response('{"read":1}') if schema else read(1),
                          response(json.dumps(dict(rows=count)))])
            return (lab.Diagnostic if schema else lab.staged.Model)(ch,"test",retries=0)

        with tempfile.TemporaryDirectory() as td,patch.object(lab.old,"capture",return_value=pool),patch.object(
                lab.q,"installation",return_value={}),patch.object(lab,"local",side_effect=blind) as model:
            for study in lab.SEEDS:
                model.reset_mock()
                out = Path(td)/study
                argv = ["lab",study,"--out",str(out),"--consent"]
                plan = lab.preview(study,pool,{})
                with patch("sys.argv",argv+["bad"]),patch("sys.stderr"),self.assertRaises(SystemExit):
                    lab.main()
                model.assert_not_called()
                with patch("sys.argv",argv+[plan["consent"]]),patch("sys.stdout"):
                    lab.main()
                    with self.assertRaises(FileExistsError):
                        lab.main()
                data = list(map(json.loads,out.read_text().splitlines()))
                self.assertEqual(len(data),plan["trials"]+2)
                result = data[-1]
                self.assertEqual(result["totals"]["requests"],plan["maxRequests"])
                self.assertEqual(result["decision"],"inconclusive" if study=="titles" else "qualified")
                for group in result["groups"]:
                    self.assertEqual(group["net"],0)
                    for arm in group["arms"].values():
                        self.assertEqual(arm["supported"],8 if study=="titles" else 1)
                with self.assertRaises(ValueError):
                    lab.assess(study,data[2:-1])
                with self.assertRaises(ValueError):
                    lab.assess(study,data[-2:0:-1])
                rows = data[1:-1]
                with self.assertRaises(ValueError):
                    lab.assess(study,[rows[0] | dict(block=99)]+rows[1:])
                if study=="diagnostic":
                    with self.assertRaises(ValueError):
                        lab.assess(study,[rows[0] | dict(category="absent")]+rows[1:])
                else:
                    all_correct = [r | dict(source=True,receipt=True,factual=True,supported=True) for r in rows]
                    self.assertEqual(lab.assess(study,all_correct)["decision"],"insufficient-room")

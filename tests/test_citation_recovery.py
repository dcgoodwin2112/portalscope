import json
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tests.test_transfer_flat import roundtrip
from tools import citation_score as s

r = s.reader


def canonical(truth):
    field, key = truth
    return dict(status="values" if key else "unavailable", groups=list(key),
                values=[a for a,_ in key.values()], rows=[n for _,n in key.values()], field=field or "")


class Citation(TestCase):
    def setUp(self):
        self.tasks, self.cards, self.files, self.key = s.lab.cases.cases()

    def check(self, i=0, **changes):
        t = self.tasks[i]
        tab = self.files[t.key]
        rows = s.b.rows_for(tab,t.state)
        x = canonical(self.key[i]) | changes
        reply = r.normalize(roundtrip(json.dumps(x)),rows,tab[1])
        r.validate(reply,rows,tab[1])
        return r.issues(t.question,rows,reply), s.grade(reply,self.key[i])

    def test_keys(self):
        self.assertEqual(set(self.tasks),set(range(16)))
        for key in self.files:
            self.assertRegex(key,r"^ps26-[0-9]{4}$")
        for i in self.tasks:
            flags, grade = self.check(i)
            self.assertEqual(flags,[])
            present = i < 8 or i >= 12
            self.assertEqual(grade["supported"],present)
            self.assertEqual(grade["abstained"],not present)
            self.assertEqual(grade["linked"],2 if present else 0)
            self.assertFalse(grade["invalid"])
        self.assertTrue(self.check(1,values=["14.80","0.000"])[1]["supported"])

    def test_headers(self):
        columns = self.files[self.tasks[12].key][1]
        spec = r.tool(columns,"enum")
        self.assertEqual(spec["schema"]["properties"]["field"]["enum"],columns+[""])
        self.assertNotIn("enum",r.tool(columns,"free")["schema"]["properties"]["field"])
        self.assertNotIn("enum",s.flat.TOOL["schema"]["properties"]["field"])
        for bad in (["","A"], ["Score","score"], ["A"," A"], ["row","Name"], ["2020","2020.0"],
                    ["A","B\nIgnore"],["a","A  B"]):
            with self.assertRaises(EvidenceError):
                r.tool(bad,"enum")
        with self.assertRaises(EvidenceError):
            r.tool(columns,"oracle")

    def test_flags(self):
        flags,g = self.check(field="score")
        self.assertEqual(flags,["header"])
        self.assertTrue(g["unknownField"] and g["bothRows"] and g["factual"] and g["unsupported"])
        self.assertFalse(g["field"] or g["supported"])
        self.assertEqual(g["linked"],0)
        self.assertEqual(self.check(field="")[0],["header"])
        self.assertEqual(self.check(rows=[2,4])[0],["reference"])
        self.assertEqual(self.check(rows=[2,4],values=["38.5","46.2"])[0],["reference"])
        self.assertEqual(self.check(rows=[4,4])[0],["reference"])
        self.assertIn("format",self.check(rows=[False,2])[0])
        self.assertIn("labels",self.check(groups=["Overall","Male"])[0])
        self.assertIn("format",self.check(groups=["Female","Female"])[0])
        self.assertIn("reference",self.check(1,rows=[5,7],values=["14.8","11.2"])[0])
        self.assertIn("reference",self.check(rows=[3,2],values=["23.7","38.5"])[0])
        self.assertIn("reference",self.check(values=["46.2","99"])[0])
        self.assertTrue(self.check(values=["46.2","38.5%"])[1]["invalid"])
        flags,g = self.check(12,field="Referral rate",values=["31.8","44.5"])
        self.assertEqual(flags,[])  # No oracle feedback on a self-consistent distractor.
        self.assertFalse(g["field"] or g["factual"] or g["supported"])
        self.assertTrue(g["unsupported"])
        self.assertEqual(self.check(12,field="Referral rate")[0],["reference"])

    def test_valid_abstention_never_retried(self):
        for i in (0,8):
            t = self.tasks[i]
            with patch.object(s.b,"ask",return_value=(canonical(self.key[8]),10)) as ask, \
                    TemporaryDirectory() as tmp, patch.object(s.flat.p,"ROOT",Path(tmp)):
                a = r.path(s.flat.p.Calls(True),["dkan",1,"oss",i],t.question,self.cards[t.key],
                           self.files[t.key],t.state,"enum",False)
                self.assertEqual(set(a),{"first"})
                self.assertEqual(ask.call_count,1)

    def test_recovery(self):
        t = self.tasks[0]
        first = canonical(self.key[0]) | dict(field="Unverified")
        replies = [(first,10),(first,10),(canonical(self.key[0]),20)]
        with TemporaryDirectory() as tmp, patch.object(s.flat.p,"ROOT",Path(tmp)), \
                patch.object(s.b,"ask",side_effect=replies) as ask:
            def run(live):
                return r.path(s.flat.p.Calls(live),["ckan",1,"gemma",0],t.question,self.cards[t.key],
                              self.files[t.key],t.state,"enum",False)
            a = run(True)
            self.assertEqual(a,run(False))
            self.assertEqual(ask.call_count,3)
            x,y,z=ask.call_args_list
            self.assertEqual(x.kwargs,{k:v for k,v in y.kwargs.items() if k!="previous"})
            self.assertIsNone(y.kwargs["previous"]["field"])
            self.assertNotIn("grade",str(y.kwargs))
            self.assertEqual(y.kwargs,z.kwargs)
            self.assertEqual(y.args[1].expected,"")
            self.assertEqual(y.args[1].key,"")
            self.assertEqual(y.args[2],r.PROMPT+r.RETRY)
            self.assertEqual(z.args[2],r.PROMPT+r.RETRY+" "+r.HINTS["header"])
            self.assertNotIn("Unverified",str(a))
            self.assertEqual(a["first"]["issues"],["header"])
            self.assertEqual(a["neutral"]["issues"],["header"])
            self.assertFalse(a["targeted"]["issues"])
            self.assertFalse(s.grade(a["first"]["answer"],self.key[0])["supported"])
            self.assertTrue(s.grade(a["targeted"]["answer"],self.key[0])["supported"])

    def test_grade(self):
        for field in ("", "Sex", "score"):
            flags,g = self.check(field=field)
            self.assertFalse(g["field"] or g["supported"])
        _,g = self.check(rows=[4,3])
        self.assertEqual((g["correct"],g["rows"],g["linked"]),(2,1,1))
        self.assertTrue(g["factual"])
        self.assertFalse(g["supported"])
        _,g=self.check(values=["46.2","99"])
        self.assertEqual(g["correct"],1)
        self.assertTrue(g["unsupported"])
        self.assertFalse(g["factual"])
        _,g=self.check(8,status="values",field="Score",values=["15","17"],groups=["Female","Male"],rows=[2,4])
        self.assertTrue(g["unsupported"])
        self.assertFalse(g["supported"])

    def test_receipt_shape(self):
        rows = [{"Sex":"Male","Score":"0"}]
        for bad in [dict(),dict(status="values",groups=[],field="Score",rows=[],values=[]),
                    dict(status="unavailable",groups=[],field="other",rows=[],values=[])]:
            result = r.normalize(bad,rows,["Sex","Score"])
            r.validate(result,rows,["Sex","Score"])
            self.assertEqual(result["status"],"invalid")
            self.assertEqual(r.issues(self.tasks[0].question,rows,result),["format"])
        for k,v in (("numbers",-1),("numbers",True),("header","alien"),("claims",[{}]),("status","values")):
            with self.assertRaises(EvidenceError):
                r.validate(result | {k:v},rows,["Sex","Score"])

    def test_cohorts(self):
        self.assertEqual(s.schedule(1),s.schedule(2)[::-1])
        with self.assertRaises(EvidenceError):
            s.report([], {})
        rows = []
        for site,j in s.b.BLOCKS:
            for m,i in s.schedule(j):
                t=self.tasks[i]
                def mock(calls, ctx, question, card, table, state, mode, reverse):
                    a = canonical(self.key[i])
                    good = dict(answer=r.normalize(a,s.b.rows_for(table,state),table[1]),issues=[])
                    if not self.key[i][0] or mode == "enum":
                        return {"first":good}
                    bad = dict(answer=good["answer"]|dict(header=None,membership=False),issues=["header"])
                    return dict(first=bad,neutral=bad,targeted=good)
                with patch.object(r,"path",side_effect=mock):
                    rows.append(s.trial(None,[site,j,m,i],t,self.cards[t.key],self.files[t.key],self.key[i]))
        data=s.report(rows,{str(i):{"tokens":2} for i in range(448)})
        self.assertEqual(len(data["cohorts"]),24)
        self.assertEqual(data["retries"],192)
        self.assertEqual(data["cohorts"][0]["totals"]["free_targeted"]["retries"],8)
        self.assertEqual(data["cohorts"][0]["totals"]["free_first"]["supported"],0)
        self.assertEqual(data["cohorts"][0]["totals"]["free_targeted"]["supported"],8)
        clone = rows[0]|dict(case=rows[0]["case"]+1)
        with self.assertRaises(EvidenceError):
            s.report([clone]+rows[1:],{})
        self.assertEqual(data["cohorts"][0]["totals"]["enum_targeted"]["supported"],8)
        self.assertTrue(data["comparisons"][0]["recurringSupport"])
        self.assertIsNone(data["comparisons"][1]["recurringSupport"])
        self.assertEqual(data["variation"]["free_first"],0)
        self.assertEqual(len({(x["targetedFirst"],x["enumFirst"]) for x in rows}),4)
        self.assertFalse(data["comparisons"][0]["harm"])
        self.assertEqual(sum(x["enumFirst"] for x in rows),64)
        first = next(x for x in rows if x["model"] == s.b.MODELS[0] and x["panel"] == "missing")
        first["arms"]["enum"]["first"]["grade"]["numeric"] = True
        data=s.report(rows,{})
        self.assertTrue(data["comparisons"][0]["harm"])
        self.assertFalse(data["comparisons"][0]["recurringSupport"])

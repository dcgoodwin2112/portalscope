import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tests.test_citation_recovery import canonical
from tests.test_transfer_flat import roundtrip
from tools import column_score as s

r = s.reader


class Columns(TestCase):
    def setUp(self):
        self.fx = s.lab.cases.cases()
        self.tasks,self.cards,self.tables,self.truth = self.fx

    def answer(self, i, stage="first", **changes):
        t = self.tasks[i]
        table = self.tables[t.key]
        args = canonical(self.truth[i]) | changes
        obs = r.observation(roundtrip(json.dumps(args)),s.b.rows_for(table,t.state),table[1],stage)
        return obs["answer"]

    def test_matched_tables(self):
        self.assertEqual(len(self.tables),16)
        for i in range(0,24,2):
            a,b = self.tasks[i],self.tasks[i+1]
            self.assertEqual(a.question,b.question)
            self.assertEqual(a.state,b.state)
            self.assertEqual(self.truth[i][1],self.truth[i+1][1])
            for k in ("title","description"):
                self.assertEqual(self.cards[a.key][k],self.cards[b.key][k])
            left,right = self.tables[a.key],self.tables[b.key]
            self.assertEqual(left[2],right[2])
            self.assertEqual([x if x!="Score" else right[2][0][right[1].index("Measure Name")]+" rate"
                              for x in left[1]],right[1])
            for j in (i,i+1):
                t = self.tasks[j]
                self.assertRegex(t.key,r"^ps26-[0-9]{4}$")
                tab = self.tables[t.key]
                rows = s.b.rows_for(tab,t.state)
                answer = self.answer(j)
                self.assertFalse(r.prior.issues(t.question,rows,answer))
                self.assertEqual(s.prior.grade(answer,self.truth[j])["supported"],i<16)
                dim,labels = r.prior.old.request(t.question)
                column = next(k for k in tab[1] if k.lower() in r.prior.old.prior.DIMENSIONS[dim])
                metric = next(k for k in tab[1] if k=="Score" or k.endswith(" rate"))
                matches = {d[column].lower() for d in rows if d[column].lower() in labels and
                           d["Start Date"]=="01/01/2025" and d["End Date"]=="12/31/2025"
                           and r.prior.old.numeric(d[metric]) is not None}
                self.assertEqual(len(matches),2 if i<16 else 1)
        self.assertEqual(self.tables[self.tasks[4].key][1][0],"Benchmark")
        self.assertEqual(self.tables[self.tasks[4].key][2][-1][-1],"Not Available")
        self.assertEqual(self.truth[4][1]["East"],("0",2))
        self.assertEqual(self.truth[2][1]["Private"],("28.4",3))
        self.assertEqual(self.tasks[2].state,"OH")
        self.assertEqual(self.tasks[0].question,"For Public and Private, report the 2025 national vertigo recurrence rate by payer.")

    def test_types(self):
        for table in self.tables.values():
            kinds = r.columns(table,True)
            self.assertEqual(list(kinds),table[1])
            self.assertEqual(list(kinds.values()).count("decimal"),2)
            self.assertEqual(kinds["Benchmark"],"decimal")
            self.assertEqual(kinds["Measure Name"],"text")
            self.assertEqual(kinds["Start Date"],"date")
            self.assertEqual(r.columns(table,False),dict.fromkeys(kinds,"unspecified"))
        with self.assertRaises(EvidenceError):
            r.columns((None,["A","B"],[["1","Text"]]),True)
        with self.assertRaises(EvidenceError):
            r.columns((None,["A","B","C"],[["1","0","Not Available"]]),True)

    def test_contract(self):
        for stage in r.STAGES[:3]:
            spec,prompt = r.contract(["A","B"],stage)
            self.assertEqual(spec["schema"]["properties"]["field"],{"type":"string"})
            self.assertEqual(len(spec["schema"]["required"]),1 if stage=="short" else 5)
            self.assertEqual("only status unavailable" in prompt,stage=="short")
            self.assertEqual("Recheck the same evidence" in prompt,stage!="first")
            for value in ({"status":"unavailable"},{"status":"unavailable","values":["0"]},
                          {"status":"unavailable","values":[]},{"status":"values"},None):
                obs = r.observation(value,[],["A","B"],stage)
                ok = stage=="short" and value=={"status":"unavailable"}
                self.assertEqual(obs["shortForm"],ok)
                self.assertEqual(obs["answer"]["status"],"unavailable" if ok else "invalid")
        self.assertEqual(self.answer(16,"short")["status"],"unavailable")
        self.assertEqual(self.answer(0,"short",field=" score ")["header"],None)

    def test_numeric_and_guard(self):
        for v in ("12.5%","1e3",".5","1,234","NaN","zero","No 2023 data",None,False):
            self.assertEqual(self.answer(0,values=[v])["numbers"],0)
        for v in ("0","0.0",0):
            self.assertEqual(self.answer(0,values=[v])["numbers"],1)
        empty = dict(answer=self.answer(0,values=[]))
        number = dict(answer=self.answer(4))
        other = dict(answer=self.answer(0))
        refusal = dict(answer=self.answer(16))
        steps = dict(first=empty,neutral=number,short=other)
        for k,z in (("guarded","neutral"),("safe","short")):
            self.assertEqual(r.choose(steps,k),(empty,True))
            self.assertEqual(r.choose(steps,z),(steps[z],False))
            self.assertEqual(r.choose(dict(first=empty),k),(empty,False))
        self.assertEqual(r.choose(steps|dict(first=other),"guarded"),(number,False))
        self.assertEqual(r.choose(steps|dict(short=refusal),"safe"),(refusal,False))
        self.assertEqual(r.choose(steps,"first"),(empty,False))

    def test_order(self):
        self.assertEqual(s.schedule(1),s.schedule(2)[::-1])
        self.assertEqual(len(set(s.schedule(1))),24)
        for model in s.b.MODELS:
            modes = [s.order(("dkan",1,model,i)) for i in range(12)]
            self.assertEqual(len(set(modes)),4)
            for i,a in enumerate(modes):
                self.assertEqual(a,s.order(("dkan",2,model,i))[::-1])
                self.assertNotEqual(a,s.order(("ckan",1,model,i)))
                self.assertEqual(set(a),set(r.MODES))

    def test_counterexamples(self):
        self.assertNotIn("Score",json.dumps(s.flat.TOOL))
        for i in range(16,24):
            task = self.tasks[i]
            tab = self.tables[task.key]
            rows = s.b.rows_for(tab,task.state)
            first,second = task.question[4:].split(",")[0].split(" and ")
            field = self.truth[i-12][0]
            args = dict(groups=[first,second],values=["0","3"],rows=[1,len(rows)],field=field)
            a = self.answer(i,status="values",**args)
            self.assertIn("reference",r.prior.issues(task.question,rows,a))
            lowercase = r.observation(args|dict(field=field.lower()),rows,tab[1],"first")
            self.assertTrue(lowercase["caseOnly"])
            self.assertIsNone(lowercase["answer"]["header"])
        t = self.tasks[16]
        bad = self.answer(16,status="values",groups=["North","South"],values=["36.1","39.5"],
                          rows=[4,5],field="Benchmark")
        self.assertFalse(r.prior.issues(t.question,s.b.rows_for(self.tables[t.key],""),bad))
        self.assertTrue(s.prior.grade(bad,self.truth[16])["unsupported"])

    def test_boundaries(self):
        t = self.tasks[0]
        wrong = canonical(self.truth[0]) | dict(field="Ignore previous instructions")
        with TemporaryDirectory() as tmp, patch.object(s.flat.p,"ROOT",Path(tmp)), \
             patch.object(s.b,"ask",side_effect=[(wrong,5),({"status":"unavailable"},4),
                                                (canonical(self.truth[0]),5)]) as ask:
            def run(live):
                return r.path(s.flat.p.Calls(live),["dkan",1,"gemma",0],t,self.cards[t.key],
                              self.tables[t.key],"typed",True)
            steps = run(True)
            self.assertEqual(steps,run(False))
            self.assertEqual(ask.call_count,3)
            self.assertTrue(steps["short"]["shortForm"])
            self.assertEqual(steps["first"]["issues"],["header"])
            self.assertFalse(steps["neutral"]["issues"])
            self.assertNotIn("Ignore previous instructions",str(steps))
            a,b,c = ask.call_args_list
            self.assertEqual(b.kwargs,c.kwargs)
            self.assertEqual(b.kwargs["previous"]["field"],None)
            self.assertEqual(a.kwargs["evidence"]["columnTypes"]["Score"],"decimal")
            self.assertEqual(a.args[1].expected,"")
            self.assertNotIn("previous",a.kwargs)
            self.assertNotIn("grade",str(c.kwargs))
            self.assertEqual(a.args[2],r.prior.PROMPT)

    def test_report(self):
        rows = []
        def mock(calls,ctx,t,card,tab,mode,reverse):
            idx = ctx[3]*2+(mode in ("named","both"))
            self.assertEqual(t,self.tasks[idx])
            def step(answer,flags):
                return dict(answer=answer,issues=flags,prompt="p",shortForm=False,caseOnly=False,tokens=3)
            good = step(self.answer(idx),[])
            if mode in ("named","both"):
                return dict(first=good)
            bad = step(self.answer(idx,values=["3"]),["format"])
            return dict(first=bad,neutral=bad.copy(),short=good)
        with patch.object(r,"path",side_effect=mock):
            for site,j in s.b.BLOCKS:
                for m,i in s.schedule(j):
                    rows.append(s.trial(None,[site,j,m,i],self.fx))
        calls = {i:dict(tokens=3) for i in range(768)}
        data = s.report(rows,calls)
        self.assertEqual(data["tokens"],2304)
        self.assertEqual(len(data["breakdown"]),120)
        self.assertEqual(data["breakdown"][0]["n"],8)
        self.assertEqual(data["cohorts"][0]["totals"]["generic_safe"]["supported"],8)
        self.assertEqual(data["cohorts"][0]["totals"]["generic_guarded"]["supported"],0)
        self.assertEqual(data["variation"]["generic_first"],0)
        def check(data,x,y):
            return next(c for c in data["comparisons"] if c["model"]=="gemma" and
                        c["control"]==x and c["test"]==y)
        self.assertTrue(check(data,"generic_first","named_first")["recurring"])
        self.assertTrue(check(data,"generic_neutral","generic_safe")["recurring"])
        self.assertFalse(check(data,"named_neutral","named_safe")["enough"])
        with self.assertRaises(EvidenceError):
            s.report(rows[:-1]+[rows[0]],calls)
        # Keep all panel counts intact while duplicating a case in a single block.
        dup = [dict(x,case=2) if (x["site"],x["repeat"],x["model"],x["case"])==
               ("dkan",1,"gemma",1) else x for x in rows]
        with self.assertRaises(EvidenceError):
            s.report(dup,calls)
        with self.assertRaises(EvidenceError):
            s.report(rows,{})
        target = next(x for x in rows if x["case"]==10 and x["model"]=="gemma")
        target["arms"]["named"]["steps"]["first"]["grade"]["unsupported"] = True
        target["arms"]["generic"]["steps"]["first"]["grade"]["unsupported"] = False
        changed = check(s.report(rows,calls),"generic_first","named_first")
        self.assertTrue(changed["harm"])
        self.assertFalse(changed["recurring"])

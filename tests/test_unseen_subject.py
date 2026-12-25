from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from tools import unseen_subject_score as f

s = f.source


class SubjectStudy(TestCase):
    def test_terms(self):
        question = "Does toothache lead to visits?"
        self.assertEqual(s.parse({"word":"Toothache"},question),"toothache")
        for bad in [None,"visits",{},dict(word="tooth"),dict(word="to"),dict(word="toothache",second="lead"),
                    dict(word="lead to"),dict(word=4),dict(word="toothache?")]:
            self.assertIsNone(s.parse(bad,question))
        self.assertEqual(s.fallback("A",None,"b"),"b")
        self.assertIsNone(s.fallback("A",None,"a"))
        self.assertEqual(s.fallback("First","Fallback","fallback"),"Fallback")
        self.assertEqual(s.fallback(None,"usual",None),"usual")
        self.assertEqual(s.fallback("first","usual","fresh"),"fresh")

    def test_capture(self):
        before = {"a":["x","y"]}
        after = before|{"b":[]}
        s.validate(after,before,after,{"x":1,"y":2})
        for bad in [before,after|{"a":["y","x"]},after|{"b":["x","x"]},after|{"b":["z"]}]:
            with self.assertRaises(EvidenceError):
                s.validate(bad,before,after,{"x":1,"y":2})

    def test_reuse(self):
        with TemporaryDirectory() as tmp, patch.object(f,"ROOT",Path(tmp)):
            name = "select-"+f.q.digest([1])
            archive = {name:dict(value=0,tokens=4)}
            calls = f.Extension(True,archive)
            fn = Mock(return_value=(2,5))
            self.assertEqual(calls.use("select",[1],fn),0)
            fn.assert_not_called()
            for key in (2,2):
                self.assertEqual(calls.use("select",[key],fn),2)
            self.assertEqual(f.Extension(False,archive).use("select",[2],fn),2)
            fn.assert_called_once()
            with patch.object(f,"LIMIT",1), self.assertRaises(EvidenceError):
                calls.use("select",[3],fn)
            with self.assertRaises(EvidenceError):
                calls.use("select",[4],lambda:(2,True))

    def test_diagnostics(self):
        tasks,entries,files,partners=f.q.cases.cases()
        data=(tasks,entries,files,partners,{0:[2]})
        orig=dict(selected=tasks[0].key,steps=[dict(slot=0,verdict="accepted")])
        base=dict(site="dkan",repeat=1,model="gemma",key=0,panel="oblique",absent=False,
                  terms=["first","usual"],results={"semantic":orig},misses={"model":orig})
        choices={(1,"gemma",0):("new","new")}
        ranks={("dkan",1):{"new":[tasks[0].key]}}
        def extend(row):
            return f.extend(None,row,choices,ranks,data,{})
        with patch.object(f.p.prev,"evaluate",return_value=dict(proposed=None,verdict="skipped")) as ev:
            r=extend(base)
            self.assertTrue(r["preserved"])
            self.assertIs(r["results"]["chosen"],orig)
            self.assertFalse(r["assigned"]["chosen"]["right"])
            self.assertEqual(len(r["assigned"]["chosen"]["steps"]),1)
            ev.assert_called_once()
            ev.reset_mock()
            r=extend(base|dict(misses={}))
            ev.assert_not_called()
            self.assertIsNone(r["assigned"]["chosen"])
            orig["steps"][0]["verdict"]="mismatch"
            r=extend(base)
            self.assertEqual(len(r["results"]["chosen"]["steps"]),2)
            self.assertEqual(r["results"]["chosen"]["steps"][0]["slot"],0)
            self.assertEqual(r["assigned"]["chosen"]["steps"][0]["slot"],1)
            ev.reset_mock()
            choices[1,"gemma",0]=(None,"usual")
            r=extend(base)
            ev.assert_not_called()
            self.assertFalse(r["changed"])

    def test_exposure(self):
        rows=[]
        v=dict(supported=False,wrong=False,right=False,invalid=False,reader=False,selected=None,steps=[])
        pair=dict(original=v,chosen=v)
        for j in (1,2):
            for i in range(14):
                rows.append(dict(site="dkan",repeat=j,model="gemma",key=i,absent=i>=8,
                                 results=pair,assigned=pair,preserved=i==0,changed=i<2))
        self.assertTrue(f.summarize(rows,True)["enough"])
        self.assertFalse(f.summarize(rows,False)["enough"])
        self.assertEqual(f.summarize(rows,False)["repeated"],[1])
        rows[15]["changed"]=False
        self.assertFalse(f.summarize(rows,True)["enough"])
        rows[0]["assigned"]=dict(original=None,chosen=None)
        with self.assertRaises(EvidenceError):
            f.summarize(rows,True)

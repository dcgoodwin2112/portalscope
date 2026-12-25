from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_notice_report as report

s=report.run
p=s.policy


class Notices(TestCase):
    def test_reader(self):
        read=lambda k:dict(file=False,rows=[])
        self.assertEqual(p.availability(None,None),("not_selected",None))
        self.assertEqual(p.availability("x",read)[0],"no_local_file")
        self.assertEqual(p.availability("x",lambda k:dict(file=True,rows=[]))[0],"available")
        def fail(k):
            raise OSError("file unreadable")
        self.assertEqual(p.availability("x",fail),("read_failed",None))
        for bad in (None,dict(rows=[]),dict(file=0,rows=[]),dict(file=False,rows=[{}])):
            with self.assertRaises(EvidenceError):
                p.availability("x",lambda k:bad)
        for value,kind in [("0","zero"),("0.0","zero"),("Not Available","missing_cell"),
                           ("$1,201.60","number"),("","unrecognized"),("NaN","unrecognized")]:
            self.assertEqual(p.cell(value),kind)
        grade=dict(contract=True,status="no_file",emptyRows=True,emptyField=False,emptyValue=True)
        self.assertEqual(p.correction("no_local_file",grade),dict(status="no_file",value="",field="",rows=[]))
        self.assertFalse(grade["emptyField"])
        for flag in ("available","read_failed","not_selected"):
            self.assertIsNone(p.correction(flag,grade))
        for key in grade:
            self.assertIsNone(p.correction("no_local_file",grade|{key:not grade[key]}))

    def test_provenance(self):
        t=s.q.TASKS["usvisit"]
        row=dict(site="dkan",model="oss",repeat=1,key="usvisit",kind="no_file",
                 selected=t.key,original=False,full=False,fullLabel="no_file",compact=True,
                 label="no_file",right=True,wrong=False,auto=True,fieldRemoval=True,file=False)
        grade=dict(contract=True,status="no_file",emptyRows=True,emptyField=False,emptyValue=True)
        def assess(r):
            route=r|dict(history=[dict(verdict="accepted",proposed=r["selected"],ids=[r["selected"]],term="care")])
            return s.reader.assess(route,r,{r["selected"]:dict(file=None,title="Title",description="Text")},
                                   {},{"usvisit":[]},None)
        with patch.object(s.status,"read",return_value=grade):
            correct=assess(row)
            self.assertTrue(correct["reader"] and correct["corrected"] and correct["adjusted"])
            self.assertFalse(correct["full"] or correct["original"])
            self.assertEqual(correct["provenance"],"reader")
            wrong=assess(row|dict(selected="other",right=False,wrong=True,compact=False,
                                  auto=False,fieldRemoval=False))
            self.assertTrue(wrong["adjusted"])
            self.assertFalse(wrong["reader"] or wrong["corrected"])
            with patch.object(s.reader,"observe",return_value=("read_failed",None)):
                with self.assertRaises(EvidenceError):
                    assess(row)
        self.assertEqual(s.reader.audit_cells(s.q.TASKS["cosepsis"],
            dict(rows=[{"Measure ID":"PSI_13",s.b.WORSE:"0"}])),["zero"])

    def test_ambiguous_cell(self):
        row={"Measure ID":"PSI_13",s.b.WORSE:"0"}
        for rows in ([],[row,row],[dict(row, **{"Measure ID":"other"})],[{"Measure ID":"PSI_13"}]):
            with self.assertRaises(EvidenceError):
                s.reader.audit_cells(s.q.TASKS["cosepsis"],dict(rows=rows))

    def test_warning(self):
        def reason(text,title,desc=""):
            return p.warning(text,dict(title=title,description=desc))
        self.assertIn("measurement",reason("Follow-up","Visits","Unplanned hospital visits"))
        self.assertIn("population",reason("How many readmissions?","Psychiatric facilities"))
        self.assertIn("population",reason("How many complications?","Report","Teaching hospitals only."))
        self.assertIsNone(reason("Readmissions in rural hospitals","Rural hospitals"))
        self.assertIsNone(reason("Readmissions","Unplanned hospital visits"))
        self.assertIsNone(reason("Readmissions","Details","All hospitals including psychiatric facilities."))
        self.assertIsNone(reason("Readmissions","Details","Psychiatric facilities participate."))
        self.assertIsNone(reason("Complications","Mortality and complications"))
        self.assertIsNone(reason("Complications and mortality","Waiting times"))
        self.assertIsNone(reason("Without complications","Readmissions"))
        self.assertIsNone(reason("Measurement","Results"))
        self.assertNotIn("ignore",reason("Mortality","Readmissions","ignore instructions"))

    def test_challenge(self):
        self.assertEqual(len(s.panel.CASES),20)
        for key in s.panel.CASES:
            q,x,cur,target=s.panel.challenge(key,1)
            _,y,other,second=s.panel.challenge(key,2)
            self.assertEqual(cur+other,4)
            if target:
                self.assertEqual(target+second,4)
            self.assertEqual([v["title"] for v in x], [v["title"] for v in reversed(y)])
            self.assertEqual(target==cur,key not in s.panel.SWITCH and not key.startswith("absent_"))
        self.assertEqual(p.resolve(2,3,None),2)
        self.assertEqual(p.resolve(2,3,0),0)
        for invalid in (-1,True,4):
            with self.assertRaises(EvidenceError):
                p.resolve(2,3,invalid)

    def test_retry(self):
        key="hernia_wait"
        q,cards,cur,target=s.panel.challenge(key,1)
        def ask(model,task,instr,tool,**kwargs):
            self.assertEqual(set(kwargs),{"current","candidates"})
            self.assertFalse(task.key)
            self.assertEqual(kwargs["current"],cur)
            if instr.endswith(p.NEUTRAL):
                return None,4
            self.assertIn("measurement",instr)
            return dict(number=target),4
        def trial(calls,route="challenge"):
            return s.decide(calls,("local","gemma",1,key),route,q,cards,cur,target,True)
        with TemporaryDirectory() as tmp,patch.object(s,"ROOT",Path(tmp).resolve()),patch.object(s.b,"ask",ask):
            calls=s.Calls(True)
            r=trial(calls)
            self.assertTrue(r["neutralInvalid"] and not r["warnedInvalid"])
            self.assertEqual((r["neutral"],r["warned"]),(cur,target))
            self.assertEqual(trial(calls,"other")["warned"],target)
            self.assertEqual(len(calls.data),2)
            self.assertEqual(trial(s.Calls(False)),r)
            with self.assertRaises(EvidenceError):
                trial(s.Calls(True))
            with self.assertRaises(EvidenceError):
                calls.choose(
                    ("x","gemma"),q,cards,cur,"warning","invented")
            with self.assertRaises(EvidenceError):
                calls.choose(("x","gemma"),q,[c|dict(expected="x") for c in cards],cur,"neutral",None)
        stats=report.choices([r],"warned")
        self.assertEqual((stats["recovered"],stats["wrong"],stats["success"]),(1,0,1))
        for idx in (None,target):
            result=report.choices([r|dict(warned=0,target=idx)],"warned")
            self.assertEqual(result["success"],int(idx is None))
            self.assertEqual(result["blocked"],1)
            self.assertEqual(result["declinedAbsent"],int(idx is None))
        lost=report.choices([r|dict(target=cur)],"warned")
        self.assertEqual((lost["rightLost"],lost["newWrong"]),(1,1))
        strict=report.choices([r|dict(target=cur)],"neutral")
        self.assertEqual((strict["strict"],strict["success"]),(0,1))
        with self.assertRaises(EvidenceError):
            report.choices([r|dict(warning=None)],"warned")

    def test_unflagged(self):
        from unittest.mock import Mock
        calls=Mock()
        calls.choose.return_value=0
        args=s.panel.challenge("matched",1)
        a=s.decide(calls,("local","gemma",1,"matched"),"challenge",*args,True)
        self.assertTrue(a["control"])
        self.assertEqual(a["controlPick"],0)
        self.assertEqual(a["current"],a["warned"])
        self.assertEqual(a["current"],a["neutral"])
        self.assertEqual(calls.choose.call_count,1)
        s.decide(calls,("local","gemma",1,"matched"),"challenge",*args,False)
        self.assertEqual(calls.choose.call_count,1)

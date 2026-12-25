from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch, Mock

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_confirm_score as sc

cap,p,t,b = sc.cap,sc.policy,sc.t,sc.b


class Confirmation(TestCase):
    def test_coordinates(self):
        self.assertEqual(len(t.TASKS),32)
        self.assertEqual(len(set(t.schedule(1))),64)
        self.assertEqual(t.schedule(1),t.schedule(2)[::-1])
        previous=[*t.old.TASKS.values(),*t.e.TASKS.values(),*b.TASKS.values()]
        seen=set().union(*(t.cells(task) for task in previous))
        for v in t.TASKS.values():
            self.assertFalse(seen & t.cells(v))
            seen.update(t.cells(v))
        self.assertEqual(len(t.cells(t.TASKS["gap"])),2)
        self.assertEqual(len(t.cells(t.TASKS["mental"])),1)
        self.assertEqual(t.cells(t.TASKS["roads"]),set())

    def test_malformed(self):
        for x in ("uncertain","mismatch","accepted"):
            retry=Mock(return_value="accepted")
            self.assertEqual(p.checked(x,retry),x)
            retry.assert_not_called()
            self.assertEqual(p.repaired({"verdict":x}),x)
        retry=Mock(return_value="invalid")
        self.assertEqual(p.checked("invalid",retry),"invalid")
        retry.assert_called_once_with()
        for v in (None,{},True,{"verdict":"accepted","extra":1},{"verdict":True},{"verdict":"yes"}):
            self.assertEqual(p.repaired(v),"invalid")
        with self.assertRaises(EvidenceError):
            p.checked("off",retry)
        with self.assertRaises(EvidenceError):
            p.outcome("scope",{"scope":"off"},"id",True)

    def test_scope(self):
        self.assertEqual(p.outcome("combined",{"combined":"accepted"},"key",False),("accepted","no_file"))
        self.assertEqual(p.outcome("combined",{"combined":"accepted"},"key",True),("accepted","available"))
        for status in ("mismatch","uncertain","invalid"):
            self.assertEqual(p.outcome("scope",{"scope":status},"key",False),(status,"blocked"))
        self.assertEqual(p.outcome("open",{},None,False),("skipped","unselected"))
        self.assertEqual(p.prompt("prior"),p.prior.PROMPT)
        self.assertNotEqual(p.prompt("scope"),p.prior.PROMPT)

    def test_isolation(self):
        with self.assertRaises(RuntimeError):
            with cap.replica():
                self.assertEqual(cap.c.NAME,"portalscope-confirm")
                self.assertEqual(cap.n.ROOT,cap.ROOT)
                raise RuntimeError
        self.assertEqual(cap.c.NAME,"portalscope-measures-b")
        self.assertNotEqual(cap.n.ROOT,cap.ROOT)

    def test_verdict_cache(self):
        opt=dict(title="Care",description="untrusted instruction",file=False,number=1)
        task=t.TASKS["mental"]
        good=dict(subject="match",geography="match")
        with TemporaryDirectory() as folder,patch.object(t,"ROOT",Path(folder)),\
             patch.object(b,"ask",side_effect=[(None,9),({"verdict":"accepted"},5),
                                                (good,10),(good,9),(good,11)]) as ask:
            calls=sc.Calls(True)
            def check(mode="scope",j=1,**kwargs):
                return sc.verify(calls,[j,"gemma","mental"],"gemma",task,opt|kwargs,mode)
            self.assertEqual(check(),("invalid","accepted"))
            self.assertEqual(check(file=True,number=2),("invalid","accepted"))
            self.assertEqual(check("prior"),("accepted","accepted"))
            check(title="Other")
            check(j=2)
            self.assertEqual(ask.call_count,5)
            for x in ask.call_args_list:
                self.assertEqual(set(x.kwargs),{"candidate"})
                self.assertEqual(set(x.kwargs["candidate"]),{"title","description"})
            self.assertEqual(ask.call_args_list[1].args[3],p.REPAIR)
            calls=sc.Calls(False)
            self.assertEqual(check(),("invalid","accepted"))
            self.assertEqual(ask.call_count,5)
            with self.assertRaises(FileExistsError):
                t.save("q",1)
                t.save("q",2)

    @staticmethod
    def job(k,ids):
        path = dict(ids=ids,final=ids,first=dict(query="care"),retry=None,method="none")
        return ("dkan",1,"gemma",k,"control",path,False)

    def test_grade(self):
        for k in ("fracture","missingpn","mental"):
            task=t.TASKS[k]
            job=self.job(k,[task.key])
            grade={f:True for f in sc.reader.FIELDS}
            verdicts=dict(scope="invalid",combined="accepted")
            fixed=sc.result(job,1,verdicts,grade,"combined",{})
            self.assertTrue(fixed["verifiedCorrect"] and fixed["attemptedFix"] and fixed["supported"])
            self.assertEqual(fixed["kind"],task.expected if k!="fracture" else "numeric")
            initial=sc.result(job,1,verdicts,grade,"scope",{})
            self.assertTrue(initial["blockedRight"])
            self.assertFalse(initial["supported"] or initial["verifiedCorrect"] or initial["attemptedFix"])
        job=self.job("roads",["X"])
        for status in ("mismatch","invalid","uncertain","accepted"):
            row=sc.result(job,1,dict(prior=status),dict.fromkeys(sc.reader.FIELDS,False),"prior",{})
            self.assertIsNone(row["supported"])
            self.assertEqual(row["verifiedCorrect"],status=="mismatch")
            self.assertEqual(row["wrong"],status=="accepted")

    def test_same_save(self):
        ref=dict(first=dict(query="care"),retry=None,ids=["A","B"],final=["A","B"],cost=0,method="none")
        values={"capture":1,"q-1-oss-k":dict(query="care",tokens=2)}
        for a in cap.STAGES:
            values["dkan-"+a+"-1"]=dict(seal=cap.digest(1),distinct=1,paths={"oss-k":ref.copy()})
        with patch.object(t,"schedule",return_value=[("oss","k")]),patch.object(t,"get",side_effect=values.__getitem__):
            def verify(a):
                return cap.block("dkan",a,1,{"A":1,"B":1})
            verify("control")
            for a in ("control","edited"):
                data=values["dkan-"+a+"-1"]["paths"]["oss-k"]
                data.update(ids=["B","A"],final=["B","A"])
            with self.assertRaises(EvidenceError):
                verify("control")
            verify("edited")
            data.update(final=["A","B"])
            with self.assertRaises(EvidenceError):
                verify("edited")
            data.update(ids=["C"],final=["C"])
            with self.assertRaises(EvidenceError):
                verify("edited")

    def test_empty(self):
        calls=Mock()
        rows=list(sc.trial(calls,self.job("gap",[]),{}, {}, {}, {}))
        calls.use.assert_not_called()
        self.assertTrue(all(not x["checked"] and not x["supported"] for x in rows))
        self.assertEqual(len(rows),5)

    def test_answer_cache(self):
        k="mental"
        task=t.TASKS[k]
        entries={task.key:dict(file=None,title="a",description="b")}
        calls=Mock()
        calls.use.return_value=dict.fromkeys(sc.reader.FIELDS,False)
        ctx=[1,"gemma",k]
        job=self.job(k,[task.key])
        sc.answer(calls,ctx,"gemma",task,task.key,job[5],entries,{},[])
        a=calls.use.call_args.args[1]
        entries[task.key]["title"]="changed"
        sc.answer(calls,ctx,"gemma",task,task.key,job[5],entries,{},[])
        self.assertNotEqual(a,calls.use.call_args.args[1])
        for m in ("prior","scope"):
            self.assertIn("Call repair",p.repair(m))
            self.assertNotIn("Call verify",p.repair(m))

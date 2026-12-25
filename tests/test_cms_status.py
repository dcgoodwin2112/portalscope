from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_status_score as s

p,q,b = s.policy,s.q,s.b


class StatusScope(TestCase):
    def test_status(self):
        self.assertEqual(p.STATUS["name"], b.ANSWER["name"])
        self.assertEqual(p.STATUS["description"], b.ANSWER["description"])
        schema = p.STATUS["schema"]
        self.assertEqual(schema["required"], ["status"])
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(set(schema["properties"]), {"status"})
        for label in ("value","unavailable","no_file"):
            self.assertEqual(p.status({"status":label}),label)
        for args in (None, {}, [], dict(status=True), dict(status="missing"),
                     dict(status="no_file",field=""), dict(status=["no_file"])):
            self.assertEqual(p.status(args),"invalid")
        for right in (False,True):
            for expected in ("no_file","unavailable","0"):
                for flag in (True,False,None):
                    for label in ("no_file","unavailable","invalid"):
                        self.assertEqual(p.compact_credit(right,expected,flag,label),
                                         (right,expected,flag,label)==(True,"no_file",False,"no_file"))
        grade=dict(contract=True,status="no_file",emptyRows=True,emptyField=False,emptyValue=True)
        self.assertTrue(p.field_only(grade))
        for key in grade:
            self.assertFalse(p.field_only(grade|{key:not grade[key]}))

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.enterContext(patch.object(s,"ROOT",root))
        self.ask = self.enterContext(patch.object(b,"ask",side_effect=self.answer))

    @staticmethod
    def answer(model,task,instruction,tool,**kw):
        if tool["name"]=="verify":
            return None,1
        if tool["name"]=="repair":
            return {"verdict":"accepted"},1
        if tool==p.STATUS:
            return dict(status="no_file"),1
        return dict(status="no_file",value="",field="invented",rows=[]),1

    def test_route(self):
        key="covisit"
        t=q.TASKS[key]
        cards={t.key:dict(title="Visits - State",description="Visit data",file=None)}
        other={t.key:cards[t.key]|dict(description="Indexed visits")}
        row=dict(site="dkan",model="gemma",repeat=1,key=key,kind="no_file",file=False,
                 selected=t.key,right=True,wrong=False,history=[
                     dict(proposed=t.key,ids=[t.key],verdict="accepted",term="visits")])
        def run(row,live=True,reverse=False):
            return s.trial(s.Calls(live),row,cards,{}, {key:[]},reverse,other)
        a=run(row)
        self.assertTrue(a["auto"] and a["compact"] and a["fieldRemoval"])
        self.assertFalse(a["original"] or a["full"] or a["falseMissing"])
        self.assertEqual(self.ask.call_count,5)
        self.assertEqual(self.ask.call_args_list[0].kwargs["dataset"]["description"],"Visit data")
        self.assertEqual(self.ask.call_args_list[1].args[2],p.INSTRUCTION)
        self.assertEqual(self.ask.call_args_list[2].args[3],p.STATUS)
        self.assertEqual(self.ask.call_args.kwargs["candidate"]["description"],"Indexed visits")
        self.assertEqual(a,run(row,False))
        with self.assertRaises(EvidenceError):
            run(row)
        self.assertEqual(self.ask.call_count,5)
        with self.assertRaises(EvidenceError):
            run(row|dict(file=True, repeat=2))
        with self.assertRaises(EvidenceError):
            run(row|dict(right=False, repeat=2))
        missed=run(row|dict(selected=None,right=False,file=None))
        self.assertFalse(missed["compact"] or missed["auto"])
        self.assertEqual(missed["scope"],"skipped")
        self.ask.reset_mock()
        run(row|dict(repeat=2),reverse=True)
        self.assertEqual(self.ask.call_args_list[0].args[3],p.STATUS)

    def test_present(self):
        key="cosepsis"
        t=q.TASKS[key]
        cards={t.key:dict(title="Complications - State",description="Sepsis",file="x")}
        files={t.key:(None,["State",t.field],[["CO","0"]])}
        row=dict(site="ckan",model="oss",repeat=1,key=key,kind="numeric",file=True,
                 selected=t.key,right=True,wrong=False,history=[
                     dict(proposed=t.key,ids=[t.key],verdict="accepted",term="sepsis")])
        def value(model,task,instruction,tool,**kw):
            if tool==b.ANSWER:
                return dict(status="value",value="0",field=t.field,rows=[1]),1
            if tool==p.STATUS:
                return dict(status="no_file",extra=True),1
            return self.answer(model,task,instruction,tool,**kw)
        self.ask.side_effect=value
        r=s.trial(s.Calls(True),row,cards,files,{key:[1]},False,cards)
        self.assertTrue(r["original"] and r["compact"] and r["full"])
        self.assertFalse(r["auto"] or r["fieldRemoval"])
        self.assertEqual(self.ask.call_count,4)
        self.assertEqual(r["label"],"invalid")
        self.assertTrue(r["falseMissing"])

    def test_probes(self):
        jobs=list(s.panel.cases())
        self.assertEqual(len(jobs),36)
        self.assertTrue(all(not s.prior.policy.procedures(t.question) for _,_,t,_ in jobs))
        def reject(model,task,instruction,tool,**kw):
            self.assertEqual(set(kw["candidate"]),{"title","description"})
            return dict(subject="mismatch",geography="match"),1
        self.ask.side_effect=reject
        rows=list(s.probes(s.Calls(True),{}))
        self.assertEqual(len(rows),144)
        self.assertTrue(all(r["guard"]==r["final"]=="mismatch" and r["scope"]=="skipped" for r in rows))
        self.assertEqual(self.ask.call_count,144)

    def test_positive_panel(self):
        from collections import Counter
        rows=list(s.probes(s.Calls(True),Counter()))
        self.assertEqual(sum(r["final"]=="accepted" and r["case"]=="right" for r in rows),24)
        self.assertEqual(set(s.panel.CASES),set(s.panel.EXPECTED))
        self.assertEqual(set(self.ask.call_args_list[0].kwargs),{"candidate"})

    def test_report(self):
        from tools import cms_status_report as report
        base=dict(selected="a",scope="uncertain",kind="no_file",right=True,wrong=False,
                  auto=True,file=False,compact=True,original=False,full=False,label="no_file",
                  originalLabel="unavailable",fullLabel="no_file",fieldRemoval=True,falseMissing=False)
        wrong=base|dict(right=False,wrong=True,auto=False,compact=False,fieldRemoval=False)
        result=report.tally([base,wrong])
        self.assertEqual([result[n] for n in ("compact","fieldOnly","wrongBlocked","rightLost",
                                             "compactLost","autoRight","fullStatus","originalStatus")],
                         [1,1,1,1,1,1,1,0])
        for change in (dict(auto=False),dict(label="invalid"),dict(scope="skipped"),
                       dict(wrong=True),dict(falseMissing=True),dict(full=True)):
            with self.assertRaises(EvidenceError):
                report.tally([base|change])
        with self.assertRaises(EvidenceError):
            report.tally([wrong|dict(full=True)])
        with self.assertRaises(EvidenceError):
            report.tally([wrong|dict(auto=True,label="invalid")])
        cells=[dict(model="gemma",repeat=j,key=k,case=c,guard="accepted",
                    final="accepted" if c=="right" else "mismatch")
               for j in (1,2) for k,c,t,d in s.panel.cases()]
        self.assertTrue(report.panel(cells)["passesSafetyGate"])
        cells[0]["final"]="uncertain"
        self.assertFalse(report.panel(cells)["passesSafetyGate"])
        self.assertEqual(report.panel(cells)["rightLost"],1)

    def test_verifier(self):
        t=q.TASKS["covisit"]
        ctx=["test"]
        card=dict(title="Visits - State",description="Visit data")
        calls=s.Calls(True)
        check=s.verify(calls,ctx,"gemma",t,card,p.SCOPE)
        self.assertEqual(check,dict(raw="invalid",fixed="accepted"))
        self.assertEqual(len(calls.records),2)
        self.assertEqual(self.ask.call_args_list[0].args[2],p.SCOPE)
        self.assertEqual(self.ask.call_args_list[1].args[3],p.base.REPAIR)
        replay=s.Calls(False)
        self.assertEqual(s.verify(replay,ctx,"gemma",t,card,p.SCOPE),check)
        with self.assertRaises(EvidenceError):
            s.verify(replay,ctx,"gemma",t,card,p.SCOPE)
        with self.assertRaises(EvidenceError):
            s.verify(calls,ctx,"gemma",t,card|dict(key="x"),p.SCOPE)
        with self.assertRaises(FileNotFoundError):
            s.verify(s.Calls(False),ctx,"gemma",t,card|dict(title="Other"),p.SCOPE)

    def test_scope_accept(self):
        def decision(model,task,instruction,tool,**kw):
            return dict(subject="match" if instruction==p.base.SCOPE else "uncertain",geography="match"),1
        self.ask.side_effect=decision
        from collections import Counter
        rows=list(s.probes(s.Calls(True),Counter()))
        self.assertEqual(self.ask.call_count,288)
        self.assertTrue(all(r["guard"]=="accepted" and r["final"]=="uncertain" for r in rows))

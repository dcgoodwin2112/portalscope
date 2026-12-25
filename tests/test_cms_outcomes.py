from unittest import TestCase
from unittest.mock import patch, Mock
from opendata_agent_check.aggregates import EvidenceError
from tools import cms_outcome_score as run, cms_outcome_report as report

p, q, cap = run.policy, run.q, run.capture


class Outcomes(TestCase):
    def test_vetoes(self):
        card = dict(title="Complications and Deaths - State",
                    description="Complications following hip and knee replacement")
        counts = p.first.frequencies({"one": card})
        def gate(question, arm="both", verdict="accepted"):
            return p.apply(arm, question, card, counts, verdict)
        question = "Hip and knee replacement readmissions in Nevada (NV)"
        for arm in ("scope", "simple"):
            self.assertEqual(gate(question, arm)[0], "accepted")
        for arm in ("both","outcome"):
            self.assertEqual(gate(question, arm), ("mismatch", "outcome"))
            for verdict in ("uncertain","invalid","mismatch"):
                self.assertEqual(gate(question,arm,verdict), (verdict,"model"))
        self.assertEqual(gate("National death rate")[1], "level")
        self.assertEqual(gate("National death rate","outcome")[0], "accepted")
        self.assertEqual(gate("Hospital data in Nevada (NV)"), ("uncertain","weak_topic"))
        self.assertEqual(gate("Knee replacement mortality in Nevada (NV)")[0], "accepted")
        self.assertFalse(p.conflict("Hip and knee replacement outcomes", card))
        self.assertFalse(p.conflict("Spending with complications", dict(title="Readmission",description="")))
        self.assertFalse(p.conflict("Readmissions and excess days", card))
        self.assertFalse(p.conflict(question, dict(title="Joint surgery",description="")))
        self.assertFalse(p.conflict(question, dict(title="Unplanned Hospital Visits",description="")))
        self.assertTrue(p.conflict(question, card))
        self.assertTrue(p.conflict("30 day deaths", dict(title="Re-admission",description="")))

    def test_panel(self):
        panel = list(run.panel.challenges())
        self.assertEqual(len(panel),8)
        for _,task,cards in panel:
            counts = p.first.frequencies(cards)
            def gate(case):
                return p.apply("both",task.question,cards[case],counts,"accepted")
            self.assertEqual(gate("right")[0],"accepted")
            self.assertEqual(gate("level")[1],"level")
            self.assertEqual(gate("outcome")[1],"outcome")

    def test_joint(self):
        task = q.TASKS["joint"]
        row = {"Measure ID":"COMP_HIP_KNEE","row":3,"Start Date":"04/01/2023",
               "End Date":"03/31/2025","National Rate":"4.1"}
        with patch.object(q.b,"rows_for",return_value=[row]):
            def check():
                return q.evidence(task,{task.key:None},{task.key:1})
            self.assertEqual(check(),[3])
            for key in ("Start Date","End Date","National Rate"):
                with patch.dict(row,{key:"other"}),self.assertRaises(EvidenceError):
                    check()

    def test_rankings(self):
        index = Mock()
        index.search.return_value = ["x"]
        self.assertEqual(cap.collect(index, ["k"], {"x":1}),{"k":["x"]})
        index.confirm.assert_called_once()
        for orders in ({},{"k":["y"]},{"k":["x","x"]}):
            with self.assertRaises(EvidenceError):
                cap.validate(orders,["k"],{"x":1})

    def test_generation(self):
        with patch.object(q.b, "ask", return_value=(dict(topic="Hospital"), 3)):
            retry = q.e.generate("oss",q.TASKS["joint"],"slots",dict(query="hospital"))
            self.assertIsNone(retry["query"])
        with patch.object(q,"get",return_value=dict(query="hip surgery",tokens=3)):
            self.assertEqual(q.pair(1,"oss","joint"),("hip surgery","hip",3,0))

    def test_matched(self):
        task = q.TASKS["returnnv"]
        entries = {"x":dict(title="Complications - State", description="Hip and knee replacement",file=None),
                   task.key:dict(title="Unplanned readmissions - State", description="Hip and knee replacement",file=None)}
        store = {}
        def save(key, row):
            self.assertNotIn(key,store)
            store[key]=row
        orders={"surgery":["x"],"care":[task.key]}
        def trial(calls,arm,terms=("surgery","care")):
            return run.trial(calls,["dkan",1,"gemma","returnnv"],terms,orders,entries,entries,
                             {},[],p.first.frequencies(entries),arm)
        answers = []
        def ask(model,task,text,tool,**kw):
            if tool["name"]=="read":
                return dict(number=1),3
            if tool["name"]=="verify":
                self.assertEqual(set(kw["candidate"]),{"title","description"})
                return dict(subject="match",geography="match"),4
            answers.append(task.question)
            return dict(status="no_file",field="",value="",rows=[]),5
        with patch.object(q,"save",side_effect=save),patch.object(q,"get",side_effect=store.__getitem__), \
                patch.object(q.b,"ask",side_effect=ask):
            calls = run.Calls(True)
            rows = [trial(calls,a) for a in p.ARMS]
            self.assertEqual([r["wrong"] for r in rows],[True,True,False,False])
            self.assertEqual([r["supported"] for r in rows],[False,False,True,True])
            self.assertEqual([len(r["history"]) for r in rows],[1,1,2,2])
            self.assertEqual(len(store),6)
            blocked=trial(calls,"both",("surgery",None))
            self.assertIsNone(blocked["selected"])
            self.assertFalse(blocked["supported"])
            self.assertFalse(trial(calls,"both",(None,None))["supported"])
            replay=run.Calls(False)
            self.assertEqual(rows,[trial(replay,a) for a in p.ARMS])
            self.assertEqual(len(answers),2)
            self.assertEqual(store,replay.data)

        for r in rows:
            report.inspect(r)
        a,b = rows[0],rows[-1]
        self.assertEqual(report.counts([report.inspect(b)])["vetoedWrong"],1)
        for broken in (a | dict(right=True), b | dict(wrong=True), b | dict(history=b["history"][:1]),
                       b | dict(supported=False), b | dict(selected="x"), a | dict(cited=True)):
            with self.assertRaises(EvidenceError):
                report.inspect(broken)
        first, last = b["history"]
        with self.assertRaises(EvidenceError):
            report.inspect(b | dict(history=[first | dict(term="other"), last]))
        with self.assertRaises(EvidenceError):
            report.inspect(b | dict(history=[first | dict(choice=-1), last]))
        with self.assertRaises(EvidenceError):
            report.inspect(b | dict(arm="simple"))
        for field in ("kind","rank","firstRank"):
            with self.assertRaises(EvidenceError):
                report.inspect(b | {field:None})
        with self.assertRaises(EvidenceError):
            report.audit_decision(last | dict(reason="weak_topic"),"both")
        for changes in (dict(proposed=task.key),dict(raw="uncertain"),dict(reason="model")):
            with self.assertRaises(EvidenceError):
                report.inspect(b | dict(history=[first | changes, last]))
        def two(r):
            return [report.inspect(r | dict(repeat=j)) for j in (1,2)]
        effects=report.contrast(two(a),two(b))
        self.assertEqual(effects["transitions"]["fallbackSupport"],2)
        self.assertEqual(effects["transitions"]["rejectedWrong"],2)
        self.assertEqual(effects["transitions"]["fallbackWrong"],0)
        self.assertEqual(report.counts(two(a))["firstWrong"],2)
        self.assertEqual(report.counts(two(b))["correctFirst"],2)

    def test_diagnostics(self):
        tests = [dict(model=m,repeat=j,arm=a,case=c,key=k,verdict="uncertain",raw="uncertain",fixed="uncertain",reason="model")
                 for m in q.b.MODELS for j in (1,2) for a in p.ARMS for c in ("right","outcome","level")
                 for k in range(8)]
        self.assertEqual(report.diagnostics(tests)["gemma"]["both"]["level"]["correct"],0)
        with self.assertRaises(EvidenceError):
            report.diagnostics(tests[:-1]+tests[-2:-1])
        with self.assertRaises(EvidenceError):
            report.diagnostics([tests[0] | dict(reason="outcome"), *tests[1:]])

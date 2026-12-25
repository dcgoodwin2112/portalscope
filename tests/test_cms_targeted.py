from unittest import TestCase
from unittest.mock import patch, Mock

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_targeted_score as run, cms_targeted_report as report

p, q, cap = run.policy, run.q, run.capture


class Recovery(TestCase):
    def test_exception(self):
        text = "Readmissions following knee arthroplasty in Kansas (KS)"
        card = dict(title="Visits - State",description="Hospital readmissions")
        counts = p.old.first.frequencies(dict.fromkeys("abcd",card))
        def check(arm, verdict="accepted"):
            return p.decide(arm,text,card,counts,verdict)
        self.assertEqual(check("full"), ("uncertain","weak_topic"))
        for arm in ("refined","targeted"):
            self.assertEqual(check(arm), ("accepted","explicit"))
            for verdict in ("invalid","uncertain","mismatch"):
                self.assertEqual(check(arm,verdict),(verdict,"model"))
        self.assertFalse(p.explicit(text+" and deaths",card))
        self.assertFalse(p.explicit("Complication rate",card))
        self.assertFalse(p.explicit("Hospital reports",card))
        card["title"]="Visits - National"
        for arm in ("full","refined","targeted","level"):
            self.assertEqual(check(arm),("mismatch","level"))
        self.assertEqual(check("outcome")[0],"accepted")
        card.update(title="Visits - State",description="Patient data")
        self.assertEqual(check("refined")[1],"weak_topic")
        self.assertEqual(check("level")[0],"accepted")
        card["description"]="Complications"
        self.assertEqual(check("level"),("mismatch","outcome"))

    def test_keywords(self):
        wrong = dict(title="Complications - State",description="Knee replacement")
        def retry(first, last, question="Unplanned readmissions"):
            return p.retry(question,wrong,first,last)
        self.assertEqual(retry("knee","hospital"),("readmissions","replace"))
        self.assertEqual(retry("knee",None),("readmissions","missing"))
        self.assertEqual(retry("READMISSIONS","knee"),("knee","duplicate"))
        self.assertEqual(retry("knee","Readmissions"),("Readmissions","same"))
        self.assertEqual(retry("knee","hip","Complications"),("hip","ineligible"))
        self.assertEqual(retry(None,"hip"),("hip","ineligible"))
        self.assertIsNone(p.keyword("complications and mortality"))
        self.assertEqual(p.keyword("excess days in acute care"),"EDAC")

    def test_generation(self):
        with patch.object(q.b, "ask",return_value=(dict(topic="Hospital"),2)):
            task=q.TASKS["kyjoint"]
            self.assertEqual(q.base.e.generate("oss",task,"slots",dict(query=None))["query"],"Hospital")
            self.assertIsNone(q.base.e.generate("oss",task,"slots",dict(query="hospital"))["query"])
        with patch.object(q,"get",return_value=dict(query="hip surgery",tokens=3)):
            self.assertEqual(q.pair(1,"oss","kyjoint"),("hip surgery","hip",3,0))
        with patch.object(q,"schedule",return_value=[]):
            self.assertEqual(set(cap.queries(1)),set(p.WORDS.values()))

    def test_capture(self):
        index = Mock()
        index.search.return_value = ["x"]
        self.assertEqual(cap.collect(index, ["k"], {"x":1}),{"k":["x"]})
        index.confirm.assert_called_once()
        for orders in ({},{"k":["y"]},{"k":["x","x"]}):
            with self.assertRaises(EvidenceError):
                cap.validate(orders,["k"],{"x":1})

    def test_panel(self):
        jobs=list(run.panel.challenges())
        self.assertEqual(len(jobs),8)
        for k,task,cards in jobs:
            self.assertEqual(set(cards),{"level","right","procedure","sparse"})
            self.assertNotEqual(cards["right"],cards["procedure"])
            self.assertTrue(all(p.explicit(task.question,c) for c in cards.values()))

    def test_trial(self):
        key="kyreturn"
        task=q.TASKS[key]
        cards={"x":dict(title="Complications - State",description="Hip or knee replacement",file=None),
               task.key:dict(title="Visits - State",description="Readmissions",file=None)}
        ranks={"knee":["x"],"hospital":["x"],"readmissions":[task.key]}
        store={}
        def save(name,record):
            self.assertNotIn(name,store)
            store[name]=record
        def ask(m,t,text,tool,**kw):
            if tool["name"]=="read":
                return dict(number=1),2
            if tool["name"]=="verify":
                self.assertEqual(set(kw["candidate"]),{"title","description"})
                return dict(subject="match",geography="match"),3
            return dict(status="no_file",field="",value="",rows=[]),5
        def trial(arm,terms=("knee","hospital")):
            return run.trial(calls,["ckan",1,"oss",key],terms,ranks,cards,cards,{},[],
                             p.old.first.frequencies(cards),arm)
        with patch.object(q,"save",side_effect=save),patch.object(q,"get",side_effect=store.__getitem__), \
                patch.object(q.b,"ask",side_effect=ask):
            calls=run.Calls(True)
            broad=trial("refined")
            changed=trial("targeted")
            self.assertFalse(broad["supported"] or broad["selected"])
            self.assertEqual(changed["cause"],"replace")
            self.assertTrue(changed["right"] and changed["supported"])
            self.assertEqual(changed["history"][0],broad["history"][0])
            self.assertEqual(len(store),6)
            self.assertFalse(trial("targeted",(None,None))["supported"])
            self.assertTrue(trial("targeted",(None,"readmissions"))["supported"])
            self.assertEqual(len(trial("targeted",("readmissions","hospital"))["history"]),1)
            calls=run.Calls(False)
            self.assertEqual(trial("targeted"),changed)

        def audit(row):
            return report.inspect(row,cards,p.old.first.frequencies(cards),ranks,("knee","hospital"))
        left, right=audit(broad),audit(changed)
        self.assertEqual(report.counts([right])["actions"],5)
        self.assertEqual(report.counts([right])["fallback"],1)
        events = report.recovery([left],[right])
        self.assertEqual((events["newSupport"],events["vetoed"],events["broadRepeatWrong"]),(1,1,1))
        self.assertEqual(events["targetedRepeatWrong"],0)
        for update in (dict(cause="same"),dict(broad=None),dict(supported=False),dict(firstRank=9),
                       dict(selected=None),dict(rank=0),dict(wrong=True),dict(right=False),dict(kind="numeric")):
            with self.assertRaises(EvidenceError):
                audit(changed | update)
        a,z = changed["history"]
        # Keep the chosen source valid while changing the unselected tail.
        with self.assertRaises(EvidenceError):
            audit(changed | dict(history=[a | dict(ids=["x", task.key]), z]))
        # An unselected row has no citations that could also invalidate this change.
        with self.assertRaises(EvidenceError):
            audit(broad | dict(right=True))
        for update in (dict(reason="model"),dict(verdict="accepted"),dict(fixed="mismatch"),
                       dict(choice=-1),dict(proposed=None),dict(ids=[]),dict(step="final")):
            with self.assertRaises(EvidenceError):
                audit(changed | dict(history=[a | update,z]))
        with self.assertRaises(EvidenceError):
            report.recovery([left],[right | dict(history=[a | dict(term="other"),z])])

    @patch.object(q.base, "pins", return_value={"snapshot": "test"})
    def test_pins(self, previous):
        normal=q.pins()
        with patch.object(q,"__file__",p.__file__):
            self.assertNotEqual(q.pins(),normal)

    def test_alternate_only(self):
        task = q.TASKS["kyreturn"]
        card = dict(title="Unplanned Hospital Visits - State",description="Readmissions")
        entries={task.key:card}
        s=dict(step="final",term="visits",ids=[task.key],choice=1,proposed=task.key,
               raw="accepted",fixed="accepted",verdict="accepted",reason="model")
        row=dict(key="kyreturn",arm="outcome",history=[s],initial=None,broad="visits",
                 alternate="visits",cause="ineligible",right=True,wrong=False,selected=task.key,
                 contract=True,cited=True,supported=True,factual=True,firstRank=0,rank=1,kind="no_file")
        def audit(r,orders):
            return report.inspect(r,entries,{},orders,(None,"visits"))
        counts=report.counts([audit(row,{"visits":[task.key]})])
        self.assertEqual((counts["alternateOnly"],counts["alternateCorrect"],counts["firstChecks"],
                          counts["correctFirst"],counts["fallback"]),(1,1,0,0,0))
        empty=s | dict(ids=[],choice=None,proposed=None,raw="skipped",fixed="skipped",verdict="skipped",reason="none")
        blank=row | dict(history=[empty],rank=0,selected=None,right=False,cited=False,supported=False)
        audit(blank,{"visits":[]})
        with self.assertRaises(EvidenceError):
            audit(blank,{})
        with self.assertRaises(EvidenceError):
            audit(blank | dict(history=[empty | dict(reason="explicit")]),{"visits":[]})

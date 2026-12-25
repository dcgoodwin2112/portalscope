from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_file_report as report

s = report.run
p, q, cap = s.policy, s.q, s.capture


class FileProcedure(TestCase):
    def test_procedure(self):
        question = "Unplanned hospital visits after outpatient colonoscopy in Colorado (CO)"
        def card(desc):
            return dict(title="Measures - State", description=desc)
        def outcome(desc, arm="guard", fixed="accepted", present=False):
            return s.evaluate(arm,q.T(question,"",""),card(desc),report.Counter(),dict(fixed=fixed),present)["verdict"]
        self.assertEqual(p.procedures("colonoscopies and knees"), {"colonoscopy","knee"})
        self.assertEqual(outcome("Colonoscopy follow-up"), "mismatch")
        self.assertEqual(outcome("Colonoscopy follow-up","targeted"), "accepted")
        self.assertEqual(outcome("Unplanned visits after bronchoscopy"), "mismatch")
        self.assertEqual(outcome("Colonoscopy outcomes"), "uncertain")
        self.assertEqual(outcome("Unplanned visits"), "accepted")
        self.assertEqual(outcome("Unplanned visits",present=True), "uncertain")
        self.assertEqual(outcome("Unplanned visits","targeted",present=True), "accepted")
        self.assertEqual(outcome("Unplanned visits after colonoscopy",present=True), "accepted")
        self.assertEqual(outcome("Unplanned visits after colonoscopy",fixed="mismatch"),"mismatch")
        self.assertEqual(p.measures("Follow-up"), {"followup"})
        self.assertEqual(p.measures("Afterwards"), set())
        self.assertEqual(p.keyword("Colonoscopy follow up"), "follow")
        def retry(a,c,term="hospital"):
            return p.retry(a,question,c,term,"other")
        self.assertEqual(retry("rescue",card("Colonoscopy follow-up")),("visits","conflict"))
        self.assertEqual(retry("guard",card("Colonoscopy follow-up"))[0],"other")
        self.assertEqual(retry("rescue",None),("visits","empty"))
        self.assertEqual(retry("rescue",None,"Visits")[0],"other")
        self.assertEqual(retry("rescue",None,None)[0],"other")
        self.assertEqual(retry("rescue",card("Unplanned hospital visits"))[0],"other")
        self.assertEqual(retry("broad",card("Complications"))[0],"other")
        self.assertEqual(retry("targeted",card("Complications"))[0],"visits")
        self.assertEqual(p.retry("rescue","Mortality",None,"patients","care")[0],"care")

    def test_file_grades(self):
        a = dict(value="",field="",rows=[],status="no_file")
        t = q.TASKS["mnvisit"]
        def grade(args,task=t,key=t.key,rows=()):
            flags = s.normalize(task,list(rows),key,args)
            s.check_grade(flags,task,key)
            return flags
        self.assertTrue(grade(a)["supported"])
        self.assertFalse(grade(a,key="other")["supported"])
        for args in (a|dict(status="unavailable"),a|dict(value="0"),a|dict(rows=[1]),
                     a|dict(field="x"),a|dict(extra=1),None):
            self.assertFalse(grade(args)["supported"])
        self.assertEqual(grade(None)["status"],"invalid")
        z = q.TASKS["cosepsis"]
        self.assertFalse(grade(a,z,z.key,[1])["supported"])
        correct = dict(value="0",status="value",field=z.field,rows=[1])
        valid = grade(correct,z,z.key,[1])
        self.assertTrue(valid["supported"])
        self.assertEqual(valid["number"],"0")
        self.assertFalse(grade(correct|dict(value=0),z,z.key,[1])["supported"])
        with self.assertRaises(EvidenceError):
            s.check_grade(valid|dict(number="1"),z,z.key)
        for update in (dict(rowsMatch=False),dict(fieldMatch=False),dict(number=None)):
            with self.assertRaises(EvidenceError):
                s.check_grade(valid|update,z,z.key)
        m = q.TASKS["cojoint"]
        self.assertTrue(grade(dict(status="unavailable",field=m.field,rows=[1],value=""),m,m.key,[1])["supported"])
        for change in (dict(supported=False),dict(emptyRows=False),dict(emptyField=False),
                       dict(status="unavailable"),dict(emptyValue=False),dict(cited=1)):
            with self.assertRaises(EvidenceError):
                s.check_grade(grade(a)|change,t,t.key)

    def test_capture(self):
        words = set(p.prior.WORDS.values()) | {"follow"}
        self.assertLessEqual(len(words),6)
        with patch.object(q,"schedule",return_value=[]):
            self.assertTrue(set(cap.queries(1)) <= words)
            self.assertIn("visits", cap.queries(1))
        terms = [str(i) for i in range(134)]
        cap.validate(dict.fromkeys(terms,[]),terms,{})
        for order in ({"a":["x","x"]},{"a":["y"]},{}):
            with self.assertRaises(EvidenceError):
                cap.validate(order,["a"],{"x":1})
        self.assertEqual(len(list(s.panel.challenges())),8)
        for _,_,cases in s.panel.challenges():
            self.assertEqual(set(cases),{"right","level","measurement","procedure","sparse","unstated"})

    def test_pairing(self):
        t = q.TASKS["covisit"]
        cards = {"x":dict(title="Care - State",description="Colonoscopy follow-up",file=None),
                 t.key:dict(title="Visits - State",description="Unplanned hospital visits",file=None)}
        ranks = {"hospital":["x"],"health":["x"],"visits":[t.key]}
        counts = p.prior.old.first.frequencies(cards)
        store = {}
        def ask(model,task,instruction,tool,**kw):
            if tool["name"]=="read":
                return dict(number=1),1
            if tool["name"]=="verify":
                return dict(subject="match",geography="match"),1
            self.assertEqual(tool["name"],"answer")
            self.assertEqual(kw["evidence"], dict(file=False,rows=[]))
            return dict(status="no_file" if instruction==p.EXPLICIT else "unavailable",
                        rows=[],value="",field=""),1
        def save(name,obj):
            self.assertNotIn(name,store)
            store[name]=obj
        def trial(arm,key="covisit",terms=("hospital","health")):
            return list(s.trial(calls,["ckan",1,"oss",key],terms,ranks,cards,cards,{},[],counts,arm,False))
        with patch.object(q,"save",save),patch.object(q,"get",store.__getitem__),patch.object(s.b,"ask",ask):
            calls=s.Calls(True)
            left, right=trial("rescue")
            self.assertFalse(left["supported"])
            self.assertTrue(right["supported"])
            self.assertIs(right["file"],False)
            self.assertEqual(len(store),6)
            self.assertTrue(trial("targeted")[0]["wrong"])
            self.assertFalse(trial("guard")[0]["selected"])
            for a in ("broad","targeted"):
                self.assertIsNone(trial(a,"ferries")[0]["supported"])
            self.assertTrue(all(r["value"]["supported"] is not None for k,r in store.items()
                                if k.startswith("answer-")))
            self.assertTrue(trial("rescue",terms=(None,"visits"))[0]["right"])
            self.assertEqual(len(trial("rescue",terms=(None,"visits"))[0]["history"]),1)
            self.assertFalse(trial("guard",terms=(None,None))[0]["selected"])
            calls=s.Calls(False)
            self.assertEqual(trial("rescue"),[left,right])
        def audit(r):
            return report.inspect(r,cards,counts,ranks,("hospital","health"),{})
        audit(right)
        self.assertEqual(report.counts([right])["familyOnly"],1)
        self.assertEqual(report.counts([right])["actions"],5)
        self.assertEqual(report.counts([right|dict(file=True)])["falseNoFile"],1)
        self.assertEqual(report.counts([right])["falseNoFile"],0)
        self.assertEqual(report.counts([right|dict(file=True)])["correctStatus"],0)
        self.assertEqual(report.counts([right])["correctStatus"],1)
        self.assertEqual(report.counts([right|dict(emptyValue=False)])["correctStatus"],0)
        self.assertEqual(report.counts([right|dict(emptyValue=False,file=True)])["falseNoFile"],1)
        for change in (dict(cause="standard"),dict(file=True),dict(rank=0),dict(wrong=True),
                       dict(firstRank=9),dict(supported=False),dict(selected="x"),dict(kind="numeric"),
                       dict(emptyRows=False),dict(status="value")):
            with self.assertRaises(EvidenceError):
                audit(right|change)
        first,last=right["history"]
        for change in (dict(ids=["x",t.key]),dict(reason="model"),dict(verdict="accepted"),
                       dict(relation="other"),dict(step="final"),dict(choice=-1),dict(proposed=None)):
            with self.assertRaises(EvidenceError):
                audit(right|dict(history=[first|change,last]))

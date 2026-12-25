from unittest import TestCase
from opendata_agent_check.aggregates import EvidenceError
from tools import cms_confirm_report as rpt


def paths():
    return [dict(site="dkan",model="oss",key=k,repeat=j,kind="numeric",proposed="A",
                 supported=False,wrong=True,verifiedCorrect=False)
            for k in ("q1","q2","q3") for j in (1,2)]


class Reporting(TestCase):
    def test_changes(self):
        old=paths()
        new=[r|dict(supported=True,wrong=False) for r in old]
        for key in ("wrong","supported"):
            self.assertEqual(rpt.paired(old,new,key)["effect"],"gain")
            self.assertEqual(rpt.paired(new,old,key)["effect"],"harm")
        old[0]["supported"]=True
        new[0]["supported"]=False
        self.assertEqual(rpt.paired(old,new,"supported")["effect"],"inconclusive")
        self.assertEqual(rpt.paired(old,new,"supported")["losses"],[["q1"],[]])

    def test_repeats(self):
        old=paths()
        new=paths()
        new[0]["supported"]=new[1]["supported"]=True
        self.assertEqual(rpt.paired(old,new,"supported")["effect"],"inconclusive")
        new[2]["supported"]=new[3]["supported"]=True
        self.assertEqual(rpt.paired(old,new,"supported")["effect"],"gain")
        new[4]["supported"]=True
        old[4]["supported"]=True
        old[1]["supported"]=True
        self.assertEqual(rpt.paired(old,new,"supported")["effect"],"inconclusive")

    def test_pairing(self):
        x,y=paths(),paths()
        for bad in (x[:-1],x+[x[0]],[v|dict(site="ckan") for v in x],x[1:]+[x[0]|dict(kind="absent")]):
            with self.assertRaises(EvidenceError):
                rpt.paired(x,bad,"supported")
        y[0]["proposed"]="B"
        with self.assertRaises(EvidenceError):
            rpt.paired(x,y,"verifiedCorrect")

    def test_denominators(self):
        sc=rpt.scoring
        task=rpt.t.TASKS["mental"]
        ids=[task.key]
        row=dict(ids=ids,final=ids,method="none",first=dict(query="care"),retry=None)
        job=("ckan",2,"oss","mental","control",row,False)
        record=sc.result(job,1,dict(prior="invalid",repair="accepted"),
                         dict.fromkeys(sc.reader.FIELDS,True),"repair",{})
        total=rpt.counts([record])
        self.assertEqual([total[k] for k in ("repairs","invalidBefore","repaired","correctChecks",
                                             "repairedCorrect","withoutFile","supported")],[1]*7)
        self.assertEqual([total[k] for k in ("numberMatches","numeric","invalid","wrong")],[0]*4)
        for change in (dict(verifiedCorrect=False),dict(status="blocked"),dict(cited=False)):
            with self.assertRaises(EvidenceError):
                rpt.counts([record|change])
        absent=record|dict(kind=rpt.b.ABSENT,supported=None)
        self.assertNotIn("supported",rpt.counts([absent]))
        with self.assertRaises(EvidenceError):
            rpt.counts([record,absent])

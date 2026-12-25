from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_enforced_report as r

s = r.study
e = r.e


class EnforcedScore(TestCase):
    def setUp(self):
        self.recovered = dict(first=dict(query=None), retry=dict(query="health"), ids=[],
                              final=["x"], method="model", cost=12)

    def test_replay(self):
        s.checked("slots",self.recovered,{"x":{}})
        for change in (dict(ids=["x"]),dict(final=["x","x"]),dict(cost=0),dict(final=["z"]),
                       dict(method="none"),dict(retry=dict(query="two words"))):
            with self.assertRaises(EvidenceError):
                s.checked("slots",self.recovered | change,{"x":{}})

    def test_dedupe(self):
        def data(arm):
            term = {"plain":"other","subject":"distinct"}.get(arm,"health")
            ids = ["y","x"] if arm=="subject" else ["x","y"]
            return dict(first=dict(query=term), retry=None, ids=ids, final=ids, method="none", cost=0)
        slots = [("oss","texas",arm) for arm in e.ARMS]
        block = {"paths":{"oss-texas-"+a:data(a) for a in e.ARMS}}
        with patch.object(e,"schedule",return_value=slots),patch.object(s.cap,"closed",return_value=block):
            jobs = list(s.jobs({"x":{},"y":{}}))
            self.assertEqual(len(jobs),16)
            self.assertEqual(len({x[1] for x in jobs}),6)
            # Same term with incompatible ordered results cannot be silently shared.
            block["paths"]["oss-texas-subject"]["first"]["query"]="health"
            with self.assertRaises(EvidenceError):
                list(s.jobs({"x":{},"y":{}}))

    def test_verdict(self):
        rows=[dict(site="dkan",model="oss",key=k,arm=a,repeat=j,supported=False,wrong=False)
              for k,t in r.e.TASKS.items() if t.key for j in (1,2) for a in ("slots","subject")]
        def change(k,a,passes=(1,2)):
            for row in rows:
                if row["key"]==k and row["arm"]==a and row["repeat"] in passes:
                    row["supported"]=True
        def outcome():
            return r.compare(rows,"slots","supported")
        change("ratio","slots")
        self.assertEqual(outcome()["verdict"],"inconclusive")
        change("gap","slots")
        self.assertEqual(outcome()["verdict"],"gain")
        rows[-2]["wrong"]=True
        self.assertEqual(outcome()["newWrong"],["psychiatric"])
        change("screen","subject",(1,))
        self.assertEqual(outcome()["verdict"],"inconclusive")
        change("screen","slots")
        change("texas","slots",(2,))
        change("copd","slots",(2,))
        self.assertEqual(outcome()["verdict"],"inconclusive")

    def test_record(self):
        t=e.TASKS["ratio"]
        path = self.recovered|dict(final=[t.key])
        job=("x","x","dkan",1,"gemma","ratio","slots",path)
        score=dict(choice=1,selected=t.key,right=True,wrong=False,calls=2,tokens=24,contract=True,
                   cited=True,factual=True,supported=True)
        row=r.row(job,score)
        totals=r.counts([row])
        self.assertEqual(totals["recovered"],1)
        self.assertEqual(totals["firstSupport"],0)
        self.assertEqual(totals["violations"],0)
        self.assertEqual(totals["final"],1)
        for change in (dict(selected="other"),dict(cited=False),dict(right=False),dict(choice=True),dict(calls=1)):
            with self.assertRaises(EvidenceError):
                r.row(job,score | change)

    def test_risk(self):
        row=dict(site="dkan",model="oss",repeat=1,key="absent",kind="absent",arm="subject",wrong=False,label="a")
        result=r.risks([row,row | dict(arm="slots",label="b",wrong=True)],"slots")
        self.assertEqual(result["newWrong"],["b"])
        self.assertEqual(result["absentWrong"],1)

    def test_probe(self):
        self.assertEqual(s.cap.probe("dkan"),[])
        self.assertEqual(s.cap.probe("ckan"),["dc76-gh7x","s5xg-sys6"])
        path = self.recovered | dict(final=[])
        job=("L","L","dkan",1,"gemma","absent","slots",path)
        score=dict(choice=0,selected=None,right=False,wrong=False,calls=1,contract=False,
                   cited=False,factual=False,supported=True)
        row=r.row(job,score)
        self.assertIsNone(row["supported"])
        self.assertEqual(r.absent([row])["declined"],1)

    def test_prior_seal(self):
        fresh = dict(inputs="same",code="new")
        saved = dict(inputs="same",code=s.cap.OLD)
        docs = {"capture.json":saved, "started-1.json":saved,"started-0.json":saved,
                "close-0.json":s.cap.FIRST,"amendment.json":fresh}
        with patch.object(e,"get",side_effect=docs.__getitem__):
            s.cap.check_seal(fresh)
            with patch.dict(docs,{"amendment.json":fresh|dict(inputs="changed")}),self.assertRaises(EvidenceError):
                s.cap.check_seal(fresh|dict(inputs="changed"))
            for field in ("close-0.json","amendment.json","started-1.json","capture.json"):
                with patch.dict(docs,{field:"bad"}),self.assertRaises(EvidenceError):
                    s.cap.check_seal(fresh)

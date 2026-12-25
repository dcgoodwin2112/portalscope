"""Factor assignment, catalogue visibility and replay. No live service required."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import run_catalogue_payments as run, catalogue_payment_results as results
from opendata_agent_check.workspace import payments, compact
from opendata_agent_check.workspace.engine import Problem
from .test_grouped_payments import scripted, job, HALF, GOOD


def simulate(condition,site="dkan"):
    j = job(condition=condition,site=site)
    return scripted(j,["start","table",HALF,"3 4",GOOD],run.run)


class Conditions(unittest.TestCase):
    def test_balance(self):
        seen = set()
        positions = set()
        for i,batch in enumerate(run.schedule()):
            self.assertEqual(len(batch),4)
            self.assertEqual({j["condition"] for j in batch},set(run.CONDITIONS))
            for j in batch:
                seen.add(run.filename(j))
                positions.add((j["site"],j["model"],j["ledger"],j["condition"],i//2%4))
        self.assertEqual(len(seen),256)
        self.assertEqual(len(positions),256)

    def test_catalogue(self):
        for site in run.native.ORIGINS:
            data = run.catalogue(site,True)
            names = run.grouped.api.tables() | run.grouped.data.tables()
            self.assertEqual(set(data),{"datasets","summaries_in_dataset_order"})
            self.assertEqual(len(data["datasets"]),20)
            self.assertEqual(data["datasets"],sorted(data["datasets"]))
            for link,row in zip(data["datasets"],data["summaries_in_dataset_order"],strict=True):
                table, = [t for t in names.values() if link=="/dataset/"+("dataset-" if site=="dkan" else "")+t.slug]
                self.assertEqual(row,dict(title=table.title,description=table.description))
            self.assertEqual(run.catalogue(site,False),dict(datasets=data["datasets"]))

    def test_wire(self):
        for site in run.native.ORIGINS:
            initial = []
            for condition in run.CONDITIONS:
                record,sent = simulate(condition,site)
                initial.append(sent[0])
                self.assertEqual("begin your final answer" in str(sent[0]),condition.endswith("-json"))
                self.assertIn("NO ANSWER",str(sent[0]))
                self.assertEqual("summaries_in_dataset_order" in str(sent[1]),condition.startswith("summaries"))
                self.assertIn("count_by_half_year",str(sent[2]))
                self.assertNotIn("tools",sent[-1])
                self.assertEqual(record["followup"]["outcome"],"correct")
                self.assertEqual(len(record["catalogues"]),1)
            self.assertEqual(initial[0],initial[1])
            self.assertEqual(initial[2],initial[3])
            self.assertNotEqual(initial[0],initial[2])

    def test_binding(self):
        r,_ = simulate("summaries-json")
        j = r["initial"]["job"]
        for mutate in (lambda x:x["catalogues"].clear(),
                       lambda x:x["catalogues"][0].update(digest="x"),
                       lambda x:x["initial"].update(first_request="x"),
                       lambda x:x["followup"].update(protocol="x")):
            bad = deepcopy(r)
            mutate(bad)
            with self.assertRaises(EvidenceError):
                run.validate(bad,j)
        with self.assertRaises(EvidenceError):
            scripted(job(condition="links",extra=True),["start",GOOD],run.run)
        for option in (dict(condition="links-json"), dict(condition="bad"),dict(variant="existing"),
                       dict(question="distinct"),dict(extra=True)):
            with self.assertRaises(EvidenceError):
                run.validate(r,j | option)

    def test_order(self):
        real = run.grouped.sources.Reader.run
        def change(reader,*args):
            page = real(reader,*args)
            data = json.loads(page.data)
            data["datasets"].reverse()
            return run.replace(page,data=run.wire(data))
        with patch.object(run.grouped.sources.Reader,"run",change),self.assertRaises(EvidenceError):
            simulate("summaries")

    def test_repeat(self):
        for key in run.grouped.KEYS:
            j = job(condition="summaries",ledger=key)
            steps = ["start","start","table",HALF.replace("birch",key),json.dumps(run.grouped.KEYS[key]["halves"])]
            r,_ = scripted(j,steps,run.run)
            self.assertEqual([e["event"] for e in r["catalogues"]],[0,1])
            self.assertTrue(r["initial"]["progress"]["intended"])
            self.assertEqual(r["initial"]["outcome"],"correct")

    def test_no_paths(self):
        with self.assertRaises(EvidenceError):
            run.filename(job(condition="../bad"))


class Workspace(unittest.TestCase):
    def matrix(self):
        sample = results.public(simulate("links")[0])
        return [dict(sample,**{key:j[key] for key in ("model","site","ledger","condition","round")})
                for batch in run.schedule() for j in batch]

    def test_matched(self):
        rows = self.matrix()
        r = rows[0]
        r["final"] = dict(shape=None,facts=None,compliant=None,incomplete=True,reason="timeout",correct=False)
        selected = {k:r[k] for k in ("model","site","ledger")}
        all_rows = payments.compare(rows,**selected)
        self.assertEqual(len(all_rows["trials"]),16)
        self.assertEqual(all_rows["comparable"],3)
        self.assertEqual(len(payments.compare(rows,matched=True,**selected)["trials"]),12)
        self.assertEqual(len(payments.compare(rows,matched=True)["trials"]),252)
        self.assertEqual(payments.compare(rows,model="oss")["planned"],32)
        self.assertEqual(payments.compare(rows,site="ckan")["planned"],32)
        self.assertEqual(payments.compare(rows,ledger="alder")["planned"],16)
        for case in (rows[1:],rows+[rows[0]]):
            with self.assertRaises(Problem):
                payments.compare(case)
        for args in (dict(matched=1),dict(site="arbitrary"),dict(ledger=[]),dict(model="foo")):
            with self.assertRaises(Problem):
                payments.compare(rows,**args)

    def test_scores(self):
        record,_ = simulate("links")
        record["secret"] = "not-public"
        row = results.public(record)
        self.assertNotIn("not-public",json.dumps(row))
        self.assertEqual(set(row),set("model site ledger round condition catalogue found delivered evidence "
                                      "first final eligible sent tokens estimated retry_tokens".split()))
        self.assertEqual(set(row["first"]),set("shape facts compliant correct incomplete reason".split()))
        self.assertEqual(row["first"],dict(shape="vector",facts=True,compliant=False,correct=False,
                                          incomplete=False,reason=None))
        self.assertTrue(row["final"]["correct"])
        stats = payments.summarize([row])
        self.assertEqual([stats[k] for k in ("starts","catalogue","found","delivered","supported","retries","recovered")],
                         [1]*7)
        self.assertEqual(stats["first"],dict(facts=1,wrong=0,unknown=0,compliant=0,both=0,incomplete=0))
        self.assertEqual(stats["final"],dict(facts=1,wrong=0,unknown=0,compliant=1,both=1,incomplete=0))
        b = dict(row,evidence=False,sent=False,found=False,delivered=False)
        stats = payments.summarize([b])
        self.assertEqual([stats[k] for k in ("found","delivered","supported","retries","recovered")],[0]*5)
        r,_ = scripted(job(condition="links"),["start",'{"H1":0,"H2":0}'],run.run)
        stats = payments.summarize([results.public(r)])
        self.assertEqual(stats["first"],dict(facts=0,wrong=1,unknown=0,compliant=1,both=0,incomplete=0))

    def test_export(self):
        items = self.matrix()
        report = results.export(items)
        self.assertIn("64 of 64",report["index.html"])
        self.assertEqual(len(json.loads(report["trials.json"])),256)
        for value in ("https://","<script","/Users/","not-public",'"counts"', '"receipt"', '"id"', '"answer"'):
            self.assertNotIn(value,report["trials.json"]+report["index.html"])

    def test_duplicate(self):
        r,_ = simulate("links")
        with patch.object(run,"load",return_value=r) as read,self.assertRaises(EvidenceError):
            results.collect()
        self.assertEqual(read.call_count,2)

    def test_disclosure(self):
        for field in ("private_prompt","counts","facts","shape","reason","correct","round","tokens","sent"):
            rows = self.matrix()
            r = rows[0]
            if field in ("private_prompt","tokens","round","sent"):
                r[field] = {"tokens":-1,"round":True,"sent":False}.get(field,"CANARY")
            else:
                r["final"][field] = False if field in ("facts","correct") else "CANARY"
            with self.assertRaises(Problem,msg=field):
                results.export(rows)

    def test_retry_catalogue(self):
        r = self.matrix()[0]
        r.update(found=False,delivered=False,evidence=False)
        self.assertTrue(payments.checked(r))  # The agent can have calculated on a different ledger.
        r["catalogue"] = False
        self.assertFalse(payments.checked(r))

    def test_agent(self):
        t = dict(answer_quality=dict(facts=True,format=False),condition="fetch",outcome="no-answer")
        row = dict(kind="agent",view=dict(questions=[dict(template="grouped-counts")],tasks=dict(trials=[t])),
                   settings=dict(conditions=["fetch"],attempts=2,model="scripted",selected=["q"]))
        row["grouped"] = payments.grouped(row)
        self.assertIsNone(row["grouped"]["discovery"])
        self.assertIsNone(row["grouped"]["recovery"])
        self.assertEqual(row["grouped"]["both"],0)
        self.assertEqual(row["grouped"]["scheduled"],2)
        self.assertEqual(row["grouped"]["checked"],1)
        self.assertEqual(row["grouped"]["format"]["failed"],1)
        self.assertEqual(row["grouped"]["facts"]["passed"],1)
        self.assertEqual(compact.summary(row)["grouped"],row["grouped"])

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.redact import Redactor
from opendata_agent_check.tasks.model import Reply
from opendata_agent_check.discovery import discovery_api as api, run_discovery as study
from tools.grant_benchmark import CASES, FIELDS, generate, NOTE
from tools.grant_portals import table
from .model_fake import calls, Recording


def page(offset, n=100, rows=None, filters=None):
    return dict(kind="page", offset=offset, limit=n, filters=filters or [],
                rows=min(n, 202-offset) if rows is None else rows)


def correct():
    return Reply(text='Use distinct award IDs. All amounts are populated and different.\n' + json.dumps(
        dict(evidence=dict(award_count=202, distinct_amounts=202, amount=None, award_ids=[]),
             calculation=dict(operation="count_distinct", field="award_id", predicted=202))), stop="end")


class Access(unittest.TestCase):
    def test_routes(self):
        rid = table("ckan", "mixed")
        base = api.CK+"datastore_search?resource_id="+rid
        for bad in ("//external", "https://localhost:8443.other"+base, "https://evil.example"+base,
                    "/../"+base, base+"#fragment", base+"&offset=2&%6ffset=3", base+"&x=1",
                    base+"&filters=%ZZ", base+"&offset=-1", base+"&limit=0", base+"&limit=1000000",
                    base+"&q=other", base+"&filters="+json.dumps({"currency": "CAD"}),
                    base+'&filters={"currency":"USD","currency":"USD"}', base+"&filters={%0a}",
                    base+"&filters=[]", base+"&limit=2&limit=3", base.replace(rid,table("ckan","triple"))):
            with self.subTest(bad=bad), self.assertRaises(api.Unsupported):
                api.route("ckan", "mixed", bad)
        req = api.route("ckan", "mixed", base+'&filters={"currency":"USD","fiscal_year":"2025"}&limit=1000')
        self.assertEqual(req.args["limit"], 100)
        self.assertEqual(req.filters, api.SCOPE)
        self.assertEqual(api.route("ckan","mixed",api.native.ORIGINS["ckan"]+base).args["resource_id"], rid)
        self.assertEqual(api.route("ckan","mixed",api.CK+"package_show?id=portalscope-v1-06").kind,"table")

    def test_dkan(self):
        key = api.dataset("dkan", "mixed")
        self.assertEqual(api.route("dkan", "mixed", api.DK+key).kind, "metadata")
        self.assertEqual(api.route("dkan", "mixed", api.DK+key+"?show-reference-ids").kind, "table")
        path = api.STORE+key+"/0?conditions[0][property]=currency&conditions[0][value]=USD"
        self.assertEqual(api.route("dkan", "mixed", path).filters, {"currency": "USD"})
        for extra in ("&conditions[0][operator]=>", "&properties[0]=amount", "&offset=203", "&joins[0]=bad"):
            with self.assertRaises(api.Unsupported):
                api.route("dkan","mixed",path+extra)

    def test_wire(self):
        for site in ("ckan","dkan"):
            rid = table(site,"missing")
            req = api.Request("page","",dict(offset=22,limit=1),{})
            row = generate("missing")[22]
            if site=="ckan":
                q = dict(resource_id=rid,total_was_estimated=False,fields=[dict(id=f) for f in ("_id",*FIELDS)],
                         total=202, records=[row],offset=22,limit=1)
                doc = dict(success=True,result=q)
            else:
                row = {k:str(v) if v is not None else "" for k,v in row.items()}
                q = dict(resources=[dict(id=rid,alias="t")],count=True,properties=list(FIELDS),offset=22,limit=1)
                doc = dict(schema={rid:{}},count=202,results=[row],query=q)
            self.assertEqual(api.page(doc,site,"missing",req)["records"][0][-1], None)
            q["offset"] = 23
            with self.assertRaises(EvidenceError):
                api.page(doc,site,"missing",req)
            q["offset"] = 22
            row["amount"] = 0
            with self.assertRaises(EvidenceError):
                api.page(doc,site,"missing",req)
            row["record_id"] = "private"
            with self.assertRaises(EvidenceError):
                api.page(doc,site,"missing",req)

    def test_identity(self):
        channel=Mock()
        channel.holds_key.return_value=False
        model=study.LocalModel(channel,study.MODELS["gemma"])
        for key in ("oss",None):
            with self.assertRaises(EvidenceError):
                model._reply({"model":key})
        valid = b'{"model":"google/gemma-4-e2b","choices":[{"finish_reason":"stop","message":{"content":"ok"}}]}'
        self.assertEqual(model._read(valid,json.loads(valid),1).text,"ok")
        duplicate = b'{"model":"bad",' + valid[1:]
        with self.assertRaises(study.ProviderError):
            model._read(duplicate,json.loads(duplicate),1)
        req=api.route("ckan","unique",api.CK+"help_show?name=package_show")
        for text,keys in [("Invalid example",[]),("    :param id: Name",["id"])]:
            self.assertEqual(api.project(dict(success=True,result=text),"ckan","unique",req)["parameters"],keys)
        self.assertEqual(api.rejection("ckan","unique",api.CK+"package_show?id=no"),"query-or-id")
        self.assertEqual(api.rejection("dkan","unique","/other"),"other-route")
        self.assertEqual(api.rejection("dkan","unique","https://external.invalid"),"invalid-url")

    def test_projection(self):
        req = api.Request("table","",{})
        doc = dict(success=True,result=dict(name="portalscope-v1-01", resources=[
            dict(id=table("ckan","unique"),datastore_active=True,notes="secret")]))
        self.assertNotIn("secret", str(api.project(doc,"ckan","unique",req)))
        doc["result"]["resources"][0]["id"]="other"
        with self.assertRaises(EvidenceError):
            api.project(doc,"ckan","unique",req)

    def test_coverage(self):
        partial = [page(0),page(0),page(100)]
        self.assertEqual(study.coverage("unique",partial)["covered"],200)
        self.assertFalse(study.coverage("unique",partial)["evidence"])
        self.assertTrue(study.coverage("unique",partial + [page(200)])["full"])
        self.assertFalse(study.coverage("copies",partial)["full"])
        filtered=[page(0,filters=["currency","fiscal_year"]),
                  page(100,rows=98,filters=["currency","fiscal_year"])]
        self.assertTrue(study.coverage("mixed",filtered)["full"])
        with self.assertRaises(EvidenceError):
            study.coverage("mixed",[page(0,rows=99)])
        with self.assertRaises(EvidenceError):
            study.coverage("mixed",[dict(kind="summary")])

    def test_next(self):
        paths = {"dkan":api.STORE + table("dkan","mixed") + "?conditions[0][property]=currency&conditions[0][value]=USD",
                 "ckan":api.CK + "datastore_search?resource_id="+table("ckan","mixed")+'&filters={"currency":"USD"}'}
        for site, path in paths.items():
            request = api.route(site, "mixed", path)
            data = dict(offset=0, records=[0]*100, total=200)
            second = api.route(site,"mixed",study.next_page(request,data))
            self.assertEqual(second.args,dict(request.args,offset=100))
            self.assertEqual(request.filters,second.filters)
            self.assertIsNone(study.next_page(second,dict(data,offset=100)))
            self.assertIsNone(study.next_page(request,dict(data,records=[])))
        path=api.CK+"datastore_search?resource_id="+table("ckan","unique")
        steps=[calls(("fetch",dict(url=path))),correct(),correct()]
        normal, n=self.run_fake("guided", steps)
        linked, l=self.run_fake("continuation", steps)
        self.assertEqual(l.requests[0],n.requests[0])
        self.assertNotIn("offset=100",n.requests[1][1][-1]["text"])
        self.assertIn("offset=100",l.requests[1][1][-1]["text"])
        self.assertFalse(linked["score"]["evidence"])
        self.assertEqual(normal["events"],linked["events"])

    def test_serial(self):
        base, expected, workers = study.batch("qwen")
        self.assertEqual(workers, 4)
        selected = [(i, j) for i, j in expected if j["arm"] == "guided"]
        for mode, size in (("serial-guided", 1), ("continuation", 4)):
            dest, jobs, workers = study.batch("qwen", mode)
            self.assertEqual(dest, base.parent / mode / "qwen")
            self.assertEqual(workers, size)
            self.assertEqual(jobs, [(i, dict(j, arm=mode)) for i, j in selected])
        steps = [calls(("fetch",dict(url=api.CK+"datastore_search?resource_id="+table("ckan","unique")))),
                 correct(), correct()]
        _, normal = self.run_fake("guided", steps)
        _, serial = self.run_fake("serial-guided", steps)
        self.assertEqual(normal.requests, serial.requests)

    def test_schedule(self):
        for model in study.MODELS:
            jobs=list(study.schedule(model))
            self.assertEqual(len(jobs),36)
            self.assertEqual(len({tuple(j.values()) for j in jobs}),36)
            for arm in study.ARMS:
                self.assertEqual(sum(j["arm"]==arm for j in jobs[::3]),4)

    def run_fake(self,arm,steps):
        ad=Mock(platform="ckan")
        ad.fetcher.redactor=Redactor()
        model=Recording(steps)
        def projection(adapter,case,request,until):
            if request.kind=="table":
                return dict(resources=[dict(id=table("ckan",case))])
            return dict(offset=request.args["offset"],limit=100,total=202,records=generate(case)[request.args["offset"]:][:100])
        with patch.object(study,"connect",return_value=ad), patch.object(study,"inspect",return_value=(NOTE,generate("unique"))), \
             patch.object(study,"LocalModel",return_value=model),patch.object(api,"fetch",side_effect=projection):
            result=study.run(dict(model="oss",arm=arm,site="ckan",case="unique"))
        return result,model

    def test_solver(self):
        rid=table("ckan","unique")
        first=calls(("fetch",dict(url=api.CK+"package_show?id=portalscope-v1-01")))
        agg=("duplicate_amounts",dict(table_id=rid))
        r,m=self.run_fake("optimized",[calls(agg),first,calls(agg),correct()])
        self.assertEqual(r["refused"],1)
        self.assertNotIn(rid,repr(m.requests[0]))
        self.assertNotIn(NOTE,m.everything())
        self.assertTrue(r["score"]["passed"])
        self.assertTrue(r["score"]["summary"])
        self.assertFalse(r["score"]["rows"])
        with tempfile.TemporaryDirectory() as t:
            file=Path(t)/"record"
            job=dict(model="oss",arm="optimized",site="ckan",case="unique")
            file.write_text(json.dumps(r))
            self.assertEqual(study.read(file,job),r)
            unsafe = [dict(r["answers"][0],text="password=CANARY "+r["answers"][0]["text"])]
            for changes in [dict(outcome="provider-error"), dict(requests=0), dict(gets=0), dict(tool_calls=0),
                            dict(turns=2,requests=2),dict(turns=12,requests=12),dict(seconds=-1),
                            dict(answers=unsafe),dict(version=True)]:

                file.write_text(json.dumps(dict(r, **changes)))
                with self.assertRaises(EvidenceError):
                    study.read(file,job)
            file.write_text(json.dumps(dict(r,events=[])))
            with self.assertRaises(EvidenceError):
                study.read(file,job)

    def test_unicode(self):
        large = Reply(text="𐐷𐐷𐐷 " * 3000, stop="end")
        record, _ = self.run_fake("native", [large, large])
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"trial.json"
            p.write_text(json.dumps(record))
            job=dict(model="oss",arm="native",site="ckan",case="unique")
            self.assertEqual(study.read(p,job),record)

    def test_nested_keys(self):
        model=study.LocalModel(Mock(),study.MODELS["oss"])
        entry=dict(id="a",function=dict(name="fetch",arguments='{"url":"/other","url":"/api"}'))
        doc=dict(model=model.name,choices=[dict(finish_reason="tool_calls",message=dict(tool_calls=[entry]))])
        _,result,_=model._reply(doc)
        self.assertIsNone(result[0].arguments)

    def test_timing(self):
        record,_=self.run_fake("native",[Reply(stop="length")])
        with self.assertRaises(EvidenceError):
            study.scores(dict(record,outcome="provider-error"))
        record,_=self.run_fake("native",[correct(),correct()])
        with self.assertRaises(EvidenceError):
            study.scores(dict(record,answers=record["answers"][:1],requests=1,turns=1))
        root=api.CK+"datastore_search?resource_id="+table("ckan","unique")+"&offset="
        batch=calls(*[("fetch",dict(url=root+str(i))) for i in (0,100,200)])
        record,_=self.run_fake("native",[correct(),batch,correct()])
        record["answers"][0]["events"]=1
        with self.assertRaises(EvidenceError):
            study.scores(record)

    def test_independence(self):
        rid=table("ckan","unique")
        path=api.CK+"datastore_search?resource_id="+rid+"&offset="
        steps=[calls(("fetch",dict(url=path+str(i)))) for i in (0,100,200)]
        for arm in ("native","guided"):
            r,m=self.run_fake(arm,steps+[correct()])
            start=repr(m.requests[0])
            self.assertNotIn(rid,start)
            self.assertNotIn("duplicate_amounts",start)
            self.assertEqual("package_show" in start,arm=="guided")
            self.assertTrue(r["score"]["passed"])
            self.assertTrue(r["score"]["paged"])
        r,m=self.run_fake("guided",[correct(),*steps,Reply(stop="other")])
        self.assertFalse(r["answers"][0]["delivered"])
        self.assertTrue(r["score"]["full"])
        self.assertFalse(r["score"]["passed"])
        self.assertFalse(r["finished"])
        r,m=self.run_fake("native",[calls(("fetch",dict(url="https://example.invalid/"))),correct(),correct()])
        self.assertEqual(r["gets"],0)
        self.assertTrue(r["score"]["counts"])
        self.assertFalse(r["score"]["passed"])

    def test_report(self):
        from tools import discovery_results as report
        sample, _ = self.run_fake("native", [correct(), correct()])
        sample["answers"][0]["text"] = "CANARY"
        rows=[report.safe(job, sample) for m in study.MODELS for job in study.schedule(m)]
        html = report.report(rows)
        linked = [dict(row, arm="continuation") for row in rows if row["arm"] == "guided"]
        serial = [dict(row, arm="serial-guided") for row in linked if row["model"] == "qwen"]
        self.assertEqual(report.scheduling(rows, serial)["dkan"]["serial"]["n"], 6)
        self.assertNotIn("CANARY", report.report(rows, linked, serial))
        with self.assertRaises(EvidenceError):
            report.scheduling(rows, serial[1:] + serial[1:2])
        linked[0].update(full=True)
        self.assertEqual(report.paired(rows, linked)["all"]["full"], dict(gained=1, lost=0))
        with self.assertRaises(EvidenceError):
            report.report(rows, linked[1:]+linked[1:2])
        with self.assertRaises(EvidenceError):
            report.report(rows[1:]+rows[1:2])
        self.assertNotIn("CANARY", report.report(rows, linked))
        self.assertNotIn("CANARY", html)
        stalled = dict(sample, reason="timeout", outcome="provider-error", finished=False,
                       score=dict(sample["score"], evidence=True))
        safe = report.safe(next(study.schedule("oss")), stalled)
        self.assertTrue(safe["timeout"] and safe["unfinished_evidence"])
        self.assertFalse(rows[0]["timeout"] or rows[0]["unfinished_evidence"])
        self.assertNotIn("<script", html)
        self.assertNotIn("answers", rows[0])
        self.assertEqual(report.totals(rows, arm="native")["stages"]["No table"],60)
        self.assertEqual(report.breakdown(rows)["model_portal"]["gemma-dkan"]["guided"]["n"],6)
        self.assertNotIn("CANARY",json.dumps(report.breakdown(rows)))
        with self.assertRaises(EvidenceError):
            report.report(rows[:-1])
        with self.assertRaises(EvidenceError):
            report.report(rows + [rows[-1]])
        with self.assertRaises(EvidenceError):
            report.safe(next(study.schedule("oss")),dict(sample,seconds=float('nan')))

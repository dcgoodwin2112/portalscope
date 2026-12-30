"""End-to-end terminal operations against disposable loopback fixtures."""
import contextlib
import io
import json
import os
from pathlib import Path
import secrets
import tempfile
import unittest

from opendata_agent_check import cli
from opendata_agent_check.workspace import studies
from opendata_agent_check.workspace.engine import Workspace, allowed_sites
from opendata_agent_check.workspace.api import Actions
from . import fixtures
from .support import Portal


class Terminal(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.root = self.folder/"store"
        self.portal = Portal(tls=False)
        self.addCleanup(self.portal.close)
        self.url = f"http://127.0.0.1:{self.portal.port}"
        self.portal.routes = fixtures.dkan_routes(self.url)
        self.flags = ["--workspace", str(self.root), "--local", self.url]
        self.executed = set()

    def tearDown(self):
        required = self.scenarios.get(self._testMethodName.removeprefix("test_"), {})
        self.assertFalse(set(required.values()) - self.executed)

    def call(self, *args, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = cli.main(["workspace", *map(str, args), *self.flags])
        self.assertEqual(status, code, out.getvalue()[:500])
        lines = list(map(json.loads, out.getvalue().splitlines()))
        self.assertTrue(all(x["event"] == "progress" for x in lines[:-1]))
        self.assertIn(lines[-1]["event"], ("result", "error"))
        self.assertTrue(all(x["protocol"] == "portalscope/workspace/1" for x in lines))
        if code == 0:
            self.executed.add(lines[-1]["operation"])
        self.progress = lines[:-1]
        return lines[-1].get("data", lines[-1])

    def plan(self, *steps):
        file = self.folder/"study.json"
        file.write_text(json.dumps(studies.recipe(*steps)))
        return file

    def test_performance(self):
        import time
        from copy import deepcopy
        from unittest.mock import patch
        docs = deepcopy(fixtures.DATASETS[:1])
        resource = docs[0]["resources"][0]
        resource["media"] = "application/pdf"
        self.portal.routes = fixtures.ckan_routes(self.url, docs)
        target = docs[0]["name"] + ":" + resource["id"]
        first = self.call("scan", self.url, "--dataset", target, "--budget", 120, "--interval", 0)["id"]
        source = self.call("questions", self.url, "--origin-run", first, "--use-selection", "--interval", 0)["id"]
        time.sleep(1.05)
        base = self.call("trials", source, "--first", 1, "--condition", "fetch-guided", "--interval", 0)["id"]
        name = self.call("save-evaluation", base, "Private evaluation")["id"]
        resource["media"] = "text/csv"
        self.portal.routes = fixtures.ckan_routes(self.url, docs)
        time.sleep(1.05)
        later = self.call("scan", self.url, "--baseline", first, "--reuse", "--budget", 120, "--interval", 0)["id"]
        time.sleep(1.05)
        plan = self.call("evaluate", name, "--dry-run")
        repeat = self.call("evaluate", name, "--request-id", plan["request_id"], "--approve", plan["approval"])["id"]
        profile = self.call("save-profile", "Private Profile", "--format", "csv")["id"]
        calls = self.portal.count()
        args = ("performance", repeat, "--scan", later, "--profile", profile)
        data = self.call(*args, "--save")
        report = data.pop("report_id")
        self.assertEqual(data["fit"]["comparison"]["changes"], {"resolved":1})
        self.assertEqual(data["tested"], 1)
        self.assertTrue(data["complete"])
        coverage = dict(correct=1, completed=1, limited=0, other=0)
        self.assertEqual(data["methods"], [dict(method="Guided", matched=1, planned=1, before=1, after=1,
                                                gained=0, lost=0, baseline=coverage, repeat=coverage)])
        self.assertEqual(data["fit"]["resources"][0]["questions"][0]["methods"][0]["matched"], 1)
        self.assertTrue(data["fit"]["resources"][0]["questions"][0]["sentence"])
        html = self.call("saved-report", report, "--format", "html")["content"]
        self.assertIn("Conflict to match 1", html)
        self.assertIn("Baseline 1", html)
        for text in (first, later, base, repeat, profile, "Private", "127.0.0.1", resource["id"], "Readings"):
            self.assertNotIn(text, html)
        self.call("performance", repeat, "--scan", first, "--profile", profile, code=2)
        with contextlib.closing(Workspace(self.root)) as w:
            api = Actions(w)
            original = deepcopy(w.lookup(later)["selection"])
            self.assertEqual(api.actions["performance"](repeat, later, profile), data)
            self.assertEqual(w.lookup(later)["selection"], original)
            with patch.dict(w.docs[repeat]["run"], allow_private=False), self.assertRaises(ValueError):
                api.performance(repeat, later, profile)
            with patch.dict(w.docs[repeat]["tasks"]["trials"][0], outcome="limit"):
                limited = api.performance(repeat, later, profile)
                self.assertEqual(limited["unverified"], 0)
                self.assertEqual(limited["methods"][0]["repeat"],
                                 dict(correct=0, completed=0, limited=1, other=0))
                self.assertFalse(limited["complete"])
            self.assertEqual(w.reports[report]["sources"], [first, source, base, later, repeat])
            with self.assertRaises(ValueError):
                api.performance(repeat, later, profile, "false")
            for row, change in [(w.lookup(source)["settings"], dict(use_selection=False)),
                                (w.lookup(source)["settings"], dict(selectionDigest="changed")),
                                (w.lookup(repeat), dict(started=w.lookup(later)["started"]))]:
                with patch.dict(row, change), self.assertRaises(ValueError):
                    api.performance(repeat, later, profile, True)
            from opendata_agent_check.workspace import selection
            scan = w.lookup(later)
            for change in (dict(reuse=False), dict(baseline=base)):
                with patch.dict(scan["settings"], change), patch.dict(scan, selectionDigest=selection.signature(scan)):
                    with self.assertRaisesRegex(ValueError, "Select a rescan"):
                        api.performance(repeat, later, profile, True)
            self.assertEqual(len(w.reports), 1)
            for invalid in (([],later,profile),(repeat,{},profile),(repeat,later,[])):
                with self.assertRaises(ValueError):
                    api.performance(*invalid)
            with patch.dict(w.lookup(later), state="running"), self.assertRaises(ValueError):
                api.performance(repeat, later, profile)
            with patch.dict(w.docs[repeat]["tasks"]["questions"][0], fingerprint="changed"):
                stale = api.performance(repeat, later, profile)
                self.assertEqual(stale["unverified"], 1)
                self.assertEqual(stale["methods"][0]["matched"], 0)
                self.assertEqual(stale["methods"][0]["repeat"]["correct"], 0)
            with patch.dict(w.docs[repeat]["tasks"], trials=[]):
                partial = api.performance(repeat, later, profile, True)
                self.assertFalse(partial["complete"])
                self.assertEqual(partial["methods"][0]["matched"], 0)
                self.assertIn("inconclusive", api.report(partial["report_id"])["markdown"])
        self.assertEqual(self.portal.count(), calls)
    def test_profiles(self):
        flags = ["--format","csv","--access","api","--max-age",0,"--max-interval",7,
                 "--subject","UnlistedLabel","--area","Eastern","--grain","Building","--current"]
        profile = self.call("save-profile","Private Example",*flags)
        key = profile["id"]
        self.assertEqual(self.call("profiles")["profiles"],[profile])
        self.assertEqual(profile["requirements"]["age"],0)
        self.assertNotIn("Private Example",str(self.call("list")))
        self.call("save-profile","private example",*flags,code=2)
        self.call("delete-profile", key, "--confirm", "wrong", code=2)
        for platform in ("ckan","dkan"):
            self.portal.routes = getattr(fixtures,platform+"_routes")(self.url)
            handle = fixtures.DATASETS[0]["name" if platform=="ckan" else "id"]
            rid = self.call("scan",self.url,"--dataset",handle,"--interval",0)["id"]
            calls = self.portal.count()
            args = ["suitability",rid,"--dataset",handle,"--save"]
            expected = self.call(*args,*flags)
            actual = self.call(*args,"--profile",key)
            reports = [x.pop("report_id") for x in (expected,actual)]
            self.assertEqual(expected,actual)
            self.call(*args,"--profile",key,"--max-age",0,code=2)
            self.call(*args,"--profile",key,"--subject","",code=2)
            with contextlib.closing(Workspace(self.root)) as w:
                api = Actions(w)
                self.assertEqual(actual,api.suitability(rid,profile=key,dataset=handle))
                with self.assertRaises(ValueError):
                    api.suitability(rid,{},profile=key)
                for body in (api.index(),api.read(rid),api.report(reports[1])):
                    for text in (key,"Private Example","UnlistedLabel"):
                        self.assertNotIn(text,str(body))
                self.assertEqual(api.report(reports[0])["markdown"],api.report(reports[1])["markdown"])
                self.assertIn("Subject · Private label omitted",api.report(reports[1])["markdown"])
                self.assertEqual(api.report(reports[0])["html"],api.report(reports[1])["html"])
            self.assertEqual(self.portal.count(),calls)
        self.call("delete-profile",key,"--confirm",key)
        self.assertEqual(self.call("profiles")["profiles"],[])
        self.call(*args,"--profile",key,code=2)
        self.assertIn("Dataset suitability",self.call("saved-report",reports[1])["content"])

    def test_annual_summary(self):
        for platform in ("dkan", "ckan"):
            self.portal.routes = getattr(fixtures, platform+"_routes")(self.url)
            handle = fixtures.DATASETS[0]["id" if platform == "dkan" else "name"]
            rid = self.call("scan", self.url, "--dataset", handle, "--interval", 0, "--budget", 100)["id"]
            count = self.portal.count()
            command = ("summary-plan", rid)
            self.assertEqual(self.call("capabilities")["annualSummary"], "annual-count/1")
            template = self.call(*command, "--dataset", handle)
            self.call(*command, code=2)
            self.call(*command, "--dataset", "missing", code=2)
            file = self.folder/"annual.json"
            template.update(source="Public counts", confirmedOn=template["observed"], measure="Repairs", unit="Events", revision=template["observed"])
            for row in template["rows"]:
                row.update(count=row["month"]-1, revision=template["observed"])
            file.write_text(json.dumps(template))
            self.assertEqual(self.call(*command, file)["status"], "hold")
            template["confirmations"] = dict.fromkeys(template["confirmations"], True)
            file.write_text(json.dumps(template))
            with contextlib.closing(Workspace(self.root)) as w:
                expected = Actions(w).actions["summaryPlan"](id=rid, file=file.read_text())
            self.assertEqual(expected["proposal"]["row"]["total"], 66)
            self.assertEqual(expected["platform"], platform)
            self.assertEqual(self.call(*command, file), expected)
            out = self.folder/(platform+"-annual.json")
            self.call(*command, file, "--out", out)
            self.assertEqual(json.loads(out.read_text()), expected)
            self.assertEqual(self.call("capabilities")["annualObservations"], "annual-observations/1")
            self.assertEqual(self.call("capabilities")["publisherDiagnosis"], "publisher-diagnosis/1")
            self.call(*command, "--dataset",handle,"--compact",code=2)
            template["observations"] = dict(question="Q1", model="ModelA", method="Search",
                                             protocol="PlanA", create="blank")
            file.write_text(json.dumps(template))
            checked = self.call(*command, file)
            self.assertEqual(checked["proposal"], expected["proposal"])
            self.assertEqual(checked["diagnostic"]["missing"], 9)
            from opendata_agent_check.workspace.owner import listen
            for attached in (False, True):
                with contextlib.ExitStack() as stack:
                    if attached:
                        w = stack.enter_context(contextlib.closing(Workspace(self.root)))
                        stack.enter_context(listen(Actions(w)))
                        stack.callback(setattr, self, "flags", self.flags)
                        self.flags = ["--workspace", str(self.root)]
                    private = self.folder/f"{platform}-{attached}.json"
                    stderr = stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
                    args = ("--attach", "--jsonl") if attached else ()
                    receipt = self.call(*command, file, "--out", private, *args)
                    self.assertEqual(receipt, dict(written=True))
                    self.assertEqual(self.progress, [])
                    self.assertNotIn("ModelA", stderr.getvalue())
                    self.assertEqual(json.loads(private.read_text()), checked)
                    compact=self.call(*command,file,"--compact",*args)["diagnosis"]
                    self.assertEqual(compact["action"],"hold")
                    self.assertNotIn("ModelA",json.dumps(compact))
                    self.assertNotIn("reference",compact)
                    brief=self.folder/f"{platform}-{attached}.html"
                    self.assertEqual(self.call(*command,file,"--brief","--out",brief,*args),{"written":True})
                    self.assertEqual(brief.read_text(),checked["diagnosis"]["html"])
            file.write_text(json.dumps(checked["evidence"]))
            with contextlib.closing(Workspace(self.root)) as w:
                self.assertEqual(Actions(w).actions["summaryPlan"](id=rid,file=file.read_text()),checked)
            self.assertEqual(self.call(*command,file), checked)
            self.call(*command, out, code=2)
            self.assertEqual(self.portal.count(), count)

    def test_search_check(self):
        rid = self.call("scan", self.url, "--dataset",fixtures.DATASETS[0]["id"],"--interval",0)["id"]
        original = self.portal.count()
        file = self.folder/"terms.json"
        file.write_text(json.dumps(dict(a="Rental repairs", b="Housing maintenance")))
        key = self.call("search-check","create",rid,file)["id"]
        command = "search-check","run",key,"--stage","baseline"
        preview = self.call(*command,"--dry-run")
        self.call(*command,"--approve","expired",code=2)
        self.assertEqual(self.portal.count(),original)
        self.assertNotIn("Rental",str(preview))
        self.assertEqual(self.call("search-check","list")["checks"][0]["id"],key)
        data = self.call("search-check","compare",key)
        self.assertEqual(data["outcome"],"pending")
        with contextlib.closing(Workspace(self.root)) as w:
            self.assertEqual(Actions(w).actions["searchCheck"](id=key),data)
        self.assertEqual(self.portal.count(),original)
        self.call("search-check","run",key,"--stage","changed","--dry-run",code=2)
        self.flags = ["--workspace",str(self.root)]
        self.assertIn("--local",self.call(*command,"--dry-run",code=2)["error"])
        self.assertEqual(self.portal.count(),original)

        self.flags.extend(["--local",self.url])
        from unittest.mock import patch
        # Keep these integration tests fast. The installed rehearsals check real spacing.
        with patch("opendata_agent_check.workspace.search_probe.probe_wait") as wait:
            wait.return_value=False
            answer=self.call(*command,"--request-id",preview["request_id"],"--approve",preview["approval"])
        self.assertEqual(answer["reason"],"none")
        self.assertEqual(self.portal.count(),original+9)
        self.assertEqual(answer["nextStage"],"changed")
        self.call(*command,"--request-id",preview["request_id"],"--approve",preview["approval"],code=2)
        self.assertEqual(self.portal.count(),original+9)
        self.call(*command,"--dry-run",code=2)
        self.assertNotIn('"field"',json.dumps(answer))
        self.assertEqual(answer["modelCalls"],0)
        self.assertEqual([p["order"] if "order" in p else "".join(t["slot"] for t in p["calls"][1:3])
                          for p in answer["stages"][0]["passes"]],["ab","ba"])
        self.assertNotIn("rental",json.dumps(answer).lower())
        self.assertIsNone(answer["metadataChanged"])
        comparison=self.call("search-check","compare",key)
        self.assertEqual({k:v for k,v in comparison.items() if k!="html"},answer)
        with contextlib.closing(Workspace(self.root)) as w:
            self.assertEqual(Actions(w).actions["searchCheck"](id=key),comparison)
        brief=self.folder/"search.html"
        self.call("search-check","compare",key,"--brief","--out",brief)
        self.assertEqual(brief.read_text(),comparison["html"])
        self.call("search-check","compare",key,"--brief","--out",brief,code=2)
        self.call("remove",rid,"--confirm",rid,code=2)
        self.call("search-check","remove",key,"--confirm",rid,code=2)
        secret=self.root/(".search-"+key+".json")
        snapshot=secret.read_bytes()
        secret.write_bytes(snapshot.replace(b"Rental",b"Random"))
        self.call("search-check","compare",key,code=2)
        self.assertEqual(self.call("search-check","list")["unavailable"],1)
        secret.write_bytes(snapshot)
        secret.chmod(0o644)
        self.call("search-check","compare",key,code=2)
        blocked = self.call("remove",rid,"--confirm",rid,code=2)
        self.assertIn("Cannot verify search links", blocked["error"])
        self.assertEqual(self.call("show",rid)["run"]["id"], rid)
        secret.chmod(0o600)
        self.call("search-check","remove",key,"--confirm",key)
        self.assertEqual(self.call("search-check","list")["checks"],[])
        self.assertEqual(self.call("remove",rid,"--confirm",rid)["id"],rid)
        self.assertEqual(self.portal.count(),original+9)

    def test_search_scan_removal(self):
        def scan(*datasets):
            args = ["scan", self.url, "--interval", 0, "--budget", 120]
            if not datasets:
                args.extend(["--sample", 1])
            for index in datasets:
                args.extend(["--dataset", fixtures.DATASETS[index]["id"]])
            return self.call(*args)["id"]

        source, multi, ordinary = scan(0), scan(0, 1), scan()
        terms = self.folder / "phrases.json"
        terms.write_text(json.dumps({"a": "Rental", "b": "Housing"}))
        key = self.call("search-check", "create", source, terms)["id"]
        check = self.root / (".search-" + key + ".json")
        check.chmod(0o644)
        for other in (multi, ordinary):
            self.assertEqual(self.call("remove", other, "--confirm", other)["id"], other)

        # On reopening a damaged scan the engine discards its selection.
        (self.root / source / "results.json").write_text("{}")
        self.assertEqual(self.call("show", source)["run"]["state"], "failed")
        blocked = self.call("remove", source, "--confirm", source, code=2)
        self.assertIn("Cannot verify search links", blocked["error"])
        check.chmod(0o600)
        linked = self.call("remove", source, "--confirm", source, code=2)
        self.assertIn("linked search checks", linked["error"])
        self.call("search-check", "remove", key, "--confirm", key)
        self.assertEqual(self.call("remove", source, "--confirm", source)["id"], source)

    def test_metadata_plan(self):
        for platform in ("dkan", "ckan"):
            self.portal.routes = getattr(fixtures, platform+"_routes")(self.url)
            item = fixtures.DATASETS[0]
            handle = item["id" if platform == "dkan" else "name"]
            scan = self.call("scan", self.url, "--dataset", handle, "--interval", 0, "--budget", 100)
            rid = scan["id"]
            count = self.portal.count()
            with contextlib.closing(Workspace(self.root)) as w:
                row = w.lookup(rid)
                evidence = dict(dataset=handle, description=item["description"], measure="Ozone",
                                query="Hourly ozone", outcome="miss", depth=8, confirmed=True,
                                observed=row["started"][:10])
                expected = Actions(w).actions["metadataPlan"](id=rid, evidence=evidence)
            self.assertEqual(expected["status"], "candidate")
            self.assertEqual(expected["platform"], platform)
            self.assertEqual(expected["proposal"]["target"],dict(scan=rid,platform=platform,
                             dataset=handle, field="notes" if platform=="ckan" else "description"))
            self.assertEqual(self.call("capabilities")["publisherDraft"],"publisher-draft/1")
            file = self.folder/"evidence.json"
            file.write_text(json.dumps(evidence))
            args = ("metadata-plan", rid, file)
            self.assertEqual(self.call(*args), expected)
            out = self.folder/(platform+".json")
            self.call(*args, "--out", out)
            self.call(*args, "--out", out, code=2)
            self.assertEqual(json.loads(out.read_text()), expected)
            self.assertNotIn("monitoring stations", out.read_text())
            pair = dict(evidence, query="Hourly trioxygen", depth=0, outcome="empty",
                        vocabulary=dict(alias="Trioxygen",query="Hourly ozone",observed=evidence["observed"],
                                        equivalent=True,outcome="found",depth=4))
            file.write_text(json.dumps(pair))
            with contextlib.closing(Workspace(self.root)) as w:
                expected = Actions(w).actions["metadataPlan"](id=rid,evidence=pair)
            self.assertEqual(self.call(*args),expected)
            self.assertEqual(expected["finding"],"possible_wording_gap")
            self.call(*args,"--brief",code=2)
            brief=self.folder/(platform+"-brief.html")
            self.call(*args,"--brief","--out",brief,"--compact",code=2)
            self.assertFalse(brief.exists())
            self.assertEqual(self.call(*args,"--brief","--out",brief),{"written":True})
            self.call(*args,"--brief","--out",brief,code=2)
            self.assertEqual(brief.read_text(),expected["diagnosis"]["html"])
            self.assertNotIn("Trioxygen",brief.read_text())
            small=self.call(*args,"--compact")
            self.assertEqual(set(small),{"diagnosis"})
            self.assertNotIn("html",small["diagnosis"])
            self.assertNotIn("reference",small["diagnosis"])
            self.assertNotIn("trialReview",expected)
            self.assertEqual(self.call("capabilities")["nativeObservations"],"native-observations/1")
            file.write_text(json.dumps(dict(pair,trials="blank")))
            observed = self.call(*args)
            blank = observed.pop("trialReview")
            self.assertEqual(observed,expected)
            record = blank["record"]
            record["stages"]["edited"]["target"]=["empty","supported"]
            with contextlib.closing(Workspace(self.root)) as w:
                response = Actions(w).actions["metadataPlan"](id=rid, evidence=dict(pair,trials=record))
            file.write_text(json.dumps(dict(pair,trials=json.dumps(record))))
            self.assertEqual(self.call(*args),response)
            private = self.folder/(platform+"-trials.json")
            self.assertEqual(self.call(*args,"--out",private,"--jsonl"), dict(written=True))
            self.assertFalse(self.progress)
            self.assertEqual(json.loads(private.read_text()), response)
            review = response["trialReview"]
            self.assertEqual(review["totals"]["edited"]["supported"],1)
            self.assertIn("Publisher-recorded",review["markdown"])
            for private in (rid,handle,record["reference"],"Trioxygen"):
                self.assertNotIn(private,review["markdown"])
            file.write_text(json.dumps(dict(pair,trials=record,vocabulary=dict(pair["vocabulary"],depth=3))))
            self.call(*args,code=2)
            file.write_text(json.dumps(dict(pair,trials=None)))
            self.call(*args,code=2)
            self.assertNotIn(item["description"],json.dumps(expected))
            pair["vocabulary"]["query"]="Daily ozone"
            file.write_text(json.dumps(pair))
            self.assertEqual(self.call(*args)["status"],"hold")
            self.assertIn("vocabulary-test/1",self.call("capabilities")["metadataReviews"])
            file.write_text('{"depth": 1, "depth": 2}')
            self.call(*args, code=2)
            self.assertEqual(self.portal.count(), count)

    def test_suitability(self):
        for platform in ("dkan", "ckan"):
            self.portal.routes = getattr(fixtures, platform+"_routes")(self.url)
            handle = fixtures.DATASETS[0]["id" if platform=="dkan" else "name"]
            scan = self.call("scan", self.url, "--dataset", handle, "--interval", 0, "--budget", 100)
            rid = scan["id"]
            count = self.portal.count()
            args = ("suitability", rid, "--dataset", handle)
            data = self.call(*args, "--format", "csv", "--access", "api")
            self.assertEqual(data["counts"]["supported"], 2)
            self.assertEqual(self.call(*args, "--format", "pdf")["counts"]["contradicted"], 2)
            self.assertEqual(self.call(*args, "--access", "both")["counts"]["unknown"], 1)
            review = self.call(*args, "--max-age", 30, "--max-interval", 7, "--subject", "PrivateLabel",
                               "--area", "PrivateArea", "--grain", "PrivateUnit", "--current", "--save")
            self.assertEqual(review["counts"]["unknown"], 2)
            self.assertEqual(self.portal.count(), count)
            with contextlib.closing(Workspace(self.root)) as w:
                api = Actions(w)
                self.assertEqual(data, api.actions["suitability"](rid, dict(format="csv",access="api"),handle))
                report = api.report(review["report_id"])["markdown"]
                self.assertIn("Dataset suitability", report)
                for text in (handle, "PrivateLabel", "PrivateArea", "PrivateUnit", "127.0.0.1", "Readings"):
                    self.assertNotIn(text, report)
                with self.assertRaises(ValueError):
                    api.suitability(rid,{"format":"csv"}, persist="false")
            self.call("suitability", rid, "--dataset", "absent", "--format", "csv", code=2)
            self.call(*args, code=2)

    def test_retest_suitability(self):
        import time
        from copy import deepcopy
        for platform in ("ckan","dkan"):
            docs = deepcopy(fixtures.DATASETS[:1])
            routes = getattr(fixtures,platform+"_routes")
            docs[0]["resources"][0]["media"] = "application/pdf"
            docs[0]["resources"][1]["media"] = "unrecognized"
            self.portal.routes = routes(self.url, docs)
            handle = docs[0]["name" if platform=="ckan" else "id"]
            target = ["--dataset",handle]
            if platform == "ckan":
                # Exercise ordinary package-ID replay without sampling the fixture's broken dataset.
                self.portal.routes["/api/3/action/package_list"] = fixtures.route(lambda q: fixtures._ckan_ok([handle]))
                target = ["--sample",1]
            first = self.call("scan", self.url, *target, "--interval", 0, "--budget", 100)["id"]
            # Server timestamps have second precision. A tie must fail closed.
            time.sleep(1.01)
            for resource in docs[0]["resources"]:
                resource["media"] = "text/csv"
            self.portal.routes = routes(self.url, docs)
            second = self.call("scan", self.url, "--baseline", first, "--reuse", "--interval", 0, "--budget", 100)["id"]
            calls = self.portal.count()
            data = self.call("suitability", second, "--baseline", first, "--format", "csv", "--save")
            self.assertEqual(self.call("optimize",second)["publisher"]["suitability"]["scan"], second)
            self.assertEqual(data["comparison"]["changes"], {"verified":1,"resolved":1})
            self.assertEqual(data["counts"]["supported"], 2)
            report = self.call("saved-report",data["report_id"],"--format","html")["content"]
            self.assertIn("Suitability comparison",report)
            self.assertIn("Conflict to match 1",report)
            self.assertNotIn(first,report)
            self.assertNotIn("Readings",report)
            self.call("suitability", first, "--baseline", second, "--format", "csv", "--save", code=2)
            with contextlib.closing(Workspace(self.root)) as w:
                snapshot = w.reports[data["report_id"]]
                self.assertEqual(snapshot["sources"], [first,second])
                self.assertFalse(any(x["sources"]==[second,first] for x in w.reports.values()))
            self.assertEqual(self.portal.count(), calls)

    def test_targets(self):
        from copy import deepcopy
        for platform in ("dkan","ckan"):
            def publish(datasets):
                self.portal.routes = getattr(fixtures, platform+"_routes")(self.url, datasets)
            docs = deepcopy(fixtures.DATASETS)
            docs[4]["resources"][0]["title"]="https://example.org/files/opaque?api_key=EXAMPLE"
            publish(docs)
            args = ["scan",self.url,"--interval",0,"--budget",120]
            handle = docs[4]["id" if platform=="dkan" else "name"]
            key = docs[4]["resources"][3]["id"]
            first = self.call(*args,"--sample",1)
            self.assertIn(handle, first["run"]["selection"]["handles"])
            self.assertFalse(first["run"]["selection"]["targeted"])
            targeted = [*args,"--dataset",handle+":"+key]
            preview = self.call(*targeted,"--dry-run")
            self.assertEqual(preview["steps"][0]["sample"],1)
            chosen = self.call(*targeted)
            rid = chosen["id"]
            receipt = chosen["run"]["selection"]
            self.assertTrue(receipt["targeted"])
            self.assertEqual(receipt["items"][0]["key"],docs[4]["id"])
            self.assertEqual(receipt["items"][0]["selected"],[key])
            self.assertEqual(chosen["run"]["view"]["datasets"][0]["distributions"],[key])
            self.assertNotIn(docs[4]["description"],str(receipt))
            with self.subTest(platform=platform, case="label"):
                self.assertNotIn("example.org/files",str(receipt))
            with self.subTest(platform=platform, case="repeat"):
                self.assertEqual(self.call("repeat",rid,"--dry-run")["changes"][0]["fields"],{})
            step = self.call("export",rid)["plan"]["steps"][0]
            self.assertEqual(step["datasets"],[handle+":"+key])
            self.assertNotIn("handles",str(step))
            questions = ["questions",self.url,"--origin-run",rid,"--use-selection","--interval",0]
            q = self.call(*questions)
            self.assertEqual({x["fields"]["table_id"] for x in q["run"]["view"]["questions"]},{key})
            self.assertEqual(q["run"]["view"]["coverage"],[dict(dataset=docs[4]["id"],resource=key,represented=True)])
            self.assertTrue(self.call("export",q["id"])["plan"]["steps"][0]["use_selection"])
            self.assertIn("Targeted",self.call("report",rid)["content"])
            self.call(*questions,"--sample-seed",2,code=2)
            self.call(*targeted,"--reuse","--baseline",rid,code=2)
            absent = self.call(*args,"--dataset","unknown",code=1)["run"]
            self.assertIn("catalogue window",absent["error"])
            self.assertFalse(any(x["purpose"]=="metadata" for x in absent["requests"]))
            self.call(*questions,"--sample-seed",2,"--dry-run",code=2)
            self.call(*args,"--dataset",handle,"--dataset",handle,code=2)
            combined = self.plan(dict(op="scan",datasets=[handle+":"+key],interval=0),
                                 dict(op="questions",originRun="@scan",use_selection=True,interval=0))
            planned = self.call("plan",combined,"--target",self.url)
            self.assertEqual(planned["steps"][1]["sample"],1)
            built = self.call("run",combined,"--target",self.url,"--approve",planned["approval"])
            self.assertEqual(built["run"]["view"]["coverage"],q["run"]["view"]["coverage"])
            self.call(*args,"--dataset",handle+":missing",code=1)
            self.call(*args,"--dataset","../x",code=2)
            self.call("questions",self.url,"--use-selection","--origin-run",first["id"],code=2)
            self.call("plan",self.plan(dict(op="scan",datasets=[])),"--target",self.url,code=2)
            reused = self.plan(dict(op="scan",baseline=rid,reuse=True,interval=0),
                               dict(op="questions",originRun="@scan",use_selection=True,interval=0))
            self.assertEqual(self.call("plan",reused,"--target",self.url)["steps"][1]["sample"],1)
            docs[4]["modified"]="2026-12-19"
            publish(docs)
            again = self.call("repeat",rid)
            meta = self.call("compare",rid,again["id"])["delta"]["metadata"]
            self.assertEqual((meta["changed"],meta["modified"]),(0,1))
            docs[4]["description"]="Now with more trains"
            publish(docs)
            self.call(*questions,code=1)
            updated = self.call(*args,"--baseline",rid,"--reuse")
            delta = self.call("compare",rid,updated["id"],"--compact")["delta"]
            self.assertEqual(delta["metadata"]["fields"]["description"],1)
            self.assertIn("Bounded metadata", self.call("report",updated["id"],"--baseline",rid)["content"])
            if platform=="ckan":
                docs[4]["id"]=fixtures._uuid(129)
                publish(docs)
                self.assertIn("identity",self.call("repeat",rid,code=1)["run"]["error"])
                self.call(*questions,code=1)
            publish(docs[:4])
            self.call("repeat",rid,code=1)
            path = self.root/(rid+".json")
            rec = json.loads(path.read_text())
            rec["selection"]["items"][0]["key"]="other"
            path.write_text(json.dumps(rec))
            self.assertEqual(self.call("show",rid)["run"]["state"],"failed")

    def test_sampling(self):
        for platform in ("dkan", "ckan"):
            self.portal.routes = getattr(fixtures, platform+"_routes")(self.url)
            args = ["questions", self.url, "--interval", 0]
            original = self.call(*args, "--dry-run")
            self.assertEqual(original, self.call(*args, "--sample-seed", 0, "--dry-run"))
            self.assertNotEqual(original["approval"], self.call(*args, "--sample-seed", 1, "--dry-run")["approval"])
            for invalid in (True, -1, 1000000, "1"):
                self.call("plan", self.plan(dict(op="questions", sample_seed=invalid)), "--target", self.url, code=2)
            result = self.call(*args, "--sample-seed", 1, "--per-template", 20)
            self.assertEqual(result["run"]["settings"]["sample_seed"], 1)
            self.assertEqual(self.call("export", result["id"])["plan"]["steps"][0]["sample_seed"], 1)
            trial = self.call("trials", result["id"], "--interval", 0, "--first", 1)
            for key in (result["id"], trial["id"]):
                self.assertEqual(json.loads((self.root/key/"questions.json").read_text())["seed"], "1")
            self.assertEqual(self.call("repeat", result["id"])["run"]["view"]["questions"],
                             result["run"]["view"]["questions"])
            path = self.root/(result["id"]+".json")
            saved = json.loads(path.read_text())
            del saved["settings"]["sample_seed"]
            path.write_text(json.dumps(saved))
            self.assertEqual(self.call("show", result["id"])["run"]["state"], "failed")

    def test_per_template(self):
        for platform in ("dkan", "ckan"):
            self.portal.routes = getattr(fixtures, platform+"_routes")(self.url)
            args = ["questions", self.url, "--interval", 0]
            before = len(self.portal.hits)
            original = self.call(*args, "--dry-run")
            self.assertEqual(original, self.call(*args, "--per-template", 5, "--dry-run"))
            for n in (0, 21, -1):
                self.call(*args, "--per-template", n, code=2)
            self.call("plan", self.plan(dict(op="questions", per_template=True)), "--target", self.url, code=2)
            extended = self.call(*args, "--per-template", 20, "--dry-run")
            self.assertNotEqual(extended["approval"], original["approval"])
            self.assertEqual(len(self.portal.hits), before)
            token = secrets.token_hex(16)
            result = self.call(*args, "--per-template", 1, "--request-id", token)
            self.assertEqual(result["run"]["settings"]["per_template"], 1)
            templates = [q["template"] for q in result["run"]["view"]["questions"]]
            self.assertTrue(templates)
            self.assertEqual(len(templates), len(set(templates)))
            self.call(*args, "--request-id", token, code=2)
            exported = self.call("export", result["id"])
            self.assertEqual(exported["plan"]["steps"][0]["per_template"], 1)
            repeated = self.call("repeat", result["id"])
            self.assertEqual(repeated["run"]["settings"]["per_template"], 1)
            w = Workspace(self.root, allowed_sites([self.url], 0))
            try:
                self.assertEqual(Actions(w).read(result["id"])["run"]["settings"]["per_template"], 1)
            finally:
                w.close()

    def test_study(self):
        for name in ("dkan", "ckan"):
            self.portal.routes = getattr(fixtures, name+"_routes")(self.url)
            plan = self.plan(dict(op="scan", interval=0), dict(op="questions", originRun="@scan", interval=0),
                             dict(op="trials", selected=2, interval=0))
            n = len(self.portal.hits)
            preview = self.call("plan", plan, "--target", self.url)
            self.assertEqual(preview["bounds"][0]["trials"], 4)
            self.assertEqual(self.call("run", plan, "--target", self.url, "--dry-run"), preview)
            self.assertEqual(preview["bounds"][0]["max_model_requests"], 0)
            self.call("run", plan, "--target", self.url, "--approve", "wrong", code=2)
            self.assertEqual(len(self.portal.hits), n)
            args = ["run", plan, "--target", self.url, "--approve", preview["approval"],
                    "--jsonl", "--request-id", secrets.token_hex(16)]
            r = self.call(*args)
            self.assertTrue(self.progress)
            self.assertEqual(len(r["run"]["view"]["tasks"]["trials"]), 4)
            count = len(self.portal.hits)
            self.assertEqual(self.call(*args)["steps"], r["steps"])
            self.assertEqual(len(self.portal.hits), count)
            file = self.folder/(name+".html")
            saved = self.call("report", r["id"], "--save", "--format", "html", "--out", file)
            self.assertFalse(file.stat().st_mode & 0o077)
            self.call("report", r["id"], "--out", file, code=2)
            w = Workspace(self.root, allowed_sites([self.url], 0))
            try:
                api = Actions(w)
                self.assertEqual(api.report(saved["report_id"])["html"], file.read_text())
                self.assertEqual(api.read(r["id"])["run"]["view"], r["run"]["view"])
                self.call("list", code=3)
                old = r["steps"][0]["id"]
                after = w.start(secrets.token_hex(16), url=self.url, interval=0, baseline=old, reuse=True)["id"]
                w.worker.join(10)
            finally:
                w.close()
            self.assertTrue(self.call("compare", old, after)["delta"]["paired"])
            self.assertEqual(self.call("show", after)["run"]["state"], "finished")

    def test_safety(self):
        self.call("scan", "http://127.0.0.1:1", code=2)
        for step in [dict(op="scan", consent=True), dict(op="remove"), dict(op="scan", budget=True),
                     dict(op="questions", url="CANARY")]:
            self.assertNotIn("CANARY", str(self.call("plan", self.plan(step), "--target", self.url, code=2)))
        self.assertFalse(self.portal.hits)
        source = self.call("questions", self.url, "--interval", 0)["id"]
        before = len(self.portal.hits)
        self.call("trials", source, "--model", "local", "--agent-model", "local", code=2)
        args = ["trials", source, "--model", "local", "--agent-model", "local"]
        approval = self.call(*args, "--dry-run")["approval"]
        self.call(*args, "--consent", approval, "--tokens", 50000, code=2)
        self.call("scan", self.url, "--out", self.root/".lock", code=2)
        self.assertEqual(len(self.portal.hits), before)
        r = self.call("trials", source, "--interval", 0)
        plan = self.folder/"export.json"
        self.call("export", r["id"], "--out", plan)
        self.assertNotIn(self.url, plan.read_text())
        self.assertEqual(self.call("plan", plan)["bounds"][0]["trials"], 2)
        self.assertEqual(len(self.call("list")["runs"]), 2)
        self.assertEqual(self.call("capabilities")["models"], ["scripted"])

    def test_direct(self):
        nonce = secrets.token_hex(16)
        args = ["scan", self.url, "--request-id", nonce, "--interval", 0]
        r = self.call(*args)
        self.assertEqual(self.call(*args)["id"], r["id"])
        self.call(*args, "--budget", 20, code=2)
        self.assertTrue(self.call("report", r["id"])["content"].startswith("#"))
        path = self.root/(r["id"]+".json")
        path.write_text(json.dumps(dict(json.loads(path.read_text()), state="running")))
        hits = len(self.portal.hits)
        self.assertEqual(self.call(*args, code=1)["state"], "interrupted")
        self.assertEqual(hits, len(self.portal.hits))
        finished = self.call("scan", self.url, "--interval", 0)["id"]
        child = self.call("scan", self.url, "--baseline", finished, "--interval", 0)["id"]
        path = self.root/(child+".json")
        path.write_text(json.dumps(dict(json.loads(path.read_text()), state="interrupted")))
        self.assertEqual(self.call("repeat", child, "--dry-run")["steps"][0]["baseline"], finished)
        destination = self.folder/"retry.md"
        self.call("report", "unknown", "--out", destination, code=2)
        self.assertFalse(destination.exists())
        self.assertTrue(self.call("report", finished, "--out", destination)["written"])


    def test_owner(self):
        from opendata_agent_check.workspace.owner import listen
        from unittest.mock import patch
        w = Workspace(self.root, allowed_sites([self.url], 0))
        self.flags = ["--workspace", str(self.root), "--attach"]
        try:
            with listen(Actions(w)):
                r = self.call("scan", self.url, "--interval", 0, "--detach")
                job = self.call("watch", r["id"], "--jsonl")
                self.assertEqual(job["state"], "finished")
                self.assertEqual(self.call("watch", r["id"], "--cursor", job["run"]["seq"])["state"], "finished")
                self.call("list", "--local", self.url, code=2)
                import threading
                def client_rejects(sock):
                    return -1 if threading.current_thread() == threading.main_thread() else os.getuid()
                with patch("opendata_agent_check.workspace.owner.peer", side_effect=client_rejects):
                    self.assertIn("Unexpected workspace owner", self.call("list", code=2)["error"])
                def server_rejects(sock):
                    return os.getuid() if threading.current_thread() == threading.main_thread() else -1
                with patch("opendata_agent_check.workspace.owner.peer", side_effect=server_rejects):
                    self.call("list", code=2)
                self.assertEqual(len(self.call("list")["runs"]), 1)
                self.assertEqual(self.call("repeat", r["id"], "--dry-run")["steps"][0]["baseline"], r["id"])
                self.assertTrue(self.call("report", r["id"])["content"])
                second = self.call("scan", self.url, "--interval", 1, "--detach")
                self.call("stop", second["id"])
                self.assertEqual(self.call("watch", second["id"], code=1)["state"], "stopped")
        finally:
            w.close()
        self.assertFalse((self.root/".control").exists())
        self.assertIn("No attachable", self.call("list", code=2)["error"])
        self.flags = ["--workspace", str(self.root)]
        self.assertEqual(self.call("stop", second["id"])["state"], "stopped")

    def test_live_procurement(self):
        from unittest.mock import patch
        from .test_payment_live import sample, reader
        self.flags.extend(["--agent-model",reader.MODELS["oss"],"--local",reader.ORIGINS["ckan"]+"=127.0.0.1"])
        args = ["procurement","--model","oss","--site","ckan","--ledger","birch","--catalogue","concise"]
        with patch.object(reader,"admit") as admit,patch.object(reader,"trial",side_effect=sample) as run:
            pv = self.call(*args,"--dry-run")
            self.assertEqual(pv["recipients"],[reader.MODELS["oss"]])
            self.assertEqual(pv["bounds"][0]["trials"],2)
            self.call(*args,"--timing","late","--consent",pv["approval"],code=2)
            admit.assert_not_called()
            run.assert_not_called()
            key = self.call(*args,"--consent",pv["approval"])["id"]
            self.assertEqual(self.call("show",key,"--compact")["run"]["recorded"],2)
            self.call("payments","--id","",code=2)
            data = self.call("payments","--id",key,"--matched","--model","oss")
            self.assertEqual(data["conditions"]["concise-late"]["exposed"],1)
            self.assertEqual(data["catalogues"]["concise"]["operations"]["offered"],2)
            self.assertEqual(data["conditions"]["concise"]["operations"]["selected"],1)
            self.assertEqual(data["conditions"]["concise"]["operations"]["offered"],1)
            self.assertEqual(self.call("show",key,"--compact")["run"]["operations"]["selected"],2)
            self.assertEqual(data["comparable"],1)
            before = self.call("repeat",key,"--dry-run")
            other = self.call("repeat",key,"--consent",before["approval"])["id"]
            delta = self.call("compare",key,other,"--compact")["delta"]
            self.assertEqual(delta,dict(count=2,gained=0,lost=0))
            report = self.call("report",other,"--baseline",key,"--save")
            self.assertIn("Concise + late note",report["content"])
            self.assertIn("1 offered · 1 selected",report["content"])
            self.assertEqual(run.call_count,4)
            self.assertEqual(admit.call_count,2)

    def test_payment_diagnostics(self):
        from unittest.mock import patch
        from .test_payment_diagnostics import reader, ROOT, DATASET, MISSING, run
        self.flags.extend(["--agent-model",reader.MODELS["oss"],"--local",reader.ORIGINS["ckan"]+"=127.0.0.1"])
        args = ["procurement","--model","oss","--site","ckan","--ledger","ash","--catalogue","titles","--timing","continue"]
        r,_ = run([[ROOT],[DATASET],MISSING])
        with patch.object(reader,"admit"),patch.object(reader,"trial",return_value=r):
            approval = self.call(*args,"--dry-run")["approval"]
            key = self.call(*args,"--consent",approval)["id"]
        result = self.call("payments","--id",key)
        self.assertEqual(result["diagnostics"]["failures"],{"missing-calls":1})
        self.assertEqual(self.call("show",key,"--compact")["run"]["diagnostics"],result["diagnostics"])
        self.assertIn("Tool finish without calls or text",self.call("report",key,"--save")["content"])

    def test_optimization(self):
        from unittest.mock import patch
        from .test_publisher import BASE, EARLY, PREFIX, TARGET, GOOD, reader, run
        key = self.call("scan",self.url,"--interval",0)["id"]
        advice = self.call("optimize",key)["publisher"]
        self.assertEqual(advice["kind"],"scan")
        self.assertNotIn(self.url,str(advice))
        self.assertIn("Publisher optimization",self.call("report",key)["content"])
        self.call("optimize",key,"--candidate","optimized",code=2)
        self.flags.extend(["--agent-model",reader.MODELS["oss"],"--local",reader.ORIGINS["ckan"]+"=127.0.0.1"])
        args = ["procurement","--model","oss","--site","ckan","--ledger","ash","--timing","combined","--catalogue","published"]
        old = run(PREFIX+[EARLY,[TARGET],GOOD],BASE)[0]
        new = run(PREFIX+[[TARGET],GOOD],"optimized-combined-late")[0]
        with patch.object(reader,"admit",return_value={}),patch.object(reader,"trial",side_effect=[old,new]):
            before = self.call(*args,"--consent",self.call(*args,"--dry-run")["approval"])["id"]
            plan = self.call("optimize",before)["publisher"]
            self.assertEqual(self.call("show",before)["run"]["publisher"],plan)
            self.assertEqual(self.call("show",before,"--compact")["run"]["publisher"]["candidates"],["specific","optimized","named"])
            path = self.folder/"candidate.json"
            self.call("optimize",before,"--candidate","optimized","--out",path)
            pv = self.call("plan",path)
            self.assertEqual(pv["steps"][0]["baseline"],before)
            key = self.call("run",path,"--approve",pv["approval"],"--consent",pv["approval"])["steps"][0]["id"]
        impact = self.call("compare",before,key,"--compact")["delta"]["publisher"]
        self.assertEqual((impact["direction"],impact["evidence"]["gained"]),("Higher",1))
        self.assertNotIn("edits",impact)
        self.assertEqual(self.call("compare",before,key)["delta"]["publisher"]["edits"],plan["proposals"][1]["edits"])
        measured = self.call("report",key,"--baseline",before)["content"]
        self.assertIn("Measured metadata changes",measured)
        self.assertIn("Ash procurement ledger including payments",measured)
        self.assertIn("Publisher optimization",self.call("report",key,"--baseline",before,"--save")["content"])
        self.assertIn("Specific titles",self.call("report",before,"--format","html")["content"])
        self.call("optimize",key,"--candidate","specific",code=2)
        exploratory = self.call("report",before,"--baseline",key)["content"]
        self.assertLess(exploratory.index("Exploratory overlap only"),exploratory.index("shared graded starts"))

    def test_placement(self):
        from unittest.mock import patch
        from .test_placement import reader,simulate
        self.flags.extend(["--agent-model",reader.MODELS["oss"],"--local",reader.ORIGINS["ckan"]+"=127.0.0.1"])
        base = ["procurement","--model","oss","--site","ckan","--timing","combined","--ledger"]
        for ledger,modes in (("2024",("inspections","descriptive")),("ash",("silent","beside"))):
            ids = []
            for mode in modes:
                args = [*base,ledger,"--catalogue",mode]
                pv = self.call(*args,"--dry-run")
                self.assertEqual(pv["bounds"][0]["protocol"],"payment-discovery/9")
                r,_ = simulate(mode)
                with patch.object(reader,"admit",return_value={}) as admit,patch.object(reader,"trial",return_value=r):
                    key = self.call(*args,"--consent",pv["approval"])["id"]
                    self.assertEqual(admit.call_args.args[-1],mode)
                ids.append(key)
                data = self.call("payments","--id",key)
                self.assertEqual(data["readiness"]["evidence"],1)
                if mode=="beside":
                    self.assertEqual(data["placement"]["operation"],1)
            before,after = ids
            change = self.call("compare",before,after,"--compact")["delta"]["readiness"]
            self.assertEqual(change["starts"],1)
            report = self.call("report",after,"--baseline",before,"--save")["content"]
            self.assertIn("Facility inspection discovery" if ledger=="2024" else "1 the operation note",report)
            if ledger=="2024":
                self.assertNotIn("USD",report)
                self.assertEqual(data["pathLabels"]["other-menu"],"Other year link")
            else:
                self.assertIn("Documentation placement comparison",report)
                self.assertIn("Reference description · Reader placement",report)
                self.assertIn("late JSON reminders",report)

    def test_publisher(self):
        from unittest.mock import patch
        from .test_publisher import BASE, EDIT, EARLY, PREFIX, TARGET, GOOD, reader, run
        self.flags.extend(["--agent-model",reader.MODELS["oss"],"--local",reader.ORIGINS["ckan"]+"=127.0.0.1"])
        args = ["procurement","--model","oss","--site","ckan","--ledger","ash","--timing","combined","--catalogue"]
        first = self.call(*args,"published","--dry-run")
        self.call(*args,"bundle","--consent",first["approval"],code=2)
        old = run(PREFIX+[EARLY,[TARGET],GOOD],BASE)[0]
        new = run(PREFIX+[[TARGET],GOOD],EDIT)[0]
        with patch.object(reader,"admit",return_value={}) as admit,patch.object(reader,"trial",side_effect=[old,new]):
            before = self.call(*args,"published","--consent",first["approval"])["id"]
            plan = self.call(*args,"bundle","--dry-run")
            key = self.call(*args,"bundle","--consent",plan["approval"])["id"]
            self.assertEqual([x.args[-1] for x in admit.call_args_list],["published","bundle"])
        self.assertEqual(self.call("payments","--id",before)["readiness"]["assisted"],1)
        data = self.call("payments","--id",key)
        self.assertEqual(data["readiness"]["supported"],1)
        self.assertEqual(data["observations"][0]["route"],"direct")
        result = self.call("compare",before,key,"--compact")
        self.assertEqual(result["run"]["readiness"],data["readiness"])
        self.assertEqual(result["delta"]["readiness"]["evidence"]["gained"],1)
        report = self.call("report",key,"--baseline",before,"--save")["content"]
        self.assertIn("Independent evidence 0 → 1",report)
        self.assertIn("Verified native dataset metadata",report)

    def test_combined_payments(self):
        from unittest.mock import patch
        from .test_combined_payments import BOTH, BAD, EARLY, NEUTRAL, PREFIX, TARGET, GOOD, reader, run
        self.flags.extend(["--agent-model",reader.MODELS["oss"],"--local",reader.ORIGINS["ckan"]+"=127.0.0.1"])
        args = ["procurement","--model","oss","--site","ckan","--ledger","ash","--catalogue","titles",
                "--timing","continue","--timing","combined"]
        rows = {k:run(PREFIX+[EARLY,BAD,[TARGET],GOOD],k)[0] for k in (NEUTRAL,BOTH)}
        with patch.object(reader,"admit"),patch.object(reader,"trial",side_effect=lambda j,*a:rows[j["condition"]]):
            pv = self.call(*args,"--dry-run")
            self.assertEqual(pv["bounds"][0]["trials"],2)
            self.call(*args[:-2],"--consent",pv["approval"],code=2)
            key = self.call(*args,"--consent",pv["approval"])["id"]
        c = self.call("payments","--id",key)["recovery"]
        self.assertEqual(c["sequence"]["treatment"]["order"],{"stop-recovery":1})
        self.assertEqual(self.call("show",key,"--compact")["run"]["recovery"],c)
        report = self.call("report",key,"--save")["content"]
        self.assertIn("1 continuation then reminder",report)
        self.assertIn("Request 3 · Early answer · Continuation sent · Request 4 · Invalid tool name",report)
        self.assertEqual(self.call("repeat",key,"--dry-run")["steps"][0]["timings"],["continue","combined"])

    def test_tool_recovery(self):
        from unittest.mock import patch
        from .test_tool_recovery import ACTIVE, BAD, CONTROL, PREFIX, TARGET, GOOD, reader, run
        self.flags.extend(["--agent-model",reader.MODELS["oss"],"--local",reader.ORIGINS["ckan"]+"=127.0.0.1"])
        args = ["procurement","--model","oss","--site","ckan","--ledger","ash","--catalogue","titles",
                "--timing","late","--timing","recover"]
        rows = {k:run(PREFIX+[BAD,[TARGET],GOOD],k)[0] for k in (CONTROL,ACTIVE)}
        with patch.object(reader,"admit"),patch.object(reader,"trial",side_effect=lambda j,*a:rows[j["condition"]]):
            pv = self.call(*args,"--dry-run")
            self.assertEqual(pv["bounds"][0]["trials"],2)
            self.call(*args[:-2],"--consent",pv["approval"],code=2)
            key = self.call(*args,"--consent",pv["approval"])["id"]
        c = self.call("payments","--id",key)["recovery"]
        self.assertEqual((c["pairs"],c["sent"],c["after"]["supported"]),(1,1,1))
        self.assertEqual(self.call("show",key,"--compact")["run"]["recovery"],c)
        report = self.call("report",key,"--save")["content"]
        self.assertIn("1 became correct",report)
        self.assertIn("Request 3 · Invalid tool name · Reminder sent",report)
        self.assertEqual(self.call("repeat",key,"--dry-run")["steps"][0]["timings"],["late","recover"])

    def test_continuation(self):
        from unittest.mock import patch
        from .test_neutral_payments import run, ROOT, DATASET, TARGET, GOOD
        from .test_payment_live import reader
        self.flags.extend(["--agent-model",reader.MODELS["oss"],"--local",reader.ORIGINS["ckan"]+"=127.0.0.1"])
        args = ["procurement","--model","oss","--site","ckan","--ledger","ash","--catalogue","titles",
                "--timing","late","--timing","continue"]
        rows = {key:run([[ROOT],"NO ANSWER",[DATASET],[TARGET],GOOD],key)[0]
                for key in ("titles-late","titles-continue-late")}
        def trial(j,*args):
            return rows[j["condition"]]
        with patch.object(reader,"admit") as admit,patch.object(reader,"trial",side_effect=trial):
            pv = self.call(*args,"--dry-run")
            self.assertEqual(pv["bounds"][0]["trials"],2)
            self.call(*args[:-2],"--consent",pv["approval"],code=2)
            key = self.call(*args,"--consent",pv["approval"])["id"]
            self.assertTrue(admit.call_args.args[-1])
            c = self.call("payments","--id",key,"--matched")["continuation"]
            self.assertEqual((c["pairs"],c["neutral"]["sent"],c["evidence"]["gained"]),(1,1,1))
            self.assertIn("1 became correct",self.call("report",key,"--save")["content"])
            step = self.call("repeat",key,"--dry-run")["steps"][0]
            self.assertEqual(step["timings"],["late","continue"])
            self.assertEqual(step["ledgers"],["ash"])

    def test_search_followup(self):
        from unittest.mock import patch
        from opendata_agent_check.workspace.discovery import ORIGINS, study
        from .test_search_followup import run as simulate
        model = study.MODELS["oss"]
        self.flags.extend(["--agent-model", model])
        for origin in ORIGINS.values():
            self.flags.extend(["--local", origin+"=127.0.0.1"])
        args = ["discover", "--model", model, "--site", "ckan", "--site", "dkan",
                "--case", "unique", "--arm", "native", "--workers", 1]
        original = study.run
        def scripted(job, **kw):
            with patch.object(study, "run", original):
                return simulate(job, ["ss", "rp"], **kw)
        with patch.object(study, "run", side_effect=scripted):
            preview = self.call(*args, "--dry-run")
            key = self.call(*args, "--consent", preview["approval"])["id"]
        run = self.call("show", key)["run"]
        self.assertEqual(run["state"], "finished")
        counts = run["searchReview"]["counts"]
        for site in ("ckan", "dkan"):
            info = counts["followup"][site]
            self.assertEqual((info["requests"], info["tracked"], info["first"]), (1, 1, {"refused": 1}))
        self.assertEqual(self.call("show", key, "--compact")["run"]["searchReview"]["counts"], counts)
        report = self.call("report", key, "--format", "html")["content"]
        self.assertIn("Request 2 · Search calls 1, 2", report)
        self.assertIn("Call 4 · Requested rows by table ID", report)
        self.assertIn("supplied dataset ID", report)
        self.assertIn("shared one write", report)
        self.assertNotIn("CANARY", report+json.dumps(run))
        self.assertFalse(self.portal.hits)

    def test_search_delivery(self):
        from unittest.mock import patch
        from opendata_agent_check.workspace.discovery import ORIGINS, study
        from .test_search_delivery import exercise
        model = study.MODELS["oss"]
        self.flags.extend(["--agent-model", model])
        for origin in ORIGINS.values():
            self.flags.extend(["--local", origin+"=127.0.0.1"])
        args = ["discover", "--model", model, "--site", "ckan", "--site", "dkan",
                "--case", "unique", "--arm", "native", "--workers", 1]
        original = study.run
        def scripted(job, **kw):
            with patch.object(study, "run", original):
                return exercise(job, [[False, True], [True], [False]*4+[True, True]], **kw)
        with patch.object(study, "run", side_effect=scripted):
            preview = self.call(*args, "--dry-run")
            key = self.call(*args, "--consent", preview["approval"])["id"]
        run = self.call("show", key)["run"]
        self.assertEqual(run["state"], "finished")
        counts = run["searchReview"]["counts"]
        self.assertEqual(counts["delivery"]["notWritten"], 2)
        self.assertEqual(counts["delivery"]["written"], 4)
        self.assertEqual(counts["delivery"]["matchesWritten"], 2)
        self.assertEqual(self.call("show", key, "--compact")["run"]["searchReview"]["counts"], counts)
        report = self.call("report", key, "--format", "html")["content"]
        self.assertIn("Client wrote this result in model request 3", report)
        self.assertIn("Check the tool-call limit", report)
        self.assertIn("cannot confirm provider receipt or model use", report)
        self.assertNotIn("PROJECTED", report+json.dumps(run))
        self.assertFalse(self.portal.hits)

    def test_search_receipts(self):
        from unittest.mock import patch
        from opendata_agent_check.workspace.discovery import ORIGINS, study
        from .test_search_trace import exercise
        model = study.MODELS["oss"]
        self.flags.extend(["--agent-model", model])
        for origin in ORIGINS.values():
            self.flags.extend(["--local", origin+"=127.0.0.1"])
        args = ["discover", "--model", model, "--site", "ckan", "--site", "dkan",
                "--case", "unique", "--arm", "native", "--workers", 1]
        original = study.run
        def scripted(job, **kw):
            with patch.object(study, "run", original):
                return exercise(job, **kw)
        with patch.object(study, "run", side_effect=scripted):
            preview = self.call(*args, "--dry-run")
            key = self.call(*args, "--consent", preview["approval"])["id"]
        run = self.call("show", key)["run"]
        self.assertEqual(run["state"], "finished")
        counts = run["searchReview"]["counts"]
        self.assertEqual((counts["trialsWithDetail"], counts["not_sent"], counts["response"]), (2, 8, 2))
        self.assertEqual(self.call("show", key, "--compact")["run"]["searchReview"]["counts"], counts)
        report = self.call("report", key, "--format", "html")["content"]
        self.assertIn("Call 4", report)
        self.assertIn("unsupported search parameters", report)
        self.assertNotIn("CANARY", report+json.dumps(run))
        self.assertFalse(self.portal.hits)

    def test_evidence_journey(self):
        from opendata_agent_check.discovery.rehearsal import build
        for site, ids in build(self.root).items():
            review = self.call("show", ids["suite"])["run"]["evidenceReview"]
            self.assertEqual(review["contrasts"][1]["decision"], "loss")
            compact = self.call("show", ids["suite"], "--compact")["run"]["evidenceReview"]
            self.assertEqual(compact["contrasts"][1]["pairs"][0]["change"], -1)
            delta = self.call("compare", ids["control"], ids["extra"], "--compact")
            g = delta["run"]["evidenceReview"]["baseline"][0]
            self.assertEqual((g["site"],g["decision"]), (site, "cost"))
            limits = self.call("compare", ids["control"], ids["limits"], "--compact")
            self.assertEqual(limits["evidenceDecision"]["measured"], 0)
            self.assertEqual(limits["evidenceDecision"]["excluded"], 6)
            self.assertIn("seconds per call 120 → 60",limits["evidenceDecision"]["label"])
            self.assertEqual(limits["run"]["evidenceReview"]["baseline"][0]["pairs"][0]["differences"],
                             [dict(setting="callSeconds",before=120,after=60,label="seconds per call 120 → 60")])
            self.assertIn("Unadjusted", limits["delta"]["basis"])
            self.assertEqual(limits["run"]["platform"],site)
            self.assertEqual(limits["run"]["questionCount"],1)
            text = self.call("report", ids["extra"], "--baseline", ids["control"], "--format","html")["content"]
            self.assertIn(g["next"], text)
            self.assertIn("Matched evidence with baseline", text)
        self.assertFalse(self.portal.hits)

    def test_discovery(self):
        from opendata_agent_check.workspace.discovery import ORIGINS, study
        from .test_workspace_discovery import sample
        from unittest.mock import patch
        model = study.MODELS["qwen"]
        self.flags.extend(["--agent-model", model])
        for origin in ORIGINS.values():
            self.flags.extend(["--local", origin+"=127.0.0.1"])
        base = ["discover", "--model", model, "--site", "ckan", "--site", "dkan", "--timeout", 240, "--case", "all"]
        with patch.object(study,"run",side_effect=sample) as runner:
            for tokens in (4096,8192):
                for arm in ("guided","optimized"):
                    args = base+["--reply-tokens", tokens, "--arm", arm]
                    pv = self.call(*args, "--dry-run")
                    self.assertEqual(pv["bounds"][0]["trials"], 12)
                    self.assertEqual(pv["bounds"][0]["reply_tokens"], tokens)
                    self.assertEqual(pv["bounds"][0]["call_seconds"], 240)
                    self.assertEqual(pv["bounds"][0]["tokens_per_trial"], study.TRIAL_TOKENS)
            runner.assert_not_called()
            self.call(*args, "--consent", "unbound", code=2)
            r = self.call(*args, "--consent", pv["approval"])
            self.assertEqual(self.call("show", r["id"], "--compact")["run"]["recorded"], 12)
            self.assertEqual(runner.call_count, 12)
            self.assertEqual(r["run"]["settings"]["reply_tokens"],8192)
            one = self.call("repeat", r["id"], "--cell", 2, "--dry-run")
            self.assertEqual(one["bounds"][0]["trials"],1)
            self.assertIn("sites", one["changes"][0]["fields"])
            self.assertEqual(self.call("repeat",r["id"],"--cell",2,"--consent",one["approval"])["state"],"finished")
        self.assertFalse(self.portal.hits)


    def test_revisions(self):
        source = self.call("questions", self.url, "--interval", 0)
        first = source["run"]["view"]["questions"][0]
        base = ["build", source["id"], first["id"]]
        self.assertEqual(self.call(*base)["state"], "ready")
        args = base + ["--template", "row-count", "--wording", "How many transactions are there?"]
        preview = self.call(*args)
        self.assertNotIn("references", preview)
        from unittest.mock import patch
        path = self.folder/"private.json"
        meta = self.call(*args, "--private", "--out", path)
        self.assertNotIn("references", meta)
        self.assertEqual(json.loads(path.read_text())["references"], ["7"])
        with patch("opendata_agent_check.workspace.builder.Draft.reference", return_value="8"):
            self.call(*args, "--save", "--approve", preview["approval"], code=2)
        saved = self.call(*args, "--private", "--save", "--approve", preview["approval"])
        self.assertEqual(saved["references"], ["7"])
        self.assertEqual(self.call("show", saved["id"])["run"]["settings"]["parent"], source["id"])
        table = first["fields"]["table_id"]
        file = self.folder/"import.json"
        entry = dict(table=table, operation="row-count", question="How many items are present?")
        file.write_text(json.dumps(dict(format="portalscope/questions/1", questions=[entry, {"url": "CANARY"}])))
        before = len(self.portal.hits)
        args = ["import", saved["id"], file, "--row", 1]
        receipt = self.call(*args)
        self.assertNotIn("CANARY", str(receipt))
        self.assertNotIn("approval", receipt)
        self.assertEqual(before, len(self.portal.hits))
        receipt = self.call(*args, "--verify")
        before = len(self.portal.hits)
        self.call(*args, "--row", 2, "--save", "--approve", receipt["approval"], code=2)
        self.assertEqual(before, len(self.portal.hits))
        batch = self.call(*args, "--save", "--approve", receipt["approval"])
        self.assertEqual(len(batch["rows"]), 1)
        self.assertNotIn("references", batch)
        self.assertEqual(self.call(*args, "--verify", "--private")["references"], ["7"])
        answer = dict(table=table, question="Who manages the fund?", kind="text", answer="Lake County",
                      author="Finance team", source="Approved ledger", reviewed="2026-12-16")
        manual = dict(table=table, kind="manual", question="Why are these payments important?")
        file.write_text(json.dumps(dict(format="portalscope/grading/1", questions=[answer, manual])))
        args = ["grade", batch["id"], file]
        preview = self.call(*args)
        self.assertNotIn(answer["answer"], str(preview))
        orig = file.read_text()
        file.write_text(orig.replace("Lake County", "Other County"))
        self.call(*args, "--save", "--approve", preview["approval"], code=2)
        file.write_text(orig)
        graded = self.call(*args, "--save", "--approve", preview["approval"])
        self.assertEqual(len(graded["rows"]), 2)
        self.call("trials", graded["id"], "--select", graded["rows"][0]["question"]["id"],
                  "--trace", "--dry-run", code=2)
        self.assertNotIn(answer["answer"], str(self.call("show", graded["id"])))
        self.call(*args, "--private", code=2)
        self.assertNotIn(answer["answer"], str(graded))

    def test_private(self):
        from .test_workspace_claims import ClaimChecks
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace.owner import listen
        a, fake = ClaimChecks.mixed(self)
        fake.script[:] = [openai_reply(text) for n in (202, 200, 202)
                          for text in (f"ANSWER: {n}", "Later rows repeat values such as 323500")]
        first, repeat, current = [a.trial()["id"] for _ in range(3)]
        hits = len(a.portal.hits)
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            self.call("review", first, 2, code=2)
            self.call("claims", first, 2, code=2)
            self.assertIn("323500", self.call("review", first, 2, "--private")["reply"])
            proof = self.call("claims", first, 2, "--kind", "duplicate", "--value", 323500, "--private")
            self.assertFalse(proof["probe"]["supported"])
            a.api.actions["review"](first, 2, "accepted")
            before = a.api.read(first)["run"]["view"]
            self.call("review", first, 2, "--private", "--decision", "needs-work")
            after = self.call("show", first)["run"]["view"]
            self.assertEqual(after["reviews"], {"2": "accepted"})
            self.assertEqual(after["cliReviews"]["2"]["decision"], "needs-work")
            self.assertEqual(after["cliReviews"]["2"]["actor"], "cli")
            path = self.folder/"private.json"
            self.assertNotIn("323500", str(self.call("review", first, 2, "--private", "--out", path)))
            self.assertIn("323500", path.read_text())
            self.call("remove", first, "--confirm", first, code=2)
            self.assertEqual(after["tasks"], before["tasks"])
            comparison = self.call("compare-three", first, repeat, current)
            self.assertEqual(comparison["methods"][0]["correct"], [1, 0, 1])
            self.assertEqual(self.call("compare", first, current)["delta"], a.api.read(current, first)["delta"])
            result = self.call("report", first, "--save")
            self.assertEqual(result["content"], a.api.preview(first)["markdown"])
            self.assertIn("CLI assessments", result["content"])
            self.assertNotIn("323500", str([after, result, comparison]))
            self.call("configure", first, "First test")
            self.assertEqual(self.call("show", first)["run"]["configuration"], "First test")
            self.assertTrue(self.call("grant-case")["pages"])
            self.call("guidance", first, "--private", code=2)
            path = a.root/first/"requests.jsonl"
            path.write_bytes(path.read_bytes()+b" ")
            self.assertFalse(self.call("claims", first, 2, "--private")["available"])
        self.assertEqual(len(a.portal.hits), hits)
        self.assertEqual(len(fake.requests), 6)

    def test_publisher_library(self):
        from opendata_agent_check.workspace import compact, regression, reports
        from opendata_agent_check.workspace.owner import listen
        source = self.call("questions", self.url, "--interval", 0)["id"]
        before = self.call("trials", source, "--first", 2, "--interval", 0)["id"]
        private = "Private evaluation canary"
        eid = self.call("save-evaluation", before, private)["id"]
        plan = self.call("evaluate", eid, "--dry-run")
        key = self.call("evaluate", eid, "--request-id", plan["request_id"], "--approve", plan["approval"])["id"]
        hits = len(self.portal.hits)
        args = ("regression", key, "--min-coverage", 100, "--max-losses")
        strict, relaxed = [self.call(*args, n, "--save")["report_id"] for n in (0, 1)]
        path = self.root / (strict + ".json")
        raw = json.loads(path.read_bytes())
        report = self.call("saved-report", strict)
        w = Workspace(self.root)
        try:
            api = Actions(w)
            with listen(api):
                self.flags = ["--workspace", str(self.root), "--attach"]
                full = self.call("list")
                entries = self.call("list", "--kind", "report", "--compact")["reports"]
                self.assertEqual(entries, full["reports"])
                self.assertEqual(entries, api.index()["reports"])
                self.assertEqual(entries, self.call("evaluations", "--compact")["reports"])
                self.assertEqual(full["evaluations"][0]["name"], private)
                for label in (private, self.url):
                    self.assertNotIn(label, str(self.call("list", "--compact")) + str(report))
                questions, = self.call("list", "--kind", "questions", "--compact")["runs"]
                self.assertEqual(questions["id"], source)
                self.assertEqual(self.call("list", "--kind", "check")["runs"], [])
                self.assertEqual(len(self.call("list", "--kind", "agent")["runs"]), 2)
                checks = {r["id"]: r["check"] for r in entries}
                self.assertEqual(checks[strict], dict(evaluation=eid, baseline=before, repeat=key,
                    min_coverage=100, max_losses=0, decision="within-limits", runner="Scripted check",
                    platform="DKAN", retired=False))
                self.assertEqual(checks[relaxed], dict(checks[strict], max_losses=1))
                caps = self.call("capabilities")
                self.assertEqual(caps["specialists"], full["specialists"])
                self.assertIn("claims", caps["specialists"]["evidence"])
                for commands in caps["specialists"].values():
                    self.assertTrue(set(commands) <= set(caps["operations"]))
                self.call("retire-evaluation", eid, "--confirm", eid)
                self.assertFalse(self.call("evaluations")["reports"])
                api.remove(key)
                for r in self.call("list", "--kind", "report")["reports"]:
                    self.assertEqual(r["missingSources"], [key])
                    self.assertTrue(r["check"]["retired"])
                self.assertEqual(self.call("saved-report", strict), report)
        finally:
            w.close()
        self.assertEqual(json.loads(path.read_bytes()), raw)
        self.assertEqual(hits, len(self.portal.hits))
        for changes in ({"extra": private}, {"runner": private}, {"platform": private}, {"decision": []},
                        {"max_losses": True}, {"min_coverage": 101}, {"repeat": before}, {"repeat": source}, {"evaluation": private}, {}):
            record = dict(raw, check=dict(raw["check"], **changes))
            if not changes:
                del record["check"]
            entry = reports.list_entry(record)
            regression.describe(record, entry, {eid: before})
            self.assertNotIn("check", entry)
        fake = dict(entries[0], name=private, check=dict(checks[strict], name=private))
        self.assertNotIn(private, str(compact.result(dict(reports=[fake]))))
        bad = reports.list_entry(dict(raw, created=private, sources=[{}]))
        self.assertNotIn(private, str(bad))
        self.assertEqual(bad["sources"], [])

    def test_decision(self):
        from .test_workspace_agents import LiveAgents
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace.owner import listen
        from opendata_agent_check.workspace.engine import Problem
        from unittest.mock import patch
        import time
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        fake = a.provider()
        # Baseline 1/2. Pre-edit 2/2. Edited 1/2 with both attempts switched. Restored 1/2.
        fake.script[:] = [openai_reply("ANSWER: " + x) for x in ("7", "9", "7", "7", "9", "7", "7", "9")]
        baseline = a.trial(attempts=2)["id"]
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            eid = self.call("save-evaluation", baseline, "Private experiment")["id"]
            repeats = []
            for _ in range(3):
                time.sleep(1.02)  # Evidence timestamps have one-second precision.
                plan = self.call("evaluate", eid, "--dry-run")
                token = plan["approval"]
                repeats.append(self.call("evaluate", eid, "--request-id", plan["request_id"],
                                         "--approve", token, "--consent", token)["id"])
            pre, edited, post = repeats
            hits = len(a.portal.hits)
            limits = ["--min-coverage", 100, "--max-losses", 0]
            before = self.call("regression", edited, *limits, "--gate", code=1)
            args = ["decision", edited, "--change", "title", *limits]
            solo = self.call(*args)
            self.assertIn("Variation unassessed", solo["evidence"])
            self.assertEqual(solo["methods"][0]["evidence"], "unassessed")
            self.assertIsNone(solo["methods"][0]["contrast"]["gap"])
            one = self.call(*args, "--control", pre)
            self.assertEqual(one["methods"][0]["evidence"], "single")
            self.assertIn("Insufficient", one["evidence"])
            restored = self.call(*args, "--restored", post)
            self.assertEqual((restored["controls"], restored["restored"]), (1, 1))
            self.assertEqual(restored["methods"][0]["evidence"], "single")
            self.assertEqual(restored["caution"], "")
            full = [*args, "--control", pre, "--restored", post]
            result = self.call(*full, "--save")
            self.assertEqual(result["gate"], solo["gate"])
            self.assertEqual(dict(result["gate"], gate=True), before)
            self.assertEqual(result["verdict"], "Regression")
            counters = result["effort"]["rows"]
            self.assertEqual(len(counters), 4)
            self.assertTrue(all(type(r["seconds"]) is int for r in counters))
            self.assertEqual([r["model"] for r in counters], [2]*4)
            self.assertTrue(all(r["portal"] > 0 and r["mcp"] == 0 for r in counters))
            self.assertIn("lost answers", result["effort"]["advice"])
            lenient = self.call("decision", edited, "--change", "title", "--min-coverage", 100, "--max-losses", 1)
            self.assertEqual(lenient["gate"]["decision"], "within-limits")
            self.assertIn("lost answers", lenient["effort"]["advice"])
            self.assertEqual(result["methods"][0]["evidence"], "observed")
            self.assertEqual(result["methods"][0]["runs"][2]["net"], 0)
            self.assertEqual(result["methods"][0]["contrast"]["gap"], 0)
            self.assertEqual(self.call("regression", edited, *limits, "--gate", code=1), before)
            snap = result["report_id"]
            entry, = self.call("list", "--kind", "report")["reports"]
            self.assertEqual(entry["title"], "Decision report")
            self.assertEqual(entry["sources"], [baseline, *repeats])
            self.assertNotIn("check", entry)
            for fmt in ("markdown", "html"):
                text = self.call("saved-report", snap, "--format", fmt)["content"]
                for label in ("Regression check · Regression", "1 gained · 1 lost", "Loss limit exceeded",
                              "Maximum losses 0", "All selected runs", "Restored 1", "Dataset title",
                              "2 of 2 attempts matched", "Changed correctness at least once", "never cancel",
                              "Resource use by run", "Model 2", "Inspect lost answers"):
                    self.assertIn(label, text)
                for secret in (*repeats, baseline, eid, token, a.url, "Private experiment", "ANSWER:",
                               "local-test", before["fingerprint"][:16], result["fingerprint"][:16]):
                    self.assertNotIn(secret, text)
            web = a.api.actions["decision"]
            params = [edited, [pre], [post], "title", 100, 0]
            fingerprint = result["fingerprint"]
            self.assertEqual(web(*params)["fingerprint"], fingerprint)
            self.assertEqual(web(*params)["effort"], result["effort"])
            with patch.dict(a.api.w.lookup(pre), requests=[]):
                self.assertNotEqual(web(*params)["fingerprint"], fingerprint)
                with self.assertRaisesRegex(Problem, "Preview"):
                    web(*params, True, fingerprint)
            with self.assertRaisesRegex(Problem, "Preview"):
                web(*params, True)
            with self.assertRaises(Problem):
                a.api.decision(*params, "false")
            for i, v in ((1, []), (2, []), (3, "fields"), (4, 90), (5, 1)):
                modified = params.copy()
                modified[i] = v
                with self.assertRaisesRegex(Problem, "changed"):
                    web(*modified, True, fingerprint)
            with patch.dict(a.w.records, extra=dict(evaluationRun=eid, state="finished")):
                with self.assertRaisesRegex(Problem, "changed"):
                    web(*params, True, fingerprint)
            self.assertEqual(list(a.w.reports), [snap])
            self.assertEqual(web(*params, True, fingerprint)["gate"], result["gate"])
            for bad in (["--control", post], ["--restored", pre], ["--control", baseline],
                        ["--control", pre]*4, ["--min-coverage", 0], ["--change", "private"]):
                self.call(*args, *bad, code=2)
            tasks = a.w.docs[post]["tasks"]
            with patch.dict(tasks, trials=tasks["trials"][:1]):
                partial = web(*params)
                self.assertEqual(partial["gate"], result["gate"])
                self.assertEqual(partial["methods"][0]["common"], 1)
                self.assertEqual(partial["methods"][0]["evidence"], "incomplete")
            for coverage, losses in ((True, 0), (100.0, 0), (100, False), (100, 46)):
                with self.assertRaises(Problem):
                    web(*params[:4], coverage, losses)
            tasks = a.w.docs[edited]["tasks"]
            with patch.dict(tasks, trials=tasks["trials"][1:]):
                missing = self.call(*args, "--save")
                self.assertEqual(missing["gate"]["decision"], "insufficient")
                self.assertEqual(missing["methods"][0]["evidence"], "incomplete")
                pair, = missing["gate"]["methods"]
                self.assertEqual((pair["unmatched_correct"], pair["lost"]), (1, 0))
                for fmt in ("html", "markdown"):
                    text = self.call("saved-report", missing["report_id"], "--format", fmt)["content"]
                    self.assertIn("Previously correct without a match · 1", text)
                    for secret in (edited, baseline, eid, missing["fingerprint"][:16], missing["gate"]["fingerprint"][:16],
                                   a.w.lookup(edited)["digest"][:16], a.w.lookup(baseline)["digest"][:16]):
                        self.assertNotIn(secret, text)
            self.assertEqual(len(a.portal.hits), hits)
            self.assertEqual(len(fake.requests), 8)
            self.call("retire-evaluation", eid, "--confirm", eid)
            self.call(*full, code=2)
            self.assertIn("Decision report", self.call("saved-report", snap)["content"])

    def test_intervention(self):
        from .test_workspace_agents import LiveAgents
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace.owner import listen
        from opendata_agent_check.workspace.engine import Problem
        from unittest.mock import patch
        import time
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        fake = a.provider()
        # Baseline 1/2. Pre-edit 1/2 with both attempts switched. Edited 2/2. Restored 1/2.
        fake.script[:] = [openai_reply("ANSWER: " + x) for x in ("7", "9", "9", "7", "7", "7", "7", "9")]
        baseline = a.trial(attempts=2)["id"]
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            eid = self.call("save-evaluation", baseline, "Private experiment")["id"]
            repeats = []
            for _ in range(3):
                time.sleep(1.02)  # Evidence timestamps have one-second precision.
                plan = self.call("evaluate", eid, "--dry-run")
                token = plan["approval"]
                repeats.append(self.call("evaluate", eid, "--request-id", plan["request_id"],
                                         "--approve", token, "--consent", token)["id"])
            pre, edited, post = repeats
            hits = len(a.portal.hits)
            gate = ["regression", edited, "--min-coverage", 100, "--max-losses", 0, "--gate"]
            original = self.call(*gate)
            args = ["intervention", edited, "--change", "title", "--restored", post]
            one = self.call(*args)
            self.assertEqual(self.call("capabilities")["changes"]["title"], "Dataset title")
            self.assertIn("Restored +0", one["methods"][0]["contrast"]["summary"])
            self.assertIsNone(one["methods"][0]["contrast"]["larger"])
            with self.assertRaisesRegex(Problem, "Preview"):
                a.api.actions["intervention"](edited, [pre], [post], "title", True)
            result = self.call(*args, "--control", pre, "--save")
            self.assertEqual(result["roles"], ["Baseline", "Control 1", "Edited", "Restored 1"])
            self.assertEqual(result["repeats"], repeats)
            method, = result["methods"]
            self.assertEqual((method["common"], method["planned"]), (2, 2))
            self.assertEqual([r["net"] for r in method["runs"]], [None, 0, 1, 0])
            self.assertTrue(method["contrast"]["larger"])
            for fmt in ("html", "markdown"):
                report = self.call("saved-report", result["report_id"], "--format", fmt)["content"]
                for label in ("Restored 1", "Dataset title", "1 gained · 1 lost", "cannot verify", "Net +1"):
                    self.assertIn(label, report)
                for value in (*repeats, baseline, eid, token, a.url, "Private experiment", "ANSWER:"):
                    self.assertNotIn(value, report)
            self.assertEqual(original, self.call(*gate))
            self.assertEqual(self.call("variation", *repeats)["methods"][0]["common"], 2)
            for keys in ([pre, edited], [edited, pre]):
                view = a.api.intervention(post, keys, [], "fields")
                self.assertEqual(view["repeats"], repeats)
            self.assertEqual(view, a.api.intervention(post, [pre, edited], [], "fields"))
            self.assertNotEqual(view["fingerprint"], result["fingerprint"])
            with self.assertRaisesRegex(Problem, "changed"):
                a.api.intervention(edited, [pre], [post], "fields", True, result["fingerprint"])
            for controls, restored in (([post], []), ([], [pre]), ([edited], []), ([pre], [pre]), ([], []),
                                       ([baseline], []), ([pre, post, edited, baseline], [])):
                with self.assertRaises(Problem):
                    a.api.intervention(edited, controls, restored, "title", True)
            with self.assertRaises(Problem):
                a.api.intervention(edited, [pre], [], "private title", True)
            from datetime import datetime
            gap = (datetime.fromisoformat(a.w.lookup(edited)["started"]) -
                   datetime.fromisoformat(a.w.lookup(pre)["started"])).total_seconds()
            with patch.dict(a.w.lookup(pre), elapsed=int(gap)), self.assertRaises(Problem):
                a.api.intervention(edited, [pre], [], "title")
            with patch.dict(a.w.lookup(pre), elapsed=9999), self.assertRaises(Problem):
                a.api.intervention(edited, [pre], [], "title")
            tasks = a.w.docs[post]["tasks"]
            with patch.dict(tasks, trials=tasks["trials"][:1]):
                partial, = a.api.intervention(edited, [pre], [post], "title")["methods"]
                self.assertEqual(partial["common"], 1)
                self.assertIsNone(partial["contrast"]["larger"])
            self.assertEqual(list(a.w.reports), [result["report_id"]])
            self.assertEqual(len(a.portal.hits), hits)
            self.assertEqual(len(fake.requests), 8)
            self.call("retire-evaluation", eid, "--confirm", eid)
            self.call(*args, code=2)
            self.assertIn("Controlled comparison", self.call("saved-report", result["report_id"])["content"])

    def test_variation(self):
        from .test_workspace_agents import LiveAgents
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace.owner import listen
        from opendata_agent_check.workspace.engine import Problem
        from unittest.mock import patch
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        fake = a.provider()
        fake.script[:] = [openai_reply("ANSWER: " + x) for x in ("7", "9", "9", "7", "7", "7")]
        baseline = a.trial(attempts=2)["id"]
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            eid = self.call("save-evaluation", baseline, "Private evaluation")["id"]
            repeats = []
            for _ in range(2):
                plan = self.call("evaluate", eid, "--dry-run")
                token = plan["approval"]
                repeats.append(self.call("evaluate", eid, "--request-id", plan["request_id"],
                                         "--approve", token, "--consent", token)["id"])
            first, second = repeats
            hits = len(a.portal.hits)
            args = ["regression", first, "--min-coverage", 100, "--max-losses", 0, "--gate"]
            gate = self.call(*args, code=1)
            self.assertEqual(self.call("variation", first)["title"], "Repeat difference")
            view = self.call("variation", *repeats, "--save")
            self.assertEqual((view["selected"], view["finished"], view["baseline"], view["repeats"]),
                             (2, 2, baseline, repeats))
            self.assertEqual(view["title"], "Repeat variation")
            with self.assertRaisesRegex(Problem, "history or evidence changed"):
                a.api.variation([first], True, expected=view["fingerprint"])
            with self.assertRaises(Problem):
                a.api.variation([first], "yes")
            method, = view["methods"]
            self.assertEqual((method["coverage"], method["planned"], method["common"], method["switched"]),
                             ("complete", 2, 2, 2))
            self.assertEqual([(r["shared_correct"], r["gained"], r["lost"]) for r in method["runs"]],
                             [(1, None, None), (1, 1, 1), (2, 1, 0)])
            self.assertEqual(self.call(*args, code=1), gate)
            snap = view["report_id"]
            for fmt in ("markdown", "html"):
                text = self.call("saved-report", snap, "--format", fmt)["content"]
                self.assertIn("1 gained · 1 lost", text)
                self.assertIn("cannot verify", text)
                for secret in ("Private evaluation", baseline, eid, first, second, a.url, token, "ANSWER:"):
                    self.assertNotIn(secret, text)
            for keys in ([first, first], [baseline], [first, baseline], repeats * 3, []):
                self.call("variation", *keys, "--save", code=2)
            tasks = a.w.docs[second]["tasks"]
            with patch.dict(tasks, trials=tasks["trials"][:1]):
                partial, = a.api.variation(repeats)["methods"]
                self.assertEqual((partial["common"], partial["excluded"], partial["coverage"], partial["switched"]),
                                 (1, 1, "inconclusive", 1))
                self.assertEqual([r["missing"] for r in partial["runs"]], [0, 0, 1])
                self.assertEqual([r["shared_correct"] for r in partial["runs"]], [1, 0, 1])
            with patch.dict(tasks["questions"][0], fingerprint="changed"):
                empty, = a.api.variation(repeats)["methods"]
                self.assertEqual(empty["common"], 0)
                self.assertIsNone(empty["switched"])
                self.assertIsNone(empty["runs"][0]["shared_correct"])
            with patch.dict(tasks, trials=tasks["trials"]*2), self.assertRaises(Problem):
                a.api.variation(repeats, True)
            with patch.dict(tasks, tool_version="changed"), self.assertRaisesRegex(Problem, "Repeat 2"):
                a.api.variation(repeats, True)
            with patch.dict(a.w.lookup(second), state="running"), self.assertRaises(Problem):
                a.api.variation(repeats, True)
            with patch.dict(a.w.lookup(second), evaluationRun="0"*16), self.assertRaises(Problem):
                a.api.variation(repeats, True)
            with patch.dict(a.w.lookup(first), digest="changed"), self.assertRaises(Problem):
                a.api.variation(repeats, True)
            self.assertEqual(list(a.w.reports), [snap])
            self.assertEqual(len(a.portal.hits), hits)
            self.assertEqual(len(fake.requests), 6)
            self.call("retire-evaluation", eid, "--confirm", eid)
            self.call("variation", *repeats, code=2)
            self.assertIn("Repeat variation", self.call("saved-report", snap)["content"])

    def test_regression(self):
        from .test_workspace_agents import LiveAgents
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace.owner import listen
        from opendata_agent_check.workspace.engine import Problem
        from unittest.mock import patch
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        fake = a.provider()
        fake.script[:] = [openai_reply("ANSWER: " + x) for x in ("7", "9", "9", "7")]
        baseline = a.trial(attempts=2)["id"]
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            eid = self.call("save-evaluation", baseline, "Private check")["id"]
            plan = self.call("evaluate", eid, "--dry-run")
            token = plan["approval"]
            key = self.call("evaluate", eid, "--request-id", plan["request_id"],
                            "--approve", token, "--consent", token)["id"]
            hits = len(a.portal.hits)
            args = ["regression", key, "--min-coverage", 100, "--max-losses"]
            result = self.call(*args, 0, "--save")
            self.assertEqual(result["decision"], "regression")
            self.assertFalse(result["gate"])
            method, = result["methods"]
            self.assertEqual([method[k] for k in ("planned", "matched", "before", "after", "lost", "gained")],
                             [2, 2, 1, 1, 1, 1])
            self.assertTrue(method["exceeded"])
            snap = result["report_id"]
            report = self.call("saved-report", snap)["content"]
            self.assertIn("1 gained · 1 lost", report)
            self.assertIn("Maximum losses 0", report)
            self.assertIn(result["fingerprint"][:16], report)
            for private in ("Private check", a.url, a.q["id"], "ANSWER:", token):
                self.assertNotIn(private, report + str(result))
            relaxed = self.call(*args, 1, "--gate")
            self.assertEqual(relaxed["decision"], "within-limits")
            self.assertEqual(relaxed["methods"][0]["lost"], 1)
            self.assertNotEqual(result["fingerprint"], relaxed["fingerprint"])
            path = self.folder / "failed.json"
            out = self.call(*args, 0, "--out", path, "--gate", "--save", code=1)
            self.assertEqual(report, self.call("saved-report", out["report_id"])["content"])
            self.assertEqual(out["decision"], "regression")
            self.assertTrue(json.loads(path.read_text())["gate"])
            self.call("regression", baseline, "--min-coverage", 100, "--max-losses", 0, code=2)
            for pct, losses in ((0, 0), (101, 0), (True, 0), (50, False), (50, 1.0), (50, -1), (50, 46)):
                with self.assertRaises(Problem):
                    a.api.regression(key, pct, losses)
            with self.assertRaises(Problem):
                a.api.regression(key, 100, 0, "false")
            with patch.dict(a.w.lookup(key), state="stopped"):
                self.call(*args, 0, code=2)
            with patch.dict(a.w.lookup(key), digest="changed"):
                self.call(*args, 0, code=2)
            with patch.dict(a.w.lookup(key)["settings"], attempts=3):
                self.assertEqual(self.call(*args, 0, "--gate", code=1)["decision"], "incompatible")
            tasks = a.w.docs[key]["tasks"]
            with patch.dict(tasks, prompt_version="other"):
                self.assertEqual(self.call(*args, 0)["decision"], "incompatible")
            with patch.dict(tasks, trials=tasks["trials"][1:]):
                self.assertEqual(self.call(*args, 0, "--gate", code=1)["decision"], "insufficient")
                partial = a.api.regression(key, 50, 0)
                self.assertEqual(partial["decision"], "within-limits")
                self.assertEqual(partial["methods"][0]["unmatched_correct"], 1)
                self.assertIn("excluded from losses", partial["reason"])
                self.assertIn("Missing graded completion", str(partial["methods"][0]["reasons"]))
                self.assertEqual(a.api.regression(key, 51, 0)["decision"], "insufficient")
            with patch.dict(tasks, trials=tasks["trials"][:1]):
                mixed = a.api.regression(key, 100, 0)
                self.assertEqual(mixed["decision"], "insufficient")
                self.assertIn("Loss limit exceeded by Direct", mixed["reason"])
            with patch.dict(tasks["questions"][0], fingerprint="changed"):
                missing = a.api.regression(key, 1, 0)
                self.assertEqual(missing["decision"], "insufficient")
                self.assertIn("fingerprint", str(missing["methods"][0]["reasons"]))
            with patch.dict(a.w.docs[baseline]["tasks"]["questions"][0], status="skipped"):
                failed = a.api.regression(key, 100, 0)
                self.assertIn("baseline alone", str(failed["methods"][0]["reasons"]))
                self.assertIn("unverified", str(failed["methods"][0]["reasons"]))
            with patch.dict(a.w.lookup(baseline)["view"]["questions"][0], grading={"mode": "manual"}):
                self.assertEqual(a.api.regression(key, 1, 0)["decision"], "incompatible")
                with patch.dict(tasks, trials=[dict(t, outcome="ungraded", reason="manual-review")
                                               for t in tasks["trials"]]):
                    manual = a.api.regression(key, 1, 0)
                self.assertEqual((manual["decision"], manual["manual"]), ("insufficient", 1))
                self.assertEqual(manual["methods"][0]["planned"], 0)
            with patch.dict(tasks["conditions"]["fetch"], available=False):
                absent = a.api.regression(key, 1, 0)
                self.assertEqual(absent["decision"], "insufficient")
                self.assertIn("Method unavailable", str(absent["methods"]))
            with patch.dict(tasks, tool_version="new"):
                self.assertEqual(a.api.regression(key, 1, 0)["decision"], "incompatible")
            self.assertEqual(len(fake.requests), 4)
            self.assertEqual(hits, len(a.portal.hits))
            self.call("retire-evaluation", eid, "--confirm", eid)
            self.call(*args, 0, code=2)
            self.assertEqual(self.call("saved-report", snap)["content"], report)

    def test_next_page(self):
        from copy import deepcopy
        from unittest.mock import patch
        from opendata_agent_check.workspace.journey import Journey, Probe
        from .mcp_fake import McpFake
        from .task_fixtures import TASK_DATASETS
        from .test_mcp_profiles import dkan_tools
        datasets = deepcopy(TASK_DATASETS[:1])
        rows = [dict(award_id=f"grant-{i}", amount_usd=i) for i in range(12)]
        datasets[0]["resources"][0]["table"] = dict(fields=list(rows[0]), rows=rows)
        self.portal.routes = fixtures.dkan_routes(self.url, datasets=datasets)
        self.portal.routes["/mcp"] = McpFake(tools=dkan_tools(datasets=datasets), session=True).route
        self.flags.extend(["--dkan-mcp", self.url])
        source = self.call("questions", self.url, "--interval", 0)
        questions = source["run"]["view"]["questions"]
        args = ["trials", source["id"], "--with-mcp", "--interval", 0]
        for op in ("minimum", "maximum"):
            args += ["--select", next(q["id"] for q in questions if q["template"] == op)]
        args.append("--page-guidance")
        calls = []
        complete = Probe.complete

        def capture(probe, system, messages, tools, max_tokens, **kwargs):
            calls.append(deepcopy((system, messages, tools, max_tokens)))
            return complete(probe, system, messages, tools, max_tokens, **kwargs)

        def run():
            plan = self.call(*args, "--dry-run")
            with patch.object(Probe, "complete", capture):
                return self.call(*args, "--approve", plan["approval"])["run"]

        plan = self.call(*args, "--dry-run")
        self.assertTrue(plan["steps"][0]["page_guidance"])
        self.assertEqual(plan["bounds"][0]["page_guidance"], "next-offset-v1")
        self.call(*args, "--trace", "--dry-run", code=2)
        self.call(*args[:-1], "--approve", plan["approval"], code=2)
        tracked = run()
        self.assertEqual(tracked["pagination"], dict(version="next-offset-v1", prepared=6, delivered=6, followed=0))
        self.assertEqual(tracked["pagination"], self.call("show", tracked["id"], "--compact")["run"]["pagination"])
        self.assertTrue(self.call("repeat", tracked["id"], "--dry-run")["steps"][0]["page_guidance"])
        report = self.call("report", tracked["id"])["content"]
        self.assertIn("Page hints · 6 prepared", report)
        self.assertNotIn("offset=10", report)
        on = calls.copy()
        calls.clear()
        args.pop()
        plain = run()
        self.assertNotIn("pagination", plain)
        for old, new in zip(plain["view"]["journeys"], tracked["view"]["journeys"], strict=True):
            self.assertEqual(old["calls"], [{k: v for k, v in c.items() if k not in ("nextOffset", "pageStatus")}
                                            for c in new["calls"]])
            if old["condition"] == "mcp":
                self.assertIs(old["calls"][0]["resourceMatch"], True)
        self.assertEqual(len(on), 12)
        for prior, after in zip(calls, on, strict=True):
            if after[1][-1]["role"] == "tool":
                first, data = after[1][-1]["text"].split("\n", 1)
                self.assertIn("offset=10", first)
                self.assertEqual(prior[1][-1]["text"].split("\n", 1)[1], data)
                self.assertNotIn("PortalScope pagination", prior[1][-1]["text"])
            else:
                self.assertEqual(after, prior)

        calls.clear()
        args.append("--retain-extrema")
        self.call(*args, "--approve", plan["approval"], code=2)
        keep = run()
        self.assertEqual(keep["pagination"], dict(tracked["pagination"], version="running-extreme-v1"))
        self.assertEqual(self.call("repeat", keep["id"], "--dry-run")["steps"][0]["page_guidance"], "retain")
        self.assertIn("Running extreme v1", self.call("report", keep["id"])["content"])
        for prior, after in zip(on, calls, strict=True):
            if after[1][-1]["role"] == "tool":
                first, data = after[1][-1]["text"].split("\n", 1)
                self.assertIn("running minimum or maximum", first)
                self.assertIn("offset=10", first)
                self.assertEqual(prior[1][-1]["text"].split("\n", 1)[1], data)
            else:
                self.assertEqual(after, prior)

    def test_fixed_pages(self):
        from copy import deepcopy
        from unittest.mock import patch
        from opendata_agent_check.workspace.journey import Probe
        from .task_fixtures import TASK_DATASETS
        datasets = deepcopy(TASK_DATASETS[:1])
        rows = [dict(award_id=f"private-{i}", amount_usd=i) for i in range(202)]
        datasets[0]["resources"][0]["table"] = dict(fields=list(rows[0]), rows=rows)
        self.portal.routes = fixtures.dkan_routes(self.url, datasets=datasets)
        source = self.call("questions", self.url, "--interval", 0)
        q = next(q for q in source["run"]["view"]["questions"] if q["template"] == "maximum")
        args = ["trials", source["id"], "--select", q["id"], "--interval", 0]
        self.call(*args, "--fixed-pages", "--condition", "fetch", "--dry-run", code=2)
        self.call(*args, "--fixed-pages", "--trace", "--dry-run", code=2)
        plan = self.call(*args, "--fixed-pages", "--dry-run")
        self.assertEqual(plan["bounds"][0]["max_tool_calls_per_trial"], 0)
        self.assertEqual(plan["bounds"][0]["fixed_pages"]["page_size"], 100)
        self.assertEqual(plan["steps"][0]["conditions"], ["alone"])
        self.call(*args, "--fixed-pages-retain", "--approve", plan["approval"], code=2)
        prompts = []
        original = Probe.complete

        def capture(probe, system, messages, tools, max_tokens, **kwargs):
            prompts.append(deepcopy((messages, tools)))
            probe._left = [dict(text="unused-reply\nANSWER: " + str([99, 198, 201][(len(prompts)-1)%3]))]
            return original(probe, system, messages, tools, max_tokens, **kwargs)

        for flag, version in [("fixed-pages", "fixed"), ("fixed-pages-retain", "fixed-retain")]:
            with patch.object(Probe, "complete", capture):
                r = self.call(*args, "--"+flag)["run"]
            row, = self.call("show", r["id"])["run"]["view"]["journeys"]
            self.assertEqual(row["calls"], [])
            self.assertEqual(row["fixedSizes"], [100, 200, 202])
            self.assertEqual(len(set(row["fixedDigests"])), 3)
            if flag == "fixed-pages":
                digests = row["fixedDigests"]
            else:
                self.assertEqual(digests, row["fixedDigests"])
            self.assertEqual(row["fixedPages"], [dict(rows=100, outcome="correct"), dict(rows=200, outcome="wrong"),
                                                  dict(rows=202, outcome="correct")])
            self.assertEqual(r["view"]["tasks"]["trials"][0]["outcome"], "correct")
            self.assertEqual(r["view"]["tasks"]["page_guidance"], flag+"-v1")
            self.assertEqual(self.call("repeat", r["id"], "--dry-run")["steps"][0]["page_guidance"], version)
            self.assertNotIn("pagination", r)
            report = self.call("report", r["id"])["content"]
            self.assertIn("Fixed pages", report)
            self.assertIn("200 rows · 0/1 correct", report)
            self.assertIn("Of 1 correct starts, 1 ended correct", report)
            self.assertNotIn(digests[-1], report)
            self.assertNotIn("Fetch only", report)
        def truncated(probe, *inputs, **kwargs):
            probe._left = [dict(text="ANSWER: 201", stop="length" if len(prompts) == 6 else "end")]
            prompts.append(None)
            return original(probe, *inputs, **kwargs)

        self.assertEqual(len(prompts), 6)
        with patch.object(Probe, "complete", truncated):
            extra = self.call(*args, "--fixed-pages")["run"]
        self.assertEqual([x["outcome"] for x in extra["view"]["journeys"][0]["fixedPages"]],
                         ["limit", "wrong", "correct"])
        for i, (messages, tools) in enumerate(prompts[:6]):
            self.assertEqual(tools, [])
            prompt, = messages
            text = prompt["text"]
            self.assertEqual(prompt["role"], "user")
            self.assertNotIn("unused-reply", text)
            self.assertNotIn("private-101", text)
            self.assertEqual("running minimum" in text, i >= 3)
            self.assertIn("97,98,99]", text)
            self.assertEqual("198,199]" in text, i%3 >= 1)
            self.assertEqual("[200,201]" in text, i%3 == 2)

    def test_count_guidance(self):
        from copy import deepcopy
        from unittest.mock import patch
        from opendata_agent_check.workspace.journey import Probe
        from .mcp_fake import McpFake
        from .test_mcp_profiles import dkan_tools
        self.portal.routes["/mcp"] = McpFake(tools=dkan_tools(), session=True).route
        self.flags.extend(["--dkan-mcp", self.url])
        source = self.call("questions", self.url, "--interval", 0)
        questions = source["run"]["view"]["questions"]
        q = next(q for q in questions if q["template"] == "row-count")
        args = ["trials", source["id"], "--select", q["id"], "--interval", 0]
        self.call(*args, "--count-guidance", "--dry-run", code=2)
        args.extend(["--condition", "mcp"])
        self.call(*args, "--count-guidance", "--trace", "--dry-run", code=2)
        self.call(*args, "--count-guidance", "--select",
                  next(item["id"] for item in questions if item["template"] != "row-count"), "--dry-run", code=2)
        captured = []
        original = Probe.complete

        def capture(probe, system, messages, tools, max_tokens, **kwargs):
            captured.append(deepcopy((system, messages, tools, max_tokens)))
            return original(probe, system, messages, tools, max_tokens, **kwargs)

        control = self.call(*args, "--dry-run")
        guided = self.call(*args, "--count-guidance", "--dry-run")
        self.assertEqual(guided["bounds"][0]["count_guidance"], "mcp-count-v1")
        self.call(*args, "--approve", guided["approval"], code=2)
        with patch.object(Probe, "complete", capture):
            runs = [self.call(*args, *extra, "--approve", plan["approval"])["run"] for extra, plan in
                    [([], control), (["--count-guidance"], guided), ([], control)]]
        self.assertEqual(len(captured), 6)
        self.assertEqual(captured[:2], captured[4:])
        for old, new in zip(captured[:2], captured[2:4], strict=True):
            self.assertEqual(old[:2], new[:2])
            self.assertEqual(old[3], new[3])
            for a, b in zip(old[2], new[2], strict=True):
                if a["name"] in ("query_rows", "sample_rows"):
                    self.assertIn("total" if a["name"] == "query_rows" else "sample", b["description"])
                    self.assertNotEqual(a["description"], b["description"])
                    self.assertEqual(dict(a, description=b["description"]), b)
                else:
                    self.assertEqual(a, b)
        self.assertEqual(runs[1]["view"]["tasks"]["count_guidance"], "mcp-count-v1")
        self.assertNotIn("count_guidance", runs[0]["view"]["tasks"])
        self.assertEqual(runs[0]["mcpVisibility"], runs[1]["mcpVisibility"])
        call, = runs[1]["view"]["journeys"][0]["calls"]
        self.assertEqual(call["queryShape"], dict(projection="all", size="many", offsetSet=True))
        rid = runs[1]["id"]
        self.assertTrue(self.call("repeat", rid, "--dry-run")["steps"][0]["count_guidance"])
        self.assertIn("MCP count guidance v1", self.call("report", rid)["content"])

        small = self.call(*args, "--minimal-count", "--dry-run")
        self.assertEqual(small["bounds"][0]["count_guidance"], "mcp-count-minimal-v1")
        self.call(*args, "--minimal-count", "--approve", guided["approval"], code=2)
        captured.clear()
        with patch.object(Probe, "complete", capture):
            minimal = self.call(*args, "--minimal-count", "--approve", small["approval"])["run"]
        tool = next(d for d in captured[0][2] if d["name"] == "query_rows")
        self.assertNotIn("columns", tool["schema"]["properties"])
        self.assertEqual(minimal["view"]["tasks"]["count_guidance"], "mcp-count-minimal-v1")
        self.assertEqual(self.call("repeat", minimal["id"], "--dry-run")["steps"][0]["count_guidance"], "minimal")
        self.assertIn("Minimal MCP count v1", self.call("report", minimal["id"])["content"])

    def test_target_rows(self):
        from copy import deepcopy
        from unittest.mock import patch
        from opendata_agent_check.workspace.journey import Journey, Probe
        from .mcp_fake import McpFake
        from .task_fixtures import TASK_DATASETS
        from .test_mcp_profiles import dkan_tools
        datasets = deepcopy(TASK_DATASETS[:1])
        rows = [dict(award_id=f"grant-{i}", amount_usd=i) for i in range(12)]
        datasets[0]["resources"][0]["table"] = dict(fields=list(rows[0]), rows=rows)
        self.portal.routes = fixtures.dkan_routes(self.url, datasets=datasets)
        self.portal.routes["/mcp"] = McpFake(tools=dkan_tools(datasets=datasets), session=True).route
        self.flags.extend(["--dkan-mcp", self.url])
        source = self.call("questions", self.url, "--interval", 0)
        questions = source["run"]["view"]["questions"]
        args = ["trials", source["id"], "--with-mcp", "--interval", 0]
        for op in ("minimum", "maximum"):
            args += ["--select", next(q["id"] for q in questions if q["template"] == op)]
        calls = []
        complete = Probe.complete

        def capture(probe, system, messages, tools, max_tokens, **kwargs):
            calls.append(deepcopy((system, messages, tools, max_tokens)))
            return complete(probe, system, messages, tools, max_tokens, **kwargs)

        def run():
            plan = self.call(*args, "--dry-run")
            with patch.object(Probe, "complete", capture):
                return self.call(*args, "--approve", plan["approval"])["run"]

        tracked = run()
        visible = tracked["targetVisibility"]
        self.assertEqual(visible["counts"], dict(row=3, value=0, clipped=0, **{"not-seen": 3, "no-values": 0}, unknown=0))
        self.assertEqual(visible, self.call("show", tracked["id"], "--compact")["run"]["targetVisibility"])
        self.assertNotIn("grant-", str(visible))
        report = self.call("report", tracked["id"])["content"]
        self.assertIn("Row and value 3", report)
        self.assertIn("No match in preview 3", report)
        before = calls.copy()
        calls.clear()
        with patch.object(Journey, "track_table", lambda *_: None):
            plain = run()
        self.assertNotIn("targetVisibility", plain)
        self.assertEqual(len(before), 12)
        self.assertEqual(before, calls)

    def test_mcp_visibility(self):
        from .mcp_fake import McpFake
        from .test_mcp_profiles import dkan_tools
        self.portal.routes["/mcp"] = McpFake(tools=dkan_tools(), session=True).route
        self.flags.extend(["--dkan-mcp", self.url])
        source = self.call("questions", self.url, "--interval", 0)
        q = next(q for q in source["run"]["view"]["questions"] if q["template"] == "distinct-values")
        args = ["trials", source["id"], "--select", q["id"], "--condition", "mcp", "--interval", 0]
        plan = self.call(*args, "--dry-run")
        run = self.call(*args, "--approve", plan["approval"], "--compact")["run"]
        self.flags = self.flags[:-2]
        visible = self.call("show", run["id"])["run"]["mcpVisibility"]
        self.assertEqual(visible, run["mcpVisibility"])
        page, = visible["pages"]
        self.assertTrue(page["confirmed"])
        self.assertGreater(page["values_kept"], 0)
        self.assertEqual(page["rows_kept"], page["rows"])
        self.assertNotIn(q["fields"]["table_id"], str(visible))
        report = self.call("report", run["id"])["content"]
        self.assertIn("Measured row calls · 1", report)
        self.assertNotIn(q["fields"]["table_id"], report)

    def test_live_mcp(self):
        from .mcp_fake import McpFake
        from .test_mcp_profiles import dkan_tools
        fake = McpFake(tools=dkan_tools(), session=True)
        self.portal.routes["/mcp"] = fake.route
        source = self.call("questions", self.url, "--interval", 0)["id"]
        args = ["trials", source, "--first", 2, "--with-mcp", "--interval", 0, "--trace"]
        hits = len(self.portal.hits)
        self.call(*args, "--dry-run", code=2)
        self.flags.extend(["--dkan-mcp", self.url])
        profile, = self.call("capabilities")["mcp"]
        self.assertEqual(profile["profile"], "dkan_mcp_server")
        preview = self.call(*args, "--dry-run")
        bound, = preview["bounds"]
        self.assertEqual((bound["trials"], bound["mcp"]["calls"], bound["mcp"]["requests"]), (6, 16, 28))
        self.assertIn("query_rows", bound["mcp"]["operations"])
        self.call(*args, code=2)
        self.call(*args, "--attempts", 2, "--approve", preview["approval"], code=2)
        self.assertIn("without extra operations", self.call(*args, "--aggregates", "--dry-run", code=2)["error"])
        self.assertEqual(len(self.portal.hits), hits)
        result = self.call(*args, "--approve", preview["approval"], "--compact")
        self.assertEqual(result["run"]["methods"]["mcp"]["correct"], 2)
        self.assertEqual(result["run"]["mcp"]["mcp_calls"], 2)
        self.assertEqual([x[0] for x in fake.calls()], ["query_datastore"]*2)
        self.assertTrue(fake.deleted)
        key = result["id"]
        self.flags = self.flags[:-2]
        hits = len(self.portal.hits)
        row = self.call("show", key)["run"]
        self.assertEqual(row["state"], "finished")
        self.assertEqual(row["access"]["methods"][2]["delivery"]["sent"], 2)
        self.assertIn("query_rows", row["view"]["mcpTools"])
        self.assertEqual(row["view"]["tasks"]["used"]["mcp_calls"], 2)
        report = self.call("report", key)["content"]
        self.assertIn("MCP tool calls · 2 of 16", report)
        self.assertNotIn(self.url, report)
        self.assertNotIn(profile["binding"], report)
        self.call("repeat", key, "--dry-run", code=2)
        self.assertEqual(len(self.portal.hits), hits)

    def test_changed_outcomes(self):
        from unittest.mock import patch
        from opendata_agent_check.workspace.journey import Probe
        from .test_cli import run

        original = Probe.trial

        def scripted(probe, ask_id, condition, attempt):
            original(probe, ask_id, condition, attempt)
            # Exercise both directions with equal totals and the very same rows.
            if (condition == "fetch") == (attempt == 1):
                probe.answer = lambda total, rows: -123456
            else:
                probe.answer = Probe.answer.__get__(probe)

        for platform in ("dkan", "ckan"):
            self.portal.routes = getattr(fixtures, platform + "_routes")(self.url)
            source = self.call("questions", self.url, "--interval", 0)["id"]
            with patch.object(Probe, "trial", scripted):
                key = self.call("trials", source, "--first", 1, "--attempts", 2, "--interval", 0, "--trace")["id"]
            hits = len(self.portal.hits)
            access = self.call("show", key, "--compact")["run"]["access"]
            self.assertEqual(access, self.call("show", key)["run"]["access"])
            self.assertEqual([m["correct"] for m in access["methods"]], [1, 1])
            self.assertEqual([(x["question"], x["attempt"], x["movement"]) for x in access["changes"]],
                             [(1, 1, "gained"), (1, 2, "lost")])
            for item in access["changes"]:
                self.assertIs(item["alternative"]["guidance"], True)
                self.assertIs(item["direct"]["guidance"], False)
                for side in ("direct", "alternative"):
                    result, = item[side]["previews"]
                    self.assertGreater(result["rows_kept"], 0)
                    self.assertEqual(result["rows_kept"], result["rows"])
            args = ["access", str(self.root/key)]
            self.assertNotIn("Q1 · Attempt", run(args)[1])
            summary = json.loads(run(args + ["--trace", "--json"])[1])
            self.assertNotIn("changes", summary)
            self.assertEqual(summary["changed"], 2)
            args.append("--details")
            self.assertIn("Q1 · Attempt 2 · Guided lost vs Direct", run(args)[1])
            offline = json.loads(run(args + ["--trace", "--json"])[1])
            for left, right in zip(access["changes"], offline["changes"], strict=True):
                for k in ("method", "question", "attempt", "movement"):
                    self.assertEqual(left[k], right[k])
                for side in ("direct", "alternative"):
                    for k in ("delivery", "outcome"):
                        self.assertEqual(left[side][k], right[side][k])
            self.assertTrue(offline["changes"][0]["alternative"]["guidance"])
            self.assertNotIn("rows", offline["changes"][0]["direct"]["previews"][0])
            for fmt in ("markdown", "html"):
                text = self.call("report", key, "--format", fmt)["content"]
                self.assertIn("Changed outcomes vs Direct · 2", text)
                self.assertIn("preview sent on both methods 2", text)
                self.assertNotIn("Q1 · Attempt", text)
                self.assertNotIn(self.url, text)
            self.assertEqual(len(self.portal.hits), hits)

    def test_access_summary(self):
        source = self.call("questions", self.url, "--interval", 0)["id"]
        run = self.call("trials", source, "--first", 2, "--interval", 0, "--attempts", 2)["id"]
        hits = len(self.portal.hits)
        summary = self.call("show", run)["run"]["access"]
        self.assertEqual(self.call("show", run, "--compact")["run"]["access"], summary)
        self.assertTrue(summary["scripted"])
        self.assertEqual((summary["planned"], summary["matched"]), (4, 4))
        self.assertEqual([m["delivery"]["sent"] for m in summary["methods"]], [4, 4])
        self.assertNotIn(self.url, str(summary))
        report = self.call("report", run)["content"]
        self.assertIn("Access methods · 4 of 4", report)
        self.assertIn("Guided tool data · 4 sent", report)
        self.assertEqual(len(self.portal.hits), hits)

    def test_comparison_plan(self):
        import time
        from opendata_agent_check.workspace.engine import Problem
        source = self.call("questions", self.url, "--interval", 0)["id"]
        baseline = self.call("trials", source, "--first", 2, "--interval", 0)["id"]
        name = "Canary unpublished"
        eid = self.call("save-evaluation", baseline, name)["id"]
        cmd = ["evaluate", eid]
        limits = ["--min-coverage", 100, "--max-losses", 0]
        setup = ["plan-comparison", eid, "--change", "title", "--before", 1, "--restored", 1, *limits]

        def run(preview, *args, code=0):
            return self.call(*cmd, "--request-id", preview["request_id"], "--approve", preview["approval"],
                             *args, code=code)

        def preview(*args, code=0):
            return self.call(*cmd, "--dry-run", *args, code=code)

        earlier = run(preview())["id"]
        stale = preview()
        hits = len(self.portal.hits)
        saved = self.call(*setup)
        self.assertEqual(saved["prior"], 1)
        self.assertEqual(saved, self.call("evaluations", "--compact")["evaluations"][0]["comparison"])
        self.assertEqual([r["role"] for r in saved["slots"]], ["control", "edited", "restored"])
        self.call(*setup, code=2)
        run(stale, code=2)
        self.call("planned-decision", eid, code=2)
        self.call("remove", earlier, "--confirm", earlier, code=2)
        preview("--slot", 2, code=2)
        preview("--slot", 1, "--skip-earlier", code=2)
        self.assertIn("Extra repeat", preview()["warning"])
        self.assertIn("No planned decision", preview("--slot", 3, "--skip-earlier")["binding"]["warning"])
        first = preview("--slot", 1)
        second = preview("--slot", 1)
        edit = ["--slot", 2, "--skip-earlier"]
        planned = preview(*edit)
        self.assertEqual(planned["binding"]["skipped"], 1)
        from unittest.mock import patch
        from datetime import datetime, timezone
        at = datetime(2100, 1, 1, tzinfo=timezone.utc)
        with patch("opendata_agent_check.workspace.planning._interval", return_value=(at, at)):
            self.assertIn("No step was used", run(first, "--slot", 1, code=2)["error"])
        run(first, *edit, code=2)
        run(planned, code=2)
        self.assertEqual(len(self.portal.hits), hits)
        time.sleep(1.1)
        edited = run(planned, *edit)["id"]
        self.assertEqual(run(planned, *edit)["id"], edited)
        run(second, "--slot", 1, code=2)
        preview("--slot", 2, code=2)
        self.call("remove", edited, "--confirm", edited, code=2)
        initial = self.call("planned-decision", eid)
        self.assertTrue(initial["comparison"]["matches"])
        self.assertFalse(initial["comparison"]["complete"])
        self.assertIn("omitted", str(initial["comparison"]))
        self.assertIn("Comparison incomplete", initial["evidence"])
        self.assertIn("1 of 3 steps finished", initial["comparison"]["lines"][0])
        self.assertIn("new evaluation", initial["comparison"]["lines"][1])
        # A real launched control consumes its step even if interrupted.
        time.sleep(1.1)
        restored = run(preview("--slot", 3), "--slot", 3)["id"]
        with contextlib.closing(Workspace(self.root)) as w:
            w._publish(dict(w.lookup(restored), state="interrupted"))
        preview("--slot", 3, code=2)
        interrupted = self.call("planned-decision", eid)
        self.assertNotEqual(initial["fingerprint"], interrupted["fingerprint"])
        extra = run(preview())["id"]
        self.call("remove", extra, "--confirm", extra, code=2)
        checked = self.call("planned-decision", eid, "--save")
        self.assertEqual(checked["repeats"], [edited])
        self.assertEqual(checked["gate"], initial["gate"])
        self.assertIn("Extra repeats 1", str(checked["comparison"]))
        self.assertNotEqual(initial["fingerprint"], checked["fingerprint"])
        self.assertFalse(self.call("decision", extra, "--change", "title", *limits)["comparison"]["matches"])
        self.assertFalse(self.call("decision", edited, "--change", "title", "--min-coverage", 50,
                                   "--max-losses", 0)["comparison"]["matches"])
        for fmt in ["html", "markdown"]:
            text = self.call("saved-report", checked["report_id"], "--format", fmt)["content"]
            for phrase in ("Comparison incomplete", "Before edit (omitted)", "Restored (interrupted)", "Extra repeats 1"):
                self.assertIn(phrase, text)
            for canary in (name, self.url, eid, edited, extra, planned["binding"]["digest"], saved["created"]):
                self.assertNotIn(canary, text)
        with contextlib.closing(Workspace(self.root)) as w:
            api = Actions(w)
            action = api.actions["plannedDecision"]
            self.assertEqual(action(id=eid)["fingerprint"], checked["fingerprint"])
            with self.assertRaises(Problem):
                action(id=eid, persist=True, expected=initial["fingerprint"])
            with self.assertRaises(Problem):
                action(id=eid, persist=True)
            record = w.lookup(baseline)
            record["evaluation"]["comparison"]["options"]["max_losses"] = 45
            self.assertTrue(api.actions["index"]()["evaluations"][0]["comparisonUnavailable"])
            with self.assertRaises(Problem):
                action(id=eid)
        self.call("retire-evaluation", eid, "--confirm", eid)
        self.call("planned-decision", eid, code=2)
        self.call("saved-report", checked["report_id"])

    def test_partial_plan_reports(self):
        """Even two usable controls do not complete a three-control plan."""
        import time
        questions = self.call("questions", self.url, "--interval", 0)["id"]
        base = self.call("trials", questions, "--first", 2, "--interval", 0)["id"]
        eid = self.call("save-evaluation", base, "Pending restoration")["id"]
        limits = ("--min-coverage", 100, "--max-losses", 0)
        self.call("plan-comparison", eid, "--change", "title", "--before", 2, "--restored", 1, *limits)
        runs = []
        for slot in (1, 2, 3):
            args = ("evaluate", eid, "--slot", slot)
            preview = self.call(*args, "--dry-run")
            time.sleep(1.1)
            runs.append(self.call(*args, "--request-id", preview["request_id"], "--approve", preview["approval"])["id"])
        first, second, edit = runs
        decision = self.call("planned-decision", eid, "--save")
        comparison = self.call("intervention", edit, "--change", "title", "--control", first,
                               "--control", second, "--save")
        gate = self.call("regression", edit, *limits)
        self.assertFalse(gate.pop("gate"))  # CLI exit control is separate from the evidence.
        self.assertEqual(decision["gate"], gate)
        self.assertEqual({m["evidence"] for m in decision["methods"]}, {"incomplete"})
        for data in (comparison, decision):
            self.assertEqual(data["controls"], 2)
            self.assertTrue(data["comparison"]["matches"])
            self.assertFalse(data["comparison"]["complete"])
            for method in data["methods"]:
                self.assertIsNone(method["contrast"]["gap"])
                self.assertIsNone(method["contrast"]["larger"])
            for fmt in ("html", "markdown"):
                saved = self.call("saved-report", data["report_id"], "--format", fmt)["content"]
                self.assertIn("Comparison incomplete", saved)
                self.assertIn("Restored (pending)", saved)
                self.assertIn("3 of 4 steps finished", saved)
                self.assertIn("Review the unfinished steps", saved)
                if data is decision:
                    self.assertIn("Baseline vs edited only", saved)
                    self.assertLess(saved.index("Control evidence · All selected runs"),
                                    saved.index("No planned control range"))
                    self.assertIn("Within limits · All methods meet both limits.", saved)
                    self.assertNotIn("Regression check · Within limits", saved)
                self.assertNotIn("the observed control range.", saved)

    def test_rebaseline(self):
        import shutil
        from unittest.mock import patch
        from opendata_agent_check.workspace import evaluations
        source = self.call("questions", self.url, "--interval", 0)["id"]
        with patch.object(evaluations.record, "__version__", "0.12.0"):
            old = self.call("trials", source, "--first", 2, "--interval", 0, "--trace", "--attempts", 2)["id"]
            eid = self.call("save-evaluation", old, "Private prior series")["id"]
            self.call("plan-comparison", eid, "--change", "title", "--before", 1, "--restored", 0,
                      "--min-coverage", 90, "--max-losses", 1)
            repeat = self.call("evaluate", eid, "--dry-run", "--slot", 1)
            self.call("rebaseline", eid, "--purpose", "future", "--dry-run", code=2)

        args = ["rebaseline", eid, "--purpose", "future"]
        saved = (self.root / (old + ".json")).read_bytes()
        hits = len(self.portal.hits)
        self.call("evaluate", eid, "--dry-run", code=2)
        self.call("rebaseline", eid, "--dry-run", code=2)
        preview = self.call(*args, "--dry-run", "--request-id", repeat["request_id"])
        step, = preview["steps"]
        self.assertEqual(step["source"], source)
        self.assertEqual(step["baseline"], "")
        self.assertFalse(step["trace"])
        self.assertEqual(len(step["selected"]), 2)
        self.assertEqual(step["attempts"], 2)
        self.assertEqual(preview["baselineOrigin"], {"evaluation": eid, "purpose": "future"})
        auth = ["--request-id", preview["request_id"], "--approve", preview["approval"]]
        self.call(*args, *auth[:2], "--approve", repeat["approval"], code=2)
        self.call(*args[:-1], "restored", *auth, code=2)
        self.call(*args, "--request-id", secrets.token_hex(16), *auth[2:], code=2)
        copied = self.folder / "copy"
        shutil.copytree(self.root, copied)
        with patch.object(self, "flags", ["--workspace", str(copied), "--local", self.url]):
            self.call(*args, *auth, code=2)
        self.assertEqual(len(self.portal.hits), hits)
        from opendata_agent_check.workspace.owner import listen
        sites = allowed_sites([self.url], 0)
        with contextlib.closing(Workspace(self.root, sites)) as w, listen(Actions(w)), \
                patch.object(self, "flags", ["--workspace", str(self.root), "--attach"]):
            attached = self.call(*args, "--dry-run", *auth[:2])
            self.assertEqual(attached["approval"], preview["approval"])
            launched = self.call(*args, *auth, "--detach")
            self.assertEqual(self.call("watch", launched["id"])["state"], "finished")
        fresh = self.call(*args, *auth)
        self.assertEqual(fresh["state"], "finished")
        changed = self.call(*args[:-1], "restored", "--dry-run", *auth[:2])
        self.call(*args[:-1], "restored", *auth[:-1], changed["approval"], code=2)
        self.call("trials", source, "--first", 2, "--attempts", 2, "--interval", 0, *auth[:2], code=2)
        self.assertEqual(fresh["run"]["baselineOrigin"], preview["baselineOrigin"])
        self.assertNotIn("delta", fresh)
        self.assertNotIn("evaluationRun", fresh["run"])
        self.assertFalse(fresh["run"]["settings"]["baseline"])
        self.assertFalse(fresh["run"]["settings"]["trace"])
        key = fresh["id"]
        hits = len(self.portal.hits)
        self.assertEqual(self.call(*args, *auth, "--compact")["id"], key)
        self.assertEqual(len(self.portal.hits), hits)
        self.assertEqual((self.root / (old + ".json")).read_bytes(), saved)
        self.assertNotIn(eid, str(self.call("export", key)))
        self.assertNotIn(eid, self.call("report", key, "--format", "html")["content"])
        self.call("regression", key, "--min-coverage", 100, "--max-losses", 0, code=2)
        new = self.call("save-evaluation", key, "New series")["id"]
        entries = {e["id"]: e for e in self.call("evaluations")["evaluations"]}
        self.assertNotIn("comparison", entries[new])
        self.assertEqual(entries[eid]["comparison"]["slots"][0]["state"], "pending")
        self.assertEqual(entries[eid]["runs"], [])
        self.assertEqual(self.call("evaluate", new, "--dry-run")["steps"][0]["baseline"], key)
        self.call("retire-evaluation", eid, "--confirm", eid)
        self.call(*args, *auth, code=2)
        self.call("evaluate", new, "--dry-run")

    def test_evaluations(self):
        name = "Quarterly private check"
        source = self.call("questions", self.url, "--interval", 0)["id"]
        self.call("save-evaluation", source, name, code=2)
        args = ["trials", source, "--first", 2, "--interval", 0, "--attempts", 2, "--trace"]
        baseline = self.call(*args)["id"]
        other = self.call(*args)["id"]
        hits = len(self.portal.hits)
        eid = self.call("save-evaluation", baseline, name)["id"]
        self.call("save-evaluation", other, name.upper(), code=2)
        self.call("save-evaluation", baseline, "Duplicate", code=2)
        self.call("save-evaluation", other, "https://example.org", code=2)
        self.call("retire-evaluation", eid, "--confirm", other, code=2)
        for key in (baseline, source):
            self.call("remove", key, "--confirm", key, code=2)
        item, = self.call("evaluations")["evaluations"]
        self.assertEqual(item, dict(id=eid, name=name, source=source, baseline=baseline, runs=[]))
        self.assertNotIn(name, str(self.call("list", "--compact")))
        self.assertNotIn(name, str(self.call("evaluations", "--compact")))
        plan = self.call("evaluate", eid, "--dry-run")
        step, = plan["steps"]
        self.assertEqual((step["source"], step["baseline"]), (source, baseline))
        self.assertFalse(step["trace"])
        self.assertEqual(set(plan["changes"][0]["fields"]), {"trace"})
        self.assertEqual(plan["bounds"][0]["trials"], 8)
        self.assertNotIn("questions.json", str(plan))
        request = ["evaluate", eid, "--request-id", plan["request_id"]]
        self.call(*request, code=2)
        self.call("evaluate", eid, "--approve", plan["approval"], code=2)
        self.call(*request, "--approve", plan["approval"], "--target", self.url, code=2)
        self.assertEqual(hits, len(self.portal.hits))
        run = [*request, "--approve", plan["approval"], "--compact"]
        result = self.call(*run)
        self.assertEqual(result["state"], "finished")
        key = result["id"]
        self.assertEqual(result["run"]["evaluationRun"], eid)
        self.assertEqual(result["baseline"], baseline)
        self.assertEqual(result["delta"]["outside"], [0, 0])
        self.assertEqual(sum(c["pairs"] for c in result["delta"]["conditions"]), 8)
        check = self.call("regression", key, "--min-coverage", 100, "--max-losses", 0, "--gate")
        self.assertEqual([m["matched"] for m in check["methods"]], [4, 4])
        self.assertEqual([m["method"] for m in check["methods"]], ["Direct", "Guided"])
        w = Workspace(self.root)
        try:
            api = Actions(w)
            tasks = w.docs[key]["tasks"]
            guided = next(t for t in tasks["trials"] if t["condition"] == "fetch-guided")
            guided["outcome"] = "no-answer"
            changed = api.regression(key, 100, 0)
            self.assertEqual(changed["decision"], "regression")
            self.assertEqual([m["lost"] for m in changed["methods"]], [0, 1])
            tasks["trials"].remove(guided)
            # Pooling the two methods would pass at 7/8. Guided alone has only 3/4.
            gap = api.regression(key, 80, 0)
            self.assertEqual(gap["decision"], "insufficient")
            self.assertEqual([m["covered"] for m in gap["methods"]], [True, False])
            self.assertEqual(api.regression(key, 75, 0)["decision"], "within-limits")
        finally:
            w.close()
        self.assertNotIn(name, str(result))
        self.assertFalse((self.root/key/"trace.jsonl").exists())
        hits = len(self.portal.hits)
        self.assertEqual(self.call(*run)["id"], key)
        self.assertEqual(self.call("evaluations")["evaluations"][0]["runs"], [key])
        self.assertNotIn(name, self.call("report", key, "--baseline", baseline)["content"])
        self.assertNotIn(name, str(self.call("export", key)))
        self.flags = ["--workspace", str(self.root)]
        self.call("evaluate", eid, "--dry-run", code=2)
        self.flags += ["--local", self.url]
        path = self.root/source/"questions.json"
        path.write_bytes(path.read_bytes()+b" ")
        self.call("evaluate", eid, "--dry-run", code=2)
        self.call("retire-evaluation", eid, "--confirm", eid)
        self.call("evaluate", eid, "--dry-run", code=2)
        self.assertFalse(self.call("evaluations")["evaluations"])
        self.assertEqual(len(self.portal.hits), hits)
        self.call("remove", source, "--confirm", source)

    def test_evaluation_approval(self):
        from .test_workspace_agents import LiveAgents
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace.owner import listen
        from unittest.mock import patch
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        fake = a.provider()
        fake.script[:] = [openai_reply("ANSWER: 7"), openai_reply("ANSWER: 7")]
        baseline = a.trial()["id"]
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            eid = self.call("save-evaluation", baseline, "Provider check")["id"]
            plan = self.call("evaluate", eid, "--dry-run")
            token = plan["approval"]
            args = ["evaluate", eid, "--request-id", plan["request_id"], "--approve", token]
            self.call(*args, code=2)
            self.call(*args, "--consent", "stale", code=2)
            with patch.dict(a.w.lookup(baseline)["settings"], attempts=2):
                self.call("evaluate", eid, "--dry-run", code=2)
                self.call(*args, "--consent", token, code=2)
            with patch.dict(a.w.lookup(a.settings["source"]), digest="changed"):
                self.call(*args, "--consent", token, code=2)
            with patch.dict(a.w.sites, {next(iter(a.w.sites)): "127.0.0.2"}):
                self.call(*args, "--consent", token, code=2)
            with patch.dict(a.w.sites, clear=True):
                self.call(*args, "--consent", token, code=2)
            self.assertEqual(len(fake.requests), 1)
            launched = self.call(*args, "--consent", token, "--detach")
            row = self.call("watch", launched["id"])["run"]
            self.assertEqual(row["evaluationRun"], eid)
            with patch.object(a.w, "active", row["id"]):
                self.call("retire-evaluation", eid, "--confirm", eid, code=2)
            self.assertFalse(row["settings"]["trace"])
            self.assertEqual(len(fake.requests), 2)
            self.assertNotIn(token, (a.root/(row["id"]+".json")).read_text())

    def test_manage(self):
        key = self.call("scan", self.url, "--interval", 0)["id"]
        self.call("edit", key, "--pin", "--label", "Personal note")
        self.call("edit", key, "--unpin")
        row = self.call("show", key)["run"]
        self.assertFalse(row["pinned"])
        self.assertEqual(row["label"], "Personal note")
        report = self.call("report", key, "--save")
        rid = report["report_id"]
        self.assertNotIn("Personal note", report["content"])
        self.assertIn("Check totals", report["content"])
        self.call("remove", key, "--confirm", rid, code=2)
        self.call("remove", key, "--confirm", key)
        self.assertFalse(self.call("list")["runs"])
        self.assertEqual(self.call("saved-report", rid)["content"], report["content"])
        self.call("delete-report", rid, "--confirm", key, code=2)
        self.call("delete-report", rid, "--confirm", rid)
        self.assertFalse(self.call("list")["reports"])

    def test_brief(self):
        from .test_verified_procurement import Verified
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace.owner import listen
        a, fake = Verified.workspace(self)
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            cmd = ["trials", a.settings["source"], "--select", a.settings["selected"][0],
                   "--condition", "fetch-guided", "--interval", 0, "--model", "local-test"]
            full = self.call(*cmd, "--scope-guide", "--dry-run")
            short = self.call(*cmd, "--brief-scope-guide", "--dry-run")
            self.assertEqual(short["bounds"][0]["scope_guide"], "procurement-scopes-brief-v1")
            self.assertNotEqual(short["approval"], full["approval"])
            for flags in (["--aggregates", "--dry-run"], ["--scope-guide", "--dry-run"],
                          ["--consent", full["approval"]]):
                self.call(*cmd, "--brief-scope-guide", *flags, code=2)
            self.assertFalse(fake.requests)
            fake.script[:] = [openai_reply("ANSWER: -950")]
            rid = self.call(*cmd, "--brief-scope-guide", "--consent", short["approval"])["id"]
            self.assertEqual(self.call("export", rid)["plan"]["steps"][0]["scope_guide"], "brief")
            self.assertEqual(self.call("repeat", rid, "--dry-run")["bounds"], short["bounds"])
            self.assertIn("Brief procurement guide v1", self.call("report", rid)["content"])

    def test_procurement_scopes(self):
        from .test_verified_procurement import Verified
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace.owner import listen
        from opendata_agent_check.workspace import procurement
        a, fake = Verified.workspace(self)
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            cmd = ["trials", a.settings["source"], "--select", a.settings["selected"][0],
                   "--condition", "fetch-guided", "--interval", 0, "--model", "local-test"]
            plain, original, guide, clear = [
                self.call(*cmd, *flags, "--dry-run") for flags in
                ([], ["--aggregates"], ["--scope-guide"], ["--scope-guide", "--aggregates"])]
            self.assertEqual(len({x["approval"] for x in (plain, original, guide, clear)}), 4)
            self.assertNotIn("scope_guide", original["steps"][0])
            self.assertNotIn("aggregate_tools", guide["bounds"][0])
            self.assertEqual(clear["bounds"][0]["scope_guide"], procurement.GUIDE)
            self.call(*cmd, "--scope-guide", "--aggregates", "--consent", guide["approval"], code=2)
            self.assertFalse(fake.requests)
            fake.script[:] = [openai_reply("ANSWER: -950")]
            result = self.call(*cmd, "--scope-guide", "--consent", guide["approval"])
            self.assertTrue(self.call("export", result["id"])["plan"]["steps"][0]["scope_guide"])
            report = self.call("report", result["id"])["content"]
            self.assertIn("Procurement scope guide v2", report)
            self.assertIn("Fetch only", report)

    def test_verified_procurement(self):
        from .test_verified_procurement import Verified
        from .provider_fake import openai_reply
        from opendata_agent_check.workspace.owner import listen
        from opendata_agent_check.workspace import procurement
        a,fake = Verified.workspace(self)
        args = dict(operation="sum",scope="amendments_2025")
        fake.script[:] = [openai_reply(calls=[("r",procurement.NAME,args)],stop="tool_calls"),
                          openai_reply("ANSWER: 950")]
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            cmd = ["trials",a.settings["source"],"--select",a.settings["selected"][0],
                   "--condition","fetch-guided","--interval",0,"--model","local-test"]
            baseline = self.call(*cmd,"--dry-run")
            receipt = self.call(*cmd,"--aggregates","--dry-run")
            self.assertEqual(receipt["bounds"][0]["aggregate_tools"],procurement.VERSION)
            self.assertNotEqual(baseline["approval"],receipt["approval"])
            self.assertFalse(fake.requests)
            result = self.call(*cmd,"--aggregates","--consent",receipt["approval"])
            run = self.call("show",result["id"])["run"]
            self.assertEqual(run["view"]["tasks"]["trials"][0]["outcome"],"wrong")
            call, = run["view"]["journeys"][0]["calls"]
            self.assertFalse(call["answerAgrees"])
            self.assertEqual(call["calculation"]["selected"],["P11","P12","P14","P17","P19"])
            self.assertTrue(self.call("export",result["id"])["plan"]["steps"][0]["aggregates"])
            report = self.call("report",result["id"])["content"]
            self.assertIn("0 of 1 comparable results",report)
            self.assertNotIn("-950",report)

    def test_native_guidance(self):
        from .test_workspace_claims import ClaimChecks
        from .provider_fake import openai_reply
        from .support import page
        from opendata_agent_check.workspace import operations as ops
        from opendata_agent_check.workspace.owner import listen
        a, fake = ClaimChecks.mixed(self)
        args = ops.arguments("ckan", ops.DUPLICATES)
        doc = dict(success=True, result=dict(meta=dict(id=args["table_id"]),
                   fields=[dict(id="amount_usd", info=dict(notes=ops.native_note("ckan")))]))
        a.portal.routes["/api/3/action/datastore_info"] = page(json.dumps(doc).encode(), content_type="application/json")
        fake.script[:] = [openai_reply(calls=[("one", ops.DUPLICATES, args)], stop="tool_calls"),
                          openai_reply(ClaimChecks.split_reply())]
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            cmd = ["trials", a.settings["source"], "--select", a.settings["selected"][1], "--condition", "fetch",
                   "--interval", 0, "--model", "local-test", "--evidence", "execute-align-skeleton-operation"]
            receipt = self.call(*cmd, "--dry-run")
            self.assertFalse(fake.requests)
            run = self.call(*cmd, "--consent", receipt["approval"])
            self.assertNotIn("G-2025-0173", str(run))
            flags = self.call("guidance", run["id"], "--private")
            self.assertEqual(flags, a.api.guidance_review(run["id"]))
            self.assertTrue(flags["checks"]["1"]["passed"])
            self.assertEqual(len(fake.requests), 2)

    def test_entry_points(self):
        guide = self.call("guide")["content"]
        self.assertIn("workspace capabilities", guide)
        skill = self.folder/"SKILL.md"
        self.call("skill", "--out", skill)
        self.assertIn("workspace guide", skill.read_text())
        path = self.folder/"example.json"
        self.call("example", "--out", path)
        self.assertFalse(self.root.exists())
        self.assertEqual(self.call("plan", path, "--target", self.url)["bounds"][0]["trials"], 4)
        caps = self.call("capabilities")
        for name, key in (("import", "bulk"), ("grade", "grading")):
            self.assertEqual(self.call("example", "--kind", name)["format"], caps[key])
        self.assertFalse(self.portal.hits)
        self.assertIn("sum", caps["templates"])
        self.assertIn("execute-align-skeleton-operation", caps["evidence"])
        questions = self.call("questions", self.url, "--interval", 0)
        table = questions["run"]["view"]["questions"][0]["fields"]["table_id"]
        for op in ("import", "grade"):
            doc = self.call("example", "--kind", op)
            for item in doc["questions"]:
                item["table"] = table
            path.write_text(json.dumps(doc))
            result = self.call(op, questions["id"], path)
            self.assertTrue(all(not r.get("issue") and "error" not in r for r in result["rows"]))
        plan = self.call("trials", questions["id"], "--seconds", 101, "--tokens", 22222, "--dry-run")
        self.assertEqual(plan["bounds"][0]["run_seconds"], 101)
        self.assertEqual(plan["bounds"][0]["run_tokens"], 22222)

    # Add the corresponding terminal scenario whenever a new dashboard action ships.
    def test_payments(self):
        from opendata_agent_check.workspace import payments
        self.assertEqual(self.call("payments"), payments.saved())
        selected = self.call("payments", "--model", "gemma", "--site", "dkan", "--ledger", "alder", "--matched")
        self.assertEqual(selected, payments.saved("gemma","dkan","alder",True))
        self.assertEqual(selected["planned"],4)
        self.call("payments", "--site", "other", code=2)
        self.assertFalse(self.portal.hits)

    def test_source_choice(self):
        for platform in ("ckan", "dkan"):
            self.portal.routes = getattr(fixtures, platform+"_routes")(self.url)
            def pick(n, m=0):
                doc = fixtures.DATASETS[n]
                key = doc["name" if platform == "ckan" else "id"]
                return key+":"+doc["resources"][m]["id"]
            def scan(*targets):
                return self.call("scan", self.url, "--interval", 0, "--budget", 140,
                                 *(part for t in targets for part in ("--dataset", t)))["id"]
            origin = scan(pick(0), pick(4,3))
            target = pick(4,3).split(":")[1]
            question = "How many ridership records are there for 2026?"
            opts = ["--resource", target, "--question", question, "--interval", 0]
            args = ["find-source", origin, *opts]
            self.assertEqual(self.call(*args, "--dry-run")["bounds"][0]["max_model_requests"], 0)
            self.call(*args, "--resource", "missing", code=2)
            self.call(*args, "--question", "Find rows in "+target, code=2)
            self.call("find-source", scan(pick(4,3)), *opts, code=2)
            self.call(*args, "--model", "unregistered", code=2)
            blocked = self.call("find-source", scan(pick(4,3),pick(5)), *opts, code=1)["run"]
            self.assertFalse(blocked["view"]["started"])
            self.assertEqual(blocked["view"]["written"], 0)
            result = self.call(*args)
            rid = result["id"]
            view = self.call("show", rid)["run"]["view"]
            self.assertEqual((view["size"],view["chosen"],view["written"]), (2,1,0))
            self.assertTrue(view["collision"])
            rotated = self.call(*args,"--rotation",2)
            self.assertEqual(rotated["run"]["view"]["target"],1)
            self.assertTrue(rotated["run"]["view"]["score"]["supported"])
            self.assertEqual(self.call("repeat",rotated["id"],"--dry-run")["steps"][0]["rotation"],2)
            staged = [*args,"--method","structured","--rotation",2]
            real = [*staged,"--model","registered","--agent-model","registered"]
            preview = self.call(*real,"--dry-run")
            self.assertEqual(preview["bounds"][0]["protocol"],"source-choice/3")
            self.call(*real,code=2)
            from unittest.mock import patch
            from opendata_agent_check.workspace import source_tools
            reply = source_tools.providers.Reply(stop="tool",calls=(
                source_tools.providers.Call("test-id","catalogue",{"private-key":"private-value"}),))
            with patch.object(source_tools.Model,"complete",return_value=reply) as mock:
                rejected = self.call(*real,"--consent",preview["approval"])["id"]
            mock.assert_called_once()
            denied = self.call("show",rejected,"--compact")["run"]
            self.assertEqual(denied["catalogueIssue"]["code"],"extra-arguments")
            self.assertFalse(denied["score"]["supported"])
            advice = self.call("optimize",rejected)["publisher"]
            self.assertEqual((advice["stage"],advice["titleEffect"]),("entry","untested"))
            self.assertEqual(denied["publisher"]["stage"],"entry")
            self.assertIn(advice["message"],self.call("report",rejected)["content"])
            self.assertNotIn("private-value",str(advice))
            self.assertEqual(self.call("optimize",rid)["publisher"]["stage"],"control")
            report = self.call("report",rejected)["content"]
            self.assertIn(denied["catalogueIssue"]["message"],report)
            self.assertNotIn("private-value",str(denied)+report)
            self.call(*args,"--rotation",2,"--model","registered","--agent-model","registered",
                      "--consent",preview["approval"],code=2)
            structured = self.call(*staged)
            self.assertTrue(structured["run"]["view"]["score"]["supported"])
            sid = structured["id"]
            self.call(*staged,"--baseline",rotated["id"],code=2)
            replay = self.call("repeat",sid,"--compact")["run"]
            self.assertEqual((replay["protocol"],replay["method"],replay["outcome"]),("source-choice/3","structured","answer"))
            self.assertTrue(replay["delivered"])
            self.assertNotIn(target,str(replay))
            self.assertFalse(self.call("compare",rotated["id"],sid,"--compact")["delta"]["comparable"])
            staged_report = self.call("report",sid)["content"]
            self.assertIn("Structured catalogue",staged_report)
            self.assertIn("Valid table read requested · Yes",staged_report)
            self.assertNotIn(target,staged_report)
            self.call(*args,"--rotation",3,code=2)
            self.call(*args,"--rotation",-1,code=2)
            self.assertEqual(view["records"][view["target"]-1]["resource"], target)
            self.assertTrue(view["score"]["factual"])
            self.assertEqual(view["score"]["supported"], view["target"]==1)
            self.assertEqual(view["score"]["receipt"], view["target"]==1)
            path = self.root/(rid+".json")
            plan = self.call("export", rid)["plan"]
            self.assertEqual(plan["steps"][0]["op"],"find-source")
            repeat = self.call("repeat",rid,"--compact")
            self.assertTrue(repeat["run"]["control"])
            self.assertNotIn(target,str(repeat))
            self.assertTrue(repeat["run"]["score"]["factual"])
            delta = self.call("compare",rid,repeat["id"],"--compact")["delta"]
            self.assertTrue(delta["sourceTest"])
            self.assertTrue(delta["comparable"])
            self.call("compare",origin,rid,code=2)
            self.call("compare",blocked["id"],rid,code=2)
            for key in (question,view["seed"],target,origin):
                self.assertNotIn(key, str(delta))
                self.assertNotIn(key, str(repeat))
            report = self.call("report",repeat["id"],"--baseline",rid,"--format","html")["content"]
            self.assertEqual(report.count("Supported answer · "), 2)
            md = self.call("report", repeat["id"], "--baseline", rid, "--save")["content"]
            for value in [self.url,question,view["seed"],view["presentation"],target,origin,"Ridership 2026"]:
                self.assertNotIn(value, report)
                self.assertNotIn(value, md)
            self.call("find-source", rid, *opts, code=2)
            ordinary = self.call("scan", self.url, "--interval", 0)["id"]
            self.call("find-source", ordinary, *opts, code=2)
            self.call(*args,"--question","Confirm the 7 rows?",code=1)
            self.call(*args,"--question","Different question?", "--baseline",rid,code=2)
            self.call(*args,"--model","registered","--agent-model","registered",code=2)
            data = json.loads(path.read_text())
            data["view"]["score"]["supported"] = "tampered"
            path.write_text(json.dumps(data))
            self.assertEqual(self.call("show",rid)["run"]["state"], "failed")

    def test_impact(self):
        file = self.folder/"impact.json"
        group = {arm:[[""]*4 for i in range(2)] for arm in ("edit","control")}
        plan = dict(format="portalscope/impact/1",titles=[["Original private title","Private alternative"]],groups=[group])
        file.write_text(json.dumps(plan))
        result = self.call("impact", file)["assessment"]
        self.assertEqual(result["decision"],"incomparable")
        self.assertEqual(result["groups"][0]["edit"]["assigned"],8)
        self.assertIsNone(result["groups"][0]["edit"]["discovery"])
        self.assertFalse(self.portal.hits)
        rendered = self.call("impact", file, "--format","html","--save")
        self.assertIn("Publisher decision", rendered["content"])
        self.assertEqual(rendered["content"].count("Check the comparison"), 2)
        self.assertNotIn("Private alternative",str(rendered))
        self.assertEqual(rendered["content"],self.call("saved-report",rendered["report_id"],"--format","html")["content"])
        file.write_text('{"format":0,"format":1}')
        self.call("impact", file, code=2)
        file.write_text("a"*65537)
        self.call("impact", file, code=2)
        self.assertFalse(self.portal.hits)

    def test_starter(self):
        from unittest.mock import patch
        from opendata_agent_check.workspace import starter
        from opendata_agent_check.workspace.engine import Problem
        with patch("socket.socket", side_effect=AssertionError("socket")), \
                patch("socket.getaddrinfo", side_effect=AssertionError("resolve")):
            before = self.call("starter", "--stage", "before")
            self.assertNotIn("after", before)
            result = self.call("starter")
            self.assertTrue(result["synthetic"])
            self.assertEqual(result["before"], before["before"])
            self.assertEqual(result["check"], "access.api-link")
            self.assertEqual(result["resource"], "community-grants")
            for stage, status, links in (("before", "fail", 0), ("after", "pass", 1)):
                row = result[stage]
                self.assertEqual((row["status"], row["evidence"]["links"]), (status, links))
                self.assertEqual(row["count"], 3)
                self.assertTrue(row["correct"])
            self.assertEqual(result["after"]["evidence"]["first_target"], "/api/1")
            self.assertEqual(result["after"]["evidence"]["first_relation"], "service-desc")
            report = self.folder / "synthetic.html"
            self.call("starter", "--format", "html", "--out", report)
            original = report.read_bytes()
            self.call("starter", "--format", "html", "--out", report, code=2)
            self.assertEqual(report.read_bytes(), original)
            self.assertIn(b"Synthetic example", original)
            self.assertIn(b"No AI model ran", original)
            self.assertIn(b"&lt;link ", original)
            self.assertNotIn(b"<script", original)
            self.call("starter", "--stage", "before", "--format", "html", code=2)
            self.call("starter", "--stage", "live", code=2)
            self.call("starter", self.url, code=2)
            self.call("starter", "--target", self.url, code=2)
            self.assertFalse(self.root.exists())
            with patch.object(starter, "TABLE", starter.TABLE.replace(b'"count":3', b'"count":2')):
                self.assertFalse(self.call("starter", "--stage", "before")["before"]["correct"])
                self.call("starter", code=2)
            with patch.object(starter, "LINK", ""):
                self.call("starter", code=2)
            with patch.object(starter, "LINK", '<link rel="service-desc" href="/missing">'):
                self.call("starter", code=2)
            with patch.object(starter, "api_link"):
                self.call("starter", code=2)
            self.assertIn(b"3 listed awards", original)
            self.assertIn(result["version"].encode(), original)
            self.assertIn(b"access.api-link", original)
            self.assertIn(b"destination was not tested", original)
            with patch.object(starter, "TABLE", b'{"results":[]}'):
                self.call("starter", code=2)
            with patch.object(starter, "TABLE", starter.TABLE.replace(b"A02", b"B02")):
                self.call("starter", code=2)
            with patch.object(starter, "TABLE", b'{"count":3,"results":[]}'):
                self.call("starter", code=2)
            with self.assertRaises(Problem):
                starter._Portal("").fetch(self.url, purpose="home")
        w = Workspace(self.root)
        try:
            action = Actions(w).actions["starter"]
            web = action(stage="after")
            self.assertEqual(web.pop("html").encode(), original)
            self.assertEqual(web, result)
            self.assertEqual(action(stage="before"), before)
            with self.assertRaises(Problem):
                action(stage="live")
            with self.assertRaises(TypeError):
                action(url=self.url)
        finally:
            w.close()
        self.assertEqual(self.call("list")["runs"], [])
        self.assertEqual(self.call("list")["reports"], [])
        self.assertFalse(self.portal.hits)

    scenarios = {
        "rebaseline": {"baselinePlan": "rebaseline", "runBaseline": "rebaseline"},
        "comparison_plan": {"saveComparison": "plan-comparison", "plannedDecision": "planned-decision"},
        "decision": {"decision": "decision"},
        "intervention": {"intervention": "intervention"},
        "variation": {"variation": "variation"},
        "starter": {"starter": "starter"},
        "performance": {"performance":"performance"},
        "profiles": {"profiles":"profiles","saveProfile":"save-profile","deleteProfile":"delete-profile"},
        "annual_summary": {"summaryPlan":"summary-plan"},
        "search_check": {"searchCheck":"search-check"},
        "metadata_plan": {"metadataPlan":"metadata-plan"},
        "suitability": {"suitability":"suitability"},
        "fixed_pages": {"trials": "trials", "read": "show", "preview": "report"},
        "count_guidance": {"trials": "trials", "preview": "report"},
        "next_page": {"trials": "trials", "read": "show", "preview": "report"},
        "target_rows": {"trials": "trials", "read": "show", "preview": "report"},
        "mcp_visibility": {"trials": "trials", "read": "show", "preview": "report"},
        "live_mcp": {"index": "capabilities", "trials": "trials", "read": "show", "preview": "report"},
        "access_summary": {"read": "show", "preview": "report"},
        "changed_outcomes": {"read": "show", "preview": "report"},
        "publisher_library": {"index": "list", "regression": "regression", "report": "saved-report"},
        "regression": {"regression": "regression"},
        "evaluations": {"saveEvaluation": "save-evaluation", "index": "evaluations",
                        "evaluationPlan": "evaluate", "runEvaluation": "evaluate",
                        "retireEvaluation": "retire-evaluation"},
        "publisher_retest": {"index": "list", "read": "compare", "preview": "report"},
        "impact": {"sourceImpact":"impact"},
        "source_choice": {"findSource":"find-source","read":"optimize"},
        "payment_diagnostics": {"procurement":"procurement","paymentStudy":"payments","report":"report","read":"show"},
        "optimization": {"start":"scan","read":"optimize","studyPlan":"plan","procurement":"procurement","report":"report"},
        "placement": {"procurement":"procurement","read":"compare","paymentStudy":"payments","report":"report"},
        "publisher": {"procurement":"procurement","paymentStudy":"payments","report":"report","read":"compare"},
        "combined_payments": {"procurement":"procurement","paymentStudy":"payments","report":"report"},
        "tool_recovery": {"procurement":"procurement","paymentStudy":"payments","report":"report"},
        "continuation": {"procurement":"procurement","paymentStudy":"payments","report":"report"},
        "live_procurement": {"procurement":"procurement","paymentStudy":"payments"},
        "payments": {"paymentStudy": "payments"},
        "study": {"start": "run", "generate": "run", "read": "compare",
                  "preview": "report", "report": "report"},
        "safety": {"index": "list", "studyPlan": "export"},
        "owner": {"stop": "stop"},
        "discovery": {"discover": "discover"},
        "evidence_journey": {"read":"compare","preview":"report"},
        "revisions": {"build": "build", "draft": "build", "reveal": "build", "saveQuestion": "build",
                      "previewImport": "import", "checkImport": "import", "stageGrading": "grade"},
        "private": {"review": "review", "assess": "review", "checkClaims": "claims",
                    "grantCase": "grant-case", "repeatComparison": "compare-three", "configuration": "configure"},
        "targets": {"start":"scan","generate":"questions","read":"compare","preview":"report","studyPlan":"export"},
        "sampling": {"generate": "questions", "studyPlan": "export"},
        "brief": {"trials": "trials", "studyPlan": "export", "report": "report"},
        "procurement_scopes": {"trials": "trials", "studyPlan": "export"},
        "verified_procurement": {"trials": "trials", "report": "report"},
        "native_guidance": {"guidanceReview": "guidance", "trials": "trials"},
        "manage": {"edit": "edit", "remove": "remove", "deleteReport": "delete-report"},
    }

    def test_publisher_retest(self):
        from .test_workspace_agents import LiveAgents
        from .provider_fake import openai_reply
        from unittest.mock import patch
        from opendata_agent_check.workspace.owner import listen
        from opendata_agent_check.workspace import reports, source_choice
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        scan = a.finish(a.start("start", url=a.url))
        fake = a.provider()
        fake.script[:] = [openai_reply("ANSWER: "+x) for x in ("7", "9", "7", "9", "7")]
        left = a.trial(attempts=3)["id"]
        right = a.trial(attempts=2, baseline=left)["id"]
        a.api.edit(right, "Private label", False)
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            delta = self.call("compare", left, right)["delta"]
            row, = delta["conditions"]
            self.assertEqual((row["pairs"], row["before"], row["after"]), (2, 1, 1))
            self.assertEqual(row["movement"], dict(gained=1, lost=1, both_correct=0, neither_correct=0))
            self.assertEqual([(x["attempt"], x["direction"]) for x in delta["transitions"]],
                             [(1, "lost"), (2, "gained")])
            compact = self.call("compare", left, right, "--compact")["delta"]
            self.assertEqual(compact["outside"], [1, 0])
            self.assertEqual(compact["conditions"][0]["moved"], dict(up=0, down=0, same=1))
            self.assertEqual(compact["conditions"][0]["movement"], row["movement"])
            inverse = self.call("compare", right, left)["delta"]
            self.assertEqual(inverse["outside"], [0, 1])
            self.assertEqual(inverse["transitions"][0]["direction"], "gained")
            self.assertNotIn("transitions", compact)
            snap = self.call("report", right, "--baseline", left, "--save")
            self.assertIn("1 gained · 1 lost", snap["content"])
            self.assertIn("Baseline 1 · Current 0", snap["content"])
            other = self.call("report", right, "--save")
            listing = self.call("list", "--compact")
            self.assertEqual({r["id"]: r["title"] for r in listing["reports"]},
                             {snap["report_id"]: "Agent test comparison", other["report_id"]: "Agent test"})
            checks = next(x for x in listing["runs"] if x["id"] == scan["id"])
            failures = sum(x["status"] == "fail" for x in scan["view"]["rows"])
            self.assertGreater(failures, 0)
            self.assertEqual(checks["failedChecks"], failures)
            for text in (a.q["id"], a.q["sentence"], a.url, "Private label", "ANSWER:"):
                self.assertNotIn(text, str(compact)+str(listing)+snap["content"])
        from opendata_agent_check.workspace.engine import Problem
        with self.assertRaisesRegex(Problem, "distinct runs"):
            a.api.preview(right, right, persist=True)
        self.assertEqual(len(a.w.reports), 2)
        with patch.dict(a.w.records[right], state="running"):
            live = a.api.read(right, left)["delta"]
            self.assertTrue(live["provisional"])
            self.assertNotIn("outside", live)
        tasks = a.w.docs[right]["tasks"]
        with patch.dict(tasks["conditions"], {"fetch-guided": {"available": True}}):
            self.assertEqual(a.api.read(right, left)["delta"]["outside"], [1, 2])
        with patch.dict(tasks["questions"][0], fingerprint="different"):
            zero = a.api.read(right, left)["delta"]
            self.assertEqual((zero["outside"], zero["transitions"]), ([3, 2], []))
            self.assertIn("No change verdict", a.api.preview(right, left)["markdown"])
        with patch.dict(tasks["trials"][0], outcome="no-answer", declined=True):
            match = a.api.read(right, left)["delta"]["conditions"][0]
            self.assertEqual(match["runs"][1]["paired_declined"], 1)
            self.assertEqual(match["movement"]["lost"], 1)
        raw = dict(id=right, created="now", sources=[right], lines=["# Private label"])
        self.assertEqual(reports.list_entry(raw)["title"], "Saved report")
        self.assertEqual(source_choice.result_label(dict(state="finished", view={})), "Source score unavailable")
        score = dict(source=False, factual=True, receipt=False, format=True, supported=False)
        source = dict(state="finished", view=dict(score=score, stage="answer"))
        self.assertEqual(source_choice.result_label(source), "Correct count without target evidence")
        score.update(factual=False)
        self.assertEqual(source_choice.result_label(source), "Unsupported answer")
        score.update(format=False)
        self.assertEqual(source_choice.result_label(source), "Invalid or missing answer format")

    def test_models(self):
        from .test_workspace_agents import LiveAgents
        from .provider_fake import openai_reply
        from unittest.mock import patch
        from opendata_agent_check.workspace.owner import listen
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        fake = a.provider()
        a.w.models.append("private-canary")
        fake.script[:] = [openai_reply("ANSWER: 7"), openai_reply("ANSWER: 8")]
        left, right = a.trial()["id"], a.trial(model="private-canary")["id"]
        scripted = a.trial(model="scripted")["id"]
        self.flags = ["--workspace", str(a.root), "--attach"]
        with listen(a.api):
            self.assertIn("the model", self.call("compare", left, right)["delta"]["why"])
            self.assertFalse(self.call("compare", left, scripted, "--models")["delta"]["comparable"])
            self.call("report", left, "--models", code=2)
            self.call("compare", a.settings["source"], left, "--models", code=2)
            args = ["compare", left, right, "--models", "--compact"]
            data = self.call(*args)
            self.assertNotIn("private-canary", str(data))
            self.assertNotIn("local-test", str(data))
            self.assertNotIn("journeys", str(data))
            trial = a.w.records[right]["view"]["tasks"]["trials"][0]
            for declined in (False, True):
                with patch.dict(trial, outcome="no-answer", declined=declined), patch.dict(
                        a.w.docs[right]["tasks"]["trials"][0], outcome="no-answer", declined=declined):
                    side = self.call(*args)["delta"]["conditions"][0]["runs"][1]
                    self.assertEqual((side["paired"]["no-answer"], side["paired_declined"]), (1, int(declined)))
                    method = self.call("show", right, "--compact")["run"]["methods"]["fetch"]
                    self.assertEqual((method["no_answer"], method["declined"]), (1, int(declined)))
            self.assertEqual(data["delta"]["models"], ["Model A", "Model B"])
            pair, = data["delta"]["conditions"]
            self.assertEqual((pair["pairs"], pair["before"], pair["after"]), (1, 1, 0))
            self.assertEqual(pair["runs"][1]["paired"]["wrong"], 1)
            self.assertEqual(pair["runs"][1]["scheduled"], 1)
            snapshot = self.call("report", right, "--baseline", left, "--models", "--save", "--format", "html")
            self.assertIn("Model A · 1 correct", snapshot["content"])
            self.assertNotIn("private-canary", snapshot["content"])
            self.assertNotIn("local-test", snapshot["content"])
            task = a.w.docs[right]["tasks"]
            for obj, key, value in ((task["model"], "max_tokens", 8), (task["model"], "id", "x"*64),
                                    (task["model"], "name", "stale"), (task["model"], "local", False),
                                    (task, "guidance", "changed"), (task, "aggregate_tools", "other"),
                                    (task, "manual_prompt", "other"), (task, "prompt_version", "other"),
                                    (task["limits"], "run_tokens", 999), (task["questions"][0], "answer_format", "other"),
                                    (task["questions"][0], "fingerprint", "other"),
                                    (task["trials"][0], "outcome", "limit")):
                with self.subTest(key=key), patch.dict(obj, {key: value}):
                    self.assertFalse(self.call(*args)["delta"]["comparable"])
                    self.call("report", right, "--baseline", left, "--models", "--save", code=2)
            self.assertEqual(len(a.w.reports), 1)
        a.w.close()
        self.flags.pop()
        self.assertEqual(self.call(*args), data)
        self.assertEqual(self.call("saved-report", snapshot["report_id"], "--format", "html")["content"], snapshot["content"])

    def test_portal_guidance_comparison(self):
        from .test_workspace_agents import LiveAgents
        from .provider_fake import openai_reply
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        fake = a.provider()
        a.w.models.append("other")
        fake.script[:] = [openai_reply("ANSWER: 7"), openai_reply("ANSWER: 7")]
        runs = []
        for state, model in (("home", "local-test"), ("home-compact", "other")):
            a.portal.routes = fixtures.dkan_routes(a.url, datasets=a.data, state=state)
            runs.append(a.trial(model=model, guidance="portal", conditions=["fetch-guided"])["id"])
        first, second = [json.loads(body)["messages"] for _, _, body in fake.requests]
        self.assertNotEqual(first, second)
        a.w.close()
        self.flags = ["--workspace", str(a.root)]
        delta = self.call("compare", *runs, "--models", "--compact")["delta"]
        self.assertTrue(delta["comparable"])
        self.assertIn("Portal instructions may have changed", str(delta["coverage"]))

    def test_model_keys(self):
        from .test_workspace_grading import Grading
        from .provider_fake import openai_reply
        g = Grading()
        self.addCleanup(g.doCleanups)
        g.setUp()
        fake = g.a.provider()
        g.a.w.models.append("other")
        args = g.save(g.number, g.manual)
        fake.script[:] = [openai_reply(x) for x in ("ANSWER: 7834291.29", "Manual reply") * 2]
        left, right = g.a.trial(**args)["id"], g.a.trial(model="other", **args)["id"]
        g.a.w.close()
        self.flags = ["--workspace", str(g.a.root)]
        data = self.call("compare", left, right, "--models", "--compact")
        self.assertEqual(data["delta"]["conditions"][0]["grading"], {"portal": 0, "supplied": 1})
        report = self.call("report", right, "--baseline", left, "--models")["content"]
        self.assertIn("0 portal-rechecked · 1 user-supplied", report)
        self.assertIn("1 scheduled outside the pairs", report)
        for value in ("7834291.29", "Manual reply", "Approved ledger", "Finance team"):
            self.assertNotIn(value, report + str(data))

    def test_output_receipt(self):
        from opendata_agent_check.workspace.engine import no_http_response
        from opendata_agent_check.workspace.terminal import output_receipt
        fixed = no_http_response()
        blocked = dict(state="blocked", diagnostic=fixed)
        for op in ("scan", "run", "repeat", "watch"):
            self.assertEqual(output_receipt(op, blocked), blocked)
            for detail in (dict(fixed, rows=["private"]), dict(fixed, message="private"), None):
                self.assertEqual(output_receipt(op, dict(blocked, diagnostic=detail)), dict(state="blocked"))
            self.assertEqual(output_receipt(op, dict(blocked, state="finished")), dict(state="finished"))
        self.assertEqual(output_receipt("summary-plan", blocked), dict(state="blocked"))

    def test_private_study_receipt(self):
        from opendata_agent_check.workspace.terminal import output_receipt
        step = dict(op="scan", id="b"*16, state="finished")
        self.assertEqual(output_receipt("run", dict(state="finished",steps=[dict(step, diagnostic="private")])),
                         dict(state="finished", steps=[step]))
        plan = self.plan(dict(op="scan", interval=0))
        cmd = ("run", plan, "--target", self.url, "--jsonl", "--out")
        file = self.folder/"preview.json"
        self.assertEqual(self.call(*cmd, file, "--dry-run"), dict(written=True))
        self.assertFalse(self.portal.hits)
        preview = json.loads(file.read_text())
        self.assertEqual(preview["steps"][0]["url"], self.url+"/")
        output = self.folder/"launched.json"
        receipt = self.call(*cmd, output, "--approve", preview["approval"])
        self.assertEqual(receipt["steps"], json.loads(output.read_text())["steps"])
        self.assertTrue(self.progress)
        for row in self.progress:
            self.assertFalse(set(row["data"]) - {"id", "state", "step", "seq", "elapsed", "recorded"})

    def test_blocked(self):
        from unittest.mock import patch
        from opendata_agent_check.workspace.engine import scan_diagnostic
        plan = self.plan(dict(op="scan", interval=0), dict(op="questions", originRun="@scan", interval=0))
        pv = self.call("plan", plan, "--target", self.url)
        with patch("opendata_agent_check.netpolicy.dial", side_effect=PermissionError("canary")):
            result = self.call("run", plan, "--target", self.url, "--approve", pv["approval"], "--compact", code=1)
            dest = self.folder/"out"
            saved = self.call("scan", self.url, "--interval", 0, "--out", dest, code=1)
            self.assertEqual(saved["state"], "blocked")
            self.assertEqual(saved["diagnostic"], result["diagnostic"])
            self.assertEqual(json.loads(dest.read_text())["diagnostic"]["code"], "no-http-response")
        self.assertEqual(len(result["steps"]), 1)
        self.assertEqual(result["state"], "blocked")
        self.assertEqual(result["run"]["state"], "finished")
        key = result["id"]
        self.assertEqual(self.call("watch", key, code=1)["diagnostic"], result["diagnostic"])
        self.assertEqual(self.call("show", key, "--compact")["run"]["diagnostic"], result["diagnostic"])
        self.assertIn("No HTTP response", self.call("report", key)["content"])
        self.assertNotIn("Check totals", self.call("report", key)["content"])
        self.call("questions", self.url, "--origin-run", key, "--dry-run", code=2)
        self.assertEqual(len(self.call("list")["runs"]), 2)
        for log in ([], [{"status": None}, {"status": 403}], [{"status": 200}, {"status": None}]):
            self.assertIsNone(scan_diagnostic(dict(state="finished", requests=log)))
        self.assertIsNone(scan_diagnostic(dict(state="finished", imported=True, requests=[{"status": None}])))

    def test_compact(self):
        from opendata_agent_check.workspace.owner import listen
        args = ["scan", self.url, "--interval", 0, "--compact", "--jsonl"]
        result = self.call(*args)
        self.assertNotIn(self.url, str([self.progress, result]))
        self.assertGreater(result["run"]["checks"]["pass"], 0)
        self.assertNotIn("activity", str(self.progress))
        self.assertNotIn("running", self.progress[-1]["data"])
        q = self.call("questions", self.url, "--interval", 0, "--compact")["run"]
        self.assertTrue(q["questions"][0]["id"])
        self.assertNotIn("fields", str(q))
        self.assertEqual(sum(q["skip_reasons"].values()), q["skipped"])
        from opendata_agent_check.workspace import compact
        reduced = compact.summary(dict(kind="questions", settings={}, view=dict(
            skipped=["too-large", "too-large", "empty-values", "private data"])))
        self.assertEqual(reduced["skip_reasons"], {"too-large": 2, "empty-values": 1, "other": 1})
        self.assertNotIn(self.url, str(self.call("list", "--compact")))
        self.call(*args, "--dry-run", code=2)
        self.call("review", result["id"], 1, "--private", "--compact", code=2)
        w = Workspace(self.root, allowed_sites([self.url], 0))
        self.flags = ["--workspace", str(self.root), "--attach"]
        try:
            with listen(Actions(w)):
                self.assertEqual(self.call("show", result["id"], "--compact")["run"], result["run"])
                output = self.folder/"minimized.json"
                self.call(*args, "--out", output)
                self.assertNotIn(self.url, output.read_text())
                self.assertNotIn("activity", str(self.progress))
                self.assertNotIn("events", output.read_text())
        finally:
            w.close()

    def test_registry(self):
        cases = self.scenarios
        commands = self.call("capabilities")["operations"]
        w = Workspace(self.root)
        try:
            self.assertEqual(set(Actions(w).actions), {action for row in cases.values() for action in row})
            for test, row in cases.items():
                self.assertTrue(callable(getattr(self, "test_"+test)))
                self.assertTrue(set(row.values()) <= set(commands))
        finally:
            w.close()

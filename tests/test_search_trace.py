import json
import unittest
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.discovery import discovery_api as api, run_discovery as study, search_trace as st
from opendata_agent_check.redact import Redactor
from opendata_agent_check.workspace import discovery as d
from .model_fake import Recording, calls
from .test_grant_discovery import correct
from .test_workspace_discovery import Matrix as _Matrix


def paths(site):
    if site == "ckan":
        return api.CK+"package_search?q=", "rows"
    return "/api/1/search?fulltext=", "page-size"


def exercise(job, **options):
    site = job["site"]
    key = api.dataset(site, job["case"])
    path, size = paths(site)
    adapter = Mock(platform=site)
    adapter.fetcher.redactor = Redactor()
    adapter.fetcher.log.entries = []
    log = options.setdefault("issued", [])
    attempts = [path, path+"CANARY", path+key+"&"+size+"=0", path+key+"&CANARY=yes", path+key]
    replies = [calls(("fetch", {"url": url})) for url in attempts] + [correct(), correct()]

    def project(ad, case, req, until):
        assert req.kind == "search" and log == ["missing", "outside", "size", "extra", "uncertain"]
        return {"resources": [{}]} if site == "ckan" else {"matches": [key]}

    with patch.object(study, "connect", return_value=adapter), \
            patch.object(study, "inspect", return_value=("", study.generate(job["case"]))), \
            patch.object(study, "LocalModel", return_value=Recording(replies)), \
            patch.object(api, "fetch", side_effect=project) as fetch:
        record = study.run(job, **options)
        fetch.assert_called_once()
        return record


class Trace(unittest.TestCase):
    def test_route(self):
        for site in ("ckan", "dkan"):
            path, size = paths(site)
            key = api.dataset(site, "unique")
            for value, reason in [("", "missing"), ("CANARY&bad=x", "outside"), (key+"&extra=y", "extra"),
                                  (key+"&"+size+"=0", "size"), (key+"&"+size+"=101&bad=x", "size")]:
                with self.subTest(site=site, reason=reason), self.assertRaises(api.Unsupported) as e:
                    api.route(site, "unique", path+value)
                self.assertEqual(e.exception.args, (reason,))
            for limit in ("1", "010", "100"):
                req = api.route(site, "unique", path+key+"&"+size+"="+limit)
                self.assertEqual(req.args[size], int(limit))
                self.assertEqual(req.args["q" if site=="ckan" else "fulltext"],
                                 "name:"+key if site=="ckan" else key)
            self.assertEqual(api.route(site, "unique", path+key).args[size], 10)
            if site == "ckan":
                self.assertEqual(api.route(site, "unique", path+"name:"+key).kind, "search")
            else:
                with self.assertRaises(api.Unsupported):
                    api.route(site, "unique", path+"name:"+key)

    def test_solver(self):
        for site in ("ckan", "dkan"):
            job = dict(model="oss", case="unique", site=site, arm="native")
            r = exercise(job)
            study.validate(r, job)
            self.assertEqual((r["refused"], r["gets"], r["tool_calls"]), (4, 1, 5))
            self.assertEqual(r["refusals"], ["query-or-id"]*4)
            self.assertEqual(r["events"], [{"kind": "table" if site=="ckan" else "search"}])
            review = st.describe(r["searchTrace"])
            self.assertNotIn("CANARY", json.dumps(r))
            self.assertEqual([a["reason"] for a in review["attempts"]], ["missing","outside","size","extra","match"])
            self.assertEqual([a["call"] for a in review["attempts"]], list(range(1, 6)))
            self.assertEqual([a["dispatch"] for a in review["attempts"]], ["not_sent"]*4+["response"])
            legacy = dict(r)
            del legacy["searchTrace"]
            self.assertEqual(study.validate(legacy, job)["score"], r["score"])
            self.assertFalse(st.describe(None)["recorded"])
            for bad in (None, {}, dict(st.seal([]), version=True), dict(st.seal([]), raw="CANARY"),
                        st.seal(["CANARY"]*5), st.seal(["missing"]*4), st.seal(["outside"]*4+["uncertain"]),
                        st.seal(["outside"]*4+["page"]), st.seal(["missing"]*5)):
                with self.assertRaises(EvidenceError):
                    study.validate(dict(r, searchTrace=bad), job)

    def test_unknown(self):
        item = st.describe(st.seal(["invalid-url", "arguments", "other-route", "summary-id", "query-or-id", "unmatched"]))
        self.assertEqual(len(item["unclassified"]), 5)
        self.assertEqual([a["reason"] for a in item["attempts"]], ["unmatched"])
        self.assertIn("empty", item["attempts"][0]["explanation"])
        for codes in ([], ["metadata"], ["uncertain","missing"], ["root"]*9, ["CANARY"]):
            with self.assertRaises(EvidenceError):
                st.check(st.seal(codes), "ckan")

    def test_contract(self):
        for ledger in (dict(version="v2", calls=["missing"]), dict(st.seal(["root"]), raw=1)):
            with self.assertRaises(EvidenceError):
                st.check(ledger, "ckan")
        with self.assertRaises(EvidenceError):
            st.check(st.seal(["uncertain"]), "ckan",
                     dict(refusals=[], events=[], tool_calls=1, gets=0, finished=False))

    def test_transport(self):
        entry = dict(method="GET", purpose="grant-source", sent=False, status=None, outcome="error")
        for change, expected in [
            ({}, "no-connection"), (dict(outcome="robots-disallowed"), "robots"),
            (dict(outcome="budget"), "budget"), (dict(outcome="deadline"), "deadline"),
            (dict(outcome="off-origin"), "policy"), (dict(outcome="unrecognized"), "uncertain"),
            (dict(sent=True), "uncertain"), (dict(sent=True,status=200), "unverified"),
            (dict(sent=True,status=429), "http"), (dict(status=200), "uncertain"),
            (dict(method="POST"), "uncertain"), (dict(purpose="other"), "uncertain")]:
            self.assertEqual(st.failure([entry, entry | change], 1), expected)
        for entries in ([], [entry, entry]):
            self.assertEqual(st.failure(entries, 0), "uncertain")
        for code in st.STOPS:
            item, = st.describe(st.seal([code]))["attempts"]
            self.assertEqual(item["dispatch"], "unknown" if code == "uncertain" else
                             "response" if code in ("http", "unverified") else "not_sent")

    setUp = _Matrix.setUp
    start = _Matrix.start
    finish = _Matrix.finish

    def test_fault_isolation(self):
        from .test_workspace_discovery import sample
        for faulty in (["outside"]*9, ["uncertain","outside"]):
            def fail(job, **kw):
                if job["site"] == "ckan":
                    return sample(job, **kw)
                kw["issued"].extend(faulty)
                raise RuntimeError("CANARY")
            with patch.object(study, "run", side_effect=fail):
                import secrets
                run = self.finish(nonce=secrets.token_hex(16), models=["one"], arms=["guided"], workers=2)
            self.assertEqual(run["state"], "failed")
            self.assertEqual(len(run["view"]["rows"]), 1)
            self.assertEqual(run["searchReview"]["counts"]["faults"], 1)
            self.assertIn("Internal", self.api.preview(run["id"])["markdown"])
            d.restore(run)
        job = dict(model="oss", case="unique", site="ckan", arm="guided")
        r = sample(job, identifier=study.MODELS["oss"])
        r["searchTrace"] = st.capture(["root"], "ckan", r)
        self.assertEqual(r["searchTrace"], {"version":st.VERSION, "unavailable":True})
        self.assertEqual(study.validate(r, job)["score"], r["score"])
        with self.assertRaises(EvidenceError):
            st.check(dict(version=st.VERSION, unavailable=1), "ckan")

    def test_verification_failure(self):
        for site in ("dkan", "ckan"):
            path, _ = paths(site)
            adapter = Mock(platform=site)
            adapter.fetcher.redactor = Redactor()
            adapter.fetcher.log.entries = []
            with patch.object(study, "inspect", return_value=("", [])):
                tools = study.Tools(adapter, "unique", "native")
            def failed(*args):
                adapter.fetcher.log.entries.append(dict(method="GET", purpose="grant-source", sent=True, status=503))
                raise EvidenceError()
            with patch.object(api, "fetch", side_effect=failed), self.assertRaises(EvidenceError):
                tools.run("fetch", {"url":path+api.dataset(site,"unique")}, None)
            self.assertEqual(tools.log.issued, ["http"])
            with patch.object(api, "fetch", return_value={"matches": ["CANARY"]}):
                tools.run("fetch", {"url":path+api.dataset(site,"unique")}, None)
            self.assertEqual(tools.log.issued[-1], "unmatched" if site=="ckan" else "match")

    def test_wrong_route(self):
        adapter = Mock(platform="ckan")
        adapter.fetcher.redactor = Redactor()
        with patch.object(study, "inspect", return_value=("", [])):
            tools = study.Tools(adapter, "unique", "native")
        with patch.object(api, "fetch") as fetch:
            for i, (url, code) in enumerate([("/unknown", "other-route"),
                      (api.CK+"package_show?id=CANARY", "query-or-id"),
                      (api.CK+"package_search?q=x&q=y", "invalid-url")],1):
                result = tools.run("fetch", {"url":url}, None)
                tools.log.not_run(1, i, "refused", result.refusal)
                self.assertEqual(tools.log.issued[-1], code)
            fetch.assert_not_called()
            self.assertFalse(st.describe(st.seal(tools.log.issued))["attempts"])

    def test_stop_survives_bad_log(self):
        adapter = Mock(platform="ckan")
        adapter.fetcher.redactor = Redactor()
        del adapter.fetcher.log
        with patch.object(study, "inspect", return_value=("", [])):
            tools = study.Tools(adapter, "unique", "native")
        url = paths("ckan")[0]+api.dataset("ckan", "unique")
        with patch.object(api, "fetch", side_effect=d.Stopped), \
                patch.object(st, "failure", side_effect=RuntimeError("CANARY")), self.assertRaises(d.Stopped):
            tools.run("fetch", {"url":url}, None)
        self.assertEqual(tools.log.issued, ["uncertain"])

    def test_no_detail(self):
        with patch.object(study, "run", side_effect=RuntimeError("CANARY")):
            r = self.finish(models=["one"], sites=["dkan"], arms=["guided"], workers=1)
        info = r["searchReview"]
        self.assertEqual((info["counts"]["incomplete"], info["counts"]["trialsWithDetail"]), (1, 0))
        self.assertFalse(info["trials"][0]["recorded"])
        self.assertIsNone(info["counts"]["searches"])
        self.assertIsNone(info["counts"]["not_sent"])
        self.assertIn("not recorded", self.api.preview(r["id"])["markdown"])
        d.restore(r)

    def test_limit(self):
        for site in ("ckan", "dkan"):
            adapter = Mock(platform=site)
            adapter.fetcher.redactor = Redactor()
            adapter.fetcher.log.entries = []
            path, _ = paths(site)
            good = ("fetch", dict(url=path+api.dataset(site,"unique")))
            for n in (8, 9):
                proposals = [("fetch", dict(url=path))]*7+[good]*(n-7)
                model = Recording([calls(*proposals), correct()])
                job = dict(model="oss", site=site, case="unique", arm="native")
                with patch.object(study, "connect", return_value=adapter), \
                        patch.object(study, "inspect", return_value=("", study.generate("unique"))), \
                        patch.object(study, "LocalModel", return_value=model), \
                        patch.object(api, "fetch", return_value={"matches": []}):
                    r = study.run(job)
                self.assertEqual(r["searchTrace"]["calls"], ["missing"]*7+["unmatched"])
                self.assertEqual(r["finished"], n == 8)
                self.assertEqual(len(r["events"]), int(n == 8))
                projected = d.project(dict(r, identifier="oss"), job, 1)
                d.validate_cell(projected, 1)

    def test_failed_worker(self):
        def failed(job, **kw):
            kw["issued"].extend(["outside", "uncertain"])
            raise RuntimeError("CANARY")
        with patch.object(study, "run", side_effect=failed):
            record = self.finish(models=["one"], arms=["native"], workers=2)
        self.assertEqual(record["state"], "failed")
        self.assertEqual(record["view"]["rows"], [])
        self.assertEqual(record["error"], d.ERRORS["search"])
        self.assertNotIn("CANARY", json.dumps(record))
        self.assertIn("Incomplete trial", self.api.preview(record["id"])["markdown"])
        stats = record["searchReview"]["counts"]
        self.assertEqual((stats["unknown"],stats["refused"],stats["incomplete"]), (2,2,2))
        d.restore(record)
        view = record["view"]
        for invalid in (None, dict(view["incomplete"][1], site="CANARY"),
                        dict(view["incomplete"][0]), dict(view["incomplete"][1], key="CANARY"),
                        dict(view["incomplete"][1], searchTrace=st.seal(["CANARY"]))):
            partial = [view["incomplete"][0], invalid]
            digest = d.fingerprint(record["settings"], [], partial)
            with self.assertRaises(d.Problem):
                d.restore(dict(record, view=dict(view, incomplete=partial, digest=digest)))
        view["incomplete"][0]["searchTrace"]["calls"][1] = "http"
        with self.assertRaises(d.Problem):
            d.restore(record)


del _Matrix

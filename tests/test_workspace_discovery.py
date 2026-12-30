"""Exercise the authenticated discovery worker without using a real provider or any private fixture."""
import json
import secrets
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import ORIGINS
from opendata_agent_check.discovery import run_discovery as study
from opendata_agent_check.discovery.grant_benchmark import generate
from opendata_agent_check.redact import Redactor
from opendata_agent_check.workspace import discovery as d
from opendata_agent_check.workspace.api import Actions
from opendata_agent_check.workspace.engine import Problem, Workspace, allowed_sites
from .test_grant_discovery import correct
from .model_fake import Recording, calls


def sample(job, **kwargs):
    record = dict(**job, version=1, identifier=kwargs.get("identifier",job["model"]), events=[],
                  answers=[dict(events=0, delivered=False, text="CANARY")]*2, finished=True,
                  reason="manual-review", outcome="ungraded", requests=2, turns=2, gets=0, tool_calls=0,
                  refused=0, refusals=[], seconds=1.2, tokens_in=10, tokens_out=20, estimated=0)
    record["score"] = study.scores(record)
    return record


class Matrix(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sites = allowed_sites([v+"=127.0.0.1" for v in ORIGINS.values()], 9999)
        self.w = Workspace(self.root, self.sites, models=["one","two"])
        self.addCleanup(lambda: self.w.close())
        self.api = Actions(self.w)
        self.config = dict(nonce=secrets.token_hex(16), models=["one","two"], sites=["dkan","ckan"],
                           cases=["unique"], arms=["native","guided","optimized","continuation"],
                           workers=3,timeout=120,consent=True)

    def start(self, **changes):
        return self.api.actions["discover"](**(self.config | changes))["id"]

    def finish(self, **changes):
        key = self.start(**changes)
        self.w.worker.join(6)
        self.assertIsNone(self.w.active)
        return self.api.read(key)["run"]

    def test_scope(self):
        for invalid in ({"sites":["other"]}, {"models":["scripted"]}, {"workers":True}, {"consent":1},
                        {"models":["one","one"]}, {"timeout":720}, {"cases":[]}, {"arms":["bad"]},
                        {"workers":5}, {"models":["unknown"]}, {"arms":["guided","guided"]}, {"consent":False}):
            with self.subTest(invalid=invalid), self.assertRaises(Problem):
                self.start(**invalid)
        self.w.sites = allowed_sites([ORIGINS["dkan"]+"=10.0.0.1"], 9999)
        self.assertEqual(self.api.index()["discovery"]["sites"], [])
        with self.assertRaises(Problem):
            self.start(sites=["dkan"])
        self.assertFalse(self.w.records)

    def test_reply_bounds(self):
        cfg = self.api.index()["discovery"]
        self.assertEqual(tuple(cfg["reply_limits"]), (256, 16384))
        self.assertEqual(cfg["default_reply_tokens"], 4096)
        for invalid in (None, True, 255, 16385, 8192.0, "8192", [], {}):
            with self.subTest(limit=invalid), self.assertRaises(Problem):
                self.start(reply_tokens=invalid)
        self.assertFalse(self.w.records)
        with patch.object(study, "run", side_effect=sample):
            for limit in (256, 16384):
                r = self.finish(nonce=secrets.token_hex(16), reply_tokens=limit, models=["one"],
                                sites=["ckan"], arms=["guided"])
                self.assertEqual(r["settings"]["reply_tokens"], limit)
                d.restore(r)
                r["settings"]["reply_tokens"] = 16385
                r["view"]["digest"] = d.fingerprint(r["settings"], r["view"]["rows"])
                with self.assertRaises(Problem):
                    d.restore(r)

    def test_reply_request(self):
        # Inspect the serialized provider request, including an answer revision.
        adapter = Mock(platform="dkan")
        adapter.fetcher.redactor = Redactor()
        channel = adapter.fetcher.model_channel.return_value
        channel.holds_key.return_value = False
        def response(stop):
            body = json.dumps(dict(model="one", choices=[dict(finish_reason=stop, message=dict(content="CANARY"))],
                                   usage=dict(prompt_tokens=100, completion_tokens=5)))
            return Mock(outcome="answered", body=body.encode(), sent=True)
        channel.post.side_effect = [response("length"), response("stop"), response("length")]
        args = dict(models=["one"], sites=["dkan"], arms=["guided"], workers=1, timeout=240)
        with patch.object(study, "connect", return_value=adapter) as connect, \
             patch.object(study, "inspect", return_value=("", generate("unique"))):
            before = self.finish(**args)
            after = self.finish(**args, nonce=secrets.token_hex(16), baseline=before["id"], reply_tokens=8192)
            with self.assertRaises(Problem):
                self.start(**args, reply_tokens=8192)
        self.assertEqual([json.loads(c.args[0])["max_tokens"] for c in channel.post.call_args_list],
                         [4096, 8192, 8192])
        self.assertTrue(all(c.kwargs["timeout"] == 240 for c in connect.call_args_list))
        self.assertEqual(after["view"]["rows"][0]["reason"], "output-tokens")
        self.assertEqual(after["view"]["rows"][0]["tokens_out"], 10)
        self.assertEqual(after["settings"]["reply_tokens"], 8192)
        self.assertNotIn("CANARY", json.dumps(after))
        self.w.close()
        self.w = Workspace(self.root)
        api = Actions(self.w)
        self.assertEqual(api.read(after["id"])["run"]["settings"]["reply_tokens"], 8192)
        report = api.preview(after["id"], before["id"])["markdown"]
        for term in ("4,096 tokens per reply", "8,192 tokens per reply", "1 length stop", "0 timeouts",
                     "1 shared trial"):
            self.assertIn(term, report)

    def test_legacy_limit(self):
        with patch.object(study, "run", side_effect=sample):
            r = self.finish()
        self.assertEqual(r["settings"].pop("reply_tokens"), 4096)
        r["view"]["digest"] = d.fingerprint(r["settings"], r["view"]["rows"])
        d.restore(r)
        self.assertIn("4,096 tokens per reply", " ".join(d.summary(r)))
        r["settings"]["reply_tokens"] = 8192
        with self.assertRaises(Problem):
            d.restore(r)

    def test_worker(self):
        with patch.object(study, "run", side_effect=sample) as runner:
            run = self.finish()
            self.assertEqual(run["state"],"finished")
            self.assertEqual(self.start(),run["id"])
            with self.assertRaises(Problem):
                self.start(timeout=60)
            self.assertEqual(runner.call_count,16)
            self.assertEqual([x.kwargs["identifier"] for x in runner.call_args_list],["one"]*8+["two"]*8)
            self.assertTrue(all(x.kwargs["until"] and x.kwargs["connection"]["timeout"]==120 for x in runner.call_args_list))
            self.assertNotIn("CANARY",json.dumps(run))
            self.assertNotIn("CANARY",(self.root/(run["id"]+".json")).read_text())
            self.assertNotIn("consent",run["settings"])
            self.assertEqual(len(run["view"]["rows"]),16)
            self.assertTrue(run["view"]["complete"])
            self.assertEqual({r["parallel"] for r in run["view"]["rows"]},{2,3})
            other=self.finish(nonce=secrets.token_hex(16),models=["two"],baseline=run["id"],workers=1)
        delta=self.api.read(other["id"],run["id"])["delta"]
        self.assertEqual(delta,dict(count=8,gained=0,lost=0))
        saved=self.api.preview(other["id"],run["id"],persist=True)
        report=self.api.report(saved["id"])["html"]
        self.assertIn("8 shared trials",report)
        self.assertNotIn("CANARY",report)
        for platform in ("DKAN","CKAN"):
            self.assertIn(f"- Model 1 · {platform} · ",report)
            self.assertNotIn(f"- two · {platform} · ",report)
        self.w.close()
        self.w=Workspace(self.root)
        self.assertEqual(Actions(self.w).read(run["id"])["run"]["view"],run["view"])
        Actions(self.w).remove(other["id"])
        self.assertNotIn(other["id"],self.w.records)

    def test_stop(self):
        started, release = threading.Event(), threading.Event()
        def held(job, **kw):
            kw["progress"](1,True,100,False,0)
            started.set()
            release.wait(5)
            return sample(job,**kw)
        with patch.object(study,"run",side_effect=held) as runner, patch.object(d,"trial",wraps=d.trial) as submissions:
            key=self.start(workers=1)
            try:
                self.assertTrue(started.wait(4))
                r=self.api.read(key)["run"]
                self.assertEqual(len(r["view"]["running"]),1)
                self.assertEqual(r["view"]["running"][0]["covered"],100)
                self.assertEqual(self.api.read(key,cursor=r["seq"])["state"],"running")
                self.w.stop(key)
                with self.assertRaises(Problem):
                    self.start(nonce=secrets.token_hex(16))
            finally:
                release.set()
            self.w.worker.join(6)
            self.assertEqual(runner.call_count,1)
            self.assertEqual(submissions.call_count,1)
            self.assertEqual(self.w.lookup(key)["state"],"stopped")
            self.assertFalse(self.w.lookup(key)["view"]["complete"])

    def test_restore_and_failure(self):
        with patch.object(study,"run",side_effect=RuntimeError("CANARY")):
            r=self.finish()
        self.assertEqual(r["state"],"failed")
        self.assertNotIn("CANARY",json.dumps(r))
        with patch.object(study,"run",side_effect=sample):
            record=self.finish(nonce=secrets.token_hex(16))
        view=record["view"]
        view["rows"][0]["seconds"]=10
        with self.assertRaises(Problem):
            d.restore(record)
        view["rows"][0]["seconds"]=1.2
        view["rows"][0]["secret"]="CANARY"
        view["digest"]=d.fingerprint(record["settings"],view["rows"])
        with self.assertRaises(Problem):
            d.restore(record)

    def test_import(self):
        folder=self.root/"study"
        for m,identifier in study.MODELS.items():
            (folder/m).mkdir(parents=True)
            for i,j in enumerate(study.schedule(m),1):
                trial=sample(j,identifier=identifier)
                trial["extra"]="CANARY"
                (folder/m/f"{i:03}.json").write_text(json.dumps(trial))
        follow=folder/"serial-guided"/"qwen"
        follow.mkdir(parents=True)
        for i,j in study.batch("qwen","serial-guided")[1]:
            (follow/f"{i:03}.json").write_text(json.dumps(sample(j,identifier=study.MODELS["qwen"])))
        d.archive(self.w,folder)
        run,serial=self.api.index()["runs"]
        self.assertEqual(serial["settings"]["baseline"],run["id"])
        self.assertEqual(self.api.read(serial["id"],run["id"])["delta"]["count"],12)
        self.assertTrue(run["imported"])
        self.assertNotIn("reply_tokens", serial["settings"])
        self.assertEqual(d.reply_limit(serial["settings"]), 4096)
        self.assertEqual(len(self.api.read(run["id"])["run"]["view"]["rows"]),180)
        self.assertNotIn("CANARY",json.dumps(self.w.records))
        with self.assertRaises(Problem):
            self.api.remove(run["id"])
        first=folder/"gemma"/"001.json"
        first.rename(folder/"other")
        first.symlink_to(folder/"other")
        with self.assertRaises(OSError):
            d.read_trial(folder,["gemma","001.json"],next(study.schedule("gemma")))
        (folder/"alias").symlink_to(folder/"gemma")
        with self.assertRaises(OSError):
            d.read_trial(folder,["alias","002.json"],list(study.schedule("gemma"))[1])

    def test_model_errors(self):
        channel=Mock()
        channel.holds_key.return_value=False
        adapter=Mock()
        adapter.fetcher.redactor=Redactor()
        adapter.fetcher.model_channel.return_value=channel
        for name,stop in (("wrong","stop"),("one","content_filter")):
            body=json.dumps(dict(model=name,choices=[dict(finish_reason=stop,message=dict(content="CANARY"))])).encode()
            channel.post.return_value=Mock(outcome="answered",body=body,sent=True)
            with patch.object(study,"connect",return_value=adapter),patch.object(study,"inspect",return_value=("",generate("unique"))):
                r=self.finish(nonce=secrets.token_hex(16),models=["one"],sites=["dkan"],arms=["native"])
            self.assertEqual(r["view"]["rows"][0]["reason"],"malformed")
            self.assertEqual(r["view"]["rows"][0]["requests"],1)
            self.assertNotIn("CANARY",json.dumps(r))
            d.restore(r)

    def test_verified(self):
        from opendata_agent_check.discovery import discovery_api as api
        site="ckan"
        rid=study.table(site,"unique")
        replies=[calls(("fetch",dict(url=api.CK+"package_show?id=portalscope-v1-01"))),
                 calls(("duplicate_amounts",dict(table_id=rid))),correct()]
        adapter=Mock(platform=site)
        adapter.fetcher.redactor=Redactor()
        with patch.object(study,"connect",return_value=adapter), patch.object(study,"inspect",return_value=("",generate("unique"))), \
             patch.object(study,"LocalModel",side_effect=lambda *a,**k:Recording(replies)), \
             patch.object(api,"fetch",return_value={"resources":[{"id":rid}]}):
            run=self.finish(sites=[site],arms=["optimized"])
        self.assertEqual(run["state"],"finished")
        self.assertEqual(len(run["view"]["rows"]),2)
        for row in run["view"]["rows"]:
            self.assertTrue(row["passed"] and row["evidence"])
            self.assertEqual(row["path"],[{"kind":"table"},{"kind":"summary"}])
            self.assertNotIn(rid,json.dumps(row))
        d.restore(run)

    def test_links(self):
        with patch.object(study, "run", side_effect=sample):
            before=self.finish(arms=["guided","optimized"])
            after=self.finish(arms=["continuation"],nonce=secrets.token_hex(16))
        diff=self.api.read(after["id"],before["id"])["delta"]
        self.assertTrue(diff["linkBaseline"])
        self.assertEqual(diff["count"],4)
        self.assertIn("original guided",self.api.preview(after["id"],before["id"])["markdown"])

    def test_deadline(self):
        def timeout(job,**kw):
            row=sample(job,**kw)
            row.update(reason="time",outcome="limit",answers=[],finished=False,turns=0,requests=0)
            row["score"]=study.scores(row)
            return row
        with patch.object(study,"run",side_effect=timeout):
            r=self.finish(models=["one"],sites=["ckan"],arms=["guided"])
        self.assertIn("1 timeout ·", self.api.preview(r["id"])["markdown"])

    def test_reopen_usage(self):
        def high(job,**kw):
            return dict(sample(job,**kw),tokens_in=1000000009)
        with patch.object(study,"run",side_effect=high):
            r=self.finish(models=["one"],sites=["ckan"],arms=["native"])
        self.assertEqual(r["state"],"finished")
        d.restore(r)
        with patch.object(d,"trial",return_value={"private":"CANARY"}):
            r=self.finish(nonce=secrets.token_hex(16))
        self.assertEqual(r["state"],"failed")
        self.assertNotIn("CANARY",json.dumps(r))
        d.restore(r)

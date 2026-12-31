"""Offline access to discovery records after retirement of the live workflow."""
import json
import tempfile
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

    def snapshot(self, **changes):
        config = dict(models=["one"], sites=["dkan"], cases=["unique"], arms=["guided"],
                      workers=1, timeout=120)
        settings = d.settings(**(config | changes))
        rows = [d.project(sample(job), job, 1) for job in d.jobs(settings)]
        return dict(settings=settings, view=d.snapshot(settings, rows, []), state="finished")

    def test_scope(self):
        for invalid in ({"sites": ["other"]}, {"models": ["scripted"]}, {"workers": True},
                        {"models": ["one", "one"]}, {"timeout": 720}, {"cases": []},
                        {"workers": 5}, {"arms": ["guided", "guided"]}):
            with self.subTest(invalid=invalid), self.assertRaises(Problem):
                self.snapshot(**invalid)

    def test_reply_bounds(self):
        for limit in (256, 16384):
            record = self.snapshot(reply_tokens=limit)
            d.restore(record)
            self.assertEqual(record["settings"]["reply_tokens"], limit)
        for invalid in (None, True, 255, 16385, 8192.0, "8192", [], {}):
            record = self.snapshot()
            record["settings"]["reply_tokens"] = invalid
            record["view"]["digest"] = d.fingerprint(record["settings"], record["view"]["rows"])
            with self.subTest(limit=invalid), self.assertRaises(Problem):
                d.restore(record)

    def test_legacy_limit(self):
        record = self.snapshot()
        self.assertEqual(record["settings"].pop("reply_tokens"), 4096)
        record["view"]["digest"] = d.fingerprint(record["settings"], record["view"]["rows"])
        d.restore(record)
        self.assertNotIn("reply_tokens", record["settings"])
        self.assertIn("4,096 tokens per reply", " ".join(d.summary(record)))
        record["settings"]["reply_tokens"] = 8192
        with self.assertRaises(Problem):
            d.restore(record)

    def test_restore_and_failure(self):
        record = self.snapshot()
        row = record["view"]["rows"][0]
        row["seconds"] += 1
        with self.assertRaises(Problem):
            d.restore(record)
        row["secret"] = "CANARY"
        record["view"] = d.snapshot(record["settings"], [row], [])
        with self.assertRaises(Problem):
            d.restore(record)

    def test_reopen_usage(self):
        record = self.snapshot()
        row = record["view"]["rows"][0]
        row["tokens_in"] = 1_000_000_009
        record["view"] = d.snapshot(record["settings"], [row], [])
        d.restore(record)
        row["tokens_in"] = 12_000_000_001
        record["view"] = d.snapshot(record["settings"], [row], [])
        with self.assertRaises(Problem):
            d.restore(record)

    def test_projection(self):
        record = self.snapshot(models=["first-model", "second-model"])
        self.assertNotIn("CANARY", json.dumps(record))
        d.restore(record)
        lines = " ".join(d.summary(record))
        self.assertIn("Model 1", lines)
        self.assertIn("Model 2", lines)
        self.assertNotIn("first-model", lines)

    def test_links(self):
        before = self.snapshot(arms=["guided", "optimized"])["view"]["rows"]
        after = self.snapshot(arms=["continuation"])["view"]["rows"]
        self.assertEqual(d.paired(before, after)["count"], 0)
        self.assertEqual(d.paired(before, after, link_baseline=True)["count"], 1)
        self.assertEqual(d.paired(before[1:], before)["count"], 1)

    def test_deadline(self):
        record = self.snapshot()
        row = record["view"]["rows"][0]
        row.update(reason="time", finished=False)
        record["view"] = d.snapshot(record["settings"], [row], [])
        d.restore(record)
        self.assertIn("1 timeout ·", " ".join(d.summary(record)))

    def simulated_reply(self, *replies, limit=4096):
        # Exercise the original protocol adapter in memory. No workspace job or provider.
        record = self.snapshot(reply_tokens=limit)
        settings = record["settings"]
        job = next(d.jobs(settings))
        adapter = Mock(platform="dkan")
        adapter.fetcher.redactor = Redactor()
        channel = adapter.fetcher.model_channel.return_value
        channel.holds_key.return_value = False

        def response(name, stop):
            body = json.dumps(dict(model=name, choices=[dict(finish_reason=stop, message=dict(content="CANARY"))],
                                   usage=dict(prompt_tokens=100, completion_tokens=5)))
            return Mock(outcome="answered", body=body.encode(), sent=True)

        channel.post.side_effect = [response(*reply) for reply in replies]
        with patch.object(study, "connect", return_value=adapter), patch.object(
                study, "inspect", return_value=("", generate("unique"))):
            raw = study.run(job, identifier=job["model"], reply_tokens=d.reply_limit(settings))
        self.assertEqual([json.loads(c.args[0])["max_tokens"] for c in channel.post.call_args_list],
                         [limit] * len(replies))
        record["view"] = d.snapshot(settings, [d.project(raw, job, 1)], [])
        self.assertNotIn("CANARY", json.dumps(record))
        d.restore(record)
        return record

    def test_reply_request(self):
        self.simulated_reply(("one", "length"))
        record = self.simulated_reply(("one", "stop"), ("one", "length"), limit=8192)
        row = record["view"]["rows"][0]
        self.assertEqual(row["reason"], "output-tokens")
        self.assertEqual(row["tokens_out"], 10)
        lines = " ".join(d.summary(record))
        for term in ("8,192 tokens per reply", "1 length stop", "0 timeouts"):
            self.assertIn(term, lines)

    def test_model_errors(self):
        for name, stop in (("wrong", "stop"), ("one", "content_filter")):
            record = self.simulated_reply((name, stop))
            self.assertEqual(record["view"]["rows"][0]["reason"], "malformed")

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
        self.assertIn("4,096 tokens per reply", self.api.preview(serial["id"])["markdown"])
        from opendata_agent_check.workspace import studies
        with self.assertRaisesRegex(Problem, "read-only"):
            studies.export(self.w, serial["id"])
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

"""Guidance evidence at capture, import and export. Scripted loopback or in-memory only."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from opendata_agent_check import observatory, tracepage
from opendata_agent_check.observatory import guidance
from opendata_agent_check.tasks import visibility
from opendata_agent_check.redact import Redactor

from . import ckan_guidance as pilot, guidance_demo, test_task_command as commands
from .test_cli import run
from .test_observatory import payload


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.root = Path(folder.name) / "probe"
        pilot.experiment(cls.root)

    def read(self, where):
        return observatory.project(None, self.root / where, True)["tasks"]

    def test_grant_boundary_and_totals(self):
        for where, expected in (("dictionary/direct", ["in-time", "in-time"]),
                                ("dictionary/large-page", ["cut", "late"]),
                                ("baseline/direct", ["control", "control"]),
                                ("description/direct", ["unknown", "unknown"])):
            view = self.read(where)
            self.assertEqual([r["stages"]["delivery"]["status"] for r in view["rows"]], expected)
            self.assertEqual([r["stages"]["discovery"]["label"] for r in view["rows"]], ["ID supplied"] * 2)
        final = self.read("dictionary/large-page")["rows"][1]["stages"]["interpretation"]
        self.assertEqual(final, dict(label="declined", detail="Declined on turn 3.", call=None))
        out = self.root / "observatory.html"
        code, stdout, err = run(["observe", "--tasks", str(self.root / "dictionary/direct"),
                                  "--include-trace", "--out", str(out)])
        self.assertEqual(code, 0, err)
        page = out.read_text()
        tasks = payload(page)["tasks"]
        first = tasks["rows"][0]["replay"]["calls"][0]
        self.assertIn("[truncated]", first["data"])
        self.assertGreater(first["observation"]["start"], 4000)
        self.assertNotIn(pilot.NOTE, json.dumps(first["observation"]))
        self.assertEqual(tasks["rows"][1]["stages"]["interpretation"]["detail"], "Distinct query on turn 2.")
        for t in tasks["totals"]:
            self.assertEqual((t["timely"], t["unknown"], t["correct"], t["completed"], t["scheduled"]), (1, 0, 0, 1, 1))
            self.assertIn(guidance.summary(t), stdout)
            self.assertIn(guidance.summary(t), page.split("</noscript>")[0])
        self.assertIn("Private export", err)

    def test_bad_or_missing_evidence(self):
        source = self.root / "dictionary/direct"
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)
            for file in ("results.json", "trace.jsonl"):
                (dest / file).write_bytes((source / file).read_bytes())
            self.assertEqual(self.read(dest)["totals"][0]["unknown"], 1)
            log = dest / "requests.jsonl"
            original = (source / "requests.jsonl").read_bytes()
            log.write_bytes(original + b" ")
            with self.assertRaises(tracepage.TraceError):
                self.read(dest)
            for change in ("absent", "bool", "version", "text", "purpose", "condition", "outcome", "sent", "distinct", "order"):
                events = list(map(json.loads, (source / "trace.jsonl").read_text().splitlines()))
                call = next(e for e in events if "observation" in e)
                requests = list(map(json.loads, original.splitlines()))
                if change == "order":
                    a, b = [e for e in events if e.get("trial") == 2 and "observation" in e]
                    a["requests"], b["requests"] = b["requests"], a["requests"]
                elif change == "distinct":
                    call["observation"]["distinct"] = True
                elif change == "absent":
                    del call["observation"]
                elif change == "bool":
                    call["observation"].update(start=True, end=80)
                elif change == "text":
                    call["observation"]["phrase"] = "PRIVATE"
                elif change == "version":
                    events[0]["tracking"]["version"] = True
                else:
                    requests[call["requests"][0]-1][change] = False if change == "sent" else "grader"
                log.write_text("".join(json.dumps(r)+"\n" for r in requests))
                events[0]["requests_sha256"] = hashlib.sha256(log.read_bytes()).hexdigest()
                (dest / "trace.jsonl").write_text("".join(json.dumps(e)+"\n" for e in events))
                with self.subTest(change=change), self.assertRaises(tracepage.TraceError):
                    self.read(dest)

    def test_legacy_and_summary(self):
        source = self.root / "dictionary/direct"
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)
            for file in ("results.json", "requests.jsonl"):
                (dest / file).write_bytes((source / file).read_bytes())
            events = list(map(json.loads, (source / "trace.jsonl").read_text().splitlines()))
            for e in events:
                e.pop("observation", None)
                e.pop("tracking", None)
            (dest / "trace.jsonl").write_text("".join(json.dumps(e)+"\n" for e in events))
            view = self.read(dest)
            self.assertEqual(view["rows"][1]["stages"]["delivery"]["label"], "Guidance visibility unknown")
            self.assertNotIn("Distinct query", view["rows"][1]["stages"]["interpretation"]["detail"])
            self.assertEqual(observatory.project(None, dest)["tasks"]["totals"][0]["unknown"], 1)


class Cases(unittest.TestCase):
    def test_timing_dispatch_and_uncertainty(self):
        row = dict(recordedTurns=3, outcome="wrong", reason=None)
        track = dict(source="table", control=False)
        call = dict(number=1, route="table", turn=1, shown=True, observation=dict(match="located", end=20, kept=20))

        def status(calls, turn=2, partial=False):
            return guidance.delivery(row, track, calls, dict(turn=turn), partial, {})["status"]

        self.assertEqual(status([call]), "in-time")
        self.assertEqual(status([call], 1), "late")
        self.assertEqual(status([dict(call, observation={}), dict(call, number=2)]), "in-time")
        self.assertEqual(status([dict(call, observation={}), dict(call, number=2)], 1), "unknown")
        self.assertEqual(status([dict(call, turn=3)]), "unknown")
        self.assertEqual(status([dict(call, shown=False)], partial=True), "unknown")
        row.update(outcome="limit", reason="data")
        self.assertEqual(status([dict(call, shown=False)]), "unsent")
        row.update(reason="time")
        self.assertEqual(status([dict(call, shown=False)]), "unknown")
        row.update(outcome="provider-error", reason="network")
        self.assertEqual(guidance.dispatch(row, dict(call, shown=False), False), "unknown")
        self.assertEqual(guidance.dispatch(row, dict(call, turn=3), False), "unconfirmed")
        self.assertEqual(status([dict(call, shown=False)]), "unknown")

    def test_scope_and_ambiguity(self):
        phrase = 'Choose "amount" in the filter.'
        spec = dict(source="table", phrase=phrase)
        self.assertEqual(visibility.configuration(json.dumps(spec).encode()), spec)
        for bad in [dict(spec, control=True), dict(spec, phrase="tiny"), dict(spec, source="elsewhere")]:
            self.assertIsNone(visibility.configuration(json.dumps(bad).encode()))
        tracker = visibility.Tracker(spec, "ckan", "/data")
        path = "/data/api/3/action/datastore_search?distinct=true&distinct=false"
        request = dict(purpose="task-fetch", condition="fetch", sent=True, trial=1, status=200, url=path, outcome="response")
        def observe(text):
            return tracker.observe(dict(trial=1, turn=1, call=1), SimpleNamespace(name="fetch", arguments=dict(url=path)),
                                   SimpleNamespace(data=text, error=False, note="text/plain"), [request], "fetch", Redactor())
        tracker.begin([("table_id", "grants"), ("column", "amount")])
        url = "/data/api/3/action/datastore_search?resource_id=grants&fields=amount&distinct=true"
        self.assertTrue(visibility.target(url, "/data", tracker.fields)[0])
        for other in (url.replace("grants", "visits"), url.replace("amount", "city"), url+"&distinct=false"):
            self.assertFalse(visibility.target(other, "/data", tracker.fields)[0])
        self.assertFalse(observe(phrase)["distinct"])
        self.assertEqual(observe(phrase)["match"], "located")
        self.assertEqual(observe(phrase * 2)["match"], "ambiguous")
        self.assertEqual(observe("REDACTED")["match"], "masked")
        self.assertEqual(observe("other text")["match"], "absent")
        self.assertIsNone(visibility.route(path, "dkan", "/data"))
        self.assertIsNone(visibility.route(path, "ckan", ""))
        self.assertEqual(visibility.route("/data/api/1/datastore/query/key", "dkan", "/data"), "table")
        self.assertEqual(guidance.discovery(dict(fields=[dict(label="datasets", value="[id]")]), [])["label"],
                         "ID supplied")
        self.assertEqual(guidance.discovery(dict(fields=[]), [dict(number=1, state="refused")])["label"],
                         "Call blocked")

    def test_walkthrough(self):
        with tempfile.TemporaryDirectory() as folder:
            page = guidance_demo.demo(Path(folder) / "demo")
            rows = payload(page.read_text())["tasks"]["rows"]
            self.assertEqual({(r["question"], r["condition"], r["stages"]["delivery"]["status"], r["outcome"])
                              for r in rows}, {(0, "fetch", "cut", "correct"), (0, "fetch-guided", "in-time", "correct"),
                                               (1, "fetch", "late", "wrong"), (1, "fetch-guided", "in-time", "correct")})

    def test_search_then_dataset_wrong_and_control(self):
        site = commands.Command("setUp")
        site.setUp()
        self.addCleanup(site.doCleanups)
        match = dict(id=commands.TASK_DATASETS[0]["id"], name="stations")
        site.start("ckan", routes={"/api/3/action/package_search": commands.fixtures.route(
            lambda query: commands.fixtures._ckan_ok(dict(results=[match])))})
        config = site.dir / "example.json"
        question = site.questions([{}], generated=False)
        search = dict(name="fetch", arguments=dict(url="/api/3/action/package_search?q=stations"))
        show = dict(name="fetch", arguments=dict(url="/api/3/action/package_show?id=" + commands.TASK_DATASETS[0]["id"]))
        for n, (steps, answer) in enumerate([([[search], [show]], "red"), ([[search, show]], "blue")]):
            config.write_text(json.dumps(dict(source="dataset", **(dict(control=True) if n else dict(phrase="Stations and readings.")))))
            script = site.script(dict(commands.SCRIPT, default=[dict(calls=c) for c in steps]+[dict(answer=answer)]))
            out = site.dir / str(n)
            args = ["--provider", "scripted", "--model", script, "--track-guidance", str(config), "--conditions", "fetch"]
            self.assertEqual(site.tasks(*args, questions=question, out=out), 2)
            self.assertEqual(site.tasks(*args, "--trace", questions=question, out=out), 0, site.stderr)
            stages = observatory.project(None, out, True)["tasks"]["rows"][0]["stages"]
            self.assertEqual(stages["discovery"]["label"], "Search attempted" if n else "Search → dataset")
            self.assertEqual(stages["delivery"]["status"], "control" if n else "in-time")
            self.assertEqual(stages["interpretation"]["label"], "correct" if n else "wrong")

"""Same-run access comparison and bounded private trace handling."""
import json
import unittest

from opendata_agent_check import access, observatory

from . import test_task_command as commands
from .test_cli import run


class Access(unittest.TestCase):
    def setUp(self):
        self.questions = [{"status": s} for s in ("asked", "asked", "stale", "asked")]
        self.methods = dict.fromkeys(("fetch", "fetch-guided", "mcp"), True)
        self.rows = []
        for method, outcomes in zip(self.methods, (
                ["correct", "wrong", "correct", "limit"],
                ["wrong", "correct", "ungraded", "correct"],
                ["no-answer", "correct", "correct", "skipped"])):
            self.rows.extend(dict(question=i//2, attempt=i%2+1, condition=method, outcome=result)
                             for i, result in enumerate(outcomes))
            self.rows.extend(dict(question=3, attempt=n, condition=method, outcome="ungraded") for n in (1, 2))

    def summary(self):
        return access.summarize(self.questions, 2, self.methods, self.rows, scripted=False, manual={3})

    def test_common(self):
        s = self.summary()
        self.assertEqual((s["matched"], s["planned"], s["manual"]), (2, 6, 2))
        a, b, c = s["methods"]
        for m in (a, b, c):
            self.assertEqual(sum(m[k] for k in ("completed", "unavailable", "unadmitted", "cut", "skipped", "ungraded")), 6)
            self.assertEqual((m["correct"], m["delivery"]["unknown"]), (1, 2))
        self.assertEqual((a["cut"], b["ungraded"], c["skipped"], c["no_answer"]), (1, 1, 1, 1))
        self.assertEqual([m["outside_correct"] for m in (a, b, c)], [1, 1, 1])
        self.assertEqual((b["gained"], b["lost"], b["tied"]), (1, 1, 0))
        self.assertEqual((c["gained"], c["lost"], c["tied"]), (1, 1, 0))

    def test_unavailable(self):
        self.methods["mcp"] = False
        self.rows = self.rows[:12]
        s = self.summary()
        self.assertEqual(s["matched"], 0)
        self.assertEqual(s["methods"][2]["unavailable"], 4)
        self.assertTrue(all("gained" not in m and "correct" not in m for m in s["methods"]))
        self.assertIn("Scores withheld", " ".join(access.describe(s)))
        del self.methods["mcp"]
        self.assertEqual(self.summary()["matched"], 2)

    def test_invalid(self):
        for change in (dict(attempt=3), dict(question=2), dict(attempt=2), dict(condition="private"),
                       dict(question=False), dict(attempt=True)):
            original = self.rows[0]
            self.rows[0] = dict(original, **change)
            with self.assertRaises(ValueError):
                self.summary()
            self.rows[0] = original
        self.rows.pop()
        with self.assertRaises(ValueError):
            self.summary()

    def test_delivery(self):
        call = dict(state="ran", shown=True, turn=1, data="PRIVATE", error=False)
        row = dict(replay=dict(calls=[call]), turns=2)
        self.assertEqual(access.delivery(row), "sent")
        call["error"] = True
        self.assertEqual(access.delivery(row), "none")
        call.update(error=False, data=None)
        self.assertEqual(access.delivery(row), "none")
        call["data"] = "PRIVATE"
        row["turns"] = 1
        self.assertEqual(access.delivery(row), "unknown")
        call["shown"] = False
        self.assertEqual(access.delivery(row), "returned_only")
        row["replay"]["cut"] = True
        self.assertEqual(access.delivery(row), "unknown")

    def test_workspace_incomplete(self):
        from opendata_agent_check.workspace import calculation, experiments
        rows = [dict(question="q", attempt=1, condition=m, outcome="correct", turns=1, tool_calls=0)
                for m in ("fetch", "fetch-guided")]
        tasks = dict(admission=[dict(id="q", status="asked")], trials=rows, skipped=[],
                     conditions={t["condition"]: dict(available=True) for t in rows})
        settings = dict(conditions=list(tasks["conditions"]), attempts=1, model="scripted")
        path = dict(trial=1, number=1, attempt=1, condition="fetch", turns=1)
        view = dict(tasks=tasks, questions=[dict(id="q")], journeys=[path, None])
        record = dict(view=view, settings=settings, state="running")
        self.assertIsNone(experiments.access_summary(record))
        record["state"] = "finished"
        self.assertEqual([m["delivery"]["unknown"] for m in experiments.access_summary(record)["methods"]], [1, 1])
        settings["evidence"] = calculation.CHALLENGES[0]
        self.assertIsNone(experiments.access_summary(record))
        settings.pop("evidence")
        rows[0]["question"] = "unknown"
        self.assertIsNone(experiments.access_summary(record))

    def test_changed_evidence(self):
        s = self.summary()
        self.assertEqual(s["version"], 2)
        self.assertEqual([(c["question"], c["attempt"], c["method"], c["movement"]) for c in s["changes"]],
                         [(1, 1, "fetch-guided", "lost"), (1, 1, "mcp", "lost"),
                          (1, 2, "fetch-guided", "gained"), (1, 2, "mcp", "gained")])
        self.assertEqual(s["changes"][1]["alternative"]["outcome"], "no-answer")
        self.rows[0]["outcome"] = "wrong"
        self.rows[3]["reason"] = "output-tokens"
        self.rows[3]["question_text"] = "PRIVATE"
        self.rows[6].update(outcome="limit", reason="PRIVATE")
        self.assertEqual(self.summary()["methods"][1]["stops"], {"other": 1})
        self.rows[6].update(outcome="wrong")
        s = self.summary()
        self.assertEqual(s["methods"][0]["stops"], {"output-tokens": 1})
        self.assertEqual(s["changes"][0]["movement"], "tied")
        self.assertEqual(len(s["changes"]), 3)
        self.assertNotIn("PRIVATE", str(s))
        self.assertIn("wrong → no-answer · 1 changed", " ".join(access.describe(s)))
        self.assertNotIn("Q1", " ".join(access.describe(s)))
        self.assertIn("Q1 · Attempt 2 · Guided gained", " ".join(access.inspect(s)))

    def test_subset(self):
        self.methods.pop("fetch")
        self.rows = self.rows[6:]
        self.assertEqual(self.summary()["changes"], [])
        self.methods["mcp"] = False
        self.rows = self.rows[:6]
        self.assertEqual(self.summary()["changes"], [])

    def test_preview(self):
        facts = dict(state="measured", scope="page", length=91, kept=70, rows=3, rows_kept=2,
                     total_status="missing", values=2, values_kept=1, nulls=1, missing=0, offset=10)
        call = dict(state="ran", name="fetch", requests=[2], turn=1, shown=True, error=False,
                    data="PRIVATE")
        header = dict(version=1, column=True, field_limit=70)
        r = self.rows[0]
        r.update(replay=dict(calls=[call], guidance=True), turns=2)
        def side():
            call["measurement"] = access.measured(facts, header, call["requests"])
            return self.summary()["changes"][0]["direct"]
        preview = side()["previews"][0]
        self.assertEqual(preview, dict(call=1, tool="fetch", rows=3, rows_kept=2, clipped=True,
                                       scope="page", values=2, values_kept=1, offset=10))
        self.assertTrue(side()["guidance"])
        self.assertIn("1/2 tracked values", " ".join(access.inspect(self.summary())))
        facts["unexpected"] = "PRIVATE"
        self.assertNotIn("rows", side()["previews"][0])
        del facts["unexpected"]
        call["name"] = "PRIVATE"
        self.assertEqual(side()["previews"], [dict(call=1, tool="other")])
        self.assertNotIn("PRIVATE", str(self.summary()))
        call["name"] = "fetch"
        for key, bad in (("shown", False), ("turn", 2), ("error", True), ("data", None)):
            original = call[key]
            call[key] = bad
            self.assertEqual(side()["previews"], [])
            call[key] = original
        r["replay"]["cut"] = True
        self.assertEqual(side(), dict(outcome="correct", delivery="unknown", previews=[]))

    def test_bound_journey(self):
        from opendata_agent_check.workspace import experiments
        rows = [dict(question="q", attempt=1, condition=m, outcome=o, turns=2, tool_calls=1)
                for m, o in (("fetch", "wrong"), ("fetch-guided", "correct"))]
        tasks = dict(admission=[dict(id="q", status="asked")], trials=rows, skipped=[],
                     conditions={t["condition"]: dict(available=True) for t in rows})
        settings = dict(conditions=list(tasks["conditions"]), attempts=1, model="scripted")
        call = dict(trial=2, call=1, tool="fetch", requests=[2], state="returned", turn=1, shown=True,
                    data=True, chars=91, clipped=False, coverage=dict(state="measured", scope="page",
                    length=91, kept=91, rows=3, rows_kept=3, total_status="missing"))
        path = dict(trial=2, number=1, attempt=1, condition="fetch-guided", turns=2,
                    sent=True, guidance="adapter", calls=[call],
                    coverageHeader=dict(version=1, column=False, field_limit=20000))
        view = dict(tasks=tasks, questions=[dict(id="q")], journeys=[None, path])
        record = dict(view=view, settings=settings, state="finished")
        def changed():
            return experiments.access_summary(record)["changes"][0]["alternative"]
        self.assertEqual(changed()["previews"][0]["rows_kept"], 3)
        self.assertTrue(changed()["guidance"])
        call["clipped"] = True
        self.assertNotIn("rows", changed()["previews"][0])
        call["clipped"] = False
        header = path.pop("coverageHeader")
        self.assertNotIn("rows", changed()["previews"][0])
        path["coverageHeader"] = header
        path["cut"] = True
        self.assertEqual(changed()["delivery"], "unknown")
        path.pop("cut")
        call["trial"] = 1
        self.assertEqual(changed()["delivery"], "unknown")
        call.update(trial=2, call=2)
        self.assertEqual(changed()["delivery"], "unknown")
        rows[1]["replay"] = dict(calls=[], guidance="PRIVATE")
        self.assertEqual(changed()["delivery"], "unknown")

    def test_recorded_pages(self):
        from .test_data_visibility import Replay
        for platform in ("dkan", "ckan"):
            case = Replay("test_tracking_parity")
            self.addCleanup(case.doCleanups)
            portal = case.site(platform)
            case.play(portal, "tracked", [10, 500], *case.options(portal))
            tasks = observatory.project(task_dir=portal.dir/"tracked", include_trace=True)["tasks"]
            row = tasks["rows"][0]
            self.assertNotIn("coverage", row["replay"]["calls"][0])
            first, second = access._side(row)["previews"]
            self.assertEqual((first["values_kept"], first["rows_kept"], first["clipped"]), (10, 10, False))
            self.assertEqual((second["values_kept"], second["rows"], second["clipped"]),
                             (113 if platform == "dkan" else 112, 202, True))
            self.assertNotIn("amount_usd", str(access._side(row)))

    def test_timeout(self):
        self.rows[3].update(outcome="provider-error", reason="timeout")
        s = self.summary()
        self.assertEqual(s["methods"][0]["stops"], {"timeout": 1})
        for method in s["methods"]:
            self.assertEqual(method["cut"], sum(method["stops"].values()))
        self.assertEqual(s["matched"], 2)
        self.assertNotIn("changes", access.counts_only(s))

    def test_recordings(self):
        for platform in ("dkan", "ckan"):
            site = commands.Command("setUp")
            site.setUp()
            self.addCleanup(site.doCleanups)
            site.start(platform)
            self.assertEqual(site.tasks("--provider", "scripted", "--model", site.script(), "--trace", *site.mcp), 0)
            args = ["access", str(site.out), "--json"]
            code, out, err = run(args)
            self.assertEqual((code, err), (0, ""))
            summary = json.loads(out)
            self.assertTrue(summary["scripted"])
            self.assertGreater(summary["matched"], 0)
            self.assertEqual([r["method"] for r in summary["methods"]], list(access.LABELS))
            self.assertEqual(summary["methods"][2]["delivery"]["unknown"], summary["matched"])
            saved = site.out / "results.json"
            self.assertEqual(json.loads(run(["access", str(saved), "--json"])[1]), summary)
            traced = json.loads(run(args + ["--trace", "--details"])[1])
            self.assertEqual(traced, observatory.project(task_dir=site.out, include_trace=True)["tasks"]["access"])
            self.assertEqual(traced["methods"][2]["delivery"]["none"], summary["matched"])
            self.assertNotIn(site.base, str(traced))
            self.assertIn("MCP on", run(args[:2])[1])
            saved.write_bytes(saved.read_bytes() + b" ")
            self.assertEqual(run(args + ["--trace"])[:2], (2, ""))
            self.assertEqual(json.loads(run(args)[1]), summary)
            doc = json.loads(saved.read_text())
            doc["tasks"]["questions"][0]["status"] = "stale"
            saved.write_text(json.dumps(doc))
            self.assertTrue(observatory.project(task_dir=site.out)["tasks"]["accessUnavailable"])
            self.assertEqual(run(args)[:2], (2, ""))

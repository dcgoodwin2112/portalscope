"""Protect retained 0.13.0 contracts and enforce removal of study entry points."""
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

from opendata_agent_check.checks.api import description
from opendata_agent_check.model import Got
from opendata_agent_check.workspace import compact, evaluations, experiments, owner, reports, studies, terminal
from opendata_agent_check.workspace.engine import Problem
from .test_cli import run

FIXTURES = Path(__file__).parent / "fixtures_expected"


RETIRED_ROOT = {"recover-format", "recover-grants", "agent-paths", "aggregates", "suggest"}
RETIRED = {"discover", "procurement", "claims", "guidance", "grant-case", "compare-three",
           "payments", "impact", "optimize", "performance", "starter"}
DISCOVERY_FLAGS = {"--cell", "--workers", "--timeout", "--trial-seconds", "--reply-tokens"}


RETIRED_FLAGS = {
    "workspace repeat": DISCOVERY_FLAGS,
    "workspace trials": {"--aggregates", "--evidence", "--scope-guide", "--brief-scope-guide",
                         "--fixed-pages", "--fixed-pages-retain", "--retain-extrema", "--minimal-count"},
    "observe": {"--after-paths", "--agent-paths", "--grant-source", "--maximum-demo", "--minimum-demo",
                "--quality-demo", "--zero-demo"},
}


class Published(unittest.TestCase):
    def test_public_flags(self):
        # Use the original manifest, with an explicit narrow set of intentional breaks.
        # Check flags independently of prose, argument order and line wrapping.
        lines = (FIXTURES / "commands-013.txt").read_text().splitlines()
        self.assertEqual(len({line.partition(":")[0] for line in lines}), 68)
        self.assertEqual(sum(line.startswith("workspace ") for line in lines), 54)
        for line in lines:
            path, _, flags = line.partition(":")
            if path in RETIRED_ROOT or path in {"workspace "+op for op in RETIRED}:
                continue
            with self.subTest(path=path):
                code, output, err = run([*path.split(), "--help"])
                self.assertEqual(code, 0, err)
                offered = set(re.findall(r"^  (?:-., )?(--[a-z0-9-]+)", output, re.M))
                expected = set(flags.split())
                retired = RETIRED_FLAGS.get(path, set())
                expected -= retired
                self.assertFalse(retired & offered)
                self.assertFalse(expected - offered)

    def test_advertised_contract(self):
        with tempfile.TemporaryDirectory() as folder:
            args = ["workspace", "--workspace", folder]
            code, output, err = run([*args, "capabilities"])
            self.assertEqual(code, 0, err)
            event = json.loads(output)
            self.assertEqual(event["protocol"], "portalscope/workspace/1")
            data = event["data"]
            self.assertEqual([data[k] for k in ("study", "bulk", "grading")],
                             ["portalscope/study/1", "portalscope/questions/1", "portalscope/grading/1"])
            names = [line.split(":")[0].split()[1] for line in
                     (FIXTURES / "commands-013.txt").read_text().splitlines() if line.startswith("workspace ")]
            self.assertEqual(sorted(data["operations"]), sorted(set(names) - RETIRED))
            self.assertEqual(len(data["operations"]), 43)
            self.assertEqual(set(data["defaults"]), {"find-source", "scan", "questions", "trials"})
            self.assertFalse({"discovery", "procurement", "evidence"} & data.keys())
            self.assertFalse({"aggregates", "scope_guide", "evidence"} & data["defaults"]["trials"].keys())
            self.assertFalse(RETIRED & owner.ALLOWED)
            self.assertTrue(owner.ALLOWED <= set(data["operations"]))
            self.assertEqual(set(data["defaults"]), set(terminal.LAUNCH))
            code, output, _ = run([*args, "plan", str(Path(folder) / "absent.json")])
            self.assertEqual(code, 2)
            failure = json.loads(output)
            self.assertFalse(failure["ok"])
            self.assertEqual(failure["started"], [])

    def test_retired_commands_have_no_effect(self):
        for name in RETIRED_ROOT:
            with self.subTest(name=name):
                self.assertEqual(run([name, "--help"])[0], 2)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in RETIRED:
                with self.subTest(name=name):
                    code, out, _ = run(["workspace", name, "--workspace", str(root/"store"),
                                        "--out", str(root/"out"), "--attach"])
                    self.assertEqual(code, 2)
                    self.assertEqual(json.loads(out)["started"], [])
                    self.assertEqual(json.loads(out)["operation"], "workspace")
                    self.assertEqual(list(root.iterdir()), [])

    def test_stale_plan_rejected_before_opening_store(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"old.json"
            for op in [*RETIRED, None, {}]:
                plan = studies.recipe(dict(op="scan"), dict(op=op))
                with self.subTest(op=op):
                    with self.assertRaisesRegex(Problem, "Unknown study operation"):
                        studies.validate(None, plan)
                    path.write_text(json.dumps(plan))
                    for command in ("plan", "run"):
                        args = ["workspace", command, str(path), "--workspace", folder+"/store",
                                "--out", folder+"/out"]
                        code, out, _ = run(args)
                        self.assertEqual(code, 2)
                        failure = json.loads(out)
                        self.assertEqual(failure["started"], [])
                        self.assertIn("Unknown study operation", failure["error"])
                        self.assertEqual(list(path.parent.iterdir()), [path])

    def test_archived_specialists_remain_inspectable_only(self):
        from .test_optimization import record
        from .test_workspace_discovery import Matrix

        rows = [dict(Matrix().snapshot(), kind="discovery"), record()]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            args = ["workspace", "--workspace", folder]
            for n, row in enumerate(rows, 1):
                key = f"{n:016x}"
                row.update(id=key, nonce=f"{n:032x}", seq=1, imported=False,
                           started="2026-01-01", elapsed=1, label="")
                original = json.dumps(row).encode()
                path = root/(key+".json")
                path.write_bytes(original)
                with self.subTest(kind=row["kind"]):
                    for command in ("show", "report"):
                        code, output, _ = run([*args, command, key])
                        self.assertEqual(code, 0, output[:180])
                        self.assertNotIn("CANARY", output)
                    for command in (["repeat", key], ["export", key], ["save-evaluation", key, "Old study"]):
                        code, output, _ = run([*args, *command])
                        self.assertEqual(code, 2, output[:180])
                        event = json.loads(output)
                        self.assertFalse(event["started"])
                        self.assertIn("finished agent test" if command[0] == "save-evaluation" else "read-only",
                                      event["error"])
                    self.assertEqual(path.read_bytes(), original)
                    self.assertEqual(len(list(root.glob("*.json"))), n)

    def test_show_explains_request_links(self):
        code, text, _ = run(["workspace", "show", "--help"])
        self.assertEqual(code, 0)
        self.assertIn("data.run.view.journeys", text)
        self.assertIn("data.run.requests", text)

    def test_archived_flags(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for flag in RETIRED_FLAGS["workspace trials"]:
                args = ["workspace", "trials", "old", "--workspace", str(root/"store"), flag]
                self.assertEqual(run(args + (["required"] if flag == "--evidence" else []))[0], 2)
            for flag in RETIRED_FLAGS["observe"]:
                self.assertEqual(run(["observe", "--out", str(root/"report"), flag, "old"])[0], 2)
            self.assertEqual(list(root.iterdir()), [])

    def test_ordinary_approval_and_pin(self):
        # Golden hashes from 7f2f39b. Always simulate the same writer version here.
        url = "https://example.com/"
        w = SimpleNamespace(sites={}, models=["scripted"], ca_file=None)
        with patch.object(studies, "__version__", "0.13.0"):
            for inactive in ({}, dict(aggregates=False, evidence="off", scope_guide=False)):
                plan = studies.recipe(dict(op="questions"), dict(op="trials", **inactive))
                self.assertEqual(studies.validate(w, plan, url)["approval"],
                                 "2fa8ed7fd772ad86b9c2e230c130cf48010abea13fddbc035c11f75645961f4e")
        row = dict(id="run", state="finished", kind="agent", digest="baseline-hash",
                   settings=dict(source="q", selected=["one"], url=url))
        w.docs = {"run": {}}
        w.root = Path(".")
        w.lookup = {"run": row, "q": dict(state="finished", kind="questions", digest="set-hash")}.__getitem__
        with patch.object(evaluations, "read_file"), patch.object(experiments, "digest", return_value=row["digest"]):
            self.assertEqual(evaluations.definition(w, row)[1],
                             "56331c208d44345a704067571a12fc0b81006620b34540e93d2c9d5b6f1b5290")

    def test_archived_settings(self):
        from .test_workspace_agents import LiveAgents
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        first = a.trial()["id"]
        key = evaluations.save(a.w, first, "Stored")["id"]
        row = a.w.lookup(first)
        original = row["settings"]
        evidence = {f: f.read_bytes() for f in a.root.rglob("*") if f.is_file()}
        hits = len(a.portal.hits)
        for change in (dict(aggregates=True), dict(evidence="required"), dict(scope_guide=True),
                       dict(scope_guide="brief"), dict(page_guidance="fixed"), dict(page_guidance="retain"),
                       dict(page_guidance="fixed-retain"), dict(count_guidance="minimal"), dict(conditions=["alone"]),
                       dict(conditions=["fetch", "alone"]), dict(aggregates=0), dict(scope_guide=None),
                       dict(page_guidance=1), dict(count_guidance="false"), dict(evidence="OFF")):
            with self.subTest(change=change):
                step = dict(op="trials", **a.settings, **change)
                with self.assertRaisesRegex(Problem, "Unsupported trial option"):
                    studies.validate(None, studies.recipe(dict(op="scan"), step))
                with self.assertRaisesRegex(Problem, "Unsupported trial option"):
                    a.start("trials", **(a.settings | change))
                # Exercise the owner paths on the in-memory copy. Never rewrite a saved approval.
                row["settings"] = original | change
                self.assertTrue(compact.summary(a.api.read(first)["run"])["readOnlyStudy"])
                self.assertTrue(compact.result(a.api.index())["evaluations"][0]["readOnlyStudy"])
                with self.assertRaisesRegex(Problem, "read-only"):
                    a.api.study_plan(id=first)
                with self.assertRaisesRegex(Problem, "read-only"):
                    a.api.configuration(first, "Retired shortcut")
                with self.assertRaisesRegex(Problem, "read-only"):
                    a.start("trials", **a.settings, baseline=first)
                for new in (True, False):
                    with self.assertRaisesRegex(Problem, "read-only"):
                        evaluations.review(a.w, key, "a"*32, new_series=new)
                row["settings"] = original
        self.assertEqual(len(a.portal.hits), hits)
        self.assertEqual(evidence, {f: f.read_bytes() for f in a.root.rglob("*") if f.is_file()})

    def test_archived_regression(self):
        from .test_workspace_agents import LiveAgents
        from opendata_agent_check.workspace import regression
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        first = a.trial()["id"]
        key = evaluations.save(a.w, first, "Original")["id"]
        nonce = "b"*32
        approval = evaluations.preview(a.w, key, nonce)["approval"]
        last = a.finish(evaluations.launch(a.w, key, nonce, approval)["id"])["id"]
        baseline, repeat = a.w.lookup(first), a.w.lookup(last)
        hits = len(a.portal.hits)
        # Simulate retired setup metadata. Keep all saved grade and file checks intact.
        for row in (baseline, repeat):
            row["settings"]["aggregates"] = True
        with self.assertRaisesRegex(Problem, "dependencies changed"):
            regression.assess(a.w, last, 100, 0)
        baseline["evaluation"]["pin"] = evaluations.recorded_definition(a.w, baseline)[1]
        self.assertEqual(regression.assess(a.w, last, 100, 0)["decision"], "within-limits")
        repeat["settings"]["aggregates"] = False
        self.assertEqual(regression.assess(a.w, last, 100, 0)["decision"], "incompatible")
        with patch.object(evaluations, "read_file", side_effect=AssertionError):
            with self.assertRaisesRegex(Problem, "read-only"):
                evaluations.preview(a.w, key, nonce)
        self.assertEqual(len(a.portal.hits), hits)

    def test_delivered_results(self):
        from opendata_agent_check.workspace import calculation
        call = dict(tool="duplicate_amounts", state="returned", data=True, requests=[1], turn=2,
                    verified=True, clipped=False, chars=80, shown=True)
        for field, missing in (("clipped", True), ("verified", False), ("requests", []), ("chars", 0), ("shown", False)):
            self.assertFalse(calculation.verified_delivery(call | {field: missing}))
        mode = "fix-field-align"
        path = dict(number=1, trial=1, attempt=1, condition="fetch", turns=2, calls=[], evidenceRetry=True,
                    fixedEvidence=True, draftResult=False, sent=True)
        trial = dict(condition="fetch", attempt=1, turns=2, requests=2, tool_calls=0, reason="manual-review")
        self.assertTrue(calculation.matches_trial(mode, path, trial, 1))
        self.assertFalse(calculation.matches_trial(mode, path, dict(trial, requests=1), 1))
        self.assertFalse(calculation.matches_trial(mode, dict(path, turns=0), dict(trial, turns=0, reason="limit"), 1))
        self.assertFalse(calculation.matches_trial(mode, dict(path, turns=0, evidenceRetry=False),
                                                   dict(trial, turns=0, requests=0, reason="limit"), 1))

    def test_archived_guidance(self):
        from .test_workspace_agents import LiveAgents
        from opendata_agent_check.workspace import grading
        a = LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate("ckan")
        key = a.trial(conditions=["fetch"])["id"]
        row = a.w.lookup(key)
        row["settings"]["evidence"] = "execute-align-portal"
        row["view"]["questions"][0]["grading"] = dict(mode="manual")
        path, = row["view"]["journeys"]
        metadata = dict(tool="fetch", fieldNote="visible", requests=[1], shown=True, turn=1)
        lookup = dict(tool="duplicate_amounts", state="returned", data=True, requests=[2], turn=2,
                      verified=True, clipped=False, chars=80, shown=True)
        path.update(calls=[metadata, lookup], metadata=dict(source="observe", enhanced=True))
        row["requests"] = [dict(seq=1, sent=True, purpose="task-fetch", url=a.url+"/llms.txt", status=200)]
        self.assertEqual(a.api.read(key)["run"]["guideRequests"], 1)
        lines = " ".join(reports.provenance(row, "Before"))
        self.assertIn("Portal guide", lines)
        self.assertIn("Verified duplicate results delivered on 1 of 1", lines)
        row["requests"][0]["url"] = a.url + "/api/3/action/datastore_info"

        def visibility(source="observe"):
            row["settings"]["evidence"] = "execute-align-" + source
            path["metadata"]["source"] = source
            return reports.visibility(row)["attempts"][0]

        self.assertTrue(visibility()["after"])
        self.assertFalse(visibility()["supplied"])
        metadata["turn"] = 2
        self.assertFalse(visibility()["after"])
        metadata["shown"] = False
        self.assertFalse(visibility()["discovered"])
        lookup["state"] = "refused"
        self.assertFalse(visibility()["called"])
        self.assertTrue(visibility("auto")["supplied"])
        path["sent"] = False
        self.assertFalse(visibility("auto")["automatic"])
        # A now-retired sidecar must still be recognized on explicit removal.
        (a.root / key / grading.ASSESSMENTS).write_text("{}")
        a.api.remove(key)
        self.assertFalse((a.root / key).exists())

    def test_only_supported_settings_can_enter_a_recipe(self):
        w = Mock()
        w.lookup.return_value = dict(kind="agent", settings=dict(source="a", selected=["one"],
                                                                cases=["obsolete"], workers=9), digest="digest")
        step, = studies.export(w, "old")["steps"]
        self.assertEqual(step, dict(op="trials", source="a", selected=["one"], digest="digest"))
        with self.assertRaisesRegex(Problem, "Unsupported study field"):
            studies.validate(None, studies.recipe(dict(op="questions", baseline="a")))

    def test_non_ckan_description_keeps_adapter_evidence(self):
        run = Mock()
        run.adapter.platform = "dkan"
        run.adapter.api_description.return_value = Got("unsupported", seqs=(3,), detail="No OpenAPI document")
        description(run)
        result = run.results.add_finding.call_args
        self.assertEqual(result.args, ("api.description", 4, "fail",
                                       "The portal publishes no machine-readable description of its API."))
        self.assertEqual(result.kwargs["requests"], [3])

    def test_partial_record_is_not_zero_calls(self):
        # The same three answers, with progressively more surviving evidence.
        view = {"tasks": {"trials": [{"reason": "manual-review"}] * 3},
                "journeys": [{"trial": 2}, {"trial": 3, "calls": []}]}
        self.assertEqual(reports.review_evidence({"view": view}),
                         {"1": "unknown", "2": "unknown", "3": "no-call"})

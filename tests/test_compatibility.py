"""Protect retained 0.13.0 contracts and enforce removal of study entry points."""
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import Mock

from opendata_agent_check.checks.api import description
from opendata_agent_check.model import Got
from opendata_agent_check.workspace import owner, reports, studies, terminal
from opendata_agent_check.workspace.engine import Problem
from .test_cli import run

FIXTURES = Path(__file__).parent / "fixtures_expected"


RETIRED_ROOT = {"recover-format", "recover-grants", "agent-paths", "aggregates", "suggest"}
RETIRED = {"discover", "procurement", "claims", "guidance", "grant-case", "compare-three",
           "payments", "impact", "optimize", "performance", "starter"}
DISCOVERY_FLAGS = {"--cell", "--workers", "--timeout", "--trial-seconds", "--reply-tokens"}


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
                if path == "workspace repeat":
                    expected -= DISCOVERY_FLAGS
                    self.assertFalse(DISCOVERY_FLAGS & offered)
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
            self.assertFalse({"discovery", "procurement"} & data.keys())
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

"""Public 0.13.0 contracts, frozen from 9f66f2c before the cleanup."""
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import Mock

from opendata_agent_check.checks.api import description
from opendata_agent_check.model import Got
from opendata_agent_check.workspace import reports
from .test_cli import run

FIXTURES = Path(__file__).parent / "fixtures_expected"


class Published(unittest.TestCase):
    def test_public_flags(self):
        # Every listed command must still accept help during its notice period.
        # Check flags independently of prose, argument order and line wrapping.
        lines = (FIXTURES / "commands-013.txt").read_text().splitlines()
        self.assertEqual(len({line.partition(":")[0] for line in lines}), 68)
        self.assertEqual(sum(line.startswith("workspace ") for line in lines), 54)
        for line in lines:
            path, _, flags = line.partition(":")
            with self.subTest(path=path):
                code, output, err = run([*path.split(), "--help"])
                self.assertEqual(code, 0, err)
                offered = set(re.findall(r"^  (?:-., )?(--[a-z0-9-]+)", output, re.M))
                self.assertFalse(set(flags.split()) - offered)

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
            self.assertEqual(sorted(data["operations"]), sorted(names))
            code, output, _ = run([*args, "plan", str(Path(folder) / "absent.json")])
            self.assertEqual(code, 2)
            failure = json.loads(output)
            self.assertFalse(failure["ok"])
            self.assertEqual(failure["started"], [])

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

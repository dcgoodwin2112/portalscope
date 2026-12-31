"""Check historical aggregate measurements against the ordinary offline replay."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from opendata_agent_check import observatory, tracepage
from opendata_agent_check.tasks import paths
from .aggregate_paths import record


class OperationReport(unittest.TestCase):
    def test_source_amounts(self):
        from opendata_agent_check.aggregates import ORDERED_AMOUNTS
        from .ckan_guidance import sample
        self.assertEqual(tuple(row["amount_usd"] for row in sample()[0]), ORDERED_AMOUNTS)

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.dirs = {p: record(Path(tmp.name) / p, p) for p in paths.TABLES}

    def test_two_maximums_and_unconfirmed_minimum(self):
        report = paths.analyze(self.dirs["dkan"])
        maximums = [s for s in report["schedules"] if s["operation"] == "maximum"]
        self.assertEqual([s["table_id"] for s in maximums], ["supplied", "withheld"])
        self.assertEqual([s["question"] for s in maximums], [4, 6])
        group = next(s for s in report["schedules"] if s["operation"] == "minimum")
        self.assertEqual({k: v for k, v in group["sides"][-1].items() if k != "quality"},
                         dict(setup="tools", correct=0, scheduled=1, confirmed=0, unknown=1))
        self.assertEqual(group["sides"][-1]["quality"]["facts"]["unknown"], 1)
        self.assertEqual(group["sides"][0]["confirmed"], 1)
        self.assertEqual(group["sides"][0]["correct"], 1)
        text = paths.render(report)
        self.assertIn("retry true", text)
        self.assertIn("metadata ID turn 2", text)
        self.assertIn("0/1 correct of scheduled", text)

    def test_costs_and_grades_match_offline_replay(self):
        dirs = self.dirs["dkan"]
        report = paths.analyze(dirs)
        views = {name: observatory.project(task_dir=path, include_trace=True)["tasks"] for name, path in dirs.items()}
        for item in report["trials"]:
            view = views[item["setup"]]
            self.assertTrue(view["trace"])
            row = next(r for r in view["rows"] if (r["question"], r["attempt"]) == (item["question"], item["attempt"]))
            for key in ("requests", "tokens_in", "tokens_out", "estimated", "tokens_estimated"):
                self.assertEqual(item[key], row[key])
            self.assertEqual(item["grade"], row["outcome"])
            self.assertEqual(item["calls"], row["tool_calls"])
            self.assertEqual(item["portal_requests"], sum(int(r["sent"]) for c in row["replay"]["calls"] for r in c["requests"]))
            self.assertIn("scripted completions", paths.detail(item, True))
            self.assertIn("model requests", paths.detail(item, False))

    def test_no_trace_or_missing_costs(self):
        report = paths.analyze({"guided": self.dirs["ckan"]["guided"] / "results.json"})
        for row in report["trials"]:
            self.assertIsNone(row["portal_requests"])
            self.assertIsNone(row["delivered"])
            self.assertIsNone(row["first_choice"])
            self.assertIn("unknown portal requests", paths.detail(row, True))
        row = paths.measure("ckan", "", "native", dict(question=2, attempt=1, outcome="skipped"),
                            None, None, ("average", False, None))
        for name in ("requests", "portal_requests", "tokens_estimated", "tokens_in", "tokens_out", "calls"):
            self.assertIsNone(row[name])
        self.assertEqual(paths.schedules([row])[0]["sides"][0]["scheduled"], 1)

    def test_excluded_control_never_enters_evidence(self):
        directory = self.dirs["ckan"]["native"]
        trace = tracepage.read(directory)
        trace["results"]["tasks"]["questions"][0]["template"] = "row-count"
        trace["trials"][0]["asked"]["sentence"] = "CONTROL-CANARY"
        trace["trials"][0]["steps"][1]["data"] = "CONTROL-CANARY"
        with patch.object(tracepage, "read", return_value=trace):
            report = paths.analyze({"native": directory})
        self.assertNotIn("CONTROL-CANARY", paths.render(report, as_json=True))
        self.assertEqual([r["question"] for r in report["trials"]], list(range(1, 7)))
        self.assertEqual(report["schedules"][0]["question"], 1)

    def test_unrelated_requests_cannot_inflate_portal_costs(self):
        directory = self.dirs["ckan"]["guided"]
        for change in (dict(purpose=None, method="POST"), dict(local=False),
                       dict(condition="fetch"), dict(url="https://other.invalid/")):
            trace = tracepage.read(directory)
            call = trace["trials"][0]["steps"][1]
            seq = call["requests"][0]
            trace["requests"][0] = dict(trace["requests"][seq], **change)
            call["requests"].insert(0, 0)
            with patch.object(tracepage, "read", return_value=trace):
                item = paths.analyze({"guided": directory})["trials"][0]
            self.assertIsNone(item["portal_requests"])

    def test_missing_link_never_becomes_zero(self):
        directory = self.dirs["ckan"]["tools"]
        trace = tracepage.read(directory)
        trace["trials"][0]["steps"][1]["requests"] = []
        with patch.object(tracepage, "read", return_value=trace):
            item = paths.analyze({"tools": directory})["trials"][0]
        self.assertIsNone(item["portal_requests"])
        self.assertIsNone(item["delivered"])

    def test_unverified_arguments_and_dispatch_stay_private(self):
        directory = self.dirs["ckan"]["native"]
        trace = tracepage.read(directory)
        call = trace["trials"][0]["steps"][1]
        call["arguments"] = '{"url":"/UNSENT-CANARY"}'
        with patch.object(tracepage, "read", return_value=trace):
            report = paths.analyze({"native": directory})
        self.assertNotIn("UNSENT-CANARY", paths.render(report, as_json=True))

    def test_uncertain_dispatch_has_no_portal_count(self):
        directory = self.dirs["dkan"]["native"]
        trace = tracepage.read(directory)
        request = trace["trials"][0]["steps"][1]["requests"][0]
        # The trace reader treats missing or malformed sent flags as unconfirmed.
        trace["requests"][request]["sent"] = False
        with patch.object(tracepage, "read", return_value=trace):
            item = paths.analyze({"native": directory})["trials"][0]
        self.assertIsNone(item["portal_requests"])

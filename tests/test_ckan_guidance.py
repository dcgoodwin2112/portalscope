"""A local, test-only CKAN pilot. Real providers and saved runs are unnecessary."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from . import ckan_guidance as pilot


class GrantGuidance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "pilot"

    def test_guidance_available_before_the_distinct_query(self):
        results = pilot.experiment(self.out)
        self.assertEqual(results["baseline"], results["restored"])
        self.assertEqual(len(results), 4)
        settings = set()
        scripts = {path: set() for path in pilot.PATHS}
        for arm, expected in (("baseline", [False, False, False]), ("description", [False, True, False]),
                              ("dictionary", [True, True, False]), ("restored", [False, False, False])):
            paths = results[arm]
            for question in ("row-count", "distinct-values"):
                self.assertEqual([paths[path][question]["available_after_first_page"]
                                  for path in ("direct", "metadata-first", "large-page")], expected)
            for path, pair in paths.items():
                self.assertEqual(pair["row-count"]["last_total_shown"], None if path == "large-page" else 202)
                self.assertEqual(pair["distinct-values"]["last_total_shown"], 200)
                tasks = json.loads((self.out / arm / path / "results.json").read_text())["tasks"]
                scripts[path].add(tasks["model"].pop("id"))
                settings.add(json.dumps([tasks[key] for key in ("questions_file", "limits", "prompt_version",
                                                                 "guidance", "model")], sort_keys=True))
                self.assertEqual([t["outcome"] for t in tasks["trials"]], ["no-answer", "no-answer"])
        self.assertEqual(len(settings), 1)
        self.assertTrue(all(len(ids) == 1 for ids in scripts.values()))
        self.assertEqual(len(set.union(*scripts.values())), 3)
        self.assertEqual(results["dictionary"]["large-page"]["distinct-values"]["first_seen"], "distinct")
        self.assertIsNone(results["dictionary"]["large-page"]["row-count"]["first_seen"])
        self.assertEqual(json.loads((self.out / "summary.json").read_text())["results"], results)

        # The trace excerpt can omit a note that reached the script in full.
        trace = (self.out / "dictionary/direct/trace.jsonl").read_text().splitlines()
        first = next(e for e in map(json.loads, trace) if e.get("kind") == "call")
        self.assertIn("data", first["cut"])
        self.assertNotIn(pilot.NOTE, first["data"])
        self.assertEqual(results["dictionary"]["direct"]["row-count"]["first_seen"], "rows")

    def test_missing_distinct_parameter_cannot_pass_as_a_success(self):
        with patch.object(pilot, "DISTINCT", pilot.DISTINCT.replace("&distinct=true", "")):
            with self.assertRaisesRegex(ValueError, "Unexpected query"):
                pilot.experiment(self.out)
        self.assertFalse((self.out / "summary.json").exists())

    def test_existing_directory_is_untouched(self):
        self.out.mkdir()
        with self.assertRaises(FileExistsError):
            pilot.experiment(self.out)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_drift_in_even_one_grant_stops_the_pilot(self):
        rows, fields = pilot.sample()
        rows[0]["amount_usd"] += 1
        with patch.object(pilot, "grants", return_value=(rows, fields)):
            with self.assertRaisesRegex(ValueError, "sample changed"):
                pilot.experiment(self.out)

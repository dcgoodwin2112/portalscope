"""Keep factual accuracy, answer format and receipt of source data distinct."""

import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from opendata_agent_check import tracepage
from opendata_agent_check.tasks import paths

from . import aggregate_paths

LABELED = "Competitive 45 Continuation 54 Cooperative agreement 45 Formula 58"
FENCED = "```json\n" + json.dumps(paths.GROUPS) + "\n```"


class Recorded(unittest.TestCase):
    def test_recorded_receipt_on_each_portal(self):
        policy = aggregate_paths.policy

        def malformed(platform, urls, fmt):
            entries, branches = policy(platform, urls, fmt)
            for branch in branches.values():
                if branch["tools"][0]["calls"][0]["name"] == "grouped_counts":
                    branch["tools"][-1] = {"text": FENCED if fmt == "json" else LABELED}
            return entries, branches

        with tempfile.TemporaryDirectory() as tmp, patch.object(aggregate_paths, "policy", malformed):
            for platform, fmt in (("dkan", "json"), ("ckan", "line")):
                directory = aggregate_paths.record(Path(tmp) / platform, platform, fmt)["tools"]
                runs = {"tools": directory}
                row = paths.analyze(runs)["trials"][5]
                self.assertEqual((row["quality"]["facts"], row["quality"]["format"]), (True, False))
                decision = row["decision"]
                self.assertEqual((decision["accepted"], decision["reason"]), (False, "invalid-format"))
                self.assertEqual((decision["evidence"], decision["call"], decision["received_turn"]),
                                 ("confirmed", 1, 2))

                trace = tracepage.read(directory)
                seq = trace["trials"][5]["steps"][1]["requests"][0]
                trace["requests"][seq]["whole"] = False
                with patch.object(tracepage, "read", return_value=trace):
                    clipped = paths.analyze(runs)["trials"][5]["decision"]
                self.assertNotEqual(clipped["evidence"], "confirmed")
                self.assertIsNone(clipped["received_turn"])


class Study(unittest.TestCase):
    def test_recorded_and_controlled_results(self):
        rows = json.loads((Path(__file__).resolve().parents[1] / "docs/format-recovery.json").read_text())
        self.assertEqual(Counter(r["case"] for r in rows), {"observed": 19, "after-query": 4, "controlled": 32})
        self.assertEqual(len({json.dumps({k: v for k, v in row.items() if k != "after"}, sort_keys=True)
                              for row in rows}), len(rows))
        self.assertEqual(Counter((r["portal"], r["model"]) for r in rows if r["case"] == "controlled"),
                         {(p, m): 8 for p in ("dkan", "ckan") for m in ("gemma", "gpt-oss")})
        for row in rows:
            a = row["after"]
            self.assertEqual((a["portal_requests"], a["tool_calls"], a["requests"]), (0, 0, 1))
            self.assertEqual((a["accepted"], a["facts"], a["format"], a["grade"]), (True, True, True, "correct"))
        self.assertEqual(sum(r["after"]["tokens_in"] + r["after"]["tokens_out"] for r in rows), 26479)

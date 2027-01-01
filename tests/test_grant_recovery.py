"""Check the original, retry and separate withheld-tools cohorts in the archived study."""

import json
import unittest
from pathlib import Path


class Study(unittest.TestCase):
    def test_paired_totals(self):
        rows = json.loads((Path(__file__).resolve().parents[1] / "docs/evidence-recovery.json").read_text())
        keys = ("panel", "model", "portal", "mode", "fmt", "block", "attempt")
        self.assertEqual(len(rows), len({tuple(row[k] for k in keys) for row in rows}))
        self.assertEqual(len(rows), 112)
        for row in rows:
            before, retry = row["before"], row["retry"]
            self.assertEqual(retry is not None, before["evidence"] == "no-call")
            if retry:
                self.assertFalse(before["accepted"])
                self.assertLessEqual(retry["queries"], 1)
                self.assertEqual(retry["replies"], retry["queries"] + 1)
                self.assertEqual(retry["accepted"], bool(retry["queries"] and retry["facts"] and retry["format"]))
                if row["panel"] != "withheld":
                    self.assertEqual((row["model"], row["fmt"]), ("gemma", "json"))
        for panel, expected in [("earlier", (64, 6, 43, 46)), ("fresh", (32, 2, 25, 26)),
                                ("withheld", (16, 16, 0, 7))]:
            group = [r for r in rows if r["panel"] == panel]
            self.assertEqual((len(group), sum(r["retry"] is not None for r in group),
                              sum(r["before"]["accepted"] for r in group),
                              sum((r["retry"] or r["before"])["accepted"] for r in group)), expected)

    def test_cost_by_cohort(self):
        rows = json.loads((Path(__file__).resolve().parents[1] / "docs/evidence-recovery.json").read_text())
        for withheld, expected in ((False, (4, 12, 8031)), (True, (13, 29, 17431))):
            retries = [r["retry"] for r in rows if r["retry"] and (r["panel"] == "withheld") == withheld]
            self.assertEqual((sum(r["queries"] for r in retries), sum(r["replies"] for r in retries),
                              sum(r["tokens_in"] + r["tokens_out"] for r in retries)), expected)

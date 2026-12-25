"""An answer can pass the original grader and still lack supporting evidence."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from opendata_agent_check import tracepage
from opendata_agent_check.tasks import paths, evidence, quality, shown
from tools import replay_grouped_study as study

from .aggregate_paths import record
from .test_cli import run
from .test_observatory import payload


def event(**changes):
    data = dict(operation="grouped_counts", exact=True, bound=True, result="returned",
                dispatch="confirmed", turn=1, call=1)
    return dict(data, **changes)


def evaluate(events, final=2, *, text='{"A":0,"B":12,"C":31,"D":57}', complete=True):
    expected = {"A": 0, "B": 12, "C": 31, "D": 57}
    item = dict(path="complete" if complete else "partial", events=events,
                quality=quality.grouped_check(text, expected, shown.KEYED))
    return evidence.decide(item, final)


class Decisions(unittest.TestCase):
    def test_zero_and_disagreement(self):
        self.assertTrue(evaluate([event()])["accepted"])
        swapped = evaluate([event()], text='{"A":0,"B":31,"C":12,"D":57}')
        self.assertTrue(swapped["format_only"])
        self.assertFalse(swapped["accepted"])
        self.assertEqual(swapped["reason"], "counts-disagree")
        for text in ('{"A":0,"B":12,"C":31}', 'ANSWER: 0 12 31 57',
                     '{"A":0,"B":12,"C":31,"D":57,"D":57}'):
            decision = evaluate([event()], text=text)
            self.assertFalse(decision["accepted"])
            self.assertEqual(decision["reason"], "invalid-format")

    def test_no_call_is_not_a_receipt(self):
        for events, reason in [([], "no-call"), ([event(operation="sum")], "source-unverified"),
                               ([event(bound=False)], "result-unverified"), ([event(exact=False)], "source-mismatch"),
                               ([event(exact=None)], "result-unverified"), ([event(turn=2)], "delivery-unconfirmed"),
                               ([event(dispatch="unconfirmed")], "delivery-unconfirmed")]:
            with self.subTest(reason=reason):
                d = evaluate(events)
                self.assertEqual(d["reason"], reason)
                self.assertFalse(d["accepted"])
                self.assertIsNone(d["call"])
        self.assertEqual(evaluate([event()], complete=False)["reason"], "incomplete-record")
        self.assertEqual(evaluate([event()], final=None)["reason"], "submission-unknown")

    def test_same_call_and_retries(self):
        first = event(dispatch="unknown")
        second = event(call=2, turn=2, exact=False)
        self.assertFalse(evaluate([first, second], 3)["accepted"])
        d = evaluate([first, second, event(call=3, turn=2)], 3)
        self.assertEqual((d["call"], d["received_turn"], d["retry_turns"]), (3, 3, 1))
        self.assertEqual(evaluate([event(call=i) for i in range(1, 5)])["retry_turns"], 0)

    def test_gemma_replay_and_unknowns(self):
        rows = []
        for i in range(8):
            item = dict(path="complete", events=[event()] if i < 5 else [],
                        quality=quality.result("object", i < 5, True, shown.KEYED))
            item["decision"] = evidence.decide(item, 2)
            rows.append(item)
        totals = evidence.totals(rows)
        self.assertEqual((totals["format_only"], totals["accepted"], totals["wrong_accepted"]), (8, 5, 0))
        rows.append(dict(quality=quality.result("object", True, True, shown.KEYED), decision=evaluate([])))
        rows.append(dict(quality=quality.result("missing", protocol=shown.KEYED),
                         decision=evaluate([], text="", complete=False)))
        totals = evidence.totals(rows)
        self.assertEqual([totals[k] for k in ("correct_held", "unknown_facts", "unknown_evidence",
                                              "unknown_retries", "scheduled")], [1, 1, 1, 1, 10])
        rows[-1]["quality"]["protocol"] = shown.LINE
        self.assertRaises(ValueError, evidence.totals, rows)

    def test_study_rejects_unbound_protocol(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "design.json").write_text('{"study":"format/1"}')
            self.assertRaises(ValueError, study.analyze, path)
        self.assertRaises(ValueError, study.check_prompt, {"json": [shown.SYSTEM, "", shown.LINE]}, "json",
                          "ckan", {}, "http://127.0.0.1")


class Captures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.runs = {(p, fmt): record(cls.root / (p + fmt), p, fmt) for p in paths.TABLES for fmt in ("line", "json")}

    def test_both_formats_both_portals(self):
        for (platform, fmt), runs in self.runs.items():
            report = paths.analyze(runs)
            groups = [r for r in report["trials"] if "decision" in r]
            self.assertEqual(len(groups), 3)
            for row in groups:
                self.assertEqual(row["quality"]["protocol"], shown.KEYED if fmt == "json" else shown.LINE)
                self.assertTrue(row["decision"]["accepted"])
                self.assertEqual(row["decision"]["received_turn"], row["received_turn"])
                self.assertEqual(row["grade"], "correct")
            self.assertIn("Format alone 1/1", paths.render(report))

    def changed(self, platform, setup, edit):
        directory = self.runs[platform, "json"][setup]
        trace = tracepage.read(directory)
        trial = trace["trials"][5]
        step = trial["steps"][1]
        edit(trial, step, trace["requests"][step["requests"][0]])
        with patch.object(tracepage, "read", return_value=trace):
            return paths.analyze({setup: directory})["trials"][5]

    def test_rejects_mismatched_and_clipped_evidence(self):
        for platform in paths.TABLES:
            for edit in [lambda t,s,r: s.update(arguments=json.dumps(dict(table_id="wrong", field="award_type"))),
                         lambda t,s,r: s.update(arguments=s["arguments"].replace("award_type", "region")),
                         lambda t,s,r: s.update(cut=["data"]),
                         lambda t,s,r: r.update(whole=False), lambda t,s,r: r.update(url=r["url"].split("?")[0]),
                         lambda t,s,r: r.update(url=r["url"] + "&offset=2"),
                         lambda t,s,r: s.update(data=s["data"].replace("58", "59")),
                         lambda t,s,r: t["steps"][-1].update(cut=["text"]),
                         lambda t,s,r: t["steps"][-1].update(text="{}")]:
                row = self.changed(platform, "tools", edit)
                self.assertEqual(row["grade"], "correct")
                self.assertFalse(row["decision"]["accepted"], (platform, edit))
        # A later model turn contradicts an explicit unsent flag. The reader
        # refuses this recording even before reaching the acceptance rule.
        with self.assertRaises(tracepage.TraceError):
            self.changed("dkan", "tools", lambda t,s,r: s.update(shown=False))

    def test_binding_shared_with_journey(self):
        for platform in paths.TABLES:
            for setup in ("native", "tools"):
                row = self.changed(platform, setup, lambda t,s,r: r.update(url=r["url"].split("?")[0]))
                self.assertIsNone(row["delivered"])
                self.assertIsNone(row["verified_call"])
                self.assertFalse(row["decision"]["accepted"])
                row = self.changed(platform, setup, lambda t,s,r: t["steps"][0].update(stop="length"))
                self.assertIsNone(row["delivered"])
                self.assertFalse(row["decision"]["accepted"])

    def test_contradictory_native_limit(self):
        def wrong_limit(t, step, req):
            doc = json.loads(step["data"])
            doc["query"]["limit"] = 1
            step["data"] = json.dumps(doc)
        self.assertFalse(self.changed("dkan", "native", wrong_limit)["decision"]["accepted"])

    def test_cli_review_exit_and_export(self):
        for platform in paths.TABLES:
            folder = self.runs[platform, "json"]["tools"]
            args = ["agent-paths", "--tools", str(folder), "--require-evidence", "--json"]
            out = self.root / (platform + ".html")
            code, text, err = run(args + ["--out", str(out)])
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(payload(out.read_text())["operations"], json.loads(text))
            self.assertIn("Evidence replay", out.read_text())
            self.assertNotIn(paths.TABLES[platform], out.read_text())
            with tempfile.TemporaryDirectory() as tmp:
                (Path(tmp) / "results.json").write_bytes((folder / "results.json").read_bytes())
                args[2] = tmp
                code, text, err = run(args)
                self.assertEqual((code, err), (1, ""))
                row = json.loads(text)["trials"][5]
                self.assertFalse(row["decision"]["accepted"])
                self.assertEqual(row["grade"], "correct")
                self.assertEqual(run(args[:3])[0], 0)


class Study(unittest.TestCase):
    def test_published_attempts(self):
        rows = json.loads((Path(__file__).resolve().parents[1] / "docs/verified-evidence.json").read_text())
        keys = ("study", "portal", "model", "protocol", "policy", "round", "attempt")
        self.assertEqual(len(rows), 128)
        self.assertEqual(len({tuple(row[k] for k in keys) for row in rows}), 128)
        for row in rows:
            self.assertEqual(row["with_evidence"], bool(row["format_only"] and row["facts"]
                                                       and row["evidence"] == "confirmed"))
            if row["with_evidence"]:
                self.assertTrue(row["call"] and row["received_turn"] > 1)
        for policy, expected in (("replay", (64, 44, 41)), ("base", (32, 22, 21)), ("require", (32, 23, 22))):
            group = [r for r in rows if r["policy"] == policy]
            self.assertEqual((len(group), sum(r["format_only"] is True for r in group),
                              sum(r["with_evidence"] for r in group)), expected)

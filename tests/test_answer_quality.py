"""Answer diagnostics remain independent of recorded grades and private replies."""
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from opendata_agent_check import tracepage
from opendata_agent_check.tasks import paths, quality

from .aggregate_paths import record
from .test_cli import run
from .test_observatory import payload


class AnswerQuality(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.directory = record(Path(tmp.name) / "ckan", "ckan")["tools"]

    def test_study_shapes(self):
        demo = quality.demo()
        self.assertEqual(demo["summary"], dict(protocol=quality.LINE, strict=16, scheduled=32,
            facts=dict(passed=32, failed=0, unknown=0), format=dict(passed=16, failed=16, unknown=0),
            delivery=dict(passed=32, failed=0, unknown=0)))
        for rows, expected in ((demo["trials"], (15, 1)), (quality.replay(paths.GROUPS, 8, 1, 7), (8, 1))):
            misses = [r["quality"] for r in rows if r["grade"] == "no-answer"]
            self.assertEqual(Counter(r["shape"] for r in misses), dict(zip(("labeled", "vector"), expected)))
            self.assertTrue(all(r["facts"] and r["format"] is False for r in misses))

    def test_grouped(self):
        cases = [
            ("45 54 45 58", True, False),
            ("ANSWER: 45 54 45 58", True, True),
            ("ANSWER: 54 45 45 58", False, True),
            ("ANSWER: 45 54 45", None, False),
            ("ANSWER: 45 54 45 58 8", None, False),
            ("45 54 45 58 maybe", None, False),
            ("ANSWER: 45 54 45 58\nANSWER: 45 54 45 58", None, True),
            ("Formula 58 Competitive 45 Continuation 54 Cooperative agreement 45", True, False),
            ("Formula 54 Competitive 45 Continuation 58 Cooperative agreement 45", False, False),
            ("Formula 58 Competitive 45 Continuation 54 Formula 58", None, False),
            ("Competitive 45 Continuation 54 Cooperative agreement 45 Formula 58 extra", None, False),
            ("Competitive 45 Continuation 54 Cooperative agreement 45 Formula 58 Formula 58", None, False),
        ]
        for text, facts, valid in cases:
            with self.subTest(text=text):
                item = quality.check(text, paths.GROUPS)
                self.assertIs(item["facts"], facts)
                self.assertIs(item["format"], valid)

    def test_numbers(self):
        for text, facts, valid in [("ANSWER: 477695.53", False, True), ("477695.54", True, False),
                                   ("ANSWER: 477,695.54", True, True), ("ANSWER: 477695.541", False, True),
                                   ("ANSWER: 477695.54 and 3", None, False), ("ANSWER: NaN", None, False),
                                   ("ANSWER: 1e999", None, False), ("REDACTED", None, None),
                                   ("I also found 7.\nANSWER: 477695.54", None, True)]:
            item = quality.check(text, paths.ANSWERS["average"])
            self.assertIs(item["facts"], facts)
            self.assertIs(item["format"], valid)

    def test_generated_integer_and_keyed_whitespace(self):
        for value in ("200.0", "2e2"):
            text = "ANSWER: " + value
            item = quality.check(text, 200, integer=True)
            self.assertTrue(item["facts"])
            self.assertFalse(item["format"])
            self.assertTrue(quality.check(text, 200)["format"])
        self.assertTrue(quality.check("ANSWER: 200", 200, integer=True)["format"])
        windows = json.dumps(paths.GROUPS, indent=2).replace("\n", "\r\n")
        self.assertTrue(quality.check(windows, paths.GROUPS, quality.KEYED)["facts"])
        broken = windows.replace("Formula", "For\rmula")
        self.assertFalse(quality.check(broken, paths.GROUPS, quality.KEYED)["format"])
        padded = "\u00a0" + json.dumps(paths.GROUPS)
        self.assertFalse(quality.check(padded, paths.GROUPS, quality.KEYED)["format"])

    def test_keyed_schema(self):
        original = json.dumps(paths.GROUPS)
        for text in (original[:-1]+', "Other":0}', original[:-1]+', "Form\\u0075la":58}',
                     original.replace("Formula", "formula"), original.replace('"Formula": 58', '"x": 58'),
                     original.replace("45", "true"), original.replace("58", "58.0"),
                     original.replace("58", "-1"), original.replace("58", "1000000000000"),
                     original+" extra", "[45,54,45,58]", "{}", '{"Formula":58}', "["*2000):
            item = quality.check(text, paths.GROUPS, quality.KEYED)
            self.assertIsNone(item["facts"])
            self.assertIs(item["format"], False)
        valid = quality.check(original, paths.GROUPS, quality.KEYED)
        self.assertTrue(valid["facts"] and valid["format"])
        self.assertRaises(ValueError, quality.check, original, paths.GROUPS, "future")

    def test_matched_protocols(self):
        demo = quality.demo()
        self.assertEqual(len(demo["cases"]), 7)
        for case, answers in zip(demo["cases"], [(True, False, True, True), (False, True, False, True),
                (True, False, True, True), (None, False, None, False), (None, False, None, False),
                (None, False, None, False), (True, True, True, True)], strict=True):
            self.assertEqual(tuple(case[k]["quality"][key] for k in ("line", "keyed")
                                   for key in ("facts", "format")), answers)
            self.assertRaises(ValueError, quality.totals, [case["line"], case["keyed"]])
        self.assertEqual(demo["line"]["strict"], 1)
        self.assertEqual(demo["keyed"]["strict"], 3)
        self.assertEqual(demo["keyed"]["delivery"]["unknown"], 7)

    def test_unavailable_and_contradictory(self):
        def diagnose(edit, grade="correct", prompt="1"):
            trial = dict(steps=[dict(kind="reply", stop="end", calls=0, text="ANSWER: 13000")],
                         end=dict(outcome=grade, declined=False, answer="13000"), cut=False)
            edit(trial, trial["steps"][-1], trial["end"])
            return quality.from_trial(trial, grade, 13000, prompt)
        clean = lambda *args: None
        for edit in (lambda t,r,e: t.update(cut=True), lambda t,r,e: r.update(stop="length"),
                     lambda t,r,e: r.update(calls=1), lambda t,r,e: r.update(cut=["text"]),
                     lambda t,r,e: r.update(text=" "*4001+"ANSWER: 13000"),
                     lambda t,r,e: e.update(cut=["answer"]), lambda t,r,e: e.update(answer="other"),
                     lambda t,r,e: e.update(declined=True), lambda t,r,e: t.update(steps=[]),
                     lambda t,r,e: t.update(end=None)):
            row = diagnose(edit)
            self.assertIsNone(row["facts"])
            self.assertIsNone(row["format"])
        self.assertEqual(diagnose(clean, "limit")["shape"], "stopped")
        self.assertEqual(diagnose(clean, prompt="2")["protocol"], "unknown")
        self.assertEqual(diagnose(clean, "skipped")["shape"], "skipped")
        self.assertTrue(diagnose(clean)["facts"])
        self.assertEqual(diagnose(clean, grade="wrong")["shape"], "inconsistent")
        self.assertEqual(quality.check("NO ANSWER", 13000)["shape"], "declined")
        self.assertEqual(quality.line_grade("200.0", 200, True), "wrong")
        self.assertEqual(quality.line_grade("200.0", 200), "correct")

    def test_grade_and_delivery_independent(self):
        for text, shape, facts in [("NO ANSWER", "declined", None), ("45 54 45 58", "vector", True),
                                   ("PRIVATE-CANARY", "unrecognized", None), ("", "missing", None)]:
            trace = tracepage.read(self.directory)
            trial = trace["trials"][5]
            # Model a historical recording with no capture-time checks.
            trial["result"].pop("answer_quality", None)
            for obj in (trial["asked"], trace["results"]["tasks"]["questions"][5]):
                obj.pop("answer_format", None)
                obj.pop("prompt_version", None)
            trial["steps"][-1]["text"] = text
            trial["end"].pop("answer")
            for obj in (trial["result"], trial["end"]):
                obj.update(outcome="no-answer", declined=text == "NO ANSWER")
            counts = trace["results"]["tasks"]["counts"]["fetch-guided"]
            counts["correct"] -= 1
            counts["no_answer"] += 1
            trace["requests"] = None
            with patch.object(tracepage, "read", return_value=trace):
                report = paths.analyze({"tools": self.directory})
            row = report["trials"][5]
            self.assertEqual(row["grade"], "no-answer")
            self.assertIsNone(row["delivered"])
            self.assertEqual(row["quality"]["shape"], shape)
            self.assertIs(row["quality"]["facts"], facts)
            self.assertNotIn("PRIVATE-CANARY", json.dumps(report))
            self.assertIn("facts 1/1", paths.render(report))

    def test_matched_setups_keep_separate_denominators(self):
        report = paths.analyze({"tools": self.directory, "guided": self.directory.parent / "guided"})
        sides = report["schedules"][3]["sides"]
        self.assertEqual([s["quality"]["scheduled"] for s in sides], [1, 1])
        self.assertEqual([s["quality"]["strict"] for s in sides], [0, 1])
        self.assertEqual([s["quality"]["facts"]["unknown"] for s in sides], [1, 0])

    def test_offline_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo.html"
            args = ["observe", "--quality-demo", "--out", str(out)]
            for other in (["--minimum-demo"], ["--include-trace"], ["--tasks", "secret"]):
                self.assertEqual(run(args+other)[0], 2)
                self.assertFalse(out.exists())
            code, text, err = run(args)
            self.assertEqual((code, err), (0, ""))
            page = out.read_text()
            self.assertEqual(out.stat().st_mode & 0o777, 0o600)
            self.assertEqual(payload(page), {"qualityDemo":quality.demo()})
            for value in ("strict 16/32", "facts 32/32", "format 16/32", "category-counts/1"):
                self.assertIn(value, text)
                self.assertIn(value, page.split("</noscript>")[0])
            for value in ("45 54 45 58", "12 27 34 19", "127.0.0.1", " src=", "innerHTML"):
                self.assertNotIn(value, page)
            self.assertEqual(run(args)[0], 2)

"""The finding reports observations only. It must never become a deployment gate."""
from itertools import product
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from opendata_agent_check.workspace import finding, planning
from opendata_agent_check.workspace.engine import Problem


def comparison(before=1, restored=1, gain=1, loss=0):
    runs = [dict(gained=0, lost=0) for _ in range(2 + before + restored)]
    runs[before + 1] = dict(gained=gain, lost=loss)
    return dict(methods=[dict(method="Direct", coverage="complete", planned=2, common=2, runs=runs)],
                comparison=dict(complete=True, matches=True), identical=False, manual=0)


class Verdict(unittest.TestCase):
    def test_no_edit_instructions(self):
        for role in ("control", "edited", "restored"):
            self.assertEqual(planning._instruction("unchanged", role), planning.INSTRUCTIONS["control"])
            self.assertEqual(planning._instruction("row-order", role), planning.INSTRUCTIONS[role])

    def test_unchanged_edit_slot_is_a_control(self):
        for gain, loss in ((1, 0), (0, 1), (1, 1)):
            self.assertEqual(finding.classify(comparison(gain=gain, loss=loss), 1, True, no_edit=True),
                             ("inconclusive", "drift"))

    def test_schedules(self):
        for before, restored, gain, loss in product(range(4), range(4), range(2), range(2)):
            if before + restored > 3:
                continue
            case = comparison(before, restored, gain, loss)
            if not before:
                expected = ("inconclusive", "uncontrolled")
            elif gain and loss:
                expected = ("inconclusive", "mixed")
            else:
                expected = ("more-correct" if gain else "fewer-correct" if loss else "unchanged", "observed")
            self.assertEqual(finding.classify(case, before, True), expected)
            case["comparison"]["complete"] = False
            self.assertEqual(finding.classify(case, before, True), ("inconclusive", "incomplete"))

    def test_controls_precedence_and_mixed_methods(self):
        case = comparison()
        case["methods"].append(comparison(gain=0, loss=1)["methods"][0])
        self.assertEqual(finding.classify(case, 1, True), ("inconclusive", "mixed"))
        for slot in (1, 3):
            case["methods"][0]["runs"][slot].update(gained=1, lost=1)
            self.assertEqual(finding.classify(case, 1, True), ("inconclusive", "drift"))
            case["methods"][0]["runs"][slot].update(gained=0, lost=0)
        case["identical"] = True
        self.assertEqual(finding.classify(case, 1, True)[1], "duplicate")
        case["methods"][0]["common"] = 1
        self.assertEqual(finding.classify(case, 1, True)[1], "incomplete")
        case["comparison"]["matches"] = False
        self.assertEqual(finding.classify(case, 1, True)[1], "mismatch")
        self.assertEqual(finding.classify(case, 1, False)[1], "scope")
        case["manual"] = 1
        self.assertEqual(finding.classify(case, 1, True)[1], "scope")


class Projection(unittest.TestCase):
    def setUp(self):
        self.marker = "private-marker<test>"
        names = [self.marker+str(i) for i in range(4)]
        self.plan = dict(before=1, complete=True, prior=0, extras=1, min_coverage=100, max_losses=0, change="other",
                         slots=[dict(role=role, state="finished", run=key)
                                for role, key in zip(("control", "edited", "restored"), names[1:])])
        self.data = dict(comparison(), runner="Local model", platform="DKAN", baseline=names[0], repeats=names[1:],
                         gate=dict(decision="within-limits", methods=[
                             dict(method="Direct", planned=2, matched=2, before=0, after=1, gained=1, lost=0)]))
        self.tasks = dict(questions=[dict(template="row-count")], trials=[dict(outcome="no-answer"), dict(outcome="correct")],
                          used=dict(model_requests_written=4, tokens_recorded=22, portal_requests=3))
        self.w = SimpleNamespace(docs={key: dict(tasks=self.tasks) for key in names}, lookup=lambda key: {})

    def build(self):
        with patch.object(planning, "status", return_value=self.plan), patch(
                "opendata_agent_check.workspace.evaluations.find", return_value=({"id": self.data["baseline"]}, {})):
            return finding.build(self.w, self.marker, self.data)

    def test_disclosure_and_unknowns(self):
        self.tasks["used"]["portal_requests"] = self.marker
        self.tasks["used"]["mcp_requests"] = True
        self.data["methods"][0]["private"] = self.marker
        record = self.build()
        self.assertEqual(record["verdict"], "more-correct")
        for row in record["runs"]:
            self.assertEqual((row["modelWrites"], row["tokens"]), (4, 22))
            self.assertEqual((row["trials"], row["graded"], row["correct"]), (2, 2, 1))
            for name in ("pages", "withPage", "portalRequests", "mcpRequests"):
                self.assertIsNone(row[name])
        html = finding.render(record)
        self.assertNotIn(self.marker, html + json.dumps(record))
        self.assertIn("default-src 'none'", html)
        for text in ("<script", "href=", "src="):
            self.assertNotIn(text, html)
        for name in ("headline", "next", "limitations", "reproduce", "model", "evidence"):
            self.assertIn(record[name], html)
        self.tasks["questions"][0]["template"] = "hand"
        self.assertEqual(self.build()["reason"], "scope")

    def test_no_edit_label(self):
        self.plan["change"] = "unchanged"
        data = self.build()
        self.assertEqual(data["reason"], "drift")
        html = finding.render(data)
        self.assertIn("unchanged repeat", html)
        self.assertNotIn("scheduled edit", html)
        self.assertNotIn(">edited<", html)

    def test_zero_matched_grades(self):
        self.data["gate"]["methods"][0].update(matched=0, gained=0)
        self.data["methods"][0].update(coverage="inconclusive", common=0)
        result = self.build()
        self.assertEqual(result["verdict"], "inconclusive")
        self.assertEqual(result["methods"][0]["matched"], 0)
        self.assertEqual(result["extras"], 1)

    def test_invalid_required_fields(self):
        for key in ("manual", "runner", "platform"):
            with patch.dict(self.data, {key:self.marker}), self.assertRaises(Problem):
                self.build()
        for key in ("gained", "matched", "method"):
            with patch.dict(self.data["gate"]["methods"][0], {key:self.marker}), self.assertRaises(Problem):
                self.build()
        self.plan["slots"][0]["state"] = "omitted"
        with self.assertRaises(Problem):
            self.build()

    def test_empty_table_differs_from_error(self):
        call = dict(tool="fetch", state="error", trial=1, call=1, data=True, shown=True, turn=1,
                    requests=[1], clipped=False, chars=50)
        t = dict(question="q", outcome="correct", condition="fetch", attempt=1, turns=2, tool_calls=1)
        path = dict(trial=1, number=1, attempt=1, condition="fetch", turns=2, calls=[call],
                    coverageHeader=dict(version=1, field_limit=20000, column=False))
        req = dict(seq=1, purpose="task-fetch", method="GET", sent=True, outcome="response",
                   truncated=False, status=200)
        row = dict(view=dict(questions=[dict(id="q")], journeys=[path]), requests=[req])

        def evidence():
            return finding.page_evidence(row, dict(trials=[t]))

        self.assertEqual(evidence(), (0, 0, "Fetch error"))
        call.update(state="returned", coverage=dict(scope="page", limit=10, offset=0, state="measured",
                    length=50, kept=50, rows=0, rows_kept=0, total_status="reported", total=0, total_kept=True))
        self.assertEqual(evidence(), (0, 0, "Zero total"))
        call["coverage"].update(total_status="estimated")
        self.assertEqual(evidence(), (0, 0, "Unknown"))
        call["coverage"].update(total_status="reported", total=1, rows=1, rows_kept=1)
        self.assertEqual(evidence(), (1, 1, "Rows"))
        call["shown"] = False
        self.assertEqual(evidence(), (0, 0, "Unknown"))
        call["shown"] = True
        req["sent"] = False
        self.assertIsNone(evidence())

    def test_missing_or_inconsistent_preview(self):
        row = {"view": {"journeys": []}, "requests": []}
        self.assertIsNone(finding.page_evidence(row, self.tasks))
        self.assertIsNone(finding.page_evidence(row, dict(trials=[dict(condition="mcp")])))
        self.assertIsNone(finding.count(-1))
        self.assertIsNone(finding.count(10**14))
        self.assertEqual(finding.count(0), 0)

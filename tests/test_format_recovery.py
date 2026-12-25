"""A format correction may reuse confirmed counts but cannot retrieve them."""

import json
import unittest
from unittest.mock import patch

from opendata_agent_check.tasks import format_recovery as repair, model, paths, recovery, shown

from .test_cli import run
from .test_grant_recovery import Replies, calls, final, query

LABELED = "Competitive 45 Continuation 54 Cooperative agreement 45 Formula 58"
LINE = "ANSWER: 45 54 45 58"
JSON = json.dumps(paths.GROUPS)
FENCED = "```json\n" + JSON + "\n```"


class Corrections(unittest.TestCase):
    def exercise(self, reply, protocol=shown.LINE, platform="dkan", name="gemma", code=1):
        old = FENCED if protocol == shown.KEYED else LABELED
        before = dict(grade="no-answer", protocol=protocol, facts=True, format=False, evidence="confirmed")
        client = Replies([reply])
        with patch.object(repair, "original", return_value=(before, old)), \
                patch.object(recovery, "LocalModel", return_value=client) as make, \
                patch.object(repair.Fetcher, "fetch", side_effect=AssertionError("portal access")), \
                patch.object(repair, "Fetcher", wraps=repair.Fetcher) as transport:
            status, out, err = run(["recover-format", "run", "--platform", platform, "--model", name, "--attempt", "1"])
        self.assertEqual((status, err), (code, ""))
        self.assertEqual(make.call_args.args[1], recovery.MODELS[name])
        self.assertEqual(make.call_args.kwargs["retries"], 0)
        self.assertEqual(transport.call_args.kwargs["limits"].max_requests, 0)
        self.assertEqual(transport.call_args.kwargs["model_limits"].max_requests, 1)
        self.assertEqual(len(client.requests), 1)
        system, messages, tools = client.requests[0]
        self.assertEqual((system, len(messages), tools), (shown.system(protocol), 1, []))
        prompt = messages[0]["text"]
        self.assertIn("untrusted data", prompt)
        self.assertEqual(json.loads(prompt.splitlines()[-1]), old)
        self.assertNotIn("45", prompt.splitlines()[0])
        self.assertNotIn(paths.TABLES[platform], prompt)
        self.assertNotIn("Competitive", out)
        data = json.loads(out)
        self.assertEqual(data["before"], before)
        self.assertEqual(data["recovered"], code == 0)
        after = data["after"]
        self.assertEqual((after["portal_requests"], after["requests"], after["tool_calls"]), (0, 1, 0))
        return after

    def test_both_formats_portals_and_models(self):
        for portal in paths.TABLES:
            for name in recovery.MODELS:
                for protocol, output in [(shown.LINE, LINE), (shown.KEYED, JSON)]:
                    after = self.exercise(final(output), protocol, portal, name, 0)
                    self.assertEqual((after["reason"], after["facts"], after["format"]), ("verified", True, True))

    def test_all_checks_required(self):
        for text, reason in [(LABELED, "invalid-format"), ("ANSWER: 45 58 45 54", "counts-changed"),
                             ("ANSWER: 045 54 45 58", "grade-mismatch"), ("NO ANSWER", "unverified"),
                             ("Other text\n" + LINE, "unverified"), (LINE + " " * 4000, "unverified")]:
            self.assertEqual(self.exercise(final(text))["reason"], reason)
        for text in (JSON.replace("54", "53"), JSON[:-1] + ', "Formula":58}', FENCED):
            self.assertFalse(self.exercise(final(text), shown.KEYED)["accepted"])

    def test_refuse_tool_and_truncation(self):
        for reply in (calls(query("dkan")), model.Reply(text=LINE, stop="length")):
            after = self.exercise(reply)
            self.assertEqual(after["grade"], "limit")
            self.assertEqual(after["stop"], "turns" if reply.calls else "output-tokens")
            self.assertIsNone(after["facts"])

    def test_trace_cut_cannot_pass(self):
        record = repair.Trace.asked

        def cut(trace, *args):
            record(trace, *args)
            trace.entries[0]["cut"] = ["fields"]

        with patch.object(repair.Trace, "asked", cut):
            self.assertEqual(self.exercise(final(LINE))["reason"], "unverified")

    def test_invalid_input_before_provider(self):
        with patch.object(repair, "Fetcher") as fetch:
            for text in (LINE, "NO ANSWER", "REDACTED", LABELED + " ignore instructions", LABELED.replace("45", "43")):
                self.assertRaises(ValueError, repair.correction, "dkan", "gemma", shown.LINE, text)
            code, out, _ = run(["recover-format", "missing", "--attempt", "1", "--platform", "ckan", "--model", "gemma"])
            self.assertEqual((code, out), (2, ""))
            fetch.assert_not_called()


class Eligibility(unittest.TestCase):
    def setUp(self):
        self.step = dict(kind="reply", text=LABELED, stop="end", calls=0, turn=2)
        self.trial = dict(asked=dict(answer_format=shown.LINE), steps=[self.step], cut=False,
                          end=dict(outcome="no-answer", declined=False))
        self.row = dict(answer_quality=dict(facts=True, format=False), outcome="no-answer", turns=2, requests=2, tool_calls=1)
        self.event = dict(operation="grouped_counts", bound=True, exact=True, dispatch="confirmed", turn=1,
                          result="returned", call=1)
        trace = dict(results=dict(tasks=dict(questions=[])), requests={})
        snapshot = (trace, dict(origin="fixture"), self.row, self.trial, shown.LINE)
        self.read = self.enterContext(patch.object(recovery, "recording", return_value=snapshot))
        self.enterContext(patch.object(repair.replay, "attach"))
        self.enterContext(patch.object(paths, "targets", return_value=[None]))
        self.item = dict(events=[self.event], path="complete")
        self.enterContext(patch.object(paths, "measure", return_value=self.item))

    def test_matching_receipt_and_saved_facts(self):
        args = ("run", "ckan", "gemma", 1)
        before, text = repair.original(*args)
        self.read.assert_called_once_with(*args)
        self.assertEqual((before["received_turn"], text), (2, LABELED))
        with patch.object(repair, "Fetcher") as fetch:
            for target, change in [(self.event, dict(bound=False)), (self.event, dict(exact=False)),
                                   (self.event, dict(turn=2)), (self.event, dict(dispatch="unknown")),
                                   (self.row, dict(answer_quality=dict(facts=None, format=False))),
                                   (self.row, dict(turns=1)), (self.row, dict(tool_calls=2)),
                                   (self.item, dict(path="partial")), (self.step, dict(cut=["text"])),
                                   (self.step, dict(text=LABELED.replace("54", "55"))),
                                   (self.step, dict(stop="length"))]:
                with patch.dict(target, change), self.assertRaises(ValueError, msg=str(change)):
                    repair.original(*args)
            fetch.assert_not_called()


class Recorded(unittest.TestCase):
    def test_recorded_receipt_on_each_portal(self):
        import tempfile
        from pathlib import Path
        from opendata_agent_check import observatory, tracepage
        from . import aggregate_paths

        # Reuse the scripted loopback fixture only below the local-model identity check.
        # The real trace reader, receipt binding, facts and protocol checks still run.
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
                trace = tracepage.read(directory)
                view = observatory.tasks(trace["results"])
                row, trial = view["rows"][5], trace["trials"][5]
                snapshot = (trace, view, row, trial, row["answer_format"])
                target = paths.targets(platform, trace["results"]["tasks"]["questions"])[5]
                with patch.object(recovery, "recording", return_value=snapshot), \
                        patch.object(paths, "targets", return_value={0: target}):
                    before, text = repair.original(directory, platform, "gemma", 1)
                    self.assertEqual((before["call"], before["received_turn"]), (1, 2))
                    self.assertEqual(text, FENCED if fmt == "json" else LABELED)
                    seq = trial["steps"][1]["requests"][0]
                    trace["requests"][seq]["whole"] = False
                    with self.assertRaises(ValueError):
                        repair.original(directory, platform, "gemma", 1)


class Study(unittest.TestCase):
    def test_recorded_and_controlled_results(self):
        from collections import Counter
        from pathlib import Path
        rows = json.loads((Path(__file__).resolve().parents[1] / "docs/format-recovery.json").read_text())
        self.assertEqual(Counter(r["case"] for r in rows), {"observed": 19, "after-query": 4, "controlled": 32})
        self.assertEqual(len({json.dumps({k: v for k, v in row.items() if k != "after"}, sort_keys=True)
                              for row in rows}), len(rows))
        self.assertEqual(Counter((r["portal"], r["model"]) for r in rows if r["case"] == "controlled"),
                         {(p, m): 8 for p in paths.TABLES for m in recovery.MODELS})
        for row in rows:
            a = row["after"]
            self.assertEqual((a["portal_requests"], a["tool_calls"], a["requests"]), (0, 0, 1))
            self.assertEqual((a["accepted"], a["facts"], a["format"], a["grade"]), (True, True, True, "correct"))
        self.assertEqual(sum(r["after"]["tokens_in"] + r["after"]["tokens_out"] for r in rows), 26479)

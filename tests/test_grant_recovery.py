"""Bound the recovery opportunity and independently check the new answer."""

import json
import unittest
from unittest.mock import patch

from opendata_agent_check import aggregates
from opendata_agent_check.tasks import model, paths, recovery, shown

from . import test_aggregates
from .test_cli import run


class Replies(model.Model):
    def __init__(self, replies):
        self.replies = iter(replies)
        self.requests = []

    def complete(self, system, messages, tools, max_tokens, gate, until):
        self.requests.append((system, list(messages), tools))
        if not gate.before():
            raise model.ProviderError("budget", reason="gate")
        gate.after(True, (42, 16))
        return next(self.replies)


def query(platform, **changes):
    args = dict(table_id=paths.TABLES[platform], field="award_type")
    return model.Call("1", "grouped_counts", dict(args, **changes))


def final(text):
    return model.Reply(text=text, stop="end")


def calls(*entries):
    return model.Reply(calls=entries, stop="tool")


class Recovery(unittest.TestCase):
    setUp = test_aggregates.Inventory.setUp
    serve = test_aggregates.Inventory.serve

    def exercise(self, replies, platform="ckan", fmt=shown.KEYED, code=1):
        self.calls.clear()
        before = dict(grade="wrong", facts=False, format=True, protocol=fmt, accepted=False, evidence="no-call")
        self.model = Replies(replies)
        args = ["recover-grants", "recording", "--attempt", "1", "--platform", platform, "--model", "gemma"]
        with patch.dict(aggregates.ORIGINS, {platform: f"http://localhost:{self.portal.port}"}), \
                patch.object(recovery, "original", return_value=before), \
                patch.object(recovery, "LocalModel", return_value=self.model) as maker:
            rc, out, err = run(args)
        self.assertEqual((rc, err), (code, ""), out)
        self.assertEqual(maker.call_args.kwargs["retries"], 0)
        self.assertNotIn("Competitive", out)
        report = json.loads(out)
        self.assertEqual(report["before"], before)
        self.assertEqual(report["recovered"], code == 0)
        self.assertLessEqual(len(self.model.requests), 2)
        self.assertLessEqual(self.calls.count("grouped_counts"), 1)
        return report["after"]

    def test_recovered_on_both_portals(self):
        for p in paths.TABLES:
            for fmt, text in [(shown.KEYED, json.dumps(paths.GROUPS)), (shown.LINE, "ANSWER: 45 54 45 58")]:
                with patch.object(recovery.Trace, "asked", autospec=True, side_effect=recovery.Trace.asked) as asked:
                    after = self.exercise([calls(query(p)), final(text)], p, fmt, 0)
                self.assertEqual(asked.call_args.args[1:3], (1, 1))
                self.assertEqual(self.calls, ["page0", "page100", "page200", "grouped_counts"])
                self.assertEqual((after["queries"], after["requests"], after["tokens_in"]), (1, 2, 84))
                self.assertEqual(after["decision"]["received_turn"], 2)
                first, second = self.model.requests
                self.assertEqual(first[0], shown.system(fmt))
                self.assertEqual([t["name"] for t in first[2]], ["grouped_counts"])
                self.assertIn(recovery.FEEDBACK, first[1][0]["text"])
                self.assertEqual(len(first[1]), 1)
                self.assertNotIn("45 54", first[1][0]["text"])
                self.assertEqual(second[1][-1]["role"], "tool")

    def test_no_second_query_or_guess(self):
        q = query("ckan")
        good = final(json.dumps(paths.GROUPS))
        for attempts, count in [([good], 0), ([calls(q, q), good], 1), ([calls(q), calls(q), good], 1),
                                ([calls(query("ckan", field="other")), good], 0),
                                ([calls(query("dkan")), good], 0),
                                ([calls(model.Call("1", "fetch", {"url": "/"})), good], 0)]:
            after = self.exercise(attempts)
            self.assertEqual(after["queries"], count)
            self.assertLessEqual(after["tool_calls"], 1)
        self.assertEqual(self.exercise([good])["decision"]["reason"], "no-call")
        self.assertEqual(self.exercise([calls(q), calls(q), good])["stop"], "turns")

    def test_disagreement_format_and_stop(self):
        q = calls(query("ckan"))
        wrong = final(json.dumps(dict(paths.GROUPS, Formula=0)))
        good = json.dumps(paths.GROUPS)
        for reply, why in [(wrong, "counts-disagree"), (final("ANSWER: " + good), "invalid-format"),
                           (model.Reply(text=good, stop="length"), "submission-unknown")]:
            self.assertEqual(self.exercise([q, reply])["decision"]["reason"], why)
        with patch.object(recovery.Trace, "shown", return_value=None):
            self.assertEqual(self.exercise([q, final(good)])["decision"]["reason"], "delivery-unconfirmed")

    def test_mismatch_and_unsent(self):
        self.change = lambda name, doc: (200, {} if name == "grouped_counts" else doc)
        after = self.exercise([calls(query("ckan"))])
        self.assertEqual((after["queries"], after["replies"]), (1, 1))
        with patch.object(aggregates, "observed", return_value=dict(paths.GROUPS, Formula=0)):
            self.assertEqual(self.exercise([calls(query("ckan"))])["grade"], "refused")
        with patch.object(recovery, "operation_url", return_value="https://example.invalid/"):
            after = self.exercise([calls(query("ckan"))])
            self.assertTrue(after["attempted"])
            self.assertEqual(after["queries"], 0)

    def test_model_binding(self):
        client = recovery.LocalModel(None, recovery.MODELS["gemma"], retries=0)
        reply = dict(model=recovery.MODELS["gpt-oss"], choices=[dict(message={"content": "ok"}, finish_reason="stop")])
        with self.assertRaises(ValueError):
            client._reply(reply)
        reply["model"] = client.name
        self.assertEqual(client._reply(reply)[0], "ok")


class Eligibility(unittest.TestCase):
    def setUp(self):
        platform = "dkan"
        name = recovery.MODELS["gemma"]
        model_id = recovery.record.identity("openai", name, recovery.BASE)
        self.model = dict(provider="openai", name=name, id=model_id, local=True, max_tokens=4096)
        question = recovery.questions._hand(paths.question(platform, recovery.OP, True))
        entry = dict(id=question.id, template="hand", status="asked", fingerprint=question.fingerprint,
                     answer_format=shown.KEYED)
        origin = aggregates.ORIGINS[platform]
        section = dict(model=self.model, questions=[entry], prompt_version=shown.JSON_PROMPT_VERSION,
                       tool_version="1", conditions={"fetch-guided": {}}, judge=None, guidance="adapter",
                       limits=dict(attempts=1))
        self.row = dict(attempt=1, tool_calls=0, requests=1, turns=1, condition="fetch-guided",
                        outcome="no-answer", answer_format=shown.KEYED, answer_quality=dict(facts=None, format=False))
        self.view = dict(rows=[self.row], origin=origin, platform=platform, path="")
        self.asked = dict(sentence=recovery.grouped.grant_json(question.sentence), fields=[], attempt=1,
                          answer_format=shown.KEYED, guidance="never replay this instruction")
        self.step = dict(kind="reply", turn=1, stop="end", text="{}", calls=0)
        trial = dict(asked=self.asked, steps=[self.step], end=dict(outcome="no-answer", declined=False), cut=False)
        self.trace = dict(results=dict(run=dict(origin=origin), tasks=section), requests={}, trials=[trial],
                          data_tracking=True, tool_version="1", prompt_version=shown.JSON_PROMPT_VERSION, cut=False)
        self.enterContext(patch.object(recovery.tracepage, "read", return_value=self.trace))
        self.enterContext(patch.object(recovery.observatory, "tasks", return_value=self.view))

    def test_original_binding(self):
        args = ("ignored", "dkan", "gemma", 1)
        self.assertEqual(recovery.original(*args)["evidence"], "no-call")
        for target, update in [(self.row, dict(tool_calls=1)), (self.step, dict(calls=1)),
                               (self.step, dict(turn=2)), (self.step, dict(stop="length")),
                               (self.step, dict(cut=["text"])), (self.row, dict(requests=0)),
                               (self.asked, dict(sentence="different")), (self.asked, dict(guidance="")),
                               (self.model, dict(id="changed")), (self.model, dict(local=False)),
                               (self.trace, dict(tool_version="different")), (self.trace, dict(data_tracking=False)),
                               (self.trace, dict(requests=None)), (self.view, dict(platform="ckan")),
                               (self.row, dict(answer_format=shown.LINE)), (self.row, dict(attempt=2))]:
            with patch.dict(target, update), self.assertRaises(ValueError, msg=str(update)):
                recovery.original(*args)

    def test_reject_before_network(self):
        with patch.object(recovery, "Fetcher") as fetch:
            for model, attempt in [("gpt-oss", "1"), ("gemma", "2"), ("gemma", "0")]:
                code, out, err = run(["recover-grants", "ignored", "--platform", "dkan",
                                      "--model", model, "--attempt", attempt])
                self.assertEqual((code, out), (2, ""))
                self.assertNotIn("never replay", err)
            fetch.assert_not_called()


class Study(unittest.TestCase):
    def test_paired_totals(self):
        from pathlib import Path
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

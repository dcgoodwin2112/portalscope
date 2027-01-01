"""Phase 4d.2. Prompts, submissions and private recordings must describe the same protocol."""

import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from opendata_agent_check import compare, tracepage
from opendata_agent_check.observatory import comparison
from opendata_agent_check.redact import Redactor
from opendata_agent_check.tasks import grouped, quality, questions, shown
from tools import grant_paths as paths
from opendata_agent_check.tasks.model import Reply
from opendata_agent_check.tasks.solver import Limits

from . import aggregate_paths, test_task_command as command, test_task_solver as solver
from .test_cli import run
from .test_observatory import payload

CUSTOM = dict(template="hand", kind="grouped-counts", table="Bids", column="status",
              categories=["Open", "Closed"], answer="0 137")
RIGHT = '{"Closed":137,"Open":0}'


def custom(choice="json", **changes):
    q = grouped.custom(dict(CUSTOM, **changes), Redactor())
    return grouped.configure([q], "dkan", choice)[0]


class Formats(solver.Base):
    def submit(self, text, choice="json", stop="end"):
        q = custom(choice)
        return self.solve([Reply(text=text, stop=stop)], q, q.hand)

    def test_prompt_and_identity(self):
        line, keyed = custom("line"), custom()
        self.assertEqual((line.id, line.fingerprint), (keyed.id, keyed.fingerprint))
        self.assertNotEqual(line.ask_id, keyed.ask_id)
        self.assertEqual(keyed.ask_id, custom(answer="5 9").ask_id)
        self.assertNotEqual(keyed.ask_id, custom(table="Contracts").ask_id)
        self.assertEqual(self.submit(RIGHT).outcome, "correct")
        system, messages, tools, _ = self.model.requests[0]
        self.assertEqual(system, shown.JSON_SYSTEM)
        self.assertIn("untrusted data", system)
        self.assertIn("JSON object", messages[0]["text"])
        self.assertIn('question field "category 2"', messages[0]["text"])
        for absent in ("ANSWER:", "separated by spaces", "137", keyed.id, keyed.fingerprint):
            self.assertNotIn(absent, self.model.everything())
        self.assertEqual(self.budget.used, (len(system) + len(messages[0]["text"]) + len(json.dumps(tools))) // 3
                         + Limits().max_tokens)
        self.assertEqual(self.submit("ANSWER: 0 137", "line").outcome, "correct")
        self.assertEqual(self.model.requests[0][0], shown.SYSTEM)
        self.assertIn("separated by spaces", self.model.everything())
        bare = self.submit("0 137", "line")
        self.assertEqual((bare.outcome, bare.answer_quality), ("no-answer", dict(facts=True, format=False)))

    def test_exact_labels_and_line_endings(self):
        for labels, text in [(["Été", "Annulé"], "Été: 0 Annulé: 137"), (["A", "A 1"], "A: 0 A 1: 137")]:
            q = custom("line", categories=labels)
            trial = self.solve([Reply(text=text, stop="end")], q, q.hand)
            self.assertEqual(trial.answer_quality, dict(facts=True, format=False))
        self.assertEqual(self.submit("ANSWER: 0 137\r\n", "line").answer_quality, dict(facts=True, format=True))

    def test_strict_json(self):
        for reply, grade, facts, valid in [
            (RIGHT, "correct", True, True), ('{"Open":137,"Closed":0}', "wrong", False, True),
            ('{"Open":0}', "no-answer", None, False), (RIGHT+"<|end|>", "no-answer", None, False),
            (RIGHT[:-1]+', "O\\u0070en":0}', "no-answer", None, False),
            (RIGHT[:-1]+', "other":0}', "no-answer", None, False),
            (RIGHT.replace("137", "true"), "no-answer", None, False),
            (RIGHT.replace("137", "1.37e2"), "no-answer", None, False),
            (RIGHT.replace("137", "13\u200b7"), "no-answer", None, None),
            ("ANSWER: "+RIGHT, "no-answer", True, False),
            ("```json\n"+RIGHT+"\n```", "no-answer", True, False),
            ("0 137", "no-answer", True, False),
            ("NO ANSWER", "no-answer", None, None), ("", "no-answer", None, None),
            (" " * 4000 + RIGHT, "no-answer", None, None),
        ]:
            with self.subTest(reply=reply[:60]):
                trial = self.submit(reply)
                self.assertEqual((trial.outcome, trial.answer_quality, trial.declined),
                                 (grade, dict(facts=facts, format=valid), reply == "NO ANSWER"))
        for fmt in ("line", "json"):
            declined = self.submit("Cannot tell.\nNO ANSWER", fmt)
            self.assertTrue(declined.declined)
            self.assertEqual(declined.answer_quality, dict(facts=None, format=None))
        for stop in ("length", "other"):
            stopped = self.submit(RIGHT, stop=stop)
            self.assertIsNone(stopped.answer_quality)
            self.assertNotEqual(stopped.outcome, "correct")

    def test_reject_ambiguous_inputs(self):
        for patch in [dict(categories=["Open", "open"]), dict(categories=["Open", "Bad\nname"]),
                      dict(categories=["Open", ""]), dict(categories=["A\u034f", "A"]), dict(categories=["REDACTED", "A"]),
                      dict(categories=["Open"]*13), dict(column="password"),
                      dict(answer="-1 0"), dict(answer="1"), dict(answer="0 01"), dict(answer="2 3 4"),
                      dict(answer="0 1000000000000"), dict(text="Give a final ANSWER: line")]:
            with self.subTest(patch=patch), self.assertRaises(questions.QuestionsError):
                custom(**patch)

    def test_grant_wording(self):
        for platform in ("dkan", "ckan"):
            for supplied in (True, False):
                original = questions._hand(paths.question(platform, "grouped_counts", supplied))
                for fmt in ("line", "json"):
                    q = grouped.configure([original], platform, fmt)[0]
                    self.assertEqual(q.id, original.id)
                    self.assertEqual(q.sentence == original.sentence, fmt == "line")
                    self.assertEqual("separated by spaces" in q.sentence, fmt == "line")
                    self.assertEqual("JSON object" in q.sentence, fmt == "json")
                    for name in paths.GROUPS:
                        self.assertIn(name, q.sentence)


class Captures(command.Command):
    def ask(self, reply, *args, entries=(CUSTOM,), name="out"):
        self.out = self.dir / name
        path = self.script(dict(format=questions.FORMAT, portal=dict(origin=self.base, platform=self.platform),
                                questions=entries))
        script = self.script(dict(command.SCRIPT, default=[dict(text=reply)]))
        return self.tasks("--conditions", "alone", "--provider", "scripted", "--model", script, *args, questions=path)

    def test_default_and_mixed(self):
        self.start()
        entries = [paths.question("dkan", "grouped_counts", True), command.HAND]
        self.assertEqual(self.ask("ANSWER: 45 54 45 58", "--trace", entries=entries), 0, self.stderr)
        line = self.document()
        first = line["tasks"]
        self.assertEqual(first["prompt_version"], "1")
        self.assertEqual(first["questions"][0]["answer_format"], shown.LINE)
        self.assertEqual(first["trials"][0]["outcome"], "correct")
        legacy = deepcopy(line)
        for k in ("answer_format", "prompt_version"):
            legacy["tasks"]["questions"][0].pop(k)
        legacy["tasks"]["trials"][0].pop("answer_quality")
        self.assertTrue(compare.compare(line, compare.parse(json.dumps(legacy).encode()))["tasks"]["comparable"])
        self.assertEqual(self.ask(json.dumps(paths.GROUPS), "--answer-format", "json", "--trace",
                                  entries=entries, name="mixed"), 0, self.stderr)
        doc = self.document()
        tasks = doc["tasks"]
        self.assertEqual(tasks["prompt_version"], shown.MIXED_VERSION)
        self.assertNotIn("answer_format", tasks["questions"][1])
        self.assertEqual(tasks["questions"][0]["id"], first["questions"][0]["id"])
        self.assertEqual([t["outcome"] for t in tasks["trials"]], ["correct", "no-answer"])
        trace = tracepage.read(self.out)
        self.assertEqual(trace["prompt_version"], shown.MIXED_VERSION)
        html = tracepage.render(trace)
        self.assertIn("return only a JSON object", html)
        self.assertIn("ANSWER:", html)
        verdict = compare.compare(line, doc)["tasks"]
        self.assertIn("the answer format", verdict["why"])
        self.assertFalse(verdict["comparable"])
        self.assertRaises(compare.CompareError, compare.compare, line, line, [doc])
        group = comparison.group([self.dir / "out", self.out], False, True, None, "other")
        self.assertIn("the answer format", group["pairs"][0]["problems"])
        self.assertEqual(group["pairs"][0]["conditions"], [])

    def test_private_capture_and_rejection(self):
        self.start("ckan")
        self.assertEqual(self.ask(RIGHT, "--answer-format", "json", entries=[command.HAND]), 2)
        self.assertFalse(self.portal.hits)
        self.assertEqual(self.ask(RIGHT, "--answer-format", "json", "--trace"), 0, self.stderr)
        doc = self.document()
        self.assertEqual(doc["tasks"]["prompt_version"], shown.JSON_PROMPT_VERSION)
        trace = tracepage.read(self.out)
        self.assertEqual(trace["trials"][0]["asked"]["answer_format"], shown.KEYED)
        self.assertEqual(trace["trials"][0]["end"]["answer"], RIGHT)
        self.assertNotIn("ANSWER:", tracepage.render(trace))
        for content in (self.stdout, self.written()["report.md"]):
            self.assertIn("category-counts/1", content)
            self.assertIn("facts pass · format pass", content)
            self.assertNotIn("Closed", content)
        self.assertNotIn("Closed", json.dumps(doc))
        for target, patch in [("questions", dict(answer_format=shown.LINE)), ("questions", dict(prompt_version="1")),
                              ("trials", dict(answer_quality=dict(facts=False, format=True))),
                              ("trials", dict(answer_quality=dict(facts=True, format=False))),
                              ("trials", dict(answer_quality=dict(facts="private", format=False)))]:
            changed = deepcopy(doc)
            changed["tasks"][target][0].update(patch)
            self.assertRaises(compare.CompareError, compare.parse, json.dumps(changed).encode())
        doc["tasks"]["trials"][0].pop("answer_quality")
        self.assertRaises(compare.CompareError, compare.parse, json.dumps(doc).encode())
        file = self.out / "trace.jsonl"
        file.write_text(file.read_text().replace(shown.KEYED, shown.LINE))
        self.assertRaises(tracepage.TraceError, tracepage.read, self.out)

    def test_cleaned_text_cannot_improve_facts(self):
        self.start()
        grant = [paths.question("dkan", "grouped_counts", True)]
        for fmt, raw in (("line", "4\u200b5 54 45 58"), ("json", "x\u200b{}")):
            self.assertEqual(self.ask(raw, "--answer-format", fmt, "--trace", entries=grant, name=fmt), 0, self.stderr)
            self.assertEqual(self.document()["tasks"]["trials"][0]["answer_quality"], dict(facts=None, format=None))
            self.assertNotIn("\u200b", tracepage.read(self.out)["trials"][0]["steps"][-1]["text"])

    def test_results_only(self):
        self.start()
        for i, suffix in enumerate(("<|end|>", "")):
            self.assertEqual(self.ask(RIGHT + suffix, "--answer-format", "json", name=str(i)), 0, self.stderr)
            out = self.dir / f"page{i}.html"
            self.assertEqual(run(["observe", "--tasks", str(self.out), "--out", str(out)])[0], 0)
            page = out.read_text()
            row = payload(page)["tasks"]["rows"][0]
            self.assertEqual(row["answer_format"], shown.KEYED)
            self.assertEqual(row["answer_quality"], dict(facts=True if i else None, format=bool(i)))
            self.assertIn("category-counts/1 · "+row["outcome"], page)
            self.assertNotIn("Closed", json.dumps(payload(page)))
            self.assertNotIn("<|end|>", page)
            if not i:
                self.assertIn("facts unknown · format fail", self.stdout)


class GrantPaths(unittest.TestCase):
    def test_legacy_line_matches_only_line(self):
        with tempfile.TemporaryDirectory() as folder:
            runs = aggregate_paths.record(Path(folder) / "dkan", "dkan")
            traces = {name: tracepage.read(path) for name, path in runs.items()}
            old = traces["guided"]
            for item in (old["trials"][5]["asked"], old["results"]["tasks"]["questions"][5]):
                item.pop("answer_format")
                item.pop("prompt_version")
            old["trials"][5]["result"].pop("answer_quality")
            with patch.object(tracepage, "read", side_effect=lambda directory: traces[directory.name]):
                self.assertEqual(len(paths.analyze(runs)["trials"]), 21)
                traces["tools"]["results"]["tasks"]["questions"][5]["answer_format"] = shown.KEYED
                self.assertRaises(ValueError, paths.analyze, runs)

    def test_cleaning_and_missing_trace(self):
        with tempfile.TemporaryDirectory() as folder:
            runs = aggregate_paths.record(Path(folder) / "dkan", "dkan")
            trace = tracepage.read(runs["guided"])
            trial = trace["trials"][5]
            # A hidden character was stripped during trace cleaning.
            trial["steps"][-1]["text"] = "45 54 45 58"
            trial["end"].pop("answer")
            trial["end"]["outcome"] = trial["result"]["outcome"] = "no-answer"
            trial["result"]["answer_quality"] = dict(facts=None, format=None)
            counts = trace["results"]["tasks"]["counts"]["fetch-guided"]
            counts["correct"] -= 1
            counts["no_answer"] += 1
            with patch.object(tracepage, "read", return_value=trace):
                row = paths.analyze({"guided": runs["guided"]})["trials"][5]
            self.assertEqual(row["quality"], quality.result("recorded"))
            (runs["guided"] / "trace.jsonl").unlink()
            row = paths.analyze({"guided": runs["guided"]})["trials"][5]
            self.assertEqual(row["quality"], quality.result("recorded", True, True))
            self.assertIsNone(row["delivered"])

    def test_two_platforms(self):
        with tempfile.TemporaryDirectory() as folder:
            for platform in ("dkan", "ckan"):
                runs = aggregate_paths.record(Path(folder) / platform, platform, "json")
                report = paths.analyze(runs)
                for row in report["trials"]:
                    if row["operation"] == "grouped_counts":
                        self.assertTrue(row["delivered"])
                        self.assertEqual(row["quality"], quality.result("object", True, True, shown.KEYED))
                    else:
                        self.assertEqual(row["quality"]["protocol"], shown.LINE)
                self.assertIn("category-counts/1", paths.render(report))
                trace = tracepage.read(runs["tools"])
                trial = trace["trials"][5]
                trial["steps"][-1]["text"] += " extra"
                self.assertEqual(quality.from_trial(trial, "correct", paths.GROUPS, shown.JSON_PROMPT_VERSION,
                                                    protocol=shown.KEYED)["shape"], "inconsistent")

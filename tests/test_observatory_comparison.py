import json
import tempfile
import unittest
from pathlib import Path

from opendata_agent_check import compare
from opendata_agent_check.tasks import exposure

from . import comparison_demo
from .test_cli import run
from .test_observatory import payload


class Comparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name) / "fixture"
        cls.page, cls.summary = comparison_demo.demo(cls.root)
        cls.groups = payload(cls.page.read_text())["comparison"]["groups"]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "out.html"

    def export(self, *args):
        code, text, err = run(["observe", *map(str, args), "--out", str(self.out)])
        self.assertEqual(code, 0, err)
        self.assertNotIn("Traceback", err)
        return payload(self.out.read_text())["comparison"]["groups"], text

    def edited(self, name, change):
        doc = compare.load(self.root / name)
        change(doc)
        path = self.out.parent / (name + ".json")
        path.write_text(json.dumps(doc))
        return path

    def test_pairs_and_exposure_match_cli(self):
        group, checks = self.groups
        self.assertTrue(checks["portal"])
        runs = [compare.load(self.root / role) for role in ("before", "after", "repeat")]
        for i, pair in enumerate(group["pairs"]):
            expected = compare.compare(runs[0], runs[1+i], [runs[2-i]])["tasks"]["conditions"]
            for c, ref in zip(pair["conditions"], expected, strict=True):
                for key in ("condition", "pairs", "before", "after", "scheduled", "before_all", "after_all", "moved"):
                    self.assertEqual(c[key], ref[key])
                self.assertEqual(len(c["trials"]), c["pairs"])
                self.assertEqual(c["sides"][1]["exposure"]["asked"], 2)
            direct, guided = pair["conditions"]
            self.assertEqual(guided["delta"], 1-i)
            self.assertEqual(guided["sides"][1]["timely"], 2 if not i else 0)
            self.assertEqual(direct["delta"], 0)
            self.assertEqual(direct["sides"][1]["delivery"], "2 absent" if i else "2 cut from input")
        self.assertIn("After · 2/2 correct on common pairs · 2/2 correct of completed · 2/2 correct of scheduled · 2 in time", self.summary)
        self.assertIn("2 cut from input", self.page.read_text().split("</noscript>")[0])
        self.assertIn("2/2 trials requested the path · 3 sent", self.summary)

    def test_stale_changed_and_missing_answer_excluded(self):
        def modify(d):
            q, other = d["tasks"]["questions"]
            q["status"] = "stale"
            other["fingerprint"] = "changed"
        after = self.edited("after", modify)
        groups, text = self.export("--tasks", self.root/"before", "--after-tasks", after, "--change", "other")
        self.assertIn("Before asked / After stale", text)
        self.assertIn("changed answer fingerprint", text)
        self.assertEqual(groups[0]["pairs"][0]["conditions"][0]["scheduled"], 0)
        doc = compare.load(self.root / "before")
        doc["tasks"]["questions"][0]["fingerprint"] = None
        self.assertEqual(compare.compare(doc, doc)["tasks"]["conditions"][0]["pairs"], 1)

    def test_mismatch_and_independent_sets(self):
        after = self.edited("after", lambda d: d["tasks"]["model"].update(id="other"))
        groups, text = self.export("--tasks", self.root/"before", "--after-tasks", after, "--change", "other",
                                   "--tasks", self.root/"before", "--after-tasks", self.root/"after")
        self.assertIn("No comparison · the model", text)
        self.assertEqual(groups[0]["pairs"][0]["conditions"], [])
        self.assertEqual(len(groups[0]["runs"]), 2)
        self.assertEqual(groups[1]["pairs"][0]["conditions"][1]["delta"], 1)
        self.assertNotIn("replay", self.out.read_text().split('<script id="run"')[1].split("</script>")[0])
        self.assertIn("2 unknown", text)

    def test_repeat_must_match(self):
        repeat = self.edited("repeat", lambda d: d["tasks"]["limits"].update(turns=7))
        groups, text = self.export("--tasks", self.root/"before", "--after-tasks", self.root/"after",
                                   "--repeat-tasks", repeat, "--change", "other")
        self.assertIn("Repeat differs", text)
        self.assertFalse(any(p["conditions"] for p in groups[0]["pairs"]))

    def test_repeat_dropout_changes_common_only(self):
        def modify(d):
            t = d["tasks"]
            row = next(r for r in t["trials"] if r["condition"] == "fetch-guided" and r["outcome"] == "wrong")
            row.update(outcome="limit", reason="time")
            t["counts"]["fetch-guided"].update(completed=1, wrong=0, cut={"limit.time": 1})
        repeat = self.edited("repeat", modify)
        groups, text = self.export("--tasks", self.root/"before", "--after-tasks", self.root/"after",
                                   "--repeat-tasks", repeat, "--change", "column-guidance")
        first, second = [p["conditions"][1] for p in groups[0]["pairs"]]
        self.assertEqual((first["pairs"], first["after"], first["after_all"], first["scheduled"]), (1, 1, 2, 2))
        self.assertEqual(second["sides"][1]["completed"], 1)
        self.assertEqual(second["sides"][1]["incomplete"], "1 limit")
        self.assertIn("Repeat · 1/1 correct on common pairs · 1/1 correct of completed · 1/2 correct of scheduled", text)

    def test_coverage_separate_and_inert(self):
        def modify(d):
            d["sample"]["datasets"][0]["key"] = "other"
            for f in d["findings"]:
                if f["id"] in ("access.robots", "catalogue.licence"):
                    f.update(status="fail")
            d["tool"]["version"] = "</script><svg onload=bad()>"
        changed = self.edited("after-checks", modify)
        groups, text = self.export("--checks", self.root/"before-checks", "--after-checks", changed, "--change", "other")
        pair = groups[0]["pairs"][0]
        self.assertEqual([c["id"] for c in pair["changed"]], ["access.robots"])
        self.assertIn("sampled different datasets", pair["coverage"][0]["why"])
        self.assertIn("coverage · catalogue.licence", text)
        self.assertNotIn("</script><svg", self.out.read_text())

    def test_unread_path_and_unrelated_note(self):
        groups, text = self.export("--tasks", self.root/"before", "--after-tasks", self.root/"after",
                                   "--include-trace", "--change", "llms-txt")
        s = groups[0]["pairs"][0]["conditions"][1]["sides"][1]
        self.assertEqual((s["timely"], s["unknown"], s["exposure"]["asked"]), (0, 2, 0))
        self.assertIn("0/2 trials requested the path", text)
        legacy = b'{"purpose":"task-fetch","url":"/llms.txt","sent":true,"condition":"fetch"}'
        self.assertIsNone(exposure.verified([json.loads(legacy)], [{"condition": "fetch"}], "/llms.txt", "https://x"))

    def test_verified_log_counts_parsed_fetches_and_rejects_ambiguous_paths(self):
        from opendata_agent_check import tracepage
        entries = []
        entry = dict(seq=1, purpose="task-fetch", trial=1, condition="fetch", url="https://x/llms.txt",
                     method="GET", sent=True, status=200)
        body = json.dumps(entry).replace("task-fetch", r"task\u002dfetch").encode()
        tracepage._requests(body, {}, fetches=entries)
        def measure():
            return exposure.verified(entries, [{"condition": "fetch"}], "/llms.txt", "https://x")
        self.assertEqual(measure()["fetch"]["asked"], 1)
        for url in ("", "https://y/llms.txt", "https://x/REDACTED", "[unparseable-url]"):
            entries[0]["url"] = url
            self.assertIsNone(measure())

    def test_ambiguous_purpose_and_masked_version(self):
        from opendata_agent_check import tracepage
        entries = []
        body = b'{"seq":1,"trial":1,"condition":"fetch","url":"https://x/llms.txt","method":"GET","sent":true}'
        tracepage._requests(body, {1}, fetches=entries)
        self.assertIsNone(exposure.verified(entries, [{"condition": "fetch"}], "/llms.txt", "https://x"))
        after = self.edited("after", lambda d: d["tool"].update(version="HIDDEN\u200bVALUE"))
        groups, text = self.export("--tasks", self.root/"before", "--after-tasks", after, "--change", "other")
        self.assertIn("different tool versions", text)
        self.assertNotIn("HIDDENVALUE", text + self.out.read_text())

    def test_cli_labels_stay_on_one_line(self):
        from opendata_agent_check.observatory.comparison import lines
        line, = lines(dict(change="demo\nAfter · forged", groups=[]))
        self.assertNotIn("\n", line)
        self.assertIn("demo After", line)

    def test_ambiguous_findings_refused(self):
        def duplicate(doc):
            doc["findings"].append(doc["findings"][0])
        path = self.edited("after-checks", duplicate)
        code, _, err = run(["observe", "--checks", str(self.root / "before-checks"), "--after-checks", str(path),
                            "--change", "other", "--out", str(self.out)])
        self.assertEqual(code, 2)
        self.assertIn("duplicate", err)
        self.assertFalse(self.out.exists())

    def test_no_answer_stays_distinct(self):
        def abstain(doc):
            t = doc["tasks"]
            row = next(r for r in t["trials"] if r["condition"] == "fetch-guided" and r["outcome"] == "wrong")
            row.update(outcome="no-answer")
            t["counts"]["fetch-guided"].update(wrong=0, no_answer=1)
        before = self.edited("before", abstain)
        groups, text = self.export("--tasks", before, "--after-tasks", self.root/"after", "--change", "other")
        first = groups[0]["pairs"][0]["conditions"][1]
        self.assertEqual(first["trials"][0]["outcomes"], ["no-answer", "correct"])
        self.assertEqual(first["pairs"], 2)

    def test_matching_runs_still_require_a_declared_change(self):
        code, _, err = run(["observe", "--tasks", str(self.root/"before"), "--after-tasks", str(self.root/"after"),
                            "--out", str(self.out)])
        self.assertEqual(code, 2)
        self.assertIn("needs one --change", err)
        self.assertFalse(self.out.exists())

    def test_fail_closed(self):
        for args in (["--change", "other"], ["--tasks", "a", "--after-tasks", "b"],
                     ["--tasks", "a", "--after-tasks", "b", "--change", "other", "--change-path", "/?secret=s"],
                     ["--checks", str(self.root/"before-checks"), "--after-checks", str(self.root/"after-checks")]):
            code, _, err = run(["observe", *args, "--out", str(self.out)])
            self.assertEqual(code, 2)
            self.assertNotIn("secret", err)
            self.assertFalse(self.out.exists())

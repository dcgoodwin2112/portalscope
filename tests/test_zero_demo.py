"""The DKAN zero-awards story reconstructs fixed measurements, never a private trace."""

import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import stat
import tempfile
import unittest
from unittest.mock import patch

from opendata_agent_check import observatory
from opendata_agent_check.observatory import twin, zero
from opendata_agent_check.tasks import paths, quality

from .ckan_guidance import sample
from .test_cli import run
from .test_observatory import payload


class ZeroDemo(unittest.TestCase):
    def test_all_source_rows(self):
        rows, _ = sample()
        self.assertEqual(hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(), twin.ROWS_SHA)
        data = zero.snapshot()
        self.assertEqual(data["labels"], list(paths.GROUPS))
        self.assertEqual([data["labels"][int(i)] for i in data["types"]], [r["award_type"] for r in rows])
        self.assertEqual(data["counts"], [45, 54, 45, 58])
        self.assertEqual(sum(data["counts"]), 202)

    def test_attempts_and_limits(self):
        data = payload(observatory.zero_demo())
        rows = data["trials"]
        self.assertEqual([(r["round"], r["attempt"]) for r in rows],
                         [(n, a) for n in range(1, 5) for a in (1, 2)])
        for i, row in enumerate(rows):
            value = dict(zip(data["labels"], row["answer"], strict=True))
            check = quality.check(json.dumps(value), paths.GROUPS, quality.KEYED)
            self.assertTrue(check["format"])
            self.assertIs(row["matches"], check["facts"])
            self.assertIs(row["received"], i not in (3, 4, 5))
            self.assertEqual(row["calls"], int(row["received"]))
            self.assertIs(row["supported"], row["received"] and check["facts"])
        self.assertEqual(rows[data["featured"]], dict(round=3, attempt=2, calls=0, received=False,
                         answer=[0]*4, matches=False, supported=False))
        self.assertEqual(rows[data["comparison"]], dict(round=4, attempt=1, calls=1, received=True,
                         answer=[45, 54, 45, 58], matches=True, supported=True))
        self.assertEqual([r["answer"] for r in rows[3:5]], [[15, 20, 5, 10], [1, 0, 0, 1]])
        self.assertEqual(Counter(r["supported"] for r in rows), {True: 5, False: 3})

    def test_requires_both_checks(self):
        with patch.object(zero, "TRIALS", ((1, 1, 0, False, (45, 54, 45, 58)), (1, 2, 1, True, (0, 0, 0, 0)))):
            self.assertEqual([r["supported"] for r in zero.snapshot()["trials"]], [False, False])

    def test_exclusive_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "demo.html")
            command = ["observe", "--zero-demo", "--out", str(path)]
            for option in (["--minimum-demo"], ["--maximum-demo"], ["--quality-demo"], ["--include-trace"],
                           ["--grant-source", ""], ["--tasks", "private"], ["--checks", ""], ["--agent-paths", "tools"]):
                code, _, err = run(command + option)
                self.assertEqual(code, 2)
                self.assertIn("only accepts --out", err)
                self.assertFalse(path.exists())
            code, out, err = run(command)
            self.assertEqual(code, 0, err)
            self.assertIn("DKAN zero awards", out)
            self.assertEqual(path.read_text(), observatory.zero_demo())
            self.assertEqual(stat.S_IMODE(path.stat().st_mode) & 0o077, 0)
            self.assertEqual(run(command)[0], 2)

    def test_fixed_export_and_fallback(self):
        page = observatory.zero_demo()
        self.assertEqual(payload(page), json.loads(json.dumps(zero.snapshot())))
        for tag in ("style", "script"):
            source = re.search(f"<{tag}>(.*?)</{tag}>", page, re.S)[1]
            digest = base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{digest}'", page)
        for part in ("default-src", "base-uri", "form-action", "connect-src"):
            self.assertIn(part + " 'none'", page)
        for token in ("unsafe-inline", ".innerHTML", "eval(", "fetch(", "private/", "trace.jsonl",
                      " src=", "localhost", "127.0.0.1", "table_id", "@STATIC@", "@DATA@"):
            self.assertNotIn(token, page)
        fallback = re.search("<noscript>(.*?)</noscript>", page, re.S)[1]
        for fact in ("round 3, attempt 2", "no tool call", "round 4, attempt 1", "45, 54, 45 and 58",
                     "202", "eight", "five"):
            self.assertIn(fact, fallback)
        self.assertIn(".zero #", page)

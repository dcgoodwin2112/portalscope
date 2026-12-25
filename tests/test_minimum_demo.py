"""Offline DKAN case. Regenerate all positions independently from the pinned grant source."""

import base64
import hashlib
import json
from pathlib import Path
import re
import stat
import tempfile
import unittest

from opendata_agent_check import observatory
from opendata_agent_check.observatory import twin

from .ckan_guidance import sample
from .test_cli import run
from .test_observatory import payload


class MinimumDemo(unittest.TestCase):
    def test_amount_positions(self):
        rows, _ = sample()
        digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
        self.assertEqual(digest, twin.ROWS_SHA)
        # The recorded fields-first envelope ends just before the first award.
        offset = 1003
        expected = []
        for row in rows:
            dollars = row["amount_usd"]
            record = json.dumps(dict(row, amount_usd=str(dollars)), ensure_ascii=False)
            token = f'"amount_usd": "{dollars}"'
            expected.append([int(dollars), offset + record.index(token) + len(token)])
            offset += len(record) + len(", ")
        self.assertEqual(payload(observatory.minimum_demo()),
                         {"limit": 20000, "size": 35213, "awards": expected})

    def test_reconstructed_minima(self):
        awards = payload(observatory.minimum_demo())["awards"]
        for cutoff, count, lowest in (
            (0, 0, None), (1128, 0, None), (1129, 1, (504750, 1)),
            (4342, 20, (16500, 20)), (20000, 113, (16500, 20)),
            (32523, 187, (16500, 20)), (32524, 188, (13000, 188)),
            (35213, 202, (13000, 188)),
        ):
            with self.subTest(cutoff=cutoff):
                visible = [(amount, i) for i, (amount, end) in enumerate(awards, 1) if end <= cutoff]
                self.assertEqual(len(visible), count)
                self.assertEqual(min(visible, default=None), lowest)

    def test_isolation_and_fallback(self):
        page = observatory.minimum_demo()
        for tag in ("style", "script"):
            source = re.search(f"<{tag}>(.*?)</{tag}>", page, re.S)[1]
            digest = base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{digest}'", page)
        for part in ("default-src", "base-uri", "form-action", "connect-src"):
            self.assertIn(part + " 'none'", page)
        for forbidden in ("unsafe-inline", ".innerHTML", "eval(", "fetch(", "private/", "trace.jsonl", " src="):
            self.assertNotIn(forbidden, page)
        fallback = re.search("<noscript>(.*?)</noscript>", page, re.S)[1]
        for fact in ("10,000", "500", "202", "20,000", "35,213", "113", "$16,500", "row 20",
                     "$13,000", "row 188", "32,524", "0/4", "4/4"):
            self.assertIn(fact, fallback)

    def test_standalone_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "demo.html")
            command = ["observe", "--minimum-demo", "--out", str(path)]
            for option in ("checks", "tasks", "after-tasks", "repeat-tasks", "after-checks",
                           "repeat-checks", "change", "change-path", "include-trace", "grant-source"):
                extra = [] if option == "include-trace" else ["other" if option == "change" else ""]
                code, _, err = run([*command, "--" + option, *extra])
                self.assertEqual(code, 2)
                self.assertIn("--minimum-demo only accepts --out", err)
                self.assertFalse(path.exists())
            code, _, err = run(command)
            self.assertEqual(code, 0, err)
            self.assertEqual(path.read_text(encoding="utf-8"), observatory.minimum_demo())
            self.assertEqual(stat.S_IMODE(path.stat().st_mode) & 0o077, 0)
            self.assertEqual(run(command)[0], 2)

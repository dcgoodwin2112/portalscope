"""The CKAN maximum case is a public reconstruction with no private inputs."""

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


class MaximumDemo(unittest.TestCase):
    def test_source_and_pages(self):
        rows, _ = sample()
        self.assertEqual(hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(), twin.ROWS_SHA)
        data = payload(observatory.maximum_demo())
        self.assertEqual(data, {"amounts": [r["amount_usd"] for r in rows], "pageSize": 10, "calls": 8})
        amounts = data["amounts"]
        self.assertEqual(len(amounts), 202)
        for call in range(1, data["calls"] + 1):
            end = call * data["pageSize"]
            visible = amounts[:end]
            high = max(visible)
            self.assertEqual((high, visible.index(high) + 1), (715250, 5) if call == 1 else (977000, 14))

    def test_unfetched_maximum(self):
        data = payload(observatory.maximum_demo())
        amounts = data["amounts"]
        end = data["calls"] * data["pageSize"]
        self.assertEqual(end, 80)
        self.assertEqual(max(amounts) - max(amounts[:end]), 14500)
        self.assertEqual(amounts.count(max(amounts)), 1)
        for n in (80, 87, 88, 90, 202):
            high = max(amounts[:n])
            self.assertEqual((high, amounts.index(high) + 1), (977000, 14) if n < 88 else (991500, 88))

    def test_standalone_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "demo.html")
            command = ["observe", "--maximum-demo", "--out", str(path)]
            for option in ("checks", "tasks", "after-tasks", "repeat-tasks", "after-checks",
                           "repeat-checks", "change", "change-path", "include-trace", "grant-source", "minimum-demo"):
                extra = [] if option in ("include-trace", "minimum-demo") else ["other" if option == "change" else ""]
                with self.subTest(option=option):
                    code, _, err = run([*command, "--" + option, *extra])
                    self.assertEqual(code, 2)
                    self.assertIn("only accepts --out", err)
                    self.assertFalse(path.exists())
            code, out, err = run(command)
            self.assertEqual(code, 0, err)
            self.assertIn("CKAN maximum", out)
            self.assertEqual(path.read_text(encoding="utf-8"), observatory.maximum_demo())
            self.assertEqual(stat.S_IMODE(path.stat().st_mode) & 0o077, 0)
            self.assertEqual(run(command)[0], 2)

    def test_isolation_and_fallback(self):
        page = observatory.maximum_demo()
        for tag in ("style", "script"):
            source = re.search(f"<{tag}>(.*?)</{tag}>", page, re.S)[1]
            digest = base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{digest}'", page)
        for part in ("default-src", "base-uri", "form-action", "connect-src"):
            self.assertIn(part + " 'none'", page)
        for token in ("unsafe-inline", ".innerHTML", "eval(", "fetch(", "private/", "trace.jsonl",
                      " src=", "localhost", "127.0.0.1", "DKAN", "@STATIC@", "@DATA@"):
            self.assertNotIn(token, page)
        fallback = re.search("<noscript>(.*?)</noscript>", page, re.S)[1]
        for fact in ("80 of 202", "row 14", "row 88", "$977,000", "$991,500", "$14,500",
                     "Page 9 was never requested", "0/4", "4/4"):
            self.assertIn(fact, fallback)

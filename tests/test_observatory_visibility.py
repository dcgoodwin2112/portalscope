"""Exercise genuine captures through the reader, CLI and offline exports."""

import hashlib
import json
import shutil
import unittest

from opendata_agent_check import tracepage
from opendata_agent_check.observatory import data_visibility

from . import test_data_visibility as sample
from .test_cli import run
from .test_observatory import payload


def compact(query):
    doc = sample.response("dkan", int(query["limit"][0]))
    doc["results"] = [{sample.COLUMN: row[sample.COLUMN]} for row in doc["results"]]
    doc["query"]["properties"] = [sample.COLUMN]
    return 200, doc


def comparison(case):
    return ["--tasks", case.dir/"before", "--after-tasks", case.dir/"after",
            "--repeat-tasks", case.dir/"repeat", "--change", "other"]


def record(helper):
    case = helper.site("dkan")
    args = helper.options(case, guidance=True)
    helper.play(case, "before", [10, 500], *args)
    helper.play(case, "repeat", [10, 500], *args)
    case.portal.routes[sample.DKAN] = sample.fixtures.route(compact)
    # The same fixed answer keeps this a demonstration of input coverage alone.
    helper.play(case, "after", [10, 500], *args)
    return case


class Visibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helper = sample.Replay()
        cls.addClassCleanup(helper.doCleanups)
        cls.case = record(helper)
        cls.root = cls.case.dir
        cls.source = cls.root / "before"
        ckan = helper.site("ckan")
        cls.other = ckan.dir
        for name, limits, kwargs in (("both", [(10, 500)], {}), ("budget", [500]*4, {}),
                                     ("error", [10], dict(final={"error": "network"})),
                                     ("retry", [10000, 500], dict(condition="fetch"))):
            helper.play(ckan, name, limits, *helper.options(ckan), **kwargs)
        helper.play(ckan, "legacy", [10])
        helper.play(ckan, "rows", [10], *helper.options(ckan, column=False))

    def export(self, *args, trace=True):
        self.exports = getattr(self, "exports", 0) + 1
        out = self.root / f"{self.id()}-{self.exports}.html"
        code, text, err = run(["observe", *map(str, args), *(["--include-trace"] if trace else []), "--out", str(out)])
        self.assertEqual(code, 0, err)
        page = out.read_text()
        return payload(page), text, page.split("</noscript>")[0]

    def calls(self, folder):
        doc, text, static = self.export("--tasks", folder)
        calls = doc["tasks"]["rows"][0]["replay"]["calls"]
        for call in calls:
            if "visibility" in call:
                summary = call["visibility"]["summary"]
                self.assertIn(summary, text)
                self.assertIn(summary, static)
                self.assertNotIn(sample.TABLE, summary)
                self.assertNotIn(sample.COLUMN, summary)
        return calls

    def test_separate_page_preview_and_reply(self):
        first, retry = self.calls(self.source)
        a, b = first["visibility"], retry["visibility"]
        self.assertIn("Short page", a["summary"])
        self.assertIn("10 of 202 returned", a["summary"])
        self.assertIn("10 of 10 values fit", a["summary"])
        self.assertNotIn("Preview clipped", a["summary"])
        self.assertEqual([s["value"] for s in b["steps"]], ["500 rows", "202 of 202", "113 of 202", "Reply recorded"])
        self.assertEqual(b["steps"][2]["marks"][:2], [113, 202])
        self.assertIn("89 values beyond", b["steps"][2]["title"])
        self.assertIn("20,000/35,213 characters", b["summary"])
        for detail in ("500 rows", "Field limit 20,000 characters", "Turn 3", "Offset 0"):
            self.assertIn(detail, b["evidence"])
        self.assertIn("total fell beyond", b["steps"][2]["detail"])
        self.assertIn("Scripted", b["steps"][3]["detail"])
        self.assertTrue(retry["data"].endswith("[truncated]"))
        after = self.calls(self.root/"after")[1]
        self.assertTrue(after["data"].endswith("[truncated]"))
        self.assertIn("202 of 202 values fit", after["visibility"]["summary"])
        self.assertNotIn("Preview clipped", after["visibility"]["summary"])

    def test_matched_roles(self):
        doc, text, static = self.export(*comparison(self.case))
        group, = doc["comparison"]["groups"]
        for role, run_doc, count in zip(("Before", "After", "Repeat"), group["runs"], (113, 202, 113), strict=True):
            row, = run_doc["rows"]
            summary = row["replay"]["calls"][1]["visibility"]["summary"]
            self.assertIn(f"{count} of 202 values fit", summary)
            self.assertIn(role + " · Data visibility", text)
            self.assertIn(summary, static)
            self.assertEqual(row["outcome"], "wrong")
        self.assertEqual([p["conditions"][0]["delta"] for p in group["pairs"]], [0, 0])

    def test_dispatch_and_retries(self):
        first, second = self.calls(self.other/"both")
        self.assertEqual([c["turn"] for c in (first, second)], [1, 1])
        self.assertIn("112 of 202 values fit", second["visibility"]["summary"])
        self.assertEqual(first["dispatch"], second["dispatch"])
        for name, n, expected in (("retry", 0, "Response unavailable"), ("retry", 1, "Preview clipped"),
                                  ("budget", -1, "Result not sent"), ("error", 0, "Reply unconfirmed"),
                                  ("rows", 0, "10 of 10 rows fit")):
            self.assertIn(expected, self.calls(self.other/name)[n]["visibility"]["summary"])

    def test_withheld_or_untracked(self):
        doc, text, _ = self.export("--tasks", self.source, trace=False)
        self.assertNotIn("dataVisibility", doc["tasks"])
        self.assertNotIn("113 of 202", json.dumps(doc) + text)
        self.assertNotIn("visibility", self.calls(self.other/"legacy")[0])
        path = self.root / "missing"
        shutil.copytree(self.source, path, ignore=shutil.ignore_patterns("requests.jsonl"))
        for call in self.calls(path):
            self.assertNotIn("visibility", call)
            self.assertEqual(call["dispatch"], "unknown")

    def edited(self, change, source=None):
        path = self.root / "edited"
        shutil.copytree(source or self.source, path, dirs_exist_ok=True)
        trace, log = path / "trace.jsonl", path / "requests.jsonl"
        entries = list(map(json.loads, trace.read_text().splitlines()))
        requests = list(map(json.loads, log.read_text().splitlines()))
        calls = [s for s in entries if s["kind"] == "call"]
        change(calls, requests)
        log.write_text("".join(json.dumps(r) + "\n" for r in requests))
        entries[0]["requests_sha256"] = hashlib.sha256(log.read_bytes()).hexdigest()
        trace.write_text("".join(json.dumps(e) + "\n" for e in entries))
        return path

    def test_contradictory_request(self):
        for attr, value in (("origin", "wrong"), ("condition", "fetch"), ("sent", False),
                            ("method", "POST"), ("purpose", "probe"), ("truncated", True),
                            ("status", 403), ("truncated", 0), ("outcome", "error")):
            with self.subTest(attr=attr), self.assertRaises(tracepage.TraceError):
                tracepage.read(self.edited(lambda c, r: r[-1].update({attr: value})))
        for old, new in (("limit=500", "limit=1"), ("offset=0", "offset=10"), ("query/", "other/")):
            with self.subTest(new=new), self.assertRaises(tracepage.TraceError):
                tracepage.read(self.edited(lambda c, r: r[-1].update(url=r[-1]["url"].replace(old, new))))

    def test_scope_truncation_and_media(self):
        def modify(suffix):
            return self.edited(lambda c, r: r[-1].update(url=r[-1]["url"] + suffix), self.other/"both")
        for suffix in ("&distinct=REDACTED", "&filters=REDACTED", "&x=1"*101, "&x=" + "x"*2000):
            with self.subTest(suffix=suffix[:25]), self.assertRaises(tracepage.TraceError):
                tracepage.read(modify(suffix))
        with self.assertRaises(tracepage.TraceError):
            tracepage.read(self.edited(lambda c, r: r[-1].update(url=r[-1]["url"].replace("resource_id=", "fields=")),
                                       self.other/"both"))
        with self.assertRaises(tracepage.TraceError):
            tracepage.read(self.edited(lambda c, r: c[1].update(note="HTTP 200, media type text/plain.")))
        calls = self.calls(modify("&…"))
        self.assertIn("visibility", calls[0])
        self.assertNotIn("visibility", calls[1])

    def test_contradictory_table_media_and_density(self):
        def masked_query(c, r):
            c[1]["arguments"] = json.dumps(dict(url=sample.fetch_url("dkan", 500) + "&filter=REDACTED"))
            r[-1]["url"] = r[-1]["url"].replace(sample.TABLE, "another-table")

        for change in (masked_query, lambda c, r: r[-1]["headers"].update({"content-type": "text/plain"}),
                       lambda c, r: r[-1].update(url=r[-1]["url"].replace(sample.TABLE, "another-table")),
                       lambda c, r: c[0]["coverage"].update(rows=700, rows_kept=700, values=700,
                                                            values_kept=700, total=700)):
            with self.subTest(change=change), self.assertRaises(tracepage.TraceError):
                tracepage.read(self.edited(change))
        with self.assertRaises(tracepage.TraceError):
            tracepage.read(self.edited(lambda c, r: c[0]["coverage"].update(rows=600, rows_kept=600, total=600),
                                       self.other/"rows"))
        masked = self.edited(lambda c, r: c[1].update(note="HTTP REDACTED, media type text/plain."))
        self.assertNotIn("visibility", self.calls(masked)[1])

    def test_cut_after_call(self):
        path = self.root / "prefix"
        shutil.copytree(self.source, path)
        trace = path / "trace.jsonl"
        lines = trace.read_text().splitlines()
        trace.write_text("\n".join(lines[:4] + [json.dumps(dict(kind="cut", why="size"))]) + "\n")
        doc, text, static = self.export("--tasks", path)
        self.assertIn("Recording cut short", text)
        self.assertIn("Recording cut short", static)
        call, = doc["tasks"]["rows"][0]["replay"]["calls"]
        self.assertIn("Reply unconfirmed", call["visibility"]["summary"])

    def test_cut_has_no_invented_absence(self):
        path = self.root / "partial"
        shutil.copytree(self.source, path)
        trace = path / "trace.jsonl"
        lines = trace.read_text().splitlines()
        trace.write_text("\n".join(lines[:2] + [json.dumps(dict(kind="cut", why="size"))]) + "\n")
        doc, text, static = self.export("--tasks", path)
        self.assertIn("No verified measurement", text)
        self.assertIn("No verified measurement", static)
        self.assertTrue(doc["tasks"]["rows"][0]["replay"]["cut"])

    def test_contradictory_trace(self):
        def swap(c, r):
            c[0]["requests"], c[1]["requests"] = c[1]["requests"], c[0]["requests"]
            for step in c:
                del step["coverage"]

        def skip(c, r):
            del c[1]["coverage"]
            del c[1]["observation"]  # avoid a separate refusal for unbound guidance
            c[1]["requests"] = []

        for change in (swap, skip, lambda c, r: c[1].update(call=3), lambda c, r: c[0].update(shown=False),
                       lambda c, r: c[1]["coverage"].update(length=35214)):
            with self.subTest(change=change), self.assertRaises(tracepage.TraceError):
                tracepage.read(self.edited(change))

    def test_uncertain_totals_and_nulls(self):
        facts = dict(state="measured", scope="filtered", rows=4, rows_kept=2, values=2, values_kept=1,
                     missing=1, nulls=1, length=80, kept=40)
        def card(**changes):
            return data_visibility._card(dict(facts, **changes), dict(dispatch="unknown", turn=1), dict(field_limit=40), False)
        for status in ("missing", "inconsistent", "estimated"):
            item = card(total_status=status, **({"total": 9} if status == "estimated" else {}))
            self.assertIsNone(item["steps"][1]["marks"])
            self.assertIn("Coverage uncertain", item["summary"])
            self.assertIn("1 missing and 1 null", item["steps"][2]["detail"])
            self.assertIn("1 of 2 values fit", item["summary"])
        aggregate = card(total_status="reported", total=202, scope="unknown", rows=1, rows_kept=1,
                         values=1, values_kept=1, missing=0, nulls=0)
        self.assertNotIn("Short page", aggregate["summary"])
        self.assertIn("reported 202", aggregate["steps"][1]["detail"])
        self.assertIsNone(aggregate["steps"][1]["marks"])
        item = card(total_status="reported", total=9)
        for term in ("Filtered query", "Short page", "Preview clipped", "Delivery unknown"):
            self.assertIn(term, item["summary"])
        self.assertIn("Body cut during transfer", card(state="body-cut")["summary"])

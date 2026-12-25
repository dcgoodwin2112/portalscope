"""Bound target observations to a complete admitted table and exact prepared data."""
import json
from types import SimpleNamespace
import unittest

from opendata_agent_check.netpolicy import parse_url
from opendata_agent_check.redact import Redactor
from opendata_agent_check.tasks import coverage, shown
from opendata_agent_check.tasks.model import Call
from opendata_agent_check.workspace import targets


class Targets(unittest.TestCase):
    def setUp(self):
        self.question = SimpleNamespace(template="minimum", inputs={"column": "cost"})
        self.rows = [dict(award_id="chosen", cost="-1.05"), dict(award_id="second", cost=0)]
        self.target = targets.identify(self.question, self.rows)
        self.tracker = coverage.Tracker(dict(table_id="T", column="cost"), "dkan", "", parse_url("https://example.test/")[0])

    def test_identity(self):
        self.assertEqual(self.target.identity, "chosen")
        self.assertNotIn("chosen", repr(self.target))
        self.question.template = "maximum"
        self.assertEqual(targets.identify(self.question, self.rows).identity, "second")
        for v in (None, False, 0, "invalid"):
            self.assertIsNone(targets.identify(self.question, self.rows + [dict(cost=v)]))
        for identity in ("chosen", None, "REDACTED", False, 2, " "):
            rows = [self.rows[0], dict(self.rows[1], award_id=identity)]
            self.assertIsNone(targets.identify(self.question, rows).key)
        self.assertIsNone(targets.identify(self.question, [dict(_id=1, cost=0)]).key)
        self.assertEqual(targets.identify(self.question, [dict(id=1, cost=0)]).identity, 1)
        self.question.template = "sum"
        self.assertIsNone(targets.identify(self.question, self.rows))

    def native(self, rows, kept=None, scope="page", owner=str):
        text = json.dumps({"results": rows})
        n = len(text) if kept is None else kept
        facts = coverage._Prepared(text, n, "cost").read("dkan", "T")
        entry = dict(chars=n, state="returned", coverage=dict(facts, scope=scope, state="measured"))
        return targets.observe(self.target, self.tracker, entry, text, owner)

    def test_exact_boundary(self):
        text = json.dumps({"results": self.rows})
        end = text.index('"-1.05"') + 7
        self.assertEqual(self.native(self.rows, end-1), "clipped")
        self.assertEqual(self.native(self.rows, end), "value")
        self.assertEqual(self.native(self.rows, end+1), "row")
        self.assertEqual(self.native(self.rows, scope="filtered"), "row")
        self.assertEqual(self.native([dict(cost=-1.05)]), "value")
        self.assertEqual(self.native([dict(cost=0, nested=self.rows)]), "not-seen")
        self.assertEqual(self.native([dict(other="-1.05")]), "no-values")
        self.assertIsNone(self.native(self.rows, scope="unknown"))
        self.assertIsNone(self.native(self.rows, owner=lambda _: "***"))
        self.assertIsNone(self.native([dict(self.rows[0], name="REDACTED")]))
        self.assertIsNone(self.native(self.rows * 2))
        for r in (dict(cost=False), dict(cost="-1.05", award_id="wrong"), dict(cost=2, award_id="chosen")):
            with self.assertRaises(ValueError):
                self.native([r])

    def test_precision(self):
        value = "9007199254740993.000001"
        target = targets.identify(self.question, [dict(cost=value)])
        text = '{"result": {"records": [{"cost": ' + value + '}]}, "success": true}'
        self.tracker.platform = "ckan"
        entry = dict(chars=len(text), state="returned", coverage=dict(scope="page", state="measured", values_kept=1))
        self.assertEqual(targets.observe(target, self.tracker, entry, text, str), "value")
        other = text.replace(".000001", ".000002")
        self.assertEqual(targets.observe(target, self.tracker, entry, other, str), "not-seen")

    def test_whole_mcp(self):
        text = json.dumps(dict(rows=self.rows))
        entry = dict(chars=len(text), state="returned", mcp_page=dict(values_kept=2))
        def measure(**change):
            return targets.observe(self.target, self.tracker, dict(entry, **change), text, str)
        self.assertEqual(measure(), "row")
        self.assertIsNone(measure(chars=len(text)-1))
        self.assertIsNone(measure(state="error"))
        self.assertIsNone(measure(mcp_page=None))
        self.assertIsNone(targets.observe(self.target, self.tracker, entry, text, lambda _: "masked"))

    def test_other_table(self):
        def check(**args):
            call = Call("n", "fetch" if "url" in args else "query_rows", args)
            return targets.other_table(self.tracker, call, Redactor())
        self.assertTrue(check(resource="other"))
        self.assertFalse(check(resource="T"))
        self.assertTrue(check(url=coverage.DKAN+"other?limit=10"))
        self.assertFalse(check(url=coverage.DKAN+"T?limit=10"))
        self.assertFalse(check(url="/api/1/metastore/schemas"))
        self.tracker.platform = "ckan"
        self.assertTrue(check(url=coverage.CKAN+"?resource_id=other"))
        self.assertFalse(check(url=coverage.CKAN+"?resource_id=T" + "&a=1"*101))

    def record(self):
        call = dict(call=1, trial=1, state="returned", turn=1, tool="fetch", shown=True, data=True,
                    clipped=False, chars=70, requests=[2], targetState="row",
                    coverage=dict(state="measured", length=70, kept=70, rows=1, rows_kept=1, scope="page",
                                  total_status="missing", values=1, values_kept=1, missing=0, nulls=0))
        q = dict(id="q", template="minimum", fields=dict(column="cost"))
        trial = dict(question="q", turns=2, attempt=1, condition="fetch", tool_calls=1)
        path = dict(trial, trial=1, number=1, calls=[call], coverageHeader=self.tracker.header, targetTracking=1)
        req = dict(seq=2, trial=1, condition="fetch", method="GET", status=200, outcome="response", sent=True,
                   purpose="task-fetch", truncated=False)
        tasks = dict(trials=[trial], admission=[dict(id="q", status="asked")])
        view = dict(questions=[q], tasks=tasks, journeys=[path])
        return dict(view=view, state="finished", requests=[req], settings=dict(conditions=["fetch"]))

    def test_delivery(self):
        record = self.record()
        def first():
            return targets.summary(record)["trials"][0]
        path = record["view"]["journeys"][0]
        call = path["calls"][0]
        self.assertEqual(first()["status"], "row")
        call["shown"] = False
        self.assertEqual(first()["status"], "unknown")
        self.assertFalse(first()["calls"][0]["confirmed"])
        call.update(shown=True, turn=2)
        self.assertEqual(first()["status"], "unknown")
        call.update(turn=1, targetState="not-seen")
        self.assertEqual(first()["status"], "not-seen")
        path["calls"].append(dict(call, call=2, requests=[3], targetState="row"))
        record["requests"].append(dict(record["requests"][0], seq=3))
        self.assertEqual(first()["status"], "unknown")
        record["view"]["tasks"]["trials"][0]["tool_calls"] = 2
        self.assertEqual(first()["status"], "row")
        path["calls"][1]["requests"] = [2]
        self.assertIsNone(targets.summary(record))

    def test_projection(self):
        text = json.dumps(dict(rows=[dict(award_id="chosen")]))
        entry = dict(chars=len(text), state="returned", mcp_page=dict(values_kept=0))
        self.assertEqual(targets.observe(self.target, self.tracker, entry, text, str), "no-values")
        self.assertEqual(self.native([dict(award_id="chosen")]), "no-values")

    def test_unmeasured(self):
        record = self.record()
        path = record["view"]["journeys"][0]
        record["view"]["tasks"]["trials"][0]["tool_calls"] = 2
        record["requests"].append(dict(record["requests"][0], seq=3))
        path["calls"][0].update(targetState="not-seen")
        path["calls"].append(dict(path["calls"][0], call=2, requests=[3], targetState=None))
        trial, = targets.summary(record)["trials"]
        self.assertEqual((trial["unmeasured"], trial["status"]), (1, "not-seen"))
        path["calls"][1].update(shown=False)
        self.assertEqual(targets.summary(record)["trials"][0]["unmeasured"], 0)

    def test_binding(self):
        def check(**changes):
            record = self.record()
            path = record["view"]["journeys"][0]
            call = path["calls"][0]
            for part, patch in changes.items():
                dict(req=record["requests"][0], path=path, call=call, page=call["coverage"],
                     admission=record["view"]["tasks"]["admission"][0], rec=record)[part].update(patch)
            result = targets.summary(record)
            self.assertTrue(result is None or result["counts"]["unknown"] == 1)
        for patch in [dict(trial=2), dict(sent=False), dict(truncated=True), dict(method="POST"),
                      dict(status=429), dict(condition="fetch-guided"), dict(purpose="other")]:
            check(req=patch)
        for patch in [dict(tool="other"), dict(trial=2), dict(call=2), dict(data=False), dict(chars=69),
                      dict(targetState="clipped"), dict(targetState="no-values"), dict(targetState="untrusted")]:
            check(call=patch)
        check(page=dict(scope="unknown"))
        check(path=dict(cut=True))
        check(path=dict(attempt=2))
        check(path=dict(targetTracking=True))
        check(admission=dict(status="stale"))
        check(rec=dict(state="running"))

    def test_fixtures(self):
        from tools import grant_order, seed_procurement
        dk = grant_order.tables("dkan")
        ck = seed_procurement.collection("grant-order-ckan")[1]
        self.assertEqual(dk["original"].slug, ck["swapped"].slug)
        self.assertEqual(dk["swapped"].slug, ck["original"].slug)
        for pair in (dk, ck):
            original, swapped = (pair[k].records for k in ("original", "swapped"))
            self.assertEqual(len(original), 202)
            self.assertEqual([i for i, (a, b) in enumerate(zip(original, swapped), 1) if a != b], [88, 188])
            self.assertEqual((original[87], original[187]), (swapped[187], swapped[87]))

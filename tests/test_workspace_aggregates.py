"""Workspace grants, including the real solver and provider protocol on loopback."""

import json
import secrets
import unittest
from unittest.mock import patch

from opendata_agent_check import aggregates as native, compare
from opendata_agent_check.adapters import ADAPTERS
from opendata_agent_check.fetcher import Fetcher, Limits
from opendata_agent_check.tasks.fetchtool import FetchTools
from opendata_agent_check.workspace import operations as ops
from opendata_agent_check.workspace.engine import Problem

from . import test_aggregates as fixtures, test_workspace_agents as agents
from .provider_fake import openai_reply


class GrantOperations(unittest.TestCase):
    def setUp(self):
        self.site = fixtures.Inventory()
        self.addCleanup(self.site.doCleanups)
        self.site.setUp()
        self.url = f"http://127.0.0.1:{self.site.portal.port}"
        self.enterContext(patch.dict(native.ORIGINS, {p: self.url for p in native.TABLES}))

    def tools(self, platform="ckan", budget=30):
        f = Fetcher(self.url, allow_private=True, limits=Limits(max_requests=budget, min_interval=0))
        f.fetch(self.url + "/", purpose="home")  # Read robots before task-mode requests.
        adapter = ADAPTERS[platform](f)
        return ops.GrantTools(adapter, FetchTools(f, adapter, f.redactor), {"dataset"}, None)

    def test_native_results_and_scope(self):
        for platform in native.TABLES:
            tools = self.tools(platform)
            self.assertEqual([d["name"] for d in tools.definitions()], ["fetch", *ops.NAMES])
            for name in ops.NAMES:
                args = ops.arguments(platform, name)
                n = len(self.site.calls)
                for bad in [dict(args, table_id="other"), dict(args, field=["amount_usd"]),
                            dict(args, field="private"), dict(args, sql="other"), {}]:
                    self.assertTrue(tools.run(name, bad, None).refusal)
                self.assertEqual(len(self.site.calls), n)
                result = tools.run(name, args, None)
                expected = 202 if name == "row_count" else fixtures.ANSWERS[ops.OPERATIONS[name]]
                self.assertEqual(json.loads(result.data)[name], float(expected) if name == "average" else expected)
                self.assertEqual(len(self.site.calls), n+1)

    def test_independent_validation(self):
        tools = self.tools()
        for name, updates in (("distinct_count", dict(total=202)), ("row_count", dict(total=200)),
                              ("distinct_count", dict(total_was_estimated=True)),
                              ("grouped_counts", dict(records=[dict(award_type="hostile", metric=1)]*4))):
            self.site.change = lambda _, doc: (200, dict(doc, result=dict(doc["result"], **updates)))
            result = tools.run(name, ops.arguments("ckan", name), None)
            self.assertTrue(result.error)
            self.assertIsNone(result.data)
            self.assertNotIn("hostile", str(result))
        self.site.change = lambda _, doc: (200, doc)
        self.site.rows[0]["amount_usd"] = 1
        with self.assertRaises(Problem):
            self.tools()

    def test_duplicate_lookup_is_scoped_and_checks_all_pages(self):
        for platform in native.TABLES:
            grant = self.tools(platform)
            evidence = ops.ExplanationTools(grant, "optional", None)
            self.assertEqual([d["name"] for d in evidence.definitions()],
                             ["fetch", "row_count", "distinct_count", "duplicate_amounts"])
            args = ops.arguments(platform, ops.DUPLICATES)
            n = len(self.site.calls)
            self.assertTrue(grant.run(ops.DUPLICATES, args, None).refusal)
            self.assertTrue(evidence.run("sum", ops.arguments(platform, "sum"), None).refusal)
            for bad in ({}, dict(args, field="other"), dict(args, table_id="other"), dict(args, sql="no")):
                self.assertTrue(evidence.run(ops.DUPLICATES, bad, None).refusal)
            self.assertEqual(len(self.site.calls), n)
            data = json.loads(evidence.run(ops.DUPLICATES, args, None).data)
            self.assertEqual(len(self.site.calls), n + 3)
            self.assertEqual((data["rows"], data["distinct_amounts"]), (202, 200))
            self.assertEqual(data["duplicate_amounts"], [
                dict(amount_usd=439250, award_ids=["G-2025-0108", "G-2025-0173"]),
                dict(amount_usd=590750, award_ids=["G-2025-0119", "G-2025-0153"])])
            with patch.dict(self.site.rows[-1], amount_usd=123):
                result = evidence.run(ops.DUPLICATES, args, None)
                self.assertTrue(result.error)
                self.assertIsNone(result.data)

    def test_limits_and_refusals(self):
        args = ops.arguments("ckan", "row_count")
        tools = self.tools(budget=5)
        self.assertEqual(tools.run("row_count", args, None).stop, ("limit", "portal-requests"))
        tools = self.tools()
        self.assertEqual(tools.run("row_count", args, 0).stop, ("limit", "tool-time"))
        n = len(self.site.calls)
        tools.fetch.refused.know("dataset", "alias")
        tools.fetch.refused.add("alias")
        self.assertTrue(tools.run("row_count", args, None).stop)
        self.assertEqual(len(self.site.calls), n)
        tools = self.tools()
        self.site.change = lambda _, doc: (403, {"success": False, "error": {"__type": "Authorization Error"}})
        self.assertTrue(tools.run("row_count", args, None).stop)
        n = len(self.site.calls)
        self.assertTrue(tools.run("fetch", {"url": "/api/3/action/datastore_search"}, None).stop)
        self.assertEqual(len(self.site.calls), n)

    def workspace(self):
        a = agents.LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        self.enterContext(patch.dict(native.ORIGINS, {"ckan": a.url}))
        a.data = a.data[:1]
        resource = a.data[0]["resources"][0]
        a.data[0]["resources"] = [resource]
        resource.update(id=native.TABLES["ckan"], table=dict(fields=list(self.site.rows[0]), rows=self.site.rows))
        source = a.generate("ckan")
        self.assertIn(a.q["id"], source["aggregateIds"])
        return a

    def test_mixed_tools_and_explanation(self):
        a = self.workspace()
        fake = a.provider()
        entry = dict(table=a.q["fields"]["table_id"], kind="manual", question="Why count rows?")
        draft = a.api.actions["stageGrading"](nonce=secrets.token_hex(16), source=a.settings["source"],
                                             file=json.dumps(dict(format="portalscope/grading/1", questions=[entry])))
        manual = draft["rows"][0]["question"]["id"]
        source = a.api.actions["saveQuestion"](id=draft["id"], nonce=secrets.token_hex(16), selected=[manual])["id"]
        with self.assertRaises(Problem):
            a.trial(source=source, selected=[manual], aggregates=True)
        # The second question cannot invoke a tool it was never offered, even by name.
        call = ("one", "row_count", ops.arguments("ckan", "row_count"))
        fake.script[:] = [openai_reply("ANSWER: 202"), openai_reply(calls=[call], stop="tool_calls"),
                          openai_reply("Evidence is incomplete.")]
        row = a.trial(source=source, selected=[a.q["id"], manual], aggregates=True)
        sent = [json.loads(r[2]) for r in fake.requests]
        self.assertEqual([len(x["tools"]) for x in sent], [8, 1, 1])
        self.assertIn("ANSWER:", sent[0]["messages"][0]["content"])
        prompt = sent[1]["messages"][0]["content"]
        self.assertNotIn("ANSWER:", prompt)
        self.assertIn("Separate what you verified", prompt)
        self.assertIn("untrusted data", prompt)
        self.assertEqual(row["view"]["tasks"]["manual_prompt"], "explanation/1")
        self.assertEqual(row["view"]["tasks"]["aggregate_questions"], [a.q["id"]])
        self.assertEqual(row["reviewEvidence"], {"2": "no-data"})
        refused, = row["view"]["journeys"][1]["calls"]
        self.assertEqual((refused["state"], refused["requests"]), ("refused", []))
        report = a.api.preview(row["id"])["markdown"]
        self.assertIn("Aggregate menu configured for Q1 · Other questions use fetch only", report)
        self.assertNotIn("Evidence is incomplete.", report)
        doc = json.loads((a.root / row["id"] / "results.json").read_bytes())
        for invalid in ([], [manual], ["unknown"], [a.q["id"]] * 2):
            doc["tasks"]["aggregate_questions"] = invalid
            with self.assertRaises(compare.CompareError):
                compare.parse(json.dumps(doc).encode())
        a.w.close()
        a.open()
        restored = a.api.read(row["id"])["run"]
        self.assertEqual(restored["state"], "finished")
        self.assertEqual(restored["reviewEvidence"], row["reviewEvidence"])

    def test_stale_grant_does_not_block_fetch_only(self):
        a = self.workspace()
        fake = a.provider()
        questions = a.api.read(a.settings["source"])["run"]["view"]["questions"]
        extra = next(q for q in questions if q["template"] == "keyed-value")
        # Changing the size makes the generated row count stale and breaks
        # the fixture digest. The unrelated lookup must keep ordinary fetch.
        self.site.rows.pop()
        a.portal.routes = agents.fixtures.ckan_routes(a.url, datasets=a.data)
        fake.script[:] = [openai_reply("NO ANSWER")]
        row = a.trial(selected=[a.q["id"], extra["id"]], aggregates=True)
        self.assertEqual(row["view"]["tasks"]["admission"][0]["status"], "stale")
        self.assertFalse(any(r["purpose"] == "aggregate-source" for r in row["requests"]))
        self.assertEqual(len(json.loads(fake.requests[0][2])["tools"]), 1)

    def test_operator_scope(self):
        a = self.workspace()
        for invalid in [True, 1, "yes"]:
            with self.assertRaises(Problem):
                a.trial(aggregates=invalid)
        a.provider()
        with patch.dict(native.ORIGINS, {"ckan": self.url}), self.assertRaises(Problem):
            a.trial(aggregates=True)
        with patch.dict(native.TABLES, {"ckan": "other"}), self.assertRaises(Problem):
            a.trial(aggregates=True)

    def test_refusal_closes_later_trials(self):
        a = self.workspace()
        provider = a.provider()
        denied = {"success": False, "error": {"__type": "Authorization Error"}}
        a.portal.routes["/api/3/action/datastore_search_sql"] = lambda req: fixtures.respond(req, 403, denied)
        call = ("one", "sum", ops.arguments("ckan", "sum"))
        provider.script[:] = [openai_reply(calls=[call], stop="tool_calls")]
        row = a.trial(aggregates=True, conditions=["fetch", "fetch-guided"])
        self.assertEqual(len(provider.requests), 1)
        self.assertEqual(row["view"]["tasks"]["skipped"][0]["reason"], "portal-refused")

    def test_comparison_and_delivery(self):
        a = self.workspace()
        provider = a.provider()
        provider.script[:] = [openai_reply("NO ANSWER")]
        before = a.trial()
        self.assertEqual(len(json.loads(provider.requests[0][2])["tools"]), 1)
        provider.requests.clear()
        good = ("ok", "row_count", ops.arguments("ckan", "row_count"))
        bad = ("bad", "distinct_count", {"sql": "hostile"})
        provider.script[:] = [openai_reply(calls=[bad, good], stop="tool_calls"), openai_reply("ANSWER: 202")]
        row = a.trial(aggregates=True, baseline=before["id"])
        self.assertEqual(row["view"]["tasks"]["aggregate_tools"], ops.VERSION)
        self.assertEqual(row["view"]["tasks"]["counts"]["fetch"]["correct"], 1)
        self.assertEqual(len(json.loads(provider.requests[0][2])["tools"]), 8)
        self.assertNotIn(b"hostile", provider.requests[1][2])
        self.assertNotIn(b"fingerprint", provider.requests[1][2])
        refused, delivered = row["view"]["journeys"][0]["calls"]
        self.assertEqual((refused["tool"], refused["state"], refused["requests"]), ("distinct_count", "refused", []))
        self.assertTrue(delivered["verified"] and delivered["shown"])
        self.assertNotIn("coverage", delivered)
        self.assertEqual(len(delivered["requests"]), 1)
        a.w.close()
        a.open()
        report = a.api.preview(row["id"], before["id"])["markdown"]
        self.assertIn("Aggregate tools changed", report)
        self.assertIn("2 requested · 1 verified · 1 verified results delivered", report)
        self.assertIn("0 → 1 correct on 1 matched", report)
        self.assertNotIn("hostile", report)
        # A written tool request alone is not delivery to another model turn.
        provider = a.provider()
        provider.script[:] = [openai_reply(calls=[good], stop="tool_calls", usage=(12000, 7))]
        limited = a.trial(aggregates=True, tokens=10000)
        call = limited["view"]["journeys"][0]["calls"][0]
        self.assertTrue(call["verified"])
        self.assertFalse(call["shown"])

"""Cross-version named evaluations remain readable without wasting a new trial."""
import unittest
from unittest.mock import patch

from opendata_agent_check.workspace import compact, evaluations
from opendata_agent_check.workspace.engine import Problem
from . import test_workspace_agents


class PublisherUpgrade(unittest.TestCase):
    def test_preflight(self):
        a = test_workspace_agents.LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        base = a.trial()["id"]
        named = evaluations.save(a.w, base, "Original")["id"]
        nonce = "1" * 32
        plan = evaluations.preview(a.w, named, nonce)
        trial = evaluations.launch(a.w, named, nonce, plan["approval"])["id"]
        a.finish(trial)
        gate = a.api.regression(trial, 100, 0)
        self.assertEqual(gate["decision"], "within-limits")
        before = list(a.w.records)
        hits = len(a.portal.hits)
        self.assertNotIn("needsNewBaseline", a.api.index()["evaluations"][0])
        # Stand in for installing a new writer between a preview and a launch.
        fresh = evaluations.preview(a.w, named, "2" * 32)
        with patch.object(evaluations.record, "__version__", "different-version"):
            index = a.api.index()
            self.assertTrue(index["evaluations"][0]["needsNewBaseline"])
            self.assertTrue(compact.result(index)["evaluations"][0]["needsNewBaseline"])
            self.assertEqual({r["id"] for r in index["runs"] if r.get("needsNewBaseline")}, {base, trial})
            self.assertEqual(gate, a.api.regression(trial, 100, 0))
            with self.assertRaisesRegex(Problem, "new baseline"):
                evaluations.save(a.w, trial, "Another")
            with self.assertRaisesRegex(Problem, "new baseline"):
                evaluations.preview(a.w, named, "3" * 32)
            with self.assertRaisesRegex(Problem, "new baseline"):
                evaluations.launch(a.w, named, "2" * 32, fresh["approval"])
            self.assertEqual(list(a.w.records), before)
            self.assertEqual(len(a.portal.hits), hits)
        index = a.api.index()
        self.assertNotIn("needsNewBaseline", index["evaluations"][0])
        self.assertTrue(all("needsNewBaseline" not in r for r in index["runs"]))
        tasks = a.w.docs[base]["tasks"]
        for value in ("untrusted-version", None, 1):
            with patch.dict(tasks, tool_version=value), self.assertRaisesRegex(Problem, "new baseline") as err:
                evaluations.preview(a.w, named, "4" * 32)
            self.assertNotIn("untrusted-version", str(err.exception))
        with patch.dict(a.w.docs[base]):
            del a.w.docs[base]["tasks"]
            with self.assertRaisesRegex(Problem, "new baseline"):
                evaluations.preview(a.w, named, "5" * 32)
        self.assertFalse(evaluations.needs_new_baseline(a.w, base))
        self.assertEqual(len(a.portal.hits), hits)
        self.assertEqual(list(a.w.records), before)

    def test_renewal(self):
        from .provider_fake import openai_reply
        a = test_workspace_agents.LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.generate()
        fake = a.provider()
        fake.script[:] = [openai_reply("ANSWER: 7"), openai_reply("ANSWER: 7")]
        base = a.trial(trace=True)["id"]
        eid = evaluations.save(a.w, base, "Original")["id"]
        actions = a.api.actions
        args = dict(id=eid, nonce="b"*32, purpose="restored")
        count = len(a.portal.hits)
        with patch.dict(a.w.docs[base]["tasks"], tool_version=None):
            with patch("socket.socket.connect", side_effect=AssertionError), patch("subprocess.Popen", side_effect=AssertionError):
                preview = actions["baselinePlan"](**args)
            self.assertEqual(preview["recipients"], ["local-test"])
            self.assertFalse(preview["steps"][0]["trace"])
            self.assertIn("restored", preview["declaration"])
            token = preview["approval"]
            for consent in (None, "stale"):
                with self.assertRaises(Problem):
                    actions["runBaseline"](**args, approval=token, consent=consent)
            for target, change in [(a.w.lookup(base)["settings"], dict(attempts=2)),
                                   (a.w.lookup(a.settings["source"]), dict(digest="changed")),
                                   (a.w.sites, {next(iter(a.w.sites)): "127.0.0.2"})]:
                with patch.dict(target, change), self.assertRaises(Problem):
                    actions["runBaseline"](**args, approval=token, consent=token)
            self.assertEqual(len(fake.requests), 1)
            self.assertEqual(len(a.portal.hits), count)
            key = actions["runBaseline"](**args, approval=token, consent=token)["id"]
            a.finish(key)
            self.assertEqual(len(fake.requests), 2)
            self.assertNotIn(token, (a.root/(key+".json")).read_text())
            self.assertNotIn("evaluationRun", a.w.lookup(key))
            self.assertEqual(a.w.lookup(key)["baselineOrigin"]["purpose"], "restored")

    def test_runtime_notice(self):
        from types import SimpleNamespace
        row = dict(id="base", settings=dict(conditions=["mcp"]))
        command = dict(id="private-id", passed=["PRIVATE"], args=1)
        doc = dict(mcp=dict(command=command), tasks=dict(profile=None))
        w = SimpleNamespace(docs={"base": doc})
        note = evaluations.identity_notice(w, row)["identityNotice"]
        self.assertIn("cannot confirm", note)
        self.assertNotIn("private-id", note)
        self.assertNotIn("PRIVATE", note)
        command.update(passed=[], args=0)
        self.assertEqual(evaluations.identity_notice(w, row), {})
        doc["tasks"]["profile"] = dict(sha256="")
        self.assertTrue(evaluations.identity_notice(w, row))
        row["settings"]["conditions"] = ["fetch"]
        self.assertFalse(evaluations.identity_notice(w, row))

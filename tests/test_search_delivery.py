"""Use the real Discovery serializer and solver with a scripted channel."""
import json
import unittest
from copy import deepcopy
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.discovery import run_discovery as study, search_delivery as delivery, search_trace
from opendata_agent_check.fetcher import ModelHop
from opendata_agent_check.redact import Redactor
from .test_search_trace import paths


def job(site):
    return dict(model="oss", case="unique", site=site, arm="native")


def reply(model, urls=()):
    message = dict(content="No verified evidence.")
    if urls:
        message = dict(content=None, tool_calls=[
            dict(id=f"provider{i}", type="function", function=dict(name="fetch", arguments=json.dumps(dict(url=url))))
            for i, url in enumerate(urls)])
    doc = dict(model=model, choices=[dict(finish_reason="tool_calls" if urls else "stop", message=message)],
               usage=dict(prompt_tokens=10, completion_tokens=5))
    return ModelHop("answered", status=200, body=json.dumps(doc).encode(), sent=True)


def exercise(spec, batches, end=None, bodies=None, **options):
    site = spec["site"]
    path = paths(site)[0]
    key = study.api.dataset(site, spec["case"])
    model = options.get("identifier") or study.MODELS[spec["model"]]
    adapter = Mock(platform=site)
    adapter.fetcher.redactor = Redactor()
    adapter.fetcher.log.entries = []
    channel = adapter.fetcher.model_channel.return_value
    channel.holds_key.return_value = False
    turns = iter([reply(model, [path+key if ok else path for ok in batch]) for batch in batches]
                 + ([end] if end else [reply(model), reply(model)]))

    def post(body, until):
        if bodies is not None:
            bodies.append(json.loads(body)["messages"])
        return next(turns)

    channel.post.side_effect = post
    hit = {"resources": [{"id": "PROJECTED"}]} if site == "ckan" else {"matches": ["PROJECTED"]}
    with patch.object(study, "connect", return_value=adapter), \
            patch.object(study, "inspect", return_value=("", study.generate(spec["case"]))), \
            patch.object(study.api, "fetch", side_effect=[hit, {"matches": []}]*4):
        return study.run(spec, **options)


def items(record):
    return record["searchTrace"]["delivery"]["items"]


class Delivery(unittest.TestCase):
    def test_batches(self):
        for site in ("ckan", "dkan"):
            bodies = []
            r = exercise(job(site), [[False, True, True], [True]], bodies=bodies)
            study.validate(r, job(site))
            self.assertEqual([(i["call"], i["turn"], i["request"]) for i in items(r)],
                             [(2, 1, 2), (3, 1, 2), (4, 2, 3)])
            observed = {}
            for n, messages in enumerate(bodies, 1):
                for m in messages:
                    if m["role"] == "tool":
                        observed.setdefault(m["tool_call_id"], n)
            self.assertEqual(observed, {"c2": 2, "c3": 2, "c4": 3})
            self.assertIn("PROJECTED", str(bodies[1]))
            self.assertNotIn("PROJECTED", json.dumps(r))
            self.assertEqual(r["searchTrace"]["calls"], ["missing", "match", "unmatched", "match"])
            self.assertFalse(r["score"]["passed"])
            self.assertEqual(delivery.summary(search_trace.describe(r["searchTrace"])["attempts"])[0],
                             dict(returned=3, written=3, notWritten=0, unknown=0, notRecorded=0,
                                  matches=2, matchesWritten=2, matchesTracked=2, tracked=3, unavailable=0))

    def test_limits(self):
        for site in ("ckan", "dkan"):
            r = exercise(job(site), [[True], [False]*6+[True, True]])
            self.assertEqual(r["reason"], "tool-calls")
            self.assertEqual(items(r), [dict(call=1, turn=1, state="written", request=2),
                                        dict(call=8, turn=2, state="not_written")])
            self.assertEqual(len(r["events"]), 1)
            r = exercise(job(site), [[False]*7+[True], [True]])
            self.assertEqual(items(r), [dict(call=8, turn=1, state="written", request=2)])
            self.assertEqual(r["reason"], "tool-calls")

    def test_failure(self):
        for sent in (False, True):
            r = exercise(job("dkan"), [[True]], ModelHop("error", sent=sent))
            self.assertEqual(r["outcome"], "provider-error")
            self.assertEqual(items(r)[0]["state"], "written" if sent else "unknown")
            self.assertEqual(r["requests"], 1+int(sent))
        r = exercise(job("ckan"), [[True]], ModelHop("answered", body=b"{}", sent=True))
        self.assertEqual(r["reason"], "malformed")
        self.assertEqual(items(r)[0]["request"], 2)

    def test_membership(self):
        expected = dict(role="tool", content="EXACT", tool_call_id="c1")
        for blocks in ([], [dict(expected, content="EXAC")], [dict(expected, role="user")],
                       [dict(expected, tool_call_id="c2")], [expected, expected], [expected]):
            for sent in (True, False):
                inner = Mock()
                hop = inner.post.return_value = ModelHop("deadline", sent=sent)
                observer = delivery.Channel(inner, delivery.Delivery())
                observer.pending[1] = "EXACT"
                body = json.dumps(dict(messages=blocks)).encode()
                self.assertIs(observer.post(body, 9), hop)
                inner.post.assert_called_once_with(body, 9)
                self.assertEqual(observer.delivery.written, {1: 1} if sent and blocks == [expected] else {})
                self.assertFalse(observer.pending)

    def test_partial(self):
        d = delivery.Delivery()
        codes = []
        with self.assertRaises(RuntimeError):
            exercise(job("ckan"), [[True], [True]], delivery=d, issued=codes,
                     progress=Mock(side_effect=[None, None, RuntimeError()]))
        ledger = search_trace.capture(codes, "ckan", delivery=d)
        self.assertEqual([i["request"] for i in ledger["delivery"]["items"]], [2, 3])
        with patch.object(d, "snapshot", side_effect=ValueError):
            fault = search_trace.capture(codes, "ckan", delivery=d)
            self.assertEqual(fault["calls"], codes)
            self.assertTrue(fault["delivery"]["unavailable"])
        d.writes = 0
        broken = search_trace.capture(codes, "ckan", delivery=d)
        self.assertEqual(broken, fault)
        search_trace.check(broken, "ckan")
        stats, note = delivery.summary(search_trace.describe(broken)["attempts"])
        self.assertIsNone(stats["written"])
        self.assertIn("internal check", note)

    def test_validation(self):
        r = exercise(job("dkan"), [[True, False], [True]])
        detail = r["searchTrace"]["delivery"]
        first, second = detail["items"]
        for bad in [None, dict(detail, version="old"), dict(detail, raw="x"), dict(detail, writes=True),
                    dict(detail, writes=2), dict(detail, items=[first]), dict(detail, items=[first, first])] + [
                        dict(detail, items=[dict(first, **change), second]) for change in
                        [dict(call=True), dict(turn=True), dict(turn=3, request=4), dict(raw="x"),
                         dict(request=True), dict(request=3), dict(state="unknown"), dict(state="accepted")]]:
            altered = deepcopy(r)
            altered["searchTrace"]["delivery"] = bad
            with self.subTest(bad=bad), self.assertRaises(EvidenceError):
                study.validate(altered, job("dkan"))
        del r["searchTrace"]["delivery"]
        study.validate(r, job("dkan"))
        old = search_trace.describe(r["searchTrace"])
        self.assertEqual(old["attempts"][0]["delivery"]["state"], "not_recorded")
        stats, note = delivery.summary(old["attempts"])
        self.assertIsNone(stats["written"])
        self.assertIsNone(stats["matchesWritten"])
        self.assertNotIn("Confirmed writes", note)
        current = exercise(job("ckan"), [[True]])
        mixed = old["attempts"] + search_trace.describe(current["searchTrace"])["attempts"]
        stats, note = delivery.summary(mixed)
        self.assertEqual((stats["returned"], stats["notRecorded"], stats["tracked"]), (3, 2, 1))
        self.assertIn("1 of 1 tracked", note)

    def test_observation_failures(self):
        inner = Mock()
        inner.post.return_value = ModelHop("error", sent=True)
        for body in (b'{"messages":[],"messages":[]}', b'{"messages":[null]}', b'bad'):
            d = delivery.Delivery()
            ch = delivery.Channel(inner, d)
            ch.expect(1, 1, Mock(), Mock(data="x"), Redactor())
            self.assertFalse(ch.pending)
            ch.pending[1] = "x"
            self.assertIs(ch.post(body), inner.post.return_value)
            self.assertFalse(d.written)
        inner.post.side_effect = RuntimeError()
        ch.pending[1] = "x"
        with self.assertRaises(RuntimeError):
            ch.post(b"x")
        self.assertFalse(ch.pending)
        self.assertEqual(d.writes, 1)
        self.assertEqual(d.attempted, {1})
        with patch.object(delivery.shown, "result", return_value=("x", 1)):
            ch.expect(1, 1, Mock(), Mock(data="xyz"), Redactor())
            self.assertFalse(ch.pending)
        self.assertEqual(d.snapshot(["match"], search_trace.RESULTS, None)["items"],
                         [dict(call=1, state="unknown")])

    def test_gate(self):
        limits = study.solver.Limits
        channels = []
        original = delivery.Channel.expect
        def observe(ch, *args):
            channels.append(ch)
            original(ch, *args)
        with patch.object(delivery.Channel, "expect", observe):
            for reason in ("tokens", "time"):
                def reserve(budget, size):
                    if budget.used:
                        budget.why = reason
                        return False
                    budget.reserved = size
                    return True
                with patch.object(study.Budget, "reserve", reserve):
                    r = exercise(job("dkan"), [[True]])
                    self.assertEqual(r["reason"], reason)
                    self.assertEqual(items(r)[0]["state"], "not_written")
            with patch.object(study.solver, "Limits", return_value=limits(data_chars=4+len(study.api.dataset("ckan", "unique")))):
                r = exercise(job("ckan"), [[True]])
                self.assertEqual(r["reason"], "data")
                self.assertEqual(items(r)[0]["state"], "not_written")
        self.assertEqual(len(channels), 3)
        self.assertTrue(all(not ch.pending for ch in channels))

    def test_faults(self):
        d = delivery.Delivery()
        with patch.object(d, "snapshot") as snapshot:
            self.assertTrue(search_trace.capture(["match", "invalid"], "ckan", delivery=d)["unavailable"])
            snapshot.assert_not_called()
        for sent in (None, True, False):
            r = exercise(job("ckan"), [[False], [True]], ModelHop("deadline", sent=sent))
            self.assertEqual(items(r)[0]["state"], "written" if sent else "unknown")
            self.assertEqual(r["requests"], 3 if sent else 2)
        for outcome, detail, reason in (("budget", "request-budget", "model-requests"),
                                        ("deadline", "run-deadline", "time")):
            r = exercise(job("dkan"), [[True]], ModelHop(outcome, sent=False, detail=detail))
            self.assertEqual(r["reason"], reason)
            self.assertEqual(items(r)[0]["state"], "unknown")
        d.writes = 1
        ch = delivery.Channel(Mock(), d)
        with patch.object(delivery.shown, "result", side_effect=RuntimeError):
            ch.expect(1, 1, Mock(), Mock(data="x"), Redactor())
        self.assertFalse(ch.pending)
        self.assertEqual(study.solver.Limits().turns, 12)

    def test_incomplete_sibling(self):
        from .test_workspace_discovery import Matrix, sample
        from opendata_agent_check.workspace import discovery
        Matrix.setUp(self)
        self.start = lambda **opts: Matrix.start(self, **opts)

        def scripted(spec, **kw):
            if spec["site"] == "ckan":
                return sample(spec, **kw)
            kw["issued"].extend(["match", "unmatched"])
            d = kw["delivery"]
            d.writes = 2
            d.turns.update({1: 1, 2: 2})
            d.written[1] = 2
            raise discovery.Stopped

        with patch.object(study, "run", side_effect=scripted):
            record = Matrix.finish(self, models=["one"], arms=["native"], workers=2)
        self.assertEqual(len(record["view"]["rows"]), 1)
        review = record["searchReview"]
        self.assertIn("exclude partial workers", review["note"])
        self.assertEqual(review["counts"]["delivery"]["written"], 1)
        self.assertEqual(review["counts"]["delivery"]["unknown"], 1)
        discovery.restore(record)
        view = record["view"]
        partial = deepcopy(view["incomplete"])
        items(partial[0])[1]["state"] = "not_written"
        digest = discovery.fingerprint(record["settings"], view["rows"], partial)
        with self.assertRaises(discovery.Problem):
            discovery.restore(dict(record, view=dict(view, incomplete=partial, digest=digest)))


class SocketBoundary(unittest.TestCase):
    def test_write_edge(self):
        from .test_model_egress import Base
        from opendata_agent_check import fetcher
        body = json.dumps(dict(messages=[dict(role="tool", tool_call_id="c1", content="item")])).encode()
        real = fetcher._PinnedConnection.endheaders
        for stage in ("before", "after", "ok"):
            inner = Base.start(self, provider="openai")
            ch = delivery.Channel(inner, delivery.Delivery())
            ch.pending[1] = "item"

            def end(conn, *args, **kwargs):
                if stage == "before":
                    raise OSError
                real(conn, *args, **kwargs)
                if stage == "after":
                    now = self.fetcher._monotonic()
                    self.fetcher._monotonic = lambda: now + 100

            with patch.object(fetcher._PinnedConnection, "endheaders", end):
                hop = ch.post(body)
            self.assertEqual(hop.sent, stage != "before")
            self.assertEqual(ch.delivery.written, {} if stage == "before" else {1: 1})
            if stage == "after":
                self.assertEqual(hop.outcome, "deadline")
            if stage == "ok":
                self.assertEqual(self.fake.requests[0][2], body)
            self.doCleanups()

"""Structural follow-up evidence through the real grant solver and serializer."""
import json
import unittest
from copy import deepcopy
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.discovery import search_followup as follow, search_trace as st
from opendata_agent_check.workspace import discovery as workspace
from .test_search_delivery import study, job, reply, Redactor, ModelHop, paths


def run(spec, batches, *, terminal=None, fail_page=False, **options):
    site, case = spec["site"], spec["case"]
    key, rid = study.api.dataset(site, case), study.table(site, case)
    ck = site == "ckan"
    model = options.get("identifier") or study.MODELS[spec["model"]]
    routes = {
        "s": paths(site)[0]+key,
        "r": paths(site)[0]+"CANARY",
        "t": study.api.CK+"package_show?id="+key if ck else study.api.DK+key+"?show-reference-ids=1",
        "p": study.api.CK+"datastore_search?resource_id="+rid+"&limit=1" if ck else study.api.STORE+rid+"?limit=1",
        "x": study.api.CK+"package_show?id=CANARY" if ck else study.api.DK+"CANARY",
        "d": study.api.STORE+key+"/0?limit=1",
        "m": study.api.DK+key,
    }
    adapter = Mock(platform=site)
    adapter.fetcher.redactor = Redactor()
    adapter.fetcher.log.entries = []
    channel = adapter.fetcher.model_channel.return_value
    channel.holds_key.return_value = False
    turns = [reply(model, [routes[k] for k in batch]) for batch in batches]
    channel.post.side_effect = turns + ([terminal] if terminal else [reply(model), reply(model)])

    def projection(ad, case, req, until):
        if req.kind == "page":
            if fail_page:
                raise RuntimeError("CANARY")
            return dict(records=[[]], offset=0, limit=1)
        if req.kind == "search" and not ck:
            return dict(matches=[key])
        return dict(resources=[dict(id=rid)]) if ck else dict(identifier=key)

    with patch.object(study, "connect", return_value=adapter), \
            patch.object(study, "inspect", return_value=("", study.generate(case))), \
            patch.object(study.api, "fetch", projection):
        row = study.run(spec, **options)
        study.validate(row, spec, model)
        workspace.validate_cell(workspace.project(dict(row, identifier=spec["model"]), spec, 1), 1)
        return row


def groups(row, partial=False):
    return follow.describe(row["searchTrace"], row["site"], partial, st.RESULTS.keys() | st.STOPS.keys())


def history(row):
    return row["searchTrace"]["delivery"]["followup"]


class FollowUp(unittest.TestCase):
    def test_order(self):
        for site in ("ckan", "dkan"):
            spec = job(site)
            row = run(spec, ["t", "pst", "rpts", "s"])
            study.validate(row, spec)
            first, last = groups(row)
            self.assertEqual(first["request"], 3)
            self.assertEqual(first["searches"], [3])
            self.assertEqual(first["priorTableWrites"], [1])
            self.assertEqual(first["sameBatchTableWrites"], [3, 4] if site == "ckan" else [4])
            self.assertEqual(first["sameBatchAccess"], [2])
            self.assertEqual(first["proposed"], 4)
            self.assertEqual([a["kind"] for a in first["actions"]], ["refused", "rows", "table", "search"])
            self.assertEqual(last["priorAccess"], [2])
            self.assertEqual(last["sameBatchAccess"], [6])
            self.assertEqual(last["reply"], "tools")
            self.assertEqual(last["actions"], [])
            self.assertEqual(last["proposed"], 1)
            self.assertNotIn("CANARY", json.dumps(row))
            self.assertNotIn(study.table(site, "unique"), json.dumps(history(row)))
            self.assertIn("included the table ID" if site == "ckan" else "supplied dataset ID", first["context"])

    def test_shared(self):
        for site in ("ckan", "dkan"):
            row = run(job(site), ["ss", "s", "p"])
            first, second = groups(row)
            self.assertEqual(first["searches"], [1, 2])
            self.assertEqual(first["matches"], [1, 2])
            self.assertEqual(first["actions"][0]["kind"], "search")
            self.assertEqual(second["priorTableWrites"], [1, 2] if site == "ckan" else [])
            self.assertEqual(second["actions"][0]["call"], 4)
            self.assertEqual(second["actions"][0]["kind"], "rows")
            counts, _ = follow.summary([dict(site=site, followups=[first, second])])
            self.assertEqual(counts[site]["requests"], 2)
            self.assertEqual(counts[site]["first"], {"search": 1, "rows": 1})
            self.assertFalse(row["score"]["passed"])

    def test_routes_and_correction(self):
        row = run(job("dkan"), ["s", "dmp"])
        g, = groups(row)
        self.assertEqual([a["kind"] for a in g["actions"]], ["dataset_rows", "metadata", "rows"])
        g, = groups(run(job("ckan"), ["s", "", "p"]))
        self.assertEqual(g["reply"], "submission")
        self.assertEqual(g["actions"], [])
        g, = groups(run(job("ckan"), ["", "s", "t"]))
        self.assertEqual((g["request"], g["actions"][0]["call"]), (3, 2))

    def test_stops(self):
        spec = job("dkan")
        terminal = reply(study.MODELS["oss"], ["CANARY"])
        terminal.body = terminal.body.replace(b'"tool_calls"', b'"length"', 1)
        row = run(spec, ["s"], terminal=terminal)
        g, = groups(row)
        self.assertEqual(g["reply"], "truncated")
        self.assertEqual(g["actions"], [])
        self.assertNotIn("CANARY", json.dumps(row))
        g, = groups(run(spec, ["s"], terminal=ModelHop("error", sent=True)))
        self.assertEqual(g["reply"], "no_reply")
        self.assertFalse(groups(run(spec, ["s"], terminal=ModelHop("error", sent=False))))
        self.assertFalse(groups(run(spec, ["s"*9])))

    def test_unavailable_and_legacy(self):
        row = run(job("ckan"), ["s", "t"])
        with patch.object(follow.History, "snapshot", side_effect=RuntimeError("CANARY")):
            bad = run(job("ckan"), ["s", "t"])
        self.assertTrue(history(bad)["unavailable"])
        self.assertEqual(groups(bad)[0]["reply"], "unavailable")
        self.assertEqual(row["score"], bad["score"])
        self.assertNotIn("CANARY", json.dumps(bad))
        del row["searchTrace"]["delivery"]["followup"]
        study.validate(row, job("ckan"))
        self.assertEqual(groups(row)[0]["reply"], "not_recorded")
        counts, _ = follow.summary([dict(site="ckan", followups=groups(row))])
        self.assertIsNone(counts["ckan"]["first"])
        self.assertEqual(counts["ckan"]["notRecorded"], 1)

    def test_interruption(self):
        delivery = study.search_delivery.Delivery()
        issued = []
        with self.assertRaises(RuntimeError):
            run(job("dkan"), ["s", "p"], progress=Mock(side_effect=[None, RuntimeError()]),
                delivery=delivery, issued=issued)
        ledger = st.capture(issued, "dkan", delivery=delivery)
        partial = dict(site="dkan", searchTrace=ledger)
        g, = groups(partial, True)
        self.assertEqual((g["reply"], g["proposed"], g["actions"]), ("tools", 1, []))
        delivery.history.replies.pop()
        partial["searchTrace"] = st.capture(issued, "dkan", delivery=delivery)
        self.assertEqual(groups(partial, True)[0]["reply"], "unknown")

    def test_validation(self):
        spec = job("ckan")
        row = run(spec, ["ts", "p"])
        data = history(row)
        for change in (dict(version="CANARY"), dict(raw=1), dict(replies=[]), dict(datasetPages=[3]),
                       dict(tableWrites=[True]), dict(tableWrites=[2]), dict(tableWrites=[1, 1])):
            bad = deepcopy(row)
            history(bad).update(change)
            with self.assertRaises(EvidenceError):
                study.validate(bad, spec)
        for change in (dict(start=True), dict(start=1), dict(kind="other"), dict(kind="submission"),
                       dict(proposed=True), dict(proposed=17), dict(proposed=0), dict(raw=True)):
            bad = deepcopy(row)
            history(bad)["replies"][1].update(change)
            with self.assertRaises(EvidenceError):
                study.validate(bad, spec)
        # Older records have no independent data-call boundaries to catch this.
        legacy = deepcopy(row)
        legacy.pop("evidenceTrace", None)
        study.validate(legacy, spec)
        history(legacy)["replies"][1]["start"] = 1
        with self.assertRaises(EvidenceError):
            study.validate(legacy, spec)
        self.assertEqual(data["tableWrites"], [1])
        cell = workspace.project(dict(row, identifier="oss"), spec, 1)
        workspace.validate_cell(cell, 1)
        history(cell)["replies"].pop()
        with self.assertRaises(EvidenceError):
            workspace.validate_cell(cell, 1)

    def test_observer_faults(self):
        spec = job("dkan")
        expected = run(spec, ["s", "d"])
        with patch.object(follow.History, "observe", side_effect=ValueError("CANARY")):
            observed = run(spec, ["s", "d"])
            d, codes = study.search_delivery.Delivery(), []
            with self.assertRaises(RuntimeError):
                run(spec, ["s", "d"], delivery=d, issued=codes, progress=Mock(side_effect=[None, RuntimeError()]))
            self.assertTrue(st.capture(codes, "dkan", delivery=d)["delivery"]["followup"]["unavailable"])
        d = study.search_delivery.Delivery()
        d.history.dataset_pages = Mock()
        d.history.dataset_pages.append.side_effect = ValueError("CANARY")
        for row in (observed, run(spec, ["s", "d"], delivery=d)):
            self.assertTrue(history(row)["unavailable"])
            self.assertEqual(row["score"], expected["score"])
            self.assertEqual(row["events"], expected["events"])
            self.assertNotIn("CANARY", json.dumps(row))

    def test_proposal_limits(self):
        spec = job("ckan")
        for count in (follow.MAX_CALLS, follow.MAX_CALLS+1):
            row = run(spec, ["s", "p"*count])
            g, = groups(row)
            if count == follow.MAX_CALLS:
                self.assertEqual((g["proposed"], len(g["actions"])), (count, 7))
            else:
                self.assertEqual(g["reply"], "no_reply")
        empty = reply(study.MODELS["oss"])
        empty.body = empty.body.replace(b"No verified evidence.", b"")
        with patch(__name__+".reply", side_effect=[reply(study.MODELS["oss"], [paths("ckan")[0]+study.api.dataset("ckan", "unique")]),
                                                    empty, reply(study.MODELS["oss"])]):
            self.assertEqual(groups(run(spec, ["s"]))[0]["reply"], "empty")

    def test_table_confirmation(self):
        original = study.search_delivery.Channel.expect
        def mismatch(ch, turn, number, *args):
            original(ch, turn, number, *args)
            if number == 1:
                ch.pending[number] = "CANARY"
        with patch.object(study.search_delivery.Channel, "expect", mismatch):
            row = run(job("ckan"), ["ts", "p"])
        g, = groups(row)
        self.assertEqual(g["sameBatchTableWrites"], [2])
        self.assertIn("no confirmed write", g["context"])
        self.assertNotIn("CANARY", json.dumps(row))

    def test_failed_tool(self):
        for batch in ("pp", "d"):
            d, codes = study.search_delivery.Delivery(), []
            with self.assertRaises(RuntimeError):
                run(job("dkan"), ["s", batch], delivery=d, issued=codes, fail_page=True)
            ledger = st.capture(codes, "dkan", delivery=d)
            self.assertEqual(codes, ["match"])
            self.assertFalse(ledger["delivery"]["followup"]["datasetPages"])
            g, = groups(dict(site="dkan", searchTrace=ledger), True)
            self.assertEqual((g["reply"], g["proposed"], g["actions"]), ("tools", len(batch), []))
        self.assertFalse(set(st.OTHER) - set(follow.ACTIONS) - {"page"})
        with self.assertRaises(study.api.Unsupported):
            study.api.route("dkan", "unique", study.api.STORE + study.api.dataset("dkan", "unique") + "/1")
        ledger["delivery"]["unavailable"] = True
        with self.assertRaises(EvidenceError):
            st.check(ledger, "dkan")

    def test_missing_last_observation(self):
        real = follow.History.observe
        def fail_later(history, reply, issued):
            if issued:
                raise RuntimeError("CANARY")
            real(history, reply, issued)
        d, codes = study.search_delivery.Delivery(), []
        with patch.object(follow.History, "observe", fail_later), self.assertRaises(RuntimeError):
            run(job("ckan"), ["s", "p"], delivery=d, issued=codes, progress=Mock(side_effect=[None, RuntimeError()]))
        partial = st.capture(codes, "ckan", delivery=d)
        self.assertTrue(partial["delivery"]["followup"]["unavailable"])
        self.assertNotIn("CANARY", json.dumps(partial))

    def test_context(self):
        for site in ("dkan", "ckan"):
            trials = [dict(site=site, followups=groups(run(job(site), batches)))
                      for batches in (["t", "s", "p"], ["ss", "rp"], ["sp", "t"])]
            counts, note = follow.summary(trials)
            self.assertEqual(counts[site]["context"], dict(priorTableId=1, sharedResults=1,
                                                          sameBatchAccess=1, multipleCalls=1, rowRequests=2))
            self.assertIn("Earlier table ID write", note)
            self.assertIn("Multi-call replies", note)
            row = run(job(site), ["s", "t"])
            cell = workspace.project(dict(row, identifier="oss"), job(site), 1)
            del cell["reason"]
            with self.assertRaises(EvidenceError):
                workspace.validate_cell(cell, 1)

    def test_table_sources(self):
        for site in ("ckan", "dkan"):
            g, = groups(run(job(site), ["t", "s", "x"]))
            self.assertEqual(g["priorTableWrites"], [1])
            self.assertEqual(g["actions"][0]["kind"], "refused")
            g, = groups(run(job(site), ["x", "s", "t"]))
            self.assertEqual(g["priorTableWrites"], [])
        url = study.api.STORE + study.api.dataset("dkan", "unique") + "/0"
        self.assertEqual(study.api.route("dkan", "unique", url+"/").path, url)

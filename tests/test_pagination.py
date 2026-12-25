"""Local-only page guidance, disclosure and paired controls."""
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

from opendata_agent_check import compare
from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.tasks import solver, mcptool, coverage
from opendata_agent_check.workspace import pagination as p, experiments
from opendata_agent_check.workspace.journey import Journey
from tools import grant_order, grant_pagination as study, grant_pagination_analysis as stats, seed_procurement

PAGE = dict(total=202, rows=100, rows_kept=100, partial=False)
NATIVE = dict(PAGE, state="measured", scope="page", total_status="reported", total_kept=True,
              length=4200, kept=4200)


class Pages(unittest.TestCase):
    def test_limits(self):
        for name, page in (("fetch", NATIVE), ("query_rows", PAGE)):
            self.assertEqual(p.next_page(name, dict(page, limit=200)), ("next", 100))
            self.assertEqual(p.next_page(name, dict(page, offset=100)), ("next", 200))
            self.assertEqual(p.next_page(name, dict(page, offset=102)), ("last", None))
            for bad in (dict(rows=0, rows_kept=0), dict(rows_kept=99), dict(total=None),
                        dict(offset=-1), dict(offset=True), dict(offset=103), dict(offset=1.0),
                        dict(offset=999901, total=1100000), dict(total=10**12+1)):
                self.assertIsNone(p.next_page(name, page | bad)[1])
        for bad in (dict(state="unknown"), dict(scope="filtered"), dict(total_status="inconsistent"),
                    dict(total_kept=False), dict(kept=4199)):
            self.assertIsNone(p.next_page("fetch", NATIVE | bad)[1])
        self.assertIsNone(p.next_page("sample_rows", PAGE)[1])
        self.assertIsNone(p.next_page("query_rows", dict(PAGE, partial=True))[1])
        self.assertIsNone(coverage._query("/api/1/datastore/query/x?offset=5&offset=0", "dkan", "", "x"))

    def test_tools(self):
        result = solver.Result(note="Response.", data="untrusted")
        tools = NS(run=lambda *a: result)
        j = NS(mark=lambda: 0, row=dict(trial=1, condition="mcp"), tracker=NS(table="table"),
               fetcher=NS(log=NS(entries=[]), redactor=NS(secrets=str)), clean_session=str)
        page = p.PageTools(tools, j)
        with patch.object(p.mcp_visibility, "observe", return_value=PAGE):
            for arg in [dict(resource="other"), dict(resource="table", filters={})]:
                self.assertIs(page.run("query_rows", arg, None), result)
            args = dict(resource="table", limit=100)
            new = page.run("query_rows", args, None)
            self.assertIn("query_rows", new.note)
            self.assertIn("offset=100", new.note)
            self.assertNotIn(result.data, new.note)
            self.assertIs(new.data, result.data)
            self.assertIs(j.pending_page[3], result)
            for owner in (True, False):
                redact = lambda text: "masked" if text == "100" else text
                j.clean_session = redact if owner else str
                j.fetcher.redactor.secrets = str if owner else redact
                self.assertIs(page.run("query_rows", args, None), result)
                self.assertEqual(j.pending_page[1:3], ("masked", None))

    def test_diagnostics(self):
        j = Journey(NS(log=NS(entries=[])), None, lambda _: None)
        j.row = dict(condition="mcp", trial=1, number=1, calls=[])
        j.tracker = NS(table="private")
        j.row_resources, j.names = {}, []
        calls = [solver.Call("", "query_rows", dict(resource=r)) for r in ("other", "private", "other", "private")]
        j.reply(1, NS(calls=calls))
        j.not_run(1, 1, "refused", "")
        for i, note in enumerate((mcptool.RPC_ERROR, mcptool.FAILED+"private", None), 2):
            j.ran(1, i, calls[i-1], solver.Result(error=True, note=note), 0)
        seen = j.row["calls"]
        self.assertEqual([c["resourceMatch"] for c in seen], [False, True, False, True])
        self.assertEqual([c.get("rowError") for c in seen], [None, "rpc", "tool", "other"])
        self.assertNotIn("private", str(seen))

    def test_delivery(self):
        c = dict(state="returned", data=True, tool="query_rows", turn=1, mcp_page=PAGE,
                 resourceMatch=True, pageStatus="next", nextOffset=100, shown=True)
        d = dict(c, turn=2, mcp_page=dict(PAGE, offset=100), nextOffset=200)
        j = dict(turns=3, calls=[c, d, d])
        r = dict(state="finished", settings=dict(page_guidance=True),
                 view=dict(tasks=dict(page_guidance=p.VERSION), journeys=[j]))
        self.assertEqual(p.summary(r), dict(version=p.VERSION, prepared=3, delivered=3, followed=1))
        for invalid in (dict(turn=1), dict(resourceMatch=False), dict(state="error"),
                        dict(mcp_page=dict(PAGE, offset=100.0)), dict(mcp_page=dict(PAGE, offset=[]))):
            j["calls"] = [c, d | invalid]
            self.assertEqual(p.summary(r)["followed"], 0)
        j["calls"] = [dict(c, shown=False), d]
        j["turns"] = 2
        self.assertEqual(p.summary(r), dict(version=p.VERSION, prepared=2, delivered=0, followed=0))
        j["calls"] = [dict(c, nextOffset=99)]
        self.assertEqual(p.summary(r)["prepared"], 0)
        j.update(cut=True, calls=[c])
        self.assertEqual(p.summary(r)["prepared"], 0)
        r["view"]["tasks"].clear()
        self.assertIsNone(p.summary(r))

    def test_options(self):
        for opt in (dict(page_guidance=1), dict(trace=True), dict(scope_guide=True),
                    dict(evidence="other"), dict(aggregates=True)):
            with self.assertRaisesRegex(experiments.Problem, "page guidance"):
                experiments.validate_options(None, [], **(dict(page_guidance=True) | opt))
        for sites, template, platform in (({}, "minimum", "dkan"), ({"x": 1}, "sum", "ckan"),
                                           ({"x": 1}, "maximum", "other")):
            with patch.object(experiments.netpolicy, "portal_url", return_value=("x", "")), self.assertRaisesRegex(
                    experiments.Problem, "Page guidance"):
                experiments.validate_selection(NS(sites=sites), [NS(id="a", template=template)], dict(platform=platform),
                                               "", ["a"], "scripted", False, "off", False, page_guidance=True)
        base = dict(page_guidance=p.VERSION, questions=[dict(template="minimum")])
        for invalid in (dict(scope_guide=True), dict(manual_prompt="x"), dict(aggregate_tools=True),
                        dict(questions=[dict(template="sum")]), dict(page_guidance="v2")):
            with self.assertRaisesRegex(compare.CompareError, "pagination"):
                compare._protocols(base | invalid)

    def test_twins(self):
        for site in ("dkan", "ckan"):
            base = grant_order.tables(site)["original"]
            collection, twins = seed_procurement.collection("grant-twins-"+site)
            self.assertEqual(collection, study.COLLECTION)
            self.assertEqual(len({t.slug for t in [base, *twins.values()]}), 3)
            for t in twins.values():
                self.assertEqual(t, study.replace(base, slug=t.slug))
                self.assertIsNot(t.records[0], base.records[0])
        self.assertEqual(study.twins("dkan")["left"].slug, study.twins("ckan")["right"].slug)
        with patch.object(seed_procurement, "local_admin"), patch.object(seed_procurement, "check_project"), patch.object(
                grant_order, "connect") as conn, patch.object(seed_procurement, "dkan") as create, patch.object(
                grant_order, "choose", return_value=[]):
            found = NS(skipped=0, truncated=False, handles=["dataset-ps-grants-501"])
            conn.return_value.enumerate.return_value = NS(ok=True, value=found)
            with self.assertRaises(EvidenceError):
                grant_order.create("dkan", twins=True, boundary=True)
            conn.assert_not_called()
            with self.assertRaises(EvidenceError):
                grant_order.create("dkan", twins=True)
            found.handles = []
            grant_order.create("dkan", twins=True)
            create.assert_called_once_with("grant-twins-dkan")

    def test_pairs(self):
        pages, counts = study.schedule()
        self.assertEqual((len(set(pages)), len(set(counts))), (16, 32))
        self.assertEqual(sum("-on-" in n for n in pages[::2]), 4)
        self.assertEqual(sum("-C-left" in n for n in counts[::2]), 2)
        rows = []
        for i, n in enumerate(pages):
            m, s, b, a = n.split("-")
            on = b == "on"
            rows.append(dict(model=m, site=s, wave=b, arm=a, op="minimum", first=i%2 == 0,
                             location=95 if a == "BA" else 105, attempt=1, method="mcp", other=False,
                             outcome="correct" if on else "wrong", target="value" if on else "not-seen", positive=on))
        rows[0].update(outcome="limit", target="unknown")
        a = stats.compare(rows)
        self.assertEqual([a[k]["gain"] for k in ("scheduled", "graded", "later", "value", "row")], [7, 7, 8, 7, 0])
        self.assertEqual([a[k]["n"] for k in ("scheduled", "graded", "value")], [8, 7, 7])
        for subset in [rows[1:], rows+[rows[0]], [dict(rows[0], location=12), *rows[1:]]]:
            with self.assertRaises(EvidenceError):
                stats.compare(subset)
        rows = []
        for i, n in enumerate(counts):
            m, s, b, a = n.split("-")
            rows.append(dict(model=m, site=s, wave=b, arm=a, first=i%2 == 0, op="row-count", attempt=1,
                             method="mcp", outcome="correct" if a == "left" else "wrong", other=False, errors=0, total=True))
        self.assertEqual(stats.controls(rows)["twins"]["C"]["copy"]["scheduled"]["loss"], 4)
        with self.assertRaises(EvidenceError):
            stats.controls(rows[:-1])

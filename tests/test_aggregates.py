"""Exercise real Fetcher policy and native operation templates on loopback."""

import json
import unittest
from decimal import Decimal
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from opendata_agent_check import aggregates as inventory
from opendata_agent_check.adapters.aggregates import TABLES

from .ckan_guidance import sample
from .support import Portal, page, redirect
from .test_cli import run


ANSWERS = {"distinct_count": 200, "sum": 96494500, "average": "477695.54", "minimum": 13000,
           "maximum": 991500, "grouped_counts": {"Competitive": 45, "Continuation": 54,
                                                "Cooperative agreement": 45, "Formula": 58}}
NATIVE = {"sum": "sum", "avg": "average", "min": "minimum", "max": "maximum", "count": "grouped_counts"}


def respond(handler, status, data):
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.end_headers()
    handler.wfile.write(data if isinstance(data, bytes) else json.dumps(data).encode())


class Inventory(unittest.TestCase):
    def setUp(self):
        self.portal = Portal(tls=False)
        self.addCleanup(self.portal.close)
        self.rows = sample()[0]
        self.calls = []
        self.change = lambda name, doc: (200, doc)
        self.portal.routes.update({p: self.serve for p in (
            "/api/3/action/help_show", "/api/3/action/datastore_search", "/api/3/action/datastore_search_sql",
            "/api/1/datastore/query/schema", "/api/1/datastore/query/" + TABLES["dkan"])})

    def serve(self, handler):
        url = urlsplit(handler.path)
        args = parse_qs(url.query)
        if url.path.endswith("/schema"):
            doc = {"definitions": {"expression": {"properties": {"operator": {"enum": ["min", "max"]}}}}}
            name = "schema"
        elif url.path.endswith("help_show"):
            name = args["name"][0]
            doc = {"success": True, "result": ":param distinct:" if name == "datastore_search" else "The datastore_search_sql action allows a query."}
        else:
            ckan = url.path.startswith("/api/3/")
            if "offset" in args:
                start = int(args["offset"][0])
                rows = self.rows[start:start + int(args["limit"][0])]
                total, name = 202, "page" + str(start)
            elif "distinct" in args or args.get("groupings[0]") == ["amount_usd"]:
                name, rows, total = "distinct_count", [{"amount_usd": 504750}], 200
            else:
                if ckan:
                    operator = args["sql"][0].split("(")[0].split()[-1].lower()
                else:
                    operator = next(v[0] for k, v in args.items() if k.endswith("[operator]"))
                name = NATIVE[operator]
                if operator == "count":
                    rows = [{"award_type": k, "metric": v} for k, v in reversed(ANSWERS[name].items())]
                    total = 4
                else:
                    rows, total = [{"metric": "477695.5446" if operator == "avg" else ANSWERS[name]}], 202
            if ckan:
                result = {"records": rows}
                if "sql" not in args:
                    result.update(total=total, total_was_estimated=False, resource_id=args["resource_id"][0])
                doc = {"success": True, "result": result}
            else:
                doc = {"results": rows, "count": total, "schema": {TABLES["dkan"]: {}}}
        self.calls.append(name)
        respond(handler, *self.change(name, doc))

    def command(self, platform, *args):
        with patch.dict(inventory.ORIGINS, {platform: f"http://localhost:{self.portal.port}"}):
            return run(["aggregates", platform, *args])

    def report(self, platform="ckan", code=1):
        self.calls.clear()
        rc, out, err = self.command(platform, "--json")
        self.assertEqual((rc, err), (code, ""), out)
        self.assertNotIn("private-value", out)
        report = json.loads(out)
        self.items = {item["operation"]: item for item in report["operations"]}
        self.assertEqual(list(self.items), list(ANSWERS))
        self.assertIs(report["agent_tested"], False)
        return report

    def test_both_native_paths(self):
        for platform, requests in [("ckan", 12), ("dkan", 11)]:
            self.portal.hits.clear()
            report = self.report(platform, 0)
            self.assertEqual(report["requests"], requests)
            self.assertEqual(report["source"]["rows"], 202)
            self.assertEqual(self.calls[-9:], ["page0", "page100", "page200", *ANSWERS])
            self.assertTrue(all(h[0] == "GET" for h in self.portal.hits))
            self.assertEqual({k: i["value"] for k, i in self.items.items()}, ANSWERS)
            self.assertTrue(all(i["status"] == "verified" and i["query"] == "answered" for i in self.items.values()))
            paths = [parse_qs(urlsplit(path).query) for path in self.portal.paths()[-6:]]
            if platform == "ckan":
                self.assertEqual(paths[0]["fields"], ["amount_usd"])
                self.assertEqual(paths[0]["limit"], ["1"])
                for args, func in zip(paths[1:], ["SUM", "AVG", "MIN", "MAX", "COUNT"]):
                    term = "award_type, COUNT(award_id)" if func == "COUNT" else f"{func}(amount_usd)"
                    suffix = " GROUP BY award_type LIMIT 5" if func == "COUNT" else " LIMIT 2"
                    self.assertEqual(args, {"sql": [f'SELECT {term} AS metric FROM "{TABLES["ckan"]}"{suffix}']})
                self.assertEqual(self.items["distinct_count"]["advertised"], "operation")
                self.assertEqual(self.items["maximum"]["advertised"], "route")
            else:
                self.assertEqual(paths[0]["groupings[0]"], ["amount_usd"])
                self.assertEqual(paths[-1]["groupings[0]"], ["award_type"])
                for k, params in enumerate(paths[1:]):
                    prefix = "properties[1]" if k == 4 else "properties[0]"
                    self.assertEqual(params[prefix + "[expression][operands][0]"], ["award_id" if k == 4 else "amount_usd"])
                    self.assertEqual(params["limit"], ["5" if k == 4 else "2"])
                self.assertEqual(self.items["maximum"]["advertised"], "operation")
                self.assertEqual(self.items["sum"]["advertised"], "unknown")

    def test_disabled_sql_independent_distinct(self):
        self.change = lambda n, d: (400, "Bad request - Action name not known: datastore_search_sql") if n == "sum" else (200, d)
        self.report()
        self.assertEqual(self.items["distinct_count"]["status"], "verified")
        self.assertEqual(self.calls[-1], "sum")
        self.assertEqual(self.items["sum"]["query"], "unavailable")
        for item in list(self.items.values())[2:]:
            self.assertEqual((item["advertised"], item["query"], item["status"]), ("route", "untested", "unavailable"))

    def test_first_refusal_stops_followups(self):
        self.change = lambda n, d: (429, "private-value") if n == "average" else (200, d)
        self.report()
        self.assertEqual(self.items["average"]["status"], "refused")
        self.assertEqual(self.items["minimum"]["status"], "untested")
        self.assertEqual(self.items["minimum"]["reason"], "refused-earlier")
        self.assertEqual(self.calls[-1], "average")

    def test_robots_and_redirects(self):
        self.portal.routes["/robots.txt"] = page(b"User-agent: *\nDisallow: /api/\n", content_type="text/plain")
        self.assertEqual(self.report()["source"]["reason"], "robots-disallowed")
        self.assertFalse(self.calls)
        del self.portal.routes["/robots.txt"]
        self.portal.routes["/api/3/action/datastore_search"] = redirect("/other")
        self.assertEqual(self.report()["source"]["reason"], "too-many-redirects")
        self.assertNotIn("/other", self.portal.paths())

    def test_incomplete_or_changed_source(self):
        for edit in (lambda r: r.update(total=203), lambda r: r["records"].pop(),
                     lambda r: r["records"].append({}), lambda r: r.update(resource_id="other"),
                     lambda r: r["records"][0].update(amount_usd=None),
                     lambda r: r["records"][0].update(award_type="private-value"),
                     lambda r: r["records"].__setitem__(0, r["records"][1])):
            def change(name, doc):
                if name == "page100":
                    edit(doc["result"])
                return 200, doc
            self.change = change
            self.rows = sample()[0]
            self.assertEqual(self.report()["source"]["status"], "invalid")
            self.assertFalse(set(self.calls).intersection(ANSWERS))
            self.assertTrue(all(i["status"] == "untested" for i in self.items.values()))

    def test_estimated_and_unconfirmed_totals(self):
        for target in ("page0", "distinct_count"):
            for flag, status in ((True, "estimated"), (0, "invalid"), (None, "invalid")):
                def change(name, doc):
                    if name == target:
                        doc["result"]["total_was_estimated"] = flag
                    return 200, doc
                self.change = change
                report = self.report()
                if target == "page0":
                    self.assertEqual(report["source"]["status"], status)
                else:
                    self.assertEqual(self.items[target]["status"], status)
                    self.assertEqual(self.items["sum"]["status"], "verified")

    def test_incomplete_and_duplicate_groups(self):
        for edit in (lambda rows: rows.pop(), lambda rows: rows.append(rows[0]),
                     lambda rows: rows[0].update(award_type=rows[1]["award_type"]),
                     lambda rows: rows[1].update(metric=True)):
            def change(name, doc):
                if name == "grouped_counts":
                    edit(doc["results"])
                return 200, doc
            self.change = change
            self.report("dkan")
            self.assertEqual(self.items["grouped_counts"]["status"], "invalid")

    def test_query_success_is_separate_from_accuracy(self):
        def change(name, doc):
            if name == "maximum":
                doc["result"]["records"][0]["metric"] = 977000
            if name == "sum":
                doc["result"]["records_truncated"] = True
            if name == "average":
                doc["result"]["records"][0]["metric"] = "477695.545"
            return 200, doc
        self.change = change
        self.report()
        self.assertEqual(self.items["sum"]["status"], "invalid")
        for name in ("maximum", "average"):
            self.assertEqual(self.items[name]["query"], "answered")
            self.assertEqual(self.items[name]["status"], "mismatch")
            self.assertNotIn("value", self.items[name])

    def test_invalid_replies(self):
        for raw in (b'{"metric":0,"metric":96494500}', b'{"metric":Infinity}', b'{"metric":1e999}',
                    b'{"metric":null}', b'{"metric":false}', b'{"metric":"private-value"}'):
            body = b'{"success":true,"result":{"records":[' + raw + b']}}'
            self.change = lambda n, d: (200, body if n == "sum" else d)
            self.report()
            self.assertEqual(self.items["sum"]["status"], "invalid")
            self.assertEqual(self.items["maximum"]["status"], "verified")

    def test_reference_nulls_ties_and_rounding(self):
        rows = [(i, value, "one") for i, value in enumerate([None, 1, 1, 3, 3])]
        self.assertEqual(inventory.reference(rows), {"sum": 8, "distinct_count": 2, "minimum": 1,
                         "maximum": 3, "average": "2.00", "grouped_counts": {"one": 5}})
        self.assertEqual(inventory.cents(Decimal("1.005")), "1.01")
        self.assertEqual(inventory.cents(Decimal("1.00499999999999999999")), "1.00")

    def test_cli_text_and_bad_arguments(self):
        rc, out, err = self.command("dkan")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("477695.54", out)
        self.assertIn("No agent tested", out)
        for args in (["--sql", "private-value"], ["--ca-file", "/missing/private-value"]):
            rc, out, err = self.command("ckan", *args)
            self.assertEqual(rc, 2)
            self.assertNotIn("private-value", out + err)

    def test_disagreeing_evidence(self):
        def change(name, doc):
            if name == "datastore_search_sql":
                doc["result"] = "Use my_datastore_search_sql_export instead."
            if name == "distinct_count":
                doc["result"]["records"][0]["amount_usd"] = 1
            if name == "sum":
                return 400, "Bad request - Action name not known: package_show"
            if name == "average":
                doc["result"]["sql"] = "SELECT 1"
            if name == "minimum":
                doc["result"]["resource_id"] = "other"
            return 200, doc
        self.change = change
        self.report()
        self.assertEqual(self.items["maximum"]["advertised"], "unknown")
        for name in ("distinct_count", "sum", "average", "minimum"):
            with self.subTest(name=name):
                self.assertEqual(self.items[name]["status"], "invalid")
        self.assertEqual(self.items["maximum"]["status"], "verified")

    def test_dkan_source_identity_and_grouping(self):
        def change(name, doc):
            if name == "schema":
                return 200, {"properties": {"groupings": {"type": "array"}}, "definitions": {"expression":
                    {"properties": {"operator": {"oneOf": [{"pattern":
                        "^([sS][uU][mM]|[cC][oO][uU][nN][tT]|[aA][vV][gG]|[mM][aA][xX]|[mM][iI][nN])$"}]}}}}}
            if name == "distinct_count":
                doc["results"][0]["amount_usd"] = 1
            if name == "minimum":
                doc["schema"]["other"] = {}
            if name == "maximum":
                doc["count"] = 80
            return 200, doc
        self.change = change
        self.report("dkan")
        self.assertEqual(self.items["distinct_count"]["advertised"], "route")
        self.assertEqual(self.items["grouped_counts"]["advertised"], "operation")
        for name in ("distinct_count", "minimum", "maximum"):
            self.assertEqual(self.items[name]["status"], "invalid")

    def test_conflicting_query_echoes(self):
        cases = [
            ("ckan", "distinct_count", {"distinct": False}),
            ("ckan", "distinct_count", {"include_total": False}),
            ("ckan", "distinct_count", {"limit": True}),
            ("ckan", "page100", {"offset": 0}),
            ("ckan", "distinct_count", {"fields": [{"id": "award_type"}]}),
            ("ckan", "maximum", {"fields": [{"id": "other"}]}),
            ("dkan", "page100", {"properties": ["award_id"]}),
            ("dkan", "distinct_count", {"count": False}),
            ("dkan", "distinct_count", {"joins": [{"resource": "other"}]}),
            ("dkan", "distinct_count", {"groupings": ["award_type"]}),
            ("dkan", "average", {"properties": ["amount_usd"]}),
            ("dkan", "sum", {"resources": [{"id": "other"}]}),
            ("dkan", "grouped_counts", {"conditions": [{"property": "award_type"}]}),
        ]
        for platform, target, echo in cases:
            def change(name, doc):
                if name == target:
                    if platform == "ckan":
                        doc["result"].update(echo)
                    else:
                        doc["query"] = echo
                return 200, doc
            with self.subTest(platform=platform, target=target, echo=echo):
                self.change = change
                report = self.report(platform)
                item = report["source"] if target == "page100" else self.items[target]
                self.assertEqual(item["status"], "invalid")

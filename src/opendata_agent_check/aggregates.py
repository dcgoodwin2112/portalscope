"""Native operation inventory for the pinned local grant study. No model or portal edits."""

import hashlib
import json
import re
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

from .adapters import ADAPTERS
from .adapters.aggregates import (OPERATIONS, OPERATORS, TABLES, advertised, descriptions, operation_url,
                                  route, source_url, sql_text)
from .fetcher import Fetcher, Limits
from .jsonio import as_dict

ORIGINS = {"dkan": "https://oac-dkan.ddev.site", "ckan": "https://localhost:8443"}
# Sorted (award ID, whole dollars, award type) from tools.fed_sample. Only these fields enter the queries.
SOURCE = "e30152beb486ff6d3c7ffdcdcb63de6a997ffbda377b718242e800c6dd78614f"
SIZE = 202
# Whole dollars in award ID order for verifying historical recordings and source claims.
ORDERED_AMOUNTS = (
    504750, 299000, 412750, 622250, 715250, 323500, 561750, 430750, 640250, 319250, 969250, 159500,
    759750, 977000, 214500, 726250, 897750, 876750, 58250, 16500, 279000, 433500, 341250, 21000,
    124500, 681750, 292250, 967250, 146750, 420250, 452250, 883000, 463750, 256750, 373000, 919500,
    917500, 252500, 571500, 930000, 933750, 51500, 901000, 24250, 849000, 569500, 516500, 100000,
    740500, 885750, 85500, 646750, 507250, 176250, 317750, 315000, 549750, 843000, 422250, 155250,
    315250, 811500, 697750, 526500, 816750, 20000, 561000, 254500, 415000, 50750, 311500, 127250,
    633000, 99750, 57750, 275750, 957000, 164000, 922500, 765000, 707500, 184000, 65250, 497000,
    754000, 168250, 304500, 991500, 824500, 762500, 490250, 434250, 617000, 266500, 265000, 257000,
    449500, 292500, 900250, 623250, 481250, 177500, 234500, 976250, 178250, 442750, 581750, 439250,
    573250, 49750, 906250, 870250, 259250, 922750, 100250, 495750, 857000, 531250, 590750, 966750,
    32750, 644750, 862500, 961750, 827750, 721750, 963750, 870500, 683750, 921500, 476000, 327500,
    109250, 273250, 861500, 492250, 321750, 516750, 51000, 535750, 592000, 771250, 134750, 110250,
    672250, 415750, 140250, 199250, 508750, 399500, 64000, 68000, 590750, 142750, 549500, 82000,
    496500, 407500, 472000, 427500, 554500, 380750, 457250, 519500, 658250, 292000, 162500, 181500,
    591750, 414500, 905000, 372750, 439250, 458250, 281500, 644000, 969000, 896250, 899000, 886000,
    417750, 625500, 181250, 127750, 877000, 578500, 474750, 13000, 680750, 700500, 538000, 227500,
    18750, 410000, 77500, 391250, 26000, 20250, 422750, 717250, 66500, 163750,
)


class EvidenceError(Exception):
    """Only fixed status and reason codes leave the verifier."""

    def __init__(self, status="invalid", reason="invalid-response"):
        self.status, self.reason = status, reason


def require(condition):
    if not condition:
        raise EvidenceError()


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def number(token):
    require(re.fullmatch(r"[0-9]{1,14}(?:\.[0-9]{1,20})?", token))
    return Decimal(token)


def read(adapter, url, purpose, *, sql=False, task=False, until=None):
    result = adapter.get(url, purpose=purpose, marked=purpose != "aggregate-description", task=task,
                         until=until, max_bytes=256 * 1024 if task else None)
    if result.outcome != "fetched":
        refused = result.outcome in ("auth-required", "refused")
        raise EvidenceError("refused" if refused else "untested", result.outcome)
    response = result.response
    require(not response.truncated and not response.undecoded)
    try:
        doc = json.loads(response.body.decode("utf-8-sig"), object_pairs_hook=unique,
                         parse_float=number, parse_constant=number)
    except (ValueError, RecursionError):
        raise EvidenceError() from None
    if sql and response.status == 400 and doc == "Bad request - Action name not known: datastore_search_sql":
        raise EvidenceError("unavailable", "sql-disabled")
    require(response.status == 200 and isinstance(doc, dict))
    return doc


def records(platform, doc, *, sql=False):
    if platform == "ckan":
        result = as_dict(doc.get("result"))
        require(doc.get("success") is True and result.get("records_truncated", False) is False)
        rows, total = result.get("records"), result.get("total")
        if not sql:
            require(result.get("resource_id") == TABLES[platform])
            if result.get("total_was_estimated") is True:
                raise EvidenceError("estimated", "estimated-total")
            require(result.get("total_was_estimated") is False)
    else:
        require(set(as_dict(doc.get("schema"))) == {TABLES[platform]})
        rows, total = doc.get("results"), doc.get("count")
    require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows))
    require(sql or (type(total) is int and total >= 0))
    return rows, total


def check_projection(fields, operation):
    require(isinstance(fields, list) and all(isinstance(key, str) for key in fields))
    names = set(fields)
    require(len(names) == len(fields))
    if operation is None:
        require({"award_id", "award_type", "amount_usd"} <= names)
    elif operation == "distinct_count":
        require(names == {"amount_usd"})
    else:
        require(names == ({"metric", "award_type"} if operation == "grouped_counts" else {"metric"}))


def check_echo(platform, doc, operation=None, offset=0):
    """When a portal echoes the query, reject contradictory scope or operations."""
    distinct = operation == "distinct_count"
    grouped = operation == "grouped_counts"
    limit = 100 if operation is None else 1 if distinct else 5 if grouped else 2
    if platform == "ckan":
        query = doc["result"]
        if "fields" in query:
            require(isinstance(query["fields"], list))
            check_projection([as_dict(field).get("id") for field in query["fields"]], operation)
        if operation and not distinct:
            return  # SQL has its own statement echo, no DataStore search options.
        require(query.get("include_total", True) is True and query.get("distinct", distinct) is distinct)
        require(not query.get("filters") and not query.get("q"))
    else:
        query = doc.get("query", {})
        require(isinstance(query, dict) and not query.get("conditions"))
        require(not query.get("joins") and query.get("count", True) is True)
        if operation is None and "properties" in query:
            check_projection(query["properties"], None)
        if "resources" in query:
            resources = query["resources"]
            require(isinstance(resources, list) and len(resources) == 1
                    and as_dict(resources[0]).get("id") == TABLES[platform])
        keys = ["amount_usd"] if distinct else ["award_type"] if grouped else []
        require(query.get("groupings", keys) == keys)
        if operation and "properties" in query:
            props = list(keys)
            if not distinct:
                field = "award_id" if grouped else "amount_usd"
                props.append({"alias": "metric", "expression": {"operator": OPERATORS[operation], "operands": [field]}})
            require(query["properties"] == props)
    for key, expected in (("limit", limit), ("offset", offset)):
        value = query.get(key, expected)
        require(type(value) is int and value == expected)


def integer(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,14}", value):
        return int(value)
    require(type(value) is int and 0 <= value < 10**14)
    return value


def cents(value):
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def reference(rows):
    amounts = [amount for _, amount, _ in rows if amount is not None]
    require(amounts)
    total = sum(amounts)
    return {"distinct_count": len(set(amounts)), "sum": total, "average": cents(Decimal(total) / len(amounts)),
            "minimum": min(amounts), "maximum": max(amounts),
            "grouped_counts": dict(sorted(Counter(kind for _, _, kind in rows).items()))}


def source(adapter, *, task=False, until=None):
    rows = verified_rows(adapter, task=task, until=until)
    return reference(rows), {amount for _, amount, _ in rows}


def verified_rows(adapter, *, task=False, until=None, purpose="aggregate-source"):
    rows = []
    for offset in range(0, SIZE, 100):
        doc = read(adapter, source_url(adapter, offset), purpose, task=task, until=until)
        page, total = records(adapter.platform, doc)
        check_echo(adapter.platform, doc, offset=offset)
        require(total == SIZE and len(page) == min(100, SIZE - offset))
        for row in page:
            key, kind = row.get("award_id"), row.get("award_type")
            require(isinstance(key, str) and isinstance(kind, str) and len(key) <= 40 and len(kind) <= 40)
            rows.append((key, integer(row.get("amount_usd")), kind))
    digest = hashlib.sha256(json.dumps(sorted(rows)).encode()).hexdigest()
    if digest != SOURCE:
        raise EvidenceError("invalid", "source-mismatch")
    return rows


def observed(platform, operation, doc, amounts):
    sql = route(platform, operation) == "datastore_search_sql"
    rows, total = records(platform, doc, sql=sql)
    if sql:
        result = doc["result"]
        require(result.get("resource_id", TABLES[platform]) == TABLES[platform])
        require(result.get("sql", sql_text(operation)) == sql_text(operation))
    check_echo(platform, doc, operation)
    if operation == "distinct_count":
        require(len(rows) == 1 and set(rows[0]) == {"amount_usd"})
        require(integer(rows[0]["amount_usd"]) in amounts)
        return total
    if operation == "grouped_counts":
        require(len(rows) == 4 and (sql or total == len(rows)))
        groups = {}
        for row in rows:
            require(set(row) == {"metric", "award_type"})
            label = row["award_type"]
            require(isinstance(label, str) and label not in groups)
            groups[label] = integer(row["metric"])
        return groups
    require(len(rows) == 1 and set(rows[0]) == {"metric"} and (sql or total == SIZE))
    value = rows[0]["metric"]
    if operation == "average":
        if isinstance(value, str):
            value = number(value)
        return cents(value if isinstance(value, Decimal) else Decimal(integer(value)))
    return integer(value)


def assess(adapter):
    platform = adapter.platform
    docs, descriptions_status = {}, {}
    for key, url in descriptions(adapter):
        try:
            docs[key] = read(adapter, url, "aggregate-description")
            descriptions_status[key] = "received"
        except EvidenceError as exc:
            descriptions_status[key] = exc.reason
    try:
        expected, amounts = source(adapter)
        check = {"status": "verified", "rows": SIZE, "pages": 3, "sha256": SOURCE}
    except EvidenceError as exc:
        expected = None
        check = {"status": exc.status, "reason": exc.reason}
    results = []
    disabled = False
    for op in OPERATIONS:
        path = route(platform, op)
        sql = path == "datastore_search_sql"
        item = {"operation": op, "route": path, "advertised": advertised(platform, op, docs),
                "query": "untested", "status": "untested", "reason": "source-unverified"}
        results.append(item)
        if expected is None:
            continue
        if sql and disabled:
            item.update(status="unavailable", reason="sql-disabled")
            continue
        try:
            doc = read(adapter, operation_url(adapter, op), "aggregate-operation", sql=sql)
            value = observed(platform, op, doc, amounts)
        except EvidenceError as exc:
            item.update(query=exc.status, status=exc.status, reason=exc.reason)
            if exc.reason == "sql-disabled":
                disabled = True
            continue
        if value == expected[op]:
            # Emit only values independently derived from the pinned synthetic source.
            item.update(query="answered", status="verified", reason="source-match", value=expected[op])
        else:
            item.update(query="answered", status="mismatch", reason="different-result")
    return {"format": "portalscope/aggregate-inventory/1", "platform": platform, "table": TABLES[platform],
            "source": check, "descriptions": descriptions_status, "operations": results,
            "requests": sum(e["sent"] for e in adapter.fetcher.log.entries), "agent_tested": False}


def run(platform, ca_file=None):
    fetcher = Fetcher(ORIGINS[platform], allow_private=True, ca_file=ca_file,
                      resolver=lambda host, port: ["127.0.0.1"],
                      limits=Limits(max_requests=12, min_interval=0, max_redirects=0, max_bytes=1024 * 1024))
    return assess(ADAPTERS[platform](fetcher))


def render(report, as_json=False):
    if as_json:
        return json.dumps(report, indent=2, sort_keys=True)
    check = report["source"]
    source_note = "202 awards across 3 pages" if check["status"] == "verified" else check["reason"]
    lines = [f"{report['platform'].upper()} | FY 2025 synthetic grants | {report['requests']} requests",
             f"Source {check['status']} ({source_note})", "Native operations only. No agent tested.", "",
             f"{'Operation':18} {'Advertised':12} {'Query':13} {'Result':13} Value or reason"]
    for item in report["operations"]:
        value = item.get("value", item["reason"])
        if isinstance(value, dict):
            value = ", ".join(f"{key} {count}" for key, count in value.items())
        lines.append(f"{item['operation']:18} {item['advertised']:12} {item['query']:13} {item['status']:13} {value}")
    return "\n".join(lines)

"""Reconstruct the invented FY 2025 grant table only. Never project arbitrary source rows."""

import hashlib
import json
import re
from collections import defaultdict

from .. import compare
from ..redact import Redactor
from ..tasks import questions
from ..tasks.trace import TEXT

FORMAT = "portalscope/grant-source/1"
RESOURCE = "81c04378-5c73-44b9-ab24-c78559b3e8e4"
DATASET = "427ccded-d99e-4e6c-9b0a-8a7fbe682233"
ROWS_SHA = "2311a2704bcf588a468e0f63b105a28634ee691f59a557f8a7cb4e8b144a29c6"
ORDER = "award_id ascending"
MAX_SOURCE = 65536
PAGE = 100
# Exact wire sizes of the three ASCII JSON responses for this version of the scripted fixture.
# A 4,000-character trace excerpt alone cannot establish that the rest of the rows arrived.
RESPONSE_BYTES = {"page": 18988, "all": 37142, "distinct": 678}
PATH = "/api/3/action/datastore_search?resource_id=" + RESOURCE
QUERIES = {
    "page": PATH + "&limit=100&offset=0&include_total=true",
    "all": PATH + "&limit=1000&offset=0&include_total=true",
    "distinct": PATH + "&limit=1&fields=amount_usd&distinct=true&include_total=true",
}
MISMATCH = "The recorded request does not match this grant source."
NO_TRACE = "A complete trace and matching request log are required."


class Unavailable(Exception):
    """Only fixed explanations can reach the page."""


def require(ok, reason=MISMATCH):
    if not ok:
        raise Unavailable(reason)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "The grant source has duplicate fields.")
    return obj


def source(path, trace):
    raw = compare.read_file(path, MAX_SOURCE)
    require(len(raw) <= MAX_SOURCE, "The grant source exceeds the fixture size limit.")
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    require(isinstance(doc, dict) and set(doc) == {"format", "resource", "order", "rows", "trace_sha256", "requests"}
            and doc["format"] == FORMAT, "Unrecognized grant source format.")
    require(doc["resource"] == RESOURCE, "The snapshot belongs to another resource.")
    require(doc["order"] == ORDER, "The award row order is unknown.")
    require(doc["trace_sha256"] == trace["trace_sha256"], "This snapshot belongs to another recording.")
    rows = doc["rows"]
    # This pin covers every value and the exact sequence, independently of the supplied manifest.
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True, allow_nan=False).encode()).hexdigest()
    require(digest == ROWS_SHA, "The source version or award order has changed.")
    requests = doc["requests"]
    require(type(requests) is list and 1 <= len(requests) <= 6)
    queries = {}
    for item in requests:
        require(isinstance(item, dict) and set(item) == {"seq", "query"} and type(item["seq"]) is int
                and item["seq"] > 0 and item["seq"] not in queries and isinstance(item["query"], str)
                and item["query"] in QUERIES)
        queries[item["seq"]] = item["query"]
    return rows, queries


def reconstruct(rows):
    amounts = defaultdict(list)
    for index, row in enumerate(rows, 1):
        amounts[row["amount_usd"]].append(dict(row=index, award=row["award_id"], date=row["award_date"],
                                               region=row["region"], recipient=row["recipient_type"]))
    pairs = [dict(amount=value, awards=group) for value, group in amounts.items() if len(group) > 1]
    return dict(awards=len(rows), distinct=len(amounts), pairs=pairs, singles=len(amounts) - len(pairs),
                page=PAGE, pageDistinct=len({r["amount_usd"] for r in rows[:PAGE]}))


def check_result(step, query, rows, counts):
    """The source supplies the complete ordered table. Cross-check the independent saved excerpt."""
    data = step.get("data")
    require(isinstance(data, str))
    if query == "distinct":
        require(not step.get("cut"))
        body = json.loads(data, object_pairs_hook=unique)
        require(isinstance(body, dict) and body.get("success") is True)
        result = body.get("result")
        require(isinstance(result, dict) and set(result) == {"resource_id", "include_total", "limit", "offset",
                "records", "fields", "total", "total_was_estimated", "distinct"})
        fields = result["fields"]
        require(isinstance(fields, list) and len(fields) == 1 and isinstance(fields[0], dict)
                and fields[0].get("id") == "amount_usd" and fields[0].get("type") == "int4")
        require(result.get("resource_id") == RESOURCE and result.get("distinct") is True
                and result.get("total_was_estimated") is False and result.get("include_total") is True
                and type(result.get("total")) is int and result["total"] == counts["distinct"]
                and type(result.get("limit")) is int and result["limit"] == 1
                and type(result.get("offset")) is int and result["offset"] == 0
                and result.get("records") == [{"amount_usd": min(r["amount_usd"] for r in rows)}])
        return
    # Match the clipped preview too. Never parse an incomplete excerpt as if it were a table.
    columns = ("award_id", "award_date", "region", "award_type", "amount_usd", "recipient_type")
    sample = [dict(_id=i, **{name: r[name] for name in columns}) for i, r in enumerate(rows[:25], 1)]
    body = dict(help="/api/3/action/help_show?name=REDACTED", success=True,
                result=dict(resource_id=RESOURCE, include_total=True, limit=PAGE if query == "page" else 1000,
                            offset=0, records=sample))
    require(step.get("cut") == ["data"] and data == json.dumps(body, ensure_ascii=False)[:TEXT])


def bind(view, trace, rows, queries, counts):
    require(view["platform"] == "ckan" and not view["path"] and view["model"]["provider"] == "scripted"
            and re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}", view["origin"]), MISMATCH)
    require(len(view["rows"]) == len(trace["trials"]) == 4 and len(view["questions"]) == 2, NO_TRACE)
    links = []
    for row, trial in zip(view["rows"], trace["trials"]):
        template = view["questions"][row["question"]]["template"]
        require(template in ("row-count", "distinct-values"))
        distinct = template == "distinct-values"
        title = "Grant awards, fiscal year 2025"
        table = dict(dataset=DATASET, dataset_title=title, resource=RESOURCE, resource_title=title + " (CSV)")
        question = questions.make(template, dict(table, column="amount_usd") if distinct else table)
        asked = trial["asked"]
        require(not asked.get("cut") and asked["sentence"] == question.sentence
                and asked["fields"] == [dict(label=k, value=v) for k, v in question.fields])
        saved = trace["results"]["tasks"]["questions"][row["question"]]
        count = counts["distinct" if distinct else "awards"]
        key = questions.Key("integer", str(count))
        require(saved["status"] == "asked" and saved["reason"] is None and saved["id"] == question.id
                and saved["fingerprint"] == questions.fingerprint(question.id, key),
                "The recorded question or independent grade does not match the source.")
        require(row["condition"] in ("fetch", "fetch-guided") and row["attempt"] == 1 and not row["replay"]["cut"], NO_TRACE)
        answer = row["replay"]["answer"]
        require(answer in (str(counts["awards"]), str(counts["distinct"])) and not trial["end"].get("cut")
                and row["outcome"] == ("correct" if answer == str(count) else "wrong"))
        require(not trial["end"]["declined"] and not trial["end"]["judged"] and row["reason"] is None)
        steps = [s for s in trial["steps"] if s["kind"] == "call"]
        replies = [s for s in trial["steps"] if s["kind"] == "reply"]
        require(len(replies) == len(steps) + 1 and replies[-1]["text"] == "ANSWER: " + answer
                and not replies[-1].get("cut") and replies[-1]["stop"] == "end" and replies[-1]["calls"] == 0
                and all(r["stop"] == "tool" and r["calls"] == 1 for r in replies[:-1]), NO_TRACE)
        expected = ["page" if row["condition"] == "fetch-guided" else "all"]
        if distinct:
            expected.append("distinct")
        require(len(steps) == len(expected), NO_TRACE)
        link = []
        for step, kind in zip(steps, expected):
            require(step["state"] == "ran" and step["name"] == "fetch" and not step["error"]
                    and len(step["requests"]) == 1 and step["turn"] == step["call"])
            seq = step["requests"][0]
            request = trace["requests"][seq]
            redacted = Redactor().url(QUERIES[kind])
            require(request["local"] and request["bytes"] == step.get("observation", {}).get("length")
                    and request["bytes"] == RESPONSE_BYTES[kind])
            require(queries.pop(seq, None) == kind and request["sent"] and request["method"] == "GET"
                    and request["purpose"] == "task-fetch" and request["condition"] == row["condition"]
                    and request["outcome"] == "response" and request["status"] == 200 and request["whole"]
                    and request["url"] == view["origin"] + redacted and step["arguments"] == json.dumps(dict(url=redacted))
                    and step.get("observation", {}).get("distinct") is (kind == "distinct"))
            check_result(step, kind, rows, counts)
            link.append(dict(number=step["call"], seq=seq, query=kind))
        links.append(link)
    require(not queries and {q["template"] for q in view["questions"]} == {"row-count", "distinct-values"})
    return links


def attach(view, trace, path):
    """A failed source match only disables reconstruction. Keep the original Evidence available."""
    try:
        require(trace["requests"] is not None and not trace["cut"], NO_TRACE)
        rows, queries = source(path, trace)
        counts = reconstruct(rows)
        links = bind(view, trace, rows, queries, counts)
    except Unavailable as exc:
        view["twin"] = dict(reason=str(exc))
    except (OSError, ValueError, RecursionError, OverflowError):
        view["twin"] = dict(reason="The grant snapshot is missing or unreadable.")
    else:
        view["twin"] = counts
        for row, link in zip(view["rows"], links):
            row["sourceCalls"] = link


def summary(twin):
    if "reason" in twin:
        return "Digital Twin unavailable · " + twin["reason"]
    lines = [f"{twin['awards']} awards · {twin['distinct']} distinct amounts",
             f"First {twin['page']} awards · {twin['pageDistinct']} distinct amounts"]
    for pair in twin["pairs"]:
        a, b = pair["awards"]
        lines.append(f"${pair['amount']:,} · rows {a['row']} and {b['row']} · {a['award']} and {b['award']}")
    return "  /  ".join(lines)

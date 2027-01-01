"""Offline operation paths for the two synthetic grant fixtures.

Only fixed labels, ordinals, costs and check results leave this module. A setup
is declared by the experimenter. The saved trace does not list tool offers.
"""

import json
import os
from decimal import Decimal
from urllib.parse import parse_qs, urlsplit

from opendata_agent_check import aggregates as inventory, compare, observatory, tracepage
from opendata_agent_check.adapters.aggregates import CKAN_SEARCH, CKAN_SQL, DKAN_STORE, OPERATORS, TABLES, sql_text
from opendata_agent_check.jsonio import as_dict
from opendata_agent_check.observatory import replay
from tools import grant_evidence as evidence
from opendata_agent_check.tasks import grader, grouped, quality, questions, shown

SETUPS = ("native", "guided", "tools")
NAMES = {"distinct_count": "distinct_count", "sum": "sum", "average": "average",
         "min": "minimum", "max": "maximum", "grouped_counts": "grouped_counts"}
GROUPS = dict(zip(grouped.GRANT_CATEGORIES, (45, 54, 45, 58), strict=True))
ANSWERS = {"distinct_count": 200, "sum": 96494500, "average": "477695.54", "minimum": 13000,
           "maximum": 991500, "grouped_counts": GROUPS}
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
AMOUNTS = frozenset(ORDERED_AMOUNTS)
DISTINCT = {
    "dkan": ("qcedf62bbfd86f409", "5dc3e9ef8839d3d310461c91a1804160acc0459887be2172c097b8d989c3b89f"),
    "ckan": ("q186ac8272b6e9604", "8d9faa250af8dc64e36a21622ec820f8f337b6d5570d84bc2b0f762b4c7a2748"),
}
ASK = {
    "distinct_count": "How many different amount_usd values are there across all awards?",
    "average": "What is the average (arithmetic mean) of amount_usd across all awards? Give the number rounded to the nearest cent.",
    "grouped_counts": grouped.GRANT_QUESTION,
    **{op: f"What is the {op}{' of' if op == 'sum' else ''} amount_usd across all awards? Give the whole dollar amount as a number."
       for op in ("sum", "minimum", "maximum")},
}


def question(platform, operation, supplied):
    text = grouped.grant_text(platform, supplied, ASK[operation])
    if operation == "grouped_counts":
        return dict(template="hand", text=text, kind="string", answer=" ".join(map(str, GROUPS.values())))
    value = 477695.54 if operation == "average" else ANSWERS[operation]
    return dict(template="hand", text=text, kind="number", answer=value, tolerance=0)


def require(value):
    if not value:
        raise ValueError("unmatched grant evidence")


def targets(platform, entries):
    known = {}
    for op in ANSWERS:
        for supplied in (True, False):
            q = questions._hand(question(platform, op, supplied))
            known[q.id, q.fingerprint] = (op, supplied, q.sentence)
    known[DISTINCT[platform]] = ("distinct_count", True, None)
    result = {}
    for i, entry in enumerate(entries):
        if entry["template"] == "row-count":  # separate control in the distinct study
            continue
        key = entry["id"], entry["fingerprint"]
        require(key in known and entry["status"] == "asked")
        require(entry["template"] == ("distinct-values" if key == DISTINCT[platform] else "hand"))
        op, supplied, sentence = known[key]
        if "answer_format" in entry:
            require(op == "grouped_counts")
            if entry["answer_format"] == shown.KEYED:
                sentence = grouped.grant_json(sentence)
        result[i] = (op, supplied, sentence)
    require(result)
    return result


def decode(text):
    if not isinstance(text, str) or len(text) > tracepage.TEXT:
        return {}
    try:
        return as_dict(json.loads(text, object_pairs_hook=inventory.unique, parse_float=inventory.number,
                                  parse_constant=inventory.number))
    except (ValueError, RecursionError, inventory.EvidenceError):
        return {}


def tool_value(op, data):
    field = "award_type" if op == "grouped_counts" else "amount_usd"
    name = next(k for k, v in NAMES.items() if v == op)
    if set(data) != {"field", name} or data["field"] != field:
        return None
    value = data[name]
    if op == "average":
        return inventory.cents(value) if isinstance(value, Decimal) else None
    if op == "grouped_counts":
        return value if isinstance(value, dict) and all(type(n) is int for n in value.values()) else None
    return value if type(value) is int else None


def native(platform, path, data):
    """Only a complete, recognized portal echo can identify a masked fetch."""
    if platform == "ckan":
        result = as_dict(data.get("result"))
        if data.get("success") is not True:
            return None
        if path == CKAN_SEARCH and result.get("distinct") is True and result.get("resource_id") == TABLES[platform]:
            rows = result.get("records")
            fields = result.get("fields", [{"id": "amount_usd"}])
            if (isinstance(rows, list) and rows and all(set(as_dict(r)) == {"amount_usd"} for r in rows)
                    and isinstance(fields, list) and len(fields) == 1 and as_dict(fields[0]).get("id") == "amount_usd"):
                return "distinct_count"
        if path == CKAN_SQL:
            for op in OPERATORS:
                sql = sql_text(op)
                if result.get("sql") in (sql, sql.rsplit(" LIMIT ", 1)[0]):
                    return op
    elif path == DKAN_STORE + TABLES[platform]:
        query = as_dict(data.get("query"))
        if query.get("properties") == ["amount_usd"] and query.get("groupings") == ["amount_usd"]:
            return "distinct_count"
        props = query.get("properties")
        if isinstance(props, list) and props:
            expr = as_dict(as_dict(props[-1]).get("expression"))
            for op, operator in OPERATORS.items():
                keys = ["award_type"] if op == "grouped_counts" else []
                if props[:-1] != keys or query.get("groupings", []) != keys:
                    continue
                if expr.get("operator") == operator and expr.get("operands") == [
                        "award_id" if op == "grouped_counts" else "amount_usd"]:
                    return op
    return None


def native_value(platform, op, data):
    # Earlier agents used the same unfiltered SQL without LIMIT, or DKAN's
    # ten-row limit. Keep the inventory's shape, identity and exactness checks.
    if op == "distinct_count":
        rows, total = inventory.records(platform, data)
        query = data["result"] if platform == "ckan" else data["query"]
        limit = query.get("limit", 1)
        if (type(limit) is not int or not 1 <= len(rows) <= limit <= 1000 or len(rows) > total
                or any(set(row) != {"amount_usd"} for row in rows)):
            return None
        values = {inventory.integer(row["amount_usd"]) for row in rows}
        if len(values) != len(rows) or not values <= AMOUNTS:
            return None
        key = "result" if platform == "ckan" else "query"
        inventory.check_echo(platform, {**data, key: dict(query, limit=1)}, op)
        return total
    if platform == "ckan":
        result = data["result"]
        data = dict(data, result=dict(result, sql=sql_text(op)))
    elif platform == "dkan":
        query = dict(data["query"])
        limit = query.pop("limit", 1)
        if type(limit) is not int or not 1 <= limit <= 1000:
            return None
        data = dict(data, query=query)
    return inventory.observed(platform, op, data, AMOUNTS)


def masked_query(address):
    # This format retains numeric paging and masks all other parameter
    # values. Don't combine unredacted instructions with a different echo.
    params = parse_qs(urlsplit(address).query, keep_blank_values=True, max_num_fields=100)
    return all(k in ("limit", "offset") or (k == "REDACTED" and not v) or v == "REDACTED"
               # A closing SQL identifier quote can survive the trace redactor.
               or (k == "sql" and v == 'REDACTED"')
               for k, values in params.items() for v in values)


def portal_get(req, origin, condition):
    return (req["local"] and req["sent"] and req["purpose"] == "task-fetch" and req["method"] == "GET"
            and req["condition"] == condition and req["url"].startswith(origin + "/"))


def event(platform, origin, setup, step, call, log, condition):
    event = dict(call=step["call"], turn=step["turn"], action="unknown", operation=None,
                 result="unknown", dispatch="unknown", exact=None)
    if step["state"] != "ran" or len(step["requests"]) != 1 or log is None:
        return event
    req = log[step["requests"][0]]
    if not portal_get(req, origin, condition):
        return event
    path = urlsplit(req["url"]).path
    event["dispatch"] = call["dispatch"]
    ok = req["status"] == 200 and req["outcome"] == "response" and not step["error"] and req["whole"]
    event["result"] = "returned" if ok else "failed"
    cut = step.get("cut", ())
    data = decode(step.get("data")) if ok and "data" not in cut else {}
    name = step["name"]
    if "name" in cut or "arguments" in cut:
        return event
    args = decode(step["arguments"])
    if name in NAMES:
        require(setup == "tools")
        op = NAMES[name]
        field = "award_type" if op == "grouped_counts" else "amount_usd"
        route = DKAN_STORE + TABLES[platform] if platform == "dkan" else (
            CKAN_SEARCH if op == "distinct_count" else CKAN_SQL)
        if path != route or args != {"field": field, "table_id": TABLES[platform]}:
            return event
        if not masked_query(req["url"]):
            return event
        event.update(action="tool", operation=op)
        value = tool_value(op, data)
    elif name == "fetch":
        url = args.get("url")
        if not isinstance(url, str) or set(args) != {"url"} or url.startswith("//"):
            return event
        absolute = origin + url if url.startswith("/") else url
        if not absolute.startswith(origin + "/") or urlsplit(absolute).path != path:
            return event
        # Request and trace redactors can mask parameter names differently.
        # Preserve contradictions in the numeric parameters both retain.
        def paging(address):
            query = parse_qs(urlsplit(address).query, keep_blank_values=True, max_num_fields=100)
            return {k: v for k, v in query.items() if k in ("limit", "offset")}
        if paging(absolute) != paging(req["url"]):
            return event
        op = native(platform, path, data)
        if op is None:
            # An ordinary page is only known where the result or the data
            # tracker establishes it. An ambiguous table call stays a fetch.
            route = step.get("coverage", {}).get("scope")
            if path in ("/api/3/action/package_search", "/api/1/search"):
                event["action"] = "search"
            elif path == "/api/3/action/package_show" or path.startswith("/api/1/metastore/schemas/dataset/items/"):
                event["action"] = "metadata"
                ckan = platform == "ckan"
                parts = (as_dict(data.get("result")).get("resources") if ckan and data.get("success") is True
                         else data.get("distribution") if not ckan else None)
                if isinstance(parts, list) and any(as_dict(part).get("id" if ckan else "identifier") == TABLES[platform]
                                                   for part in parts):
                    event["table_id_returned"] = True
            elif route == "page" and ok:
                event["action"] = "page"
            else:
                event["action"] = "fetch"
            return event
        if not masked_query(absolute) or not masked_query(req["url"]):
            return event
        event.update(action="native", operation=op)
        try:
            value = native_value(platform, op, data)
        except inventory.EvidenceError:
            value = None
    else:
        return event
    if op == "grouped_counts":
        event["bound"] = (not cut and evidence.request_shape(platform, req["url"])
                          and (name != "fetch" or evidence.request_shape(platform, absolute)))
        if name == "fetch" and platform == "dkan":
            query = as_dict(data.get("query"))
            if "limit" in query:
                limit = query["limit"]
                event["bound"] = (event["bound"] and type(limit) is int
                                  and paging(req["url"]).get("limit") == [str(limit)])
        if not event["bound"]:
            value = None  # Dispatch alone cannot establish receipt of this calculation.
    if value is not None:
        event["exact"] = value == ANSWERS[op]
    return event


def summarize(target, events, complete, answered):
    """Selections can precede failures. Success and receipt may occur on different calls."""
    first = events[0] if events else None
    choices = [e for e in events if e["operation"]]
    targets = [e for e in choices if e["operation"] == target]
    verified = [e for e in targets if e["exact"] is True]
    received = next((e for e in verified if e["dispatch"] == "confirmed"), None)
    ambiguous = not complete or any(e["action"] in ("unknown", "fetch") for e in events)
    miss = None if ambiguous else False
    delivered = True if received else None if (ambiguous or any(
        e["dispatch"] in ("unconfirmed", "unknown") or e["exact"] is None for e in targets)) else False
    retry = any(earlier["turn"] < later["turn"] and earlier["dispatch"] == "confirmed"
                and (earlier["operation"] != target or earlier["exact"] is False or earlier["result"] == "failed")
                for earlier in choices for later in verified)
    return dict(first_action=first["action"] if first else "none" if complete else "unknown",
                first_choice=first["operation"] if first else None,
                first_operation=choices[0]["operation"] if choices else None,
                selected=True if targets else miss, selected_call=targets[0]["call"] if targets else None,
                verified_call=verified[0]["call"] if verified else None,
                retry=True if retry else miss,
                delivered=delivered, received_turn=received["turn"] + 1 if received else None,
                before_answer=delivered if answered else None,
                direct=bool(len(events) == 1 and received) if complete and not ambiguous else None)


def measure(platform, origin, setup, row, trial, log, target):
    op, supplied, text = target
    item = dict(question=row["question"], operation=op, table_id="supplied" if supplied else "withheld", attempt=row["attempt"],
                setup=setup, offered=setup == "tools", grade=row["outcome"], guidance_turn=None,
                metadata_turn=None, calls=row.get("tool_calls"), requests=row.get("requests"), portal_requests=None,
                tokens_in=row.get("tokens_in"), tokens_out=row.get("tokens_out"), estimated=row.get("estimated"),
                tokens_estimated=row.get("tokens_estimated"), events=[], path="unknown")
    if not trial:
        return dict(item, **summarize(op, [], False, False))
    asked = trial["asked"]
    require(not asked.get("cut"))
    if text is not None:
        require(asked["sentence"] == text and not asked["fields"])
    else:
        values = asked["fields"]
        fields = dict(zip(("dataset_title", "dataset", "resource_title", "resource", "column"),
                          (part["value"] for part in values), strict=True))
        rebuilt = questions.make("distinct-values", fields)
        require(rebuilt.id == DISTINCT[platform][0] and asked["sentence"] == rebuilt.sentence
                and values == [dict(label=k, value=v) for k, v in rebuilt.fields])
    require(bool(asked.get("guidance") or asked.get("guidance_data")) == (setup != "native"))
    if not supplied:
        require(all(TABLES[platform] not in asked.get(name, "") for name in ("guidance", "guidance_data")))
    if log is None:
        return dict(item, **summarize(op, [], False, False))
    replayed = row["replay"]
    steps = [s for s in trial["steps"] if s["kind"] == "call"]
    replies = [s for s in trial["steps"] if s["kind"] == "reply"]
    if any(r["calls"] != sum(s["turn"] == r["turn"] for s in steps) for r in replies):
        return dict(item, **summarize(op, [], False, False))
    if op == "grouped_counts" and any(r["stop"] == "length" or not r["calls"] for r in replies[:-1]):
        # The solver cannot run a tool after a terminal or truncated reply.
        return dict(item, **summarize(op, [], False, False))
    complete = not replayed["cut"]
    for step, call in zip(steps, replayed["calls"], strict=True):
        item["events"].append(event(platform, origin, setup, step, call, log, row["condition"]))
    # The generic reader cannot distinguish an absent sent flag from a refusal.
    # Claim a cost only if every linked request is a confirmed portal GET.
    sent = [log[seq] for step in steps for seq in step["requests"]]
    linked = all(step["state"] != "ran" or step["requests"] for step in steps)
    if complete and linked and all(portal_get(req, origin, row["condition"]) for req in sent):
        item["portal_requests"] = len(sent)
    item["path"] = "complete" if complete else "partial"
    item["guidance_turn"] = row["stages"]["delivery"].get("turn")
    if not supplied:
        item["metadata_turn"] = next((e["turn"] + 1 for e in item["events"]
                                      if e.get("table_id_returned") and e["dispatch"] == "confirmed"), None)
    end = trial["end"]
    answered = bool(complete and end.get("answer") and not end.get("cut") and replies
                    and row["outcome"] in ("correct", "wrong") and not replies[-1].get("cut")
                    and replies[-1]["stop"] == "end" and not replies[-1]["calls"]
                    and (quality.submission(replies[-1]["text"], GROUPS)[1:] == (row["outcome"], end["answer"])
                         if asked.get("answer_format") == shown.KEYED else
                         grader.read(replies[-1]["text"]) == ("answer", end["answer"])))
    return dict(item, **summarize(op, item["events"], complete, answered))


def schedules(rows):
    """Keep question ordinals distinct, even for two maximums with different ID access."""
    result = []
    for question in sorted({row["question"] for row in rows}):
        members = [row for row in rows if row["question"] == question]
        first = members[0]
        sides = []
        for setup in dict.fromkeys(row["setup"] for row in members):
            trials = sorted((row for row in members if row["setup"] == setup), key=lambda row: row["attempt"])
            require([t["attempt"] for t in trials] == list(range(1, len(trials)+1)))
            sides.append(dict(setup=setup, scheduled=len(trials),
                              correct=sum(t["grade"] == "correct" for t in trials),
                              confirmed=sum(t["delivered"] is True for t in trials),
                              unknown=sum(t["delivered"] is None for t in trials)))
            if "quality" in first:
                sides[-1]["quality"] = quality.totals(trials)
            if "decision" in first:
                sides[-1]["decision"] = evidence.totals(trials)
        result.append(dict(question=question, operation=first["operation"], table_id=first["table_id"], sides=sides))
    return result


def analyze(runs):
    """Match study conditions before exposing any rows. Never join across platforms."""
    signature = guide = guide_source = None
    documents = []
    seen = set()
    rows = []
    require(runs and set(runs) <= set(SETUPS))
    for setup, directory in runs.items():
        if os.path.lexists(os.path.join(directory, "trace.jsonl")):
            trace = tracepage.read(directory)
            require(trace["trace_sha256"] not in seen)
            seen.add(trace["trace_sha256"])
            doc = trace["results"]
        else:
            doc = compare.load(directory)
            trace = None
        require(doc not in documents)
        documents.append(doc)
        section = doc["tasks"]
        if setup != "native":
            require(section["guidance"] in ("adapter", "portal") and guide_source in (None, section["guidance"]))
            guide_source = section["guidance"]
        view = observatory.tasks(doc)
        platform, origin = view["platform"], view["origin"]
        require(platform in TABLES and not view["path"] and origin == doc["run"]["origin"])
        require(section["prompt_version"] and section["tool_version"])
        if trace:
            require(trace["prompt_version"] == section["prompt_version"]
                    and trace["tool_version"] == section["tool_version"])
        model = section["model"]
        scripted = model["provider"] == "scripted"
        if scripted:
            port = urlsplit(origin).port
            require(port and origin == f"http://127.0.0.1:{port}")
        else:
            require(model["local"] is True and origin == inventory.ORIGINS[platform])
        condition = "fetch" if setup == "native" else "fetch-guided"
        require(set(section["conditions"]) == {condition} and model["id"] and section["judge"] is None)
        wanted = targets(platform, section["questions"])
        limits = section["limits"]
        require(1 <= limits["attempts"] <= 10 and len(wanted) <= 12)
        # An unmarked v1 grant recording used the same ordered line. Normalize
        # for matching only, without altering saved questions or their grades.
        comparable = [dict(q, answer_format=q.get("answer_format", shown.LINE),
                           prompt_version=q.get("prompt_version", shown.PROMPT_VERSION)) for q in section["questions"]]
        identity = (platform, origin, model, comparable, section["questions_file"], limits,
                    section["bounds"], doc["run"]["limits"], section["prompt_version"], section["tool_version"])
        require(signature is None or signature == identity)
        signature = identity
        if trace:
            replay.attach(view, trace)
        trials = trace["trials"] if trace else []
        for trial in trials:
            asked = trial["asked"]
            if setup != "native":
                current = section["guidance"], asked.get("guidance"), asked.get("guidance_data")
                require(guide is None or guide == current)
                guide = current
            if setup != "tools":
                require(not any(s.get("name") in NAMES for s in trial["steps"]))
        seqs = [seq for trial in trials for step in trial["steps"] if step["kind"] == "call"
                for seq in step["requests"]]
        require(seqs == sorted(seqs))
        scheduled = {(i, n) for i in wanted for n in range(1, limits["attempts"] + 1)}
        for index, row in enumerate(view["rows"]):
            i = row["question"]
            if i not in wanted:
                continue
            scheduled.remove((i, row["attempt"]))
            trial = trials[index] if index < len(trials) else None
            item = measure(platform, origin, setup, row, trial, trace and trace["requests"], wanted[i])
            protocol = row.get("answer_format", shown.LINE)
            prompt = section["prompt_version"]
            if prompt == shown.MIXED_VERSION:
                prompt = shown.version(protocol)
            item["quality"] = quality.from_trial(trial, item["grade"], ANSWERS[item["operation"]],
                                                 prompt, integer=wanted[i][2] is None, protocol=protocol)
            # The trace is cleaned and may be clipped. Never improve a captured
            # assessment by reinterpreting the remaining characters.
            diagnostic = item["quality"]
            captured = row.get("answer_quality")
            if captured and (not trial or any(item["quality"][key] != val for key, val in captured.items())):
                item["quality"] = quality.result("recorded", captured["facts"], captured["format"], protocol)
            if item["operation"] == "grouped_counts":
                item["decision"] = evidence.assess(item, trial, GROUPS, diagnostic)
            rows.append(item)
        require(not scheduled)
    return {"format": "portalscope/agent-paths/1", "platform": platform, "scripted": scripted,
            "setup_source": "operator", "diagnostics": quality.VERSION, "trials": rows, "schedules": schedules(rows),
            "model_label": "Scripted demonstration" if scripted else {
                "google/gemma-4-e2b": "Gemma 4 E2B", "openai/gpt-oss-20b": "GPT-OSS 20B",
            }.get(model["name"], "Local model")}


def render(report, as_json=False):
    if as_json:
        return json.dumps(report, indent=2, sort_keys=True)
    kind = "scripted" if report["scripted"] else "recorded model"
    lines = [f"{report['platform'].upper()} | FY 2025 grant paths | {kind} | setups declared by operator",
             "Setup    Operation        ID        Try  First call          Exact call  Receipt     Grade"]
    for row in report["trials"]:
        first = row["first_choice"] or row["first_action"]
        receipt = {True: "confirmed", False: "no", None: "unknown"}[row["delivered"]]
        lines.append(f"{row['setup']:9}{row['operation']:17}{row['table_id']:10}{row['attempt']:<5}"
                     f"{first:20}{str(row['verified_call'] or '-'):12}{receipt:12}{row['grade']}")
        lines.append("  " + detail(row, report["scripted"]))
        lines.append("  " + quality.detail(row["quality"]))
        if "decision" in row:
            lines.append("  " + evidence.detail(row["decision"]))
    for group in report["schedules"]:
        for side in group["sides"]:
            lines.append(f"Q{group['question']+1} · {group['operation']} · ID {group['table_id']} · {side['setup']} · "
                         f"{side['correct']}/{side['scheduled']} correct of scheduled · "
                         f"{side['confirmed']} confirmed · {side['unknown']} unknown")
            lines.append("  " + quality.summary_line(side["quality"]))
            if "decision" in side:
                lines.append("  " + evidence.summary(side["decision"]))
    return "\n".join(lines)


def detail(row, scripted):
    def value(key):
        v = row[key]
        return "unknown" if v is None else str(v).lower()

    costs = "scripted completions" if scripted else "model requests"
    return (f"Q{row['question']+1} · first operation {value('first_operation')} · target call {value('selected_call')} · "
            f"retry {value('retry')} · direct {value('direct')} · received turn {value('received_turn')} · "
            f"before answer {value('before_answer')} · field note turn {value('guidance_turn')} · "
            f"metadata ID turn {value('metadata_turn')} · {value('calls')} calls · {value('portal_requests')} portal requests · "
            f"{value('requests')} {costs} · tokens {value('tokens_in')} in / {value('tokens_out')} out / "
            f"{value('tokens_estimated')} estimated")

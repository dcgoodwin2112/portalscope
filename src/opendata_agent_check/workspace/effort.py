"""Descriptive, whole-run counters. No values from operator-supplied labels."""

FIELDS = (
    ("seconds", "Seconds"), ("portal", "Portal"), ("mcp", "MCP"), ("model", "Model"),
    ("tokens", "Tokens"), ("calls", "Tool calls"), ("shown", "Shown"),
)
NOTICE = (
    "Whole runs across all methods, including recorded setup and unsuccessful work. "
    "Portal and MCP count recorded sent requests. Logs can omit activity. Model counts written requests including retries. "
    "Model, tokens and seconds include judging when used. Seconds are rounded down. Recorded budget tokens may include estimates. "
    "Tool calls cover recorded trials. Shown counts acknowledged delivery to a later turn, including errors. It cannot prove use. "
    "Unknown means unavailable or inapplicable. Compare coverage and losses before judging efficiency. "
    "Review before sharing. Exact counts can identify a run."
)


def _count(n):
    return n if type(n) is int and 0 <= n <= 1_000_000_000 else None


def _sent(requests):
    if not isinstance(requests, list):
        return None, None
    portal = protocol = 0
    for row in requests:
        if not isinstance(row, dict) or type(row.get("sent")) is not bool:
            return None, None
        if row["sent"]:
            purpose = row.get("purpose")
            if not isinstance(purpose, str) or not purpose.strip():
                return None, None
            if purpose.startswith("mcp:"):
                protocol += 1
            else:
                portal += 1
    return portal, protocol


def _delivery(trials, paths):
    if not isinstance(trials, list) or not all(isinstance(t, dict) and _count(t.get("tool_calls")) is not None
                                               for t in trials):
        return None, None
    count = _count(sum(t["tool_calls"] for t in trials))
    if count is None or not isinstance(paths, list) or len(paths) != len(trials):
        return count, None
    shown = 0
    for i, (trial, path) in enumerate(zip(trials, paths, strict=True), 1):
        if (not isinstance(path, dict) or path.get("cut") or _count(path.get("trial")) != i
                or not isinstance(path.get("calls"), list) or len(path["calls"]) != trial["tool_calls"]):
            return count, None
        for j, call in enumerate(path["calls"], 1):
            if (not isinstance(call, dict) or type(call.get("shown")) is not bool
                    or _count(call.get("trial")) != i or _count(call.get("call")) != j):
                return count, None
            shown += call["shown"]
    return count, shown


def _mapping(obj):
    return obj if isinstance(obj, dict) else {}


def measure(row):
    row = _mapping(row)
    view = _mapping(row.get("view"))
    tasks = _mapping(view.get("tasks"))
    used = _mapping(tasks.get("used"))
    portal, protocol = _sent(row.get("requests"))
    calls, shown = _delivery(tasks.get("trials"), view.get("journeys"))
    scripted = _mapping(row.get("settings")).get("model") == "scripted"
    return dict(seconds=_count(row.get("elapsed")), portal=portal, mcp=protocol,
                model=None if scripted else _count(used.get("model_requests_written")), tokens=_count(used.get("tokens_recorded")),
                calls=calls, shown=shown)


def advise(methods, gate):
    if any(pair["lost"] for pair in gate["methods"]):
        return "Inspect lost answers first, even if the allowed loss limit was met. A faster run can still lose answers."
    if any(m["evidence"] in ("excluded", "incomplete", "duplicate") for m in methods):
        return "Resolve gaps or duplicate evidence before comparing resource use."
    if any(m["evidence"] != "observed" for m in methods):
        return "Record at least two unchanged or verified restored controls before interpreting variation."
    return "Compare the same tasks and coverage across the controls. Verify source and evidence before acting on a lower count."


def summary(w, data, gate):
    rows = [measure(w.lookup(key)) for key in [data["baseline"], *data["repeats"]]]
    return dict(rows=rows, fields=[dict(key=k, label=v) for k, v in FIELDS],
                advice=advise(data["methods"], gate), notice=NOTICE)


def lines(roles, effort):
    yield "## Resource use by run"
    yield effort["advice"]
    for role, row in zip(roles, effort["rows"], strict=True):
        yield "- " + role + " · " + " · ".join(
            f"{label} {row[key] if row[key] is not None else 'unknown'}" for key, label in FIELDS)
    yield effort["notice"]

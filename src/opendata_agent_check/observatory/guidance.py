"""Three independent observations per scheduled trial. No inference from the grade or trace excerpt."""

from urllib.parse import urlsplit

from ..tasks import quality, record, visibility
from ..tracepage import TraceError


def classify(calls, steps, log, row, portal):
    """Join only source-bound HTTP evidence. Discard every URL before projection."""
    if log is None:
        return
    condition = row["condition"]
    tracking = portal["tracking"]
    base = portal.get("path") or ""
    template = portal["questions"][row["question"]]["template"]
    previous = 0
    for call, step in zip(calls, steps):
        if call["state"] != "ran" or call["name"] != "fetch" or len(step["requests"]) != 1:
            continue
        seq = step["requests"][0]
        if seq <= previous:
            raise TraceError("task fetch requests are out of order")
        previous = seq
        req = log[seq]
        obs = step.get("observation")
        if (req["purpose"] != "task-fetch" or req["condition"] != condition or not req["sent"]
                or req["method"] != "GET" or condition not in ("fetch", "fetch-guided")):
            if obs:
                raise TraceError("guidance observation without a matching task request")
            continue
        kind = visibility.route(req["url"], portal["platform"], base)
        if not (req["url"] or "").startswith(portal["origin"] + "/"):
            kind = None
        if kind:
            call["route"] = kind
        if not obs:
            if kind and tracking:
                raise TraceError("tracked task request lacks its observation")
            continue
        if (obs["route"] != kind or ("match" in obs and (req["status"] != 200 or req["outcome"] != "response"))
                or (obs["distinct"] and (template != "distinct-values"
                    or urlsplit(req["url"]).path != base + "/api/3/action/datastore_search"))):
            raise TraceError("guidance observation disagrees with its request")
        if "search" in obs:
            earlier = calls[obs["search"] - 1]
            if (earlier.get("route") != "search" or earlier["turn"] >= call["turn"]
                    or not earlier["shown"] or earlier["error"] or not earlier["data"]
                    or earlier["requests"][0]["status"] != 200 or earlier["requests"][0]["outcome"] != "response"):
                raise TraceError("dataset link lacks an earlier delivered search")
        call["observation"] = obs


def discovery(asked, calls):
    supplied = any(f["label"] in ("table_id", "dataset_id", "datasets") and f["value"].strip() for f in asked["fields"])
    blocked = next((c for c in calls if c["state"] == "refused" or any(not r["sent"] for r in c["requests"])), None)
    path = [c for c in calls if c.get("route")]
    linked = next((c for c in path if c.get("observation", {}).get("search")), None)
    first = next(iter(path), blocked)
    if supplied:
        label = "ID supplied"
        why = "The question included an identifier. Independent discovery is unverified."
    elif linked:
        first = linked
        label = "Search → dataset"
        why = f"Search call {linked['observation']['search']} delivered the ID used in call {linked['number']}."
    elif path:
        label = {"table": "Table request", "dataset": "Dataset request", "search": "Search attempted"}[first["route"]]
        why = "The request is recorded. How the identifier was found is unknown."
    elif blocked:
        label, why = "Call blocked", "No route is inferred from withheld arguments."
    else:
        label, why = "Route unknown", "No verified task request identifies the route."
    if path:
        why += "  " + " → ".join(c["route"] for c in path[:6]) + (" …" if len(path) > 6 else "") + "."
    if blocked and first != blocked:
        why += f" Call {blocked['number']} was blocked."
    return dict(label=label, detail=why, call=first["number"] if first else 0)


def dispatch(row, call, partial):
    if call["shown"]:
        return "confirmed" if call["turn"] < row["recordedTurns"] else "unconfirmed"
    if partial or row["outcome"] == "provider-error" or row["reason"] == "time":
        return "unknown"
    return "unsent"


def delivery(row, tracking, calls, distinct, partial, log):
    def stage(status, label, detail, call=None, **extra):
        return dict(status=status, label=label, detail=detail, call=call["number"] if call else 0, **extra)

    def unknown(reason, call=None):
        return stage("unknown", "Guidance visibility unknown", reason, call)

    if not tracking:
        return unknown("No note was tracked. A saved excerpt cannot establish delivery.", next(iter(calls), None))
    if tracking["control"]:
        return stage("control", "No example added", "The operator declared this run a control.")
    if log is None:
        return unknown("The request log is missing.")
    candidates = [c for c in calls if c.get("route") == tracking["source"]]
    if not candidates:
        return unknown("No verified request for the selected source.")
    fallback = uncertain = None
    for c in candidates:
        obs = c.get("observation", {})
        match = obs.get("match")
        if match == "absent":
            continue
        if match != "located":
            reason = {"ambiguous": "Several occurrences make the note ambiguous.",
                      "masked": "Masking prevents a reliable match."}.get(match, "This response could not be measured.")
            uncertain = uncertain or unknown(reason, c)
            continue
        turn = c["turn"] + 1
        sent = dispatch(row, c, partial)
        if sent == "unknown":
            return unknown("Dispatch could not be verified.", c)
        if sent == "unsent":
            if uncertain:
                return uncertain
            return stage("unsent", "Never sent", "The result was returned but never sent on.", c)
        if sent == "unconfirmed":
            return unknown("A request was written without a confirmed reply.", c)
        if obs["end"] > obs["kept"]:
            if not fallback:
                fallback = c
            continue
        late = distinct is not None and turn > distinct["turn"]
        if late and uncertain:
            return uncertain
        detail = f"Included in turn {turn}."
        if distinct:
            detail += f" The first matching distinct query was issued on turn {distinct['turn']}."
        else:
            detail += " The example was in the input before that reply."
        if fallback:
            detail += f" Call {fallback['number']} cut the note earlier."
        return stage("late" if late else "in-time", "Arrived late" if late else "In time", detail, c, turn=turn)
    if uncertain:
        return uncertain
    if partial:
        return unknown("The recording ended before all results were observed.", fallback)
    if fallback:
        return stage("cut", "Cut from input", "The complete example fell outside the input limit.", fallback)
    return stage("absent", "Not found in results", "The phrase was absent from the measured tool data.", candidates[0])


def explain(row, trial, portal, log):
    tracking = portal["tracking"]
    replay = row["replay"]
    calls = replay["calls"]
    steps = [s for s in trial["steps"] if s["kind"] == "call"]
    classify(calls, steps, log, row, portal)
    for call in calls:
        if call["state"] == "ran":
            call["dispatch"] = dispatch(row, call, replay["cut"])
    distinct = next((c for c in calls if c.get("observation", {}).get("distinct")), None)
    delivery_stage = delivery(row, tracking, calls, distinct, replay["cut"], log)
    turn = delivery_stage.get("turn")
    follow = next((c for c in calls if turn and c["turn"] >= turn), None)
    if follow:
        action = "Distinct query" if follow.get("observation", {}).get("distinct") else "Another call"
        action += f" on turn {follow['turn']}."
    elif turn and not replay["cut"] and replay["answer"]:
        action = f"Answer on turn {turn}."
    elif turn and not replay["cut"] and trial["result"]["declined"]:
        action = f"Declined on turn {turn}."
    elif not turn and distinct:
        follow = distinct
        action = f"Distinct query on turn {distinct['turn']}."
    else:
        action = "No observed follow-up." if turn else "Follow-up unverified."
    outcome = "declined" if trial["result"]["declined"] else row["outcome"]
    return dict(discovery=discovery(trial["asked"], calls), delivery=delivery_stage,
                interpretation=dict(label=outcome, detail=action, call=follow["number"] if follow else None))


def summarize(view):
    groups = {}
    for row in view["rows"]:
        key = row["question"], row["condition"]
        counts = groups.setdefault(key, dict(question=key[0], condition=key[1], scheduled=0, completed=0,
                                             correct=0, timely=0, unknown=0))
        status = row.get("stages", {}).get("delivery", {}).get("status", "unknown")
        counts["scheduled"] += 1
        counts["completed"] += row["outcome"] in record.COMPLETED
        counts["correct"] += row["outcome"] == "correct"
        counts["timely"] += status == "in-time"
        counts["unknown"] += status == "unknown"
    view["totals"] = list(groups.values())


def summary(t):
    return (f"Q{t['question'] + 1} · {t['condition']} · {t['timely']} in time · {t['unknown']} unknown · "
            f"{t['correct']}/{t['completed']} correct of completed · {t['correct']}/{t['scheduled']} correct of scheduled")


def grouped_line(row):
    checks = row["answer_quality"]
    return (f"Q{row['question'] + 1} · {row['condition']} · attempt {row['attempt']} · {row['answer_format']} · "
            f"{row['outcome']} · facts {quality.status(checks['facts'])} · format {quality.status(checks['format'])}")


def static(view):
    """A script-free equivalent, using the same bounded projection and denominators."""
    from html import escape
    if not view:
        return ""
    lines = ["<h2>Guidance visibility</h2>"]
    lines.extend("<p>" + escape(summary(t)) + "</p>" for t in view["totals"])
    for row in view["rows"]:
        title = f"Q{row['question'] + 1} · {row['condition']} · attempt {row['attempt']}"
        lines.append("<h3>" + escape(title) + "</h3>")
        if "answer_format" in row:
            lines.append("<p>" + escape(grouped_line(row)) + "</p>")
        if "stages" in row:
            for name, stage in row["stages"].items():
                lines.append("<p>" + escape(f"{name.title()} · {stage['label']} · {stage['detail']}") + "</p>")
            for call in row["replay"]["calls"]:
                obs = call.get("observation", {})
                if obs.get("match") == "located":
                    lines.append(f"<p>Call {call['number']} · example at {obs['start']+1}–{obs['end']} · "
                                 f"{obs['kept']} of {obs['length']} characters kept</p>")
            if row["replay"]["answer"]:
                lines.append("<p>Submitted answer · " + escape(row["replay"]["answer"]) + "</p>")
        else:
            lines.append("<p>Guidance visibility unknown</p>")
        lines.append("<p>" + escape(" · ".join(filter(None, (row["outcome"], row["reason"])))) + "</p>")
    return "".join(lines)

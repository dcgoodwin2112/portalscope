"""Descriptive counts for one run. Never combine independently matched pairs."""
from collections import Counter

from .compare import MAX_ATTEMPT
from .tasks import coverage
from .tasks.record import COMPLETED
from .tasks.runner import MAX_TRIALS

LABELS = {"fetch": "Direct", "fetch-guided": "Guided", "mcp": "MCP"}
DELIVERY = ("sent", "returned_only", "none", "unknown")


def delivery(row):
    """A successful nonempty tool preview on a later turn, irrespective of its contents."""
    replay = row.get("replay")
    if not replay or replay.get("cut"):
        return "unknown"
    status = "none"
    for call in replay["calls"]:
        if call["state"] != "ran" or call["error"] or not call.get("data"):
            continue
        if call.get("shown") is True and call["turn"] < row["turns"]:
            return "sent"
        if call.get("shown") is not False or call["turn"] < row["turns"]:
            status = "unknown"
        elif status == "none":
            status = "returned_only"
    return status


def measured(facts, header, requests):
    """Keep validated counts and page offsets without snippets, raw URLs or cell contents."""
    step = dict(name="fetch", requests=requests, error=False, data=True)
    if (not isinstance(facts, dict) or facts.get("state") != "measured"
            or not isinstance(requests, list) or not isinstance(header, dict) or not coverage.valid_header(header)
            or not coverage.valid(facts, header, step)):
        return {}
    counts = dict(clipped=facts["kept"] < facts["length"], rows=facts["rows"],
                  rows_kept=facts["rows_kept"], scope=facts["scope"])
    for key in ("offset", "values", "values_kept"):
        if key in facts:
            counts[key] = facts[key]
    return counts


def _preview(call, index):
    """Allowlist recorded observations. Rows on separate pages may overlap."""
    name = call.get("name")
    tool = name if name in ("fetch", "search", "get_dataset", "get_schema", "query_rows", "sample_rows",
                            "row_count", "distinct_count", "sum", "average", "min", "max",
                            "grouped_counts", "procurement_aggregate") else "other"
    preview = dict(call=index, tool=tool)
    if type(call.get("clipped")) is bool:
        preview["clipped"] = call["clipped"]
    if tool in ("fetch", "query_rows", "sample_rows") and "measurement" in call:
        preview.update(call["measurement"])
    return preview


def _side(row):
    state = delivery(row)
    side = dict(outcome=row["outcome"], delivery=state, previews=[])
    if state == "unknown":
        return side
    replay = row["replay"]
    if type(replay.get("guidance")) is bool:
        side["guidance"] = replay["guidance"]
    if state == "sent":
        for i, call in enumerate(replay["calls"], 1):
            if (call["state"] == "ran" and call.get("error") is False and call.get("data")
                    and call.get("shown") is True and 0 < call["turn"] < row["turns"]):
                side["previews"].append(_preview(call, i))
    return side


def _changes(shared, graded):
    if "fetch" not in graded:
        return
    for q, n in sorted(shared):
        base = graded["fetch"][q, n]
        for method in graded:
            if method == "fetch":
                continue
            other = graded[method][q, n]
            if base["outcome"] == other["outcome"]:
                continue
            movement = ("gained" if other["outcome"] == "correct" else
                        "lost" if base["outcome"] == "correct" else "tied")
            yield dict(question=q+1, attempt=n, method=method, movement=movement,
                       direct=_side(base), alternative=_side(other))


def _stops(rows, manual):
    counts = Counter()
    for (q, _), row in rows.items():
        if q in manual or row["outcome"] in (*COMPLETED, "skipped", "ungraded"):
            continue
        reason = row.get("reason")
        if row["outcome"] == "provider-error" and reason == "timeout":
            counts["timeout"] += 1
            continue
        counts[reason if row["outcome"] == "limit" and reason in ("time", "output-tokens", "tool-calls")
               else "other"] += 1
    return dict(counts)


def summarize(questions, attempts, conditions, rows, *, scripted, manual=frozenset()):
    """Rows use zero-based question positions and one-based attempts in a single recording."""
    methods = [m for m in LABELS if m in conditions]
    if len(methods) < 2:
        return None
    if (conditions.keys() - LABELS.keys() - {"alone"} or type(attempts) is not int
            or not 1 <= attempts <= MAX_ATTEMPT or len(questions)*attempts*len(conditions) > MAX_TRIALS):
        raise ValueError("invalid schedule")
    asked = {i for i, q in enumerate(questions) if q["status"] == "asked"}
    cells = {m: {} for m in conditions}
    for row in rows:
        q, n, m = row["question"], row["attempt"], row["condition"]
        if (type(q) is not int or type(n) is not int or q not in asked or not 1 <= n <= attempts or not conditions.get(m)
                or (q, n) in cells[m]):
            raise ValueError("invalid attempt")
        cells[m][q, n] = row
    for m in conditions:
        if conditions[m] and len(cells[m]) != len(asked)*attempts:
            raise ValueError("missing scheduled trial")

    planned = (len(questions) - len(manual))*attempts
    graded = {m: {k: t for k, t in cells[m].items() if k[0] not in manual and t["outcome"] in COMPLETED}
              for m in methods}
    shared = set.intersection(*(set(g) for g in graded.values()))
    unadmitted = (len(questions) - len(asked | manual))*attempts
    lines = []
    for m in methods:
        done = graded[m]
        outcomes = Counter(t["outcome"] for (q, n), t in cells[m].items() if q not in manual)
        info = dict(method=m, available=conditions[m], completed=len(done), stops=_stops(cells[m], manual),
                    skipped=outcomes["skipped"], ungraded=outcomes["ungraded"],
                    unadmitted=unadmitted,
                    cut=sum(outcomes.values()) - len(done) - outcomes["skipped"] - outcomes["ungraded"],
                    outside_correct=sum(done[k]["outcome"] == "correct" for k in done.keys() - shared))
        info["unavailable"] = 0 if conditions[m] else planned - info["unadmitted"]
        lines.append(info)
        if not shared:
            continue
        scored = Counter(done[k]["outcome"] for k in shared)
        evidence = Counter(delivery(done[k]) for k in shared)
        info.update(correct=scored["correct"], wrong=scored["wrong"], no_answer=scored["no-answer"],
                    delivery={state: evidence[state] for state in DELIVERY})
        if "fetch" in graded and m != "fetch":
            direct = {k for k in shared if graded["fetch"][k]["outcome"] == "correct"}
            right = {k for k in shared if done[k]["outcome"] == "correct"}
            info.update(gained=len(right - direct), lost=len(direct - right), tied=len(shared - (right ^ direct)))
    changes = list(_changes(shared, graded))
    return dict(version=2, scripted=scripted, planned=planned, matched=len(shared),
                changed=len(changes), changes=changes,
                manual=len(manual)*attempts, methods=lines)


def offline(view):
    return summarize(view["questions"], view["limits"]["attempts"],
                     {c["name"]: c["available"] is True for c in view["conditions"]}, view["rows"],
                     scripted=view["model"]["provider"] == "scripted")


def counts_only(summary):
    return {k: v for k, v in summary.items() if k != "changes"}


def describe(summary):
    """Portable text. Only controlled labels and counts leave the projection."""
    n = summary["matched"]
    yield f"Access methods · {n} of {summary['planned']} planned attempts matched across requested access methods"
    yield ("Scripted exercise." if summary["scripted"] else "Single model run.") + (
        " Compare the configured methods on shared completions only. A no-answer outcome counts as completed.")
    if summary["manual"]:
        yield f"Excluded {summary['manual']} manual slots per method."
    if not n:
        yield "No shared completions. Scores withheld."
    for item in summary["methods"]:
        label = LABELS[item["method"]]
        if not item["available"]:
            yield f"{label} · Unavailable or never reached"
            continue
        yield (f"{label} · {item['completed']} completed · {item['unadmitted']} outside admission · "
               f"{item['cut']} cut short · {item['skipped']} skipped · {item['ungraded']} ungraded · "
               f"{item['outside_correct']} correct outside the match")
        if n:
            movement = (f" · {item['gained']} gained · {item['lost']} lost · {item['tied']} tied vs Direct"
                        if "gained" in item else "")
            yield (f"{label} on {n} matched · {item['correct']} correct · {item['wrong']} wrong · "
                   f"{item['no_answer']} no answer{movement}")
            d = item["delivery"]
            if d["unknown"] == n:
                yield f"{label} tool delivery unknown for all matched attempts."
                continue
            yield (f"{label} tool data · {d['sent']} sent · {d['returned_only']} returned only · "
                   f"{d['none']} without data · {d['unknown']} unknown")
    if n:
        yield ("Sent counts matched attempts with a successful tool preview delivered to a later turn. "
               "Previews may be partial. Delivery cannot establish use.")
    changes = summary.get("changes", [])
    if changes:
        yield f"Changed outcomes vs Direct · {len(changes)} comparisons including wrong ↔ no answer."
        for m in summary["methods"]:
            group = [c for c in changes if c["method"] == m["method"]]
            if group:
                pairs = Counter((c["direct"]["outcome"], c["alternative"]["outcome"]) for c in group)
                for (before, after), count in sorted(pairs.items()):
                    yield f"{LABELS[m['method']]} · {before} → {after} · {count} changed"
                both = sum(c["direct"]["delivery"] == c["alternative"]["delivery"] == "sent" for c in group)
                unknown = sum("unknown" in (c["direct"]["delivery"], c["alternative"]["delivery"]) for c in group)
                yield f"Among these changes · preview sent on both methods {both} · delivery unknown on either {unknown}"
    for item in summary["methods"]:
        if item.get("stops"):
            yield LABELS[item["method"]] + " cut short · " + " · ".join(
                f"{key} {count}" for key, count in sorted(item["stops"].items()))


def inspect(summary):
    """Local CLI details. Portable reports stop at aggregate counts."""
    yield from describe(summary)
    for c in summary.get("changes", []):
        yield f"Q{c['question']} · Attempt {c['attempt']} · {LABELS[c['method']]} {c['movement']} vs Direct"
        for method, side in (("Direct", c["direct"]), (LABELS[c["method"]], c["alternative"])):
            guide = {True: "recorded", False: "none"}.get(side.get("guidance"), "unknown")
            yield f"  {method} · {side['outcome']} · tool data {side['delivery']} · initial guidance {guide}"
            for p in side["previews"]:
                detail = (f"{p['rows_kept']}/{p['rows']} complete rows · {p['scope']}"
                          if "rows" in p else "row coverage unknown")
                if "offset" in p:
                    detail += f" · offset {p['offset']}"
                if "values" in p:
                    detail += f" · {p['values_kept']}/{p['values']} tracked values"
                elif "values_kept" in p:
                    detail += f" · {p['values_kept']} tracked values · {p['nulls']} null · {p['missing']} missing"
                if "total" in p:
                    detail += f" · server reported {p['total']} total"
                if p.get("partial"):
                    detail += " · server marked partial"
                detail += {True: " · clipped", False: " · preview intact"}.get(p.get("clipped"), " · clipping unknown")
                yield f"    Call {p['call']} · {p['tool']} · {detail}"

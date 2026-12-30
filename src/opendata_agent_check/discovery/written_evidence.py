"""Bounded observations for the frozen grant fixture. Never persist page contents or answer text."""
import hashlib
import json
import re
from functools import lru_cache

from ..aggregates import require
from . import discovery_api as api, grant_benchmark as grants, search_trace

VERSION = "grant-evidence/1"
# Revision of the public synthetic generator, field order, pagination and scope.
FIXTURE = "efb6361f824a7a73a39bb860c30744ef300e62002645ef457532bbde2d3bd4bc"
CHECKS = ("counts", "example", "calculation", "format")
DATA = ("page", "summary")
REFUSED = search_trace.DENIALS.keys() | search_trace.UNCLASSIFIED.keys()


@lru_cache(maxsize=1)
def current():
    spec = [api.PAGE, api.SCOPE, grants.FIELDS, [grants.generate(c) for c in grants.CASES]]
    return hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest() == FIXTURE


def marks(answer, case):
    result = grants.grade(answer["text"], grants.generate(case), answer["delivered"])
    return {k: result[k] for k in CHECKS}


def contract():
    from . import run_discovery as study
    limits = study.solver.Limits()
    spec = [VERSION, FIXTURE, study.TRIAL_TOKENS, limits.turns, limits.tool_calls, limits.data_chars,
            study.PREFIX, study.QUESTION, study.SYSTEM, study.GUIDE, study.FIELDS, study.REVIEW]
    return hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()


def capture(row, delivery):
    """Freeze reply boundaries only after grading. Fail independently from search tracking."""
    try:
        calls = row["searchTrace"]["calls"]
        require(current() and not delivery.followup_failed and delivery.writes == row["requests"])
        replies = delivery.history.replies
        require(len(replies) == row["turns"])
        turns, answers = [], []
        for turn, reply in enumerate(replies, 1):
            end = replies[turn]["start"] if turn < len(replies) else len(calls)
            require(reply["start"] == len(turns) and end >= reply["start"])
            turns.extend([turn] * (end-reply["start"]))
            if reply["kind"] in ("submission", "empty"):
                answers.append(dict(request=turn, **marks(row["answers"][len(answers)], row["case"])))
        confirmed = [i for i, code in enumerate(calls, 1)
                     if code in DATA and delivery.written.get(i) == turns[i-1]+1]
        trace = dict(version=VERSION, contract=contract(), turns=turns, confirmed=confirmed, answers=answers)
        check(trace, row, "events")
        return trace
    except Exception:
        return dict(version=VERSION, unavailable=True)


def check(trace, row, source="path"):
    require(type(trace) is dict and trace.get("version") == VERSION)
    if set(trace) == {"version", "unavailable"}:
        require(trace["unavailable"] is True)
        return
    require(set(trace) == {"version", "contract", "turns", "confirmed", "answers"})
    require(type(trace["contract"]) is str and re.fullmatch("[0-9a-f]{64}", trace["contract"]))
    turns, confirmed, answers = trace["turns"], trace["confirmed"], trace["answers"]
    calls = row["searchTrace"]["calls"]
    n = row["requests"]
    for event in row[source]:
        if event["kind"] == "page":
            require(event["filters"] == sorted(set(event["filters"])))
    require(type(turns) is list and len(turns) == len(calls) <= 8)
    require(type(confirmed) is list and len(confirmed) <= len(calls))
    require(type(answers) is list and len(answers) <= 2)
    require(all(type(t) is int and 1 <= t <= n for t in turns) and turns == sorted(turns))
    require(all(type(i) is int and 1 <= i <= len(calls) and calls[i-1] in DATA and turns[i-1] < n
                for i in confirmed) and confirmed == sorted(set(confirmed)))
    require(len(row[source]) == sum(t < n and c not in REFUSED for t, c in zip(turns, calls)))
    delivery = row["searchTrace"].get("delivery", {})
    for item in delivery.get("items", []):
        if "turn" in item:
            require(turns[item["call"]-1] == item["turn"])
    replies = delivery.get("followup", {}).get("replies")
    if replies is not None:
        require(all(r["start"] == sum(t < i for t in turns) for i, r in enumerate(replies, 1)))
        require([a["request"] for a in answers] == [i for i, r in enumerate(replies, 1)
                                                    if r["kind"] in ("submission", "empty")])
    score = row["score"] if source == "events" else row
    previous = 0
    for j, a in enumerate(answers):
        require(type(a) is dict and set(a) == {"request", *CHECKS} and all(type(a[k]) is bool for k in CHECKS))
        request = a["request"]
        require(type(request) is int and previous < request <= n and request not in turns)
        if source == "events":
            original = row["answers"][j]
            require(a == dict(request=request, **marks(original, row["case"])))
            require(original["events"] == sum(t < request and c not in REFUSED for t,c in zip(turns, calls)))
        previous = request
    if source == "events":
        require(len(answers) == len(row["answers"]))
    if answers:
        prefix = [event for t, event in zip((t for t,c in zip(turns, calls) if c not in REFUSED), row[source])
                  if t < answers[0]["request"]]
        from .run_discovery import coverage
        supported = coverage(row["case"], prefix)["evidence"]
        require(score["first"] == (supported and all(answers[0][k] for k in CHECKS[:-1])))
    require(score["retry"] == (len(answers) == 2))
    require(score["first"] == (score["passed"] and len(answers) == 1))
    if row["finished"]:
        require(bool(answers) and previous == n and all(answers[-1][k] == score[k] for k in CHECKS))
    require(all(i in turns or any(a["request"] == i for a in answers) for i in range(1, n)))


def page(case, event):
    keys = event["filters"]
    require(keys == sorted(set(keys)) and all(k in api.SCOPE for k in keys))
    rows = api.selection(case, {k: api.SCOPE[k] for k in keys})
    start = event["offset"]
    result = rows[start:start+event["limit"]]
    require(type(event["rows"]) is int and len(result) == event["rows"])
    return {r["record_id"] for r in result}


def measure(row):
    """Union by request, not page. A repeated in-scope record never adds coverage twice."""
    trace = row.get("evidenceTrace")
    if trace is None:
        return dict(state="not_recorded")
    if trace.get("unavailable"):
        return dict(state="unavailable")
    if not current() or trace["contract"] != contract():
        return dict(state="different_contract")
    case = row["case"]
    needed = {r["record_id"] for r in api.selection(case, api.SCOPE)}
    require(bool(needed))
    calls = row["searchTrace"]["calls"]
    events = iter(row["path"])
    pending = 0
    batches = {}
    for i, (turn, code) in enumerate(zip(trace["turns"], calls, strict=True), 1):
        if code in REFUSED:
            continue
        if turn == row["requests"]:
            pending += int(code in DATA)
            continue
        event = next(events)
        if code in DATA:
            batches.setdefault(turn+1, []).append((i, event))
    seen, steps = set(), []
    repeat = excluded = empty = unknown = 0
    summary = False
    for request, batch in batches.items():
        new = copies = outside = blanks = missing = 0
        aggregate = False
        for number, event in batch:
            if number not in trace["confirmed"]:
                missing += 1
            elif event["kind"] == "summary":
                aggregate = True
            else:
                ids = page(case, event)
                scoped = needed & ids
                new += len(scoped - seen)
                copies += len(scoped & seen)
                outside += len(ids - needed)
                blanks += int(not ids)
                seen.update(scoped)
        repeat += copies
        excluded += outside
        empty += blanks
        unknown += missing
        summary |= aggregate
        steps.append(dict(request=request, calls=[i for i,_ in batch], added=new, repeated=copies,
                          outside=outside, empty=blanks, unconfirmed=missing, summary=aggregate,
                          covered=len(seen), remaining=len(needed)-len(seen), sufficient=summary or seen == needed))
    return dict(state="uncertain" if unknown else "measured", needed=len(needed), covered=len(seen),
                remaining=len(needed)-len(seen), repeated=repeat, outside=excluded, empty=empty,
                summary=summary, unconfirmed=unknown, outsidePath=pending, steps=steps,
                sufficient=summary or seen == needed)

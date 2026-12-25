"""Project only matched trace events. A result survives even if its recording ended early."""

from ..tasks.trace import ARGUMENTS, NAME, SHORT, TEXT
from ..tracepage import TraceError
from . import clean, data_visibility, guidance


def excerpt(entry, key, limit):
    if entry.get(key) is None:
        return None
    value = clean(entry[key], limit)
    if key in (entry.get("cut") or []) or value.endswith("…"):
        return value + " [truncated]"
    return value


def event(step, log):
    requests = []
    if log is not None:
        for seq in step["requests"]:
            entry = log[seq]
            # Request URLs, headers and bodies never cross this boundary, even for a sent request.
            requests.append(dict(seq=seq, sent=entry["sent"], method=entry["method"],
                                 status=entry["status"] if entry["sent"] else None,
                                 outcome=clean(entry["outcome"])))
    call = dict(turn=step["turn"], number=step["call"], state=step["state"],
                note=excerpt(step, "note", SHORT), requests=requests)
    if step["state"] == "ran":
        if log is None:
            call["note"] = None  # the fetch tool's note itself contains transport status
        withheld = not requests or any(not r["sent"] for r in requests)
        call.update(name=excerpt(step, "name", NAME), shown=step["shown"], error=step["error"],
                    arguments="[masked · dispatch unverified]" if withheld else excerpt(step, "arguments", ARGUMENTS),
                    data=excerpt(step, "data", TEXT))
    return call


def attach(view, trace):
    view.update(trace=True, cut=trace["cut"], log=trace["requests"] is not None)
    view["tracking"] = trace.get("tracking")
    if trace.get("data_tracking"):
        view["dataVisibility"] = True
    for index, trial in enumerate(trace["trials"]):
        row = view["rows"][index]
        asked, end = trial["asked"], trial["end"]
        question = view["questions"][row["question"]]
        if "sentence" not in question:
            question["sentence"] = excerpt(asked, "sentence", TEXT)
            question["fields"] = [[excerpt(field, "label", NAME), excerpt(field, "value", SHORT)]
                                  for field in asked["fields"]]
        calls, turns = [], 0
        partial = trial["cut"] or end is None
        if end and any(end[k] != trial["result"][k] for k in ("declined", "judged")):
            raise TraceError("the recording disagrees with the trial verdict")
        for step in trial["steps"]:
            if calls and calls[-1]["state"] == "stopped":
                raise TraceError("a stopped trial cannot continue")
            if step["kind"] == "reply":
                turns += 1
                if step["turn"] != turns:
                    raise TraceError("reply numbers in the trace are out of order")
            else:
                if step["call"] != len(calls) + 1:
                    raise TraceError("call numbers in the trace are out of order")
                calls.append(event(step, trace["requests"]))
        # A limit can stop the next call before it is charged to the trial (solver.solve).
        stopped = bool(calls and calls[-1]["state"] == "stopped")
        if stopped and row["outcome"] not in ("limit", "refused"):
            raise TraceError("a stopped trial cannot have this outcome")
        uncharged = stopped and row["outcome"] == "limit" and row["reason"] in ("time", "tool-calls")
        allowed = row["tool_calls"]
        if (turns > row["turns"] or len(calls) > allowed + int(uncharged)
                or (not partial and (turns != row["turns"] or len(calls) < allowed))):
            raise TraceError("the recording disagrees with the trial counts")
        if any(c["state"] == "ran" and not c["shown"] and c["turn"] < turns for c in calls):
            raise TraceError("the recording contradicts delivery to a later turn")
        row["replay"] = dict(calls=calls, cut=partial,
                             answer=excerpt(end, "answer", SHORT) if end else None)
        if asked.get("guidance") or asked.get("guidance_data"):
            row["replay"]["guidance"] = True
        row["recordedTurns"] = turns
        row["stages"] = guidance.explain(row, trial, view, trace["requests"])
        data_visibility.attach(row, trial, view, trace.get("data_tracking"))

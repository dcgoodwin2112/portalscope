"""Closed diagnostics for payment trials. Never retain response text or tool arguments."""
from collections import Counter

from ..aggregates import require
from ..tasks import providers

FAILURES = {
    "envelope": "Unreadable or ambiguous response",
    "structure": "Invalid choice, message or call structure",
    "validation": "Reply failed provider validation",
    "content": "Invalid reply content type or length",
    "call-limit": "Too many calls in one response",
    "call-id": "Invalid call identifier",
    "empty-name": "Empty tool name",
    "call-name": "Invalid tool name",
    "argument-values": "Unsupported argument depth or number",
    "unsupported-stop": "Unrecognized finish reason",
    "missing-calls": "Tool finish without calls or text",
    "missing-calls-text": "Tool finish with text but no calls",
    "retry-call": "Call during tool-free retry",
}
DETAILED = {"content","call-limit","call-id","empty-name","call-name","argument-values"}
REFUSALS = {
    "arguments": "Arguments were not a usable JSON object",
    "schema": "Read arguments did not match the schema",
    "tool": "Unknown tool",
    "link": "Link was not available",
}
PHASES = {
    "initial": "Before any follow-up",
    "recovered": "After tool-name reminder",
    "continued": "After neutral continuation",
    "format": "During format retry",
}
LABELS = FAILURES | REFUSALS | PHASES


def validation(text,calls,stop):
    """Explain a rejected response using the same bounds as the provider.

    No authentication or content detail is exposed for other rejections.
    """
    if not isinstance(text,str) or (stop!="length" and len(text)>providers.MAX_TEXT):
        return "content"
    if len(calls)>providers.MAX_CALLS:
        return "call-limit"
    for call in calls:
        if not isinstance(call.id,str) or not providers._ID.match(call.id):
            return "call-id"
        if call.name=="":
            return "empty-name"
        if not isinstance(call.name,str) or not providers._NAME.match(call.name):
            return "call-name"
    if any(not providers._strings(call.arguments,[]) for call in calls):
        return "argument-values"
    return "validation"


def refusal(call):
    if call.name!="read":
        return "tool"
    if not isinstance(call.arguments,dict):
        return "arguments"
    if call.arguments.keys()!={"url"} or type(call.arguments["url"]) is not str:
        return "schema"
    return "link"


def phase(row):
    if row["sent"]:
        return "format"
    if (row.get("recovery") and row["recovery"]["sent"] and
            not (row["stop"] and row["stop"]["sent"] and row["stop"]["turn"]>row["recovery"]["turn"])):
        return "recovered"
    return "continued" if row["stop"] and row["stop"]["sent"] else "initial"


def validate(row):
    reasons = row["refusals"]
    require(type(reasons) is list and len(reasons)==sum(s["action"]=="refused" for s in row["steps"]))
    require(all(type(code) is str and code in REFUSALS for code in reasons))
    code = row["fault"]
    reason = row["final"]["reason"]
    if reason in ("model-identity","overloaded","malformed"):
        # The rejected response is a written request with no dispatched calls.
        require(row["requests"]>0 and all(s["turn"]<row["requests"] for s in row["steps"]))
    if reason!="malformed":
        require(code is None)
        return
    require(type(code) is str and code in FAILURES)
    require(code!="retry-call" or row["sent"])


def summary(rows):
    failed = [r for r in rows if r["fault"]]
    refused = [r for r in rows if r["refusals"]]
    counts = Counter(c for r in refused for c in r["refusals"])
    return dict(malformed=len(failed),failures=dict(Counter(r["fault"] for r in failed)),
                phases=dict(Counter(phase(r) for r in failed)),
                refusedCalls=sum(counts.values()),refusals=dict(counts),refusedTrials=len(refused),
                correctAfterRefusal=sum(r["final"]["correct"] for r in refused))


def describe(d):
    details = [f'{count} {LABELS[key]}' for group in ("failures","phases","refusals")
               for key,count in sorted(d[group].items())]
    return " · ".join([f'{d["malformed"]} malformed replies',
                       f'{d["refusedCalls"]} refused calls in {d["refusedTrials"]} trials',
                       f'{d["correctAfterRefusal"]} correct despite a refusal',*details])


def appendix(trials,labels,models):
    affected = [r for r in trials if r["fault"] or r["refusals"] or r.get("recovery")]
    if not affected:
        return []
    lines = ["## Trials with malformed replies or refused calls"]
    for r in affected:
        parts = [models[r["model"]],r["site"].upper(),r["ledger"].title(),f'round {r["round"]}',labels[r["condition"]]]
        refused = (s for s in r["steps"] if s["action"]=="refused")
        events = []
        for step,code in zip(refused,r["refusals"],strict=True):
            turn = step["turn"]
            events.append((turn,f"Turn {turn} refused · {REFUSALS[code]}"))
        if rec := r.get("recovery"):
            events.append((rec["turn"],f'Request {rec["turn"]} · Invalid tool name · Reminder '+("sent" if rec["sent"] else "blocked")))
        if "charges" in r and (stop := r["stop"]):
            events.append((stop["turn"],f'Request {stop["turn"]} · Early answer · Continuation '+("sent" if stop["sent"] else "blocked" if stop["attempted"] else "unavailable")))
        parts.extend(label for _,label in sorted(events,key=lambda item:item[0]))
        if r["fault"]:
            parts.extend([f'Request {r["requests"]}',PHASES[phase(r)],FAILURES[r["fault"]]])
        result = r["final"]
        parts.append("Incomplete · "+result["reason"] if result["incomplete"] else
                     "Correct JSON" if result["correct"] else "Unsuccessful answer")
        lines.append("- "+" · ".join(parts))
    return lines

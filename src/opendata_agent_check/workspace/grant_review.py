"""Publisher diagnostics for the frozen Discovery question, shared by every client."""
from collections import Counter

from ..discovery import written_evidence as written

NEXT = {
    "incomplete": "No settled trial. Check the worker and repeat the missing cell before comparing.",
    "not_recorded": "This history predates write tracking. Keep the existing grade separate.",
    "different_contract": "Benchmark settings changed. Inspect the original run with its original version.",
    "unavailable": "The evidence check failed. Inspect the recording before drawing a conclusion.",
    "uncertain": "A data block lacks a confirmed write. Treat coverage as a lower bound.",
    "stopped": "No final submission. Check the recorded stop and trial limits first.",
    "withheld": "A result stayed outside the grading path. Check the final batch and budget.",
    "no_data": "No page or summary entered a confirmed write. Inspect search and table access.",
    "empty": "An empty page was recorded and rows remain missing. Check the offsets and filters against the requested scope.",
    "overlap": "Some rows occurred twice or more and others remain missing. Check the next offset and stable ordering.",
    "partial": "Some required rows were missing. Check pagination and scope before changing metadata.",
    "counts": "Evidence was sufficient. Check award counts, duplicate IDs and missing values.",
    "example": "Check the cited award IDs or the assertion that no amount repeats.",
    "calculation": "Check the distinct award ID calculation and the predicted result.",
    "recovered": "The correction passed. Retain the first attempt and account for the extra work.",
    "supported": "The first submission passed. Retain this control when testing a change.",
    "indeterminate": "The write observation and grade disagree. Investigate the recording.",
}


def outcome(row, data):
    if data["state"] != "measured":
        return data["state"]
    if data["sufficient"] != row["evidence"] or data["covered"] != row["covered"]:
        return "indeterminate"
    if not row["finished"]:
        return "withheld" if data["outsidePath"] else "stopped"
    if not data["sufficient"]:
        if not data["steps"]:
            return "no_data"
        if data["empty"]:
            return "empty"
        return "overlap" if data["repeated"] else "partial"
    for field in ("counts", "example", "calculation"):
        if not row[field]:
            return field
    if not row["passed"]:
        return "indeterminate"
    return "recovered" if row["retry"] else "supported"


def trial(row, label, partial=False):
    try:
        data = dict(state="incomplete") if partial else written.measure(row)
        code = outcome(row, data)
    except Exception:
        data, code = dict(state="unavailable"), "unavailable"
    lines, submissions = [], []
    if "steps" in data:
        for step in data["steps"]:
            text = (f'Request {step["request"]} · {step["added"]} new · {step["repeated"]} repeated · '
                    f'{step["outside"]} outside scope · {step["covered"]}/{data["needed"]} rows')
            if step["empty"]:
                text += f' · {step["empty"]} empty page(s)'
            if step["summary"]:
                text += " · Verified summary"
            if step["unconfirmed"]:
                text += f' · {step["unconfirmed"]} unconfirmed'
            step["label"] = text
            lines.append(text)
        if data["outsidePath"]:
            lines.append(f'Data results outside the grading path · {data["outsidePath"]}.')
        for i, answer in enumerate(row["evidenceTrace"]["answers"]):
            steps = [s for s in data["steps"] if s["request"] <= answer["request"]]
            covered = steps[-1]["covered"] if steps else 0
            summary = any(s["summary"] for s in steps)
            sufficient = summary or covered == data["needed"]
            name = "Correction" if i else "First submission"
            passed = row["passed"] if i else row["first"]
            gaps = [k for k in written.CHECKS[:-1] if not answer[k]]
            text = (f'{name} · Request {answer["request"]} · {covered}/{data["needed"]} rows'
                    + (" plus summary" if summary else "") + (" · Passed" if passed else " · Did not pass"))
            if gaps:
                text += " · Check " + ", ".join(gaps)
            if not answer["format"]:
                text += " · Format unmet"
            submissions.append(dict(**answer, covered=covered, summary=summary, sufficient=sufficient,
                                    passed=passed, label=text))
            lines.append(text)
    if not partial and not row["finished"]:
        lines.append("Trial stopped · " + row["reason"])
    return dict(label=label, stop=row["reason"] if not partial and not row["finished"] else None, diagnosis=code, next=NEXT[code], coverage=data, submissions=submissions, lines=lines)


def review(record, search):
    view = record.get("view") or {}
    rows = view.get("rows", []) + view.get("incomplete", [])
    trials = [trial(r, t["label"], t["partial"]) for r,t in zip(rows, search["trials"], strict=True)]
    measured = [t["coverage"] for t in trials if t["coverage"]["state"] == "measured"]
    counts = dict(scheduled=search["counts"]["scheduled"], measured=len(measured),
                  diagnoses=dict(Counter(t["diagnosis"] for t in trials)),
                  fullRows=sum(c["remaining"] == 0 for c in measured) if measured else None,
                  summary=sum(c["summary"] for c in measured) if measured else None,
                  repeated=sum(c["repeated"] for c in measured) if measured else None)
    note = (f'Written coverage measured in {len(measured)} of {counts["scheduled"]} scheduled trials. '
            'A summary can support an answer without writing every row. Client writes cannot prove model use.')
    if scripted(record):
        note = "Scripted rehearsal · No live model or portal. Tokens and timing are synthetic. " + note
    from .grant_comparison import comparisons
    result = dict(counts=counts, note=note, trials=trials, scripted=scripted(record))
    result["contrasts"] = comparisons(record, result)
    return result


def headline(groups):
    """Keep the most consequential finding above unadjusted score tables."""
    if not groups:
        return None
    priority = ("loss", "hold", "gain", "cost", "retain")
    g = min(groups, key=lambda item: (priority.index(item["decision"]), -item["lost"]))
    affected = sum(item["decision"] == "loss" for item in groups)
    risk = next((p for p in g["pairs"] if p.get("change") == -1 or
                 (p.get("priorPass") and p.get("laterPass") is False)), None)
    if risk is None and g["decision"] == "hold":
        risk = next((p for p in g["pairs"] if "excluded" in p), None)
    label = f'{g["title"]} · {g["measured"]}/{g["scheduled"]} measured · {g["excluded"]} excluded. {g["next"]}'
    if risk:
        label += " " + risk["label"]
    if affected > 1:
        label += f" Losses in {affected} comparisons."
    if g["scripted"]:
        label = "Scripted rehearsal · " + label
    return dict(scripted=g["scripted"], lossGroups=affected, decision=g["decision"], label=label, groups=len(groups), measured=g["measured"],
                scheduled=g["scheduled"], excluded=g["excluded"], site=g["site"], left=g["left"], right=g["right"])


def scripted(record):
    return "offline-grant-rehearsal" in record["settings"]["models"]


def lines(review):
    out = ["## Written evidence"]
    for key, heading in (("baseline", "Matched evidence with baseline"), ("contrasts", "Access methods in this run")):
        if review.get(key):
            out.extend(["## " + heading, "Descriptive fixture results. Bounds include excluded pairs. Check losses before interpreting totals."])
            for group in review[key]:
                out.extend([group["title"], group["next"], group["note"]])
                out.extend("- " + pair["label"] for pair in group["pairs"])
    out.append("## Trial evidence")
    for t in review["trials"]:
        out.extend([t["label"], t["next"]])
        out.extend("- " + text for text in t["lines"])
    return out

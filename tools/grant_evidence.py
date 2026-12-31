"""A separate acceptance decision for the pinned grouped grant question.

The event reader has already checked the local origin, table, operation,
field, request link, response and exact counts against the reference. A
response is evidence only when that same call reached a later model turn.
"""

from urllib.parse import urlsplit

from opendata_agent_check.tasks import quality, shown

VERSION = "portalscope/grouped-evidence/1"


def request_shape(platform, url):
    """Only the two known request templates survive masking. No paging or filters."""
    parsed = urlsplit(url)
    if parsed.fragment:
        return False
    if platform == "ckan":
        return parsed.query == "sql=REDACTED"
    return platform == "dkan" and parsed.query in ("REDACTED&" * 5 + "limit=" + n for n in ("5", "10"))


def receipt(item, turn):
    """Return a fixed status and the particular supporting call, if any."""
    if item["path"] != "complete":
        return "incomplete-record", None
    if not item["events"]:
        return "no-call", None
    grouped = [e for e in item["events"] if e["operation"] == "grouped_counts"]
    if not grouped:
        return "source-unverified", None
    bound = [e for e in grouped if e.get("bound") and e["result"] == "returned"]
    exact = [e for e in bound if e["exact"] is True]
    for e in exact:
        if e["dispatch"] == "confirmed" and e["turn"] < turn:
            return "confirmed", e
    if exact:
        return "delivery-unconfirmed", None
    if any(e["exact"] is False for e in bound):
        return "source-mismatch", None
    return "result-unverified", None


def decide(item, final_turn, *, consistent=True):
    """Adjudicate a complete submission independently of the recorded grade.

    Exactness of both the result and the submitted counts is relative to
    the same pinned map. A format pass or correct guess alone cannot pass.
    """
    diagnostic = item["quality"]
    valid, facts = diagnostic["format"], diagnostic["facts"]
    status, call = receipt(item, final_turn or 0)
    if not consistent or not final_turn or valid is None:
        reason = "submission-unknown"
    elif not valid:
        reason = "invalid-format"
    elif status != "confirmed":
        reason = status
    elif facts is None:
        reason = "counts-unknown"
    elif not facts:
        reason = "counts-disagree"
    else:
        reason = "verified"
    turns = {e["turn"] for e in item["events"] if e["operation"] == "grouped_counts"}
    return dict(version=VERSION, format_only=valid, accepted=reason == "verified", reason=reason,
                evidence=status, call=call["call"] if call else None, received_turn=call["turn"] + 1 if call else None,
                retry_turns=max(0, len(turns) - 1) if item["path"] == "complete" else None)


def assess(item, trial, expected, diagnostic):
    """A cleaned trace, missing answer or inconsistent capture cannot add support."""
    final = trial["steps"][-1] if trial and trial["steps"] else None
    complete = (final and final["kind"] == "reply" and final["stop"] == "end" and not final["calls"]
                and not final.get("cut") and not trial["cut"] and trial["end"] and not trial["end"].get("cut"))
    protocol = item["quality"]["protocol"]
    consistent = False
    if complete and protocol in (shown.LINE, shown.KEYED):
        submitted = quality.grouped_check(final["text"], expected, protocol)
        consistent = all(submitted[k] == diagnostic[k] == item["quality"][k] for k in ("protocol", "facts", "format"))
    return decide(item, final["turn"] if complete else None, consistent=consistent)


def totals(rows):
    if len({r["quality"]["protocol"] for r in rows}) != 1:
        raise ValueError("answer protocols cannot be pooled")
    decisions = [r["decision"] for r in rows]
    return dict(scheduled=len(rows), format_only=sum(d["format_only"] is True for d in decisions),
                accepted=sum(d["accepted"] for d in decisions),
                confirmed=sum(d["evidence"] == "confirmed" for d in decisions),
                wrong_accepted=sum(r["decision"]["accepted"] and r["quality"]["facts"] is False for r in rows),
                correct_held=sum(not r["decision"]["accepted"] and r["quality"]["facts"] is True for r in rows),
                unknown_facts=sum(r["quality"]["facts"] is None for r in rows),
                unknown_evidence=sum(d["evidence"] in ("incomplete-record", "source-unverified", "result-unverified",
                                                       "delivery-unconfirmed") for d in decisions),
                retry_turns=sum(d["retry_turns"] or 0 for d in decisions),
                unknown_retries=sum(d["retry_turns"] is None for d in decisions))


def detail(d):
    verdict = "accept" if d["accepted"] else "hold for review"
    return (f"Evidence replay · {verdict} · {d['reason']} · receipt {d['evidence']} · "
            f"call {d['call'] or '—'} · received turn {d['received_turn'] or '—'}")


def summary(d):
    n = d["scheduled"]
    return (f"Format alone {d['format_only']}/{n} · with evidence {d['accepted']}/{n} · "
            f"{d['confirmed']} confirmed · {d['wrong_accepted']} wrong accepted · {d['correct_held']} correct held · "
            f"{d['unknown_facts']} facts unknown · {d['unknown_evidence']} evidence unknown · "
            f"{d['retry_turns']} repeat query turns · {d['unknown_retries']} retry counts unknown")

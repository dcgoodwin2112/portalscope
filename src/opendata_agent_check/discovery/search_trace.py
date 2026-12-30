"""Closed Discovery call ledger. Position counts issued tool calls, never HTTP retries."""
from . import search_delivery, search_followup
from ..aggregates import EvidenceError, require

VERSION = "discovery-search/1"
DENIALS = {
    "missing": "Include the required search parameter with the supplied dataset ID.",
    "outside": "The search did not use an allowed identifier. Check the supplied dataset ID and syntax.",
    "size": "Use a result limit from 1 to 100 or omit it.",
    "extra": "Remove unsupported search parameters.",
}
UNCLASSIFIED = {
    "arguments": "Check the tool name and argument object.",
    "invalid-url": "Check URL syntax, origin and duplicate query parameters.",
    "other-route": "Check the supported API paths.",
    "query-or-id": "Check parameters and identifiers on the requested route.",
    "summary-id": "Discover the table before using its summary.",
}
OTHER = ("root", "spec", "help", "table", "metadata", "summary", "page")
RESULTS = {
    "match": "The search projection recognized the target.",
    "unmatched": "The projection did not recognize the target. This does not establish an empty page.",
}
STOPS = {
    "policy": ("not_sent", "Client access rules stopped the search. Review permissions before retrying."),
    "robots": ("not_sent", "The robots check stopped the search. Check site policy."),
    "budget": ("not_sent", "The request budget was exhausted. Review the trial limits."),
    "deadline": ("not_sent", "The time limit expired before connection. Check the trial deadline."),
    "http": ("response", "A non-200 response was recorded. Check portal availability and access."),
    "no-connection": ("not_sent", "No connection was made. Check local availability."),
    "unverified": ("response", "An HTTP response was recorded but verification did not finish. Check status and schema."),
    "uncertain": ("unknown", "No conclusive dispatch evidence. Check transport before attributing a failure."),
}


def failure(entries, start):
    """The fetcher counts connections as sent. A connection alone proves no HTTP delivery."""
    if start is not None and len(entries) == start + 1:
        entry = entries[start]
        if entry.get("purpose") == "grant-source" and entry.get("method") == "GET":
            if entry.get("sent") is False and entry.get("status") is None:
                code = entry.get("outcome")
                if code in ("robots-disallowed", "robots-unread"):
                    return "robots"
                if code in ("blocked-address", "off-origin", "blocked-url", "auth-required", "refused-earlier"):
                    return "policy"
                if code in ("budget", "deadline"):
                    return code
                if code == "error":
                    return "no-connection"
            if entry.get("sent") is True and type(entry.get("status")) is int:
                if 100 <= entry["status"] <= 599:
                    return "unverified" if entry["status"] == 200 else "http"
    return "uncertain"


def seal(codes):
    return dict(version=VERSION, calls=list(codes))


def capture(codes, site, row=None, *, delivery=None):
    """Local only. A diagnostic fault must not invalidate a score or discard sibling jobs."""
    try:
        ledger = seal(codes)
        check(ledger, site, row)
        if delivery is not None and any(c in RESULTS for c in ledger["calls"]):
            try:
                detail = delivery.snapshot(ledger["calls"], RESULTS, row)
                candidate = dict(ledger, delivery=detail)
                check(candidate, site, row)
                if any(i["state"] == "written" for i in detail["items"]):
                    try:
                        detail["followup"] = delivery.history.snapshot(ledger["calls"], delivery)
                        check(candidate, site, row)
                    except Exception:
                        detail["followup"] = dict(version=search_followup.VERSION, unavailable=True)
                return candidate
            except Exception:
                # No error text or payload. Keep portal evidence and flag a current diagnostic fault.
                return dict(ledger, delivery=dict(version=search_delivery.VERSION, unavailable=True))
        return ledger
    except (KeyError, ValueError, TypeError, EvidenceError):
        return dict(version=VERSION, unavailable=True)


def check(ledger, site, row=None, *, source="events"):
    """Refuse unknown or inconsistent evidence. Incomplete trials never supply a grade."""
    require(type(ledger) is dict and ledger.get("version") == VERSION)
    if set(ledger) == {"version", "unavailable"}:
        require(ledger["unavailable"] is True)
        return
    require(set(ledger) == {"version", "calls"} or set(ledger) == {"version", "calls", "delivery"})
    calls = ledger["calls"]
    require(type(calls) is list and len(calls) <= 8)
    refused, path = [], []
    for i, code in enumerate(calls):
        require(type(code) is str)
        if code in DENIALS:
            refused.append("query-or-id")
        elif code in UNCLASSIFIED:
            refused.append(code)
        elif code in STOPS:
            require(row is None and i == len(calls)-1)
        elif code in RESULTS:
            path.append("table" if site == "ckan" and code == "match" else "search")
        else:
            require(code in OTHER and (code != "help" or site == "ckan")
                    and (code not in ("spec", "metadata") or site == "dkan"))
            path.append(code)
    if "delivery" in ledger:
        search_delivery.check(ledger["delivery"], calls, RESULTS, row,
                              len(row[source]) if row is not None else 0, DENIALS.keys() | UNCLASSIFIED.keys())
        if "followup" in ledger["delivery"]:
            search_followup.check(ledger["delivery"], calls, site, row)
    if row is None:
        require(bool(calls))
        return
    require(len(calls) == row["tool_calls"] and refused == row["refusals"])
    require(row["gets"] == len(path) - path.count("summary"))
    shown = [e["kind"] for e in row[source]]
    require(shown == path[:len(shown)] and (not row["finished"] or shown == path))


def describe(ledger, *, reason=None):
    if ledger is None:
        return dict(recorded=False, attempts=[], unclassified=[], note="Search detail was not recorded. The cause is unknown.")
    if ledger.get("unavailable"):
        return dict(recorded=False, attempts=[], unclassified=[], note="Internal search detail check failed. No cause assigned.")
    attempts, other = [], []
    delivery = ledger.get("delivery", {})
    items = {i["call"]: i for i in delivery.get("items", [])}
    for i, code in enumerate(ledger["calls"], 1):
        if code in DENIALS:
            stage, dispatch, why = "validation", "not_sent", DENIALS[code]
        elif code in STOPS:
            dispatch, why = STOPS[code]
            stage = "response" if dispatch == "response" else "transport"
        elif code in RESULTS:
            stage, dispatch, why = "projection", "response", RESULTS[code]
        else:
            if code in UNCLASSIFIED:
                other.append(dict(call=i, reason=code, explanation=UNCLASSIFIED[code]))
            continue
        attempts.append(dict(call=i, stage=stage, dispatch=dispatch, reason=code, explanation=why))
        if code in RESULTS:
            attempts[-1]["delivery"] = search_delivery.explain(items.get(i), delivery.get("unavailable"), reason)
    note = ("Only recognized identifier searches are counted." if attempts else
            "No recognized search among recorded calls. Other refusals do not establish search intent.")
    return dict(recorded=True, attempts=attempts, unclassified=other, note=note)

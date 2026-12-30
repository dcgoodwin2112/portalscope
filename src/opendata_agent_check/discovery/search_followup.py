"""The immediate reply to a write, never an inference about which evidence was used."""
from ..aggregates import require
from ..tasks.model import CATEGORIES, MAX_CALLS

VERSION = "search-followup/1"
ACTIONS = {
    "table": "Requested the table identifier",
    "rows": "Requested rows by table ID",
    "dataset_rows": "Requested rows by dataset ID and index",
    "summary": "Requested the verified summary",
    "search": "Attempted another search",
    "refused": "Tool call refused locally",
    "metadata": "Requested dataset metadata",
    "root": "Checked the API version",
    "help": "Requested API help",
    "spec": "Requested the API description",
}
REPLIES = {
    "submission": "Submitted a reply without tool calls. Its content is unclassified.",
    "empty": "Returned an empty reply without tool calls.",
    "truncated": "The reply was cut short. No proposed tools were processed.",
    "no_reply": "No usable reply was recorded. Check the model request outcome.",
    "unknown": "The worker stopped without a confirmed reply.",
    "not_recorded": "Follow-up tracking was not recorded.",
    "unavailable": "Follow-up tracking failed its internal check.",
}


class History:
    """Bounded reply boundaries. No text, identifiers, arguments or generated URLs."""

    def __init__(self):
        self.replies = []
        self.dataset_pages = []

    def observe(self, reply, issued):
        if reply.stop == "length":
            kind = "truncated"
        elif reply.calls:
            kind = "tools"
        else:
            kind = "submission" if reply.text else "empty"
        self.replies.append(dict(start=issued, kind=kind, proposed=len(reply.calls)))

    def snapshot(self, calls, delivery):
        require(not delivery.followup_failed)
        return dict(version=VERSION, replies=list(self.replies), datasetPages=list(self.dataset_pages),
                    tableWrites=[i for i, code in enumerate(calls, 1)
                                 if code == "table" and i in delivery.written])


def positions(values, calls, code):
    require(type(values) is list and len(values) <= len(calls))
    previous = 0
    for i in values:
        require(type(i) is int and previous < i <= len(calls) and calls[i-1] == code)
        previous = i


def check(detail, calls, site, row):
    info = detail["followup"]
    require(type(info) is dict and info.get("version") == VERSION)
    written = [i for i in detail["items"] if i["state"] == "written"]
    require(written and all(2 <= i["request"] <= detail["writes"] for i in written))
    if set(info) == {"version", "unavailable"}:
        require(info["unavailable"] is True)
        return
    require(set(info) == {"version", "replies", "datasetPages", "tableWrites"})
    positions(info["datasetPages"], calls, "page")
    require(site == "dkan" or not info["datasetPages"])
    positions(info["tableWrites"], calls, "table")
    writes, replies = detail["writes"], info["replies"]
    require(type(replies) is list and 1 <= writes-1 <= len(replies) <= writes)
    owners = []
    submissions = 0
    for turn, reply in enumerate(replies, 1):
        require(type(reply) is dict and set(reply) == {"start", "kind", "proposed"})
        start, kind, n = reply["start"], reply["kind"], reply["proposed"]
        require(type(start) is int and start == len(owners))
        require(type(n) is int and 0 <= n <= MAX_CALLS)
        require(kind in ("tools", "submission", "empty", "truncated"))
        if kind == "tools":
            require(n > 0)
        elif kind == "truncated":
            require(turn == writes and (row is None or row["reason"] == "output-tokens"))
        else:
            require(n == 0)
            submissions += 1
            require(submissions <= (2 if turn == writes else 1))
        if turn < writes:
            # Only the final reply can be interrupted in the middle of a batch.
            require(start + n <= len(calls))
            owners.extend([turn] * n)
        else:
            count = len(calls) - start
            require(0 <= count <= (n if kind == "tools" else 0))
            if row is not None and count < n and kind == "tools":
                require(row["reason"] in ("tool-calls", "turns", "time", "data"))
            owners.extend([turn] * count)
    require(len(owners) == len(calls))
    for item in detail["items"]:
        if "turn" in item:
            require(owners[item["call"]-1] == item["turn"])
    require(all(owners[i-1] < writes for i in info["tableWrites"]))
    if row is not None:
        require("reason" in row and row.get("turns", len(replies)) == len(replies))
        if len(replies) < writes:
            require(row["reason"] in CATEGORIES + ("time", "model-requests"))
        require((row["reason"] == "output-tokens") == (replies[-1]["kind"] == "truncated"))
        submitted = len(replies) == writes and replies[-1]["kind"] in ("submission", "empty")
        if row["finished"]:
            require(submitted)
        if submitted and not row["finished"]:
            require(submissions == 1 and row["reason"] in CATEGORIES + ("time", "tokens", "model-requests"))
        if "answers" in row:
            require(len(row["answers"]) == submissions)


def action(code, number, dataset_pages, searches):
    if code in searches:
        return "search"
    if code == "page":
        return "dataset_rows" if number in dataset_pages else "rows"
    return code if code in ACTIONS else "refused"


def describe(ledger, site, partial, searches):
    delivery = (ledger or {}).get("delivery", {})
    info = delivery.get("followup")
    calls = (ledger or {}).get("calls", [])
    groups = {}
    for item in delivery.get("items", []):
        if item["state"] == "written":
            groups.setdefault(item["request"], []).append(item["call"])
    observations = []
    for request, numbers in groups.items():
        matches = [i for i in numbers if calls[i-1] == "match"]
        label = f'Request {request} · Search ' + ("call " if len(numbers) == 1 else "calls ") + ", ".join(map(str, numbers))
        item = dict(request=request, searches=numbers, matches=matches, label=label, actions=[])
        observations.append(item)
        if not info or info.get("unavailable"):
            kind = "unavailable" if info else "not_recorded"
            item.update(reply=kind, explanation=REPLIES[kind])
            continue
        replies = info["replies"]
        source = replies[request-2]
        current = replies[request-1] if request <= len(replies) else None
        start = current["start"] if current else len(calls)
        end = replies[request]["start"] if request < len(replies) else len(calls)
        pages = info["datasetPages"]
        prior, alongside, earlier_access, siblings = [], [], [], []
        for number in range(1, start+1):
            code = calls[number-1]
            earlier = number <= source["start"]
            if number in info["tableWrites"] or (site == "ckan" and code == "match"
                                                  and any(number in group for group in groups.values())):
                (prior if earlier else alongside).append(number)
            if code in ("page", "summary"):
                (earlier_access if earlier else siblings).append(number)
        context = []
        if matches:
            context.append("The CKAN match included the table ID." if site == "ckan" else
                           "The DKAN match repeated the supplied dataset ID.")
        else:
            context.append("No target was recognized in these results.")
        if prior:
            context.append("An earlier request already carried the table ID.")
        if any(i not in numbers for i in alongside):
            context.append("A separate table lookup shared this write.")
        if any(code == "table" and i not in info["tableWrites"]
               for i, code in enumerate(calls[:start], 1)):
            context.append("A table lookup has no confirmed write.")
        if earlier_access:
            context.append("A row or summary request preceded the search batch.")
        if siblings:
            context.append("A row or summary request was proposed alongside the search.")
        if len(numbers) > 1:
            context.append("These results shared one write and count once.")
        kind = current["kind"] if current else ("unknown" if partial else "no_reply")
        item.update(reply=kind, priorTableWrites=prior, sameBatchTableWrites=alongside,
                    priorAccess=earlier_access, sameBatchAccess=siblings, context=" ".join(context))
        if current:
            item["proposed"] = current["proposed"]
        if kind != "tools":
            item["explanation"] = REPLIES[kind]
            continue
        for i in range(start+1, end+1):
            choice = action(calls[i-1], i, pages, searches)
            item["actions"].append(dict(call=i, kind=choice, label=f"Call {i} · {ACTIONS[choice]}"))
        item["explanation"] = (f'Tool calls proposed · {current["proposed"]}. Recorded · {end-start}.')
        if end-start < current["proposed"]:
            item["explanation"] += " Check the trial stop before inferring execution."
    return observations


def summary(trials):
    counts, lines = {}, []
    for site in ("ckan", "dkan"):
        groups = [g for t in trials if t["site"] == site for g in t["followups"]]
        if not groups:
            continue
        tracked = [g for g in groups if g["reply"] not in ("not_recorded", "unavailable")]
        first = {}
        for group in tracked:
            key = group["actions"][0]["kind"] if group["actions"] else group["reply"]
            if key == "tools":
                key = "unrecorded_calls"
            first[key] = first.get(key, 0) + 1
        counts[site] = dict(requests=len(groups), tracked=len(tracked), first=first or None,
                            notRecorded=sum(g["reply"] == "not_recorded" for g in groups),
                            unavailable=sum(g["reply"] == "unavailable" for g in groups))
        lines.append(f'{site.upper()} · Follow-up tracking for {len(tracked)} of {len(groups)} model requests carrying new search results.')
        counts[site]["context"] = None
        if first:
            context = dict(
                priorTableId=sum(bool(g["priorTableWrites"]) for g in tracked),
                sameBatchAccess=sum(bool(g["sameBatchAccess"]) for g in tracked),
                sharedResults=sum(len(g["searches"]) > 1 for g in tracked),
                multipleCalls=sum(g.get("proposed", 0) > 1 for g in tracked if g["reply"] == "tools"),
                rowRequests=sum(any(a["kind"] in ("rows", "dataset_rows") for a in g["actions"]) for g in tracked),
            )
            counts[site]["context"] = context
            names = dict(ACTIONS, submission="Reply without tools", empty="Empty reply", truncated="Cut short",
                         no_reply="No usable reply", unknown="Reply unknown", unrecorded_calls="No recorded tool call")
            lines.append("First action or outcome · " + ", ".join(f"{names[k]} {v}" for k, v in first.items()) + ".")
            if context["priorTableId"]:
                lines.append(f'Earlier table ID write · {context["priorTableId"]}.')
            if context["multipleCalls"]:
                lines.append(f'Multi-call replies · {context["multipleCalls"]}. Check all actions in trial details.')
    if lines:
        lines.append("One immediate reply per request. Later actions cannot prove search use.")
    return counts or None, " ".join(lines)

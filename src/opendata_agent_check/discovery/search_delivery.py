"""Write evidence for the known-ID Discovery runner (one post per turn, retries disabled)."""
import json

from ..aggregates import require, unique
from ..tasks import shown
from .search_followup import History

VERSION = "search-delivery/1"
LOCAL_STOPS = {
    "tool-calls": "tool-call limit", "data": "data limit", "turns": "turn limit",
    "time": "deadline", "tokens": "token budget", "model-requests": "request limit",
}
LIMIT = "A client write cannot confirm provider receipt or model use."


class Delivery:
    """One worker's bounded, non-textual evidence, also available after interruption."""

    def __init__(self):
        self.writes = 0
        self.turns = {}
        self.attempted = set()
        self.written = {}
        self.history = History()
        self.followup_failed = False

    def snapshot(self, calls, results, row):
        items = []
        for call, code in enumerate(calls, 1):
            if code not in results:
                continue
            item = dict(call=call, state="unknown")
            if call in self.turns:
                item["turn"] = self.turns[call]
                if call in self.written:
                    item.update(state="written", request=self.written[call])
                elif (call not in self.attempted and row and not row["finished"]
                      and row["reason"] in LOCAL_STOPS
                      and item["turn"] == self.writes == row["requests"]):
                    item["state"] = "not_written"
            items.append(item)
        return dict(version=VERSION, writes=self.writes, items=items)


class Channel:
    """Observe the actual serialized bytes. Keep expected blocks only until the next post."""

    def __init__(self, inner, delivery):
        self.inner = inner
        self.delivery = delivery
        self.pending = {}

    def holds_key(self, text):
        return self.inner.holds_key(text)

    def expect(self, turn, number, call, result, redactor):
        try:
            content, count = shown.result(call.name, result.note, result.data, redactor)
            if count == len(result.data) and turn == self.delivery.writes:
                self.pending[number] = content
                self.delivery.turns[number] = turn
        except Exception:
            pass  # Missing observation stays unknown. The solver renders its own result.

    def post(self, body, until=None):
        pending, self.pending = self.pending, {}
        d = self.delivery
        d.attempted.update(pending)
        hop = self.inner.post(body, until)
        if hop.sent is True:
            d.writes += 1
            if pending:
                try:
                    messages = json.loads(body, object_pairs_hook=unique)["messages"]
                    require(type(messages) is list)
                    for number, content in pending.items():
                        key = f"c{number}"
                        blocks = [m for m in messages if m.get("tool_call_id") == key]
                        if blocks == [dict(role="tool", tool_call_id=key, content=content)]:
                            d.written[number] = d.writes
                except Exception:
                    pass  # Never replace a provider result with an instrumentation error.
        return hop


def check(detail, calls, results, row, shown_count, skipped):
    require(type(detail) is dict and detail.get("version") == VERSION)
    require(any(c in results for c in calls))
    if set(detail) == {"version", "unavailable"}:
        require(detail["unavailable"] is True)
        return
    require(set(detail) - {"followup"} == {"version", "writes", "items"})
    writes, items = detail["writes"], detail["items"]
    require(type(writes) is int and 0 <= writes <= 12 and type(items) is list)
    if row is not None:
        require(writes == row["requests"])
    expected = [i for i, code in enumerate(calls, 1) if code in results]
    require(len(items) == len(expected))
    last = 0
    for number, item in zip(expected, items):
        require(type(item) is dict and type(item.get("call")) is int and item["call"] == number)
        state = item.get("state")
        if set(item) == {"call", "state"}:
            require(state == "unknown")
            continue
        require(set(item) == ({"call", "state", "turn", "request"} if state == "written"
                              else {"call", "state", "turn"}))
        turn = item["turn"]
        require(type(turn) is int and 1 <= turn <= writes and turn >= last)
        # At most one correction before any issued call.
        require(turn <= number + 1)
        last = turn
        if row is not None:
            visible = sum(c not in skipped for c in calls[:number]) <= shown_count
            require(visible == (turn < writes))
            require(turn <= row.get("turns", writes))
        if state == "written":
            require(type(item["request"]) is int and item["request"] == turn + 1 <= writes)
        elif state == "not_written":
            require(row is not None and not row["finished"] and row["reason"] in LOCAL_STOPS and turn == writes)
        else:
            require(state == "unknown")


def explain(item, unavailable, reason):
    if unavailable:
        return dict(state="unavailable", explanation="Write tracking failed its internal check. Delivery is unknown.")
    if item is None:
        return dict(state="not_recorded", explanation="Model request tracking was not recorded.")
    state = item["state"]
    if state == "written":
        text = f'Client wrote this result in model request {item["request"]}.'
    elif state == "not_written":
        limit = LOCAL_STOPS.get(reason, "trial limit")
        text = f"Stopped before the next model request. Check the {limit}."
    else:
        text = "Write unconfirmed. Check the result and request history before retrying."
    return dict(**item, explanation=text)


def summary(attempts):
    items = [a for a in attempts if "delivery" in a]
    measured = [a for a in items if a["delivery"]["state"] in ("written", "not_written", "unknown")]
    counts = dict(returned=len(items), tracked=len(measured),
                  notRecorded=sum(a["delivery"]["state"] == "not_recorded" for a in items),
                  unavailable=sum(a["delivery"]["state"] == "unavailable" for a in items),
                  matches=sum(a["reason"] == "match" for a in items))
    text = ""
    if measured:
        targets = [a for a in measured if a["reason"] == "match"]
        counts.update(written=sum(a["delivery"]["state"] == "written" for a in measured),
                      notWritten=sum(a["delivery"]["state"] == "not_written" for a in measured),
                      unknown=sum(a["delivery"]["state"] == "unknown" for a in measured),
                      matchesTracked=len(targets),
                      matchesWritten=sum(a["delivery"]["state"] == "written" for a in targets) if targets else None)
        text = (f' Write tracking · {len(measured)} of {len(items)} returned search results. '
                f'Confirmed writes · {counts["written"]}. Stopped before write · {counts["notWritten"]}. '
                f'Unconfirmed · {counts["unknown"]}.')
        if targets:
            text += f' Target matches written · {counts["matchesWritten"]} of {len(targets)} tracked.'
        text += " " + LIMIT
    else:
        counts.update(dict.fromkeys(("written", "notWritten", "unknown", "matchesTracked", "matchesWritten")))
    if counts["notRecorded"]:
        text += f' Returned results without write tracking · {counts["notRecorded"]}.'
    if counts["unavailable"]:
        text += f' Results where write tracking failed its internal check · {counts["unavailable"]}.'
    return counts, text

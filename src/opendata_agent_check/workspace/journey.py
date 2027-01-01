"""Live solver observations. Raw trace text is independent and explicitly opt-in."""

import json
import re
import time
from urllib.parse import quote

from ..jsonio import Written
from ..observatory import clean
from ..tasks import coverage, mcp_visibility, mcptool, metrics, shown
from ..tasks.scripted import Scripted
from . import targets


def progress(view):
    """Cumulative counts for one recorded snapshot. None means a gap in the recording."""
    if not isinstance(view, dict) or type(view.get("journeys")) is not list:
        return None
    paths = view["journeys"]
    tasks = view.get("tasks")
    if tasks is not None and (not isinstance(tasks, dict) or type(tasks.get("trials")) is not list):
        return None
    results = len(tasks["trials"]) if tasks is not None else 0
    if results > len(paths):
        return None
    calls = returned = handoffs = replies = 0
    for i, path in enumerate(paths, 1):
        if (not isinstance(path, dict) or path.get("cut") or path.get("trial") != i
                or type(path.get("turns")) is not int or path["turns"] < 0
                or type(path.get("calls")) is not list):
            return None
        for j, call in enumerate(path["calls"], 1):
            if (not isinstance(call, dict) or call.get("trial") != i or call.get("call") != j
                    or call.get("state") not in ("returned", "error", "refused", "stopped")
                    or type(call.get("shown")) is not bool or type(call.get("turn")) is not int
                    or not 1 <= call["turn"] <= path["turns"]):
                return None
            calls += 1
            if call["state"] == "returned":
                returned += 1
                if call["shown"]:
                    handoffs += 1
                    replies += int(call["turn"] < path["turns"])
    return dict(attempts=len(paths), calls=calls, returned=returned,
                handedOff=handoffs, followedByReply=replies, results=results)


class Probe(Scripted):
    """Exercise one real fetch per trial. Only use the data delivered in the tool message."""

    signature = b"PortalScope scripted first page v1"

    def __init__(self, questions, platform, base):
        super().__init__()
        self.platform, self.base = platform, base
        self.templates = {q.ask_id: q.template for q in questions}
        self.fields = {q.ask_id: dict(q.asked().fields) for q in questions}

    def trial(self, ask_id, condition, attempt):
        self.template = self.templates[ask_id]
        self.question = self.fields[ask_id]
        self.mcp = condition == "mcp"
        if condition == "alone":
            self._left = [{"text": "NO ANSWER"}] * 3
            return
        if self.mcp:
            self._left = [{"calls": [{"name": "query_rows", "arguments": {
                "resource": self.question["table_id"], "limit": 10, "offset": 0}}]}]
            return
        key = quote(self.question["table_id"], safe="")
        path = ("/api/3/action/datastore_search?resource_id=" + key + "&limit=10&offset=0"
                if self.platform == "ckan" else "/api/1/datastore/query/" + key + "?limit=10&offset=0")
        self._left = [{"calls": [{"name": "fetch", "arguments": {"url": self.base + path}}]}]

    def complete(self, system, messages, tools, max_tokens, gate=None, until=None):
        if not self._left and messages[-1]["role"] == "tool" and not messages[-1]["error"]:
            try:
                # The last line of a fetch is its quoted, length-limited data field.
                decimal = Written if self.template in metrics.ALL else float
                body = json.loads(json.loads(messages[-1]["text"].splitlines()[-1]), parse_float=decimal)
                if self.mcp:
                    # Only the broker-generated note can supply the total, never row text.
                    note = messages[-1]["text"].splitlines()[0]
                    match = re.search(r" It gives a total of ([0-9]+)\.", note)
                    if not match:
                        raise ValueError
                    total, rows = match.group(1), body["rows"]
                elif self.platform == "ckan":
                    table = body["result"]
                    total, rows = table["total"], table["records"]
                else:
                    total, rows = body["count"], body["results"]
                value = self.answer(int(total), rows)
                if type(value) in (str, int, float) and len(str(value)) <= 200:
                    self._left = [{"answer": str(value)}]
            except (KeyError, TypeError, ValueError, OverflowError, RecursionError):
                pass  # No complete, interpretable response. Scripted declines.
        return super().complete(system, messages, tools, max_tokens, gate, until)

    def answer(self, total, rows):
        if self.template == "hand":
            return None  # No operation can be inferred from operator prose.
        q = self.question
        if "column" not in q:
            return total
        if "key_column" in q:
            hits = [r[q["column"]] for r in rows if str(r[q["key_column"]]) == q["key_value"]]
            return hits[0] if len(hits) == 1 else None
        if len(rows) == total:
            if self.template in metrics.ALL:
                names = tuple(v for k, v in q.items() if k.startswith("category "))
                return metrics.calculate(self.template, [r[q["column"]] for r in rows], names)
            return len({r[q["column"]] for r in rows if r[q["column"]] is not None})


def refused_shape(args):
    """First structural issue in a query, independent of secret or grant checks."""
    _, schema, required = mcptool.TOOLS["query_rows"]
    if not set(required) <= args.keys():
        return "missing-resource"
    if not args.keys() <= schema.keys():
        return "extra-argument"
    for key in ("resource", "limit", "offset", "columns"):
        if key in args and not mcptool._valid(key, args[key]):
            if key == "columns" and isinstance(args[key], list) and not args[key]:
                return "empty-columns"
            return "invalid-" + key
    return "other"


def query_shape(arguments):
    """Record argument categories, never field names, values or error text."""
    columns = arguments.get("columns")
    projection = ("all" if "columns" not in arguments else
                  "invalid" if not isinstance(columns, list) or not columns else
                  "single" if len(columns) == 1 else "multiple")
    limit = arguments.get("limit")
    size = ("default" if "limit" not in arguments else
            "invalid" if type(limit) is not int or not 1 <= limit <= 100 else
            "one" if limit == 1 else "many")
    return dict(projection=projection, size=size, offsetSet="offset" in arguments)


class Journey:
    """Mirror the solver's trace protocol without requiring private text capture."""

    def __init__(self, fetcher, adapter, publish, trace=None):
        self.fetcher, self.adapter, self.publish, self.trace = fetcher, adapter, publish, trace
        self.rows = []
        self.manual, self.replies = set(), {}
        self.clean_session = lambda value: value
        self.pending_page = None
        self.row_shapes = {}
        self.target = None
        self.targets = {}

    def track_table(self, number, question, source):
        try:
            whole = source._whole.get(question.inputs["resource"])
            if whole and (target := targets.identify(question, whole.rows)):
                self.targets[number] = target
        except (AttributeError, TypeError, KeyError, ValueError, ArithmeticError):
            pass  # Optional observations cannot change admission.

    def also(self, clean):
        previous = self.clean_session
        self.clean_session = lambda value: clean(previous(value))
        if self.trace:
            self.trace.also(clean)

    def asked(self, trial, number, condition, attempt, asked, guidance=None):
        self.started = time.monotonic()
        self.row = dict(trial=trial, number=number, condition=condition, attempt=attempt, calls=[],
                        guidance=guidance.kind if guidance else None, sent=False, turns=0)
        self.names = []
        self.row_resources = {}
        self.row_shapes.clear()
        self.rows.append(self.row)
        fields = dict(asked.fields)
        spec = {"table_id": fields["table_id"]}
        if "column" in fields:
            spec["column"] = fields["column"]
        self.tracker = coverage.Tracker(spec, self.adapter.platform, self.adapter.written_path, self.fetcher.origin)
        self.row["coverageHeader"] = self.tracker.header
        self.target = self.targets.get(number)
        if self.target:
            self.row["targetTracking"] = 1
        if self.trace:
            self.trace.asked(trial, number, condition, attempt, asked, guidance)
        self.publish("Starting trial " + str(trial))

    def reply(self, turn, reply):
        if self.row["number"] in self.manual and not reply.calls:
            self.replies[str(self.row["trial"])] = clean(
                self.fetcher.redactor.text(reply.text, limit=1000), 1000)
        self.row["turns"] = turn
        if self.row.get("condition") == "mcp" and self.tracker:
            for i, call in enumerate(reply.calls, start=len(self.names)+1):
                if call.name == "query_rows" and isinstance(call.arguments, dict):
                    self.row_shapes[i] = (refused_shape(call.arguments), "columns" in call.arguments)
                if (call.name in mcp_visibility.TOOLS and isinstance(call.arguments, dict)
                        and isinstance(call.arguments.get("resource"), str)):
                    self.row_resources[i] = call.arguments["resource"] == self.tracker.table
        self.names.extend(c.name if c.name == "fetch" or c.name in mcptool.TOOLS else "other" for c in reply.calls)
        if self.trace:
            self.trace.reply(turn, reply)

    def mark(self):
        return len(self.fetcher.log.entries)

    def _call(self, turn, number, state, since):
        refs = [r["seq"] for r in self.fetcher.log.entries[since:]] if since is not None else []
        entry = dict(trial=self.row["trial"], turn=turn, call=number, state=state, requests=refs, shown=False)
        entry["tool"] = self.names[number - 1] if number <= len(self.names) else "other"
        if number in self.row_resources:
            entry["resourceMatch"] = self.row_resources[number]
        self.row["calls"].append(entry)
        return entry

    def ran(self, turn, number, call, result, since):
        raw = self.trace.ran(turn, number, call, result, since) if self.trace else None
        entry = self._call(turn, number, "error" if result.error else "returned", since)
        entry["data"] = result.data is not None
        pending, self.pending_page = self.pending_page, None
        if pending and pending[0] is result:
            # Measurements validate the tool's original note. Only the model receives the addition.
            result = pending[3]
            entry["pageStatus"] = pending[1]
            if pending[2] is not None:
                entry["nextOffset"] = pending[2]
        try:
            if call.name == "fetch":
                facts = self.tracker.observe(entry, call, result, self.fetcher.log.entries[since:],
                                             self.row["condition"], self.fetcher.redactor)
                if facts:
                    entry["coverage"] = facts
            elif self.row["condition"] == "mcp" and call.name in mcp_visibility.TOOLS:
                if result.error:
                    entry["rowError"] = ("rpc" if result.note == mcptool.RPC_ERROR else
                                         "tool" if (result.note or "").startswith(mcptool.FAILED) else "other")
                if call.name == "query_rows" and isinstance(call.arguments, dict):
                    entry["queryShape"] = query_shape(call.arguments)
                page = mcp_visibility.observe(self.tracker, entry, call, result, self.fetcher.log.entries[since:],
                                              self.fetcher.redactor, self.clean_session)
                if page is not None:
                    entry["mcp_page"] = page
            if result.data is not None:
                text, kept = shown.preview(result.data, self.fetcher.redactor)
                entry.update(chars=kept, clipped=kept < len(text))
                if self.targets and entry["state"] == "returned" and targets.other_table(
                        self.tracker, call, self.fetcher.redactor):
                    entry["otherTable"] = True
                if self.target and text == result.data:
                    try:
                        state = targets.observe(self.target, self.tracker, entry, text, self.clean_session)
                        if state:
                            entry["targetState"] = state
                    except (AttributeError, KeyError, TypeError, ValueError, RecursionError, ArithmeticError):
                        pass  # A malformed cell means unknown, never a negative observation.
        except (AttributeError, TypeError, ValueError, KeyError, RecursionError):
            pass  # Unknown coverage is not zero.
        self.publish("Tool result returned")
        return entry, raw

    def not_run(self, turn, number, state, words, since=None):
        entry = self._call(turn, number, state, since)
        if state == "refused" and words == mcptool.BAD and number in self.row_shapes:
            entry["queryRefusal"], entry["columnsSupplied"] = self.row_shapes[number]
        if self.trace:
            self.trace.not_run(turn, number, state, words, since)

    def written(self):
        """Account for a sent prompt even if the operator stops during provider backoff."""
        self.row["sent"] = True

    def shown(self, entries):
        self.written()
        for entry, _ in entries:
            entry["shown"] = True
        if self.trace:
            self.trace.shown([raw for _, raw in entries])
        if entries:
            self.publish("Results delivered to a later turn")

    def answer(self, text):
        if self.trace:
            self.trace.answer(text)

    def end(self, trial):
        self.row.update(elapsed=round(time.monotonic()-self.started, 2), sent=trial.requests > 0)
        if self.trace:
            self.trace.end(trial)

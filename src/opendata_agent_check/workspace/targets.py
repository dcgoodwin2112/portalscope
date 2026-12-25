"""Observe unique extrema after admission. Keep identifiers and answers in memory only."""
from dataclasses import dataclass
import json
from urllib.parse import parse_qs, unquote, urlsplit

from ..jsonio import Written
from ..tasks import coverage, fetchtool, mcp_visibility, metrics


def other_table(tracker, call, redactor):
    """Flag recognizable reads of another resource without retaining a URL or identifier."""
    if call.name in mcp_visibility.TOOLS:
        return call.arguments.get("resource") not in (None, tracker.table)
    if call.name != "fetch":
        return False
    url, refusal = fetchtool.destination(call.arguments.get("url"), tracker.origin, redactor)
    if refusal:
        return False
    parts = urlsplit(url)
    path = unquote(parts.path)
    if tracker.platform == "dkan" and path.startswith(tracker.base + coverage.DKAN):
        return path.removeprefix(tracker.base + coverage.DKAN) != tracker.table
    if tracker.platform == "ckan" and path == tracker.base + coverage.CKAN:
        ids = parse_qs(parts.query).get("resource_id")
        return ids is not None and ids != [tracker.table]
    return False


@dataclass(frozen=True, repr=False)
class Target:
    column: str
    value: object
    key: str | None
    identity: object


def identify(question, rows):
    if question.template not in ("minimum", "maximum") or not rows:
        return None
    column = question.inputs["column"]
    values = [metrics.number(r.get(column)) for r in rows]
    if None in values:
        return None
    value = (min if question.template == "minimum" else max)(values)
    if values.count(value) != 1:
        return None
    found = rows[values.index(value)]
    # Never infer identity from a row number, a title or the measure itself.
    candidates = [k for k in found if k != column and not k.startswith("_") and (k == "id" or k.endswith("_id"))]
    for key in sorted(candidates, key=lambda k: (k != "award_id", k))[:16]:
        ids = [r.get(key) for r in rows]
        if (all(type(v) is type(ids[0]) and (type(v) is int or type(v) is str and v.strip()
                and "REDACTED" not in v and len(v) <= 200) for v in ids) and len(set(ids)) == len(rows)):
            return Target(column, value, key, found[key])
    return Target(column, value, None, None)


class Preview(coverage._Prepared):
    """Walk client JSON with exact numeric lexemes and end positions before quoting."""

    def __init__(self, text, kept, target):
        super().__init__(text, kept, target.column)
        self.decoder = json.JSONDecoder(object_pairs_hook=coverage._unique, parse_float=Written,
                                        parse_constant=coverage._invalid_constant)
        self.target = target
        self.states = []

    def records(self):
        self.take("[")
        first = True
        while not self.text.startswith("]", self.pos):
            if not first:
                self.take(", ")
            first = False
            row = {}
            end = None
            for name in self.members():
                row[name] = self.value()
                if name == self.column:
                    end = self.pos
            self.inspect(row, end)
        self.take("]")

    def inspect(self, row, end):
        t = self.target
        number = metrics.number(row.get(t.column))
        if t.column in row and number is None:
            raise ValueError
        has_id = t.key is not None and t.key in row
        same = has_id and type(row[t.key]) is type(t.identity) and row[t.key] == t.identity
        if number != t.value:
            if same and end is not None:
                raise ValueError
            return
        if has_id and not same:
            raise ValueError
        if end > self.kept:
            self.states.append("clipped")
        elif same and self.pos <= self.kept:
            self.states.append("row")
        else:
            self.states.append("value")


def observe(target, tracker, entry, text, owner):
    """Only after existing coverage checks bind the successful result to the selected table."""
    if (target is None or target.column != tracker.column or not isinstance(text, str)
            or "REDACTED" in text or owner(text) != text or entry["state"] != "returned"):
        return None
    page = entry.get("mcp_page")
    facts = entry.get("coverage", {})
    if not page and (facts.get("state") != "measured" or facts.get("scope") not in ("page", "filtered")):
        return None
    probe = Preview(text, entry["chars"], target)
    if page:
        if entry["chars"] != len(text):
            return None
        doc = probe.decoder.decode(text)
        for row in doc["rows"]:
            if not isinstance(row, dict):
                return None
            probe.inspect(row, 0 if target.column in row else None)  # MCP keeps only whole rows.
    else:
        probe.read(tracker.platform, tracker.table)
    if len(probe.states) > 1:
        return None
    if probe.states:
        return probe.states[0]
    return "not-seen" if (page or facts)["values_kept"] else "no-values"


STATES = ("row", "value", "clipped", "not-seen", "no-values")


def summary(record):
    """One strongest confirmed observation per trial, including unknown delivery."""
    from . import experiments
    from .. import access
    try:
        if record["state"] != "finished":
            return None
        view = record["view"]
        trials, paths = view["tasks"]["trials"], view["journeys"]
        if (len(paths) != len(trials) or not any(j and j.get("targetTracking") for j in paths)
                or [q["id"] for q in view["questions"]] != [q["id"] for q in view["tasks"]["admission"]]):
            return None
        pages = {(p["trial"], p["call"]): p for p in (experiments.mcp_visibility(record) or {}).get("pages", [])}
        requests = {r["seq"]: r for r in record["requests"]}
        if len(requests) != len(record["requests"]):
            return None
        items = []
        previous = 0
        for i, (trial, path) in enumerate(zip(trials, paths), 1):
            if not path or type(path.get("targetTracking")) is not int or path["targetTracking"] != 1:
                continue
            n = path["number"]
            if type(n) is not int or not 1 <= n <= len(view["questions"]):
                continue
            q = view["questions"][n-1]
            if (q["template"] not in ("minimum", "maximum") or "column" not in q["fields"]
                    or view["tasks"]["admission"][n-1]["status"] != "asked"
                    or type(trial["attempt"]) is not int or type(trial["turns"]) is not int
                    or path["trial"] != i or q["id"] != trial["question"]
                    or path["condition"] != trial["condition"] or path["attempt"] != trial["attempt"]
                    or trial["condition"] not in ("fetch", "fetch-guided", "mcp")
                    or path["turns"] != trial["turns"]
                    or path["coverageHeader"].get("column") is not True):
                continue
            calls = []
            unmeasured = 0
            intact = not path.get("cut") and len(path["calls"]) == trial["tool_calls"]
            for j, c in enumerate(path["calls"] if intact else (), 1):
                for seq in c["requests"]:
                    if type(seq) is not int or seq <= previous or seq not in requests:
                        return None
                    previous = seq
                delivered_data = (c.get("tool") in ("fetch", *mcp_visibility.TOOLS)
                                  and c.get("state") == "returned" and c.get("data") is True
                                  and c.get("shown") is True and type(c.get("turn")) is int
                                  and 1 <= c["turn"] < trial["turns"])
                unmeasured += int(delivered_data)
                state = c.get("targetState")
                if (state not in STATES or c["trial"] != i or c["call"] != j or c["state"] != "returned"
                        or c["data"] is not True or type(c["shown"]) is not bool
                        or type(c["turn"]) is not int or not 1 <= c["turn"] <= trial["turns"]
                        or len(c["requests"]) != 1):
                    continue
                seq, = c["requests"]
                if trial["condition"] == "mcp":
                    p = pages.get((i, j))
                else:
                    req = requests[seq]
                    if (c["tool"] != "fetch" or req.get("purpose") != "task-fetch"
                            or req.get("trial") != i or req.get("condition") != trial["condition"]
                            or req["sent"] is not True or req["method"] != "GET" or req["status"] != 200
                            or req["truncated"] is not False or req["outcome"] != "response"
                            or c["coverage"]["kept"] != c["chars"]):
                        continue
                    p = access.measured(c["coverage"], path["coverageHeader"], c["requests"])
                    if p.get("scope") not in ("page", "filtered") or p.get("clipped") is not c["clipped"]:
                        continue
                if (not p or (state == "no-values" and p["values_kept"])
                        or (state in ("row", "value", "not-seen") and not p["values_kept"])
                        or (state == "row" and not p["rows_kept"])
                        or (state == "clipped" and (not p["clipped"] or p.get("values", 0) <= p["values_kept"]))):
                    continue
                unmeasured -= int(delivered_data)
                calls.append(dict(call=j, state=state, confirmed=c["shown"] and c["turn"] < trial["turns"]))
            delivered = {c["state"] for c in calls if c["confirmed"]}
            status = next((s for s in STATES if s in delivered), "unknown")
            items.append(dict(trial=i, question=n, method=trial["condition"], attempt=trial["attempt"],
                              status=status, calls=calls, unmeasured=unmeasured if intact else None))
        if items:
            return dict(trials=items, counts={k: sum(t["status"] == k for t in items) for k in (*STATES, "unknown")})
    except (TypeError, KeyError, ValueError, AttributeError, IndexError):
        return None  # Incomplete historical evidence never proves absence.

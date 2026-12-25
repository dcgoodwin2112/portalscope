"""Optional, per-fetch measurements of the prepared data field. No source text in the observation."""

import json
import re
from urllib.parse import parse_qs, urlsplit

from ..model import valid_key
from . import fetchtool, shown

VERSION = 1
MAX_DATA = 2 ** 21
MAX_COUNT = 10 ** 12
CKAN = "/api/3/action/datastore_search"
DKAN = "/api/1/datastore/query/"
PAGE = {"limit", "offset"}
PLAIN = {"ckan": PAGE | {"resource_id", "include_total", "fields", "sort"},
         "dkan": PAGE | {"count", "results", "schema", "keys"}}


def _invalid_constant(_):
    raise ValueError


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def configuration(body):
    if len(body) > 4096:
        return None
    try:
        spec = json.loads(body.decode("utf-8"), object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        return None
    if not isinstance(spec, dict) or not valid_key(spec.get("table_id")) or set(spec) - {"table_id", "column"}:
        return None
    if "column" not in spec:
        return spec
    column = spec["column"]
    if (isinstance(column, str) and column.isprintable() and column.strip() and len(column) <= 200
            and "REDACTED" not in column):
        return spec
    return None


def _count(value):
    if isinstance(value, str) and re.fullmatch("[0-9]{1,13}", value):
        value = int(value)
    return value if type(value) is int and 0 <= value <= MAX_COUNT else None


def _query(url, platform, base, table):
    parts = urlsplit(url)
    args = parse_qs(parts.query, keep_blank_values=True, errors="strict", max_num_fields=100)
    if any(name.startswith(("resource_id[", "limit[", "offset[")) for name in args):
        return None
    if platform == "ckan":
        if parts.path != base + CKAN or args.get("resource_id") != [table]:
            return None
    elif platform != "dkan" or parts.path != base + DKAN + table:
        return None
    if any(len(values) != 1 for values in args.values()):
        return None
    return _scope(platform, args)


def _scope(platform, args):
    extra = set(args) - PLAIN[platform]
    scope = "page"
    if extra:
        if (platform == "ckan" and extra <= {"filters", "q"} or
                platform == "dkan" and all(key.startswith("conditions[") for key in extra)):
            scope = "filtered"
        else:
            scope = "unknown"
    facts = dict(scope=scope)
    for key in PAGE & args.keys():
        number = _count(args[key][0])
        if number is None:
            facts["scope"] = "unknown"
        else:
            facts[key] = number
    return facts


class _Prepared:
    """Walk only the envelope, records and immediate row members.

    The decoder advances over one complete value at a time, including nested
    fields. Its end position is in the original cleaned string, even for a
    decimal, a JSON escape or a value ending in the middle of the last row.
    """

    def __init__(self, text, kept, column):
        self.text, self.kept, self.column = text, kept, column
        self.pos = 0
        self.decoder = json.JSONDecoder(object_pairs_hook=_unique, parse_constant=_invalid_constant)
        self.facts = dict(length=len(text), kept=kept, rows=0, rows_kept=0, total_status="missing")
        if column is not None:
            self.facts.update(values=0, values_kept=0, nulls=0, missing=0)

    def take(self, token):
        if not self.text.startswith(token, self.pos):
            raise ValueError
        self.pos += len(token)

    def value(self):
        value, self.pos = self.decoder.raw_decode(self.text, self.pos)
        return value

    def members(self):
        # FetchTools.written emits these exact separators. Never normalize
        # unsupported input and report offsets against a different string.
        self.take("{")
        seen = set()
        while not self.text.startswith("}", self.pos):
            if seen:
                self.take(", ")
            name = self.value()
            if not isinstance(name, str) or name in seen:
                raise ValueError
            seen.add(name)
            self.take(": ")
            yield name
        self.take("}")

    def records(self):
        facts = self.facts
        self.take("[")
        while not self.text.startswith("]", self.pos):
            if facts["rows"]:
                self.take(", ")
            found = False
            for name in self.members():
                value = self.value()
                if name == self.column:
                    found = True
                    if value is None:
                        facts["nulls"] += 1
                    else:
                        facts["values"] += 1
                        facts["values_kept"] += int(self.pos <= self.kept)
            if self.column is not None and not found:
                facts["missing"] += 1
            facts["rows"] += 1
            facts["rows_kept"] += int(self.pos <= self.kept)
        self.take("]")

    def table(self, platform, table_id):
        rows, total = ("records", "total") if platform == "ckan" else ("results", "count")
        found = estimated = False
        facts = self.facts
        for name in self.members():
            if name == rows:
                self.records()
                found = True
                continue
            value = self.value()
            if name == "error" or (name == "success" and value is not True):
                raise ValueError
            if name == "schema" and platform == "dkan" and value and (
                    not isinstance(value, dict) or set(value) != {table_id}):
                raise ValueError
            if name == total:
                number = _count(value)
                if number is None:
                    facts["total_status"] = "inconsistent"
                else:
                    facts.update(total=number, total_kept=self.pos <= self.kept)
            elif platform == "ckan" and name == "total_was_estimated":
                if type(value) is not bool:
                    raise ValueError
                estimated = value
            elif platform == "ckan" and name == "resource_id" and value != table_id:
                raise ValueError
            elif platform == "dkan" and name == "query" and isinstance(value, dict):
                applied = _count(value.get("limit"))
                if applied is not None:
                    facts["applied_limit"] = applied
        if not found:
            raise ValueError
        if "total" in facts:
            facts["total_status"] = "estimated" if estimated else "reported"

    def read(self, platform, table_id):
        if platform == "ckan":
            success = found = False
            for name in self.members():
                if name == "result":
                    self.table(platform, table_id)
                    found = True
                elif name == "error":
                    raise ValueError
                elif name == "success":
                    success = self.value() is True
                else:
                    self.value()
            if not success or not found:
                raise ValueError
        else:
            self.table(platform, table_id)
        if self.pos != len(self.text):
            raise ValueError
        return self.facts


class Tracker:
    def __init__(self, spec, platform, base, origin):
        self.platform, self.base, self.origin = platform, base, origin
        self.table, self.column = spec["table_id"], spec.get("column")
        self.header = dict(version=VERSION, field_limit=shown.FIELD_MAX, column=self.column is not None)

    def observe(self, entry, call, result, requests, condition, redactor):
        if call.name != "fetch" or condition not in ("fetch", "fetch-guided") or len(requests) != 1:
            return None
        req = requests[0]
        if (entry["requests"] != [req["seq"]] or req["trial"] != entry["trial"] or req["condition"] != condition
                or req["purpose"] != "task-fetch" or req["method"] != "GET" or req["sent"] is not True
                or req["origin"] != str(self.origin) or "REDACTED" in self.base):
            return None
        url, refusal = fetchtool.destination(call.arguments["url"], self.origin, redactor)
        if refusal or redactor.url(url) != req["url"]:
            return None
        facts = _query(url, self.platform, self.base, self.table)
        if facts is None or any(redactor.secrets(str(v)) != str(v) for v in facts.values() if type(v) is int):
            return None
        if req["truncated"]:
            return dict(facts, state="body-cut")
        if result.error or req["status"] != 200 or req["outcome"] != "response":
            return dict(facts, state="unavailable")
        # Only the fetch tool's decoded and reserialized JSON has gone
        # through per-string secret removal. Never decode a text preview.
        if (result.note != "HTTP 200, media type application/json."
                or not isinstance(result.data, str) or len(result.data) > MAX_DATA):
            return dict(facts, state="unknown")
        clean, kept = shown.preview(result.data, redactor)
        if len(clean) > MAX_DATA or "REDACTED" in clean:
            return dict(facts, state="unknown")
        try:
            counts = _Prepared(clean, kept, self.column).read(self.platform, self.table)
        except (ValueError, RecursionError):
            return dict(facts, state="unknown")
        if any(redactor.secrets(str(v)) != str(v) for v in counts.values() if type(v) is int):
            return dict(facts, state="unknown")
        if "total" in counts and counts["rows"] and counts["total"] < facts.get("offset", 0) + counts["rows"]:
            counts["total_status"] = "inconsistent"
        return dict(facts, state="measured", **counts)


def valid_header(header):
    return (set(header) == {"version", "column", "field_limit"}
            and type(header["version"]) is int and header["version"] == VERSION
            and type(header["column"]) is bool and type(header["field_limit"]) is int
            and 0 < header["field_limit"] <= MAX_DATA)


def valid(facts, header, step):
    """Only bounded counts, flags and the fixed vocabulary may enter a recording."""
    if (not header or step["name"] != "fetch" or len(step["requests"]) != 1
            or "coverage" in step.get("cut", []) or facts.get("scope") not in ("page", "filtered", "unknown")):
        return False
    state = facts.get("state")
    keys = {"scope", "state"} | (PAGE & facts.keys())
    if state == "measured":
        if step["error"] or "data" not in step:
            return False
        keys.update(("length", "kept", "rows", "rows_kept", "total_status"))
        if header["column"]:
            keys.update(("values", "values_kept", "nulls", "missing"))
        if "applied_limit" in facts:
            keys.add("applied_limit")
        if "total" in facts:
            keys.update(("total", "total_kept"))
            if type(facts.get("total_kept")) is not bool:
                return False
    elif state not in ("unknown", "unavailable", "body-cut"):
        return False
    numbers = keys - {"scope", "state", "total_status", "total_kept"}
    if set(facts) != keys or any(type(facts[k]) is not int or not 0 <= facts[k] <= MAX_COUNT for k in numbers):
        return False
    if state != "measured":
        return True
    rows, complete = facts["rows"], facts["rows_kept"]
    length, kept = facts["length"], facts["kept"]
    # Even empty objects require two braces and ", " separators.
    if not (0 < length <= MAX_DATA and kept == min(length, header["field_limit"])
            and complete <= rows and rows * 4 - 2 <= length and complete * 4 - 2 <= kept):
        return False
    if header["column"]:
        values, visible = facts["values"], facts["values_kept"]
        # A configured nonempty key needs at least six more characters
        # ('"a": 0') inside the braces. A null needs three more again.
        nulls = facts["nulls"]
        complete_nulls = max(0, nulls - (rows - complete))
        if (rows * 4 - 2 + values * 6 + nulls * 9 > length or
                complete * 4 - 2 + visible * 6 + complete_nulls * 9 > kept):
            return False
        if (values + facts["nulls"] + facts["missing"] != rows or visible > values
                or values - visible > rows - complete or visible > complete + 1):
            return False
    if kept == length and (complete != rows or facts.get("total_kept") is False):
        return False
    status = facts["total_status"]
    if "total" not in facts:
        return status in ("missing", "inconsistent")
    inconsistent = rows > 0 and facts["total"] < facts.get("offset", 0) + rows
    return status == "inconsistent" if inconsistent else status in ("reported", "estimated")


def _same_path(step, path):
    # Arguments are separately redacted and capped. Use an intact path only
    # to reject contradictions, never to identify the original source.
    if "arguments" in step.get("cut", []) or len(step["arguments"]) > 1000:
        return True
    try:
        arguments = json.loads(step["arguments"], object_pairs_hook=_unique)
        url = arguments.get("url") if isinstance(arguments, dict) else None
        if not isinstance(url, str):
            return True
        named = urlsplit(url).path
        return "REDACTED" in named or "REDACTED" in path or named == path
    except (ValueError, RecursionError):
        return True  # an excerpt may no longer be JSON


def matches(step, request, platform, origin, truncated, media):
    """Join only verifiable log facts. A redacted resource ID cannot identify a source snapshot."""
    facts = step["coverage"]
    url = request["url"] or ""
    if len(url) > 2000 or not url.startswith(origin + "/") or "#" in url:
        return False
    parts = urlsplit(url)
    base = platform.get("base_path") or ""
    if platform.get("name") == "ckan":
        if parts.path != base + CKAN or "applied_limit" in facts:
            return False
    elif platform.get("name") == "dkan":
        if not parts.path.startswith(base + DKAN) or not valid_key(parts.path[len(base + DKAN):]):
            return False
        if facts.get("total_status") == "estimated" or not _same_path(step, parts.path):
            return False
    else:
        return False
    # A clipped log URL may have lost whole parameters. The caller withholds
    # that observation. For masked keys check only the evidence that survived.
    if not url.endswith("…"):
        try:
            args = parse_qs(parts.query, keep_blank_values=True, max_num_fields=100, errors="strict")
        except ValueError:
            return False
        masked = "REDACTED" in args
        if platform["name"] == "ckan" and "resource_id" not in args and not masked:
            return False
        if any(len(values) != 1 for key, values in args.items() if key != "REDACTED"):
            return False
        if any(k.startswith(("resource_id[", "limit[", "offset[")) for k in args):
            return False
        visible = _scope(platform["name"], {k: v for k, v in args.items()
                                            if k != "REDACTED" and not (k in PAGE and v == ["REDACTED"])})
        for name in PAGE:
            if args.get(name) == ["REDACTED"] or masked and name not in args:
                continue
            if visible.get(name) != facts.get(name):
                return False
        if (visible["scope"] == "unknown" and facts["scope"] != "unknown" or
                visible["scope"] == "filtered" and facts["scope"] == "page" or
                not masked and visible["scope"] == "page" and facts["scope"] == "filtered"):
            return False
    if truncated:
        return facts["state"] == "body-cut"
    if request["status"] != 200 or request["outcome"] != "response" or step["error"]:
        return facts["state"] == "unavailable"
    if facts["state"] == "unknown":
        return True
    if step["note"] != "HTTP 200, media type application/json." and "REDACTED" not in step["note"]:
        return False
    if media is not None and media != "application/json" and not (isinstance(media, str) and "REDACTED" in media):
        return False
    note = step.get("observation", {})
    if note.get("match") == "located" and any(note[k] != facts.get(k) for k in ("length", "kept")):
        return False
    return facts["state"] == "measured"

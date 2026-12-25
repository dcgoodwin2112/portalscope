"""Optional, local observation of the bounded fetch result. Never add text to the recording."""

import json
import re
from urllib.parse import parse_qs, unquote, urlsplit

from .. import jsonio
from . import shown

VERSION = 1
SOURCES = ("table", "dataset")
ROUTES = {
    "/api/3/action/package_search": "search",
    "/api/3/action/package_show": "dataset",
    "/api/3/action/datastore_search": "table",
    "/api/1/search": "search",
    "/api/1/datastore/sql": "table",
}
MAX_RESULT = 2 ** 21


def route(url, platform, base):
    try:
        path = urlsplit(url or "").path
    except ValueError:
        return None
    prefix = {"ckan": "/api/3/", "dkan": "/api/1/"}.get(platform)
    if not prefix or "REDACTED" in base or not path.startswith(base + prefix):
        return None
    path = path[len(base):]
    if re.fullmatch(r"/api/1/metastore/schemas/dataset/items/[^/]+", path):
        return "dataset"
    if re.fullmatch(r"/api/1/datastore/query/[^/]+", path):
        return "table"
    return ROUTES.get(path)


def target(url, base, fields):
    """One unambiguous CKAN flag or dataset key. Query strings never enter an observation."""
    parts = urlsplit(url)
    args = parse_qs(parts.query, keep_blank_values=True)
    if parts.path == base + "/api/3/action/datastore_search":
        # A different resource or column is not the decision the question asks about.
        match = (fields.get("table_id") and fields.get("column") and not fields.get("key_column")
                 and args.get("resource_id") == [fields["table_id"]] and args.get("fields") == [fields["column"]])
        return bool(match and args.get("distinct") == ["true"]), None
    if parts.path == base + "/api/3/action/package_show" and len(args.get("id", [])) == 1:
        return False, args["id"][0]
    if route(url, "dkan", base) == "dataset":
        return False, unquote(parts.path.rsplit("/", 1)[1])
    return False, None


def identifiers(text, ckan):
    """Require a complete search result inside the field sent, never a matching substring."""
    doc = jsonio.as_dict(jsonio.loads(text.encode("utf-8", "replace")))
    if ckan:
        if doc.get("success") is not True:
            return set()
        doc = jsonio.as_dict(doc.get("result"))
    items = doc.get("results")
    records = items.values() if isinstance(items, dict) and not ckan else jsonio.as_list(items)
    return {value for item in records for key in (("id", "name") if ckan else ("identifier",))
            if isinstance(value := jsonio.as_dict(item).get(key), str) and 0 < len(value) <= 200
            and "REDACTED" not in value}


def configuration(body):
    spec = jsonio.loads(body, limit=4096)
    if not isinstance(spec, dict) or spec.get("source") not in SOURCES:
        return None
    if set(spec) == {"source", "control"} and spec["control"] is True:
        return spec
    phrase = spec.get("phrase")
    if (set(spec) == {"source", "phrase"} and isinstance(phrase, str) and phrase.isprintable()
            and 8 <= len(phrase.strip()) <= len(phrase) <= 500 and "REDACTED" not in phrase):
        return spec
    return None


class Tracker:
    def __init__(self, spec, platform, base):
        self.platform, self.base = platform, base
        self.header = dict(version=VERSION, source=spec["source"], control=spec.get("control", False))
        self.phrase = spec.get("phrase")
        self.begin(())

    def begin(self, fields):
        self.fields = dict(fields)
        self.searches = {}

    def observe(self, entry, call, result, requests, condition, redactor):
        if call.name != "fetch" or len(requests) != 1:
            return None
        request = requests[0]
        if (request.get("purpose") != "task-fetch" or request.get("trial") != entry["trial"]
                or request.get("condition") != condition or request.get("sent") is not True):
            return None
        url = call.arguments["url"]
        kind = route(request.get("url"), self.platform, self.base)
        if not kind or kind != route(url, self.platform, self.base):
            return None
        distinct, key = target(url, self.base, self.fields)
        ckan = self.platform == "ckan"
        obs = dict(route=kind, distinct=distinct)
        if key and (ckan, key) in self.searches:
            turn, number = self.searches[ckan, key]
            if turn < entry["turn"]:
                obs["search"] = number
        if (result.error or not isinstance(result.data, str) or request.get("status") != 200
                or request.get("outcome") != "response"):
            return obs
        clean = shown.cleaned(result.data, redactor)
        if kind == "search":
            for identifier in identifiers(clean[:shown.FIELD_MAX], ckan):
                self.searches.setdefault((ckan, identifier), (entry["turn"], entry["call"]))
        if kind != self.header["source"] or not self.phrase or len(clean) > MAX_RESULT:
            return obs
        # Coordinates are decoded characters of the tool data, before outer JSON quoting.
        # The fetch tool serializes JSON string content with ensure_ascii=False.
        quoted = json.dumps(self.phrase, ensure_ascii=False)[1:-1]
        needle = quoted if (result.note or "").startswith("HTTP 200, media type application/json.") else self.phrase
        if quoted != self.phrase and needle != quoted and quoted in clean:
            obs["match"] = "ambiguous"
            return obs
        offset = clean.find(needle)
        if redactor.secrets(self.phrase) != self.phrase or "REDACTED" in clean and offset < 0:
            obs["match"] = "masked"
        elif offset < 0:
            obs["match"] = "absent"
        elif clean.find(needle, offset + 1) >= 0:
            obs["match"] = "ambiguous"
        else:
            obs.update(match="located", start=offset, end=offset + len(needle),
                       length=len(clean), kept=min(len(clean), shown.FIELD_MAX))
        return obs


def valid_header(header):
    return (set(header) == {"version", "source", "control"} and type(header["version"]) is int
            and header["version"] == VERSION and header["source"] in SOURCES and type(header["control"]) is bool)


def valid(obs, header, step):
    if not header or step["name"] != "fetch" or len(step["requests"]) != 1:
        return False
    kind = obs.get("route")
    if kind not in (*SOURCES, "search") or type(obs.get("distinct")) is not bool or (obs["distinct"] and kind != "table"):
        return False
    keys = {"route", "distinct"}
    if "search" in obs:
        if kind != "dataset" or type(obs["search"]) is not int or not 0 < obs["search"] < step["call"]:
            return False
        keys.add("search")
    if "match" in obs:
        if (kind != header["source"] or header["control"] or "data" not in step or step["error"]
                or obs["match"] not in ("located", "ambiguous", "masked", "absent")):
            return False
        keys.add("match")
        if obs["match"] == "located":
            counts = ("start", "end", "length", "kept")
            if not all(type(obs.get(k)) is int for k in counts):
                return False
            if not (0 <= obs["start"] < obs["end"] <= obs["length"] <= MAX_RESULT
                    and 8 <= obs["end"] - obs["start"] <= 1000
                    and obs["kept"] == min(shown.FIELD_MAX, obs["length"])):
                return False
            keys.update(counts)
    return set(obs) == keys

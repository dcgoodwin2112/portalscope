"""Constrained native GETs for PortalScope's local grant discovery experiment."""
import json
import re
from dataclasses import dataclass
from urllib.parse import parse_qsl

from opendata_agent_check import aggregates as native
from opendata_agent_check.aggregates import require
from .grant_benchmark import FIELDS, generate, slug
from .grant_portals import table

CK = "/api/3/action/"
DK = "/api/1/metastore/schemas/dataset/items/"
STORE = "/api/1/datastore/query/"
PAGE = 100
SCOPE = {"currency": "USD", "fiscal_year": 2025}


def dataset(site, case):
    return ("dataset-" if site == "dkan" else "") + slug(case)


class Unsupported(Exception):
    """Reject before any network access. The model never controls the origin."""


def allow(valid):
    if not valid:
        raise Unsupported()


def parameters(url, site):
    allow(isinstance(url, str) and 0 < len(url) <= 1600 and url.isascii() and url.isprintable())
    path, _, query = url.removeprefix(native.ORIGINS[site]).partition("?")
    allow(path.startswith("/") and not path.startswith("//") and "#" not in url)
    allow(not re.search(r"%(?![0-9a-fA-F]{2})", query))
    try:
        pairs = parse_qsl(query, keep_blank_values=True, errors="strict", max_num_fields=12)
    except ValueError:
        raise Unsupported() from None
    allow(len(pairs) == len(dict(pairs)) and all(k and (k+v).isprintable() for k, v in pairs))
    return path.removesuffix("/"), dict(pairs)


def number(value, maximum):
    allow(re.fullmatch("[0-9]{1,6}", value) and int(value) <= maximum)
    return int(value)


def page_args(site, params):
    args = params.copy()
    limit = number(args.pop("limit", "100"), 100000)
    offset = number(args.pop("offset", "0"), 202)
    allow(limit > 0)
    query = dict(limit=min(limit, PAGE), offset=offset)
    filters = {}
    if site == "ckan":
        allow(args.pop("include_total", "true").lower() in ("true", "1"))
        query["include_total"] = "true"
        if "filters" in args:
            try:
                spec = json.loads(args.pop("filters"), object_pairs_hook=native.unique)
            except (ValueError, RecursionError, native.EvidenceError):
                raise Unsupported() from None
            allow(isinstance(spec, dict))
            for k, v in spec.items():
                allow(k in SCOPE and str(v) == str(SCOPE[k]))
                filters[k] = SCOPE[k]
            if filters:
                query["filters"] = json.dumps(filters, separators=(",", ":"))
    else:
        for i in range(2):
            prefix = f"conditions[{i}]"
            field = args.pop(prefix + "[property]", None)
            if field is None:
                break
            allow(field in SCOPE and field not in filters and args.pop(prefix + "[operator]", "=") == "=")
            allow(args.pop(prefix + "[value]", "") == str(SCOPE[field]))
            filters[field] = SCOPE[field]
            for key, value in (("property", field), ("operator", "="), ("value", str(SCOPE[field]))):
                query[f"{prefix}[{key}]"] = value
    allow(not args)
    return query, filters


@dataclass(frozen=True)
class Request:
    kind: str
    path: str
    args: dict
    filters: dict | None = None


def rejection(site, case, url):
    """Coarse diagnostics only. Never log the proposed URL, query values or arguments."""
    try:
        path, _ = parameters(url, site)
    except Unsupported:
        return "invalid-url"
    if site == "ckan":
        known = {CK + op for op in ("package_show", "package_search", "help_show", "datastore_search")}
        if path in known:
            return "query-or-id"
    else:
        if path == "/api/1/search" or path.startswith((DK, STORE)):
            return "query-or-id"
    return "other-route"


class SearchDenied(Unsupported):
    """The URL parsed and identified a search endpoint."""


def search_request(params, key, path, ckan):
    """One validator for the existing identifier-only search contract."""
    field, limit = ("q", "rows") if ckan else ("fulltext", "page-size")
    if not params.get(field):
        raise SearchDenied("missing")
    if params[field] != key and not (ckan and params[field] == "name:"+key):
        raise SearchDenied("outside")
    try:
        size = number(params.get(limit, "10"), 100)
        allow(size)
    except Unsupported:
        raise SearchDenied("size") from None
    if set(params) - {field, limit}:
        raise SearchDenied("extra")
    return Request("search", path, {field: "name:"+key if ckan else key, limit: size})


def route(site, case, url):
    path, params = parameters(url, site)
    key, rid = dataset(site, case), table(site, case)
    if path == "/api" and not params:
        return Request("root", "/api", {})
    if site == "ckan":
        if path == "/api/3" and not params:
            return Request("root", "/api/3", {})
        if path == CK + "package_show" and params == {"id": key}:
            return Request("table", CK + "package_show", {"id": key})
        if path == CK + "package_search":
            return search_request(params, key, path, True)
        if path == CK + "help_show" and set(params) == {"name"}:
            allow(params["name"] in ("package_show", "datastore_search"))
            return Request("help", CK + "help_show", {"name": params["name"]})
        allow(path == CK + "datastore_search" and params.pop("resource_id", "") == rid)
        args, filters = page_args(site, params)
        return Request("page", CK + "datastore_search", dict(args, resource_id=rid), filters)
    if path == "/api/1" and not params:
        return Request("spec", "/api/1", {})
    if path == DK + key:
        if not params:
            return Request("metadata", DK + key, {})
        allow(set(params) == {"show-reference-ids"} and params["show-reference-ids"] in ("", "1", "true"))
        return Request("table", DK + key, {"show-reference-ids": ""})
    if path == "/api/1/search":
        return search_request(params, key, path, False)
    allow(path in (STORE + rid, STORE + key + "/0"))
    args, filters = page_args(site, params)
    return Request("page", STORE + (rid if path == STORE + rid else key + "/0"), args, filters)


def selection(case, filters):
    return [r for r in generate(case) if all(r[k] == v for k, v in filters.items())]


def page(doc, site, case, request):
    """Match the echoed request, exact page in import order and every projected cell."""
    rid = table(site, case)
    offset, limit = request.args["offset"], request.args["limit"]
    selected = selection(case, request.filters)
    expected = selected[offset:offset + limit]
    if site == "ckan":
        q = doc["result"]
        require(doc["success"] is True and q["resource_id"] == rid and q["total_was_estimated"] is False)
        require(q.get("records_truncated", False) is False and q.get("include_total", True) is True)
        require(q.get("filters", {}) == request.filters and not q.get("q") and not q.get("distinct"))
        require([f["id"] for f in q["fields"]] == ["_id", *FIELDS])
        rows, total = q["records"], q["total"]
    else:
        q = doc["query"]
        require(isinstance(doc["schema"], dict) and set(doc["schema"]) == {rid})
        require(q["resources"] == [{"id": rid, "alias": "t"}] and q["count"] is True)
        require(not q.get("joins") and not q.get("groupings") and q["properties"] == list(FIELDS))
        require(q.get("conditions", []) == [dict(property=k, operator="=", value=str(v))
                                            for k, v in request.filters.items()])
        rows, total = doc["results"], doc["count"]
    require(type(total) is int and total == len(selected) and isinstance(rows, list) and len(rows) == len(expected))
    for k in ("limit", "offset"):
        require(type(q[k]) is int and q[k] == request.args[k])
    for received, reference in zip(rows, expected, strict=True):
        require(isinstance(received, dict))
        for k in FIELDS:
            value = reference[k]
            if site == "dkan":
                value = "" if value is None else str(value)
            require(type(received[k]) is type(value) and received[k] == value)
    return dict(columns=FIELDS, total=total, offset=offset, limit=limit,
                records=[[row[k] for k in FIELDS] for row in expected])


def project(doc, site, case, request):
    """Project only verified facts. No portal-provided prose or links reach a model."""
    kind = request.kind
    rid, key = table(site, case), dataset(site, case)
    if kind == "page":
        return page(doc, site, case, request)
    if kind == "root":
        require(str(doc["version"]) in ("1", "3"))
        return {"version": int(doc["version"])}
    if kind == "spec":
        paths = {}
        for path in [DK+"{identifier}", STORE+"{distributionId}", STORE+"{datasetId}/{index}"]:
            params = doc["paths"][path]["get"]["parameters"]
            names = [doc["components"]["parameters"][p["$ref"].split("/")[-1]]["name"] for p in params]
            paths[path] = [n for n in ("show-reference-ids", "limit", "offset") if n in names]
        return {"GET": paths}
    if site == "ckan":
        require(doc["success"] is True)
        result = doc["result"]
        if kind == "help":
            require(isinstance(result, str))
            fields = ("id",) if request.args["name"] == "package_show" else ("resource_id", "offset", "limit", "filters")
            declared = set(re.findall(r"^\s*:param ([a-z_]+):", result, re.M))
            return {"parameters": [k for k in fields if k in declared]}
        if kind == "search":
            match = [r for r in result["results"] if r.get("name") == key]
            if not match:
                return {"matches": []}
            result, = match
        require(result["name"] == key)
        item, = result["resources"]
        require(item["id"] == rid and item["datastore_active"] is True)
        return {"name": key, "resources": [{"id": rid, "datastore_active": True}]}
    if kind == "search":
        require(isinstance(doc["results"], (list, dict)))
        found = "dkan_dataset/"+key in doc["results"]
        return {"matches": [key] if found else []}
    require(doc["identifier"] == key)
    dist, = doc["distribution"]
    if kind == "metadata":
        require(dist["format"] == "CSV")
        return {"identifier": key, "distribution": [{"format": "CSV"}]}
    require(dist["identifier"] == rid)
    return {"identifier": key, "distribution": [{"identifier": rid}]}


def fetch(adapter, case, request, until):
    """Require a local, non-redirecting adapter. Call only with requests constructed by route()."""
    require(adapter.base == native.ORIGINS[adapter.platform] and adapter.fetcher.allow_private)
    doc = native.read(adapter, adapter.url(request.path, request.args), "grant-source", task=True, until=until)
    return project(doc, adapter.platform, case, request)

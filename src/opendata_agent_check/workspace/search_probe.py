"""One authorized loopback stage. No discovery, redirects, retries or agent calls."""
import json
import re
import secrets
import time
from urllib.parse import urlencode

from .. import netpolicy
from ..fetcher import Fetcher, Limits, _OriginState
from ..model import valid_key
from ..requestlog import RequestLog
from .imports import unique, reject_constant
from .selection import Problem, digest

WINDOW = 8
STAGES = ("baseline", "changed", "restored")


class Stop(Exception):
    """Only closed reason codes may cross the observation boundary."""


class Counts(RequestLog):
    def record(self, **entry):
        # Suppress even query-bearing headers, redacted URL fragments and server errors.
        return super().record(**dict(entry, url="", detail="", headers={}, origin=None, address=None))


def decode(result):
    r = result.response
    if result.outcome.startswith("robots"):
        raise Stop("robots")
    if result.outcome == "deadline" or "timed out" in result.detail.lower():
        raise Stop("timeout")
    if not r:
        raise Stop("access" if result.outcome in ("refused","refused-earlier") else "transport")
    if 300 <= r.status < 400:
        raise Stop("redirect")
    if r.status == 429:
        raise Stop("rate")
    if r.status in (401,403) or result.outcome == "refused":
        raise Stop("access")
    if r.status in (400,422):
        raise Stop("rejected")
    if r.status == 206 or "content-range" in r.headers:
        raise Stop("partial")
    if r.status != 200:
        raise Stop("http")
    if r.truncated or r.undecoded:
        raise Stop("truncated")
    if result.outcome != "fetched":
        raise Stop("transport")
    if r.headers.get("content-type","").partition(";")[0].strip().lower() != "application/json":
        raise Stop("media")
    try:
        return json.loads(r.body.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject_constant)
    except (Problem, ValueError, RecursionError, OverflowError):
        raise Stop("json") from None


def parse(spec, doc, direct):
    ckan = spec["site"] == "ckan"
    if type(doc) is not dict or "error" in doc or "errors" in doc or doc.get("success", True) is not True:
        raise Stop("error200")
    body = doc.get("result") if ckan else doc
    if type(body) is not dict or (ckan and doc.get("success") is not True) or "error" in body or "errors" in body:
        raise Stop("error200")
    for obj in (doc, body):
        if any(obj.get(flag) for flag in ("fallback","fuzzy","spellcheck","corrected","auto_corrected")):
            raise Stop("fuzzy")

    def identity(row):
        if type(row) is not dict:
            raise Stop("malformed")
        key = row.get("id" if ckan else "identifier")
        if not valid_key(key):
            raise Stop("malformed")
        if ckan:
            if row.get("private") is not False or row.get("state") != "active":
                raise Stop("access")
            if not valid_key(row.get("name")) or (key == spec["key"]) != (row["name"] == spec["handle"]):
                raise Stop("identity")
        return key

    if direct:
        if identity(body) != spec["key"]:
            raise Stop("identity")
        metadata = [body.get("title"), body.get("notes" if ckan else "description")]
        if not all(s is None or type(s) is str for s in metadata):
            raise Stop("malformed")
        return dict(result="verified", field=digest(metadata))
    total = body.get("count" if ckan else "total")
    if not ckan and type(total) is str and re.fullmatch("[0-9]{1,10}",total):
        total = int(total)
    rows = body.get("results")
    if type(total) is not int or not 0 <= total <= 10**10 or not (
            type(rows) is list or not ckan and type(rows) is dict):
        raise Stop("totals")
    if len(rows) > WINDOW:
        raise Stop("limit")
    if len(rows) != min(total,WINDOW):
        raise Stop("totals")
    ids = set()
    for k, row in (rows.items() if type(rows) is dict else enumerate(rows)):
        key = identity(row)
        if isinstance(k,str) and k != "dkan_dataset/"+key:
            raise Stop("identity")
        if key in ids:
            raise Stop("duplicates")
        ids.add(key)
    return dict(result="hit" if spec["key"] in ids else "miss" if ids else "empty",
                inspected=len(ids), total=total)


def endpoint(spec, slot):
    direct = slot in ("before","after")
    if spec["site"] == "ckan":
        if direct:
            return "/api/3/action/package_show?" + urlencode(dict(id=spec["key"]))
        path, args = "/api/3/action/package_search", dict(rows=WINDOW, start=0)
        param = "q"
    else:
        if direct:
            return "/api/1/metastore/schemas/dataset/items/"+spec["key"]+"?show-reference-ids="
        path, args = "/api/1/search", {"page-size":WINDOW, "page":1, "facets":"false"}
        param = "fulltext"
    args[param] = spec["terms"][0 if slot == "a" else 1]
    return path+"?"+urlencode(args)


def stage(name, request):
    def blank():
        return dict(dispatch="not_started",result="unknown")
    return dict(name=name, request=request, reason="interrupt", setup=blank(),
                passes=[dict(ref=secrets.token_hex(8), order=order, before=blank(), a=blank(),
                             b=blank(), after=blank()) for order in ("ab","ba")])


def probe_wait(w, seconds):
    if w.cancel.wait(seconds):
        raise Stop("interrupt")


def prepare(w, spec):
    url = spec["url"]
    origin, _ = netpolicy.portal_url(url)
    address = w.sites.get(origin)
    if not address or not netpolicy.is_loopback(address):
        raise Problem("An explicit loopback grant is required.")
    limits = Limits(max_requests=9, min_interval=spec["interval"], max_redirects=0,
                    max_bytes=1024*1024, hop_timeout=8, io_timeout=5)
    from ..redact import Redactor
    log = Counts(Redactor())
    f = Fetcher(url, allow_private=True, limits=limits, resolver=lambda *_:[address],
                sleep=lambda seconds: probe_wait(w, seconds), ca_file=w.ca_file, log=log)
    base = str(origin)+spec["base"]
    return f,log,base


def collect(w, spec, row, checkpoint, transport):
    f,log,base = transport
    origin = f.origin
    end = time.monotonic()+90

    def request(cell, slot):
        if w.cancel.is_set():
            raise Stop("interrupt")
        cell.update(dispatch="unknown")
        checkpoint()
        count = len(log.entries)
        try:
            if slot == "robots":
                state = f._states[origin] = _OriginState()
                f._discover_robots(origin, state, until=end)
                if not state.rules or state.stopped or not log.entries or log.entries[-1]["status"] != 200:
                    raise Stop("robots")
                if state.interval and state.interval * 8 >= end-time.monotonic():
                    raise Stop("pacing")
                cell.update(result="checked")
            else:
                answer = f.fetch(base+endpoint(spec,slot), purpose="native-search-"+slot,
                                 accept="application/json", task=True, until=end)
                cell.update(parse(spec,decode(answer),slot in ("before","after")))
        finally:
            if len(log.entries) > count:
                event = log.entries[-1]
                cell.update(dispatch="sent" if event["sent"] else "not_sent", status=event["status"],
                            bytes=event["bytes"], elapsed_ms=event["elapsed_ms"])
            checkpoint()
        if len(log.entries) != count+1:
            raise Stop("accounting")

    try:
        request(row["setup"], "robots")
        for attempt in row["passes"]:
            attempt["start"] = time.time()
            try:
                for slot in ("before",*attempt["order"],"after"):
                    request(attempt[slot], slot)
                    if slot == "before":
                        attempt["field"] = attempt[slot]["field"]
                        if attempt["field"] != row["passes"][0]["field"]:
                            raise Stop("drift")
                if attempt["after"]["field"] != attempt["field"]:
                    raise Stop("drift")
            finally:
                attempt["end"] = time.time()
        row["reason"] = "none"
    except Stop as e:
        row["reason"] = str(e)
    finally:
        checkpoint()

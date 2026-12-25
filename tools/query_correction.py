"""Matched correction after an invalid search. Local synthetic contract tasks only."""
from copy import deepcopy
from itertools import product
import random
import re
import time

from tools import source_transfer as st

require = st.require
SCHEMA = deepcopy(st.SEARCH)
SCHEMA["schema"]["properties"]["query"].update(
    maxLength=96, pattern=r"^(?:[A-Za-z]{1,24}|202[345])(?: (?:[A-Za-z]{1,24}|202[345])){0,7}$")
CORRECTION = """Your previous search was rejected locally and was not sent.
Call search once. Use a short plain search phrase with just letters
and single spaces. No operators, punctuation or explanation."""
PRIOR = (("cedar", 0), ("maple", 1), ("willow", 0), ("willow", 1))


def schedule():
    cases = [dict(site=s, model=m, scope=o, wording=w, kind="contracts", cohort="new")
             for s, m, o, w in product(st.d.native.SITES, ("gemma", "oss"), st.OFFICES, range(3))]
    random.Random(202612213).shuffle(cases)
    prior = [t for t in cases if t["site"] == "ckan" and t["model"] == "oss"
             and (t["scope"], t["wording"]) in PRIOR]
    return [(t, j, replay, (i+j) % 2 == 1)
            for replay, group in ((False, cases), (True, prior))
            for j in (0, 1) for i, t in list(enumerate(group))[::1 if j == 0 else -1]]


def confirmation():
    cases = [t | dict(wording=2) for t in st.starts()
             if t["cohort"] == "new" and t["kind"] != "contracts" and t["wording"] == 0]
    random.Random(202612214).shuffle(cases)
    return [(t, j, False, (i+j) % 2 == 1) for j in (0, 1)
            for i, t in list(enumerate(cases))[::1 if j == 0 else -1]]


def reason(args):
    if type(args) is not dict or set(args) != {"query"} or type(args["query"]) is not str:
        return "shape"
    q = args["query"]
    if st.checked(args) is not None:
        return "valid"
    if len(q) > 96 or len(q.split()) > 8:
        return "size"
    if re.search(r"[^a-zA-Z0-9 ]", q):
        return "syntax"
    if not q or q.strip() != q or "  " in q:
        return "spacing"
    if set(q.lower().split()) & {"and", "or", "not"}:
        return "operator"
    if any(c.isdigit() for c in q):
        return "number"
    return "other"


def ask(task, provider, *, repair=False):
    d = st.d
    system = d.SYSTEM + ("\n" + CORRECTION if repair else "")
    meter = d.lab.Meter()
    reply = provider.complete(system, [d.staged.message("user", st.payload(task))],
                              [SCHEMA if repair else st.SEARCH], d.lab.source.TOKENS,
                              gate=meter, until=time.monotonic()+d.lab.source.SECONDS)
    require(meter.requests == 1 and not meter.missing)
    args = d.staged.action(reply, "search")
    status = ("length" if reply.stop == "length" else "action" if args is None else reason(args))
    # Only validated terms can cross this boundary, even on a correction.
    return dict(query=st.checked(args) if status == "valid" else None,
                status=status, requests=meter.requests, tokens=meter.tokens)


def matched(slot, fetch, provider, expected):
    """A provider factory supplies one fresh bounded client per stage."""
    task, run, replay, reverse = slot
    require(slot in schedule() or slot in confirmation())
    first = (dict(query=None, status="prior", requests=0, tokens=0, missing=0)
             if replay else ask(task, provider()))
    reads = {}
    scores = {}

    def lookup(q):
        if q is None:
            return None
        require(st.checked(dict(query=q)) == q)
        if q not in reads:
            data = fetch(task["site"], q)
            st.views(task, q, data)
            reads[q] = data
        return reads[q]

    def finish(q):
        if q not in scores:
            data = lookup(q)
            z = st.score(task, q, data, expected, provider(), verify=True)
            require(not z["missing"])
            scores[q] = {field: z[field] for field in (
                "requests", "tokens", "queryValid", "source", "receipt", "factual",
                "format", "supported", "selected", "candidates", "outcome", "display")}
        return scores[q]

    q = first["query"]
    fallback = st.concise(task)
    repair = None
    if q is not None:
        empty = lookup(q)["total"] == 0
        base = finish(fallback if empty else q)
        alternatives = dict(stop=base, corrected=base, template=base)
        state = "empty" if empty else "nonempty"
    else:
        state = "invalid"
        alternatives = {"stop": finish(None)}
        for arm in ("corrected", "template")[:: -1 if reverse else 1]:
            if arm == "corrected":
                repair = ask(task, provider(), repair=True)
                alternatives[arm] = finish(repair["query"])
            else:
                alternatives[arm] = finish(fallback)
    usage = [first, *scores.values()] + ([repair] if repair else [])
    return dict(**task, run=run+1, replay=replay, initial=first["status"], state=state,
                correction=repair["status"] if repair else "none", scores=alternatives,
                searches=len(reads), requests=sum(v["requests"] for v in usage),
                tokens=sum(v["tokens"] for v in usage))

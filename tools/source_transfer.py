"""Checkout-only transfer test. Inputs are paired local synthetic dataset questions."""
from copy import deepcopy
from itertools import product
import random
import re
import time

from opendata_agent_check.workspace import inspections
from tools import description_discovery as d, search_reformulation as sr
from tools import subject_evidence as gate

require = d.require
PAYMENTS = ("How many individual payment transactions did {} make across all currencies?",
            "Across all currencies, how many outgoing transfers did {} make, counting each payment once?",
            "How many payments did {} issue in total, in any currency, if two copies of the same transaction should be counted just once?")
CONTRACTS = ("How many contracts did {} award through the end of 2025, counting all currencies?",
             "Across currencies, how many agreements had {} awarded by the close of calendar 2025?",
             "Counting every currency, how many separate contracts had {} awarded as of 31 December 2025?")
AMENDMENTS = ("How many amendments did {} sign in calendar 2025, including those later cancelled?",
              "Count all signed revisions for {} during 2025, even if subsequently withdrawn. How many were there?",
              "From 1 January through 31 December 2025, how many amendments did {} sign, counting even those cancelled later?")
INSPECTIONS = ("How many rows are in the facility inspections file for fiscal year {}?",
               "How many records are in the fiscal {} file about visits to regulated facilities?",
               "In the fiscal year {} edition of the facility inspections data, how many individual visits are listed in total?")
QUESTIONS = {"payments": PAYMENTS, "contracts": CONTRACTS, "amendments": AMENDMENTS, "inspections": INSPECTIONS}
OFFICES = ("cedar", "maple", "birch", "willow")
SUBJECTS = {"payments": OFFICES[:2], "contracts": OFFICES, "amendments": OFFICES,
            "inspections": ("2023", "2024", "2025")}
SEARCH = deepcopy(d.SEARCH)
SEARCH["schema"]["properties"]["query"]["description"] = (
    "One to eight plain words separated by single spaces. Letters or a year 2023 to 2025. No operators.")


def starts():
    cases = [(kind, scope, w, "new") for kind, scopes in SUBJECTS.items()
             for scope in scopes for w in (0, 1)]
    cases.extend(("payments", scope, 1, "prior") for scope in d.native.OFFICES)
    result = [dict(site=site, model=model, kind=k, scope=s, wording=w, cohort=c)
              for site, model, (k, s, w, c) in product(d.native.SITES, ("gemma","oss"), cases)]
    random.Random(202612212).shuffle(result)
    return result


def target(task):
    """Only used for offline scoring against pinned resources."""
    site, kind, scope = task["site"], task["kind"], task["scope"]
    if kind == "inspections":
        return inspections.identity(site, scope)[0]
    suffix = "annual" if kind == "amendments" else kind
    return d.native.portal.all_tables()[scope+"-"+suffix]["pins"][site]["dataset"]


def payload(task):
    kind, scope = task["kind"], task["scope"]
    require(scope in SUBJECTS[kind] or (kind == "payments" and scope in d.native.OFFICES))
    return dict(portal=d.lab.ORIGINS[task["site"]].rstrip("/")+"/",
                question=QUESTIONS[kind][task["wording"]].format(scope.title()))


def checked(args):
    if type(args) is not dict or set(args) != {"query"} or type(args["query"]) is not str:
        return None
    q = args["query"]
    if len(q) > 96 or not re.fullmatch(r"(?:[A-Za-z]{1,24}|202[345])(?: (?:[A-Za-z]{1,24}|202[345])){0,7}", q):
        return None
    if set(q.lower().split()) & {"and","or","not"} or d.Redactor().text(q) != q:
        return None
    return q


def ask(task, provider, *, previous=None):
    body = payload(task)
    system = d.SYSTEM
    if previous is not None:
        require(checked({"query": previous}) == previous)
        body.update(previousQuery=previous, hits=0)
        system = sr.SYSTEM
    meter = d.lab.Meter()
    reply = provider.complete(system, [d.staged.message("user", body)], [SEARCH], d.lab.source.TOKENS,
                              gate=meter, until=time.monotonic()+d.lab.source.SECONDS)
    require(meter.requests == 1 and meter.missing == 0)
    args = d.staged.action(reply, "search")
    q = checked(args)
    reason = ("length" if reply.stop=="length" else "invalid-action" if args is None else
              "invalid-query" if q is None else "same" if previous and q.lower()==previous.lower() else "valid")
    return dict(query=q, reason=reason, **vars(meter))


def concise(task, *, placebo=False):
    """Use only the structured business scope, irrespective of portal ranking or answer."""
    payload(task)
    scope, kind = task["scope"], task["kind"]
    if placebo:
        choices = SUBJECTS[kind] if task["cohort"] == "new" else d.native.OFFICES
        scope = choices[(choices.index(scope)+1) % len(choices)]
    q = scope.title()+" "+kind
    require(checked(dict(query=q)) == q)
    return q


def retry(task, query, total, provider):
    if query is None:
        require(total is None)
        return None
    require(checked(dict(query=query)) == query and type(total) is int and total >= 0)
    if total:
        return None
    prior = " ".join("transaction" if w.lower()=="transactions" else w for w in query.split())
    old = (ask(task, provider, previous=query) if prior == query else
           dict(query=prior, reason="singular", requests=0, tokens=0, missing=0))
    return dict(previous=old, constrained=concise(task), placebo=concise(task, placebo=True))


def views(task, query, response):
    require((query is None) == (response is None))
    if query is None:
        return {"plain": [], "checked": []}
    require(checked(dict(query=query)) == query)
    total, rows = response["total"], response["results"]
    require(type(total) is int and total >= 0 and type(rows) is list and len(rows) == min(total, 8))
    require(len({r["identity"] for r in rows}) == len(rows))
    for row in rows:
        require(set(row) == {"identity", "rows", "card"} and set(row["card"]) == {"title", "description"})
        require(type(row["identity"]) is str)
        require(row["rows"] is None or type(row["rows"]) is int and 0 <= row["rows"] <= d.source_score.CAP)
        require(all(type(row["card"][f]) is str and len(row["card"][f]) <= cap
                    for f, cap in (("title",180), ("description",800))))
    return {"plain": rows, "checked": gate.select(task["kind"], task["scope"], rows)}


def score(task, query, response, expected, provider, *, verify):
    require(type(verify) is bool)
    rows = views(task, query, response)["checked" if verify else "plain"]
    def guard(scope, card):
        require(gate.classify(task["kind"], scope, card) == "match")
    history = [d.staged.message("user", payload(task))]
    offered = None if query is None else dict(results=rows)
    return d._finish(task, query, offered, expected, provider, history, task["scope"],
                     d.lab.selection.digest(target(task)), before_read=guard if verify else None)


def verdict(pairs):
    """Within a single subject and wording, each dataset contributes exactly two paired passes."""
    require(set(pairs) in [set(s) for s in (*SUBJECTS.values(), d.native.OFFICES)])
    for row in pairs.values():
        require(len(row)==2 and all(len(p)==2 and all(type(x) is bool for x in p) for p in row))
    floor = max(sum(a[i] != b[i] for a,b in pairs.values()) for i in (0,1))
    def changes(left, right):
        return [{k for k,p in pairs.items() if tuple(p[j]) == (left,right)} for j in (0,1)]
    gains, losses = changes(False, True), changes(True, False)
    result = "inconclusive"
    for improved, lost, label in ((gains,losses,"gain"),(losses,gains,"harm")):
        if len(improved[0] & improved[1]) >= 2 and not any(lost) and min(map(len,improved)) > floor:
            result = label
    return dict(verdict=result, floor=floor, gains=list(map(len,gains)), losses=list(map(len,losses)))

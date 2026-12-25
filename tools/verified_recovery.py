"""Read-only verified recovery study on the pinned synthetic payment offices."""
from itertools import product
import random

from tools import payment_source as source
from tools import search_reformulation as sr
from tools import recovery_window as rw

d = rw.d
require = rw.require
QUESTIONS = (*rw.QUESTIONS,
             "Across all currencies, how many outgoing transfers did {} make, counting each payment once?")
STRESS = ("payments", "procurement")


def starts():
    slots = [dict(site=site, model=model, office=i, wording=w)
             for site, model, i, w in product(d.native.SITES, ("gemma", "oss"), range(8), range(3))]
    random.Random(202612211).shuffle(slots)
    return slots


def recover(task, query, first, provider):
    """Choose at most one retry. Caller dispatches only a non-null second query."""
    rw.validate(query, first)
    if first is None or first["total"]:
        return dict(method="first", q2=None, rewrite=None)
    second = rw.retry_query(query, first)
    if second is not None:
        return dict(method="rule", q2=second, rewrite=None)
    rewrite = sr.reformulate(task, query, first, provider, questions=QUESTIONS)
    return dict(method="model", q2=rewrite["query"], rewrite=rewrite)


def _checked(office, rows):
    matches = [row for row in rows if source.eligible(office, row["card"])]
    return dict(rows=matches if len(matches) == 1 else [], matches=len(matches),
                fetched=len(rows), expanded=False)


def progressive(task, query, fetch):
    """Fetch validated candidate pages on demand. Fail closed on a changed prefix."""
    require(query is not None and d.checked_query({"query": query}) == query)
    office = d.native.OFFICES[task["office"]]
    short = fetch(query, 5)
    total, rows = short["total"], short["results"]
    require(type(total) is int and total >= 0 and type(rows) is list and len(rows) == min(total, 5))
    require(len({r["identity"] for r in rows}) == len(rows))
    view = _checked(office, rows)
    if view["matches"] or total <= 5:
        return view
    full = fetch(query, 8)
    rw.validate(query, full)
    require(full["total"] == total and full["results"][:5] == rows)
    wide = _checked(office, full["results"])
    return wide | dict(expanded=True, fetched=view["fetched"] + wide["fetched"])


def windows(task, query, search):
    """Choose candidates before any read. Preserve the native order for controls."""
    rw.validate(query, search)
    office = d.native.OFFICES[task["office"]]
    rows = search["results"] if search else []
    total = search["total"] if search else 0
    views = {}
    for limit in (5, 8):
        visible = rows[:limit]
        view = _checked(office, visible)
        views["plain"+str(limit)] = view | dict(rows=visible)
        views["checked"+str(limit)] = view
    short = views["checked5"]
    expand = short["matches"] == 0 and total > 5
    views["progressive"] = (views["checked8"] | dict(expanded=True,
                            fetched=short["fetched"] + views["checked8"]["fetched"])) if expand else short.copy()
    views["progressive"]["conflict"] = short["matches"] == 1 and views["checked8"]["matches"] > 1
    return views


def verify(office, card):
    """Recheck the selected public evidence just before releasing a count."""
    require(source.eligible(office, card))


def continuation(task, query, view, expected, provider, *, checked):
    rows = view["rows"]
    require(type(checked) is bool)
    if checked:
        require(len(rows) <= 1 and (len(rows) == 1) == (view["matches"] == 1))
        for row in rows:
            verify(d.native.OFFICES[task["office"]], row["card"])
    response = dict(results=rows) if query is not None else None
    return d.complete(task, query, response, expected, provider, questions=QUESTIONS,
                      before_read=verify if checked else None)


def window_evidence(short, full, site):
    """Validate the true native five-result response against the eight-result prefix."""
    count, ids = d.native.parse(site, full)
    require(type(short) is dict)
    if site == "ckan":
        require(short.get("success") is True and type(short.get("result")) is dict)
        total = short["result"]["count"]
        records = short["result"]["results"]
        full_rows = full["result"]["results"]
    else:
        total = short["total"]
        if type(total) is str and total.isascii() and total.isdecimal() and len(total) <= 10:
            total = int(total)
        records = short["results"]
        full_rows = full["results"]
    require(type(total) is int and total == count)
    if type(records) is dict:
        require(site == "dkan" and list(records) == ["dkan_dataset/"+i for i in ids[:5]])
        records = list(records.values())
    if type(full_rows) is dict:
        full_rows = list(full_rows.values())
    require(type(records) is list and len(records) == min(count, 5))
    for a, b in zip(records, full_rows[:5], strict=True):
        require(type(a) is dict)
        fields = (("id", "title", "notes", "private", "state") if site == "ckan"
                  else ("identifier", "title", "description"))
        require(all(a.get(f) == b.get(f) and type(a.get(f)) is type(b.get(f)) for f in fields))


def contrast(pairs):
    """Each of eight offices contributes two same-question matched passes."""
    require(set(pairs) == set(range(8)))
    for row in pairs.values():
        require(len(row) == 2 and all(len(p) == 2 and all(type(v) is bool for v in p) for p in row))
    floor = max(sum(a[i] != b[i] for a, b in pairs.values()) for i in (0, 1))
    gains = [{k for k, x in pairs.items() if tuple(x[j]) == (False, True)} for j in (0, 1)]
    losses = [{k for k, x in pairs.items() if tuple(x[j]) == (True, False)} for j in (0, 1)]
    verdict = "inconclusive"
    for yes, no, label in ((gains, losses, "gain"), (losses, gains, "harm")):
        if not any(no) and len(yes[0] & yes[1]) >= 2 and min(map(len, yes)) > floor:
            verdict = label
    return dict(decision=verdict, floor=floor, gains=list(map(len, gains)), losses=list(map(len, losses)))

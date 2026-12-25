"""Matched automatic search recovery and result windows for local payment fixtures."""
from itertools import product

from opendata_agent_check.aggregates import require
from tools import description_discovery as d

QUESTIONS = (d.QUESTIONS[0],
             "Counting every disbursement separately, how many payments did {} issue in total across currencies?")
BROAD = ("payment transactions", "payments")
ARMS = {"dkan": ("original", "recovered", "edited"),
        "ckan": ("own5", "own8", "broad5", "broad8")}


def schedule(site):
    """Adjacent matched conditions per start. Second pass mirrors the first."""
    arms = ARMS[site]
    slots = []
    for n, task in enumerate(d.starts(site)):
        for arm in arms[::1 if n % 2 == 0 else -1]:
            slots.append(dict(**task, arm=arm))
    for trial in slots:
        yield trial | {"repeat": False}
    for trial in reversed(slots):
        yield trial | {"repeat": True}


def validate(query, search):
    require((query is None) == (search is None))
    if query is None:
        return
    require(d.checked_query({"query": query}) == query)
    require(type(search) is dict and set(search) == {"results", "total"})
    total = search["total"]
    require(type(total) is int and total >= 0)
    rows = search["results"]
    require(type(rows) is list and len(rows) == min(total, 8))
    require(all(type(r) is dict and set(r) == {"identity", "rows", "card"} and type(r["identity"]) is str for r in rows))
    require(len({r["identity"] for r in rows}) == len(rows))


def retry_query(query, original):
    """A single deterministic retry is available only on an empty first result."""
    validate(query, original)
    if not original or original["total"] != 0:
        return None
    words = ["transaction" if word.lower() == "transactions" else word for word in query.split()]
    updated = " ".join(words)
    if updated != query:
        return d.checked_query({"query": updated})
    return None


def evaluate(task, query, search, expected, provider, *, second=None):
    """Return a fresh score, or None to reuse the original DKAN outcome."""
    site, arm = task["site"], task["arm"]
    require(arm in ARMS[site])
    validate(query, search)
    retry = None
    if arm == "recovered":
        retry = retry_query(query, search)
        validate(retry, second)
        if retry is None:
            return None
        search = second
    else:
        require(second is None)
    if site == "ckan":
        if arm.startswith("broad"):
            require(query == BROAD[task["wording"]])
        if search is not None:
            search = search | {"results": search["results"][:int(arm[-1])]}
    result = d.complete(task, query, search, expected, provider, questions=QUESTIONS, retry=retry)
    return result | dict(retried=retry is not None, searches=int(query is not None)+int(retry is not None))


def contrast(pairs, offices):
    """Compare two complete policies. A pair is ((left1, right1), (left2, right2))."""
    require(set(offices) in (set(d.EDITED), set(range(8))-set(d.EDITED), set(range(8))))
    require(set(pairs) == set(product(offices, (0, 1))))
    for passes in pairs.values():
        require(len(passes) == 2 and all(len(p) == 2 and all(type(v) is bool for v in p) for p in passes))
    floor = max(sum(a[i] != b[i] for a, b in pairs.values()) for i in (0, 1))
    gains, losses, room = [], [], []
    for j in (0, 1):
        gains.append({k for k, p in pairs.items() if tuple(p[j]) == (False, True)})
        losses.append({k for k, p in pairs.items() if tuple(p[j]) == (True, False)})
        room.append(len({k[0] for k, p in pairs.items() if not p[j][0]}))
    decision = "inconclusive"
    for positive, negative, label in ((gains, losses, "gain"), (losses, gains, "harm")):
        common = positive[0] & positive[1]
        if (len({k[0] for k in common}) >= 2 and not any(negative)
                and all(len(s) > floor for s in positive)):
            decision = label
    return dict(decision=decision, floor=floor, gainRoom=room,
                gains=list(map(len, gains)), losses=list(map(len, losses)))


def resolve(site, records):
    """Match the frozen schedule before copying any unchanged recovery outcome."""
    index = {}
    for task, row in zip(schedule(site), records, strict=True):
        require(all(type(row[k]) is type(v) and row[k] == v for k, v in task.items()))
        if row.get("reuse"):
            require(task["arm"] == "recovered" and set(row) == set(task) | {"reuse"} and row["reuse"] is True)
        else:
            require(type(row["supported"]) is bool and row["retried"] is (task["arm"] == "recovered"))
        key = tuple(task[k] for k in ("model", "office", "wording", "repeat", "arm"))
        index[key] = row
    for key, row in index.items():
        if row.get("reuse"):
            original = index[key[:-1] + ("original",)]
            index[key] = original | row
    return index

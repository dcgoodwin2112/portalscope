"""Paired estimands for the two local grant studies. Inputs are normalized private counters."""
from collections import Counter, defaultdict
from fractions import Fraction

from opendata_agent_check.aggregates import require
from opendata_agent_check.tasks.record import COMPLETED
from opendata_agent_check.workspace.targets import STATES
from tools.grant_boundary import EXTREMES, position


def first_hundred(page):
    """A fully retained, unfiltered first page with an explicit zero offset."""
    return (page.get("scope") == "page" and page.get("offset") == 0
            and page.get("rows") == page.get("rows_kept") == 100
            and page.get("clipped") is False and not page.get("partial"))


def _matches(rows, expected):
    groups = defaultdict(dict)
    for row in rows:
        key = tuple(row[k] for k in ("model", "site", "method", "op", "attempt"))
        slot = row["wave"], row["arm"]
        require(slot in expected and slot not in groups[key])
        groups[key][slot] = row
    require(groups and all(set(g) == expected for g in groups.values()))
    return list(groups.values())


def _pairs(pairs, test):
    votes = Counter((bool(test(a)), bool(test(b))) for a, b in pairs)
    return dict(n=sum(votes.values()), a=votes[1, 1]+votes[1, 0], b=votes[1, 1]+votes[0, 1],
                gain=votes[1, 0], loss=votes[0, 1], ties=votes[0, 0]+votes[1, 1])


def _correct(row):
    return row["outcome"] == "correct"


def _graded(row):
    return row["outcome"] in COMPLETED and not row["other"]


def _measured(row):
    return row["target"] in STATES and not row["other"]


def _compare(pairs):
    graded = [(x, y) for x, y in pairs if _graded(x) and _graded(y)]
    return dict(scheduled=_pairs(pairs, _correct), graded=_pairs(graded, _correct))


def counts(rows):
    """Compare swapped to original, first to second, and same-copy changes."""
    groups = _matches(rows, {(w, arm) for w in "CD" for arm in ("original", "swapped")})
    out = {}
    for wave in "CD":
        pairs = [(g[wave, "swapped"], g[wave, "original"]) for g in groups]
        require(all(a["first"] != b["first"] and a["op"] == "row-count" for a, b in pairs))
        ordered = [(a, b) if a["first"] else (b, a) for a, b in pairs]
        out[wave] = dict(copy=_compare(pairs), order=_compare(ordered),
                         totals=_pairs(pairs, lambda r: r["total"] is True),
                         errors=_pairs(pairs, lambda r: r["errors"] > 0))
    for arm in ("original", "swapped"):
        repeat = [(g["D", arm], g["C", arm]) for g in groups]
        require(all(a["first"] != b["first"] for a, b in repeat))
        out[arm] = _compare(repeat)
    return out


def _early(group, wave):
    a, z = group[wave, wave+"A"], group[wave, wave+"Z"]
    op = a["op"]
    require(op in EXTREMES and a["first"] != z["first"])
    return (a, z) if position(a["arm"], op) < position(z["arm"], op) else (z, a)


def _delta(within, across):
    """Compare two paired differences on exactly the same attempts."""
    require(within["n"] == across["n"])
    n = within["n"]
    net = across["a"] - across["b"] - (within["a"] - within["b"])
    return dict(W=within, B=across, net=net,
                clears=Fraction(net, n) > Fraction(1, 12) if n >= 12 else None)


def extrema(rows):
    groups = _matches(rows, {(w, w+s) for w in "WB" for s in "AZ"})
    quads = [(_early(g, "W"), _early(g, "B")) for g in groups]
    out = {}
    for i, w in enumerate("WB"):
        pairs = [q[i] for q in quads]
        measured = [(a, b) for a, b in pairs if _measured(a) and _measured(b)]
        out[w] = dict(**_compare(pairs), row=_pairs(measured, lambda r: r["target"] == "row"),
                      value=_pairs(measured, lambda r: r["target"] in ("row", "value")))
    for key, eligible, test in (
            ("scheduled", lambda r: True, _correct), ("graded", _graded, _correct),
            ("row", _measured, lambda r: r["target"] == "row"),
            ("value", _measured, lambda r: r["target"] in ("row", "value")),
            ("hundred", lambda r: _measured(r) and r["hundred"], lambda r: r["target"] == "row"),
            ("hundred_grade", lambda r: _graded(r) and r["hundred"], _correct)):
        subset = [q for q in quads if all(eligible(r) for pair in q for r in pair)]
        out[key] = _delta(*[_pairs([q[i] for q in subset], test) for i in range(2)])
    return out

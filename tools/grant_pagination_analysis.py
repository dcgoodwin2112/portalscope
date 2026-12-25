"""Matched pagination outcomes. Supply one normalized observation per scheduled trial."""
from collections import defaultdict

from opendata_agent_check.aggregates import require
from opendata_agent_check.workspace.targets import STATES
from tools import grant_boundary_analysis as stats
from tools.grant_boundary import position


def compare(rows):
    """Pair treatment with its control before dropping unknowns or interruptions."""
    groups = defaultdict(dict)
    for row in rows:
        key = tuple(row[k] for k in ("model", "site", "arm", "method", "op", "attempt"))
        require(row["wave"] in ("on", "off") and row["wave"] not in groups[key])
        require(position(row["arm"], row["op"]) == row["location"])
        groups[key][row["wave"]] = row
    require(groups and all(set(g) == {"on", "off"} for g in groups.values()))
    pairs = [(g["on"], g["off"]) for g in groups.values()]
    require(all(a["first"] != b["first"] for a, b in pairs))
    measured = [(a, b) for a, b in pairs if stats._measured(a) and stats._measured(b)]
    clean = [(a, b) for a, b in pairs if not a["other"] and not b["other"]]
    return dict(**stats._compare(pairs),
                later=stats._pairs(clean, lambda x: x["positive"]),
                value=stats._pairs(measured, lambda x: x["target"] in ("row", "value")),
                row=stats._pairs(measured, lambda x: x["target"] == "row"),
                unknown=stats._pairs(pairs, lambda x: x["target"] not in STATES))


def controls(rows):
    """Use identical paired comparisons for both resource pairs in both waves."""
    rows = list(rows)
    keys = ("model", "site", "method", "op", "attempt")
    require(rows and all(r["arm"] in ("original", "swapped", "left", "right") for r in rows))
    existing = [r for r in rows if r["arm"] in ("original", "swapped")]
    twins = [dict(r, arm={"left": "original", "right": "swapped"}[r["arm"]])
             for r in rows if r["arm"] in ("left", "right")]
    require({tuple(r[k] for k in keys) for r in existing} == {tuple(r[k] for k in keys) for r in twins})
    fresh = stats.counts(twins)
    fresh["left"] = fresh.pop("original")
    fresh["right"] = fresh.pop("swapped")
    return dict(existing=stats.counts(existing), twins=fresh)

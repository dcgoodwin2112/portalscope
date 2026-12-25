"""Offline fixtures and fixed schedule for the local grant page-boundary replication."""
from dataclasses import replace

from opendata_agent_check.aggregates import require
from tools import grant_order

COLLECTION = "portalscope-grant-boundary-v1"
SITES = ("gem-DK", "oss-CK", "oss-DK", "gem-CK")
POSITIONS = {"W": (12, 88), "B": (95, 105)}
EXTREMES = ("minimum", "maximum")
METHODS = ("fetch", "fetch-guided", "mcp")


def position(arm, operation):
    """A uses the earlier minimum. Z exchanges the complete records."""
    require(arm in ("WA", "WZ", "BA", "BZ") and operation in EXTREMES)
    return POSITIONS[arm[0]][EXTREMES.index(operation) ^ int(arm[1] == "Z")]


def tables(site):
    base = grant_order.tables(site)["original"]
    names = ("417", "460", "420", "457")
    if site == "ckan":
        names = ("460", "417", "457", "420")
    fixtures = {}
    for arm, suffix in zip(("WA", "WZ", "BA", "BZ"), names, strict=True):
        rows = list(base.records)
        # First construct the same reference ordering for each pair.
        lo, hi = POSITIONS[arm[0]]
        rows[lo-1], rows[187] = rows[187], rows[lo-1]
        rows[hi-1], rows[87] = rows[87], rows[hi-1]
        if arm[1] == "Z":
            rows[lo-1], rows[hi-1] = rows[hi-1], rows[lo-1]
        for op, source in zip(EXTREMES, (187, 87), strict=True):
            require(rows[position(arm, op)-1] == base.records[source])
        fixtures[arm] = replace(base, slug="ps-grants-" + suffix, records=rows)
    return fixtures


def schedule():
    """Return the two count waves followed by the four position blocks per model/site."""
    blocks = []
    for wave in "CD":
        for pair in SITES:
            arms = ("swapped", "original") if pair.endswith("DK") == (wave == "C") else ("original", "swapped")
            blocks.extend(f"{pair}-{wave}-{a}" for a in arms)
    for i, pair in enumerate(SITES):
        for wave in ("WB" if i < 2 else "BW"):
            arms = "AZ" if pair.startswith("gem") == (wave == "W") else "ZA"
            blocks.extend(f"{pair}-{wave}-{wave}{a}" for a in arms)
    return blocks

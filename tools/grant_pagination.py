"""Reproducible local pagination intervention and identical-order count controls."""
from dataclasses import replace

from tools import grant_boundary, grant_order

COLLECTION = "portalscope-count-twins-v1"


def twins(site):
    original = grant_order.tables(site)["original"]
    suffixes = ("501", "503") if site == "dkan" else ("503", "501")
    return {arm: replace(original, slug="ps-grants-"+suffix, records=[dict(r) for r in original.records])
            for arm, suffix in zip(("left", "right"), suffixes, strict=True)}


def schedule():
    pages, counts = [], []
    for i, pair in enumerate(grant_boundary.SITES):
        for arm in (("BA", "BZ") if i < 2 else ("BZ", "BA")):
            modes = ("on", "off") if (arm == "BA") == (i % 2 == 0) else ("off", "on")
            pages.extend(f"{pair}-{mode}-{arm}" for mode in modes)
    for wave in ("C", "D"):
        for i, pair in enumerate(grant_boundary.SITES):
            arms = ("original", "swapped", "left", "right")
            if i >= 2:
                arms = arms[2:] + arms[:2]
            if (i % 2 == 0) == (wave == "D"):
                arms = arms[::-1]
            counts.extend(f"{pair}-{wave}-{a}" for a in arms)
    return pages, counts

"""Neutral, create-only grant fixtures for the two disposable development sites."""
import argparse
import hashlib
import json
import random

from opendata_agent_check.adapters.base import ENUMERATION_LIMIT
from opendata_agent_check.aggregates import require
from opendata_agent_check.discovery.grant_portals import connect
from opendata_agent_check.sample import choose
from tools import fed_sample, seed_procurement
from tools.procurement_views import Table

COLLECTION = "portalscope-grant-order-v1"
ORIGINAL = "2311a2704bcf588a468e0f63b105a28634ee691f59a557f8a7cb4e8b144a29c6"


def tables(site):
    require(site in ("dkan", "ckan"))
    rows, fields = fed_sample.grants(random.Random(f"{fed_sample.SEED} grant-awards-2025"), 2025)
    require(hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest() == ORIGINAL)
    amounts = [int(r["amount_usd"]) for r in rows]
    require(amounts[87] == max(amounts) and amounts[187] == min(amounts))
    require(amounts.count(max(amounts)) == amounts.count(min(amounts)) == 1)
    swapped = rows.copy()
    swapped[87], swapped[187] = swapped[187], swapped[87]
    names = ("ps-grants-317", "ps-grants-321")
    if site == "ckan":
        names = names[::-1]
    notes = {field["name"]: field["description"] for field in fields}
    return {arm: Table(name, "Grant awards, fiscal year 2025 (CSV)",
                       "Synthetic grant awards for local evaluation. Amounts in whole US dollars.", notes, records)
            for arm, name, records in zip(("original", "swapped"), names, (rows, swapped), strict=True)}


def create(site, *, boundary=False, twins=False):
    from tools import grant_pagination
    require(type(twins) is bool and not (twins and boundary))
    from tools import grant_boundary
    require(site in ("dkan", "ckan") and type(boundary) is bool)
    seed_procurement.local_admin()
    seed_procurement.check_project(site)
    found = connect(site).enumerate()
    require(found.ok and not found.value.truncated and not found.value.skipped)
    before = set(found.value.handles)
    fixtures = grant_pagination.twins(site) if twins else grant_boundary.tables(site) if boundary else tables(site)
    additions = {("dataset-" if site == "dkan" else "") + t.slug for t in fixtures.values()}
    require(not additions.intersection(before) and len(before | additions) < ENUMERATION_LIMIT)
    for size, seed in ((20, ()), (18, ("1",))):
        require(choose(before, size, *seed) == choose(before | additions, size, *seed))
    # The existing local seeders also refuse hidden collisions and nonempty DKAN queues.
    prefix = "grant-boundary-" if boundary else "grant-order-"
    if twins:
        prefix = "grant-twins-"
    (seed_procurement.dkan if site == "dkan" else seed_procurement.ckan)(prefix + site)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--create-local", required=True, choices=("dkan", "ckan"))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--twins", action="store_true", help="Create only two identical-order count controls")
    group.add_argument("--boundary", action="store_true", help="Create only the four page-boundary copies")
    args = parser.parse_args()
    create(args.create_local, boundary=args.boundary, twins=args.twins)

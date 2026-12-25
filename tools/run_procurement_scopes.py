"""Compare four independent procurement menus across identical guided trials."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os

from opendata_agent_check.aggregates import ORIGINS, require
from tools import run_procurement as study

ARMS = tuple(study.SCOPE_ROOTS)
ROOTS = study.SCOPE_ROOTS


def schedule():
    # Across the 12 ledger/model blocks every pairing occurs four times.
    # Each arm goes first six times. Both sites see the same question order.
    for i, (case, (ledger, n)) in enumerate(study.rounds.RUNS.items()):
        models = list(study.MODELS)
        if (ledger == "maple") == (n % 2 == 1):
            models.reverse()
        for j, model in enumerate(models):
            pair = (ARMS[0], ARMS[1 + (i + j) % 3])
            other = tuple(a for a in ARMS if a not in pair)
            for arms in ((pair, other) if (i + j) % 2 else (other, pair)):
                yield case, model, arms


def transfer_schedule():
    """Each pairing twice per model, once first and once second."""
    for i, case in enumerate(study.rounds.TRANSFER_RUNS):
        models = tuple(study.MODELS)
        if i % 2:
            models = models[::-1]
        for model in models:
            first = (ARMS[0], ARMS[1 + i % 3])
            second = tuple(a for a in ARMS if a not in first)
            if (i >= 3) ^ (model == "oss"):
                first, second = second, first
            yield case, model, first
            yield case, model, second


def glossary_schedule():
    # Both arms run together at both sites, alternating which gets submitted first.
    for i, case in enumerate(study.rounds.TRANSFER_RUNS):
        models = tuple(study.MODELS)
        arms = tuple(study.LENGTH_ROOTS)
        reverse = (i + i//2) % 2
        for model in (models if reverse else models[::-1]):
            yield case, model, arms if reverse ^ (model == "oss") else arms[::-1]


def check_stores(roots):
    for arm, root in roots.items():
        require(root.name == arm and root.absolute() == root.resolve())
        require(all(not (root/site).is_symlink() for site in ORIGINS))
    require(len({root.resolve() for root in roots.values()}) == len(roots))


def prepare(roots=ROOTS, runs=study.rounds.RUNS):
    check_stores(roots)
    tables = {}
    for arm, root in roots.items():
        root.mkdir(parents=True, exist_ok=True)
        print("Previewing", arm, flush=True)
        for site in ORIGINS:
            actual = study.prepare(site, annual=True, root=root)
            require(tables.setdefault(site, actual) == actual)
            study.preflight(site, actual, root)
    for site in ORIGINS:
        for case in runs:
            revisions = [json.loads((root/f"{site}-{case}.json").read_text()) for root in roots.values()]
            require(all(r["ids"] == revisions[0]["ids"] and r["table"] == revisions[0]["table"]
                        for r in revisions))
    return tables


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--run-local-models", action="store_true")
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--glossaries", action="store_true", help="Fresh full and brief rules on Birch and Willow")
    variants.add_argument("--transfer", action="store_true", help="Use Birch and Willow in new, independent stores")
    opts = parser.parse_args()
    roots = study.LENGTH_ROOTS if opts.glossaries else study.TRANSFER_ROOTS if opts.transfer else ROOTS
    runs = study.rounds.TRANSFER_RUNS if opts.transfer or opts.glossaries else study.rounds.RUNS
    tables = prepare(roots, runs)
    print(f"Previewed {len(roots)} independent arms of 336 guided trials each.", flush=True)
    if opts.run_local_models:
        with ThreadPoolExecutor(max_workers=4) as pool:
            batches = glossary_schedule() if opts.glossaries else transfer_schedule() if opts.transfer else schedule()
            for case, name, arms in batches:
                print("Running", case, name, *arms, flush=True)
                jobs = [pool.submit(study.run, site, case, name, data, roots[arm])
                        for arm in arms for site, data in tables.items()]
                for job in jobs:
                    job.result()


if __name__ == "__main__":
    main()

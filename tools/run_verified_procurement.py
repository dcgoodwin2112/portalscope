"""Repeat the annual design, alternating independent controls and verified operations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os

from tools import run_procurement as study
from opendata_agent_check.aggregates import ORIGINS, require

ROOTS = (study.CONTROL_ROOT, study.VERIFIED_ROOT)


def schedule():
    for case, (ledger, n) in study.rounds.RUNS.items():
        models = list(study.MODELS)
        if (ledger == "maple") == (n % 2 == 1):
            models.reverse()
        for name in models:
            for root in (ROOTS if (name == "gemma") ^ (ledger == "maple") ^ (n == 2) else ROOTS[::-1]):
                yield case, name, root


def prepare():
    tables = {}
    for root in ROOTS:
        root.mkdir(parents=True, exist_ok=True)
        for site in ORIGINS:
            actual = study.prepare(site, annual=True, root=root)
            require(tables.setdefault(site, actual) == actual)
            study.preflight(site, actual, root)
    for site in ORIGINS:
        for case in study.rounds.RUNS:
            control, treatment = [json.loads((root/f"{site}-{case}.json").read_text()) for root in ROOTS]
            require(control["ids"] == treatment["ids"] and control["table"] == treatment["table"])
    return tables


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-local-models", action="store_true")
    opts = parser.parse_args()
    tables = prepare()
    print("Previewed two independent arms of 336 guided trials each.", flush=True)
    if opts.run_local_models:
        with ThreadPoolExecutor(max_workers=2) as pool:
            for case, name, root in schedule():
                print("Menu" if root == study.VERIFIED_ROOT else "Control", case, name, flush=True)
                jobs = [pool.submit(study.run, site, case, name, data, root) for site, data in tables.items()]
                for job in jobs:
                    job.result()


if __name__ == "__main__":
    main()

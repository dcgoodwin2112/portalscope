"""One fixed calibration on invented contracts and service requests. No held-out trials."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from tools import catalogue_cases as cases, catalogue_functions as f

VERSION = "catalogue-calibration/1"
FROZEN = "fe851f65cbbf1d0aa016fe2081f81ba73d41d87539da1a9d34a73b5eba16553d"


def setup(environment):
    if cases.freeze() != FROZEN or cases.CALIBRATION != ("contracts","requests"):
        raise ValueError("Calibration inputs changed.")
    fixtures = cases.cases(cases.CALIBRATION)
    slots = f.schedule(fixtures)
    if len(slots) != 32 or set(s["case"] for s in slots) != set(cases.CALIBRATION):
        raise ValueError("Wrong calibration schedule.")
    parent = f.preview(environment)
    digest = f.q.selection.digest([parent,VERSION,FROZEN,slots,hashlib.sha256(Path(__file__).read_bytes()).hexdigest()])
    return fixtures,slots,parent | dict(version=VERSION,consent=digest,cases=list(fixtures),
                                        trials=len(slots),maxRequests=3*len(slots))


def evaluate(rows,slots):
    groups = f.q.summary(rows,slots)["groups"]
    for g in groups:
        if g["decision"] != "incomplete":
            g["decision"] = ("insufficient reads" if g["read"] < 6 else
                             "low" if g["source"] < 3 else "ceiling" if g["source"] > 6 else "in range")
        g["byCase"] = {}
        for case in cases.CALIBRATION:
            sub = [r for r in rows if r["case"]==case and r["site"]==g["site"] and r["model"]==g["model"]]
            g["byCase"][case] = {k:sum(r[k] for r in sub) for k in ("read","source","factual","supported")}
    return dict(groups=groups,advance=len(groups)==4 and all(g["decision"]=="in range" for g in groups))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consent")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    fixtures,slots,plan = setup(f.q.installation())
    if args.consent is None and args.out is None:
        print(json.dumps(plan, indent=2))
        return
    if args.consent != plan["consent"] or not args.out:
        parser.error("Preview first and supply matching --consent and a new --out file.")
    rows = []
    with open(args.out,"x",encoding="utf-8",opener=lambda p,flags: os.open(p,flags,0o600)) as stream:
        def emit(data):
            print(json.dumps(data),file=stream,flush=True)
        emit(dict(plan=plan))
        for slot in slots:
            row = f.trial(slot,fixtures,f.local_model(slot))
            emit(row)
            rows.append(row)
            if row["error"]:
                break
        if plan["installation"] != f.q.installation():
            emit(dict(excluded="installation-changed"))
            raise SystemExit("Installation changed. Exclude this run.")
        result = evaluate(rows,slots)
        emit(result)
        print(json.dumps(result,indent=2))
        if any(r["error"] for r in rows):
            raise SystemExit("Incomplete schedule. No retries.")


if __name__ == "__main__":
    main()

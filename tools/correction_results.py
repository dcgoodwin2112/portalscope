"""Replay only frozen, aggregate-safe study flags. Needs no portals or model runtime."""
import csv
from collections import defaultdict
import json
from pathlib import Path

from tools import query_correction as study

ARMS = ("stop", "corrected", "template")
REASONS = {"valid", "shape", "size", "syntax", "spacing", "operator", "number", "other", "length", "action"}
ROOT = Path(__file__).resolve().parents[1] / "phases"


def summarize(rows, *, confirmation=False):
    slots = study.confirmation() if confirmation else study.schedule()
    groups = defaultdict(list)
    for row, (task, j, prior, _) in zip(rows, slots, strict=True):
        kind = row["kind"] if confirmation else "contracts"
        study.require(kind == task["kind"] and row["run"] == str(j+1)
                      and row["replay"] == str(prior))
        study.require(all(row[k] == str(task[k]) for k in ("site","model","scope","wording")))
        invalid = row["state"] == "invalid"
        study.require(row["state"] in ("empty", "nonempty", "invalid"))
        study.require((row["initial"] != "valid") == invalid and (row["correction"] != "none") == invalid)
        study.require((row["initial"] == "prior") == prior)
        study.require(all(row[k] in ("S","I","W","B","M") for k in ARMS))
        study.require((row["stop"] == "I") == invalid)
        study.require(row["initial"] in REASONS | {"prior"} and row["correction"] in REASONS | {"none"})
        study.require(row["template"] != "I")
        if invalid:
            study.require((row["corrected"] == "I") == (row["correction"] != "valid"))
        else:
            study.require(len({row[k] for k in ARMS}) == 1)
        groups[row["site"], row["model"], kind, int(row["wording"]), prior].append(row)
    summary = []
    for (site, model, kind, wording, prior), cases in sorted(groups.items()):
        result = dict(site=site, model=model, kind=kind, wording=wording, prior=prior)
        for j in ("1","2"):
            sample = [r for r in cases if r["run"] == j]
            result[j] = dict(n=len(sample), invalid=sum(r["state"] == "invalid" for r in sample),
                             **{a:sum(r[a]=="S" for r in sample) for a in ARMS})
        for arm in ARMS[1:]:
            if prior:
                result[arm] = "selected replay"
                continue
            pairs = defaultdict(list)
            for r in cases:
                pairs[r["scope"]].append((r["stop"]=="S",r[arm]=="S"))
            result[arm] = study.st.verdict(pairs)["verdict"]
        summary.append(result)
    return summary


def replay():
    for name, extra in (("correction",False), ("confirmation",True)):
        with (ROOT / f"query-{name}.csv").open(newline="",encoding="utf-8") as f:
            yield from summarize(csv.DictReader(f),confirmation=extra)


if __name__ == "__main__":
    print(json.dumps(list(replay()),indent=2))

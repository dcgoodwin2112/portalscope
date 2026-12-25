"""Offline, no model or portal calls. Replay the 288 private results without printing replies."""
import json
from pathlib import Path

from opendata_agent_check.aggregates import require, unique
from tools.grant_benchmark import CASES, generate, grade, unpack
from tools.run_grants import schedule

ROOT = Path("private/observatory/six-grants-v1")
METRICS = ("finished", "lookup_first", "delivered", "metadata", "counts", "complete", "calculation",
           "case_insensitive", "passed", "format", "retry", "first_pass")


def normalized(text, rows):
    """Sensitivity check only. Ignore ASCII case in operation names, leave field names alone."""
    block = unpack(text)[1]
    calc = block.get("calculation")
    if isinstance(calc, dict) and isinstance(calc.get("operation"), str) and calc["operation"].isascii():
        calc["operation"] = calc["operation"].lower()
    return grade(json.dumps(block), rows, False)["calculation"]


def replay(item, job):
    require(all(type(item[k]) is type(v) and item[k] == v for k, v in job.items()))
    rows = generate(job["case"])
    calls, answers = item["calls"], item["answers"]
    require(isinstance(calls, list) and len(calls) <= 8)
    require(all(c in ("row_count", "distinct_count", "duplicate_amounts", "fetch") for c in calls))
    require(isinstance(answers, list) and len(answers) <= 2)
    delivered = "duplicate_amounts" in calls
    for answer in answers:
        require(type(answer["delivered"]) is bool and isinstance(answer["text"], str))
        require(not answer["delivered"] or delivered)
    if len(answers) == 2:
        require(not answers[0]["delivered"] or answers[1]["delivered"])
    finished = item["finished"]
    require(type(finished) is bool)
    if finished:
        require(item["reason"] == "manual-review" and answers and answers[-1]["delivered"] is delivered)
    text = answers[-1]["text"] if finished else ""
    score = grade(text, rows, finished and delivered)
    require(all(item["score"][k] is value for k, value in score.items()))
    first = grade(answers[0]["text"], rows, answers[0]["delivered"]) if answers else {}
    require(not first.get("passed") or (finished and len(answers) == 1))
    return dict(**job, **score, finished=finished, lookup_first=calls[:1] == ["duplicate_amounts"],
                delivered=delivered, metadata="fetch" in calls, retry=len(answers) == 2,
                case_insensitive=normalized(text, rows), first_pass=first.get("passed", False))


def collect(root=ROOT):
    results = []
    for i, job in enumerate(schedule(), 1):
        file = root / f"{i:03}.json"
        require(file.stat().st_size <= 180000)
        results.append(replay(json.loads(file.read_text(), object_pairs_hook=unique), job))
    return results


def summary(results):
    print("group arm N", *METRICS)
    for field, values in [("all", ("all",)), ("model", ("gemma", "oss")), ("site", ("ckan", "dkan")),
                          ("mode", ("fetch", "fetch-guided")), ("case", CASES)]:
        for value in values:
            for auto in (False, True):
                group = [r for r in results if r.get(field, "all") == value and r["auto"] == auto]
                print(value, "Auto" if auto else "Observe", len(group), *(sum(r[k] for r in group) for k in METRICS))


if __name__ == "__main__":
    try:
        summary(collect())
    except Exception:
        raise SystemExit("Cannot reconcile the 288 scheduled trials with the private records.") from None

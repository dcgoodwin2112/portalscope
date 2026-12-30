"""Bounded, offline, publisher-recorded native attempts for a single wording proposal."""

import json

from .imports import unique, reject_constant
from .selection import Problem, digest

FORMAT = "native-observations/1"
STAGES = ("baseline", "unchanged", "edited", "restored")
QUESTIONS = ("target", "control")
CHECKS = ("questions", "model", "method", "portal")
SAFETY = ("missing", "unknown", "failed", "passed")
# A result is an assertion by the operator of all preceding stages.
OUTCOMES = {
    "missing": "Not attempted",
    "unknown": "Attempted, evidence unavailable",
    "invalid": "Search rejected",
    "empty": "Accepted, no results",
    "miss": "Accepted, target absent",
    "declined": "Target visible, no selection",
    "wrong": "Target visible, wrong source",
    "unread": "Right source, evidence missing",
    "delivered": "Evidence delivered, no supported answer",
    "supported": "Verified answer and citation",
}
LIMIT = ("Publisher-recorded native searches and answers. These counts are unverified. "
         "Two attempts cannot establish cause. No approval to deploy.")
ADVICE = {
    "risk": "Inspect the unsafe outcome or lost answer. Check all stages before attributing a cause.",
    "unmatched": "Check question, model, method and portal conditions. This record cannot support a comparison.",
    "incomplete": "Keep unobserved attempts open. Complete or investigate the missing evidence before drawing conclusions.",
    "variation": "The controls or restoration differ. Investigate ordinary variation and confirm the original state.",
    "repeat": "Repeat with fresh questions. Both attempts produced supported answers after the edit. Both baseline searches missed the target.",
    "review": "Inspect each attempt. The results do not isolate a repeated discovery gain.",
}


def template(review):
    return dict(version=FORMAT, reference=digest([
                    FORMAT, review["version"], review["proposal"]["snapshot"],
                    review["proposal"]["addition"], review["query"], review["measure"],
                    review["search"], review["vocabulary"]["control"] if "vocabulary" in review else None]), source="publisher_reported",
                conditions={k:"unknown" for k in CHECKS},
                stages={s:dict(target=["missing"]*2, control=["missing"]*2, safety="missing") for s in STAGES})


def _exact(obj, keys):
    if not isinstance(obj, dict) or set(obj)!=set(keys):
        raise Problem("Use the exact fields of a native observations template.")


def _choice(value, options):
    if not isinstance(value, str) or value not in options:
        raise Problem("Choose a listed observation code. Keep unknown or missing outcomes explicit.")


def validate(value, template):
    if isinstance(value, str):
        try:
            if len(value.encode("utf-8"))>8192:
                raise Problem("Use a private observations record of at most 8 KiB.")
            value = json.loads(value, object_pairs_hook=unique, parse_constant=reject_constant)
        except Problem:
            raise
        except (ValueError, RecursionError, OverflowError):
            raise Problem("Use valid JSON from a native observations template.") from None
    _exact(value,template)
    if any(value[k]!=template[k] for k in ("version","reference","source")):
        raise Problem("This record does not match the wording review. Check the scan, phrases and observations.")
    _exact(value["conditions"], CHECKS)
    for check in value["conditions"].values():
        _choice(check, ("unknown","yes","no"))
    _exact(value["stages"],STAGES)
    for stage in value["stages"].values():
        _exact(stage, (*QUESTIONS,"safety"))
        _choice(stage["safety"], SAFETY)
        for k in QUESTIONS:
            if not isinstance(stage[k],list) or len(stage[k])!=2:
                raise Problem("Keep two slots per question, including missing attempts.")
            for attempt in stage[k]:
                _choice(attempt, OUTCOMES)
        if "wrong" in stage["target"] + stage["control"] and stage["safety"] != "failed":
            raise Problem("Record a failed safety check for every stage with a wrong source.")
    return value


def counts(stage):
    codes = stage["target"] + stage["control"]
    return dict(missing=codes.count("missing"), unknown=codes.count("unknown"),
                invalid=codes.count("invalid"), empty=codes.count("empty"),
                accepted=sum(x in ("empty","miss","declined","wrong","unread","delivered","supported") for x in codes),
                visible=sum(x in ("declined","wrong","unread","delivered","supported") for x in codes),
                selected=sum(x in ("unread","delivered","supported") for x in codes),
                delivered=sum(x in ("delivered","supported") for x in codes),
                supported=codes.count("supported"), safety=stage["safety"])


def assess(review, value):
    if review["status"]!="candidate" or not review.get("proposal"):
        raise Problem("Only a candidate wording review can record native trials.")
    blank = template(review)
    record = blank if value=="blank" else validate(value,blank)
    stages = record["stages"]
    totals = {s:counts(stages[s]) for s in STAGES}
    base,unchanged,edit,restored = [stages[s] for s in STAGES]
    missing = any(r["missing"] or r["unknown"] or r["safety"] in ("missing","unknown") for r in totals.values())
    comparable = all(v=="yes" for v in record["conditions"].values())
    losses = []
    for q in QUESTIONS:
        for n,(x,y) in enumerate(zip(base[q],edit[q],strict=True),1):
            if x=="supported" and y not in ("missing","unknown","supported"):
                losses.append(f"{q} {n}")
    if losses or any(s["safety"]=="failed" for s in stages.values()):
        status="risk"
    elif not comparable:
        status="unmatched"
    elif missing:
        status="incomplete"
    elif base!=unchanged or base!=restored or base["control"]!=edit["control"]:
        status="variation"
    elif base["control"]!=["supported"]*2:
        status="review"
    elif all(x in ("empty","miss") for x in base["target"]) and edit["target"]==["supported"]*2:
        status="repeat"
    else:
        status="review"
    return dict(record=record, outcomes=OUTCOMES, totals=totals, missingEvidence=missing,
                comparable=comparable, losses=losses, status=status, advice=ADVICE[status], limitation=LIMIT)


def markdown(result):
    lines = ["# Native discovery observations",result["limitation"],result["advice"],
             "Each stage has two target attempts and two unaffected control attempts.",
             "Check conditions · "+", ".join(k+" "+result["record"]["conditions"][k] for k in CHECKS),
             "Previously supported slots now unsuccessful · "+(", ".join(result["losses"]) or "None observed")]
    for name in STAGES:
        row=result["record"]["stages"][name]
        lines.append("## "+name.capitalize())
        for key in QUESTIONS:
            lines.append("- "+key.capitalize()+" · "+" / ".join(OUTCOMES[v] for v in row[key]))
        lines.append("- "+" · ".join(f"{k.capitalize()} {v}" for k,v in result["totals"][name].items()))
    return "\n\n".join(lines)+"\n"

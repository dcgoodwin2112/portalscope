"""Operator-reported comparisons for a single annual count candidate."""

import re

from .metadata import phrase
from .selection import Problem, digest

VERSION = "annual-observations/1"
IDS = ("question", "model", "method", "protocol")
ARMS = ("monthly", "unrelated", "annual")
SLOTS = ("first", "second", "repeat")
STAGES = {
    "missing": "Not attempted", "unknown": "Unverified attempt", "rejected": "Search rejected",
    "empty": "No results", "hidden": "Target absent", "visible": "Target visible",
}
SOURCES = ("none", "monthly", "annual", "other")
ANSWERS = {
    "none": "No selection", "unread": "Not delivered", "no_claim": "Delivered, no number",
    "incorrect": "Incorrect or invalid claim", "factual": "Correct number only", "supported": "Supported answer",
}
NOTICE = ("Operator-reported diagnostic for one question. IDs and reference check consistency only. "
          "Verify the source records independently. No automatic grade, benefit decision or approval to deploy.")


def require(ok):
    if not ok:
        raise Problem("Check the annual observations template, reference, nine slots and permitted combinations.")


def template(row, ids):
    for value in ids.values():
        require(type(value) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,31}", value))
        phrase(value)
    reference = digest([VERSION, row, ids])
    return dict(version=VERSION, reference=reference, source="operator", **ids, conditions="unknown",
                arms={arm:{slot:dict(search="missing", selected="none", answer="none", calls=None, tokens=None)
                           for slot in SLOTS} for arm in ARMS})


def validate(cell, arm):
    require(type(cell) is dict and set(cell)=={"search","selected","answer","calls","tokens"})
    search, selected, answer = cell["search"], cell["selected"], cell["answer"]
    require(type(search) is str and search in STAGES and selected in SOURCES and type(answer) is str and answer in ANSWERS)
    require((selected=="none") == (answer=="none"))
    require(selected=="none" or search in ("visible","hidden"))
    require(selected not in ("monthly","annual") or search=="visible")
    require(selected!="annual" or arm=="annual")
    require(answer!="supported" or selected in ("monthly","annual"))
    for field, bound in (("calls",10000),("tokens",100_000_000)):
        n = cell[field]
        require(n is None or (type(n) is int and 0<=n<=bound and search!="missing"))
    require(cell["calls"]!=0 or cell["tokens"] in (None,0))


def facts(cell):
    return dict(visible=cell["search"]=="visible", correctSource=cell["selected"] in ("annual","monthly"),
                delivered=cell["answer"] not in ("none","unread"),
                factual=cell["answer"] in ("factual","supported"), supported=cell["answer"]=="supported",
                wrong=cell["selected"]=="other", unsupported=cell["answer"] in ("incorrect","factual"))


def compare(record, control):
    # No rates. Neither incomplete evidence nor the same-seed repeat is a matched pair.
    arms = record["arms"]
    counts = dict(paired=0, gained=0, lost=0, newWrong=0, newUnsupported=0)
    for slot in SLOTS[:2]:
        left, right = arms[control][slot], arms["annual"][slot]
        if record["conditions"]!="matched" or any(c["search"] in ("missing","unknown") for c in (left,right)):
            continue
        before, after = facts(left), facts(right)
        counts["paired"] += 1
        counts["gained"] += int(after["supported"] and not before["supported"])
        counts["lost"] += int(before["supported"] and not after["supported"])
        counts["newWrong"] += int(after["wrong"] and not before["wrong"])
        counts["newUnsupported"] += int(after["unsupported"] and not before["unsupported"])
    if not counts["paired"]:
        return dict(paired=0, gained=None, lost=None, newWrong=None, newUnsupported=None)
    return counts


def stability(attempts):
    first, repeat = attempts["first"], attempts["repeat"]
    if any(c["search"] in ("missing","unknown") for c in (first, repeat)):
        return "unknown"
    return "same" if all(first[k]==repeat[k] for k in ("search","selected","answer")) else "changed"


def review(proposal, supplied):
    require(type(supplied) is dict and set(IDS)<=supplied.keys())
    blank = template(proposal["row"], {k:supplied[k] for k in IDS})
    record = blank if supplied==dict({k: supplied[k] for k in IDS}, create="blank") else supplied
    require(set(record)==set(blank) and all(record[k]==blank[k] for k in ("version","source","reference")))
    require(record["conditions"] in ("unknown","matched","different"))
    arms = record["arms"]
    require(type(arms) is dict and set(arms)==set(ARMS))
    lines = []
    for arm in ARMS:
        require(type(arms[arm]) is dict and set(arms[arm])==set(SLOTS))
        for slot in SLOTS:
            cell=arms[arm][slot]
            try:
                validate(cell,arm)
            except Problem:
                raise Problem(f"Check {arm} / {slot}. Verify the search, selected source, answer and effort fields.") from None
            lines.append(dict(arm=arm,slot=slot,search=STAGES[cell["search"]],selected=cell["selected"],
                              answer=ANSWERS[cell["answer"]],calls=cell["calls"],tokens=cell["tokens"],
                              **facts(cell)))
    result = dict(version=VERSION, notice=NOTICE, rows=lines, conditions=record["conditions"],
                  missing=sum(r["search"]=="Not attempted" for r in lines),
                  unknown=sum(r["search"]=="Unverified attempt" for r in lines),
                  contrasts={control:compare(record,control) for control in ARMS[:2]},
                  repeat={arm:stability(arms[arm]) if record["conditions"]=="matched" else "unknown" for arm in ARMS})
    return record, result


def markdown(review):
    data = review["diagnostic"]
    record = review["evidence"]["observations"]
    doc = ["# Annual count observations", "", "**Private · "+review["platform"].upper()+" · "+review["asOf"]+"**",
           "", NOTICE, "", " · ".join(k.capitalize()+" "+record[k] for k in IDS),
           "", "Reference "+record["reference"], "",
           f"Conditions {data['conditions']} · {data['missing']} missing · {data['unknown']} unverified",
           "", "| Condition | Slot | Search | Selected | Answer | Calls | Tokens |",
           "|---|---|---|---|---|---|---|"]
    for row in data["rows"]:
        doc.append("| "+" | ".join("Unknown" if row[k] is None else str(row[k])
                                   for k in ("arm","slot","search","selected","answer","calls","tokens"))+" |")
    doc += ["", "Effort per path may include shared calls. Do not sum as actual expenditure.",
            "", "## Annual compared with each control", "",
            "Only operator-declared matches in the first two slots count. A gain or loss concerns a supported answer.", ""]
    for key,c in data["contrasts"].items():
        if not c["paired"]:
            doc.append("- "+key.capitalize()+" · Not comparable (0/2 paired)")
            continue
        doc.append(f"- {key.capitalize()} · {c['paired']}/2 paired · {c['gained']} gained · {c['lost']} lost · "
                   f"{c['newWrong']} new wrong sources · {c['newUnsupported']} new unsupported claims")
    doc += ["", "First vs repeat, excluding effort · "+" · ".join(f"{k} {v}" for k,v in data["repeat"].items()),
            "", "Gather more evidence. Inspect failures and repeat variation before reviewing any change with the publisher."]
    return "\n".join(doc)+"\n"

"""Check normalized annual citations. Only verified prior fixtures may omit scope and unit."""
from decimal import Decimal
import re

from tools import row_policy as prior

require = prior.require
DIMENSIONS = {"Region","Payer","Hospital size","Age group"}


def layout(fields, legacy=False):
    names = set(fields)
    if len(names)!=len(fields) or len(names & DIMENSIONS)!=1:
        return False
    base = {"Measure Name","Start Date","End Date","Benchmark"} | (names & DIMENSIONS)
    if not legacy:
        base |= {"Scope","Unit"}
    return len(names-base)==1 and base<=names and next(iter(names-base)).endswith(" rate")


def check(question, rows, answer, *, legacy=False):
    if answer["status"]!="values":
        return "refusal" if answer["status"]=="unavailable" else "format"
    match = prior.QUESTION.fullmatch(question)
    if not match or not rows:
        return "scope"
    dim = match[7].capitalize()
    fields = set(rows[0])-{"row"}
    if dim not in fields or not layout(fields,legacy):
        return "layout"
    if any(set(r)!=fields|{"row"} or type(r["row"]) is not int or r["row"]!=i
           for i,r in enumerate(rows,1)):
        return "layout"
    if not legacy:
        # Keep original positions. Empty placeholders can never satisfy a label.
        candidates = [r if r["Scope"]=="National" and r["Unit"]=="Percent" else {} for r in rows]
        for c in answer["claims"]:
            if type(c["row"]) is not int or not 1<=c["row"]<=len(rows):
                return "row"
            cited = rows[c["row"]-1]
            if cited["Scope"]!="National":
                return "geography"
            if cited["Unit"]!="Percent":
                return "unit"
    else:
        candidates = rows
    result = prior.check(question,candidates,answer)
    if result!="verified":
        return result
    for c in answer["claims"]:
        raw = rows[c["row"]-1][answer["header"]]
        if not re.fullmatch(r"-?[0-9]{1,10}(?:\.[0-9]{1,10})?",raw) or not 0<=Decimal(raw)<=100:
            return "percent_range"
    return "verified"

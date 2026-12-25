"""Independent vetoes on the same accepted catalogue card, before reading any rows."""
import re

from tools import cms_first_policy as first

ARMS = ("scope", "simple", "outcome", "both")
PATTERNS = {
    "readmission": r"re[- ]?admissions?|re[- ]?admitted|re[- ]?hospitali[sz]ations?",
    "mortality": r"mortality|deaths?|fatalit(?:y|ies)|died",
    "complication": r"complications?",
    "visits": r"unplanned (?:hospital )?visits?|unexpected (?:hospital )?visits?",
    "days": r"(?:excess|return) days|edac",
}


def families(text):
    return {name for name, pattern in PATTERNS.items()
            if re.search(r"\b(?:" + pattern + r")\b", text, re.I)}


def conflict(question, card):
    """A single explicit requested outcome versus only incompatible catalogue signals."""
    requested = families(question)
    offered = families(card["title"] + " " + card["description"])
    if len(requested) != 1 or not offered or not requested.isdisjoint(offered):
        return False
    if re.search(r"\b(?:with|without|excluding|except|not)\s+(?:\w+\s+)?complications?\b",
                 question, re.I):
        return False
    # Unplanned visits can include readmissions and excess return days.
    visits = {"visits", "readmission", "days"}
    if "visits" in (requested | offered) and requested <= visits and offered & visits:
        return False
    return True


def apply(arm, question, card, counts, verdict):
    first.b.require(arm in ARMS)
    if verdict != "accepted":
        return verdict, "model"
    if arm in ("simple", "both"):
        decision, reason = first.corroborate(question, card, counts, verdict)
        if decision != "accepted":
            return decision, reason
    if arm in ("outcome", "both") and conflict(question, card):
        return "mismatch", "outcome"
    return verdict, "model"

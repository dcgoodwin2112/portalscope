"""Frozen outcome agreement exception and single-term fallback for the local study."""
from tools import cms_outcome_policy as old

ARMS = ("outcome", "level", "full", "refined", "targeted")
WORDS = {"readmission": "readmissions", "mortality": "deaths", "complication": "complications",
         "visits": "visits", "days": "EDAC"}


def explicit(question, card):
    requested = old.families(question)
    return len(requested) == 1 and requested <= old.families(card["title"] + " " + card["description"])


def decide(arm, question, card, counts, fixed):
    old.first.b.require(arm in ARMS)
    if arm == "outcome":
        return old.apply("outcome", question, card, counts, fixed)
    verdict, reason = old.apply("both", question, card, counts, fixed)
    if reason == "weak_topic":
        if arm == "level":
            return old.apply("outcome", question, card, counts, fixed)
        if arm in ("refined", "targeted") and explicit(question, card):
            return "accepted", "explicit"
    return verdict, reason


def keyword(question):
    requested = old.families(question)
    if len(requested) == 1:
        return WORDS[next(iter(requested))]
    return None


def retry(question, card, initial, broad):
    """Never infer the next search term from a source, answer key or target ID."""
    if not initial or not card or not old.conflict(question, card):
        return broad, "ineligible"
    term = keyword(question)
    if not term or term.lower() == initial.lower():
        return broad, "duplicate"
    if broad and term.lower() == broad.lower():
        return broad, "same"
    return term, "replace" if broad else "missing"

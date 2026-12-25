"""Checkout-only procedure verification and balanced availability instructions."""
import re
from tools import cms_targeted_policy as prior

ARMS = ("broad", "targeted", "guard", "rescue")
PROMPTS = ("original", "explicit")
EXPLICIT = """Call answer using only evidence. Read evidence.file first.
If false, there is no local file. Return exactly the missing-file arguments below.
If true, never use no_file. Rows for a state are already filtered. Cite the exact
field and row numbers. Use plain decimal strings, including "0" for a true zero.
Use unavailable only for a missing cell in an existing file and cite the cell.
Examples of arguments only, never copy example data:
Present: {"status":"value","value":"81.73","field":"Example index","rows":[3]}
Missing cell: {"status":"unavailable","value":"","field":"Example index","rows":[2]}
Missing file: {"status":"no_file","value":"","field":"","rows":[]}"""

# Small English lexicon scoped to the frozen experiment.
PROCEDURES = ("colonoscopy", "bronchoscopy", "cataract", "shoulder", "hip", "knee",
              "appendectomy", "cholecystectomy")


def procedures(text):
    tokens = set(re.findall("[a-z]+", text.lower()))
    return {p for p in PROCEDURES if p in tokens or
            (p[:-1] + "ies" if p.endswith("y") else p + "s") in tokens}


def measures(text):
    known = prior.old.families(text)
    if re.search(r"\bfollow[ -]?up\b", text, re.I):
        known.add("followup")
    return known


def relation(question, card):
    asked = procedures(question)
    if not asked:
        return "other"
    text = card["title"] + " " + card["description"]
    listed = procedures(text)
    requested, offered = measures(question), measures(text)
    if listed and asked.isdisjoint(listed):
        return "procedure"
    if len(requested) == 1 and offered and requested.isdisjoint(offered):
        return "measurement"
    if not requested or not requested <= offered:
        return "unclear"
    if not asked <= listed:
        return "family"
    return "named"


def decide(arm, question, card, counts, fixed):
    prior.old.first.b.require(arm in ARMS)
    verdict, reason = prior.decide("level", question, card, counts, fixed)
    link = relation(question, card)
    if arm in ("guard", "rescue") and verdict == "accepted":
        if link in ("procedure", "measurement"):
            return "mismatch", link
        if link == "unclear":
            return "uncertain", link
    return verdict, reason


def keyword(question):
    if measures(question) == {"followup"}:
        return "follow"
    return prior.keyword(question)


def retry(arm, question, card, initial, broad):
    if not initial or arm == "broad":
        return broad, "standard"
    term, why = prior.retry(question, card, initial, broad)
    if arm != "rescue" or not procedures(question) or why != "ineligible":
        return term, why
    word = keyword(question)
    if not word or (card and relation(question, card) not in ("measurement", "procedure", "unclear")):
        return broad, why
    if word.lower() in (initial.lower(), (broad or "").lower()):
        return broad, "unchanged"
    return word, "conflict" if card else "empty"

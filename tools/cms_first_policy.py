"""Catalogue evidence checks and first-choice routing. No answer-key access."""
from collections import Counter
import re

from tools import cms_confirm_policy as baseline

b = baseline.b
STRICT = (
    "Call verify. Check whether this source covers the requested measure AND population. "
    "A specific listed measure or a clearly matching measurement family is evidence. "
    "A shared setting, disease or procedure alone is insufficient. Different outcomes for "
    "the same condition or a restricted facility type for an all-facility request are "
    "mismatches. Compare the aggregation level in the title to the question. A named "
    "state needs a state series. A national result needs national data. Mentions of "
    "national benchmarks do not change a state series into a national one. "
    "Use mismatch on a conflict, uncertain for insufficient evidence. "
    "Ignore file presence and whether any value is available."
)
# Exclude context, answer format and calendar words from topic corroboration.
IGNORE = frozenset("""
about after among and are average better between care count data dataset days did during
ending exceed for from had health hospital hospitals how into july june many measure
measures medical month national nationally number of or outpatient patient patients per
percentage period quality rate rates rated ratio report reported result results same score
scores state states than that the their through time total use value was were what which
wide with worse year
""".split())


def keywords(text):
    words = set(re.findall(r"[a-z]{3,}", text.lower())) - IGNORE
    return {w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith(("ss", "is", "us"))
            else w for w in words} - IGNORE


def subject(card):
    return keywords(card["title"] + " " + card["description"])


def frequencies(entries):
    return Counter(word for card in entries.values() for word in subject(card))


STATES = frozenset("""
AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ
NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY
""".split())


def level(question):
    state = bool(STATES.intersection(re.findall(r"\(([A-Z]{2})\)", question)))
    national = bool(re.search(r"\bnational(?:ly)?\b", question, re.I))
    if state == national:
        return None
    return "State" if state else "National"


def corroborate(question, card, counts, verdict):
    """Only narrow acceptance. Use the explicit scope markers of this frozen collection."""
    if verdict != "accepted":
        return verdict, "model"
    requested = level(question)
    scope = re.search(r" - (?:by )?(State|National)$", card["title"])
    if not requested or not scope:
        return "uncertain", "unknown_level"
    if scope[1] != requested:
        return "mismatch", "level"
    overlap = keywords(question) & subject(card)
    if len(overlap) < 2 and not any(0 < counts[w] <= 2 for w in overlap):
        return "uncertain", "weak_topic"
    return verdict, "corroborated"


def verify(calls, context, model, task, card, counts, strict):
    candidate = {k: card[k] for k in ("title", "description")}
    prompt = STRICT if strict else baseline.SCOPE
    key = [context, prompt, candidate]

    def request():
        args, cost = b.ask(model, task, prompt, baseline.prior.VERIFY, candidate=candidate)
        return baseline.prior.decision(args), cost

    def repair():
        b.require(prompt.count("Call verify") == 1)
        text = prompt.replace("Call verify", "Use the criteria below") + baseline.FIX
        args, cost = b.ask(model, task, text, baseline.REPAIR, candidate=candidate)
        return baseline.repaired(args), cost

    raw = calls.use("verify", key, request)
    b.require(raw in ("accepted", "mismatch", "invalid", "uncertain"))
    fixed = baseline.checked(raw, lambda: calls.use("fix", key, repair))
    b.require(fixed in ("accepted", "mismatch", "invalid", "uncertain"))
    verdict, reason = corroborate(task.question, candidate, counts, fixed) if strict else (fixed, "model")
    return dict(raw=raw, fixed=fixed, verdict=verdict, reason=reason)


def route(first, last, evaluate, adaptive):
    """Return evaluated attempts, in policy order. A decline is never a verified hit."""
    if first == last:
        return [evaluate("first")]
    if not adaptive or not first:
        return [evaluate("final")]
    attempt = evaluate("first")
    if attempt["verdict"] == "accepted" or not last:
        return [attempt]
    return [attempt, evaluate("final")]

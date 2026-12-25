"""Public card evidence for the synthetic, all-currency payment question."""
import re


def evidence(office, title, description):
    """Check a declared scope. No dataset identifiers, row counts or grade keys."""
    if not all(type(t) is str for t in (office, title, description)):
        return "missing"
    if not re.fullmatch("[a-z]+", office) or not re.fullmatch(r"[a-zA-Z -]+", title):
        return "office"
    tokens = title.lower().replace("-", " ").split()
    if tokens.count(office) != 1:
        return "office"
    tokens.remove(office)
    if tokens not in (["distinct", "payments"], ["payments"], ["payment", "transactions"]):
        return "subject"
    # Conservative, English-only fixture policy. A matching phrase inside
    # a quotation, abbreviation or qualified claim is insufficient.
    text = " ".join(description.lower().split())
    claims = {s.strip() for s in text.split(".") if s.strip()}
    if "one payment per transaction" not in claims:
        return "unit"
    if "all currencies" not in claims:
        return "scope"
    allowed = {"one payment per transaction", "all currencies", "derived snapshot",
               "multiple source copies count once", "amounts are in whole currency units",
               "synthetic snapshot derived from procurement ledger " + office}
    if claims - allowed:
        return "qualified"
    return "match"


def eligible(office, card):
    return type(card) is dict and evidence(office, card.get("title"), card.get("description")) == "match"

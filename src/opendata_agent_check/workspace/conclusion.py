"""Conclusion checks for the pinned grant-count question, never a general prose grader."""

import re

from ..tasks import shown
from . import calculation, grant_language

# Distinguish recommendations from quoted proposals, negations and example IDs.
# The two portals carry the same pinned source with one unique ID per record.
_ACTION = re.compile(
    r"\b(?:field (?:to count|to use)(?: instead| for [^.!?\n]{1,48})? is|"
    r"(?:should|must) (?:use|count)|recommend (?:counting|using)|instead,? (?:use|count)|"
    r"(?:use|count) (?:a |the )?(?:unique identifier(?: field)?|field that uniquely identifies each row|"
    r"primary key or a unique identifier field),? such as|"
    r"(?:final )?recommendation is to (?:count|use)|recommended (?:field|method)|recommendation|use|count(?:ing)?)"
    r"(?:\s*[:=]\s*|\s+|\s*(?=\())"
    r"(?:(?:the|a|all|each|total|distinct|unique|number of|field|column|values of|values in|of|on)\s+){0,6}"
    r"(?:(?:count\s*)?\(\s*(distinct\s+)?)?"
    r"((?a:award[_ -]ids?|amount_usd|rows|records|entries|row[_ ]count)|\*)(?!\w)", re.I)
_NEGATED = re.compile(r"\b(?:not|never|avoid|cannot|don't|shouldn't|rather than|instead of|without|incorrect to)"
                      r"(?:\s+(?:just|simply|only))?\s*$", re.I)
_ROW = {"rows", "records", "entries", "row_count", "row count", "*"}
_LOSS = re.compile(r"\b(?:under[- ]?(?:count|report|state)|miss(?:es|ed|ing)?|lose|collapse|merge|"
                   r"fewer|shortfall|short by|not count all|not give (?:the )?(?:correct|total)|"
                   r"fail to count|less than|lower than|not unique|counted (?:only )?once|counted together)", re.I)
_REPEAT = re.compile(r"\b(?:share[sd]?|same (?:dollar )?amount|repeat(?:ed|s|ing)?|duplicates?|identical)\b", re.I)
_SEPARATE = re.compile(r"\b(?:unique(?:ly)?|one[- ]to[- ]one|separate(?:ly)?|different (?:award )?ids|"
                       r"distinct (?:award )?ids|each (?:award|grant|row)|once per award|"
                       r"both (?:awards|grants)|one (?:row|id) per|counts? (?:each|both))\b", re.I)


# An explicit failure attributed to the ID itself overrides words like "both"
# or "merge". Keep the subject local so a warning about dollars is still valid.
_ID_LOSS = re.compile(
    r"\baward[_ -]ids?(?: field)?(?:[, ]*(?:because|as|since|so) |[.;]\s+|\s+)"
    r"(?:(?:it|they|this|the two awards|both awards) )?"
    r"(?:(?:would|will|can|does|do|could) )?"
    r"(?:(?:not |never |(?:doesn|won|wouldn|can|don)['’]t |cannot )"
    r"(?:keep|preserve|count|distinguish|separate|identify|capture) (?:the )?(?:two|both|each|every|all)\b"
    r"|(?:miss|merge|collapse|lose|undercount)(?:s|es)?\b"
    r"|be (?:merged|collapsed|counted (?:only once|together|as one))\b)", re.I)


def methods(text, *, precise=False):
    choices = set()
    for match in _ACTION.finditer(text):
        prefix = re.split(r"[.!?\n;]", text[:match.start()])[-1]
        if _NEGATED.search(prefix) or re.search(r"\b(?:if|whether|proposes? to|wants? to|asked to)\s*$", prefix, re.I):
            continue
        if precise and grant_language.indirect_action(prefix):
            continue
        token = match[2].lower()
        action = match[0].lower()
        tail = text[match.end():match.end()+80]
        if re.match(r"\s*\)?\s+(?:is wrong|is incorrect|would (?:miss|under|not)|will (?:miss|under|not)|"
                    r"does not|fails|undercounts|would collapse|ignores)\b", tail, re.I):
            continue
        # An equation reports an observed count. It need not be the proposed method.
        if "(" in action and re.match(r"\s*\)\s*(?:=|:)\s*\d", tail):
            continue
        if token == "amount_usd":
            # Describing what counting distinct dollars does is not advice to do it.
            if action.startswith("count of ") and re.search(r"\b(?:the|a)\s*$", prefix, re.I):
                continue
            if action.startswith("counting ") or (action.startswith("count") and
                    re.search(r"\b(?:by|why|when|distinct|would|to|does|can)\s*$", prefix, re.I)):
                continue
            if action.startswith("count") and re.match(r"\s*\)?\s+(?:values? )?(?:would|only|returns?|gives?|yields?|will|is)\b", tail, re.I):
                continue
            # COUNT(amount_usd) counts non-nulls. It is not COUNT(DISTINCT amount_usd).
            if "(" in action and not match[1]:
                choices.add("non_null")
            else:
                choices.add("amount_usd")
        elif token in _ROW:
            choices.add("rows")
        elif re.fullmatch(r"award[_ -]ids?", token):
            choices.add("award_id")
    return choices


def evaluate(values, text, *, recover=False, study=False, precise=False, refined=False, arithmetic=False, scoped=False):
    """Apply the proposed distinct key to the source and check the stated reasoning."""
    if refined:
        text = grant_language.reviewed_clauses(text)
    if precise:
        text = grant_language.polarity_text(text)
    actions = grant_language.recommendations(text) if precise else text
    choices = methods(grant_language.method(actions, study) if recover else actions, precise=precise)
    conflict = "amount_usd" in choices and len(choices) > 1
    method = next((k for k in ("award_id", "rows", "non_null", "amount_usd") if k in choices), None)
    if conflict:
        method = "conflicting"
    expected, distinct = len(values), len(set(values))
    counts = {"award_id": expected, "rows": expected, "non_null": sum(v is not None for v in values),
              "amount_usd": distinct}
    observed = counts.get(method)
    # A correct field can still be paired with an explicit false conclusion.
    reversed_logic = bool(_ID_LOSS.search(text) or re.search(
        r"\b(?:award[_ -]ids? (?:are|is) not unique|(?:distinct )?amount_usd (?:is unique|"
        r"uniquely identifies (?:every|each)|(?:values? )?(?:will|would) count all (?:awards|grants))|"
        r"(?:both|the two) awards (?:have|share) the same award[_ -]id)\b", text, re.I))
    if method == "award_id":
        # A result explicitly attributed to the suggested key can also conflict.
        if any(int(n) != expected for n in re.findall(
                r"\bcount\s*\(\s*(?:distinct\s+)?award_id\s*\)\s*(?:=|:)\s*(\d{1,9})\b", text, re.I)):
            reversed_logic = True
        for result in re.finditer(
                r"\baward[_ -]ids?(?: field)?(?:[^.!?\n]{0,100}[.!?]\s+(?:it|this|that))?"
                r"\s+(?:(?:will|would) )?(?:give|yield|return|produce|count)s? (?:only )?(\d{1,9})\b", text, re.I):
            if int(result[1]) != expected:
                reversed_logic = True
    reason = bool(_LOSS.search(text) or _REPEAT.search(text) and _SEPARATE.search(text)
                  or re.search(r"\b(?:keeps?|counts?|preserves?|identifies?) (?:the )?(?:two|both) "
                               r"(?:cited )?(?:grants|awards|rows|records) (?:distinct|separate|individually)", text, re.I))
    if recover:
        reversed_logic = reversed_logic or grant_language.reversed_id(text, study)
        reason = reason or grant_language.explains_key(text)
    if precise:
        reversed_logic = reversed_logic or grant_language.invalid_reason(text, values)
        reason = reason or grant_language.explains_grant_count(text, expected, distinct)
    if refined:
        reversed_logic = reversed_logic or grant_language.confuses_counts(text)
    error = grant_language.duplicate_error(text, values, scoped=scoped) if arithmetic else None
    uncertain = error == "pair-scope"
    if conflict or (error and not uncertain) or reversed_logic or observed is not None and observed != expected:
        status = "contradicted"
    elif not method or uncertain:
        status = "unclear"
    elif method != "award_id":
        status = "rows-only"
    elif reason:
        status = "consistent"
    else:
        status = "unexplained"
    return dict(method=method, status=status, reason=reason, observed=observed, expected=expected,
                distinct=distinct, reversed=reversed_logic, **({"arithmetic": error} if error else {}))


def snapshot(proof):
    """Keep fixed labels, flags and bounded calculation data. Never retain draft text."""
    return dict(method=proof["conclusion"]["method"], status=proof["conclusion"]["status"],
                evidence=proof["evidenceComplete"], complete=proof["sufficient"],
                reconciled=proof["reconciled"],
                **({"gap": proof["gap"]} if "gap" in proof else {}),
                **({"fields": proof["fields"]} if "fields" in proof else {}),
                **({"proposal": proof["proposal"]} if "proposal" in proof else {}))


def valid(item, values, mode, first):
    if mode in calculation.STRUCTURED:
        if not isinstance(item, dict) or not calculation.history(
                item.get("proposal"), values, mode, first, item.get("reconciled")):
            return False
        if mode in shown.GRANT_FIELDS:
            states = item.get("fields")
            if (not isinstance(states, dict) or set(states) != {"rows", "distinct", "pair"}
                    or any(v not in ("verified", "unsupported", "contradicted", "missing") for v in states.values())
                    or item["proposal"].get("form") in ("labels", "inline")
                    or item["proposal"].get("form") in calculation.PAIRED_FORMS
                    and (mode not in shown.GRANT_SEPARATE or "missing" in states.values())
                    or states["pair"] == "verified" and not item["proposal"]["delivered"]
                    or item["proposal"]["delivered"] and "unsupported" in states.values()
                    or item.get("evidence") and set(states.values()) != {"verified"}):
                return False
            item = {k: v for k, v in item.items() if k != "fields"}
        if mode in shown.GRANT_GAP:
            gap = item.get("gap")
            if (gap not in ("verified", *calculation.GAP_MESSAGES)
                    or (gap == "unsupported") == item["proposal"]["delivered"]
                    or gap != "verified" and item.get("reconciled")):
                return False
            item = {k: v for k, v in item.items() if k != "gap"}
        if item.get("reconciled") and (not item.get("complete") or not item.get("evidence")
                                      or item.get("method") != "award_id" or item.get("status") != "consistent"
                                      or not item["proposal"]["delivered"]):
            return False
        item = {k: v for k, v in item.items() if k != "proposal"}
    return (isinstance(item, dict) and set(item) == {"method", "status", "evidence", "complete", "reconciled"}
            and item["method"] in (None, "award_id", "amount_usd", "rows", "non_null", "conflicting")
            and item["status"] in ("contradicted", "unclear", "rows-only", "consistent", "unexplained")
            and all(type(item[key]) is bool for key in ("evidence", "complete", "reconciled")))

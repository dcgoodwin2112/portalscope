"""Conservative English metadata checks for the cross-subject lab. No scoring data."""
import re

NOUNS = {
    "payments": r"payments?|disbursements?|transfers?",
    "contracts": r"contracts?|agreements?",
    "amendments": r"amendments?|modifications?|revisions?|changes?",
    "inspections": r"inspections?|visits?|checks?",
}
OTHER = r"cedar|maple|birch|willow|alder|ash|elm|linden|oak|spruce"


def has(text, pattern):
    return bool(re.search(r"\b(?:" + pattern + r")\b", text))


def classify(kind, scope, card, *, revised=False):
    """Apply a post-study contradiction veto to either frozen experimental rule."""
    result = frozen(kind, scope, card, revised=revised)
    if result == "match":
        text = " ".join((card["title"]+" "+card["description"]).lower().split())
        if has(text, r"exclud\w*|omitt?\w*|ignor\w*|drafts?|partial\w*"):
            return "qualification"
    return result


def frozen(kind, scope, card, *, revised=False):
    if kind not in NOUNS or type(card) is not dict or type(scope) is not str:
        return "missing"
    if any(type(card.get(k)) is not str or not card[k].strip() for k in ("title", "description")):
        return "missing"
    title, detail = (" ".join(card[k].lower().split()) for k in ("title", "description"))
    text = title+" "+detail
    if revised:
        if (not text.isascii() or has(text, r"superseded|provisional|other than|lacks?|obsolete|incomplete|missing|unconfirmed")
                or has(title, r"and|or|versus") or "&" in title):
            return "qualification"
        if kind == "contracts" and not has(text, r"through|as of|up to|on or before|by (?:the )?(?:end|close|december|dec|31)|to the end of"):
            return "period"
        if kind == "inspections" and (has(text, "calendar") or
                not has(text, r"(?:fy|fiscal(?: year)?) *"+re.escape(scope)+"|"+re.escape(scope)+r" fiscal")):
            return "period"
        # A compound subject is distinct from a list of two subjects.
        if kind == "amendments":
            title = re.sub(r"\b(?:contract|agreement)[ -]+(?=(?:amendment|revision|modification|change)s?\b)", "", title)
        if has(text, r"per (?:district|office|group|project|program|quarter|line item)|grouped|summari\w*|rather than|solely|omit\w*|domestic|usd|euros?|dollars?|unsigned|scheduled|removed|proposed"):
            return "qualification"
        text = re.sub(r"\bline\b", "row", text)
        text = re.sub(r"\bon or before\b", "through", text)
        if kind == "amendments" and has(text, r"modifications?|amendments?"):
            text = text.replace("one per row", "one row per amendment")
        text = re.sub(r"\bkept\b", "retained", text)
    if not has(title, NOUNS[kind]):
        return "subject"
    # A second subject in the title is ambiguous, including agreement amendments.
    if any(has(title, p) for k, p in NOUNS.items() if k != kind):
        return "ambiguous"
    if has(text, r"exclude\w*|omitted|only|subset|partial|except|limited|not|no|without|instead|ignore|unverified|draft|never"):
        return "qualification"
    years = set(re.findall(r"\b(?:19|20)\d{2}\b", text))
    if kind == "inspections":
        if years != {scope} or not has(title, re.escape(scope)) or not has(text, r"fy|fiscal"):
            return "period"
        if not has(text, r"facilit(?:y|ies)") or has(text, r"monthly totals?|summar\w*|aggregat\w*|per facility"):
            return "unit"
        return "match"
    if (not re.fullmatch(OTHER, scope) or not has(title, scope)
            or set(re.findall(r"\b(?:"+OTHER+r")\b", text)) != {scope}):
        return "office"
    if has(text, r"per (?:supplier|vendor|month|recipient|year)|duplicates retained|multiple rows per|aggregat\w*|totals? by"):
        return "unit"
    if kind != "payments" and (years != {"2025"} or has(text, r"fiscal|fy")):
        return "period"
    if kind == "amendments":
        if not has(text, r"signed|executed") or not has(text,r"includ\w*|even if|retain\w*|regardless"):
            return "scope"
        if not has(text, r"cancel\w*|withdraw\w*|rescind\w*|void\w*|revers\w*"):
            return "scope"
        if not has(text,r"calendar|during 2025|in 2025|signed in 2025"):
            return "period"
    else:
        if not has(text, r"(?:all|every|any) currenc(?:y|ies)|regardless of currency"):
            return "scope"
        if kind == "contracts" and not has(text,r"through|as of|by|up to|to the end of"):
            return "period"
        if kind == "payments" and years:
            return "period"
    noun = NOUNS[kind]
    # Match the stated row unit rather than a subject mentioned elsewhere.
    unit = (r"(?:one|1|a|single) (?:record|row|entry) (?:per|for (?:each|every)) (?:signed |awarded )?(?:"+noun+r")"
            r"|(?:each|every) (?:record|row|entry) (?:is|covers|represents|records|lists) (?:a |one |a single )?(?:signed )?(?:"+noun+r")"
            r"|(?:each|every) (?:signed )?(?:"+noun+r") (?:appears|is counted|is listed|is recorded) once")
    event = {"payments": "payment", "contracts": "contract", "amendments": "signed change"}[kind]
    if not has(text,unit+r"|one "+event+" per transaction"):
        return "unit"
    return "match"


def select(kind, scope, rows, *, revised=False):
    matches = [r for r in rows if classify(kind, scope, r["card"], revised=revised) == "match"]
    return matches if len(matches) == 1 else []

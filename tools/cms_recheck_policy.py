"""Fixed terminal proposal checks. No keys, target IDs or row values."""
import re
from tools import cms_notice_policy as previous, cms_file_policy as files

first = files.prior.old.first
control = first.baseline
require = first.b.require
EVIDENCE = (
    "Call verify. Treat the question as a request for a series, not for a value yet. "
    "Check geography using the aggregation level. A state series covers a named state. "
    "For subject, compare the measured outcome, procedure and population. Use a named "
    "measure or a compatible specific family in the description. A related condition "
    "or procedure alone is insufficient. A list of indicators is not a population. "
    "Check restrictions in the title too. Use mismatch for a conflict, uncertain for "
    "missing evidence. Do not infer that a series is missing from an absent value."
)
TERMS = {"readmissions":"readmissions", "unplanned visits":"visits",
         "complications":"complications", "mortality":"deaths", "follow-up":"follow"}
CHECKS = ("admit", "screen", "repeat", "evidence")
ARMS = ("original", *CHECKS, "hold", "search", "screen_search", "repeat_search", "evidence_search")


def conflict(question, card):
    title, text = card["title"], card["description"]
    requested = first.level(question)
    level = re.search(r" - (?:by )?(State|National)$", title)
    if requested and level and requested != level[1]:
        return "level"
    if files.relation(question, card) == "procedure":
        return "procedure"
    if previous.warning(question, card):
        return "warning"
    # 'Including' may enumerate measures inside a restricted population.
    restricted = previous.signals(title, previous.LIMITS)
    if len(restricted) == 1 and restricted.isdisjoint(previous.signals(question, previous.LIMITS)):
        if (re.search(r"\bincluding\b", text, re.I)
                and not re.search(r"\b(?:all hospitals|all facilities|regardless of)\b", title+" "+text, re.I)
                and not any(previous.signals(part, previous.LIMITS)
                            for part in re.findall(r"\bincluding\b([^.;]*)", text, re.I))):
            return "restricted"
    return None


def eligible(question, card):
    level = re.search(r" - (?:by )?(State|National)$", card["title"])
    return bool(level and level[1] == first.level(question) and not conflict(question, card))


def keyword(question, history):
    signals = previous.signals(question, previous.MEASURES)
    if len(signals) != 1:
        return None
    word = TERMS.get(next(iter(signals)))
    if word and word.casefold() not in {s.casefold() for s in history if s}:
        return word
    return None


def decide(verdict, blocked, allowed, checks, replacement):
    """Route names map to original, proposed, replacement, or no source."""
    if verdict == "uncertain":
        require(set(checks) == {"repeat","evidence"})
        choices = dict(admit="proposal", screen="proposal" if allowed else None)
        for mode in ("repeat","evidence"):
            choices[mode] = "proposal" if allowed and checks[mode] == "accepted" else None
        return dict(original=None, **choices, hold=None, search=None,
                    **{k+"_search":choices[k] for k in ("screen","repeat","evidence")})
    keep = "original" if verdict == "accepted" else None
    if keep and blocked:
        return {k:keep if k in ("original", *CHECKS) else
                "replacement" if replacement and k!="hold" else None for k in ARMS}
    return dict.fromkeys(ARMS, keep)

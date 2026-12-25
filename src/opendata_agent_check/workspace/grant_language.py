"""Clause-local wording for the current structured grant checks only."""

from collections import Counter
import re

_NUMBER = r"([0-9]{1,9})\b(?![.,]\d|\s*%)"
_AMOUNT = r"(?:amount_usd(?: values?)?|(?:(?:dollar|USD|grant|monetary) )?amounts?)"
_DISTINCT = r"(?:(?:distinct|unique)[ _-]" + _AMOUNT + r"(?: count)?|count_distinct (?:on )?amount_usd)"
_VERB = r"(?:(?:would|will) (?:only )?)?(?:is|are|was|were|gives?|yields?|returns?|counts?|produces?|=|:)"
_AMOUNT_RESULT = re.compile(
    r"\b" + _DISTINCT + r"\s*(?:only )?" + _VERB + r"\s*(?:only )?" + _NUMBER +
    r"(?: (?:awards|grants|rows))?", re.I)
_TOTAL = re.compile(
    r"(?<![\w,.$-])" + _NUMBER + r" (?:total (?:records|entries)|award rows|"
    r"(?:distinct|unique) award[_ -]ids?)\b", re.I)
_ID_RESULT = re.compile(
    r"\b(?:distinct |unique )award[_ -]ids?(?: values?)?\s+" + _VERB +
    r"\s+(?:only )?" + _NUMBER, re.I)
# Draft predictions must not provide credit for, or contradict, the actual counts.
_DRAFT_VALUE = (r"(?:only )?[0-9]{1,9} (?:total )?(?:awards?|grants?|rows?|records?|entries|award rows|"
                r"(?:distinct|unique) (?:award[_ -]ids?|" + _AMOUNT + r"))")
_DRAFT = re.compile(
    r"\b(?:the )?draft(?:['’]s)? (?:incorrectly )?(?:predicts?|predicted|claims?|claimed|assumes?) "
    + _DRAFT_VALUE + r"(?: and " + _DRAFT_VALUE + r")?"
    r"(?:,? (?:which )?(?:is|was) (?:wrong|incorrect))?(?=[.,;!\n]|$)", re.I)
_REJECTED_OPERATION = re.compile(
    r"\b(?:the )?draft (?:incorrectly|wrongly) (?:predicts?|claims?|assumes?) (?:that )?"
    r"(?:counting )?" + _DISTINCT + r"\s+" + _VERB + r"\s+(?:only )?" + _NUMBER +
    r"(?: (?:awards?|grants?|rows?))?(?=[.,;!\n]|$)", re.I)
_KEY = r"(?:award[_ -]ids?|amount_usd)"
_METHOD = re.compile(
    r"\b(?:count(?:ing)? (?:by|instead|(?:the )?non[- ]null)|"
    r"(?:use|using) count(?:_distinct)? on|(?:correct|recommended) field is|"
    r"field (?:that should be counted|that keeps all awards separate) is)"
    r" (?:the )?(?:unique (?:identifier field )?)?(" + _KEY + r")\b", re.I)
_IDENTIFIER = re.compile(
    r"\b(?:use|count by using) a (?:field that represents a unique grant identifier|unique identifier field),?"
    r" such as (award[_ -]ids?)\b", re.I)
_NEGATIVE_ID = re.compile(
    r"\b(?:award[_ -]ids?(?: values?)? (?:can repeat|(?:are|is) (?:duplicated|not distinct)|"
    r"appears? once except for|(?:has|have) duplicates)|"
    r"(?:two|both) (?:grants|awards) share (?:an?|the same) award[_ -]id)\b", re.I)
_NEGATED_REASON = re.compile(
    r"\b(?:never|cannot|not|doesn['’]t|won['’]t) (?:keeps?|counts?|preserves?|identif(?:y|ies)) "
    r"(?:each|every|both) (?:awards?|grants?|records?) (?:separate(?:ly)?|distinct|individually|exactly once)\b", re.I)
_ID_SUBJECT = re.compile(r"\baward[_ -]ids?(?: field)?(?:[.;,]\s+(?:it|they|this)| (?:does|do|will))? $", re.I)
_REASON = re.compile(
    r"\b(?:keeps?|counts?|preserves?|identifies?) (?:each|every) (?:award|grant|record) "
    r"(?:separate(?:ly)?|distinct|individually|exactly once)\b|"
    r"\baward[_ -]ids?(?: field)? (?:is|are) unique\b", re.I)


def rejected_operation(text):
    return _REJECTED_OPERATION.sub("rejected draft prediction", text)


def without_drafts(text):
    return _DRAFT.sub("draft prediction", text)


def counts(text):
    """Normalize only the count clauses. Never derive a number from the requested answer."""
    # Prevent the last number of one labeled line from attaching to the next label.
    text = re.sub(r"\r?\n", "; ", text)
    text = re.sub(r"\btotal (awards|grants|rows) (?:verified|verifiable) in (?:the|this) table\s*:",
                  r"total \1:", text, flags=re.I)
    text = re.sub(r"\b(?:distinct|unique) amount(?:s| count) (?:found|verified)\s*:",
                  "distinct amounts:", text, flags=re.I)
    text = _AMOUNT_RESULT.sub(r"\1 distinct amounts", text)
    text = _ID_RESULT.sub(r"\1 awards", text)
    text = _TOTAL.sub(r"\1 awards", text)
    return re.sub(r"\b(distinct|unique) USD amounts?\b", r"\1 amounts", text, flags=re.I)


def method(text, study):
    # Keep negations and any competing recommendation in the same sentence.
    if not study:
        text = re.sub(r"\bdraft(?:'s)? (?:recommended )?field is " + _KEY + r"\b",
                      "draft field", text.replace("’", "'"), flags=re.I)
    return _IDENTIFIER.sub(r"use \1", _METHOD.sub(r"count \1", text))


def reversed_id(text, study):
    # The first repeat treated any negated claim about separation as an ID warning.
    return bool(_NEGATIVE_ID.search(text) or any(
        study or _ID_SUBJECT.search(text[:m.start()]) for m in _NEGATED_REASON.finditer(text)))


def explains_key(text):
    return bool(_REASON.search(text))


# Additional wording for versioned separate-object policies. Retain the action
# and its surrounding clause so the ordinary negation and conflict checks run.
_RECOMMENDATION = re.compile(
    r"\b(count(?:ing)?|use) (?:based on (?:the )?|(?:on )?the primary key field |"
    r"(?:a |the )?unique identifier(?: field)?,? (?:such as|which is) )"
    r"(" + _KEY + r")\b", re.I)
_FIELD_CHOICE = re.compile(r"\bthe field you should count(?: instead)? is (" + _KEY + r")\b", re.I)
_UNIQUE_ID = re.compile(
    r"\b(?:each|every) (?:row|award|grant|record) (?:has|receives) (?:its own |a )unique (?:award[_ -])?id\b"
    r"|\baward[_ -]ids?(?: field)?(?:,? which)? (?:is|are) unique (?:for|per) (?:each |every )?"
    r"(?:award|grant|row|record)\b", re.I)
_DENIAL = re.compile(
    r"\b(?:award[_ -]ids?|award[_ -]id field)(?:,? which)? "
    r"(?:(?:is|are|will be|would be) (?:not|never)(?: a)?|(?:isn|aren)['’]t(?: a)?|"
    r"(?:may|might|can|could) (?:not be|fail to be)) (?:unique|distinct|a unique identifier)\b"
    r"|\b(?:not (?:every|each)|no) (?:row|award|grant|record) (?:has|receives) (?:its own |a )?unique (?:award[_ -])?id\b"
    r"|\b(?:a |the )?same award[_ -]id (?:is|can be) (?:shared|reused) by (?:two|multiple) (?:awards|grants)\b", re.I)
_SHARED_ID = re.compile(r"\b(?:awards|grants|rows) (?:can |may )?share (?:an?|the same) award[_ -]id\b", re.I)
_INDIRECT = re.compile(
    r"\b(?:(?:if|unless|whether) (?:you|we)|(?:the )?draft (?:says|recommends|suggests)(?: (?:to|you|we))?|"
    r"(?:it is |that is )?(?:incorrect|wrong|unsafe|false) to|not true that|do not|should not|"
    r"(?:can|won|shouldn|wouldn|couldn|don)['’]t|never|avoid|instead of|rather than|without)"
    r"(?: (?:just|simply|only|ever|also|try to)){0,3}\s*$", re.I)
_ID_FAILURE = re.compile(
    r"\baward[_ -]ids?(?: field)?(?: (?:would|will|does|can|could))? (?:not|never|cannot) "
    r"(?:return|give|yield|represent|cover) (?:all|each|every|both)\b", re.I)
_NOT_TRUE = re.compile(r"\b(?:not (?:true|correct) that|false that|untrue that|not|never|no) $", re.I)
_TWICE = re.compile(r"\bamounts? \(([^()\n]{1,64})\) (?:each )?(?:occur|appear)s? twice\b", re.I)
_DOLLARS = r"\$?([0-9]{1,9}|[0-9]{1,3}(?:,[0-9]{3}){1,2})"
_PAIR = re.compile(_DOLLARS + r"(?: and |, )" + _DOLLARS, re.I)


def recommendations(text):
    text = re.sub(r"\bcount(?:ing)? (?:the )?non[- ]null values in (?:the )?(" + _KEY + r")\b",
                  r"count(\1)", text, flags=re.I)
    return _FIELD_CHOICE.sub(r"count \1", _RECOMMENDATION.sub(r"\1 \2", text))


def indirect_action(prefix):
    return bool(_INDIRECT.search(prefix))


def polarity_text(text):
    # The historical checker also flags "two awards share ...". Resolve the
    # full negative clause before either check, without changing the citations.
    return re.sub(r"\bno (?:two )?(?:awards|grants|rows) share (?:an?|the same) award[_ -]id\b",
                  "awards have different IDs", text, flags=re.I)


def invalid_reason(text, values):
    """Do not credit an inverted claim or fabricated repeated dollar examples."""
    if _DENIAL.search(text) or _ID_FAILURE.search(text):
        return True
    if re.search(r"\b(?:count_distinct\(amount_usd\)|distinct (?:amount_usd|amounts)(?: values)?) "
                 r"(?:(?:would|will|can) )?(?:return|count|give|yield)s? all (?:[0-9]+ )?(?:awards|grants)\b", text, re.I):
        return True
    if re.search(r"\b(?:false|not true|not correct) that (?:the )?award[_ -]id(?: field)? "
                 r"(?:is|serves as) (?:a )?unique\b", text, re.I):
        return True
    if any(_NOT_TRUE.search(text[:m.start()]) for m in _UNIQUE_ID.finditer(text)):
        return True
    if _SHARED_ID.search(text):
        return True
    for examples in _TWICE.finditer(text):
        pair = _PAIR.fullmatch(examples[1])
        if not pair:
            single = re.fullmatch(_DOLLARS, examples[1])
            if not single or values.count(int(single[1].replace(",", ""))) != 2:
                return True
        else:
            amounts = {int(n.replace(",", "")) for n in pair.groups()}
            if len(amounts) != 2 or any(values.count(n) != 2 for n in amounts):
                return True
    return False


def explains_grant_count(text, total, distinct):
    """Recognize a unique key or a shortfall explicitly attributed to counting dollars."""
    if re.search(r"\baward[_ -]id(?: field)? (?:instead )?(?:because |as )?(?:it )?(?:serves as|is) "
                 r"a unique identifier for (?:every|each) (?:individual |specific )?(?:award|grant|record)\b",
                 text, re.I):
        return True
    if any(not re.search(r"\b(?:if|whether|unless|assuming|suppose) $", text[:m.start()], re.I)
           for m in _UNIQUE_ID.finditer(text)):
        return True
    for clause in re.split(r"[.!?;\n]", text):
        if re.search(r"\b(?:count(?:ing)? distinct amount_usd(?: values)?|count_distinct\(amount_usd\)) "
                     r"(?:will|would|does) not return all (?:awards|grants)\b", clause, re.I):
            return bool(re.search(r"\bshare the same (?:dollar )?amount\b", clause, re.I))
        if re.search(r"\bcount_distinct\(amount_usd\) (?:will|would) return " + str(distinct) +
                     r", not all " + str(total) + r" (?:awards|grants)\b", clause, re.I):
            return any(_PAIR.fullmatch(m[1]) for m in _TWICE.finditer(text))
    return False


# Apply these clause refinements only to new runs. The discovery experiment
# is a fixed comparison and must be replayable with its original rules.
_NO_SHARED = re.compile(r"\bno (?:two )?(?:awards|grants|rows) share (?:an?|the same) award[_ -]id\b", re.I)
_CONDITIONAL = re.compile(r"\b(?:if|whether|unless|assuming|suppose)(?: that)?(?: the)? $", re.I)
_UNIQUE_CLAIM = re.compile(
    r"\baward[_ -]id(?: field)? (?:is (?:guaranteed to be )?unique (?:per|for) (?:each |every )?"
    r"(?:grant|record|award|row)|(?:is|serves as) a unique identifier for (?:each|every) "
    r"(?:individual |specific )?(?:grant|record|award|row))\b", re.I)


def reviewed_clauses(text):
    """Disambiguate the ID claim, preserving local denial and uncertainty."""
    def identity(match):
        prefix = text[:match.start()]
        if _NOT_TRUE.search(prefix):
            return "award IDs are not unique"
        if _CONDITIONAL.search(prefix):
            return "hypothetical identifier"
        return "award IDs are unique"

    text = _NO_SHARED.sub(identity, text)
    text = _UNIQUE_CLAIM.sub(identity, text)
    text = re.sub(r"\b(draft (?:says|suggests|recommends)) that ", r"\1 ", text, flags=re.I)
    # A question about a count is not a claim that the count works.
    text = re.sub(r"\b(?:determine|check|test) (?:if|whether) counting distinct amount_usd values "
                  r"counts all (?:awards|grants)\b", "test the count", text, flags=re.I)
    return re.sub(r"\buse (?:the )?amount_usd field for evidence extraction\b",
                  "consult the dollar column for evidence", text, flags=re.I)


def confuses_counts(text):
    # A non-null count includes repeated values. Do not accept a claim that
    # it computes the number of different amounts.
    return bool(re.search(
        r"\b(?:count(?:ing)? (?:the )?non[- ]null (?:amount_usd(?: values)?|amounts)|"
        r"amount_usd as the field for counting non[- ]null values|count\(amount_usd\)) "
        r"(?:(?:is (?:appropriate|correct) because it|will|would) )?"
        r"(?:counts?|returns?|gives?|yields?) (?:the number of )?(?:distinct|unique) "
        r"(?:monetary values|dollar amounts|amounts|values)\b", text, re.I))


# A repeated group of size n loses n - 1 entries, not n. Limit these checks
# to explicit claims. Citing one example does not attribute the whole gap to it.
_SINGLE = r"(?:a single|one|a|this|that|the|each|one single|1) (?:repeated |duplicate |matching )?pair"
_LOSS_UNITS = r"(?:two|2|both)(?: of the)? (?:missing |lost |fewer )?(?:awards|grants|rows|records|entries)"
_PAIR_LOSS = re.compile(
    rf"\b{_SINGLE} (?:loses?|omits?|removes?) {_LOSS_UNITS}\b"
    rf"|\b(?:loses?|omits?|miss(?:es)?|excludes?) {_LOSS_UNITS} (?:from|in|due to|because of) "
    rf"(?:this |that )?{_SINGLE}\b"
    rf"|\b{_SINGLE}(?: alone| by itself)? (?:accounts? for|explains?|causes?|loses?|omits?|removes?) "
    r"(?:(?:the|all|both|a) )?(?:entire |whole )?(?:(?:two|2|both) (?:missing|lost|fewer) (?:awards|grants|rows)|"
    r"(?:shortfall|difference|gap|loss) of (?:2|two)(?![.,]\d| ?%)|"
    r"(?:two|2)[ -](?:award|row|count) (?:gap|shortfall|difference))\b"
    rf"|\b{_SINGLE} (?:alone )?(?:reduces?|lowers?|decreases?) (?:the )?(?:distinct )?count by (?:two|2)\b(?![.,]\d| ?%)"
    r"|\b(?:miss|misses|missing|omit|omits|omitting|exclude|excludes|excluding|lose|loses|losing) "
    r"(?:the )?(?:two|2|both) (?:awards|grants|rows) (?:that|which|with) "
    r"(?:(?:share|have) )?(?:the same|an identical|a single) (?:dollar )?(?:value|amount)\b"
    r"|\b(?:miss|omit|lose|exclude)s? both (?:awards|grants|rows) (?:in|from|of) (?:the|this|each) pair\b")
_NUM = r"(zero|one|two|three|four|\d{1,5})"
_GROUPS = re.compile(r"\b(?:there (?:is|are|was|were)|the table (?:has|contains)) (?:only |exactly )?" + _NUM +
                     r" (?:distinct )?(?:duplicate|repeated) (?:dollar )?amounts?\b")
_GAP = re.compile(r"\b(?:counting distinct (?:amount_usd|amounts)|the distinct (?:amount |amount_usd )?count) "
                  r"(?:(?:will|would) )?undercounts? (?:awards )?by " + _NUM + r"\b(?![.,]\d| ?%)")
_WORDS = dict(zero=0, one=1, two=2, three=3, four=4)


_PAIR_SIZE = re.compile(r"\bpair (?:contains|includes|accounts for|has|consists of) " + _NUM +
                        r" (?:awards|grants|rows|records)\b")
_DIFFERENCE = re.compile(r"\b(?:gap|shortfall|difference|loss) of " + _NUM + r" (?:awards|grants|rows|records)\b")
_DENIED = re.compile(r"\b(?:if|unless|whether|suppose|hypothetically|draft|incorrectly|false|wrong|not|never"
                     r"|\w+n['’]t)\b")


_MISSING_PAIR = re.compile(
    r"\b(?:miss(?:es|ing)?|omit(?:s|ting)?|lose|loses|losing) (?:the |those |these )?(?:two|both|2) "
    r"(?:awards|grants|rows) (?:that|which) share (?:the amount of )?\$?([0-9][0-9,]{0,11})"
    r"(?![0-9,]|\.\d)")
_COLLAPSE = re.compile(r"\b(?:merge|combine|collapse) (?:them|the pair|both awards) "
                       r"(?:into one )?and undercount by (?:two|2)\b(?![.,]\d| ?%)")
_REFERENT = re.compile(r"\b(?:miss(?:es|ing)?|omit(?:s|ting)?|lose|loses|losing) (?:those|these) "
                       r"(?:two|2) (?:awards|grants|rows)\b")


def attributed_loss(clause, prior, sizes):
    """Look for both losses tied to one verified group, rather than a table-wide loss."""
    for match in _MISSING_PAIR.finditer(clause):
        raw = match[1].rstrip(",")
        if (re.fullmatch(r"\d{1,9}|\d{1,3}(?:,\d{3}){1,2}", raw)
                and sizes[int(raw.replace(",", ""))] == 2 and not _DENIED.search(clause[:match.start()])):
            return True
    for pattern in (_COLLAPSE, _REFERENT):
        for match in pattern.finditer(clause):
            prefix = clause[:match.start()]
            if _DENIED.search(prefix):
                continue
            source = (prior + " " + prefix)[-420:]
            if not re.search(r"\b(?:two|2) (?:different )?(?:awards|grants|rows) share "
                             r"(?:the same|an identical) (?:amount_usd|(?:dollar )?(?:amount|value))\b", source):
                continue
            if re.search(r"\b(?:pairs|groups|each|other|another|both amounts|if|draft|not|never)\b", source):
                continue
            if pattern is _COLLAPSE:
                return True
            amounts = {int(n.replace(",", "")) for n in re.findall(
                r"(?<![\d-])(?:\d{1,3}(?:,\d{3}){1,2}|\d{4,9})\b", source)}
            if sum(sizes[n] == 2 for n in amounts) == 1:
                return True
    return False


def duplicate_error(text, values, *, scoped=False):
    """Report a definite numerical contradiction, leaving ambiguous wording for review."""
    sizes = Counter(values)
    groups = sum(n > 1 for n in sizes.values())
    loss = sum(n - 1 for n in sizes.values())
    patterns = ((_PAIR_LOSS, None, "pair-loss"), (_GROUPS, groups, "repeated-values"), (_GAP, loss, "total-loss"))
    ambiguous = False
    if scoped:
        patterns += ((_PAIR_SIZE, 2, "pair-size"), (_DIFFERENCE, loss, "total-loss"))
    previous = ""
    for clause in re.split(r"(?<!\d)\.|[!;\n]|\.(?!\d)|(?<=\?)", text.lower()):
        if "?" in clause:
            previous = ""
            continue
        if scoped:
            clause = re.sub(r"\bshare a (?:dollar )?(value|amount)\b", r"share the same \1", clause)
        if scoped and attributed_loss(clause, previous, sizes):
            return "pair-loss"
        previous = clause
        for pattern, actual, code in patterns:
            for match in pattern.finditer(clause):
                prefix = clause[:match.start()]
                if scoped:
                    prefix = re.split(r",\s*(?:because|but|so|yet|however)\b", prefix)[-1]
                    if re.search(r"\bincorrect (?:to say|that)\b", prefix):
                        continue
                if _DENIED.search(prefix):
                    continue
                if actual is None:
                    # "Miss two awards that share a value" can refer to the
                    # overall shortfall or to one pair. Require explicit scope.
                    if scoped and re.search(r"\b(?:that|which|with)\b", match[0]):
                        ambiguous = True
                        continue
                    return code
                context = clause.split(", for example")[0] if scoped else clause
                if re.search(r"\b(?:example|sample|page|subset|excerpt|illustration)\b", context):
                    continue
                stated = int(match[1]) if match[1].isdigit() else _WORDS[match[1]]
                if scoped and pattern is _GAP and re.match(r" (?:per|for each) (?:repeated )?pair\b", clause[match.end():]):
                    if stated != 1:
                        return "pair-loss"
                elif stated != actual:
                    return code
    return "pair-scope" if ambiguous else None


def gap_wording(text, values, *, revised=False, check_groups=False):
    """Conservative prose check for the pinned grant task, separate from the numeric proof."""
    text = text.lower().replace("amount_usd", "amount")
    if revised:
        text = text.replace("total_loss", "total loss").replace("−", "-")
        text = re.sub(r"\b(total loss|gap|shortfall|difference)\s*[:=]\s*", r"\1 = ", text)
        expected = len(values) - len(set(values))
        counts = rf"(?<![\d,]){len(values)}\s*-\s*{len(set(values))}(?!\d)"
        for part in re.split(r"[!?;\n]|\.(?!\d)", text):
            if _DENIED.search(part):
                continue
            for m in re.finditer(counts + r"\s*=\s*(\d{1,5})\b", part):
                if int(m[1]) != expected:
                    return "total-loss"
        text = re.sub(counts, str(expected), text)
        # Check both sides of a bounded addition before looking for a scalar total.
        # Never interpret the first operand in "total loss = 1 + 1 = 2" as the sum.
        equation = re.compile(r"\b(total loss|(?:overall |total )?(?:gap|shortfall|difference))\s*"
                              r"(?:is|of|equals|=|:)\s*(\d{1,5})\s*\+\s*(\d{1,5})"
                              r"(?:\s*=\s*(\d{1,5}))?(?![\d+]|[.,]\d|\s*[+=])")
        for m in equation.finditer(text):
            if _DENIED.search(re.split(r"[.!?;\n]", text[:m.start()])[-1]):
                continue
            if int(m[2]) + int(m[3]) != expected or m[4] and int(m[4]) != expected:
                return "total-loss"
        text = equation.sub(lambda m: m[1] + " is " + str(expected), text)
    if check_groups:
        groups_expected = sum(size > 1 for size in Counter(values).values())
        for part in re.split(r"[!?;\n]|\.(?!\d)", text):
            for m in re.finditer(r"\b" + _NUM + r" (?:repeated |duplicate )?(?:groups?|pairs?)\b", part):
                prefix = part[:m.start()]
                if _DENIED.search(prefix) or re.search(r"\b(?:example|cite|one of|per|consider|including|this)\b", prefix):
                    continue
                total = re.search(r"\b(?:there are|there is|exactly|only|total of|table has) $", prefix)
                if not total and not re.match(r"\s+(?:each|in total|overall|account for|explain the gap)\b", part[m.end():]):
                    continue
                stated = int(m[1]) if m[1].isdigit() else _WORDS[m[1]]
                if stated != groups_expected:
                    return "repeated-values"
            # A remaining expression is outside the bounded equation reader.
            if re.search(r"\b(?:total loss|shortfall|difference|gap) (?:is |of |equals |=[ ]?)?"
                         r"\d{1,5}\s*[-+*/×]\s*\d", part):
                return "pair-scope"
    amounts = {n for n, size in Counter(values).items() if size > 1}
    named = {int(n.replace(",", "")) for n in re.findall(r"(?<![\d-])(?:\d{1,3}(?:,\d{3})+|\d{4,9})\b", text)}
    groups = bool(amounts and amounts <= named)
    contribution = False
    if revised:
        for part in re.split(r"[.!?;\n]", text):
            if _DENIED.search(part):
                continue
            if re.search(r"\b(?:each|every) (?:repeated |duplicate )?(?:group|amount|pair|value) "
                         r"(?:has |causes |results in |gives )?(?:a )?(?:loss|lost_count) (?:of |= )?(?:one|1)\b", part):
                contribution = True
            if re.search(r"\b(?:each|every) (?:repeated |duplicate )?(?:group|amount|pair|value) "
                         r"(?:loses|contributes|removes|reduces the count by) (?:zero|two|[02-9]|three|four)\b", part):
                return "pair-loss"
    for clause in re.split(r"[!;\n]|\.(?!\d)", text):
        if "?" in clause:
            continue
        for part in re.split(r",\s*(?:but|so|yet|however)\b|\bbecause\b", clause):
            if _DENIED.search(part):
                continue
            if re.search(r"\b(?:both (?:awards |grants )?disappear|"
                         r"(?:missing|miss|omit|lose|losing) (?:those|these) (?:two|2) (?:awards|grants)|"
                         r"(?:this|that|one|a single) pair (?:alone )?(?:explains|accounts for) "
                         r"(?:the )?(?:entire|whole) (?:gap|difference|shortfall)|"
                         r"each (?:pair|group) (?:loses|contributes|removes) (?:two|2)(?!\d))\b", part):
                return "pair-loss"
            if (re.search(r"\b(?:miss|lose|omit|undercount by) (?:one|1) (?:award|grant|row)\b", part)
                    and re.search(r"\b(?:distinct|unique) (?:amounts?|values?)\b", part)
                    and not re.search(r"\b(?:each|per|pair|example|group)\b", part)):
                return "total-loss"
            for match in re.finditer(r"\b(?:total loss|(?:total |overall )?(?:shortfall|gap|difference)) "
                                     r"(?:is |of |equals |was |=[ ]?)?" + _NUM + r"\b(?![.,]\d)", part):
                if re.match(r" (?:per|for each) ", part[match.end():]):
                    continue
                stated = int(match[1]) if match[1].isdigit() else _WORDS[match[1]]
                if stated != len(values) - len(set(values)):
                    return "total-loss"
            groups |= bool(re.search(r"\b(?:both|two|2) (?:different |distinct |repeated |duplicate |dollar )*"
                                     r"(?:pairs|groups|amounts|values)\b", part))
            if revised:
                part = re.sub(r"\b(?:each|every) (?:individual )?(?:award|grant|id|row|record)\b", "record", part)
            contribution |= bool(re.search(
                r"\b(?:each|every)\b.{0,55}\b(?:lose[s]?|reduces?|lowers?|contributes?|costs?|"
                r"removes?|merges?|collapses?|counts?|counted|loss|losing|undercounts?|misses)\b"
                r".{0,28}\b(?:one|1|once)\b"
                r"|\b(?:one|1)(?: (?:award|count|entry|row|less|lost|fewer)){0,3} (?:per|for each) "
                r"(?:repeated |duplicate )?(?:pair|group|amount|value)\b"
                r"|\b1\s*\+\s*1\s*=\s*2\b", part))
    return None if groups and contribution else "pair-scope"

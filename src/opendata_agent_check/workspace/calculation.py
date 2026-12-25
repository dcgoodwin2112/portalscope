"""Bounded grant counts. No expression, URL or query text is accepted from the model."""

from collections import Counter
import json
import re

from ..tasks import shown

MODES = tuple(name for name in shown.GRANT_MODES if name.startswith(("structured", "execute")))
FEEDBACK = tuple(name for name in MODES if name.startswith("execute"))
CHALLENGES = tuple(name for name in shown.GRANT_MODES if name.startswith("fix-"))
STRUCTURED = MODES + CHALLENGES
OPERATIONS = ("count", "count_distinct")
FIELDS = ("amount_usd", "award_id")


def _invalid_number(value):
    raise ValueError("Invalid JSON number")


def _unique(entries):
    if len(dict(entries)) != len(entries):
        raise ValueError("Duplicate calculation key")
    return dict(entries)


def split(reply):
    """Separate the last JSON line before checking any claims in the explanation."""
    body, _, line = reply.rstrip("\r\n").rpartition("\n")
    if (not body or len(line) > 256 or "{" in body or "}" in body or "```" in reply
            or reply.endswith("…") or "[masked " in reply):
        return reply.partition("{")[0].strip(), None
    try:
        plan = json.loads(line, object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        return reply.partition("{")[0].strip(), None
    if not valid(plan):
        return body, None
    return body, plan


_LABEL = re.compile(r"(?m)^[ \t]*(?:operation|field|predicted)[ \t]*:", re.ASCII | re.I)
_LABELS = re.compile(
    r"(?i:operation):[ \t]*(count|count_distinct)[ \t]*\r?\n"
    r"(?i:field):[ \t]*(award_id|amount_usd)[ \t]*\r?\n"
    r"(?i:predicted):[ \t]*(0|[1-9][0-9]{0,5})[ \t]*", re.ASCII)
_INLINE = re.compile(
    r"(?i:operation):[ \t]*(count|count_distinct)[ \t]*,[ \t]*"
    r"(?i:field):[ \t]*(award_id|amount_usd)[ \t]*,[ \t]*"
    r"(?i:predicted):[ \t]*(0|[1-9][0-9]{0,5})[ \t]*", re.ASCII)
_EXTRA_LABEL = re.compile(
    r"\b(?:operation[ \t]*:|field[ \t]*:[ \t]*(?:award_id|amount_usd)\b|predicted[ \t]*:[ \t]*[0-9])",
    re.ASCII | re.I)
PAIRED_FORMS = ("paired", "labeled-pair")
FORMS = ("json", "fenced", "multiline", "labels", "inline", *PAIRED_FORMS)


PLAN_KEYS = {"operation", "field", "predicted"}
EVIDENCE_KEYS = {"award_count", "distinct_amounts", "amount_usd", "award_ids"}


GAP_KEYS = EVIDENCE_KEYS | {"losses", "total_loss"}


def _paired(body, block, gap_keys=False):
    """Recover only the two observed evidence-then-calculation layouts."""
    if (not body.strip() or len(block) > 512 or "\\" in block
            or re.search(r"(?im)^[ \t]*(?:evidence|calculation)[ \t]*:", body)):
        return None
    block = block.lstrip(" \t")
    decoder = json.JSONDecoder(parse_constant=_invalid_number, object_pairs_hook=_unique)
    label = re.match(r"evidence:[ \t]*(?=\{)", block)
    try:
        left, end = decoder.raw_decode(block, label.end() if label else 0)
        gap = r"[ \t]*\r?\n[ \t]*" + (r"calculation:[ \t]*" if label else "")
        boundary = re.match(gap + r"(?=\{)", block[end:])
        if not boundary:
            return None
        right = decoder.decode(block[end + boundary.end():])
    except (ValueError, RecursionError):
        return None
    if not label:
        if (not isinstance(left, dict) or set(left) != {"evidence"}
                or not isinstance(right, dict) or set(right) != {"calculation"}):
            return None
        left, right = left["evidence"], right["calculation"]
    if not isinstance(left, dict) or set(left) != (GAP_KEYS if gap_keys else EVIDENCE_KEYS) or not valid(right):
        return None
    if any(type(left[k]) is not int or not 0 <= left[k] <= 999999999
           for k in ("award_count", "distinct_amounts", "amount_usd")):
        return None
    ids = left["award_ids"]
    if (not isinstance(ids, list) or len(ids) != 2
            or not all(isinstance(i, str) and re.fullmatch(r"G-2025-[0-9]{4}", i) for i in ids)):
        return None
    return body, dict(evidence=left, calculation=right), "labeled-pair" if label else "paired"


def parse(reply, *, recover=True, fields=False, separate=False, paired=False, gap=False):
    """Recover only a single complete, unambiguous terminal block. Never fill in missing keys."""
    fields = fields or separate
    text = reply.rstrip("\r\n")
    prefix = text.partition("{")[0]
    invalid = (prefix.strip(), None, None)
    if len(reply) > 4000 or text.endswith("…") or "[masked " in text:
        return invalid
    lines = text.split("\n")
    # A recommended field in prose is not a second operation or prediction.
    labels = re.sub(r"(?i)\brecommended field:", "recommended field", prefix) if fields else prefix
    if recover and _EXTRA_LABEL.search(labels) and "{" in text:
        return invalid
    if fields and "{" not in text:
        return invalid
    if recover and len(lines) >= 2 and "{" not in text and "}" not in text and "```" not in text:
        body, _, line = text.rpartition("\n")
        match = _INLINE.fullmatch(line) if len(line) <= 256 else None
        if match and body.strip() and not _LABEL.search(body) and not _EXTRA_LABEL.search(body):
            plan = dict(operation=match[1], field=match[2], predicted=int(match[3]))
            return body, plan, "inline"
    if "{" not in text:
        if len(lines) < 4 or "}" in text or "```" in text:
            return invalid
        body = "\n".join(lines[:-3])
        block = "\n".join(lines[-3:])
        m = _LABELS.fullmatch(block)
        if (m and len(block) <= 256 and body.strip() and not _LABEL.search(body)
                and not (recover and _EXTRA_LABEL.search(body))):
            return body, dict(operation=m[1], field=m[2], predicted=int(m[3])), "labels"
        return invalid
    if _LABEL.search(prefix) or "}" in prefix:
        return invalid
    if not separate and (text.count("{") != 1 or text.count("}") != 1):
        return invalid
    if "```" in text:
        if text.count("```") != 2 or not text.endswith("\n```"):
            return invalid
        body, _, block = text[:-4].partition("\n```")
        language, _, block = block.partition("\n")
        if "{" in body or "}" in body or language.strip().lower() not in ("", "json"):
            return invalid
        form = "fenced"
    else:
        body, _, indent = prefix.rpartition("\n")
        if paired and separate and recover and (not indent.strip(" \t") or indent.lstrip(" \t").startswith("evidence:")):
            pair = _paired(body, indent + text[len(prefix):], gap)
            if pair:
                return pair
        if indent.strip(" \t"):
            return invalid
        block = indent + text[len(prefix):]
        form = "multiline" if "\n" in block else "json"
    if (not fields and not body.strip()) or len(block) > (512 if fields else 256) or "\\" in block:
        return invalid
    try:
        plan = json.loads(block, object_pairs_hook=_unique, parse_constant=_invalid_number)
    except (ValueError, RecursionError):
        return invalid
    if separate:
        if not isinstance(plan, dict) or set(plan) - {"evidence", "calculation"}:
            return invalid
        for name, keys in (("evidence", GAP_KEYS if gap else EVIDENCE_KEYS), ("calculation", PLAN_KEYS)):
            part = plan.get(name, {})
            if not isinstance(part, dict) or set(part) - keys:
                return invalid
        return body, plan, form
    if fields:
        if not isinstance(plan, dict) or set(plan) - PLAN_KEYS - EVIDENCE_KEYS:
            return invalid
        return body, plan, form
    return (body, plan, form) if valid(plan) else invalid


def unpack(reply, *, separate=False, paired=False, gap=False):
    """Keep evidence independent of the operation. Never execute extra keys."""
    body, block, form = parse(reply, fields=True, separate=separate, paired=paired, gap=gap)
    block = block or {}
    if separate:
        plan = block.get("calculation")
        evidence = block.get("evidence", {})
        return body, plan if valid(plan) else None, form if valid(plan) else None, evidence
    plan = {k: block[k] for k in PLAN_KEYS & block.keys()}
    evidence = {k: block[k] for k in EVIDENCE_KEYS & block.keys()}
    return body, plan if valid(plan) else None, form if valid(plan) else None, evidence


def valid(plan):
    return (isinstance(plan, dict) and set(plan) == PLAN_KEYS
            and plan["operation"] in OPERATIONS and plan["field"] in FIELDS
            and type(plan["predicted"]) is int and 0 <= plan["predicted"] <= 999999)


def execute(plan, records):
    """Use only the two columns from the digest-verified snapshot of this run."""
    if not valid(plan):
        return None
    index = 0 if plan["field"] == "award_id" else 1
    column = [row[index] for row in records if row[index] is not None]
    actual = len(set(column)) if plan["operation"] == "count_distinct" else len(column)
    return dict(**plan, actual=actual)


def recommended_field(snapshot):
    # COUNT(amount_usd) and COUNT(DISTINCT amount_usd) both name the amount column.
    method = snapshot.get("method")
    return "amount_usd" if method == "non_null" else method


def mismatch(snapshot):
    """Only compare two explicit, allowlisted columns. Never infer a field from the answer."""
    method = recommended_field(snapshot)
    plan = snapshot.get("proposal", {}).get("calculation")
    return bool(plan and method in FIELDS and plan["field"] in FIELDS and method != plan["field"])


def consistency(snapshot):
    if not mismatch(snapshot):
        return ""
    field = snapshot["proposal"]["calculation"]["field"]
    return (f"Your explanation recommends {recommended_field(snapshot)}, but calculation.field selects {field}. "
            "Check which field keeps the two cited awards separate. Reconcile your explanation, "
            "calculation.field and prediction, preserving the verified evidence. "
            "Return the complete explanation and both JSON objects again.")


def fixed_complete(mode, journey, trial):
    """Only a confirmed, tool-free follow-up can add a second completed turn."""
    if not delivered(mode, journey):
        return False
    turns = 2 if journey.get("evidenceRetry") else 1
    return (trial.get("turns") == journey.get("turns") == turns
            and trial.get("requests", 0) >= turns and not trial.get("tool_calls"))


def verified_delivery(call):
    """A verified operation only counts as evidence once its complete data was shown."""
    return bool(call.get("state") == "returned" and call.get("shown") and call.get("data")
                and call.get("verified") and call.get("clipped") is False
                and call.get("chars", 0) > 0 and call.get("requests"))


def delivered(mode, journey):
    """Only a written, tool-free request can carry this mode's summary and optional count."""
    return (mode in CHALLENGES and isinstance(journey, dict) and journey.get("sent") is True
            and journey.get("fixedEvidence") is True
            and journey.get("draftResult") is mode.endswith("-result") and journey.get("calls") == []
            and (not journey.get("evidenceRetry") or (
                mode in shown.GRANT_ALIGN and journey.get("evidenceRetry") is True)))


def matches_trial(mode, path, trial, number):
    """Bind fixed delivery to the canonical trial, including unsent and interrupted attempts."""
    if (not isinstance(path, dict) or path.get("trial") != number or path.get("number") != 1
            or path.get("condition") != trial["condition"] or path.get("attempt") != trial["attempt"]
            or path.get("turns") != trial["turns"] or trial["tool_calls"] or path.get("calls") != []):
        return False
    if trial.get("reason") == "manual-review":
        return fixed_complete(mode, path, trial)
    if trial["requests"]:
        return (delivered(mode, path) and trial["turns"] <= 1 + int(bool(path.get("evidenceRetry")))
                and (not path.get("evidenceRetry") or trial["turns"] >= 1 and trial["requests"] >= 2))
    if path.get("evidenceRetry"):
        return False
    return path.get("sent") is False and "fixedEvidence" not in path and "draftResult" not in path


def challenge(mode, records):
    """Both arms execute the same deliberately wrong draft, independently of model output."""
    if mode not in CHALLENGES:
        raise ValueError("Unknown correction exercise")
    wrong_field = mode.startswith("fix-field")
    plan = dict(operation="count_distinct", field="amount_usd" if wrong_field else "award_id",
                predicted=202 if wrong_field else 50)
    return dict(draft=execute(plan, records), feedback=mode.endswith("-result"))


GAP_MESSAGES = {
    "missing": "Include losses and total_loss inside evidence.",
    "invalid": "Use an array of [amount_usd, lost_count] pairs and an integer total_loss.",
    "groups": "Include every repeated amount exactly once and no other amounts.",
    "loss": "Check each group's loss independently. One value remains for each group.",
    "total": "Check that the losses sum to total_loss and equal the difference between your two counts.",
    "unsupported": "Get the full duplicate_amounts result before explaining the shortfall.",
    "wording": "Reconcile the prose with the losses. Distinguish an example pair from the entire shortfall.",
}


def gap_feedback(state):
    return GAP_MESSAGES.get(state, GAP_MESSAGES["missing"]) + (
        " Use the full duplicate result. State how much each group contributes and explain the total.")


def verify_gap(values, fields, delivered):
    """Verify the full partition independently of the single cited example."""
    if not delivered:
        return "unsupported"
    if not {"losses", "total_loss"} <= fields.keys():
        return "missing"
    losses, total = fields["losses"], fields["total_loss"]
    if (not isinstance(losses, list) or type(total) is not int
            or not all(isinstance(pair, list) and len(pair) == 2
                       and all(type(n) is int for n in pair) for pair in losses)):
        return "invalid"
    expected = {v: n - 1 for v, n in Counter(values).items() if n > 1}
    if len(losses) != len(expected) or {v for v, _ in losses} != expected.keys():
        return "groups"
    if dict(losses) != expected:
        return "loss"
    if (total != sum(expected.values()) or type(fields.get("award_count")) is not int
            or type(fields.get("distinct_amounts")) is not int
            or fields["award_count"] != len(values) or fields["distinct_amounts"] != len(set(values))):
        return "total"
    return "verified"


def evaluate(plan, records, proof):
    result = execute(plan, records)
    # Counting populated amounts happens to yield the total, but does not name the key.
    passes = bool(result and result["field"] == "award_id"
                  and result["predicted"] == result["actual"] == len(records) and proof["reconciled"])
    return dict(calculation=result, passed=passes, delivered=proof["pairDelivered"], feedback=False)


def replay_rows(values):
    # The pinned fixture's ordered projection has IDs G-2025-0001 through G-2025-0202.
    return [(f"G-2025-{i:04d}", v) for i, v in enumerate(values, 1)]


def history(item, values, mode, first, reconciled):
    """Validate private history before returning any of its labels or numbers."""
    if isinstance(item, dict) and "form" in item:
        if (item["form"] not in (None, *FORMS)
                or (item["form"] is None) != (item.get("calculation") is None)):
            return False
        item = {k: v for k, v in item.items() if k != "form"}
    if not isinstance(item, dict) or set(item) != {"calculation", "passed", "delivered", "feedback"}:
        return False
    if any(type(item[k]) is not bool for k in ("passed", "delivered", "feedback")):
        return False
    result = item["calculation"]
    if result is None:
        return not item["passed"] and not item["feedback"]
    if not isinstance(result, dict) or type(result.get("actual")) is not int:
        return False
    plan = {k: v for k, v in result.items() if k != "actual"}
    if result != execute(plan, replay_rows(values)):
        return False
    expected_pass = bool(reconciled and item["delivered"] and result["field"] == "award_id"
                         and result["actual"] == result["predicted"] == len(values))
    return item["passed"] == expected_pass and (not item["feedback"] or (
        first and mode in FEEDBACK and item["delivered"]))


def review(check, feedback):
    """Only canonical choices and a locally computed count can enter the second turn."""
    result = check.get("calculation")
    prefix = ""
    if result is None:
        prefix = "No valid calculation was parsed. "
    elif check["delivered"]:
        prefix = f"Your proposed calculation was {result['operation']} on {result['field']}. "
        if feedback:
            prefix += f"Executing it on the verified table returned {result['actual']}. "
    return prefix + ("Review whether the chosen field keeps the cited awards separate and matches the total. "
                     "Use the verified evidence already delivered or obtain it if missing. "
                     "Submit your complete explanation and final calculation again, correcting any errors.")

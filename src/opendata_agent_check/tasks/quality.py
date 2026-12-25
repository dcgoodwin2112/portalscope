"""Bounded submission checks. Diagnostic records contain no candidate text, keys or expected values."""

import json
import re
from decimal import Decimal
from fractions import Fraction

from . import grader, questions, shown
from .shown import KEYED, LINE
from .trace import TEXT, marked

VERSION = "portalscope/answer-quality/1"
COUNT = r"[0-9]{1,12}"
VECTOR = COUNT + r"(?:[ \t]+" + COUNT + r")"
LOOSE = COUNT + r"(?:(?:[ \t\n]+|[ \t]*,[ \t]*)" + COUNT + r")"


def result(shape, facts=None, valid=None, protocol=LINE):
    return dict(version=VERSION, protocol=protocol, shape=shape, facts=facts, format=valid)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate category")
    return obj


def keyed(text, expected):
    try:
        obj = json.loads(text, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        obj = None
    if (not isinstance(obj, dict) or obj.keys() != expected.keys()
            or not all(type(n) is int and 0 <= n < 10**12 for n in obj.values())):
        return result("invalid-object", None, False, KEYED)
    return result("object", obj == expected, True, KEYED)


def labeled(text, expected):
    names = {label.casefold(): label for label in expected}
    text = text.casefold()
    labels = "|".join(map(re.escape, sorted(names, key=len, reverse=True)))
    pair = re.compile(r"(" + labels + r")(?:\s*[:=]\s*|\s+)(" + COUNT + r")", re.ASCII)
    values = {}
    for index in range(len(expected)):
        match = pair.match(text)
        if not match:
            return None
        key = names[match[1]]
        if key in values:
            return None
        values[key] = int(match[2])
        text = text[match.end():]
        if index + 1 < len(expected):
            separator = re.match(r"(?:\s*[,;]\s*|\s+)", text)
            if not separator:
                return None
            text = text[separator.end():]
    return values if not text else None


def check(text, expected, protocol=LINE, *, integer=False):
    """Only a complete, unambiguous response can establish factual agreement."""
    if protocol not in (LINE, KEYED):
        raise ValueError("unsupported answer protocol")
    if not text or len(text) > TEXT or not text.strip():
        return result("missing", protocol=protocol)
    if protocol == LINE:
        text = text.replace("\r\n", "\n")
    # CR is legal JSON whitespace. Decode the original to reject raw CR in strings.
    visible = text.replace("\r", "") if protocol == KEYED else text
    if marked(visible) != visible or "REDACTED" in text:
        return result("masked", protocol=protocol)
    if protocol == KEYED:
        if text.strip(" \t\r\n") == grader.DECLINE:
            return result("declined", protocol=KEYED)
        return keyed(text, expected)
    text = text.strip()
    if text == grader.DECLINE:
        return result("declined")
    kind, answer = grader.read(text)
    marked_line = kind == "answer"
    body = answer if marked_line else text
    # The historical final-line rule permits preceding prose. Never mine
    # an incomplete list or a convenient substring of a longer claim.
    extra = marked_line and len(text.splitlines()) > 1
    if isinstance(expected, dict):
        repeat = "{%d}" % (len(expected) - 1)
        if re.fullmatch(LOOSE + repeat, body):
            ordered = [int(n) for n in re.findall(COUNT, body)]
            valid = marked_line and bool(re.fullmatch(VECTOR + repeat, body))
            return result("prose" if extra else "vector", None if extra else ordered == list(expected.values()), valid)
        pairs = labeled(body, expected)
        if pairs is not None and not extra:
            return result("labeled", pairs == expected, False)
    else:
        digits = grader._digits(body)
        number = grader._exact(digits)
        if number is not None:
            valid = marked_line and (not integer or bool(grader._INTEGER.fullmatch(digits)))
            return result("prose" if extra else "number", None if extra else number == Fraction(Decimal(expected)), valid)
    return result("unrecognized", None, False)


def grouped_check(text, expected, protocol):
    """A complete alternate representation can establish facts, never compliance."""
    if text and len(text) <= TEXT and grader.read(text)[0] == "declined":
        return result("declined", protocol=protocol)
    own = check(text, expected, protocol)
    if own["facts"] is not None or own["format"] is not False:
        return own
    other = check(text, expected, KEYED if protocol == LINE else LINE)
    if other["facts"] is not None:
        return result(other["shape"], other["facts"], False, protocol)
    # One whole-object wrapper, as in the format comparison. Never strip
    # arbitrary tokens or extract a candidate from surrounding model prose.
    wrapped = re.fullmatch(r"```(?:json)?[ \t]*\r?\n([\s\S]+?)\r?\n```", text.strip(), re.I)
    prefixed = re.fullmatch(r"ANSWER:[ \t]*(\{[\s\S]*\})", text.strip())
    if wrapped or prefixed:
        inner = check((wrapped or prefixed)[1], expected, KEYED)
        if inner["format"]:
            return result("fenced" if wrapped else "prefixed", inner["facts"], False, protocol)
    return own


def submission(text, expected):
    """Only an accepted object has an answer to retain in an opt-in trace."""
    diagnostic = grouped_check(text, expected, KEYED)
    if not diagnostic["format"]:
        return diagnostic, "no-answer", None
    candidate = json.dumps(json.loads(text), ensure_ascii=False, separators=(",", ":"))
    return diagnostic, "correct" if diagnostic["facts"] else "wrong", candidate


def line_grade(answer, expected, integer=False):
    if isinstance(expected, dict):
        key = questions.Key("string", " ".join(map(str, expected.values())))
    else:
        key = questions.Key("integer" if integer else "number", str(expected), tolerance="0")
    return grader.grade(key, answer)


def from_trial(trial, grade, expected, prompt, *, integer=False, protocol=LINE):
    if prompt != shown.version(protocol):
        return result("unsupported", protocol="unknown")
    if grade not in ("correct", "wrong", "no-answer"):
        return result("stopped" if grade != "skipped" else "skipped", protocol=protocol)
    if not trial:
        return result("missing", protocol=protocol)
    end, steps = trial["end"], trial["steps"]
    if trial["cut"] or not end or end.get("cut"):
        return result("clipped", protocol=protocol)
    if not steps or steps[-1]["kind"] != "reply":
        return result("missing", protocol=protocol)
    final = steps[-1]
    if final["stop"] != "end" or final["calls"] != 0:
        return result("stopped", protocol=protocol)
    if final.get("cut") or len(final["text"]) > TEXT:
        return result("clipped", protocol=protocol)
    if protocol == KEYED:
        diagnostic, outcome, candidate = submission(final["text"], expected)
        if (end["outcome"] != grade or outcome != grade or candidate != end.get("answer")
                or end["declined"] != (diagnostic["shape"] == "declined")):
            return result("inconsistent", protocol=protocol)
        return diagnostic
    kind, answer = grader.read(final["text"])
    if (end["outcome"] != grade or end["declined"] != (kind == "declined")
            or (kind == "answer") != (grade in ("correct", "wrong")) or end.get("answer") != answer):
        return result("inconsistent")
    # Cleaning can change a reply. Withhold the diagnosis when its saved
    # form could not have produced the grade, even if both excerpts agree.
    if answer is not None and line_grade(answer, expected, integer) != grade:
        return result("inconsistent")
    if kind == "declined":
        return result("declined")
    if isinstance(expected, dict) and trial.get("asked", {}).get("answer_format"):
        return grouped_check(final["text"], expected, protocol)
    return check(final["text"], expected, integer=integer)


def totals(rows):
    """A scheduled denominator per question, setup and protocol, including unknowns."""
    protocols = {r["quality"]["protocol"] for r in rows}
    if len(protocols) != 1:
        raise ValueError("answer protocols cannot be pooled")
    summary = dict(protocol=protocols.pop(), scheduled=len(rows),
                   strict=sum(r["grade"] == "correct" for r in rows))
    for name in ("facts", "format", "delivery"):
        values = [r["delivered"] if name == "delivery" else r["quality"][name] for r in rows]
        summary[name] = dict(passed=values.count(True), failed=values.count(False), unknown=values.count(None))
    return summary


def summary_line(summary):
    n = summary["scheduled"]
    parts = [summary["protocol"], f"strict {summary['strict']}/{n}"]
    for name in ("facts", "format", "delivery"):
        group = summary[name]
        parts.append(f"{name} {group['passed']}/{n} · {group['unknown']} unknown")
    return " | ".join(parts)


def status(value):
    return {True: "pass", False: "fail", None: "unknown"}[value]


def detail(item):
    return (f"{item['protocol']} · facts {status(item['facts'])} · format {status(item['format'])}"
            f" · {item['shape']}")


def fixture(reply, expected, protocol=LINE, delivery=None):
    diagnostic = check(reply, expected, protocol)
    if protocol == LINE:
        kind, answer = grader.read(reply)
        grade = "no-answer" if kind != "answer" else line_grade(answer, expected)
    else:
        grade = "no-answer" if not diagnostic["format"] else "correct" if diagnostic["facts"] else "wrong"
    return dict(grade=grade, quality=diagnostic, delivered=delivery)


def replay(groups, labeled_count, bare_count, passed):
    vector = " ".join(map(str, groups.values()))
    names = " ".join(f"{k} {v}" for k, v in groups.items())
    return [fixture(text, groups, delivery=True) for text in
            ["ANSWER: " + vector] * passed + [names] * labeled_count + [vector] * bare_count]


def demo():
    """Reconstructed response shapes and a separate pilot using different, unequal counts."""
    from .paths import GROUPS
    rows = replay(GROUPS, 15, 1, 16)
    expected = dict(zip(GROUPS, (12, 27, 34, 19)))
    swapped = {**expected, "Competitive": 27, "Continuation": 12}
    missing = dict(list(expected.items())[:-1])
    pairs = [
        ("missing-marker", "12 27 34 19", json.dumps(expected)),
        ("swapped", "ANSWER: 27 12 34 19", json.dumps(swapped)),
        ("reordered", "Formula 19 Competitive 12 Cooperative agreement 34 Continuation 27",
         json.dumps(dict(reversed(expected.items())))),
        ("missing-group", "ANSWER: 12 27 34", json.dumps(missing)),
        ("extra-group", "ANSWER: 12 27 34 19 7", json.dumps({**expected, "Other": 7})),
        ("duplicate", "ANSWER: 12 27 34 19 19", json.dumps(expected)[:-1] + ', "Formula":19}'),
        ("complete", "ANSWER: 12 27 34 19", json.dumps(expected)),
    ]
    cases = [dict(case=name, line=fixture(line, expected), keyed=fixture(obj, expected, KEYED))
             for name, line, obj in pairs]
    return dict(version=VERSION, trials=rows, summary=totals(rows), cases=cases,
                line=totals([case["line"] for case in cases]), keyed=totals([case["keyed"] for case in cases]))


def demo_lines(data):
    yield "Synthetic replay · 32 grouped replies · 15 labeled and one bare vector lack the required marker."
    yield summary_line(data["summary"])
    yield "Matched synthetic cases · independent protocols · no model or delivery study"
    for name in ("line", "keyed"):
        yield summary_line(data[name])
    for case in data["cases"]:
        yield case["case"] + " · " + " | ".join(detail(case[k]["quality"]) for k in ("line", "keyed"))

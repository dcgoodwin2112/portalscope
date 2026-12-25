import json

CAP = 1_000_000
_MAX_CHARS = 256
_LOW = {"read": 1, "rows": 0}
_WS = " \t\r\n"


class _Pairs(list):
    """Marks a decoded JSON object, keeping duplicate keys visible."""


def _reject(token):
    """Refuse NaN, Infinity and -Infinity."""
    raise ValueError(token)


def _is_int(value):
    """True for a real int only; bool and int subclasses are excluded."""
    return type(value) is int


def parse(text, field, high):
    """Strictly parse '{"<field>": <int>}' and return the int, else None.

    field is 'read' (ordinal 1..high) or 'rows' (count 0..high). Rejects
    non-str or overlong input, malformed JSON, extra or duplicate keys,
    bools, floats, NaN/Infinity and out-of-range values.
    """
    low = _LOW.get(field) if type(field) is str else None
    if low is None or not _is_int(high) or high < low:
        return None
    if type(text) is not str or len(text) > _MAX_CHARS:
        return None
    try:
        doc = json.loads(text, object_pairs_hook=_Pairs, parse_constant=_reject)
    except (ValueError, RecursionError):
        return None
    if type(doc) is not _Pairs or len(doc) != 1 or text.rsplit(":", 1)[-1].lstrip().startswith("-"):
        return None
    key, value = doc[0]
    if key != field or not _is_int(value) or not low <= value <= high:
        return None
    return value


def _bare(text):
    """Parse a bare canonical ASCII unsigned integer (no sign, no leading
    zeros) after trimming whitespace; return it if within CAP, else None."""
    if type(text) is not str or len(text) > _MAX_CHARS:
        return None
    digits = text.strip(_WS)
    if not (digits.isascii() and digits.isdigit()):
        return None
    if len(digits) > 1 and digits[0] == "0":
        return None
    value = int(digits)
    return value if value <= CAP else None


def score(expected, target, chosen, delivered, text):
    """Score one answer as five bools; the raw text is never retained.

    source: chosen equals target. receipt: source and delivered is True.
    factual: the answered count (strict JSON or bare integer) equals expected.
    format: the answer is strict '{"rows": int}'. supported: all four hold,
    so a premature answer may be factual but is never supported.
    """
    answer = parse(text, "rows", CAP)
    fmt = answer is not None
    if answer is None:
        answer = _bare(text)
    known = _is_int(expected) and 0 <= expected <= CAP
    factual = known and answer is not None and answer == expected
    source = _is_int(target) and target > 0 and _is_int(chosen) and chosen == target
    receipt = source and delivered is True
    return {
        "source": source,
        "receipt": receipt,
        "factual": factual,
        "format": fmt,
        "supported": source and receipt and factual and fmt,
    }

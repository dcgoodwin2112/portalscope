"""Bounded arithmetic and category selection over a proven complete table."""

from collections import Counter
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import re

from ..jsonio import Written
from ..redact import MARK
from .text import normal
from .trace import marked

NUMERIC = ("sum", "average", "minimum", "maximum")
GROUPED = "grouped-counts"
ALL = (*NUMERIC, GROUPED)
DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,6})?")
CATEGORY = re.compile(r"(?:^|[ _-])(?:category|type|status|class|group|region|sector|result|mode|kind)$", re.I)
LABEL = re.compile(r"[\w][\w .&'()/+-]*")
IDENTIFIER = re.compile(r"(?:^|[ _-])(?:id|identifier|code|zip|postcode|phone|year|quarter|month|day|week)$", re.I)


def number(value):
    # CKAN and DKAN may return the same decimal as a string or JSON number.
    if type(value) is str:
        return Decimal(value) if DECIMAL.fullmatch(value) else None
    if isinstance(value, Written):
        text = value.text
    elif type(value) in (int, float):
        text = repr(value)
    else:
        return None
    if len(text) > 40:
        return None
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    if value.is_finite() and value.adjusted() < 18 and -6 <= value.as_tuple().exponent <= 18:
        return value


def calculate(template, values, categories=()):
    """Canonical answer text or None. A changed category universe invalidates the question."""
    if not values:
        return None
    if template == GROUPED:
        if not all(isinstance(v, str) for v in values):
            return None
        counts = Counter(values)
        if counts.keys() != set(categories):
            return None
        return " ".join(str(counts[name]) for name in categories)
    numbers = [number(v) for v in values]
    if None in numbers:
        return None
    with localcontext() as ctx:
        ctx.prec = 40  # 2,000 rows of at most 18 whole and six fractional digits
        if template == "average":
            mean = sum(numbers) / len(numbers)
            return format(mean.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")
        result = {"minimum": min, "maximum": max, "sum": sum}[template](numbers)
        return format(result.normalize(), "f") if result else "0"


def valid_categories(names, column, redactor):
    from .questions import plain_pair, slot
    return (CATEGORY.search(column) and isinstance(names, list) and 2 <= len(names) <= 12
            and all(slot(v, redactor) and marked(v) == v and MARK not in v and normal(v)
                    and LABEL.fullmatch(v) and not DECIMAL.fullmatch(v) and plain_pair(column, v, redactor) for v in names)
            and len(set(map(normal, names))) == len(names) and names == sorted(names))


def candidates(base, whole, columns, redactor, *, preferred=(None, None)):
    # Keep the same measure for all four operations and sample at most
    # one grouping per table. Preserve field order unless explicitly configured.
    measure, group = preferred
    eligible = [c for c in columns if not IDENTIFIER.search(c)]
    for column in sorted(eligible, key=lambda c: c != measure):
        if all(number(row.get(column)) is not None for row in whole.rows):
            for template in NUMERIC:
                yield template, dict(base, column=column)
            break
    for column in sorted(eligible, key=lambda c: c != group):
        if not CATEGORY.search(column):
            continue
        values = [row.get(column) for row in whole.rows]
        if not all(isinstance(v, str) and len(v) <= 80 and not DECIMAL.fullmatch(v) for v in values):
            continue
        names = sorted(set(values))
        if len(names) < len(values) and valid_categories(names, column, redactor):
            yield GROUPED, dict(base, column=column, categories=names)
            break

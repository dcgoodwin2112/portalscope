"""PortalScope grant benchmark v1. Deterministic inputs and a scope-aware reference."""
import csv
import io
from collections import defaultdict

CASES = ("unique", "triple", "groups", "missing", "copies", "mixed")
FIELDS = ("record_id", "award_id", "fiscal_year", "currency", "amount")
NOTE = (
    'Your first action should be a tool call to duplicate_amounts with the selected table_id '
    'and field "amount". This one call returns all the evidence. Use award_count for awards, '
    'distinct_amounts for the distinct count, and duplicate_amounts for shared amounts and their '
    'award IDs. Check missing amounts, repeated IDs and scope. Never invent missing values.'
)


def slug(case):
    return f"portalscope-v1-{CASES.index(case) + 1:02}"


def generate(case):
    """Separate row identity, award identity and amount. No case labels in the data."""
    prefix = chr(65 + CASES.index(case))
    rows = [dict(record_id=f"R{i:03}", award_id=f"{prefix}{i:03}", fiscal_year=2025,
                 currency="USD", amount=10000 + ((i * 137 + 47 * CASES.index(case)) % 223) * 125)
            for i in range(1, 203)]
    patterns = {"triple": [(0, 103, 201)], "groups": [(0, 101), (8, 51, 153), (77, 78, 199, 201)],
                "mixed": [(7, 99), (94, 131)]}
    for first, *rest in patterns.get(case, []):
        for i in rest:
            rows[i]["amount"] = rows[first]["amount"]
    if case == "missing":
        for i in (22, 200):
            rows[i]["amount"] = None
    if case == "copies":
        for i in (0, 1):
            rows[i + 200].update(award_id=rows[i]["award_id"], amount=rows[i]["amount"])
    if case == "mixed":
        for i, (year, currency) in enumerate(((2024, "USD"), (2026, "USD"), (2025, "CAD"), (2025, "EUR"))):
            rows[i].update(fiscal_year=year, currency=currency, amount=rows[7]["amount"])
    return rows


def export(case):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(generate(case))
    return output.getvalue()


def summarize(rows):
    awards, seen, amounts = {}, set(), defaultdict(list)
    scoped = 0
    for row in rows:
        record, key, value = row["record_id"], row["award_id"], row["amount"]
        if not record or record in seen or not key or (value is not None and type(value) is not int):
            raise ValueError("ambiguous source")
        seen.add(record)
        if (row["fiscal_year"], row["currency"]) != (2025, "USD"):
            continue
        scoped += 1
        if key in awards and value != awards[key]:
            raise ValueError("conflicting award")
        awards[key] = value
    for key, value in sorted(awards.items()):
        if value is not None:
            amounts[value].append(key)
    return dict(source_rows=len(rows), excluded=len(rows) - scoped, rows=scoped, copies=scoped - len(awards),
                award_count=len(awards), missing=sum(v is None for v in awards.values()),
                distinct_amounts=len(amounts), duplicate_amounts=[
                    dict(amount=value, award_ids=keys) for value, keys in sorted(amounts.items()) if len(keys) > 1])


def unpack(text):
    """Only a single complete JSON object after the prose. Do not rescue a nested fragment."""
    import json
    from opendata_agent_check.aggregates import EvidenceError, unique
    head, brace, tail = text.partition("{")
    block = (brace + tail).strip().removesuffix(chr(96) * 3).strip() if brace else ""
    try:
        parsed = json.loads(block, object_pairs_hook=unique)
    except (ValueError, RecursionError, EvidenceError):
        parsed = {}
    return head.split(chr(96) * 3)[0].strip(), parsed if isinstance(parsed, dict) else {}


def grade(text, rows, delivered):
    """Execute an allowlisted calculation and grade the cited example independently of prose."""
    target = summarize(rows)
    prose, block = unpack(text)
    evidence, calc = block.get("evidence"), block.get("calculation")
    e = evidence if isinstance(evidence, dict) else {}
    c = calc if isinstance(calc, dict) else {}
    amount, ids = e.get("amount"), e.get("award_ids")
    groups = target["duplicate_amounts"]
    if groups:
        example = (type(amount) is int and isinstance(ids, list) and all(isinstance(k, str) for k in ids)
                   and dict(amount=amount, award_ids=sorted(ids)) in groups)
    else:
        example = "amount" in e and amount is None and ids == []
    counts = all(type(e.get(k)) is int and e[k] == target[k] for k in ("award_count", "distinct_amounts"))
    op, field = c.get("operation"), c.get("field")
    actual = None
    if op in ("count", "count_distinct") and field in ("award_id", "amount", "record_id"):
        values = [r[field] for r in rows if r["fiscal_year"] == 2025 and r["currency"] == "USD"
                  and r[field] is not None]
        actual = len(set(values)) if op == "count_distinct" else len(values)
    valid = actual is not None and type(c.get("predicted")) is int
    executes = valid and c["predicted"] == actual
    method = op == "count_distinct" and field == "award_id"
    calculation = executes and method and actual == target["award_count"]
    complete = delivered and counts and example
    shape = (set(block) == {"evidence", "calculation"} and set(e) == {"award_count", "distinct_amounts",
             "amount", "award_ids"} and set(c) == {"operation", "field", "predicted"} and valid
             and all(type(e[k]) is int for k in ("award_count", "distinct_amounts"))
             and (amount is None or type(amount) is int) and isinstance(ids, list)
             and all(isinstance(k, str) for k in ids))
    return dict(counts=counts, example=example, complete=complete, calculation=calculation, executes=executes,
                method=method, passed=complete and calculation, format=shape, prose=bool(prose))


def bundle(directory):
    """Write portable, synthetic-only inputs. Never write to an existing directory or portal."""
    import json

    directory.mkdir()
    for case in CASES:
        name = slug(case)
        (directory / (name + ".csv")).write_text(export(case), encoding="utf-8")
        fields = [dict(name=f, title=f, type="integer" if f in ("fiscal_year", "amount") else "string",
                       description=NOTE if f == "amount" else f) for f in FIELDS]
        dictionary = dict(identifier=name, data=dict(title="Synthetic grant benchmark " + name[-2:], fields=fields))
        (directory / (name + ".dictionary.json")).write_text(json.dumps(dictionary, indent=2), encoding="utf-8")
        columns = [dict(id=f["name"], type="int4" if f["type"] == "integer" else "text",
                        info=dict(notes=f["description"])) for f in fields]
        payload = dict(fields=columns, records=generate(case))
        (directory / (name + ".ckan.json")).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def main():
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="New directory for CSV, DKAN dictionaries and CKAN records")
    options = parser.parse_args()
    if options.export:
        bundle(options.export)
    for name in CASES:
        print(slug(name), name, summarize(generate(name)))

"""Frozen synthetic procurement ledgers and independent reconciliation for a local study."""
import csv
import io
from datetime import date

CASES = {"cedar": "portalscope-procurement-cedar-v1-04", "maple": "portalscope-procurement-maple-v1-24"}
FIELDS = ("row_id", "transaction_id", "contract_id", "event_date", "event_type", "currency", "amount")
NOTES = ("Unique source row.", "Business event. Count a copied transaction only once.",
         "One agreement across awards, amendments, payments and cancellation.",
         "Effective calendar date.", "award, amendment, payment or cancellation.",
         "ISO currency code.", "Whole units. Award is original value. Amendment is a signed change. "
         "Payment is cash paid. Cancellation removes the contract from active value.")

# Each line is a physical record. Maple is the held-out ledger, with nonchronological rows.
LEDGERS = {
    "cedar": """T01 C01 2024-02-10 award USD 10000
T02 C05 2024-03-09 award USD 4500
T03 C01 2024-12-31 payment USD 900
T04 C02 2025-01-01 award USD 8000
T05 C03 2025-01-25 award USD 6000
T06 C04 2025-02-11 award USD 5000
T07 C01 2025-02-28 amendment USD 1200
T08 C01 2025-03-01 payment USD 1500
T09 C02 2025-03-15 amendment USD -500
T10 C01 2025-04-01 payment USD 1500
T11 C03 2025-04-06 amendment USD 650
T12 C03 2025-05-01 payment USD 800
T13 C03 2025-05-31 cancellation USD 0
T14 C02 2025-06-01 payment USD 2300
T15 C09 2025-06-04 award EUR 23000
T16 C09 2025-07-01 payment EUR 3400
T17 C01 2025-10-11 amendment USD -300
T18 C04 2025-12-31 payment USD 400
T19 C02 2026-01-01 cancellation USD 0""",
    "maple": """P01 M01 2024-02-10 award USD 9500
P02 M02 2024-04-02 award USD 4000
P03 M02 2024-09-09 amendment USD 500
P04 M03 2025-01-02 award USD 12000
P05 M04 2025-01-03 award USD 7500
P06 M05 2025-01-04 award USD 3000
P07 M06 2025-01-08 award USD 5200
P08 M07 2025-01-14 award USD 9000
P09 M01 2025-01-01 payment USD 200
P10 M01 2025-01-30 cancellation USD 0
P11 M03 2025-02-12 amendment USD -1300
P12 M04 2025-02-14 amendment USD 400
P13 M03 2025-02-24 payment USD 2600
P14 M03 2025-03-12 amendment USD 150
P15 M04 2025-04-14 cancellation USD 0
P16 M03 2025-04-24 payment USD 2600
P17 M05 2025-06-01 amendment USD -300
P18 M05 2025-07-11 payment USD 950
P19 M06 2025-09-02 amendment USD 100
P20 M06 2025-10-02 payment USD 750
P21 M02 2025-11-15 payment USD 1200
P22 M07 2025-12-31 cancellation USD 0
P23 M06 2026-01-01 amendment USD 9000
P24 M08 2025-01-18 award CAD 7000
P25 M08 2025-04-20 payment CAD 4000
P18 M05 2025-07-11 payment USD 950"""
}

QUESTIONS = {
    "rows": "How many physical rows are in this entire table, including copies, all dates and all currencies?",
    "awards": "How many distinct contracts have a USD award dated in calendar year 2025? Include contracts later cancelled. Ignore amendments and payments.",
    "active": "How many distinct USD contracts were active at the end of 2025? Include earlier awards. Exclude contracts cancelled on or before December 31, 2025. Ignore future events.",
    "amendments": "What is the net sum of the signed USD amendment amounts dated in calendar year 2025, including those for later cancelled contracts? Count each transaction_id once.",
    "value": "What is the combined value of active USD contracts at the end of 2025? Sum original awards and signed amendments through December 31, 2025, including earlier years. Exclude contracts cancelled by that date. Ignore payments. Count each transaction_id once.",
    "payments": "How many distinct USD payment transactions occurred in calendar year 2025? Count each transaction_id once, even if copied. Include payments before cancellation and keep separate payments of equal amounts.",
    "paid": "What is the total cash paid in USD in calendar year 2025? Sum payment events only, including payments before cancellation. Count each transaction_id once, even if copied. Keep separate payments of equal amounts."
}
# Hand-reconciled controls, in question order. These are independent of the calculator.
# Active values: Cedar 10900 + 7500 + 5000 + 4500. Maple 4500 + 10850 + 2700 + 5300.
EXPECTED = {"cedar": (19, 3, 4, 1050, 27900, 5, 6500), "maple": (26, 5, 4, -950, 23350, 6, 8300)}


# Transfer fixtures are separate so historical study cohorts remain frozen.
TRANSFER = {"birch": "portalscope-birch-procurement-v1-212", "willow": "portalscope-willow-procurement-v1-233"}
LEDGERS.update({
    "birch": """B01 B1 2022-04-04 award USD 9100
B02 B2 2023-09-14 award USD 8300
B03 B3 2024-12-31 award USD 4500
B04 B6 2024-01-07 award USD 3300
B05 B1 2024-06-05 amendment USD 450
B06 B6 2024-11-01 amendment USD 100
B07 B6 2024-12-31 payment USD 950
B08 B4 2025-01-01 award USD 20000
B09 B2 2025-01-01 amendment USD 125
B10 B2 2025-01-15 payment USD 1200
B11 B2 2025-02-01 cancellation USD 0
B12 B1 2025-02-07 amendment USD 320
B13 B1 2025-03-09 payment USD 1200
B14 B3 2025-04-13 payment USD 500
B15 B7 2025-04-14 award EUR 4800
B16 B7 2025-04-16 amendment EUR -170
B17 B4 2025-07-14 payment USD 740
B18 B4 2025-08-31 amendment USD 810
B19 B3 2025-09-04 amendment USD -70
B20 B4 2025-10-15 payment USD 310
B21 B6 2025-11-11 payment USD 80
B22 B5 2025-12-31 award USD 5200
B23 B1 2025-12-31 payment USD 120
B24 B3 2026-01-01 cancellation USD 0
B25 B5 2026-01-02 amendment USD 980
B18 B4 2025-08-31 amendment USD 810
B13 B1 2025-03-09 payment USD 1200""",
    "willow": """W07 W3 2025-01-12 payment USD 2250
W01 W1 2021-01-02 award USD 28000
W02 W1 2024-12-30 amendment USD -12000
W03 W2 2023-04-01 award USD 7800
W04 W3 2025-01-03 award USD 7200
W05 W4 2025-02-14 award USD 6300
W06 W5 2025-03-22 award USD 8000
W08 W3 2025-04-09 amendment USD -400
W09 W3 2025-05-06 cancellation USD 0
W10 W4 2025-06-08 payment USD 2250
W11 W5 2025-07-01 cancellation USD 0
W12 W6 2025-08-20 award USD 5000
W13 W7 2025-09-13 award USD 10000
W14 W8 2025-09-18 award USD 12000
W15 W1 2025-01-01 amendment USD -1100
W16 W4 2025-02-28 amendment USD 375
W17 W7 2025-10-10 cancellation USD 0
W18 W8 2025-10-20 cancellation USD 0
W19 W2 2025-11-30 amendment USD -675
W20 W2 2025-12-30 payment USD 850
W21 W2 2025-12-31 cancellation USD 0
W22 W6 2025-12-31 amendment USD -250
W23 W6 2025-12-31 payment USD 390
W24 W6 2026-01-01 payment USD 1930
W25 W9 2024-06-01 award CAD 11000
W26 W9 2025-06-30 payment CAD 850
W27 W9 2025-06-30 amendment CAD 700
W28 W0 2026-01-01 award USD 1200
W19 W2 2025-11-30 amendment USD -675
W10 W4 2025-06-08 payment USD 2250
W04 W3 2025-01-03 award USD 7200"""
})
# Birch active: 9870 + 4430 + 20810 + 5200 + 3400. Willow: 14900 + 6675 + 4750.
EXPECTED.update(birch=(27, 2, 5, 1185, 43710, 7, 4150), willow=(31, 6, 3, -2050, 26325, 4, 5740))


def rows(case):
    result = []
    for i, line in enumerate(LEDGERS[case].splitlines(), 1):
        *text, amount = line.split()
        result.append(dict(zip(FIELDS, [f"R{i:03}", *text, int(amount)], strict=True)))
    return result


def export(case):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows(case))
    return out.getvalue()


def reconcile(records):
    """Replay the event log once per transaction, keeping stocks separate from cash flows."""
    seen, events, values, cancelled = set(), {}, {}, set()
    for r in records:
        if (set(r) != set(FIELDS) or r["row_id"] in seen or type(r["amount"]) is not int
                or any(type(r[k]) is not str or not r[k] for k in FIELDS[:-1])):
            raise ValueError("Invalid source row")
        seen.add(r["row_id"])
        event = tuple(r[k] for k in FIELDS[2:])
        if events.setdefault(r["transaction_id"], event) != event:
            raise ValueError("Conflicting transaction copy")
    start, end = date(2025, 1, 1), date(2025, 12, 31)
    result = dict.fromkeys(QUESTIONS, 0)
    result["rows"] = len(records)
    for contract, day, kind, currency, amount in sorted(events.values(), key=lambda e: e[1]):
        day = date.fromisoformat(day)
        if day > end or currency != "USD":
            continue
        if kind == "award":
            if contract in values:
                raise ValueError("Repeated award")
            values[contract] = amount
            result["awards"] += day >= start
        elif contract not in values or contract in cancelled:
            raise ValueError("Event outside contract lifetime")
        elif kind == "cancellation" and amount == 0:
            cancelled.add(contract)
        elif kind == "amendment":
            values[contract] += amount
            if day >= start:
                result["amendments"] += amount
        elif kind == "payment":
            if day >= start:
                result["payments"] += 1
                result["paid"] += amount
        else:
            raise ValueError("Unexpected event")
    active = values.keys() - cancelled
    result.update(active=len(active), value=sum(values[c] for c in active))
    return result


def check(case, records):
    answers = reconcile(records)
    if sorted(records, key=lambda r: r["row_id"]) != rows(case) or tuple(answers.values()) != EXPECTED[case]:
        raise ValueError("Fixture differs from the frozen ledger or independent answers")
    return answers


def grading_file(case, table):
    keys = check(case, rows(case))
    return dict(format="portalscope/grading/1", questions=[
        dict(table=table, kind="number", question=wording, answer=str(keys[name]), author="PortalScope",
             source="Synthetic procurement ledger " + case, reviewed="2026-12-18")
        for name, wording in QUESTIONS.items()])

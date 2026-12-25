"""Materialized per-contract and per-payment snapshots for the frozen procurement ledgers."""
import csv
from dataclasses import dataclass
import io
import sqlite3

from tools import procurement as raw

CUTOFF = "2025-12-31"
SLUGS = {
    "cedar-contracts": "portalscope-cedar-contracts-2025-v1-12",
    "cedar-payments": "portalscope-cedar-payments-2025-v1-149",
    "maple-contracts": "portalscope-maple-contracts-2025-v1-12",
    "maple-payments": "portalscope-maple-payments-2025-v1-08",
}
CONTRACTS = {
    "contract_id": "One row per contract awarded through December 31, 2025.",
    "currency": "Currency of the contract. Monetary fields are in whole units.",
    "award_date": "Date of the original award.",
    "original_award": "Original value before amendments.",
    "net_amendments_2025": "Signed changes in calendar 2025, including changes before cancellation.",
    "net_amendments_to_date": "All signed changes from award through December 31, 2025.",
    "status_at_year_end": "Active or cancelled as of December 31, 2025.",
    "amended_value": "Original plus changes through year-end, retained for cancelled contracts too.",
}
PAYMENTS = {
    "transaction_id": "One payment per transaction. Multiple source copies count once.",
    "contract_id": "Original agreement. Payments before cancellation are retained.",
    "payment_date": "Effective date of payment. Includes prior years.",
    "currency": "Currency of this payment.",
    "amount": "Whole units paid. Distinct transactions can have equal amounts.",
    "source_rows": "Physical source records for this payment. Do not multiply the amount by this count.",
}


@dataclass(frozen=True)
class Table:
    slug: str
    title: str
    description: str
    notes: dict
    records: list

    def numeric(self, key):
        return type(self.records[0][key]) is int

    def export(self):
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=self.notes, lineterminator="\n")
        writer.writeheader()
        writer.writerows(self.records)
        return out.getvalue()


def project(records):
    """One event per transaction, one currency per contract. Do not publish portfolio totals."""
    raw.reconcile(records)
    events, contracts, payments = {}, {}, {}
    for r in records:
        events.setdefault(r["transaction_id"], []).append(r)
    for tx, copies in sorted(events.items(), key=lambda item: item[1][0]["event_date"]):
        r = copies[0]
        cid, day, kind = r["contract_id"], r["event_date"], r["event_type"]
        currency, amount = r["currency"], r["amount"]
        if kind == "payment":
            payments[tx] = dict(transaction_id=tx, contract_id=cid, payment_date=day,
                                currency=currency, amount=amount, source_rows=len(copies))
        if day > CUTOFF:
            continue
        if kind == "award":
            if cid in contracts:
                raise ValueError("Repeated contract")
            contracts[cid] = dict(contract_id=cid, currency=currency, award_date=day, original_award=amount,
                                  net_amendments_2025=0, net_amendments_to_date=0,
                                  status_at_year_end="active", amended_value=amount)
        elif cid not in contracts or contracts[cid]["currency"] != currency:
            raise ValueError("Missing or incompatible contract")
        elif kind == "amendment":
            contract = contracts[cid]
            contract["net_amendments_to_date"] += amount
            contract["amended_value"] += amount
            if day >= "2025-01-01":
                contract["net_amendments_2025"] += amount
        elif kind == "cancellation":
            contracts[cid]["status_at_year_end"] = "cancelled"
        elif kind != "payment":
            raise ValueError("Unknown event")
    return {k: [items[i] for i in sorted(items)] for k, items in
            (("contracts", contracts), ("payments", payments))}


def verify(case, source, views):
    """Independent SQL over physical rows verifies every field and all six private answers."""
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE ledger (row_id PRIMARY KEY, tx, cid, day, kind, cur, amount INTEGER)")
        db.executemany("INSERT INTO ledger VALUES (?,?,?,?,?,?,?)",
                       [tuple(r[k] for k in raw.FIELDS) for r in source])
        db.executescript("""
            CREATE VIEW events AS SELECT DISTINCT tx,cid,day,kind,cur,amount FROM ledger;
            CREATE VIEW contracts AS
              SELECT cid,cur,MIN(day), SUM(amount) FILTER (WHERE kind='award'),
                SUM(CASE WHEN kind='amendment' AND day LIKE '2025-%' THEN amount ELSE 0 END),
                SUM(CASE WHEN kind='amendment' THEN amount ELSE 0 END),
                CASE WHEN MAX(kind='cancellation') THEN 'cancelled' ELSE 'active' END,
                SUM(amount) FILTER (WHERE kind IN ('award','amendment'))
              FROM events WHERE day<'2026-01-01' GROUP BY cid,cur;
            CREATE VIEW payments AS SELECT tx,cid,day,cur,amount,COUNT(*)
              FROM ledger WHERE kind='payment' GROUP BY tx,cid,day,cur,amount;
        """)
        for name, fields in (("contracts", CONTRACTS), ("payments", PAYMENTS)):
            oracle = db.execute("SELECT * FROM "+name+" ORDER BY 1").fetchall()
            if [tuple(r[k] for k in fields) for r in views[name]] != oracle:
                raise ValueError("Derived rows differ from the independent projection")
    finally:
        db.close()
    usd = [r for r in views["contracts"] if r["currency"] == "USD"]
    active = [r for r in usd if r["status_at_year_end"] == "active"]
    paid = [p for p in views["payments"] if p["currency"] == "USD" and p["payment_date"].startswith("2025-")]
    got = (sum(r["award_date"].startswith("2025-") for r in usd), len(active),
           sum(r["net_amendments_2025"] for r in usd), sum(r["amended_value"] for r in active),
           len(paid), sum(p["amount"] for p in paid))
    if got != raw.EXPECTED[case][1:]:
        raise ValueError("Views changed the benchmark answers")


TRANSFER_VIEWS = {
    "birch-contracts": "portalscope-birch-contracts-v1-68",
    "birch-payments": "portalscope-birch-payments-v1-31",
    "willow-contracts": "portalscope-willow-contracts-v1-144",
    "willow-payments": "portalscope-willow-payments-v1-64",
}
TRANSFER_ANNUAL = {
    "birch-annual": "portalscope-birch-amendments-v1-34",
    "willow-annual": "portalscope-willow-amendments-v1-68",
}


def tables(views=False, *, transfer=False):
    result = {}
    cases, slugs = (raw.TRANSFER, TRANSFER_VIEWS) if transfer else (raw.CASES, SLUGS)
    for case, slug in cases.items():
        source = raw.rows(case)
        raw.check(case, source)
        title = "Procurement ledger " + case.title()
        if not views:
            result[case] = Table(slug, title, "Invented procurement transactions for PortalScope local testing. "
                                 "Amounts are in whole currency units.", dict(zip(raw.FIELDS, raw.NOTES, strict=True)), source)
            continue
        projected = project(source)
        verify(case, source, projected)
        for name, label, fields in (("contracts", "Contracts at 2025 year end", CONTRACTS),
                                    ("payments", "Distinct payments", PAYMENTS)):
            key = case+"-"+name
            result[key] = Table(slugs[key], label+" "+case.title(),
                                f"Synthetic snapshot derived from {title}. {next(iter(fields.values()))} "
                                "All currencies. Amounts are in whole currency units.", fields, projected[name])
    return result


ANNUAL_SLUGS = {
    "cedar-annual": "portalscope-cedar-amendments-2025-v1-1546",
    "maple-annual": "portalscope-maple-amendments-2025-v1-792",
}
ANNUAL_FIELDS = {
    "transaction_id": "One distinct amendment transaction, including changes before cancellation.",
    "contract_id": "Original agreement. Multiple amendments may refer to the same contract.",
    "amendment_date": "Effective date in calendar 2025.",
    "currency": "Currency of this change.",
    "signed_change": "Whole units added or removed by this event. Negative values reduce the contract value.",
}


def annual_rows(records):
    """Keep individual annual deltas, including those for later-cancelled awards."""
    raw.reconcile(records)  # reject inconsistent copies before selecting a single occurrence
    by_tx = {}
    for item in records:
        if item["event_type"] == "amendment" and "2025-01-01" <= item["event_date"] <= CUTOFF:
            tx = item["transaction_id"]
            by_tx[tx] = dict(transaction_id=tx, contract_id=item["contract_id"],
                             amendment_date=item["event_date"], currency=item["currency"],
                             signed_change=item["amount"])
    return [by_tx[tx] for tx in sorted(by_tx)]


def annual_tables(*, transfer=False):
    result = {}
    slugs = TRANSFER_ANNUAL if transfer else ANNUAL_SLUGS
    for ledger in (raw.TRANSFER if transfer else raw.CASES):
        source = raw.rows(ledger)
        expected = raw.check(ledger, source)["amendments"]
        records = annual_rows(source)
        db = sqlite3.connect(":memory:")
        try:
            db.execute("CREATE TABLE events (id PRIMARY KEY, tx, cid, day, kind, cur, amount INTEGER)")
            db.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?)",
                           [tuple(r[k] for k in raw.FIELDS) for r in source])
            oracle = db.execute("""
                SELECT DISTINCT tx,cid,day,cur,amount FROM events
                WHERE kind='amendment' AND strftime('%Y',day)='2025' ORDER BY tx
            """).fetchall()
        finally:
            db.close()
        if (oracle != [tuple(r[k] for k in ANNUAL_FIELDS) for r in records]
                or sum(r["signed_change"] for r in records if r["currency"] == "USD") != expected):
            raise ValueError("Annual rows disagree with source events or frozen answer")
        key = ledger+"-annual"
        result[key] = Table(slugs[key], "Annual amendments 2025 "+ledger.title(),
                            "Synthetic snapshot from Procurement ledger "+ledger.title()+". "
                            "One signed change per transaction in calendar 2025, even if later cancelled.",
                            ANNUAL_FIELDS, records)
    return result


def transfer_tables():
    return tables(transfer=True) | tables(True, transfer=True) | annual_tables(transfer=True)

"""Reconcile a complete synthetic procurement view to a separately pinned event log."""
from opendata_agent_check.workspace import procurement
from tools import procurement_views as views

KINDS = ("payments", "contracts", "amendments")


def reconcile(kind, candidate, ledger, *, ledger_digest):
    """Compare record contents only. The caller must authenticate the ledger digest.

    No candidate identity, location, title, expected answer or candidate digest
    is accepted. 'consistent' says nothing about the origin of identical copies.
    """
    if kind not in KINDS or not _records(ledger):
        return "unknown"
    if procurement.source_hash(ledger) != ledger_digest:
        return "unknown"
    if not _records(candidate):
        return "unknown"
    try:
        expected = (views.annual_rows(ledger) if kind == "amendments"
                    else views.project(ledger)[kind])
    except (ValueError, TypeError, KeyError):
        return "unknown"
    if not expected:
        return "unknown"
    if any(set(r) != set(expected[0]) for r in candidate):
        return "schema-conflict"
    if len(candidate) != len(expected):
        return "count-conflict"
    if procurement.source_hash(candidate) != procurement.source_hash(expected):
        return "content-conflict"
    return "consistent"


def _records(rows):
    return (type(rows) is list and 0 < len(rows) <= 100 and
            all(type(row) is dict and 0 < len(row) <= 16 and
                all(type(k) is str and 0 < len(k) <= 80 and
                    (type(v) is int and abs(v) <= 10**12 or type(v) is str and 0 < len(v) <= 160)
                    for k,v in row.items()) for row in rows))

"""Offline hypothesis from a publisher's normalized monthly event counts."""

from datetime import date
import json

from .imports import unique, reject_constant
from .metadata import phrase
from .selection import Problem, digest, pin, signature

FORMAT = "annual-count/1"
LIMIT = 16384
CONFIRM = {
    "public": "The extract contains only public, non-sensitive aggregate counts.",
    "complete": "It covers all events for this measure and dataset, including zero months.",
    "additive": "Each event is counted once. Exclude cumulative counts, distinct people, snapshots and rates.",
    "current": "I matched every row to the same current source revision on the scan date.",
}
NOTICE = ("Publisher-supplied rows and recorded confirmations only. PortalScope cannot verify the source, unit or confirmations. "
          "The scan identifies the dataset only. Historical review as of the scan date. "
          "Discovery and agent benefit are unmeasured. Keep this file private.")
STEPS = {
    "owner": "The publisher decides whether to test, publish or restore. This proposal gives no deployment approval.",
    "verify": "Recheck the revision and units. Independently reconcile all twelve rows and the total against the original source. "
              "A matching extract reference does not prove origin.",
    "risk": "A stale total, overlapping events or an annual table that displaces the original could mislead people and agents.",
    "test": "On an authorized isolated copy, keep the monthly file available. Compare unchanged repeats, an unrelated addition "
            "and the proposed summary. Verify indexing and read back the row. Start from fresh questions without revealing the table.",
    "control": "Retest an unaffected question, ambiguous scope, another year and an old revision. Hold model, tools, order and budget fixed. "
               "Record ranks, choices, delivery, numbers, citations, unsupported answers and effort separately.",
    "refresh": "Recompute after any source correction. Recheck the revision and reconcile before reuse. Withhold stale totals.",
    "restore": "Save the original catalogue and index state. If evidence regresses, stop. Confirm ownership and no intervening edits. "
               "Have the publisher withdraw only the test addition, reindex and repeat the baseline and control.",
}


def _day(value):
    if type(value) is str:
        try:
            stamp = date.fromisoformat(value)
            if stamp.isoformat() == value:
                return stamp
        except ValueError:
            pass
    raise Problem("Use calendar dates in YYYY-MM-DD form.")


def _int(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise Problem("Use whole numbers in range for year, month and count. Only a missing count may be null.")
    return value


def _shape(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise Problem("Use exactly the fields in the annual count template.")


def _template(record, dataset):
    receipt = pin(record)
    if (record.get("imported") is not False or receipt.get("platform") not in ("dkan", "ckan")
            or record.get("selectionDigest") != signature(record)
            or sum(x["handle"] == dataset for x in receipt["items"]) != 1):
        raise Problem("Choose one dataset in an intact local targeted scan.")
    day = _day(record["started"][:10])
    ref = digest([FORMAT, record["id"], record["selectionDigest"], dataset, day.isoformat(), CONFIRM])
    return dict(version=FORMAT, snapshot=ref, dataset=dataset, observed=day.isoformat(),
                checks=CONFIRM.copy(), confirmedOn="", source="", measure="", unit="", year=day.year-1, revision="",
                confirmations=dict.fromkeys(CONFIRM, False),
                rows=[dict(year=day.year-1, month=i, count=None, revision="") for i in range(1, 13)])


def _parse(file):
    try:
        if type(file) is str and len(file.encode("utf-8")) <= LIMIT:
            value = json.loads(file, object_pairs_hook=unique, parse_constant=reject_constant)
            if type(value) is dict:
                return value
    except Problem:
        raise
    except (ValueError, RecursionError, OverflowError):
        pass
    raise Problem("Use one annual count JSON object up to 16 KiB.")


def assess(record, *, dataset=None, file=None):
    if (dataset is None) == (file is None):
        raise Problem("Choose a dataset for a blank template or supply one completed file.")
    if file is None:
        return _template(record, dataset)
    item = _parse(file)
    attached = "observations" in item
    observations = item.pop("observations", None)
    if "evidence" in item:
        raise Problem("Open the evidence file or extract the evidence object from the private review.")
    if "dataset" not in item:
        raise Problem("Start with the evidence template for your scan.")
    template = _template(record, item["dataset"])
    _shape(item, template)
    if any(item[k] != template[k] for k in ("version", "snapshot", "observed", "checks")):
        raise Problem("This worksheet does not match the targeted scan and date. Get a fresh template.")
    observed = _day(item["observed"])
    revision = _day(item["revision"])
    year = _int(item["year"], 1000, 9999)
    for label in ("measure", "unit", "source"):
        item[label] = phrase(item[label])
    flags = item["confirmations"]
    _shape(flags, CONFIRM)
    if any(type(v) is not bool for v in flags.values()):
        raise Problem("Confirm each source check separately with true or false.")
    rows = item["rows"]
    if type(rows) is not list or len(rows) > 24:
        raise Problem("Provide at most 24 monthly rows for one calendar year.")
    reasons = []
    if not item["confirmedOn"] or _day(item["confirmedOn"]) != observed:
        reasons.append("Use confirmations recorded on the UTC scan date. If unavailable, start a fresh review.")
    if not date(year, 12, 31) < revision <= observed:
        reasons.append("Use a closed calendar year and a revision after year end through the scan date.")
    for k, text in CONFIRM.items():
        if not flags[k]:
            reasons.append("Confirmation missing. " + text)
    seen, counts = set(), {}
    for row in rows:
        _shape(row, template["rows"][0])
        month = _int(row["month"], 1, 12)
        if _int(row["year"], 1000, 9999) != year:
            reasons.append("The extract includes a different year.")
        if _day(row["revision"]) != revision:
            reasons.append("The extract includes a different revision.")
        if month in seen:
            reasons.append("A calendar month appears more than once.")
        seen.add(month)
        if row["count"] is not None:
            _int(row["count"], 0, 999_999_999)
            if row["year"] == year and row["revision"] == item["revision"]:
                counts[month] = row["count"]
    missing = sorted(set(range(1, 13)) - counts.keys())
    if missing:
        reasons.append("Some months have no count at the requested year and revision. Never infer zero.")
    rows.sort(key=lambda r: (r["month"], r["year"], r["revision"], -1 if r["count"] is None else r["count"]))
    result = dict(version=FORMAT, status="hold" if reasons else "candidate", decision="gather_evidence",
                  notice=NOTICE, asOf=item["observed"], platform=record["selection"]["platform"],
                  scan=record["id"], evidence=item, missing=missing, reasons=list(dict.fromkeys(reasons)))
    if not reasons:
        total = sum(counts.values())
        result["proposal"] = dict(steps=STEPS.copy(), row=dict(
            dataset=item["dataset"], source=item["source"], measure=item["measure"], year=year, unit=item["unit"],
            revision=item["revision"], total=total, inputRows=len(rows), evidenceRef=digest(item)))
    if attached:
        from . import annual_observations as audit
        if reasons:
            raise Problem("A held summary cannot carry observations. Remove observations and review the counts first.")
        item["observations"], result["diagnostic"] = audit.review(result["proposal"], observations)
        result["notice"] = ("Private publisher evidence. The scan identifies the dataset only. "
                            "PortalScope has not verified the source, counts or reported attempts. "
                            "These observations cannot establish agent benefit.")
        result["diagnostic"]["markdown"] = audit.markdown(result)
    return result

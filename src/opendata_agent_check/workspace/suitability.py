"""Snapshot-only publisher review. No fetching, NLP, row contents or imported evidence."""
from collections import Counter
from datetime import datetime, timezone

from ..publication import FORMATS, term
from . import selection
from .selection import Problem

VERSION = "resource-evidence/1"
LABELS = {"status": "Publication status", "format": "Declared format", "api": "Data API",
          "download": "Download response", "age": "Resource age", "interval": "Update interval",
          "subject": "Subject", "area": "Geography", "grain": "Row unit"}
FIX = {
    "status": "Publish a current resource and identify retired versions explicitly.",
    "format": "Offer the requested file type and align the format and media type.",
    "api": "Enable the resource in the datastore and test a small public query.",
    "download": "Check the public file link and retest this resource first in the selection.",
    "age": "Refresh the file and publish a resource date or a timestamp with a timezone.",
    "interval": "Declare a fixed day interval, daily or weekly on this resource.",
    "subject": "Declare the resource subject explicitly.",
    "area": "State the geographic coverage on the resource.",
    "grain": "State what one record represents on the resource.",
}
STATES = ("supported", "unknown", "contradicted")


def capture(run, record):
    """Keep one bounded entry per selected resource, including missing evidence."""
    rows = [s for s in run.sampled if s.dataset]
    keys = Counter(d.ref.key for s in rows for d in s.dataset.distributions)
    datasets = Counter(s.dataset.ref.key for s in rows)
    checks = {f["id"]: f for f in record["view"]["rows"]}
    entries = []

    def probe(name, key):
        finding = checks.get(name, {})
        items = [x for x in finding.get("items", []) if x["key"] == key]
        if finding.get("omitted") or len(items) != 1:
            return None
        return items[0]["status"]

    by_key = bool(record.get("settings", {}).get("reuse") and not run.receipt["targeted"])
    for sample in rows:
        dataset = sample.dataset
        handle = dataset.ref.name if dataset.ref.platform == "ckan" else dataset.ref.key
        valid = (dataset.identity_verified and handle == selection.receipt_handle(sample, by_key) and selection.safe(handle)
                 and selection.safe(dataset.ref.key) and datasets[dataset.ref.key] == 1
                 and not dataset.skipped_distributions)
        for d in sample.distributions:
            key = d.ref.key
            if not valid or not selection.safe(key) or keys[key] != 1 or d.ref.dataset_key != dataset.ref.key:
                entries.append(None)
                continue
            entries.append(dict(handle=handle, key=key, name=selection.label(d.title),
                                facts=d.publication, api=probe("api.datastore", key),
                                download=probe("api.download", key)))
        entries.extend([None] * len(sample.missing_distributions))
    return dict(version=VERSION, run=record["id"], at=record["started"], entries=entries,
                unread=len(run.sampled) - len(rows),
                empty=sum(not s.dataset.distributions for s in rows),
                skipped=sum(s.dataset.skipped_distributions + len(s.dataset.distributions)
                            - len(s.distributions) for s in rows))


def requirements(values):
    if type(values) is not dict or set(values) - ((set(LABELS) - {"api", "download"}) | {"access"}):
        raise Problem("Choose valid suitability conditions.")
    q = {}
    for name, value in values.items():
        if name == "format":
            if type(value) is not str or value not in FORMATS:
                raise Problem("Choose a listed file format.")
        elif name == "access":
            if value not in ("api", "download", "both"):
                raise Problem("Choose API, download or both.")
        elif name == "status":
            if value != "current":
                raise Problem("Choose current status.")
        elif name in ("interval", "age"):
            if type(value) is not int or not (0 if name == "age" else 1) <= value <= 9999:
                raise Problem("Use whole days up to 9999. Only maximum age can be zero.")
        else:
            value = term(value)
            if not value:
                raise Problem("Use a short public label without links, special characters or private information.")
        q[name] = value
    if not q:
        raise Problem("Choose at least one requirement.")
    return q


def describe(item, q, at, ckan):
    facts, conditions = item["facts"], []
    def add(field, wanted, seen, result, source):
        state = "unknown" if result is None else "supported" if result else "contradicted"
        conditions.append(dict(field=field, label=LABELS[field], requested=wanted, observed=seen,
                               state=state, source=source, action="" if result else FIX[field]))

    status = facts["status"]
    if status in ("retired", "ambiguous") or "status" in q:
        add("status", "Current", status or "No clear declaration", None if status in (None, "ambiguous") else status == "current",
            "Resource or dataset · state, status, is_retired")
    if "format" in q:
        formats = {v for v in (facts["format"], facts["media"]) if v}
        ambiguous = "unrecognized" in formats
        conflict = len(formats) > 1 and not ambiguous
        seen = " / ".join(sorted(v.upper() for v in formats))
        add("format", q["format"].upper(), ("Conflicting · " if conflict else "") + (seen or "No recognized type"),
            None if not formats or ambiguous else formats == {q["format"]}, "format + " + ("mimetype" if ckan else "mediaType"))
    for field, source in (("api", "api.datastore"), ("download", "api.download")):
        if q.get("access") in (field, "both"):
            result = item[field]
            add(field, "Successful query" if field == "api" else "HTTP success",
                {"pass": "Passed", "fail": "Failed", "refused": "Refused"}.get(result, "Not tested"),
                result == "pass" if result in ("pass", "fail") else None, source)
    if "age" in q:
        value = facts["modified"]
        age = None
        seen = "No usable resource date"
        if value:
            stamp = datetime.fromisoformat(value)
            if stamp.tzinfo is None and "T" in value:
                # A timezone-free resource timestamp cannot establish a UTC day.
                seen = "Time zone missing"
            elif (stamp.tzinfo and stamp > at) or stamp.date() > at.date():
                seen = "Future date"
            else:
                age = (at.date() - stamp.date()).days
                seen = f"{age} d · {stamp.date()}"
        add("age", f"≤ {q['age']} d", seen, None if age is None else age <= q["age"],
            "last_modified" if ckan else "distribution.modified")
        if seen == "Time zone missing":
            conditions[-1]["action"] = "Confirm the source time zone with the portal maintainer. Verify the UTC date before relying on age."
    if "interval" in q:
        days = facts["interval"]
        add("interval", f"≤ {q['interval']} d", f"{days} d" if days else "No fixed schedule",
            None if days is None else days <= q["interval"], "Resource · accrualPeriodicity")
    for field, source in (("subject", "subject"), ("area", "spatial"), ("grain", "row_grain")):
        if field in q:
            v = facts[field]
            add(field, q[field], v or "No comparable label",
                None if v is None else v.casefold() == q[field].casefold(), "Resource · " + source)
    states = {c["state"] for c in conditions}
    state = "contradicted" if "contradicted" in states else "unknown" if "unknown" in states else "supported"
    return dict(resource=item["key"], name=item["name"], dataset=item["handle"], conditions=conditions,
                state=state, publication=status)


def assess(record, requested, dataset=None):
    receipt = record.get("selection") or {}
    evidence = receipt.get("suitability") or {}
    if (record.get("kind") or record.get("imported") or record["state"] != "finished"
            or evidence.get("version") != VERSION or evidence.get("run") != record["id"]
            or evidence.get("at") != record["started"]
            or record.get("selectionDigest") != selection.signature(record)):
        raise Problem("Run a fresh workspace scan to collect resource evidence.")
    q = requirements(requested)
    if dataset is not None and (not selection.safe(dataset) or not any(
            x and x["handle"] == dataset for x in evidence["entries"])):
        raise Problem("Select a dataset with identified resources in this scan.")
    try:
        at = datetime.fromisoformat(evidence["at"])
        if at.tzinfo != timezone.utc:
            raise ValueError
    except (TypeError, ValueError):
        raise Problem("Run a fresh scan with a UTC timestamp.") from None
    rows = [describe(x, q, at, receipt["platform"] == "ckan") for x in evidence["entries"]
            if x and (dataset is None or x["handle"] == dataset)]
    counts = Counter(row["state"] for row in rows)
    gaps = sum(x is None for x in evidence["entries"])
    return dict(id=record["id"], at=evidence["at"], platform=receipt["platform"], requirements=q,
                dataset=dataset, checked=len(rows), unidentified=gaps, unread=evidence["unread"], skipped=evidence["skipped"],
                empty=evidence["empty"],
                counts={s:counts[s] for s in STATES}, resources=rows)


def lines(result):
    counts = result["counts"]
    site = {"ckan": "CKAN", "dkan": "DKAN"}.get(result.get("platform"), "Portal")
    out = ["# Dataset suitability", site + " · Scan date " + result["at"][:10] + " UTC · Selected resources only",
           "One sampled dataset" if result["dataset"] else "All identified sampled resources",
           f"Checked {result['checked']} · Matched {counts['supported']} · Conflicted {counts['contradicted']} · Unknown {counts['unknown']}",
           f"Unidentified resources across this scan excluded from checks · {result['unidentified']}",
           f"Unread datasets · {result['unread']} · Without listed resources · {result['empty']} · Skipped resources · {result['skipped']}",
           "Each match covers the selected conditions on one resource. Retirement always conflicts.",
           "Declared formats and HTTP responses do not verify file contents.",
           "## Requirements and publisher actions"]
    for field, name in LABELS.items():
        checks = [c for r in result["resources"] for c in r["conditions"] if c["field"] == field]
        if checks:
            tally = Counter(c["state"] for c in checks)
            if field == "status" and "status" not in result["requirements"]:
                out.append(f"- Publication warnings · {tally['contradicted']} retired · {tally['unknown']} ambiguous")
                out.append(FIX[field])
                continue
            target = " · Private label omitted" if field in ("subject", "area", "grain") else " · " + checks[0]["requested"]
            conflicts = "conflict" if tally["contradicted"] == 1 else "conflicts"
            out.append(f"- {name}{target} · {tally['supported']} met · {tally['contradicted']} {conflicts} · {tally['unknown']} unknown")
            for action in dict.fromkeys(c["action"] for c in checks if c["action"]):
                out.append(action)
    return out


def _cohort(record, result, side):
    """Keep the full sample bound even when filtering the display to a single dataset."""
    receipt = record["selection"]
    if receipt.get("version") != selection.VERSION or result["unread"] or result["unidentified"]:
        raise Problem(f"{side} scan has missing or ambiguous evidence. Review the selection or start a new baseline.")
    members, selected, keys = {}, set(), set()
    for item in receipt["items"]:
        handle, key = item["handle"], item["key"]
        ids = item["selected"]
        if (handle in members or key in keys or not selection.safe(handle) or not selection.safe(key)
                or item["skipped"] or any(not selection.safe(k) for k in ids)
                or len(ids) != len(set(ids)) or selected.intersection(ids)):
            raise Problem("Ambiguous selection. Review dataset and resource IDs.")
        members[handle] = (key, frozenset(ids))
        keys.add(key)
        selected.update(ids)
    entries = receipt["suitability"]["entries"]
    if (not result["checked"] or len(selected) != len(entries)
            or {e["key"] for e in entries} != selected
            or any(e["handle"] not in members or e["key"] not in members[e["handle"]][1] for e in entries)):
        raise Problem("Both scans need the same identifiable resources.")
    return {key:ids for key,ids in members.values()}


def _transition(old, new):
    if old == new:
        return "unchanged"
    if new == "supported":
        return "resolved" if old == "contradicted" else "verified"
    if new == "unknown":
        return "lostEvidence" if old == "supported" else "unresolved"
    return "regressed" if old == "supported" else "newConflict"


def compare(before, after, requested, dataset=None):
    """Re-evaluate both receipts with today's rules, matching identities regardless of order."""
    old = assess(before, requested)
    new = assess(after, requested, dataset)
    if before["id"] == after["id"] or datetime.fromisoformat(old["at"]) >= datetime.fromisoformat(new["at"]):
        raise Problem("Choose a different baseline that started earlier than this scan.")
    base = before["selection"].get("base")
    if (old["platform"] not in ("dkan", "ckan") or old["platform"] != new["platform"]
            or before["settings"]["url"] != after["settings"]["url"]
            or not isinstance(base, str) or selection.MARK in base or base != after["selection"].get("base")):
        raise Problem("Choose two scans of the same portal and installation.")
    if _cohort(before, old, "Baseline") != _cohort(after, new, "Latest"):
        raise Problem("Dataset or resource IDs changed. Review replacements or removals and start a new baseline.")
    if dataset is not None:
        # --dataset names the later handle. CKAN names may change or be reassigned.
        key = next(x["key"] for x in after["selection"]["items"] if x["handle"] == dataset)
        handle = next(x["handle"] for x in before["selection"]["items"] if x["key"] == key)
        old = assess(before, requested, handle)
    prior = {r["resource"]:r for r in old["resources"]}
    fields, transitions = {}, Counter()
    for row in new["resources"]:
        previous = prior[row["resource"]]
        row["before"] = dict(state=previous["state"], publication=previous["publication"])
        row["change"] = _transition(previous["state"], row["state"])
        transitions[row["change"]] += 1
        earlier = {c["field"]:c for c in previous["conditions"]}
        for c in row["conditions"]:
            field = c["field"]
            if field == "status" and "status" not in requested:
                continue  # Implicit vetoes are separate from requested conditions.
            then = earlier[field]
            c["before"] = dict(state=then["state"], observed=then["observed"])
            c["change"] = _transition(then["state"], c["state"])
            fields.setdefault(field, Counter())[c["change"]] += 1
    new["comparison"] = dict(baseline=old["id"], at=old["at"], counts=old["counts"],
                             empty=old["empty"], skipped=old["skipped"],
                             settingsChanged=any(before["settings"][k] != after["settings"][k]
                                                 for k in ("budget", "interval")),
                             changes=dict(transitions), fields={k:dict(v) for k,v in fields.items()})
    if "status" not in requested:
        warnings = {flag:[sum(r["publication"] == flag for r in scan["resources"]) for scan in (old,new)]
                    for flag in ("retired","ambiguous")}
        if any(any(pair) for pair in warnings.values()):
            new["comparison"]["warnings"] = warnings
            new["comparison"]["warningChanges"] = {
                flag:dict(added=sum(r["publication"] == flag and r["before"]["publication"] != flag
                                    for r in new["resources"]),
                          removed=sum(r["publication"] != flag and r["before"]["publication"] == flag
                                      for r in new["resources"]))
                for flag in warnings}
    return new


CHANGE_LABELS = dict(resolved="Conflict to match", verified="Unknown to match",
                     regressed="Match to conflict", lostEvidence="Match to unknown",
                     newConflict="Unknown to conflict", unresolved="Conflict to unknown", unchanged="Same state")


def _changes(tally):
    return " · ".join(f"{name} {tally[k]}" for k,name in CHANGE_LABELS.items() if tally.get(k))


def comparison_lines(result):
    pair = result["comparison"]
    current = lines(result)

    def utc(value):
        return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M:%S UTC")

    platform = {"ckan":"CKAN", "dkan":"DKAN"}[result["platform"]]
    out = ["# Suitability comparison", platform + " · " + current[2],
           f"Baseline {utc(pair['at'])} · {pair['counts']['supported']} of {result['checked']} matched",
           f"Later scan {utc(result['at'])} · {result['counts']['supported']} of {result['checked']} matched",
           f"Across baseline scan · Datasets without resources {pair['empty']} · Skipped resources {pair['skipped']}",
           "## Resource changes", _changes(pair["changes"]),
           "Both scans use the same requirements and selected IDs. Age and access can change independently of edits."]
    if "warnings" in pair:
        retired, ambiguous = pair["warnings"]["retired"], pair["warnings"]["ambiguous"]
        out.append(f"Publication warnings · Retired {retired[0]} → {retired[1]} · Ambiguous {ambiguous[0]} → {ambiguous[1]}")
        for flag, counts in pair["warningChanges"].items():
            out.append(f"{flag.title()} warnings added {counts['added']} · Removed {counts['removed']}")
        out.append("Warnings can block matches. Removing a warning does not confirm currency.")
    if pair["settingsChanged"]:
        out.append("Request budget or pacing differed. Access results may reflect scan settings.")
    out.append("## Changes by requirement")
    out.extend(f"- {LABELS[k]} · {_changes(tally)}" for k,tally in pair["fields"].items())
    return out + ["## Later scan", *current[3:]]

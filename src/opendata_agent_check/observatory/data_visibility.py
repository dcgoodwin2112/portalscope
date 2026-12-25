"""One per-call explanation for CLI, presentation, comparison and static fallback."""


def _count(n, what):
    return f"{n:,} {what}" + ("" if n == 1 else "s")


def _stage(value, title, detail, marks=None):
    return dict(value=value, title=title, detail=detail, marks=marks)


def _response(f):
    rows, status = f["rows"], f["total_status"]
    total = f.get("total")
    if status == "reported" and f["scope"] == "unknown":
        return _stage(_count(rows, "row"), "Query scope unknown",
                      f"The portal reported {total:,}. It may count source rows rather than query results.")
    if status == "reported":
        short = rows < total
        label = "Short page" if short else "Reported count matched"
        detail = f"The portal returned {_count(rows, 'row')} and reported {total:,} for this query."
        return _stage(f"{rows:,} of {total:,}", label, detail, [rows, total, "rows", "outside this page"])
    detail = {"estimated": f"The portal estimated {total:,} rows." if total is not None else "",
              "inconsistent": "The reported total conflicts with the response or is invalid.",
              "missing": "No usable total was returned."}[status]
    return _stage(_count(rows, "row"), "Coverage uncertain", detail + " Page coverage is unknown.")


def _preview(f):
    column = "values" in f
    unit = "value" if column else "row"
    key = "values" if column else "rows"
    count, kept = f[key], f[key + "_kept"]
    clipped = f["kept"] < f["length"]
    if kept < count:
        title = _count(count - kept, unit) + " beyond the cutoff"
    elif clipped:
        title = "Preview clipped"
    else:
        title = "The whole data field fit"
    detail = f"{f['kept']:,} of {f['length']:,} prepared characters fit. "
    detail += f"{f['rows_kept']:,} of {f['rows']:,} rows fit completely."
    if column and (f["missing"] or f["nulls"]):
        detail += f" Excluded {f['missing']:,} missing and {f['nulls']:,} null."
    if "total_kept" in f:
        detail += " The total fit." if f["total_kept"] else " The total fell beyond the cutoff."
    return _stage(f"{kept:,} of {count:,}", title, detail, [kept, count, unit + "s", "beyond cutoff"])


def _card(facts, call, header, scripted):
    scope = {"page": "Table page", "filtered": "Filtered query", "unknown": "Query scope unknown"}[facts["scope"]]
    limit = facts.get("limit")
    requested = _count(limit, "row") if limit is not None else "Unknown"
    request = f"{scope}. " + (f"Offset {facts['offset']:,}." if "offset" in facts else "Offset unknown.")
    if "applied_limit" in facts:
        request += f" The portal reported a limit of {facts['applied_limit']:,}."
    label = "Requested limit" if limit is not None else "Row limit unknown"
    stages = [_stage(requested, label, request)]
    label = {"body-cut": "Body cut during transfer", "unavailable": "Response unavailable",
             "unknown": "Response unmeasured"}.get(facts["state"])
    if label:
        stages.append(_stage("Unknown", label, "This call cannot establish how many rows came back."))
        stages.append(_stage("Unknown", "No reliable preview count", "The saved excerpt cannot establish what fit."))
        summary = [label]
    else:
        response, preview = _response(facts), _preview(facts)
        stages.extend((response, preview))
        summary = [response["title"], response["value"] + " returned",
                   preview["value"] + " " + preview["marks"][2] + " fit",
                   f"{facts['kept']:,}/{facts['length']:,} characters"]
        if facts["kept"] < facts["length"]:
            summary.append("Preview clipped")
    delivery = {"confirmed": ("Reply recorded", f"Turn {call['turn'] + 1} followed this result."),
                "unconfirmed": ("Reply unconfirmed", "The request was written but no later reply was recorded."),
                "unsent": ("Result not sent", "The trial stopped before this result was passed on."),
                "unknown": ("Delivery unknown", "The recording cannot establish dispatch.")}[call["dispatch"]]
    detail = ("Scripted run. The replies were fixed in advance." if scripted else
              "A reply cannot establish which data influenced the answer.")
    stages.append(_stage(delivery[0], delivery[1], detail))
    if summary[0] != scope:
        summary.insert(0, scope)
    summary = " · ".join([*summary, delivery[0]])
    # Carry the full sequence into the CLI, noscript and Evidence, keeping Compare concise.
    evidence = [stages[0]["title"], requested, request, summary, stages[1]["detail"],
                stages[2]["detail"], f"Field limit {header['field_limit']:,} characters",
                stages[3]["title"], stages[3]["detail"]]
    return dict(steps=stages, summary=summary, evidence=" · ".join(evidence), limit=header["field_limit"])


def attach(row, trial, view, header):
    if not header:
        return
    records = [s for s in trial["steps"] if s["kind"] == "call"]
    for call, step in zip(row["replay"]["calls"], records, strict=True):
        if not view["log"]:
            if call["state"] == "ran":
                call["dispatch"] = "unknown"
            continue
        if "coverage" in step:
            call["visibility"] = _card(step["coverage"], call, header, view["model"]["provider"] == "scripted")


def lines(view):
    if not view or not view.get("dataVisibility"):
        return
    for row in view["rows"]:
        prefix = f"Data visibility · Q{row['question'] + 1} · {row['condition']} · attempt {row['attempt']}"
        if row.get("replay", {}).get("cut"):
            prefix += " · Recording cut short"
        found = False
        for call in row.get("replay", {}).get("calls", []):
            if "visibility" in call:
                found = True
                yield f"{prefix} · Call {call['number']} · {call['visibility']['evidence']}"
        if not found:
            yield prefix + (" · No verified measurement" if view["log"] else " · Request log unavailable")

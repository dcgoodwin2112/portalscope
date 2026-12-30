"""Publisher advice from verified findings and matched native study records only."""
from . import source_choice, inspections, payment_live as live, payment_reader as reader, payment_readiness as readiness

# Ordered dependencies. Only check IDs and counts cross the report boundary.
CHECKS = {
    "catalogue.native": ("Restore catalogue access", "Check that the public listing returns all pages and stable dataset identifiers."),
    "api.metadata": ("Make dataset records readable", "Verify the public metadata endpoint and each dataset identifier."),
    "access.api-link": ("Identify the API on the checked page", "Verify access first. Link documentation with rel=service-doc or an API description with rel=service-desc in the HTML or HTTP Link header."),
    "catalogue.distribution": ("Identify a usable distribution", "Supply a format or media type and a working download or access URL."),
    "catalogue.description": ("Explain the unit of observation", "Start the description with what one row represents, its coverage and units. Keep calculation instructions with the operation."),
    "catalogue.dictionary-link": ("Connect the data dictionary", "Link field meanings, units and allowed values from the distribution."),
    "catalogue.licence": ("State the reuse terms", "Supply the applicable licence in native metadata."),
    "catalogue.modified": ("Show when the data changed", "Publish the actual modification date with each update."),
    "pages.json-ld": ("Expose structured metadata", "Check that public dataset pages include valid dataset JSON-LD."),
}
PROPOSALS = {"published":("specific","optimized","named"),"specific":("optimized",),"inspections":("descriptive",)}
SUBJECTS = {*PROPOSALS,"descriptive","optimized","named"}
CONFIG = ("models","sites","ledgers","rounds","workers","timings","version")
METRICS = ("evidence","supported","final")


PROMPTS = {
    "Missing title":"Name the subject, observation and reporting period in the dataset title.",
    "Repeated title":"Check whether users can distinguish subjects, years and views from the title.",
    "Repeated description":"Check whether shared text hides the difference between a ledger and a derived view.",
}


def prompts(row):
    size = row.get("evidence",{}).get("publisher_sample")
    items = row.get("items",[])
    judged = [(i,x) for i,x in enumerate(items,1) if x["status"] in {"pass","fail"}]
    if (type(size) is not int or not 0<size<=20 or size!=len(judged)
            or row.get("omitted") or row.get("status") not in ("pass","fail")):
        return []
    # Imported check records can contain arbitrary item detail. Accept only
    # the combinations emitted by review_labels for that description grade.
    allowed = {"pass":{" · ".join(filter(None,(title,desc)))
                       for title in ("","Missing title","Repeated title")
                       for desc in ("","Repeated description")},
               "fail":{"empty","empty · Missing title","empty · Repeated title"}}
    if any(x.get("detail") not in allowed[x["status"]] for _,x in judged):
        return []
    if (row["status"]=="fail")!=any(x["status"]=="fail" for _,x in judged):
        return []
    checks = []
    for title,action in PROMPTS.items():
        affected = [i for i,x in judged if title in x.get("detail","").split(" · ")]
        if title!="Missing title" and len(affected)==1:
            return []
        if affected:
            checks.append(dict(check="catalogue.description",title=title,action=action,
                               tested=size,items=affected,proof=f"{len(affected)} of {size} readable records"))
    return checks


def scan(record):
    view = record["view"] or {}
    if record["diagnostic"] or view.get("platform") not in ("dkan","ckan"):
        return dict(kind="scan", actions=[], message="Confirm portal access and platform detection before recommending edits.")
    rows = {r["id"]:r for r in view["rows"]}
    actions = []
    for key,(title,action) in CHECKS.items():
        r = rows.get(key)
        if not r or r["status"]!="fail":
            continue
        items = r["items"]
        failed = sum(x["status"]=="fail" for x in items)
        tested = sum(x["status"] in ("pass","fail") for x in items)
        if items and not failed:
            continue
        proof = f"{failed} of {tested} tested items failed" if items else "Check failed"
        if r.get("omitted"):
            proof += " in the retained findings only"
        scope = "items" if items or r.get("omitted") else "check"
        actions.append(dict(check=key,title=title,action=action,failed=failed,tested=tested,proof=proof,
                            status=r["status"],scope=scope))
    review = prompts(rows.get("catalogue.description",{}))
    if actions or review:
        message = "Prioritize failed checks. Review flags use the sampled, bounded text and can be legitimate. Repeat the same sample after editing. Agent performance is unmeasured."
    else:
        message = "No actionable failures among the checked publisher rules. Review title clarity and test agent discovery separately."
    if not view.get("complete"):
        message += " Coverage is incomplete. Refused and untested items are unknown."
    return dict(kind="scan",actions=actions,review=review,message=message)


def edits(before,after):
    """Return every changed record, even when only a subset of questions is selected."""
    visits = before=="inspections"
    fields = inspections.fields if visits else reader.profile_fields
    candidates = inspections.KEYS if visits else reader.tables(True)
    changes = []
    for key in candidates:
        old,new = fields(key,before),fields(key,after)
        for field in ("title","description"):
            if old[field]!=new[field]:
                changes.append(dict(dataset=inspections.handle(key) if visits else reader.all_tables()[key]["slug"],
                                    field=field,before=old[field],after=new[field]))
    return changes


def source_review(record):
    """Keep a single observation separate from matched title evidence."""
    if not source_choice.verified(record) or not record["settings"].get("model"):
        return None
    view, settings = record["view"], record["settings"]
    if not source_choice.reviewable(view, (settings.get("dataset"), settings.get("resource"))):
        return None
    if settings["model"] == "scripted":
        stage, message = "control", "The scripted control picks the first card. Use a model before evaluating metadata."
    elif view["stage"] == "start":
        stage, message = "entry", "Check the catalogue request before editing titles. The model never saw the choices."
    elif not view["delivered"]:
        stage, message = "read", "The model saw the titles but made no valid read. Check the read instructions."
    elif not view["score"]["source"]:
        stage, message = "selection", "A different table was read. Rotate the target and review the titles of competing tables."
    elif not view["score"]["factual"]:
        stage, message = "count", "The target count was delivered. Check the final answer against that count."
    elif not view["score"]["format"]:
        stage, message = "format", "The count was correct. Check the response format before editing metadata."
    else:
        stage, message = "supported", "The answer was supported. Check other catalogue positions for consistency."
    return dict(kind="source", stage=stage, message=message, titleEffect="untested")


def recommendation(record):
    if record["state"]!="finished":
        return None
    if record["kind"]=="source":
        return source_review(record)
    if record["kind"]=="check":
        return scan(record)
    if record["kind"]!="procurement":
        return None
    s = record["settings"]
    current = s["catalogues"][0]
    if current not in SUBJECTS:
        return None
    rows = record["view"]["rows"]
    files = []
    for name in s["ledgers"]:
        v = readiness.summary([r for r in rows if r["ledger"]==name])
        files.append(dict(file=name, starts=v["starts"], missed=v["starts"]-v["evidence"],
                          noOffer=v["starts"]-v["offered"], unsupported=v["evidence"]-v["supported"],
                          incomplete=v["incomplete"]))
    files.sort(key=lambda x:(-x["missed"],-x["unsupported"],x["file"]))
    proposals = []
    for target in PROPOSALS.get(current,()):
        if s["version"]!=live.VERSION:
            break
        step = {k:s[k] for k in live.DEFAULTS}
        step.update(op="procurement",catalogues=[target],baseline=record["id"])
        proposals.append(dict(profile=target,title=reader.PROFILES.get(target) or inspections.PROFILES[target],
                              edits=edits(current,target),step=step))
    if s["version"]!=live.VERSION:
        message = "Repeat this baseline with the current protocol before measuring a metadata change."
    elif not proposals:
        message = "Compare this result with a matching original run to measure the edit."
    elif not files[0]["missed"]:
        message = "All starts received evidence. Check answer quality before testing further metadata changes."
    elif current=="inspections":
        message = "Test titles that name the visit, date and possible outcomes. Keep the year and description fixed."
    elif current=="specific":
        message = "Hold the titles fixed and test short summaries that distinguish transactions from ledger events."
    else:
        message = "Test subject-first titles that distinguish the ledger from its payment view. Separately test naming the ledger in the four repeated descriptions, or compare concise summaries after the title change."
    if any(f["incomplete"] for f in files):
        message += " Incomplete first passes are included. Check diagnostics before attributing misses to metadata."
    return dict(kind="study",profile=current,message=message,files=files,proposals=proposals)


def impact(before,after,delta):
    """Issue a directional assessment only for an exact, complete planned contrast."""
    a,b = before["settings"],after["settings"]
    left,right = a["catalogues"][0],b["catalogues"][0]
    if left not in SUBJECTS and right not in SUBJECTS:
        return None
    q = delta.get("readiness",{})
    if (before["state"]!="finished" or after["state"]!="finished" or a["version"]!=live.VERSION
            or right not in PROPOSALS.get(left,()) or any(a[k]!=b[k] for k in CONFIG)
            or q.get("starts")!=len(live.planned(a)) or q["beforeOnly"] or q["afterOnly"]):
        return dict(matched=False,message="No publisher verdict. Compare an original and its proposed edit with identical ordered settings and complete runs.")
    def direction(x):
        d = [x[k]["after"]-x[k]["before"] for k in METRICS]
        if min(d)<0<max(d):
            return "Mixed"
        if min(d)<0:
            return "Lower"
        return "Higher" if max(d)>0 else "Unchanged"
    groups = [dict(model=x["model"],site=x["site"],direction=direction(x),
                   **{k:x[k] for k in METRICS}) for x in q["cohorts"]]
    summary = direction(q)
    message = "Observed counts only. Repeat with reversed order before adopting an edit."
    if any(g["direction"] in ("Mixed","Lower") for g in groups):
        message = "At least one model and portal combination lost ground. Review those results before adopting the edit."
    return dict(matched=True,before=left,after=right,direction=summary,message=message,
                pairs=q["starts"],cohorts=groups,edits=edits(left,right),**{k:q[k] for k in METRICS})


def edit_lines(changes):
    return [f'- {x["dataset"]} · {x["field"]} · {x["before"]} → {x["after"]}' for x in changes]


def lines(run,delta):
    advice = run.get("publisher")
    change = (delta or {}).get("publisher")
    if not advice and not change:
        return []
    out = ["## Publisher optimization"]
    if change:
        if change["matched"]:
            out.append(f'{change["before"]} → {change["after"]} · {change["direction"]} · {change["pairs"]} pairs')
            for k,title in zip(METRICS,("Independent evidence","First-pass supported","Final supported")):
                x = change[k]
                out.append(f'- {title} · {x["before"]} → {x["after"]} · {x["gained"]} gained · {x["lost"]} lost')
        out.append(change["message"])
        if change["matched"]:
            out.append("### Measured metadata changes")
            out.extend(edit_lines(change["edits"]))
    if not advice:
        return out
    if not change or not change["matched"] or advice.get("proposals"):
        out.append(advice["message"])
    for x in advice.get("actions",[]):
        out.append(f'- {x["check"]} · {x["proof"]} · {x["title"]}. {x["action"]}')
    for x in advice.get("review",[]):
        out.append(f'- Review · {x["title"]} · {x["proof"]} · {x["action"]}')
    for x in advice.get("files",[]):
        out.append(f'- {x["file"]} · {x["missed"]} of {x["starts"]} missed evidence · {x["unsupported"]} received evidence without a supported first answer')
    for p in advice.get("proposals",[]):
        out.append("### Candidate · "+p["title"])
        out.append("Temporary local publication only. Description maps to DKAN description and CKAN notes. All affected records are shown.")
        out.extend(edit_lines(p["edits"]))
    return out

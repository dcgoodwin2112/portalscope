"""Small operator responses. Select fields here before crossing the owner socket."""
from collections import Counter

from ..results import STATUSES
from ..tasks.reading import REASONS
from . import discovery, payment_live, source_tools


SKIPS = frozenset(REASONS) | {"unmatched", "slot", "not-unique", "no-column", "ambiguous", "moved",
                             "empty-table", "categories-changed", "invalid-number", "empty-values",
                             "duplicate-key", "no-row"}


def pick(data, *keys):
    return {k: data[k] for k in keys if k in data}


def summary(r):
    out = pick(r, "id", "state", "seq", "kind", "platform", "elapsed", "complete", "questionCount", "failedChecks", "sourceResult", "evaluationRun", "baselineOrigin")
    if r.get("diagnostic"):
        out["diagnostic"] = r["diagnostic"]
    if r.get("kind") == "discovery" and "settings" in r:
        sites = r["settings"]["sites"]
        out.update(sites=sites, platform=sites[0] if len(sites)==1 else None,
                   questionCount=1, scheduled=sum(1 for _ in discovery.jobs(r["settings"])))
    if "view" not in r:
        return out
    if p := r.get("publisher"):
        out["publisher"] = dict(pick(p,"kind","profile","files","stage","titleEffect"),
                                checks=[pick(x,"check","status","scope","failed","tested") for x in p.get("actions",[])],
                                review=p.get("review",[]),
                                candidates=[x["profile"] for x in p.get("proposals",[])])
    v, s = r["view"] or {}, r["settings"]
    rows = v.get("rows", [])
    if r["kind"] == "check":
        if receipt := r.get("selection"):
            out.update(targeted=receipt["targeted"], catalogue=len(receipt["handles"]), limited=receipt["limited"])
        out.update(requests=v.get("requests", 0), budget=s.get("budget"),
                   checks={k: sum(x["status"] == k for x in rows) for k in STATUSES},
                   sample=pick(v.get("sample") or {}, "size", "found", "enumerated", "truncated"))
    elif r["kind"] == "source":
        out.update(pick(v, "started", "size", "stage", "score", "collision", "written", "tokens", "usageMissing"))
        out["control"] = s["model"] == "scripted"
        out.update(method=s.get("method","text"), protocol=s.get("protocol"))
        out.update(pick(v,"outcome","delivered"))
        if issue := source_tools.catalogue_issue(r):
            out["catalogueIssue"] = issue
    elif r["kind"] == "questions":
        if "coverage" in v:
            out.update(resources=len(v["coverage"]), represented=sum(c["represented"] for c in v["coverage"]))
        out.update(questions=[pick(q, "id", "template") for q in v.get("questions", [])],
                   skipped=len(v.get("skipped", [])),
                   skip_reasons=dict(Counter(reason if isinstance(reason, str) and reason in SKIPS else "other"
                                             for reason in v.get("skipped", []))))
    elif r["kind"] == "agent":
        if "requestsSent" in r:
            out["requestsSent"] = r["requestsSent"]
        if "pagination" in r:
            out["pagination"] = r["pagination"]
        if "targetVisibility" in r:
            out["targetVisibility"] = r["targetVisibility"]
        if "mcpVisibility" in r:
            out["mcpVisibility"] = r["mcpVisibility"]
        if "access" in r:
            out["access"] = r["access"]
        if "grouped" in r:
            out["grouped"] = r["grouped"]
        tasks = v.get("tasks") or {}
        if "mcp" in s["conditions"]:
            used = tasks.get("used", {})
            out["mcp"] = dict(pick(used, "mcp_calls", "mcp_requests"),
                              available=tasks.get("conditions", {}).get("mcp", {}).get("available") is True,
                              **pick(s.get("mcp", {}), "calls", "requests", "transport", "profile", "version"))
        out.update(model=discovery.LABELS.get(s["model"], "Scripted" if s["model"] == "scripted" else "Local model"),
                   tokens=v.get("tokens", 0), written=v.get("written", 0), methods={})
        for name in s["conditions"]:
            trials = [t for t in tasks.get("trials", []) if t["condition"] == name]
            values = Counter(t["outcome"] for t in trials)
            out["methods"][name] = dict(scheduled=len(s["selected"]) * s["attempts"], recorded=len(trials),
                                        correct=values["correct"], wrong=values["wrong"], no_answer=values["no-answer"],
                                        declined=sum(t.get("declined") is True and t["outcome"] == "no-answer"
                                                     for t in trials),
                                        other=len(trials)-sum(values[k] for k in ("correct", "wrong", "no-answer")))
    elif r["kind"] == "procurement":
        out.update(scheduled=len(payment_live.planned(s)), recorded=len(rows),
                   readiness=payment_live.readiness.summary(rows,len(v.get('running',[]))),
                   correct=sum(x["final"]["correct"] for x in rows),
                   **{k: sum(x[k] for x in rows) for k in ("found", "delivered", "exposed", "requests")})
        if s["version"]!=payment_live.LEGACY:
            out.update(operations=payment_live.payment_path.summarize(rows))
        if s["version"] in payment_live.WITH_DIAGNOSTICS:
            out.update(diagnostics=payment_live.diagnostics.summary(rows))
        if "recover" in s["timings"] or "combined" in s["timings"]:
            out.update(recovery=payment_live.results(s,rows)["recovery"])
    elif r["kind"] == "discovery":
        if "evidenceReview" in r:
            review = r["evidenceReview"]
            out["evidenceReview"] = pick(review, "counts", "note", "scripted")
            for side in ("contrasts", "baseline"):
                if side in review:
                    out["evidenceReview"][side] = [dict(group, pairs=[p for p in group["pairs"]
                        if "excluded" in p or p["change"] < 0]) for group in review[side]]
        if "searchReview" in r:
            out["searchReview"] = pick(r["searchReview"], "counts", "note")
        out.update(scheduled=sum(1 for _ in discovery.jobs(s)), recorded=len(rows),
                   **{k: sum(x[k] for x in rows) for k in ("passed", "found", "evidence", "gets", "requests")})
    return out


def comparison(delta):
    if "sourceTest" in delta:
        return delta
    if "conditions" in delta:
        out = pick(delta, "mode", "models", "comparable", "provisional", "why", "coverage", "outside")
        out["conditions"] = []
        for row in delta["conditions"]:
            side = pick(row, "condition", "grading", "pairs", "movement", "moved", "scheduled", "before", "after", "before_all", "after_all")
            side["runs"] = [pick(r, "paired", "paired_declined", "scheduled", "tokens", "tool_calls", "trials", "estimated") for r in row["runs"]]
            out["conditions"].append(side)
        return out
    if "changes" in delta:
        return dict(pick(delta, "paired", "unchanged", "provisional", "metadata"),
                    changes=dict(Counter(x["kind"] for x in delta["changes"].values())))
    out = pick(delta,"count","gained","lost","linkBaseline","readiness")
    if "publisher" in delta:
        out["publisher"] = pick(delta["publisher"],"matched","message","before","after","direction",
                                "pairs","cohorts","evidence","supported","final")
    return out


def result(data):
    out = pick(data, "id", "state", "steps", "diagnostic", "active", "evaluation", "baseline", "baselineOrigin")
    if "evaluations" in data:
        out["evaluations"] = [pick(e, "id", "baseline", "source", "runs", "needsNewBaseline", "comparison", "comparisonUnavailable") for e in data["evaluations"]]
    if "building" in data:
        out["building"] = pick(data["building"], "id", "source") if data["building"] else None
    if "runs" in data:
        out["runs"] = [summary(r) for r in data["runs"]]
    if "reports" in data:
        out["reports"] = []
        for row in data["reports"]:
            entry = pick(row, "id", "title", "created", "sources", "missingSources")
            if "check" in row:
                entry["check"] = pick(row["check"], "platform", "runner", "evaluation", "baseline",
                                      "repeat", "decision", "min_coverage", "max_losses", "retired")
            out["reports"].append(entry)
    for key in ("run", "before"):
        if key in data:
            out[key] = summary(data[key])
    if "evidenceDecision" in data:
        out["evidenceDecision"] = data["evidenceDecision"]
    if "delta" in data:
        out["delta"] = comparison(data["delta"])
        if "evidenceDecision" in data:
            out["delta"]["basis"] = "Unadjusted shared trials. Use run.evidenceReview.baseline for eligible pairs."
    return out

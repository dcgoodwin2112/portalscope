"""Portable summaries use controlled vocabulary and counts, never free text from a recording."""

from collections import Counter
from html import escape
import re
import time

from .. import access
from ..results import STATUSES
from ..tasks import shown
from . import calculation, pagination, payments

METHODS = dict(access.LABELS, alone="Fixed pages")
from ..run import PLATFORM_FINDINGS, SAMPLE_FINDINGS

CHECKS = set("""access.robots access.home access.api-link access.robots-agents access.robots-api
access.llms-txt access.markdown api.platform""".split()) | {k for k, _ in PLATFORM_FINDINGS + SAMPLE_FINDINGS}


REPORT_TYPES = {f"# {name}": name for name in (
    "Decision report", "Controlled comparison", "Repeat difference", "Repeat variation",
    "Portal checks", "Portal comparison", "Agent test", "Agent test comparison", "Local model comparison",
    "Independent API discovery", "Facility inspection discovery", "Live procurement discovery",
    "Independent source choice", "Publisher decision · source choice", "Regression check", "Dataset suitability", "Suitability comparison", "Suitability and agent performance",
)}


def list_entry(record):
    """Describe old and new snapshots without copying arbitrary report lines into the index."""
    lines = record.get("lines")
    title = lines[0] if isinstance(lines, list) and lines and isinstance(lines[0], str) else ""
    created, sources = record.get("created"), record.get("sources")
    if not isinstance(created, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2} UTC", created):
        created = "Unknown time"
    if not isinstance(sources, list) or not all(isinstance(s, str) and re.fullmatch("[0-9a-f]{16}", s) for s in sources):
        sources = []
    return dict(id=record["id"], created=created, sources=sources, title=REPORT_TYPES.get(title, "Saved report"))


def summary(record, baseline=None, delta=None):
    view = record["view"] or {}
    rows = view.get("rows", [])
    statuses = Counter(row["status"] for row in rows)
    platform = {"dkan": "DKAN", "ckan": "CKAN"}.get(view.get("platform"), "Unidentified portal")
    title = "Portal comparison" if baseline else "Portal checks"
    lines = ["# " + title, f"{platform} · Generated {time.strftime('%Y-%m-%d', time.gmtime())} UTC",
             "Scope covers automated access, catalogue, dataset pages and API. Agent answers were not tested."]
    if record["state"] != "finished":
        lines += ["## Partial record", "This run did not finish. Results below cover only observed work."]
    appendix = []
    for prefix, run in ([("Baseline", baseline)] if baseline else []) + [("Run", record)]:
        v = run["view"] or {}
        coverage = "partial" if run["state"] != "finished" else "complete" if v.get("complete") else "incomplete"
        lines.append(f"{prefix} {run['id']} · Coverage {coverage} · {v.get('requests', 0)} requests sent")
        if run.get("diagnostic"):
            lines.append(prefix + " · " + run["diagnostic"]["message"])
        if v.get("waived"):
            lines.append("This recording includes API requests made despite robots rules.")
        if run.get("targeted"):
            receipt = run["selection"]
            count = sum(len(x["selected"]) for x in receipt["items"])
            lines.append(f"Targeted selection · {len(receipt['items'])} datasets and {count} distributions. "
                         "The selection does not represent the full portal.")
        if v.get("sample"):
            sample = v["sample"]
            lines.append(f"Located {sample['found']} of {sample['size']} sampled datasets. "
                         "Sampled results do not establish coverage of the whole catalogue.")
        gaps = []
        for row in v.get("rows", []):
            if row["id"] not in CHECKS:
                continue
            missed = Counter(i["status"] for i in row["items"] if i["status"] in ("refused", "not-tested"))
            auth = sum(i["reason"] == "auth-required" for i in row["items"])
            if missed:
                reason = f" · {auth} required authentication" if auth else ""
                gaps.append(f"- {row['id']} · {missed['refused']} refused · {missed['not-tested']} untested{reason}")
        if gaps:
            appendix += [f"### {prefix} · Item gaps by check", *gaps]
    if record.get("diagnostic"):
        return lines + ["## Next test", "Restore access and rerun the scan before interpreting individual checks."]
    lines += ["## Findings in this run", "Check totals · " + " · ".join(f"{statuses[s]} {s}" for s in STATUSES)]
    if platform == "CKAN" and any(row["id"] == "api.description" and row["status"] == "fail"
                                  and row["requests"] == [] for row in rows):
        lines.append("No request was recorded for the CKAN API description check. A document may still exist.")
    if appendix:
        lines.append("Individual items can be refused or untested within a completed check. See the item gaps below.")
    if baseline:
        lines.append("## Comparison")
        if info := delta.get("metadata"):
            lines.append(f"Bounded metadata differed for {info['changed']} of {info['datasets']} datasets. "
                         f"Modification time differed for {info['modified']}. Row data, schema and URLs were not compared.")
            lines.extend(f"- {field} · {count} changed" for field,count in info["fields"].items())
        if not delta["paired"]:
            lines.append("These recordings could not be matched. No paired change can be established.")
        else:
            changes = delta["changes"]
            n = sum(r["kind"] == "changed" for r in changes.values())
            lines.append(f"{n} changed · {delta['unchanged']} unchanged · {len(changes)-n} coverage differences")
            if delta["notes"]:
                lines.append("Coverage or settings have limitations. Review the comparison in the workspace before drawing conclusions.")
            old = {f["id"]: f["status"] for f in baseline["view"]["rows"]}
            for row in rows:
                key = row["id"]
                if key in CHECKS and key in changes and changes[key]["kind"] == "changed":
                    if old[key] == "fail" and row["status"] == "pass":
                        if key == "access.api-link":
                            page = "home page" if record["settings"]["url"].rstrip("/").count("/")==2 else "checked page"
                            lines.append(f"The {page} now links to API information. This check detects the link without JavaScript and does not verify its destination.")
                        elif key == "api.sql":
                            lines.append("The SQL endpoint now answers a one-row query.")
                    count = len(changes[key]["items"])
                    detail = (" · 1 changed item" if count == 1 else f" · {count} changed items") if count else ""
                    lines.append(f"- {key} · {old[key]} → {row['status']}{detail}")
            lines.append("Observed changes alone cannot establish what caused them.")
    lines += ["## Next test"]
    if any(row["id"] == "access.api-link" and row["status"] == "fail" for row in rows):
        lines.append("Check the target page for a service-desc or service-doc link. Repeat the same sample after editing it.")
    elif not view.get("complete") or record["state"] != "finished":
        lines.append("Investigate blocked or missing items, then rerun the same sample before measuring agent behavior.")
    else:
        lines.append("Repeat the same sample after one change. Test agent behavior separately with matched questions.")
    lines.append("## Evidence appendix")
    lines.extend(appendix)
    lines.append("### Check details")
    for row in rows:
        if row["id"] in CHECKS:
            refs = ", ".join(str(i) for i in row["requests"] if type(i) is int and 1 <= i <= 10000)
            lines.append(f"- {row['id']} · {row['status']}" + (f" · Requests {refs}" if refs else ""))
    return lines


def render(lines):
    html = ['<!doctype html><html lang="en"><meta charset="utf-8">',
            '<meta name="referrer" content="no-referrer"><title>PortalScope report</title>',
            '<style>body{font:15px/1.45 system-ui;color:#163349;margin:4% auto;max-width:48em;padding:1rem}'
            'h1,h2{break-after:avoid}h2{font-size:18px;border-top:1px solid #abc;padding-top:1em}'
            'p{break-inside:avoid}strong{color:#11725e}h3{break-after:avoid;font-size:16px}'
            '.item{margin:4px 0;font-size:.92em;font-variant-numeric:tabular-nums}'
            '@media print{body{margin:0;font-size:10pt}.appendix{break-before:page}}</style>',
            '<strong>PortalScope · AI Agent Observatory</strong>']
    for line in lines:
        tag = "h1" if line.startswith("# ") else "h2" if line.startswith("## ") else "h3" if line.startswith("### ") else "p"
        attr = ' class="item"' if line.startswith("- ") else ' class="appendix"' if line == "## Evidence appendix" else ""
        html.append(f"<{tag}{attr}>{escape(line.lstrip('# '))}</{tag}>")
    return {"html": "".join(html) + "</html>", "markdown": "# PortalScope · AI Agent Observatory\n\n" + "\n\n".join(lines)}


def review_evidence(record):
    """Summarize delivery from saved metadata without reading any private reply."""
    view = record.get("view") or {}
    responses = {r["seq"]: r["status"] for r in record.get("requests", []) if r["sent"]}
    journeys = {j["trial"]: j for j in view.get("journeys", [])}
    evidence = {}
    mode = record.get("settings", {}).get("evidence")
    for number, trial in enumerate((view.get("tasks") or {}).get("trials", []), 1):
        if trial["reason"] != "manual-review":
            continue
        journey = journeys.get(number)
        if not journey or "calls" not in journey:
            state = "unknown"
        elif mode in calculation.CHALLENGES:
            state = "provided" if calculation.fixed_complete(mode, journey, trial) else "unknown"
        else:
            calls = journey["calls"]
            returned = [c for c in calls if c.get("state") == "returned" and c.get("data")]
            # Fetch can return a redirect target as data. Only a successful body counts.
            data = [c for c in returned if any(200 <= (responses.get(seq) or 0) < 300
                                               for seq in c.get("requests", []))]
            if any(c.get("shown") and c.get("chars", 0) > 0 for c in data):
                state = "delivered"
            elif not calls:
                state = "no-call"
            elif any(not c.get("requests") or any(seq not in responses for seq in c["requests"])
                     or "shown" not in c or "chars" not in c for c in returned):
                state = "unknown"
            elif data:
                state = "not-delivered"
            else:
                state = "no-data"
        evidence[str(number)] = state
    return evidence


NATIVE_LABELS = {"auto": "Automatic field note", "audit": "Independent discovery with gap verification",
                 "balance": "Automatic field note with gap verification", "observe": "Independent discovery", "fieldnote": "Field note in question",
                 "operation": "Field note in tool description", "reference": "API operation summary"}


def visibility(record):
    """Classify each attempt once. Preparation and model requests have disjoint provenance."""
    mode = record["settings"].get("evidence")
    if mode not in shown.GRANT_NATIVE:
        return None
    view = record.get("view") or {}
    source = shown.GRANT_NATIVE[mode]
    origin = record["settings"]["url"].rstrip("/")
    paths = (["/api/1/metastore/schemas/data-dictionary/items/grant-awards-2025"] if view.get("platform") == "dkan"
             else ["/api/3/action/datastore_info", "/api/3/action/datastore_search"])
    targets = {origin + path for path in paths}
    refs = {r["seq"] for r in record.get("requests", []) if r.get("purpose") == "task-fetch"
            and r.get("sent") and r.get("url", "").split("?")[0] in targets}
    attempts = []
    for j in view.get("journeys", []):
        if view["questions"][j["number"]-1].get("grading", {}).get("mode") != "manual":
            continue
        meta = j.get("metadata") or {}
        calls = j["calls"]
        fetches = [c for c in calls if c.get("tool") == "fetch" and refs.intersection(c.get("requests", []))]
        visible = [c["turn"] for c in fetches if c.get("fieldNote") == "visible" and c.get("shown")]
        lookups = [c for c in calls if c.get("tool") == "duplicate_amounts"
                   and c.get("state") in ("returned", "error") and c.get("requests")]
        sent = bool(j.get("sent") and meta.get("source") == source)
        automatic = sent and source in shown.AUTO_SOURCES and type(meta.get("enhanced")) is bool
        supplied = sent and (automatic or source in ("operation", "fieldnote")) and meta.get("enhanced") is True
        first = min(visible, default=None)
        before = supplied or (first is not None and (not lookups or first < lookups[0]["turn"]))
        attempts.append(dict(trial=j["trial"], question=j["number"], condition=j["condition"], attempt=j["attempt"],
                             enhanced=meta.get("enhanced"), requested=bool(fetches), discovered=bool(visible),
                             clipped=any(c.get("fieldNote") == "clipped" for c in fetches),
                             automatic=automatic, supplied=supplied, reference=sent and source == "reference",
                             delivered=supplied or bool(visible), called=bool(lookups),
                             after=bool(lookups) and before,
                             verified=any(calculation.verified_delivery(c) for c in lookups)))
    return dict(source=source, label=NATIVE_LABELS[source], attempts=attempts)


def guide_requests(record):
    """Count manual attempts that requested the file, excluding the setup read."""
    view = record.get("view") or {}
    target = record["settings"]["url"].rstrip("/") + "/llms.txt"
    sent = {r["seq"] for r in record.get("requests", [])
            if r.get("purpose") == "task-fetch" and r.get("sent") and r.get("url", "").split("?")[0] == target}
    return sum(any(c.get("tool") == "fetch" and sent.intersection(c.get("requests", ())) for c in j["calls"])
               for j in view.get("journeys", [])
               if view["questions"][j["number"]-1].get("grading", {}).get("mode") == "manual")


def provenance(record, title):
    view = record.get("view") or {}
    questions = view.get("questions", [])
    manual = []
    lines = ["## Grading sources · " + title]
    portal = []
    for i, question in enumerate(questions, 1):
        grade = question.get("grading")
        if not grade:
            portal.append(f"Q{i}")
        elif grade["mode"] == "manual":
            manual.append(f"Q{i}")
        else:
            rule = {"number": "exact number", "text": "normalized text",
                    "grouped-counts": "grouped counts · " + grade.get("format", "line")}[grade["rule"]]
            lines.append(f"- Q{i} · User-supplied · {rule} · {grade['author']} · "
                         f"{grade['source']} · Reviewed {grade['reviewed']}")
    if portal:
        lines.append("- Portal API · " + ", ".join(portal) + " · Rechecked at admission")
    tasks = view.get("tasks") or {}
    if tasks.get("aggregate_tools"):
        ids = tasks.get("aggregate_questions")
        selected = [f"Q{i}" for i, q in enumerate(questions, 1) if ids is None or q["id"] in ids]
        lines.append("- Aggregate menu configured for " + ", ".join(selected) +
                     (" · Other questions use fetch only" if len(selected) < len(questions) and not record["settings"].get("evidence") else ""))
    if manual:
        lines.append("- Manual review · " + ", ".join(manual) + " · Excluded from accuracy and matched results")
        trials = tasks.get("trials", [])
        if tasks:
            lines.append("- Manual instructions · " + ("Evidence and explanation" if tasks.get("manual_prompt")
                                                       else "Original short answer"))
        if record["settings"].get("evidence"):
            mode = record["settings"]["evidence"]
            paths = [j for j in view.get("journeys", []) if f"Q{j['number']}" in manual]
            pairs = sum(any(c.get("tool") == "duplicate_amounts" and calculation.verified_delivery(c)
                            for c in j["calls"]) for j in paths)
            retries = sum(bool(j.get("evidenceRetry")) for j in paths)
            if mode.startswith("fix-"):
                provided = sum(calculation.delivered(mode, j) for j in paths)
                shared = provided if mode.endswith("-result") else 0
                lines.append(f"- Fixed correction · {mode} · Verified summary confirmed on {provided} of "
                             f"{len(paths)} attempts · Draft result supplied on {shared}. No model tools offered.")
            else:
                tracking = visibility(record)
                if tracking:
                    steps = tracking["attempts"]
                    lines.append("- Native guidance · " + tracking["label"] + f" · {len(steps)} started attempts.")
                    for key, name in (("enhanced", "Enhanced note available"), ("requested", "Metadata route requested"),
                                      ("discovered", "Note seen via model fetch"), ("supplied", "Enhanced note supplied by workspace"),
                                      ("automatic", "Automatic field note sent (original or enhanced)"),
                                      ("reference", "API summary supplied"), ("after", "First lookup after enhanced note delivery"),
                                      ("verified", "Verified evidence delivered")):
                        lines.append(f"- {name} · {sum(x[key] is True for x in steps)}/{len(steps)}")
                    lines.append("- Delivery and order cannot establish interpretation. Check explanations privately.")
                lines.append(f"- Model requests for /llms.txt · {guide_requests(record)}/{len(paths)} attempts "
                             "sent a request. Setup reads excluded.")
                if mode.endswith("-portal"):
                    lines.append("- Portal guide · PortalScope checks /llms.txt and adds the approved wording to "
                                 "the duplicate tool description. This does not measure independent file discovery.")
                first = sum(1 for j in paths if j["calls"] and j["calls"][0].get("turn") == 1
                            and j["calls"][0].get("tool") == "duplicate_amounts")
                called = sum(any(c.get("tool") == "duplicate_amounts" for c in j["calls"]) for j in paths)
                lines.append(f"- Duplicate lookup · First action {first}/{len(paths)} · Called {called}/{len(paths)}.")
                lines.append(f"- Grant evidence · {mode} · Verified duplicate results delivered on {pairs} of "
                             f"{len(paths)} attempts · {retries} evidence reminders prepared. Inspect claims privately.")
        evidence = Counter(review_evidence(record).values())
        lines.append(f"- Portal data delivered before {evidence['delivered'] + evidence['provided']} of {sum(evidence.values())} "
                     f"manual replies · {evidence['unknown']} unknown. Delivery alone cannot verify a claim.")
        decisions = Counter(view.get("reviews", {}).get(str(i), "pending") for i, trial in enumerate(trials, 1)
                            if trial["reason"] == "manual-review")
        lines.append(f"- Reviews · {decisions['accepted']} accepted · {decisions['needs-work']} need work · "
                     f"{decisions['pending']} pending")
        if view.get("cliReviews"):
            cli = Counter(x["decision"] for x in view["cliReviews"].values())
            lines.append(f"- CLI assessments (excluded from human and automated totals) · "
                         f"{cli['accepted']} accepted · {cli['needs-work']} need work · {cli['pending']} pending")
    return lines


def movement_lines(delta):
    if not delta.get("comparable") or "outside" not in delta:
        return []
    first, second = delta["outside"]
    lines = [f"Outside matched scores · Baseline {first} · Current {second}. "
             "These counts can overlap. They include methods available on only one side."]
    if not delta["matched"]:
        return lines + ["No shared graded completions. No change verdict."]
    for item in delta["conditions"]:
        m = item["movement"]
        name = METHODS[item["condition"]]
        lines.append(f"- {name} · {item['pairs']} matched · {m['gained']} gained · {m['lost']} lost · "
                     f"{m['both_correct']} correct both times · {m['neither_correct']} correct neither time")
        for label, side in zip(("Baseline", "Current"), item["runs"], strict=True):
            pair = side["paired"]
            lines.append(f"{label} · {pair['wrong']} wrong · {pair['no-answer']} no answer "
                         f"({side['paired_declined']} explicit declines) on matched attempts.")
    return lines


def model_summary(row, baseline, delta):
    platform = {"dkan": "DKAN", "ckan": "CKAN"}.get(row["view"]["platform"], "Portal")
    labels = delta["models"]
    lines = ["# Local model comparison", f"{platform} · Generated " + time.strftime("%Y-%m-%d UTC", time.gmtime()),
             f"{labels[0]} · {baseline['id']}", f"{labels[1]} · {row['id']}",
             "Each pair uses the same graded question, answer key, method and attempt on the same target. "
             "Only attempts completed by both models count. No answer includes declines and unusable replies.",
             "These observations describe the matched sample. Portal content may have changed between runs."]
    lines += movement_lines(delta)
    if row["view"]["tasks"].get("scope_guide"):
        label = "Brief procurement guide v1" if row["settings"].get("scope_guide") == "brief" else "Procurement scope guide v2"
        lines.append(label+" · Both models received the same business rules.")
        if not row["view"]["tasks"].get("aggregate_tools"):
            lines.append("Access · Fetch only. No calculation tool was offered.")
    if row["view"]["tasks"].get("aggregate_tools") == "procurement-v1":
        lines.append("Access · Fetch plus optional PortalScope counts and signed sums over verified procurement rows.")
        for label, run in zip(labels, (baseline, row), strict=True):
            paths = run["view"]["journeys"]
            verified = [c for path in paths for c in path["calls"] if c.get("calculation")]
            if any(type(c.get("shown")) is not bool or type(c.get("clipped")) is not bool for c in verified):
                delivery = "Complete delivery unknown."
            else:
                sent = sum(any(c.get("calculation") and c["shown"] and not c["clipped"] for c in path["calls"])
                           for path in paths)
                delivery = f"Results delivered in {sent} of {len(paths)} recorded attempts."
            lines.append(f"- {label} · {len(verified)} verified calculations · {delivery}")
    for item in delta["conditions"]:
        method = METHODS[item["condition"]]
        n = item["pairs"]
        lines += [f"## {method}", f"{n} matched pairs of {item['scheduled']} scheduled in common."]
        lines.append(f"Grading sources · {item['grading']['portal']} portal-rechecked · "
                     f"{item['grading']['supplied']} user-supplied")
        for label, side in zip(labels, item["runs"]):
            p = side["paired"]
            total = side["scheduled"]
            lines.append(f"- {label} · {p['correct']} correct · {p['wrong']} wrong · {p['no-answer']} no answer "
                         f"({side['paired_declined']} explicit declines) · "
                         f"{total - n} scheduled outside the pairs")
        lines.append("All attempts including unmatched work, in model order · "
                     + " and ".join(f"{s['tool_calls']} tool calls, {s['tokens']} tokens" for s in item["runs"])
                     + " (includes estimates).")
    return lines + ["## Coverage", *delta["coverage"], "Manual reviews are excluded."]


def agent_summary(row, baseline=None, delta=None):
    """Include reviewed provenance labels, never prompt, reference or reply text."""
    if delta and delta.get("mode") == "models":
        return model_summary(row, baseline, delta)
    view = row["view"] or {}
    tasks = view.get("tasks") or {}
    s = row["settings"]
    scheduled = len(s["selected"]) * len(s["conditions"]) * s["attempts"]
    names = METHODS
    lines = ["# Agent test comparison" if baseline else "# Agent test",
             "Generated " + time.strftime("%Y-%m-%d UTC", time.gmtime()),
             "Current run · Scripted checkpoints without an AI model." if s["model"] == "scripted" and "alone" in s["conditions"]
             else "Current run · Scripted first-page exercise without an AI model." if s["model"] == "scripted"
             else "Current run · Local model test on the selected questions."]
    if s["model"] == "scripted" and any(q.get("grading") for q in view.get("questions", [])):
        lines.append("The script always declines user-supplied and manual questions. This tests the workflow only.")
    if s.get("page_guidance") in pagination.FIXED:
        lines.append("Fixed pages v1 · Cumulative numeric pages without prior replies or tools." +
                     (" Running minimum or maximum reminder." if s["page_guidance"] == "fixed-retain" else ""))
        totals, passed, replied = Counter(), Counter(), Counter()
        starts = preserved = complete = interrupted = 0
        for j in view.get("journeys", []):
            sizes = (j or {}).get("fixedSizes", [])
            replies = (j or {}).get("fixedPages", [])
            totals.update(sizes)
            for checkpoint in replies:
                size = checkpoint["rows"]
                replied[size] += 1
                passed[size] += checkpoint["outcome"] == "correct"
            finished = bool(sizes and len(sizes) == len(replies) and replies[-1]["outcome"] != "limit")
            complete += finished
            if replies and replies[0]["outcome"] == "correct":
                starts += 1
                preserved += finished and replies[-1]["outcome"] == "correct"
                interrupted += not finished
        lines.append(f"Final replies scored for {complete}/{scheduled} scheduled trials. "
                     f"Of {starts} correct starts, {preserved} ended correct and {interrupted} were interrupted. "
                     "The extreme can change. A completed decline counts as a miss.")
        lines.append("Each checkpoint uses the rows supplied so far. Counts include missing replies on started trials.")
        lines.extend(f"- {n} rows · {passed[n]}/{totals[n]} correct · {replied[n]} replies" for n in sorted(totals))
    elif s.get("page_guidance"):
        lines.append("Running extreme v1 · Keep the minimum or maximum across pages with a suggested next offset."
                     if s["page_guidance"] == "retain" else
                     "Pagination guidance v1 · PortalScope suggests a next offset on eligible pages.")
        if hints := pagination.summary(row):
            lines.append(f"Page hints · {hints['prepared']} prepared · {hints['delivered']} followed by a reply · "
                         f"{hints['followed']} later pages returned at a suggested offset")
    if s.get("count_guidance"):
        lines.append("Minimal MCP count v1 · Count descriptions with column selection removed." if s["count_guidance"] == "minimal" else
                     "MCP count guidance v1 · Tool descriptions distinguish samples from reported totals.")
    if s.get("scope_guide"):
        lines.append("Brief procurement guide v1 · Short business rules included with fetch."
                     if s["scope_guide"] == "brief" else
                     "Procurement scope guide v2 · Business rules included in tool descriptions.")
    fixed = s.get("evidence") in calculation.CHALLENGES
    if fixed:
        limit = "One optional consistency review" if "-align" in s["evidence"] else "One reply allowed"
        lines.append(f"Fixed correction · {limit}. Verified evidence included in the prompt. No model tools.")
    elif s.get("aggregates") or s.get("evidence"):
        calls = [c for j in view.get("journeys", []) for c in j["calls"]
                 if c.get("tool") not in (None, "other", "fetch")]
        verified = [c for c in calls if c.get("verified")]
        delivered = ("Verified result delivery unknown." if any(type(c.get("shown")) is not bool for c in verified)
                     else f"{sum(c['shown'] for c in verified)} verified results delivered to a later turn.")
        procurement = tasks.get("aggregate_tools") == "procurement-v1"
        lines += ["Workspace tools · Fetch and PortalScope counts and signed sums on verified procurement rows."
                  if procurement else "Workspace tools · Fetch and dedicated grant aggregates on eligible questions.",
                  f"Aggregate calls · {len(calls)} requested · {len(verified)} verified · {delivered}"]
        if procurement:
            aligned = [c for c in verified if "answerAgrees" in c]
            lines.append(f"Final answer agreed with {sum(c['answerAgrees'] for c in aligned)} of {len(aligned)} "
                         "comparable results. A model can request more than one calculation per trial. "
                         "Agreement with a calculation can still reflect a wrong choice of scope.")
    elif "mcp" in s["conditions"]:
        platform = view.get("platform")
        profile = "CKAN · stdio" if platform == "ckan" else "DKAN · HTTP" if platform == "dkan" else "local"
        used, bounds = tasks.get("used", {}), tasks.get("bounds", {})
        lines.append(f"Local MCP · {profile} · read-only profile")
        if "mcp_calls" in used:
            lines.append(f"MCP tool calls · {used['mcp_calls']} of {bounds['mcp_calls']} · "
                         f"Protocol requests charged · {used['mcp_requests']} of {bounds['mcp_requests']}")
    elif "alone" not in s["conditions"]:
        lines.append("Workspace tools · Fetch only.")
    if row["state"] != "finished":
        lines += ["## Partial record", "This test did not finish. No final verdict is available."]
    lines += [f"Run {row['id']} · {len(s['selected'])} question{'s' if len(s['selected']) != 1 else ''} · "
              f"{scheduled} planned trial{'s' if scheduled != 1 else ''} · "
              f"{len(tasks.get('trials', []))} recorded",
              "## Results by access method"]
    for method in s["conditions"]:
        x = tasks.get("counts", {}).get(method)
        name = names[method]
        if x is None:
            lines.append(f"- {name} · unavailable or not reached")
        elif fixed:
            lines.append(f"- {name} · {x['ungraded']} for manual review · {sum(x['cut'].values())} cut short · "
                         f"{x['skipped']} skipped")
        else:
            lines.append(f"- {name} · {x['correct']} correct of {x['completed']} completed · {x['wrong']} wrong · "
                         f"{x['no_answer']} no answer · {sum(x['cut'].values())} cut short · {x['skipped']} skipped"
                         + (f" · {x['ungraded']} ungraded" if x.get("ungraded") else ""))
    from . import experiments
    from . import targets
    if tracked := targets.summary(row):
        counts = tracked["counts"]
        lines += ["## Target rows · unique minimum and maximum",
                  f"Tracked attempts · {len(tracked['trials'])} · Row and value {counts['row']} · "
                  f"Value only {counts['value']} · Beyond cutoff {counts['clipped']} · "
                  f"No match in preview {counts['not-seen']} · No retained values {counts['no-values']} · "
                  f"Unknown {counts['unknown']}",
                  "Each attempt counts once. A confirmed preview requires a later reply. "
                  "Other calls can be unmeasured. A matching value alone cannot identify a row or establish use."]
    if visible := experiments.mcp_visibility(row):
        lines += ["## MCP data visibility · current run",
                  f"Measured row calls · {len(visible['pages'])} · {visible['confirmed']} followed by a reply · "
                  f"{visible['clipped']} with rows omitted to fit · {visible['partial']} marked partial by the server.",
                  f"Of {visible['tracked']} calls tracking a field, {visible['withValues']} included a non-null value.",
                  "Pages may overlap. A reply cannot establish which values influenced the answer."]
    if comparison := experiments.access_summary(row):
        lines.extend(access.describe(comparison))
    statuses = Counter(item["status"] for item in tasks.get("admission", []))
    lines.append(f"Eligibility · {statuses['asked']} admitted · {statuses['stale']} stale · "
                 f"{statuses['ungradable']} ungradable")
    lines += provenance(row, "current run")
    if grouped := payments.grouped(row):
        lines.append("## Grouped counts · current run")
        lines.append(f"{grouped['checked']} checked of {grouped['scheduled']} scheduled. "
                     "A missing check leaves the facts and formatting undetermined.")
        for field, title in (("facts", "Factual agreement"), ("format", "Answer format")):
            values = grouped[field]
            lines.append(f"- {title} · {values['passed']} passed · {values['failed']} failed · {values['unknown']} unknown")
        lines.append(f"- Both checks passed · {grouped['both']}. Dataset discovery and retries were not measured.")
    if baseline:
        lines += provenance(baseline, "baseline")
        lines += ["## Comparison", f"Baseline {baseline['id']} · Current {row['id']}"]
        old = baseline["settings"]
        if old.get("page_guidance") in pagination.FIXED:
            lines.append("Baseline · Fixed pages with reminder." if old["page_guidance"] == "fixed-retain" else
                         "Baseline · Fixed pages.")
        elif old.get("page_guidance"):
            lines.append("Baseline · Running extreme v1 enabled." if old["page_guidance"] == "retain" else
                         "Baseline · Pagination guidance v1 enabled.")
        if old.get("count_guidance"):
            lines.append("Baseline · Minimal MCP count v1 enabled." if old["count_guidance"] == "minimal" else
                         "Baseline · MCP count guidance v1 enabled.")
        if old.get("scope_guide"):
            lines.append("Baseline · Brief procurement guide v1." if old["scope_guide"] == "brief" else
                         "Baseline · Procurement scope guide v2.")
        lines.append("Baseline tools · " + (" + ".join(names[m] for m in old["conditions"]) + "."
                                            if "mcp" in old["conditions"] or "alone" in old["conditions"] else
                                            "Fixed evidence, no model tools."
                                            if old.get("evidence") in calculation.CHALLENGES else
                                            "Fetch and PortalScope procurement calculations."
                                            if (baseline["view"].get("tasks") or {}).get("aggregate_tools") == "procurement-v1" else
                                            "Fetch and dedicated grant aggregates."
                                            if old.get("aggregates") or old.get("evidence") else "Fetch only."))
        lines.append("Baseline method · " + ("Scripted first-page exercise" if baseline["settings"]["model"] == "scripted"
                                               else "Local model test"))
        if not delta["comparable"] or not delta["conditions"]:
            lines.append("No comparable conditions. Inspect the separate results before drawing conclusions.")
        if delta["why"]:
            lines.append("Comparison unavailable · " + ", ".join(delta["why"]))
        for item in delta["conditions"]:
            lines.append(f"- {names[item['condition']]} · {item['before']} → {item['after']} correct on "
                         f"{item['pairs']} matched completions · {item['scheduled']} scheduled in common")
        lines += movement_lines(delta)
        lines += delta["coverage"]
        lines.append("Only matching admitted questions and completed attempts count. A change alone cannot establish its cause.")
    calls = [call for j in view.get("journeys", []) for call in j["calls"]]
    missing = sum(type(c.get("shown")) is not bool for c in calls)
    delivery = (f"Delivery unknown · Missing acknowledgements · {missing}"
                if missing else f"{sum(c['shown'] for c in calls)} results delivered to a later turn")
    sent = row["requestsSent"]
    portal_label = "direct portal requests" if "mcp" in s["conditions"] else "portal requests"
    protocol = f" · {sent['mcp']} MCP protocol requests sent" if "mcp" in s["conditions"] else ""
    lines += ["## Next test",
              "Repeat with a local model to measure AI performance." if s["model"] == "scripted" else
              "Repeat the same questions and inspect the evidence for answers that changed.",
              "## Evidence appendix",
              f"- {sent['portal']} {portal_label}{protocol} · {len(calls)} observed tool calls",
              f"- {delivery} · {view.get('tokens', 0)} recorded tokens",
              f"- Limits · {s['budget']} {portal_label} · {s['seconds']} seconds · {s['tokens']} tokens",
              "Delivery does not establish interpretation. Raw replies, question text and trace contents are omitted."]
    return lines

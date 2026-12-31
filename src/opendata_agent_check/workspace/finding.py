"""Name-free, offline observations from one scheduled comparison. No launch or grading."""
from html import escape

from .. import access
from ..tasks import questions
from ..tasks.record import COMPLETED
from . import intervention, planning, regression
from .engine import Problem

OUTCOMES = {
    "inconclusive": "Inconclusive",
    "more-correct": "More correct answers in the edit slot",
    "fewer-correct": "Fewer correct answers in the edit slot",
    "unchanged": "No change in correctness",
}

# The order of checks in classify is also the order for resolving competing explanations.
STEPS = {
    "scope": ("Some questions lack an automatic known-table reference.",
              "Select automatically verified questions on a known table."),
    "mismatch": ("The selection differs from the planned comparison.",
                 "Review the run settings and start a new plan with matching conditions."),
    "incomplete": ("Planned runs or matching grades are missing.",
                   "Inspect missing attempts. Complete pending steps or start a fresh plan."),
    "duplicate": ("Some result files are identical.",
                  "Confirm that each slot represents a separate run."),
    "uncontrolled": ("No unchanged run preceded the edit slot.",
                     "Repeat with an unchanged run before the edit slot."),
    "drift": ("Correctness varied in an unchanged or restored run.",
              "Check the original state and repeat unchanged before testing another change."),
    "mixed": ("Some attempts gained correctness and others lost it.",
              "Inspect each loss in Journey before repeating the comparison."),
    "observed": ("Every graded attempt matched and controls held steady.",
                 "Inspect source evidence in Journey. Repeat independently before drawing conclusions."),
}
LIMIT = ("The plan followed the baseline. The operator declares edits and restoration. "
         "These observations cannot establish cause or justify deployment.")
REPLAY = ("Operator · On a disposable copy, reuse the same table, questions, answers, runner and limits. "
          "Record an unchanged run, vary one condition, restore and verify the original state.")


def classify(result, unchanged, known, *, no_edit=False):
    methods = result["methods"]
    if result["manual"] or not known:
        return "inconclusive", "scope"
    if not result["comparison"]["matches"]:
        return "inconclusive", "mismatch"
    if (not methods or not result["comparison"]["complete"]
            or any(not m["planned"] or m["coverage"] != "complete" or m["common"] != m["planned"]
                   for m in methods)):
        return "inconclusive", "incomplete"
    if result["identical"]:
        return "inconclusive", "duplicate"
    if not unchanged:
        return "inconclusive", "uncontrolled"
    for m in methods:
        for i, run in enumerate(m["runs"][1:], 1):
            if i != unchanged + 1 and (run["gained"] or run["lost"]):
                return "inconclusive", "drift"
    gained = any(m["runs"][unchanged + 1]["gained"] for m in methods)
    lost = any(m["runs"][unchanged + 1]["lost"] for m in methods)
    if no_edit and (gained or lost):
        return "inconclusive", "drift"
    if gained and lost:
        return "inconclusive", "mixed"
    return "more-correct" if gained else "fewer-correct" if lost else "unchanged", "observed"


def count(n):
    return n if type(n) is int and 0 <= n <= 1_000_000_000 else None


def required(value):
    if count(value) is None:
        raise Problem("A comparison count is unavailable.")
    return value


def page_evidence(row, tasks):
    """Count correct attempts with a recorded table preview and subsequent reply.

    This contextual observation is independent of the portable grade and never
    determines direction. No matching key, answer grounding or model use is inferred.
    """
    try:
        view = row["view"]
        paths = view["journeys"]
        requests = {r["seq"]: r for r in row["requests"]}
        if len(requests) != len(row["requests"]) or len(paths) != len(tasks["trials"]):
            return None
        observations = set()
        supported = pages = 0
        seen = set()
        for i, (t, path) in enumerate(zip(tasks["trials"], paths), 1):
            if t["condition"] == "mcp":
                return None  # HTTP preview checks cannot measure the broker.
            number = path["number"]
            if (type(number) is not int or number < 1 or path.get("cut")
                    or view["questions"][number - 1]["id"] != t["question"]
                    or (path["trial"], path["attempt"], path["condition"], path["turns"]) !=
                    (i, t["attempt"], t["condition"], t["turns"])
                    or len(path["calls"]) != t["tool_calls"]):
                return None
            observed = False
            for j, c in enumerate(path["calls"], 1):
                if c["trial"] != i or c["call"] != j:
                    return None
                if c.get("tool") == "fetch" and c["state"] == "error":
                    observations.add("Fetch error")
                if (c.get("tool") != "fetch" or c["state"] != "returned" or c.get("data") is not True
                        or c["shown"] is not True or type(c["turn"]) is not int or not 1 <= c["turn"] < t["turns"]):
                    continue
                facts = c.get("coverage")
                page = access.measured(facts, path.get("coverageHeader"), c["requests"])
                if page.get("scope") not in ("page", "filtered"):
                    continue
                seq, = c["requests"]
                req = requests[seq]
                if (seq in seen or type(seq) is not int or req["purpose"] != "task-fetch"
                        or req["method"] != "GET" or req["sent"] is not True or req["outcome"] != "response"
                        or req["status"] != 200 or req["truncated"] is not False
                        or facts["kept"] != c["chars"] or page["clipped"] is not c["clipped"]):
                    return None
                seen.add(seq)
                if page["rows_kept"]:
                    observations.add("Rows")
                    observed = True
                elif (page["scope"] == "page" and facts.get("total_status") == "reported"
                      and facts.get("total") == 0 and facts.get("total_kept") is True):
                    observations.add("Zero total")
            supported += int(observed and t["outcome"] == "correct")
            pages += int(observed)
        source = "Mixed" if len(observations) > 1 else next(iter(observations), "Unknown")
        return pages, supported, source
    except (TypeError, ValueError, KeyError, IndexError, AttributeError):
        return None


def _run(w, slot, script):
    record = dict(role=slot["role"], state=slot["state"], portalRequests=None,
                  mcpRequests=None, trials=None, graded=None, correct=None, source=None, pages=None, withPage=None)
    if not script:
        record.update(modelWrites=None, tokens=None)
    if slot["state"] == "finished":
        key = slot["run"]
        tasks = w.docs[key]["tasks"]
        used = tasks.get("used") or {}
        pages, with_page, source = page_evidence(w.lookup(key), tasks) or (None, None, "Unknown")
        record.update(trials=len(tasks["trials"]), graded=sum(t["outcome"] in COMPLETED for t in tasks["trials"]),
                      portalRequests=count(used.get("portal_requests")), mcpRequests=count(used.get("mcp_requests")),
                      correct=sum(t["outcome"] == "correct" for t in tasks["trials"]),
                      source=source, pages=pages, withPage=with_page)
        if not script:
            record.update(modelWrites=count(used.get("model_requests_written")), tokens=count(used.get("tokens_recorded")))
    return record


def build(w, evaluation, result):
    """Project only closed labels, bounded numbers and fixed prose. Never serialize the decision."""
    from . import evaluations
    base, item = evaluations.find(w, evaluation)
    plan = planning.status(w, item)
    slots = [dict(role="baseline", state="finished", run=base["id"]), *plan["slots"]]
    if plan["complete"] != all(s["state"] == "finished" for s in slots):
        raise Problem("The schedule is inconsistent.")
    if [s["run"] for s in slots if s["state"] == "finished"] != [result["baseline"], *result["repeats"]]:
        raise Problem("The scheduled observations changed. Review the plan again.")
    known = all(q["template"] in questions.TEMPLATES and q["template"] != "column-holder"
                for q in w.docs[base["id"]]["tasks"]["questions"])
    if result["comparison"]["complete"] != plan["complete"]:
        raise Problem("The plan changed. Review its status again.")
    no_edit = plan["change"] == "unchanged"
    verdict, reason = classify(result, plan["before"], known, no_edit=no_edit)
    gate = result["gate"]
    shared = {m["method"]: required(m["common"]) for m in result["methods"]}
    keys = ("planned", "matched", "before", "after", "gained", "lost")
    methods = [dict(method=m["method"], **{k: required(m[k]) for k in keys}) for m in gate["methods"]]
    if (len(shared) != len(result["methods"]) or len(shared) != len(methods)
            or set(shared) != {m["method"] for m in methods}):
        raise Problem("The comparison methods differ.")
    if (result["platform"] not in ("CKAN", "DKAN", "Portal") or result["runner"] not in ("Scripted check", "Local model")
            or any(m["method"] not in regression.METHODS.values() for m in methods)
            or gate["decision"] not in regression.TITLES):
        raise Problem("Unknown comparison category.")
    script = result["runner"] == "Scripted check"
    runs = [_run(w, s, script) for s in slots]
    for method in methods:
        method["shared"] = shared[method["method"]]
    next_action = STEPS[reason][1]
    if reason == "observed" and any(r["source"] == "Fetch error" for r in runs):
        next_action = "Inspect fetch errors and source responses in Journey before repeating the comparison."
    return dict(format="portalscope/finding/1", platform=result["platform"], runner=result["runner"],
                noEdit=no_edit, scope="Known table" if known else "Other reference", change=intervention.CHANGES[plan["change"]],
                verdict=verdict, headline=OUTCOMES[verdict], reason=reason, explanation=STEPS[reason][0],
                gate=gate["decision"], gateLabel=regression.TITLES[gate["decision"]],
                minCoverage=required(plan["min_coverage"]), maxLosses=required(plan["max_losses"]),
                manual=required(result["manual"]),
                prior=required(plan["prior"]), extras=required(plan["extras"]),
                methods=methods, runs=runs, next=next_action,
                limitations=("The plan followed the baseline. No edit was scheduled. The operator declares portal "
                             "states. These observations cannot establish cause or justify deployment." if no_edit else LIMIT),
                reproduce=("Operator · Repeat on a disposable copy under identical conditions. Leave the "
                           "portal unchanged throughout." if no_edit else REPLAY),
                evidence=("Rows and zero totals require a later reply. Page counts correct / all trials with retained rows. "
                          "This cannot confirm the target row, support for the answer or use of the data. "
                          "Request charges cover the task phase. Missing measures are unknown."),
                model=("Model delivery and cost do not apply to scripted checks." if script else
                       "Model writes do not prove receipt or use. Recorded tokens can include estimates."))

def _table(headers, rows):
    def cell(value):
        return escape(str(value)) if value is not None else "—"

    head = "".join(f"<th>{cell(name)}</th>" for name in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell(v)}</td>" for v in row) + "</tr>" for row in rows)
    return f"<div><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def render(record):
    """Self-contained print view of build() output, never an arbitrary uploaded record."""
    r = {k: escape(str(v)) for k, v in record.items() if isinstance(v, (str, int))}
    comparison = "unchanged repeat" if record["noEdit"] else "scheduled edit"
    names = {"edited": "repeat", "restored": "control"} if record["noEdit"] else {}
    methods = _table(["Method", "Planned", "Shared", "Paired", "Baseline", "Repeat", "Gains", "Losses"],
                     ([m[k] for k in ("method", "planned", "shared", "matched", "before", "after", "gained", "lost")]
                      for m in record["methods"]))
    keys = ["portalRequests", "mcpRequests"]
    labels = ["Slot", "Status", "Trials", "Correct / graded", "Source", "Page", "Portal", "MCP"]
    if r["runner"] != "Scripted check":
        keys.extend(["modelWrites", "tokens"])
        labels.extend(["Writes", "Tokens"])
    def ratio(a, b):
        return "—" if b is None else f"{a} / {b}"

    runs = _table(labels, ([names.get(row["role"], row["role"]), row["state"], row["trials"], ratio(row["correct"], row["graded"]),
                            row["source"], ratio(row["withPage"], row["pages"]) if row["pages"] else "—", *(row[k] for k in keys)]
                           for row in record["runs"]))
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>PortalScope · Comparison finding</title>
<style>
body{{font:15px/1.4 system-ui,sans-serif;color:#163444;margin:4vw auto;padding:0 4vw;max-width:860px}}
header{{border-bottom:2px solid #16776d;display:flex;justify-content:space-between;padding-bottom:.7em;color:#11655b}}
h1{{font-size:2em;line-height:1.1;letter-spacing:-.03em;margin:.35em 0}} h2{{font-size:1.12em;margin:1.2em 0 .5em}}
p{{margin:.52em 0}}div{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-size:.92em;font-variant-numeric:tabular-nums}}
th,td{{border-bottom:1px solid #bcced2;text-align:right;padding:.35em}}th:first-child,td:first-child{{text-align:left}}
aside{{border-left:3px solid #16776d;padding-left:1em;margin:1.25em 0}}.note{{font-size:.9em;color:#3a5967}}
@page{{margin:13mm}}@media print{{body{{margin:0;padding:0;font-size:10pt}}div{{overflow:visible}}table{{font-size:9pt}}}}
</style><header><b>PortalScope</b><span>Comparison finding</span></header>
<p>{r['platform']} · {r['runner']} · {r['scope']} · {r['change']}</p>
<h1>{r['headline']}</h1><p>{r['explanation']} {r['limitations']}</p>
<h2>Correct answers · baseline and {comparison}</h2>{methods}
<p class="note">Paired counts match both runs. Shared counts match all finished runs. Manual questions excluded · {r['manual']}.</p>
<p><b>Regression check · {r['gateLabel']}</b> · Minimum coverage {r['minCoverage']}% and at most {r['maxLosses']} losses per method. Only the pair determines this check.</p>
<h2>All trials by slot · evidence and request charges</h2>{runs}
<p class="note">Outside this plan · {r['prior']} prior repeats · {r['extras']} extra repeats.</p>
<p class="note">{r['evidence']} {r['model']}</p>
<aside><b>Next action</b><p>{r['next']}</p><p>{r['reproduce']}</p></aside>
</html>"""

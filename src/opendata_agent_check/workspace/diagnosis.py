"""Decision support for validated, publisher-reported reviews. No execution or grading."""

from html import escape

from . import annual_observations as annual
from . import observations as native
from .selection import digest

VERSION = "publisher-diagnosis/1"
OWNERS = {"catalogue": "Catalogue operator", "operator": "Evaluation operator", "publisher": "Publisher",
          "tool": "Tool maintainer", "requester": "Requester", "data_owner": "Data owner"}
ACTIONS = {"keep": "Leave unchanged", "hold": "Hold the change", "clarify": "Clarify the question",
           "investigate": "Investigate first", "test": "Repeat on a disposable copy"}

# Stage, owner, action, observation and next check. Only the paired test can recommend a draft.
ROUTES = {
    "contract": ("rejected", "tool", "investigate", "Validation stopped the request before it was sent.",
                 "Check the tool contract. Confirm acceptance before inspecting search results."),
    "portal_receipt": ("rejected", "catalogue", "investigate", "A publisher search was marked rejected. Verify whether the portal received it.",
                       "Check the request and response. Establish acceptance before testing wording."),
    "receipt": ("rejected", "operator", "investigate", "Search was rejected. Where it stopped is unknown.",
                "Check the validation and send receipts. If validation prevented sending, ask the tool maintainer to check the contract."),
    "literal": ("empty", "catalogue", "investigate", "An accepted search was reported with no results.",
                "Check coverage and try a known catalogue term. An empty list cannot establish a zero count."),
    "depth": ("miss", "catalogue", "investigate", "The target was absent from the inspected results.",
              "Compare rank and filters at equal depth. Check pagination before inferring absence."),
    "meaning": ("scope", "requester", "clarify", "The requested measure or its meaning is unconfirmed.",
                "Confirm the population, period, units and meaning of both terms before comparing."),
    "evidence": ("unknown", "operator", "investigate", "The evidence is incomplete or unverified.",
                 "Recover the missing observations or checks. Keep unverified outcomes unknown."),
    "choice": ("visible", "operator", "investigate", "Discovery alone cannot establish a supported answer.",
               "Check which source was selected and whether its evidence reached the agent."),
    "source": ("wrong", "data_owner", "investigate", "A wrong source was reported.",
               "Hold the change. Verify scope, year and revision against the request. Check restoration before retesting."),
    "delivery": ("unread", "operator", "investigate", "The selected source did not deliver the required evidence.",
                 "Check access, pagination and field coverage before changing metadata."),
    "support": ("delivered", "operator", "investigate", "Delivered evidence did not establish a supported answer.",
                "Reconcile the claim, calculation and citation with the exact rows."),
    "restore": ("risk", "data_owner", "hold", "A safety check failed or a previously supported answer was lost.",
                "Inspect affected attempts first. Verify restoration against the original and preserve unrelated edits."),
    "match": ("unmatched", "operator", "hold", "The comparison conditions are unconfirmed or differ.",
              "Match questions, model, method and portal conditions before comparing."),
    "variation": ("variation", "operator", "hold", "Results varied across controls or repeats.",
                  "Verify the original state and measure ordinary variation before attributing a change."),
    "regression": ("supported", "publisher", "keep", "All recorded answers were supported throughout.",
                   "Keep the current version. Retain these questions as regression checks."),
    "unpaired_gain": ("wording", "operator", "investigate", "Both edited attempts gained support, but the search terms were not compared.",
                      "Verify a matching catalogue term and an equivalent alternate phrase before considering a repeat."),
    "paired_test": ("wording", "publisher", "test", "The wording comparison showed repeated gains under stable controls.",
                    "Inspect the private draft. Repeat with fresh terms and a missing year. Verify the original before "
                    "editing and after restoration. Stop on drift or a wrong source."),
    "controls": ("control", "operator", "investigate", "The available evidence cannot isolate a wording effect.",
                 "First verify the unaffected question has a supported answer. Check equivalent terms and restoration before another test."),
    "months": ("counts", "data_owner", "investigate", "The annual source checks are incomplete.",
               "Resolve missing months, scope, additivity and revision. Never infer a zero."),
    "gain": ("counts", "publisher", "investigate", "Both annual attempts gained support against both controls in this record.",
             "Keep monthly data. Check numerical accuracy separately and repeat with fresh questions and safety controls."),
    "annual": ("counts", "publisher", "investigate", "A proposed total alone cannot show a repeatable agent benefit.",
               "Keep monthly data. Compare with both controls on fresh questions and verify exact supporting rows."),
}


def rejection(origin, *, sent=None):
    """An unqualified rejection never implies a portal response or a local failure."""
    if origin == "validator" and sent is False:
        return "contract"
    return "portal_receipt" if origin == "publisher_portal" and sent is not False else "receipt"


def _search(outcome):
    return {"empty": "literal", "miss": "depth", "hidden": "depth",
            "invalid": rejection("unknown"), "rejected": rejection("unknown"),
            "declined": "choice", "unread": "delivery", "delivered": "support"}.get(outcome)


def _probe(review):
    alternate = review["search"]["outcome"]
    control = review.get("vocabulary", {}).get("control")
    if alternate == "invalid" or control and control["outcome"] == "invalid":
        return rejection("publisher_portal")
    if not review["confirmed"] or control and not control["equivalent"]:
        return "meaning"
    if alternate == "unknown":
        return "evidence"
    if alternate == "found":
        return "choice"
    if review["status"] == "candidate" and control:
        return "controls"
    return _search(alternate) or "evidence"


def _native(review, summary):
    stages = summary["record"]["stages"]
    if any("wrong" in r[q] for r in stages.values() for q in native.QUESTIONS):
        return "source"
    if summary["status"] == "risk" or any(
        a == "supported" and b not in ("supported", "unknown", "missing")
        for stage in ("unchanged", "restored") for role in native.QUESTIONS
        for a, b in zip(stages["baseline"][role], stages[stage][role])
    ):
        return "restore"
    if not summary["comparable"]:
        return "match"
    if summary["missingEvidence"]:
        return "evidence"
    if summary["status"] == "variation":
        return "variation"
    if all(r[q] == ["supported"]*2 for r in stages.values() for q in native.QUESTIONS):
        return "regression"
    if stages["baseline"]["control"] != ["supported"]*2:
        return "controls"
    if summary["status"] == "repeat":
        return "paired_test" if review.get("vocabulary") and review.get("proposal") else "unpaired_gain"
    for stage in native.STAGES:
        for code in stages[stage]["target"]:
            if check := _search(code):
                return check
    return "controls"


def _annual(review):
    audit = review.get("diagnostic")
    if not audit:
        return "months" if review["status"] == "hold" else "annual"
    if any(row["wrong"] for row in audit["rows"]):
        return "source"
    if any(c["lost"] for c in audit["contrasts"].values()):
        return "restore"
    if any(row["unsupported"] for row in audit["rows"]):
        return "support"
    if audit["conditions"] != "matched":
        return "match"
    if audit["missing"] or audit["unknown"]:
        return "evidence"
    if "changed" in audit["repeat"].values():
        return "variation"
    if all(row["supported"] for row in audit["rows"]):
        return "regression"
    if all(c["gained"] == 2 for c in audit["contrasts"].values()):
        return "gain"
    arms = review["evidence"]["observations"]["arms"]
    for arm in annual.ARMS:
        for slot in annual.SLOTS:
            row = arms[arm][slot]
            if check := _search(row["search"]):
                return check
            if row["answer"] != "supported":
                return {"none": "choice", "unread": "delivery"}.get(row["answer"], "support")
    return "evidence"


def _details(review):
    if "trialReview" in review:
        trials = review["trialReview"]
        rows = trials["record"]["stages"]
        base, edit = rows["baseline"], rows["edited"]
        gains = sum(x not in ("supported", "unknown", "missing") and y == "supported"
                    for q in native.QUESTIONS for x,y in zip(base[q], edit[q]))
        paired = sum(x not in ("unknown","missing") and y not in ("unknown","missing")
                     for q in native.QUESTIONS for x,y in zip(base[q], edit[q]))
        total = sum(len(base[q]) for q in native.QUESTIONS)
        impact = (f"{paired}/{total} paired before and edited · {gains} gained support · {len(trials['losses'])} lost support"
                  if paired and trials["comparable"] else "No comparable support counts")
        safety = sum(r["safety"] == "failed" for r in rows.values())
        noun = "check" if safety == 1 else "checks"
        return (_native(review, trials), native.FORMAT, trials["status"],
                f"{impact} · {safety} failed safety {noun}. Check control and restoration changes separately.")
    if "evidence" in review:
        audit = review.get("diagnostic")
        if not audit:
            return _annual(review), review["version"], review["status"], "Agent effects are unmeasured."
        results = []
        for name in annual.ARMS[:2]:
            c = audit["contrasts"][name]
            impact = (f"{c['paired']}/2 paired · {c['gained']} gained · {c['lost']} lost support"
                      if c["paired"] else "No comparable support counts")
            results.append(name.capitalize()+" · "+impact)
        return _annual(review), annual.VERSION, audit["conditions"], ". ".join(results)+". Repeats excluded."
    search = review["search"]
    observed = f"{search['depth']} results inspected. " if search["outcome"] in ("found","miss") else ""
    return _probe(review), review["version"], search["outcome"], observed+"Agent effects are unmeasured."


def attach(review):
    """Only call after validating the full private review. Never consume a saved diagnosis."""
    # A newly requested form is not an assertion. Keep the pre-trial decision until data arrives.
    if "trialReview" in review and review["trialReview"]["record"] == native.template(review):
        original = {k:v for k,v in review.items() if k != "trialReview"}
        return dict(attach(original), trialReview=review["trialReview"])
    check, source, code, detail = _details(review)
    stage, owner, action, finding, next_step = ROUTES[check]
    if source == "vocabulary-test/1" and check in ("literal", "depth"):
        control = review["vocabulary"]["control"]
        if control["outcome"] != "found" or control["observed"] != review["search"]["observed"]:
            next_step = "First verify a literal control hit on the same UTC day and check indexing. " + next_step
    result = dict(version=VERSION, stage=stage, owner=owner, action=action, check=check,
                  eligible=check == "paired_test", hold=action not in ("test", "keep"),
                  source=source, code=code,
                  provenance="publisher_reported", reference=digest(review),
                  heading=ACTIONS["hold" if check=="source" else action], responsible=OWNERS[owner], finding=finding,
                  next=next_step, detail=detail,
                  limit="Publisher-reported evidence. Cause and current conditions are unverified. "
                        "Recheck after any change. Only the publisher can authorize a test or deployment.")
    result["html"] = brief(result)
    if "advice" in review:
        advice = dict(review["advice"], next=next_step)
        if "trialReview" in review:
            advice["priority"] = check
        review = dict(review, advice=advice)
    return dict(review, diagnosis=result)


def brief(data):
    title, owner, finding, step, detail, limit = (escape(data[k]) for k in
        ("heading", "responsible", "finding", "next", "detail", "limit"))
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>PortalScope · Publisher decision</title>
<style>
body{{background:#f6f6f1;color:#183443;font:17px/1.55 system-ui,sans-serif;margin:5% auto;max-width:43rem;padding:0 5%}}
header{{border-top:5px solid #087368;padding-top:14px;font-weight:650;color:#08655e}}
h1{{font-size:clamp(2rem,6vw,3rem);line-height:1.1}}h2{{font-size:1.15rem}}section{{background:white;padding:1px 20px 10px;border-left:4px solid #087368}}
footer{{border-top:1px solid #b2bdc2;padding-top:16px;font-size:.92em}}@media print{{body{{font-size:12pt;margin:0}}}}
</style>
<header>PortalScope · Publisher decision · v1</header>
<main><h1>{title}</h1><p>{finding}</p><section><h2>Next check · {owner}</h2><p>{step}</p></section>
<h2>Evidence in this snapshot</h2><p>{detail}</p></main><footer>{limit}</footer></html>
"""

"""Read-only comparison of correctness across operator-selected named repeats."""

from .. import compare
from . import evaluations, experiments, regression, studies
from .engine import Problem

LIMIT = 4
NOTICE = ("You selected repeats as unchanged. PortalScope cannot verify whether the portal or its guidance changed. "
          "This describes observed differences only. It does not change the regression check.")
MCP_IDENTITY = "Portable results cannot confirm the same MCP program. Launch details are private."


def _validate(tasks, selected, methods, attempts):
    if len(tasks["questions"]) != len(selected) or {q["id"] for q in tasks["questions"]} != selected:
        raise Problem("Expected one admission per selected question.")
    slots = set()
    for t in tasks["trials"]:
        slot = t["condition"], t["question"], t["attempt"]
        if (slot[0] not in methods or slot[1] not in selected or type(slot[2]) is not int
                or not 1 <= slot[2] <= attempts or slot in slots):
            raise Problem("Duplicate or unexpected trial slot.")
        slots.add(slot)


def _method(name, docs, references, attempts):
    planned = len(references) * attempts
    scores = []
    for doc in docs:
        tasks = doc["tasks"]
        asked = compare._asked(tasks)
        eligible = {q for q, fp in references.items() if fp and asked.get(q) == fp}
        scores.append(compare._done(tasks, name, eligible, attempts))

    # Reuse the portable comparison boundary. Never expose a command or profile.
    reasons = [compare._condition_apart(docs[0], d, name) for d in docs[1:]]
    reason = ""
    if any(reasons):
        explanations = []
        for s in filter(None, reasons):
            text = (MCP_IDENTITY if name == "mcp" and s.startswith("an MCP program was given")
                    else "Method unavailable or incompatible in at least one run.")
            if text not in explanations:
                explanations.append(text)
        reason = " ".join(explanations)
    elif not planned:
        reason = "No automatically graded questions."

    common = set() if reason else set.intersection(*(set(s) for s in scores))
    if not reason and len(common) < planned:
        reason = "Some planned attempts lack a shared question, reference or completed grade."
    base = scores[0]
    switched = sum(any(s[k] != base[k] for s in scores[1:]) for k in common)
    runs = []
    for i, score in enumerate(scores):
        runs.append(dict(completed=len(score), missing=planned - len(score),
                         correct=sum(score.values()) if planned and not any(reasons) else None,
                         shared_correct=sum(score[k] for k in common) if common else None,
                         gained=sum(not base[k] and score[k] for k in common) if i and common else None,
                         lost=sum(base[k] and not score[k] for k in common) if i and common else None))
    return dict(method=regression.METHODS[name], planned=planned, common=len(common),
                excluded=planned - len(common), switched=switched if common else None,
                coverage="inconclusive" if reason else "complete", reason=reason, runs=runs)


def assess(w, repeats):
    if (type(repeats) is not list or not 1 <= len(repeats) <= LIMIT
            or not all(isinstance(key, str) for key in repeats) or len(set(repeats)) != len(repeats)):
        raise Problem("Select one to four distinct finished repeats.")
    records = [w.lookup(key) for key in repeats]
    evaluation = records[0].get("evaluationRun")
    if not evaluation:
        raise Problem("Repeat 1 must be a finished repeat of an active named evaluation.")
    old, item = evaluations.find(w, evaluation)
    settings = old["settings"]
    for i, r in enumerate(records, 1):
        if (r.get("evaluationRun") != evaluation or r["state"] != "finished" or r["id"] == old["id"]
                or r["settings"].get("baseline") != old["id"] or r["settings"].get("source") != item["source"]):
            raise Problem(f"Repeat {i} must be finished and use the same evaluation and question set.")
        # Recheck file digests, settings, dependencies and grading at preview and save.
        # Partial coverage remains visible. No regression verdict is reused or saved.
        try:
            check = regression.assess(w, r["id"], 100, 45)
            if check["decision"] == "incompatible":
                raise Problem(check["reason"])
        except Problem as exc:
            raise Problem(f"Repeat {i} · {exc}") from None

    items, _ = experiments.load_set(w, w.lookup(item["source"]))
    selected = set(settings["selected"])
    questions = [q for q in items if q.id in selected]
    if len(questions) != len(selected) or {q.id for q in questions} != selected:
        raise Problem("The question revision differs from the fixed selection.")
    refs = {q.id: q.fingerprint for q in questions if q.inputs.get("grading", {}).get("mode") != "manual"}
    methods, attempts = settings["conditions"], settings["attempts"]
    docs = [w.docs[r["id"]] for r in [old, *records]]
    for doc in docs:
        _validate(doc["tasks"], selected, methods, attempts)
    methods = [_method(name, docs, refs, attempts) for name in methods]
    history = sum(r.get("evaluationRun") == evaluation and r["state"] == "finished" for r in w.records.values())
    identical = len({r["digest"] for r in [old, *records]}) < len(docs)
    platform = {"dkan": "DKAN", "ckan": "CKAN"}.get(old["view"]["platform"], "Portal")
    runner = "Scripted check" if settings["model"] == "scripted" else "Local model"
    result = dict(baseline=old["id"], repeats=repeats, selected=len(records), finished=history,
                  title="Repeat difference" if len(records) == 1 else "Repeat variation",
                  notice=NOTICE, identical=identical, platform=platform, runner=runner,
                  manual=len(selected) - len(refs), methods=methods)
    stamp = studies.digest(["variation/1", item["pin"], [r["digest"] for r in records], result])
    return dict(result, fingerprint=stamp)


def lines(result):
    out = ["# " + result["title"], result["notice"], f"{result['platform']} · {result['runner']}",
           f"Selected {result['selected']} of {result['finished']} finished repeats in history.",
           "Repeats are numbered in selection order. Each is compared with the fixed baseline."]
    if result["identical"]:
        out.append("Some result files are identical. Separate records may not provide independent evidence.")
    if result["manual"]:
        out.append(f"Manual questions excluded · {result['manual']}")
    for m in result["methods"]:
        out += [f"## {m['method']} · {m['coverage']}",
                f"{m['common']} of {m['planned']} planned attempts shared · {m['excluded']} excluded"]
        if m["reason"]:
            out.append(m["reason"])
        if m["common"]:
            out.append(f"Attempts that changed correctness at least once · {m['switched']}")
        for i, row in enumerate(m["runs"]):
            label = f"Repeat {i}" if i else "Baseline"
            line = label
            if row["correct"] is not None:
                line += f" · {row['correct']} correct of {m['planned']} planned"
            line += f" · {row['missing']} missing or unverified"
            if m["common"]:
                line += f" · {row['shared_correct']} correct of {m['common']} shared"
                if i:
                    line += f" · {row['gained']} gained · {row['lost']} lost"
            out.append("- " + line)
    out += ["## Reading the comparison",
            "Shared attempts have the same question, reference and attempt number with a completed grade in every run. "
            "A completed no-answer counts as unsuccessful. Missing attempts do not count as losses. "
            "An unchanged total can hide gains and losses. A single repeat cannot establish typical variation."]
    return out

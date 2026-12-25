"""Join saved targeted readiness scans to a fixed evaluation. Never launches work."""
from datetime import datetime, timedelta, timezone

from .. import compare
from ..tasks import questions
from . import experiments, profiles, regression, selection, suitability, targets
from .selection import Problem


def _finished_before(first, second, finished):
    try:
        a, b = (datetime.fromisoformat(r["started"]) for r in (first, second))
        end = datetime.fromisoformat(finished)
        elapsed = first["elapsed"]
        if (a.tzinfo == b.tzinfo == end.tzinfo == timezone.utc and a <= end < b and type(elapsed) is int and elapsed >= 0
                and a + timedelta(seconds=elapsed) < b):
            return
    except (KeyError, ValueError, TypeError, OverflowError):
        pass
    raise Problem("Use distinct times in order. Scan, run the baseline, rescan, then repeat the evaluation.")


def _resource_map(receipt):
    return {(item["key"], key):key for item in receipt["items"] for key in item["selected"]}


def _question_rows(items, selected, selection_map, left, right, methods, attempts):
    """Retain planned slots even for stale answers or incomplete method pairs."""
    asked = [compare._asked(t) for t in (left,right)]
    selected = set(selected)
    source = [q for q in items if q.id in selected]
    if not selected or len(source) != len(selected) or {q.id for q in source} != selected:
        raise Problem("The evaluation questions no longer match the saved revision.")
    rows = []
    for question in source:
        key = (question.inputs.get("dataset"), question.inputs.get("resource"))
        if question.template == questions.HAND or key not in selection_map:
            raise Problem("Choose only portal-verified questions on individual resources in the targeted selection.")
        valid = all(q.get(question.id) == question.fingerprint for q in asked)
        scores = []
        for name in methods:
            a, b = (compare._done(t,name,{question.id},attempts) for t in (left,right))
            pairs = a.keys() & b.keys() if valid else set()
            scores.append(dict(method=regression.METHODS[name], planned=attempts, matched=len(pairs),
                               before=sum(a[p] for p in pairs), after=sum(b[p] for p in pairs),
                               gained=sum(not a[p] and b[p] for p in pairs),
                               lost=sum(a[p] and not b[p] for p in pairs)))
        rows.append(dict(resource=selection_map[key], template=question.template,
                         question=question.id, verified=valid, methods=scores))
    return rows


def _coverage(tasks, method, selected, attempts):
    """Account for each side independently, including slots lost to budget limits."""
    trials = [t for t in tasks["trials"] if t["condition"] == method]
    slots = [(t["question"], t["attempt"]) for t in trials]
    if (any(q not in selected or type(n) is not int or not 1 <= n <= attempts for q,n in slots)
            or len(set(slots)) != len(slots)):
        raise Problem("Duplicate or unexpected trial slot in the evaluation.")
    asked = compare._asked(tasks)
    current = {q for q,fp in selected.items() if asked.get(q) == fp}
    done = compare._done(tasks, method, current, attempts)
    limited = sum(t["outcome"] == "limit" and t["question"] in current for t in trials)
    return dict(correct=sum(done.values()), completed=len(done), limited=limited,
                other=len(selected)*attempts - len(done) - limited)


def _totals(rows, expected):
    result = []
    for i, check in enumerate(expected):
        totals = {field:sum(r["methods"][i][field] for r in rows)
                  for field in ("planned","matched","before","after","gained","lost")}
        if (any(check[k] != n for k,n in totals.items())
                or any(r["methods"][i]["method"] != check["method"] for r in rows)):
            raise Problem("Resource results disagree with the evaluation. Check question and answer revisions.")
        result.append(dict(method=check["method"], **totals))
    return result


def _delivery(record, tasks):
    """Index strongest confirmed observations by question ID, method and attempt."""
    observations = targets.summary(record) or {}
    result = {}
    for item in observations.get("trials", []):
        if not 1 <= item["trial"] <= len(tasks["trials"]):
            continue
        trial = tasks["trials"][item["trial"]-1]
        question = record["view"]["questions"][item["question"]-1]["id"]
        slot = question, item["method"], item["attempt"]
        if slot != (trial["question"], trial["condition"], trial["attempt"]):
            continue
        status = item["status"]
        if item["unmeasured"] != 0 and status not in ("row", "value"):
            status = "unknown"
        outcome = trial.get("outcome")
        result[slot] = dict(status=status, outcome=outcome if outcome in
                            ("correct","wrong","no-answer","limit") else "other")
    return result


def _tested(resources):
    subset = [r for r in resources if r["questions"]]
    return dict(count=len(subset), before=sum(r["before"]["state"] == "supported" for r in subset),
                after=sum(r["state"] == "supported" for r in subset))


def assess(w, repeat, scan, profile):
    # Caller holds the workspace lock through any report creation.
    required = profiles.resolve(w, profile)
    verified = regression.assess(w, repeat, 100, 45)
    if verified["decision"] == "incompatible":
        raise Problem(verified["reason"])
    old, current, later = (w.lookup(x) for x in (verified["baseline"], repeat, scan))
    settings = old["settings"]
    if (current["settings"].get("baseline") != old["id"]
            or current["settings"]["source"] != settings["source"]):
        raise Problem("Choose a repeat of the same evaluation and question revision.")
    source = w.lookup(settings["source"])
    config = source["settings"]
    if source["state"] != "finished" or not config.get("use_selection") or not config.get("originRun"):
        raise Problem("Generate questions from a targeted scan using its exact selection.")
    first = w.lookup(config["originRun"])
    start, end = selection.pin(first), selection.pin(later)
    if config.get("selectionDigest") != first.get("selectionDigest"):
        raise Problem("The source scan no longer matches the question selection.")
    if not later["settings"].get("reuse") or later["settings"].get("baseline") != first["id"]:
        raise Problem("Select a rescan that reused the question set’s original scan.")
    items, portal = experiments.load_set(w, source)
    fit = suitability.compare(first, later, required)
    if (config["url"] != settings["url"] or first["settings"]["url"] != settings["url"]
            or portal["platform"] != fit["platform"] or portal.get("base_path","") != start["base"]
            or any(r["view"]["platform"] != fit["platform"] for r in (old,current))):
        raise Problem("The scans and evaluation must use the same portal and installation.")
    runs = [w.docs[r["id"]]["run"] for r in (first,old,later,current)]
    if any(type(run.get("allow_private")) is not bool or run["allow_private"] != runs[0]["allow_private"]
           for run in runs):
        raise Problem("Use the same local or public access mode throughout.")
    _finished_before(first, old, runs[0].get("finished"))
    _finished_before(old, later, runs[1].get("finished"))
    _finished_before(later, current, runs[2].get("finished"))
    left, right = (w.docs[r["id"]]["tasks"] for r in (old,current))
    rows = _question_rows(items, settings["selected"], _resource_map(end), left, right,
                          settings["conditions"], settings["attempts"])
    methods = _totals(rows, verified["methods"])
    fingerprints = {q.id:q.fingerprint for q in items if q.id in settings["selected"]}
    for method, name in zip(methods, settings["conditions"], strict=True):
        for side, tasks in (("baseline", left), ("repeat", right)):
            method[side] = _coverage(tasks, name, fingerprints, settings["attempts"])
    delivery = [_delivery(old, left), _delivery(current, right)]
    for row in rows:
        if not row["verified"] or row["template"] not in ("minimum", "maximum"):
            continue
        for score, name in zip(row["methods"], settings["conditions"], strict=True):
            score["delivery"] = []
            for n in range(1, settings["attempts"]+1):
                slot = row["question"], name, n
                score["delivery"].append(dict(attempt=n, baseline=delivery[0].get(slot),
                                              repeat=delivery[1].get(slot)))
    prompts = {q["id"]: q for q in old["view"]["questions"]}
    for row in rows:
        prompt = prompts[row["question"]]
        row.update(sentence=prompt["sentence"], fields=prompt["fields"])
    for resource in fit["resources"]:
        resource["questions"] = [row for row in rows if row["resource"] == resource["resource"]]
    tested = _tested(fit["resources"])
    repeats = sum(r.get("evaluationRun") == current["evaluationRun"] and r["state"] == "finished"
                  for r in w.records.values())
    if sum(len(r["questions"]) for r in fit["resources"]) != len(rows):
        raise Problem("Each question must map to exactly one resource.")
    return dict(scan=scan, origin=first["id"], repeat=repeat, baseline=old["id"], source=source["id"],
                runner=verified["runner"], model=settings["model"], platform=verified["platform"],
                fit=fit, tested=tested["count"], tested_fit=tested, finished_repeats=repeats, questions=len(rows), unverified=sum(not q["verified"] for q in rows),
                methods=methods, complete=all(m["matched"] == m["planned"] for m in methods),
                metadata=selection.changes(first,later))


def lines(result):
    fit = result["fit"]
    tested = result["tested_fit"]
    out = ["# Suitability and agent performance", f"{result['platform']} · {result['runner']}",
           f"Selected questions {result['questions']} · Resources with questions {result['tested']} of {fit['checked']}",
           f"Profile matches on resources with questions · Baseline {tested['before']} · Later {tested['after']}",
           f"Finished repeats in evaluation history {result['finished_repeats']} · Only the selected repeat is shown.",
           "Gains and losses describe changes at the same attempt number. Independent attempts can vary.",
           f"Questions without matching verified revisions {result['unverified']}",
           "Matched scores require identical question and answer fingerprints. Each run counts correct answers against the fixed revision only. A completed no-answer is unsuccessful.",
           "The profile is applied retrospectively. Changes in answers cannot establish the effect of an edit."]
    if not result["complete"]:
        out.append("Incomplete coverage. Unmatched attempts are excluded. The comparison is inconclusive.")
    for row in result["methods"]:
        out += [f"## {row['method']} · Correct across all {row['planned']} planned",
                f"Baseline {row['baseline']['correct']} · Repeat {row['repeat']['correct']}",
                f"Matched {row['matched']} of {row['planned']} attempts",
                f"Correct on matched attempts · Baseline {row['before']} · Repeat {row['after']}",
                f"Gained {row['gained']} · Lost {row['lost']} · Unmatched {row['planned'] - row['matched']}"]
        for side in ("baseline","repeat"):
            counts = row[side]
            out.append(f"{side.title()} across {row['planned']} planned · Correct {counts['correct']} · Completed {counts['completed']} · Limit reached {counts['limited']} · Other or unverified {counts['other']}")
    if result["metadata"] is not None:
        out.append(f"Datasets with changed scanned metadata {result['metadata']['changed']} of {result['metadata']['datasets']}. This check cannot establish unchanged file contents.")
    else:
        out.append("Metadata comparison unavailable.")
    return out + ["## Profile across selected resources", *suitability.comparison_lines(fit)[1:]]

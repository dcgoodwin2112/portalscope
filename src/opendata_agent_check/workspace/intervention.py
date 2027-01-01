"""Controlled, descriptive comparison of existing named repeats. Never runs a trial."""

from datetime import datetime, timedelta, timezone

from . import studies, variation
from .engine import Problem

CHANGES = {"api-link": "API discovery link", "title": "Dataset title",
           "description": "Dataset description", "fields": "Field metadata",
           "guidance": "Published guidance", "other": "Other portal change",
           "row-order": "Row order", "unchanged": "No edit (unchanged control)"}
NOTICE = ("The operator chose the runs and declared the change and any restoration. PortalScope cannot verify "
          "portal states or whether scores influenced selection. Net changes use the fixed baseline. "
          "This comparison cannot establish cause and does not change the regression gate.")


def _interval(w, key):
    row = w.lookup(key)
    try:
        run = w.docs[key]["run"]
        start = datetime.fromisoformat(row["started"])
        opened, end = (datetime.fromisoformat(run[k]) for k in ("started", "finished"))
        elapsed = row["elapsed"]
        if (start.tzinfo == opened.tzinfo == end.tzinfo == timezone.utc and start <= opened <= end
                and type(elapsed) is int and elapsed >= 0):
            # The runner can still be writing the final result after its last observation.
            return start, max(end, start + timedelta(seconds=elapsed))
    except (KeyError, ValueError, TypeError, OverflowError):
        pass
    raise Problem("Choose finished runs with intact UTC start and finish times.")


def _contrast(method, edit_index, identical):
    rows = method["runs"]
    for row in rows:
        row["net"] = None if row["gained"] is None else row["gained"] - row["lost"]
    result = dict(edited_net=None, max_control_magnitude=None, larger=None, gap=None)
    if (method["coverage"] != "complete" or not method["common"]
            or any(row["net"] is None for row in rows[1:])):
        return dict(result, summary="Inconclusive. Full coverage is required. Any net counts cover only shared attempts.")
    if identical:
        return dict(result, summary="Inconclusive. Identical files may duplicate evidence. Net counts are descriptive only.")
    edited = rows[edit_index]["net"]
    controls = [r["net"] for i, r in enumerate(rows) if i and i != edit_index]
    if not controls:
        return dict(result, summary="Variation unassessed. No controls selected.")
    largest = max(abs(n) for n in controls)
    result.update(edited_net=edited, max_control_magnitude=largest)
    groups = [f"Edited {edited:+d}"]
    for label, group in (("Before edit", controls[:edit_index-1]), ("Restored", controls[edit_index-1:])):
        if group:
            groups.append(label + " " + ", ".join(f"{v:+d}" for v in group))
    summary = "Net correct answers · " + " · ".join(groups) + ". "
    if len(controls) == 1:
        summary += "One control cannot establish a range."
    else:
        result["larger"] = abs(edited) > largest
        relation = "exceeds" if result["larger"] else "does not exceed"
        # Distance to the signed control interval answers a different question.
        gap = edited - min(max(edited, min(controls)), max(controls))
        result["gap"] = gap
        position = (f"{gap} above" if gap > 0 else f"{-gap} below" if gap < 0 else "within")
        summary += (f"The edited score is {position} the observed control range. "
                    f"Its absolute change from baseline ({abs(edited)}) {relation} the largest "
                    f"control change ({largest}).")
    return dict(result, summary=summary)


def assess(w, edited, controls, restored, change, *, allow_uncontrolled=False):
    if not isinstance(change, str) or change not in CHANGES:
        raise Problem("Choose a supported portal change.")
    minimum = 0 if allow_uncontrolled else 1
    if type(controls) is not list or type(restored) is not list or not minimum <= len(controls) + len(restored) <= 3:
        if allow_uncontrolled:
            raise Problem("Choose at most three controls before the edit or after restoration.")
        raise Problem("Choose one to three controls before the edit or after restoration.")
    keys = [*controls, edited, *restored]
    if not all(isinstance(k, str) for k in keys) or len(set(keys)) != len(keys):
        raise Problem("Assign each finished repeat exactly one role.")
    timing = {k: _interval(w, k) for k in keys}
    ordered = sorted(keys, key=timing.get)
    if ordered.index(edited) != len(controls) or set(ordered[:len(controls)]) != set(controls):
        raise Problem("Controls must precede the edit. Restored runs must follow it.")
    data = variation.assess(w, ordered)
    baseline = data["baseline"]
    timing[baseline] = _interval(w, baseline)
    sequence = [baseline, *ordered]
    if any(timing[a][1] >= timing[b][0] for a, b in zip(sequence, ordered)):
        raise Problem("Run times overlap or tie. Each run must finish before the next starts, in distinct seconds.")
    index = 1 + len(controls)
    roles = ["Baseline", *(f"Control {i+1}" for i in range(len(controls))), "Edited",
             *(f"Restored {i+1}" for i in range(len(restored)))]
    for method in data["methods"]:
        method["contrast"] = _contrast(method, index, data["identical"])
    data.update(title="Controlled comparison", notice=NOTICE, roles=roles, change=CHANGES[change],
                controls=len(keys)-1, restored=len(restored))
    data["fingerprint"] = studies.digest(["intervention/1", data["fingerprint"], change, roles,
                                         [[v.isoformat() for v in timing[k]] for k in sequence]])
    return data


def lines(result):
    out = ["# Controlled comparison", result["notice"], f"{result['platform']} · {result['runner']}",
           "Declared change · " + result["change"], "Run order · " + " → ".join(result["roles"]),
           f"Controls · {result['controls']} total · {result['restored']} declared restored",
           f"Selected {result['selected']} of {result['finished']} finished repeats in history."]
    if result.get("comparison"):
        out[1:1] = ["## Comparison plan", *result["comparison"]["lines"]]
    if result["identical"]:
        out.append("Some selected results are identical files.")
    if result["manual"]:
        out.append(f"Manual questions excluded · {result['manual']}")
    for method in result["methods"]:
        out += [f"## {method['method']} · {method['common']} of {method['planned']} planned attempts shared",
                method["contrast"]["summary"]]
        if method["reason"]:
            out.append(method["reason"])
        out.extend(run_lines(result["roles"], method))
    return out + ["## Reading the comparison",
                  "Shared attempts use the same question, reference and attempt number in all runs. "
                  "A completed no-answer is unsuccessful. Missing attempts do not count as losses. "
                  "Net is gains minus losses against baseline. Equal totals can hide changes in both directions. "
                  "The largest observed control change is not a statistical threshold."]


def run_lines(roles, method):
    for role, row in zip(roles, method["runs"], strict=True):
        line = f"- {role} · {row['missing']} missing or unverified"
        if row["correct"] is not None:
            line += f" · {row['correct']} correct of {method['planned']} planned"
        if row["shared_correct"] is not None:
            line += f" · {row['shared_correct']} correct of {method['common']} shared"
        if row["net"] is not None:
            line += f" · {row['gained']} gained · {row['lost']} lost · Net {row['net']:+d}"
        yield line

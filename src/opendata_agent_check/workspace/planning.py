"""A comparison plan records intent. A launch binds its role before the worker starts."""
from datetime import datetime, timezone

from . import evaluations, experiments, studies
from .engine import Problem
from .intervention import CHANGES, _interval

LABELS = {"control": "Before edit", "edited": "Edited", "restored": "Restored"}
INSTRUCTIONS = {
    "control": "Keep the portal unchanged from the baseline.",
    "edited": "Make only the planned change and verify it is visible.",
    "restored": "Restore the original state and verify it before running.",
}
NOTICE = "Roles describe intended portal states in this evaluation. PortalScope cannot verify edits, restoration or earlier exploration."


def sequence(change, before, restored, min_coverage, max_losses):
    if not isinstance(change, str) or change not in CHANGES:
        raise Problem("Choose a supported portal change.")
    if (type(before) is not int or type(restored) is not int or min(before, restored) < 0
            or before + restored > 3):
        raise Problem("Plan up to three controls before the edit or after restoration.")
    if (type(min_coverage) is not int or not 1 <= min_coverage <= 100
            or type(max_losses) is not int or not 0 <= max_losses <= 45):
        raise Problem("Use whole numbers for coverage (1–100%) and losses (0–45) per method.")
    return ["control"] * before + ["edited"] + ["restored"] * restored


def _history(w, item):
    return [r for r in w.records.values() if r.get("evaluationRun") == item["id"]]


def create(w, id, change, before, restored, min_coverage, max_losses):
    options = dict(change=change, before=before, restored=restored,
                   min_coverage=min_coverage, max_losses=max_losses)
    sequence(**options)
    with w.lock:
        base, item = evaluations.find(w, id)
        if "comparison" in item or "comparisonDigest" in item:
            raise Problem("This evaluation already has a fixed comparison plan.")
        if w.records.get(w.active, {}).get("evaluationRun") == id:
            raise Problem("Finish the current repeat before planning a comparison.")
        evaluations._require_current(w, base)
        _, pin = evaluations.definition(w, base)
        if pin != item["pin"]:
            raise Problem("The fixed baseline changed.")
        experiments.load_set(w, w.lookup(item["source"]))
        plan = dict(options=options, created=datetime.now(timezone.utc).isoformat(),
                    prior=sorted(r["id"] for r in _history(w, item)))
        updated = dict(item, comparison=plan, comparisonDigest=studies.digest(["schedule/1", id, pin, plan]))
        w._publish(dict(base, evaluation=updated))
        return status(w, updated)


def _instruction(change, role):
    return INSTRUCTIONS["control" if change == "unchanged" else role]


def _slot(item, number, role, skipped, nonce):
    digest = studies.digest(["slot/1", item["comparisonDigest"], number, skipped, nonce])
    change = CHANGES[item["comparison"]["options"]["change"]]
    omitted = sequence(**item["comparison"]["options"])[number-skipped-1:number-1]
    warning = ""
    if omitted:
        warning = "Starting this step permanently omits " + ", ".join(LABELS[r] for r in omitted) + "."
        if "edited" in omitted:
            warning += " No planned decision will be possible."
    return dict(number=number, role=role, instruction=_instruction(item["comparison"]["options"]["change"], role), change=change, warning=warning,
                skipped=skipped, digest=digest)


def status(w, item):
    if "comparison" not in item and "comparisonDigest" not in item:
        return None
    plan = item.get("comparison")
    if studies.digest(["schedule/1", item["id"], item["pin"], plan]) != item.get("comparisonDigest"):
        raise Problem("The saved comparison plan changed.")
    options = plan["options"]
    roles = sequence(**options)
    assigned = {}
    extras = 0
    previous = set(plan["prior"])
    for row in _history(w, item):
        slot = row.get("comparisonSlot")
        if slot is None:
            if row["id"] not in previous:
                extras += 1
            continue
        number = slot.get("number") if isinstance(slot, dict) else None
        if (type(number) is not int or not 1 <= number <= len(roles)
                or number in assigned or row["id"] in previous):
            raise Problem("The saved comparison binding changed.")
        assigned[number] = row
    last = 0
    for number, row in sorted(assigned.items()):
        expected = _slot(item, number, roles[number-1], number-last-1, row["nonce"])
        if row["comparisonSlot"] != expected:
            raise Problem("The saved comparison binding changed.")
        last = number
    slots = []
    for number, role in enumerate(roles, 1):
        row = assigned.get(number)
        state = "omitted" if number <= last else "pending"
        if row:
            state = row["state"] if row["state"] in ("queued", "running", "stopping", "finished", "stopped", "interrupted") else "failed"
        slots.append(dict(number=number, role=role, label=LABELS[role], instruction=_instruction(options["change"], role),
                          state=state, run=row["id"] if row else None))
    return dict(**options, label=CHANGES[options["change"]], created=plan["created"],
                prior=len(previous), extras=extras, slots=slots, notice=NOTICE,
                complete=all(s["state"] == "finished" for s in slots))


def binding(w, item, number, skip, nonce):
    """A skipped gap cannot later be filled. The approval covers that exact gap."""
    if type(skip) is not bool or (number is None and skip):
        raise Problem("Specify a planned step before skipping earlier steps.")
    info = status(w, item)
    if number is None:
        return None
    if not info or type(number) is not int or not 1 <= number <= len(info["slots"]):
        raise Problem("Select a numbered step of this comparison plan.")
    slot = info["slots"][number-1]
    if slot["run"] and w.keys.get(nonce) == slot["run"]:
        old = w.lookup(slot["run"])["comparisonSlot"]
        if skip == bool(old["skipped"]):
            return old
    if slot["state"] != "pending":
        raise Problem("That step was already launched or omitted. Review the comparison plan.")
    skipped = sum(s["state"] == "pending" for s in info["slots"][:number-1])
    if bool(skipped) != skip:
        raise Problem("Review the next step. Use --skip-earlier only to permanently omit earlier pending steps.")
    return _slot(item, number, slot["role"], skipped, nonce)


def check_start(w, id, nonce):
    """Do not consume a step that the whole-second chronology rule would reject."""
    if nonce in w.keys:
        return
    base, item = evaluations.find(w, id)
    previous = [base["id"]] + [s["run"] for s in status(w, item)["slots"] if s["state"] == "finished"]
    now = datetime.now(timezone.utc).replace(microsecond=0)
    if any(_interval(w, key)[1] >= now for key in previous):
        raise Problem("Wait at least one second after the last run, then retry. No step was used.")


def selection(info):
    chosen = {"control": [], "edited": [], "restored": []}
    for slot in info["slots"]:
        if slot["state"] == "finished":
            chosen[slot["role"]].append(slot["run"])
    return chosen


def planned(w, id):
    _, item = evaluations.find(w, id)
    info = status(w, item)
    if not info:
        raise Problem("Save a comparison plan first.")
    chosen = selection(info)
    if not chosen["edited"]:
        raise Problem("No finished planned edit. Inspect the plan in evaluations. Extra repeats cannot replace it.")
    return (chosen["edited"][0], chosen["control"], chosen["restored"], info["change"],
            info["min_coverage"], info["max_losses"])


def describe(w, edited, controls, restored, change, limits=None):
    _, item = evaluations.find(w, w.lookup(edited)["evaluationRun"])
    info = status(w, item)
    if info is None:
        return None
    chosen = selection(info)
    matches = (chosen["edited"] == [edited] and set(chosen["control"]) == set(controls)
               and set(chosen["restored"]) == set(restored) and info["change"] == change
               and (limits is None or limits == (info["min_coverage"], info["max_losses"])))
    finished = sum(s["state"] == "finished" for s in info["slots"])
    total = len(info["slots"])
    progress = f"{finished} of {total} {'step' if total == 1 else 'steps'} finished"
    spent = any(s["state"] in ("omitted", "interrupted", "stopped", "failed") for s in info["slots"])
    if not matches:
        headline = "Separate selection · differs from the plan"
        guidance = f"Plan progress · {progress}. These results describe only the selected runs and settings."
    elif info["complete"]:
        headline = "All planned runs finished"
        guidance = "Check coverage and losses for each method before interpreting the results."
    else:
        headline = "Comparison incomplete · " + progress
        guidance = "Review the unfinished steps. Verify the portal state before starting a pending step."
    if spent:
        guidance = (guidance + " " if not matches else "") + (
            "A planned step can no longer be completed. Start a new evaluation for a full comparison.")
    lines = [headline, guidance, "Plan saved before its scheduled runs · " + info["label"],
             f"Planned limits per method · Minimum coverage {info['min_coverage']}% · Maximum losses {info['max_losses']}",
             " · ".join(f"{s['number']} {s['label']} ({s['state']})" for s in info["slots"]),
             f"Earlier repeats {info['prior']} · Extra repeats {info['extras']}. Extras cannot replace a planned run.",
             NOTICE]
    return dict(matches=matches, complete=info["complete"], lines=lines)


def withhold_range(result):
    """Preserve pairwise grading and counts, but never infer a range from a partial plan."""
    message = "Comparison incomplete. No planned control range is reported."
    if "gate" in result:
        result["evidence"] = message
    for method in result["methods"]:
        method["contrast"] = dict(edited_net=None, max_control_magnitude=None, larger=None,
                                  gap=None, summary=message)
        if method.get("evidence") in ("single", "observed"):
            method.update(evidence="incomplete", advice=message)

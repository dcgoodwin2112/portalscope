"""Descriptive, fixed-key comparisons. No change to trial grades or the legacy pass tally."""
from .discovery import ARMS, SCENARIOS, jobs, reply_limit

CONTRASTS = (("native", "guided"), ("guided", "continuation"), ("guided", "optimized"))
REASONS = {
    "missing": "Missing or interrupted trial",
    "limits": "Different budgets or parallelism",
    "history": "No comparable write history",
    "source": "Different recording origins",
}
DECISIONS = {
    "loss": "Investigate lost passes before advancing this change.",
    "hold": "Withhold a decision. Resolve the exclusions or incomplete runs.",
    "gain": "Repeat independently before drawing a conclusion about the gain.",
    "cost": "Check the extra work. No additional answer passed.",
    "retain": "Retain the baseline. No additional answer passed.",
}


def limits(record):
    s = record["settings"]
    return s["timeout"], s.get("trial_seconds", 360), reply_limit(s), s["workers"]


def differences(before, after, a, b):
    fields = ("callSeconds", "trialSeconds", "replyTokens", "maxWorkers", "actualParallel")
    labels = ("seconds per call", "seconds per trial", "tokens per reply", "worker limit", "parallel trials")
    left = (*limits(before), a["parallel"])
    right = (*limits(after), b["parallel"])
    return [dict(setting=k, before=x, after=y, label=f"{label} {x} → {y}")
            for k,label,x,y in zip(fields, labels, left, right, strict=True) if x != y]


def index(record, review, site, arm):
    rows = (record.get("view") or {}).get("rows", [])
    return {(r["model"], r["case"]): (r, t, i) for i, (r,t) in enumerate(zip(rows, review["trials"]), 1)
            if r["site"] == site and r["arm"] == arm}


def cost(rows):
    def total(key):
        return sum(r[key] for r in rows)
    return dict(requests=total("requests"), reads=total("gets"), estimated=total("estimated"),
                tokens=total("tokens_in")+total("tokens_out")+total("estimated"),
                seconds=round(total("seconds"), 3))


def compare(before, after, old_review, new_review, site, left, right):
    old, new = index(before, old_review, site, left), index(after, new_review, site, right)
    models = list(dict.fromkeys(after["settings"]["models"] + before["settings"]["models"]))
    keys = {(j["model"], j["case"]) for run, arm in ((before,left),(after,right))
            for j in jobs(run["settings"]) if j["site"] == site and j["arm"] == arm}
    pairs, a_rows, b_rows = [], [], []
    low = high = excluded_losses = 0
    for key in sorted(keys, key=lambda k: (models.index(k[0]), k[1])):
        name = f'Model {models.index(key[0])+1} · {SCENARIOS[key[1]]}'
        reason = None
        if key not in old or key not in new:
            reason = "missing"
        else:
            (a,x,i), (b,y,j) = old[key], new[key]
            if before.get("imported", False) != after.get("imported", False):
                reason = "source"
            elif limits(before) != limits(after) or a["parallel"] != b["parallel"]:
                reason = "limits"
            elif any(t["coverage"]["state"] != "measured" or t["diagnosis"] == "indeterminate" for t in (x,y)):
                reason = "history"
        if reason:
            prior = old[key][0]["passed"] if key in old else None
            later = new[key][0]["passed"] if key in new else None
            lost_grade = prior is True and later is False
            excluded_losses += lost_grade
            # Missing pairs have at most one known side. Incompatible conditions
            # leave a full range for a comparable repeat, even if grades exist.
            low -= int(reason != "missing" or (prior is not False and later is not True))
            high += int(reason != "missing" or (prior is not True and later is not False))
            label = f'{name} · {REASONS[reason]}'
            changes = differences(before, after, a, b) if reason == "limits" else []
            if changes:
                label += " · " + ", ".join(change["label"] for change in changes)
            if lost_grade:
                label += " · Lost pass outside matched totals"
            pairs.append(dict(name=name, excluded=reason, differences=changes, priorPass=prior, laterPass=later, label=label,
                              beforeRow=old[key][2] if key in old else None,
                              afterRow=new[key][2] if key in new else None))
            continue
        a_rows.append(a)
        b_rows.append(b)
        change = int(b["passed"])-int(a["passed"])
        status = {1: "Gained pass", -1: "Lost pass", 0: "Both passed" if a["passed"] else "Neither passed"}[change]
        def detail(r, t):
            c = t["coverage"]
            return dict(passed=r["passed"], diagnosis=t["diagnosis"], covered=c["covered"],
                        needed=c["needed"], summary=c["summary"], repeated=c["repeated"], cost=cost([r]))
        def result(t):
            c = t["coverage"]
            return f'{c["covered"]}/{c["needed"]}' + (" + summary" if c["summary"] else "")
        text = f'{name} · {status} · Rows {result(x)} → {result(y)} · Model requests {a["requests"]} → {b["requests"]}'
        for side, t in (("Before",x), ("After",y)):
            if t["stop"]:
                text += f' · {side} stopped ({t["stop"]})'
        if change == -1:
            text += " · "+y["next"]
        pairs.append(dict(name=name, change=change, label=text, beforeRow=i, afterRow=j,
                          before=detail(a,x), after=detail(b,y)))
    if not pairs:
        return None
    gained = sum(p.get("change") == 1 for p in pairs)
    lost = sum(p.get("change") == -1 for p in pairs)
    missing = len(pairs)-len(a_rows)
    low += gained-lost
    high += gained-lost
    a, b = cost(a_rows), cost(b_rows)
    complete = before["state"] == after["state"] == "finished"
    if lost or excluded_losses:
        decision = "loss"
    elif missing or not complete:
        decision = "hold"
    elif gained:
        decision = "gain"
    elif any(b[k] > a[k] for k in ("requests", "reads", "tokens")):
        decision = "cost"
    else:
        decision = "retain"
    title = f'{site.upper()} · {ARMS[left]} → {ARMS[right]}'
    note = (f'{len(a_rows)} of {len(pairs)} eligible pairs measured · {gained} gained · {lost} lost · '
            f'{missing} excluded. Net pass change bounds {low:+d} to {high:+d}.')
    if excluded_losses:
        note += f' Additional lost passes outside matched totals · {excluded_losses}.'
    if a_rows:
        note += (f' Matched totals before → after · model requests {a["requests"]} → {b["requests"]} · '
                 f'portal reads {a["reads"]} → {b["reads"]} · tokens including estimates {a["tokens"]} → {b["tokens"]} · '
                 f'trial seconds {a["seconds"]} → {b["seconds"]} (timing is descriptive).')
    if not complete:
        note += " Run incomplete."
    return dict(site=site, left=left, right=right, scripted=old_review["scripted"] or new_review["scripted"],
                title=title, decision=decision, next=DECISIONS[decision],
                note=note, scheduled=len(pairs), measured=len(a_rows), excluded=missing, gained=gained, lost=lost,
                excludedLosses=excluded_losses, bounds=[low, high], before=a if a_rows else None, after=b if b_rows else None, pairs=pairs)


def comparisons(record, review, before=None, linked=False):
    if before is None:
        old, old_review = record, review
        contrasts = [(a,b) for a,b in CONTRASTS if {a,b} <= set(record["settings"]["arms"])]
    else:
        old, old_review = before, before["evidenceReview"]
        arms = set(old["settings"]["arms"] + record["settings"]["arms"])
        contrasts = [("guided","continuation")] if linked else [(a,a) for a in ARMS if a in arms]
    results = []
    for a,b in contrasts:
        for site in ("dkan","ckan"):
            group = compare(old, record, old_review, review, site, a,b)
            if group:
                results.append(group)
    return results

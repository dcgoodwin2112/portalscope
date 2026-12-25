"""Summarize sealed local outcomes. Does not contact a portal or provider."""
import argparse
from collections import Counter
import json

from tools import cms_outcome_score as run, cms_confirm_report as earlier

b, q, require, policy = run.b, run.q, run.require, run.policy
ARMS = policy.ARMS


def correct(check, target):
    if not check["proposed"]:
        return False
    return check["verdict"] == ("accepted" if check["proposed"] == target else "mismatch")


def audit_decision(s, arm):
    require(s["fixed"] == s["raw"] or s["raw"] == "invalid")
    changed = s["fixed"] != s["verdict"]
    require(changed == (s["reason"] in ("level", "weak_topic", "unknown_level", "outcome")))
    if changed:
        expected_arm = "outcome" if s["reason"] == "outcome" else "simple"
        require(s["fixed"] == "accepted" and arm in ("both", expected_arm))
        require(s["verdict"] == ("mismatch" if s["reason"] in ("level", "outcome") else "uncertain"))


def inspect(r):
    """Reconcile the selected choice, evidence and the actual observed route."""
    task = q.TASKS[r["key"]]
    steps = r["history"]
    first, last = r["initial"], r["alternate"]
    require(1 <= len(steps) <= 2)
    route = [("first", first)]
    if not first and last:
        route = [("final", last)]
    elif last and steps[0]["verdict"] != "accepted":
        route.append(("final", last))
    require([(s["step"], s["term"]) for s in steps] == route)
    for s in steps:
        choice = s["choice"]
        require(choice is None or type(choice) is int and 0 <= choice <= len(s["ids"]))
        require(s["proposed"] == (s["ids"][choice-1] if choice else None))
        require((s["verdict"] == "skipped") == (s["proposed"] is None))
        audit_decision(s, r["arm"])
    end = steps[-1]
    require(r["kind"] == (task.expected if task.expected in (b.MISSING,b.NOFILE,b.ABSENT) else "numeric"))
    require(r["firstRank"] == b.rank(steps[0]["ids"] if first else [], task))
    require(r["rank"] == b.rank(end["ids"], task))
    require(r["selected"] == (end["proposed"] if end["verdict"] == "accepted" else None))
    require(r["right"] == bool(r["selected"] and r["selected"] == task.key))
    require(r["wrong"] == bool(r["selected"] and r["selected"] != task.key))
    require(not r["cited"] or (r["contract"] and r["right"]))
    if r["kind"] == b.ABSENT:
        require(r["supported"] is None and not task.key)
    else:
        require(r["supported"] == (r["factual"] and r["cited"]))
    return r | dict(proposed=steps[0]["proposed"], verifiedCorrect=correct(steps[0], task.key))


def counts(rows):
    first = [r["history"][0] for r in rows]
    attempts = [s for r in rows for s in r["history"]]
    vetoes = [(r, s) for r in rows for s in r["history"] if s["fixed"] != s["verdict"]]
    result = dict(paths=len(rows), supported=sum(bool(r["supported"]) for r in rows),
                  right=sum(r["right"] for r in rows), wrong=sum(r["wrong"] for r in rows),
                  fallback=sum(len(r["history"]) == 2 for r in rows),
                  noSource=sum(r["selected"] is None for r in rows),
                  firstChecks=sum(bool(s["proposed"]) for s in first),
                  correctFirst=sum(r["verifiedCorrect"] for r in rows),
                  firstUncertain=sum(s["verdict"] == "uncertain" for s in first),
                  firstAccepted=sum(s["verdict"] == "accepted" for s in first),
                  firstWrong=sum(s["verdict"] == "accepted" and not correct(s, q.TASKS[r["key"]].key)
                                 for r, s in zip(rows, first)),
                  alternateOnly=sum(not r["initial"] and bool(r["alternate"]) for r in rows),
                  initialVisible=sum(bool(r["firstRank"]) for r in rows),
                  checks=sum(bool(s["proposed"]) for s in attempts),
                  repairs=sum(s["raw"] == "invalid" for s in attempts),
                  vetoedRight=sum(s["proposed"] == q.TASKS[r["key"]].key for r,s in vetoes),
                  vetoedWrong=sum(s["proposed"] != q.TASKS[r["key"]].key for r,s in vetoes),
                  reasons=dict(Counter(s["reason"] for _,s in vetoes)))
    require(result["right"]+result["wrong"]+result["noSource"] == len(rows))
    if any(r["kind"] == b.ABSENT for r in rows):
        require(all(r["kind"] == b.ABSENT for r in rows))
        del result["supported"]
    return result


def contrast(left, right):
    out = {f: earlier.paired(left, right, f) for f in ("supported","wrong","verifiedCorrect")}
    before = {(r["key"], r["repeat"]):r for r in left}
    events = Counter()
    for r in right:
        old = before[r["key"], r["repeat"]]
        triggered = len(old["history"]) == 1 and len(r["history"]) == 2
        events.update(dict(newFallback=triggered, fallbackSupport=triggered and bool(r["supported"]),
                           fallbackWrong=triggered and r["wrong"], lostRight=old["right"] and not r["right"],
                           gainedRight=r["right"] and not old["right"],
                           rejectedWrong=old["wrong"] and not r["wrong"],
                           newWrong=r["wrong"] and not old["wrong"]))
    return out | dict(transitions=dict(events))


def comparison(rows):
    arms = {a:[r for r in rows if r["arm"] == a and r["kind"] != b.ABSENT] for a in ARMS}
    require(all(len(group) == 60 for group in arms.values()))
    return dict(arms={a:counts(group) for a, group in arms.items()},
                passes={a:[counts([r for r in group if r["repeat"] == j]) for j in (1,2)]
                        for a, group in arms.items()},
                effects={x+"-"+y:contrast(arms[x], arms[y]) for x,y in
                         (("scope","both"),("scope","simple"),("scope","outcome"),
                          ("simple","both"),("outcome","both"))})


def diagnostics(tests):
    result = {}
    for model in b.MODELS:
        result[model] = {}
        for arm in ARMS:
            cells = {}
            for case in ("right","outcome","level"):
                rows = [r for r in tests if (r["model"],r["arm"],r["case"]) == (model,arm,case)]
                require(len(rows) == len({(r["key"],r["repeat"]) for r in rows}) == 16)
                for r in rows:
                    audit_decision(r, arm)
                expected = "accepted" if case == "right" else "mismatch"
                cells[case] = dict(paths=len(rows), correct=sum(r["verdict"] == expected for r in rows),
                                   accepted=sum(r["verdict"] == "accepted" for r in rows),
                                   decisions=dict(Counter(r["verdict"] for r in rows)))
            result[model][arm] = cells
    return result


def usage(data):
    pairs = [q.pair(j,m,k) for j in (1,2) for m,k in q.schedule(j)]
    totals = {}
    for stage in ("select","verify","fix","answer"):
        costs = [r["tokens"] for k,r in data.items() if k.startswith(stage+"-")]
        totals[stage] = dict(calls=len(costs), tokens=sum(costs))
    require(sum(x["calls"] for x in totals.values()) == len(data))
    for i, stage in enumerate(("initial","alternate"),2):
        costs = [pair[i] for pair in pairs if pair[i]]
        totals[stage] = dict(calls=len(costs), tokens=sum(costs))
    return totals


def report(raw, tests, data):
    rows = [inspect(r) for r in raw]
    require(len(rows) == len({(r["site"],r["repeat"],r["model"],r["key"],r["arm"]) for r in rows}) == 1024)
    require(len(tests) == 384)
    shared = {}
    for r in rows:
        for s in r["history"]:
            key = r["site"], r["model"], r["key"], r["repeat"], s["step"]
            values = s["term"],s["ids"],s["choice"],s["raw"],s["fixed"]
            require(shared.setdefault(key, values) == values)
    for r in tests:
        key = r["model"],r["key"],r["repeat"],r["case"]
        require(shared.setdefault(key, r["fixed"]) == r["fixed"])
    out = dict(panel=diagnostics(tests), usage=usage(data))
    for site in b.BASE:
        group = [r for r in rows if r["site"] == site]
        result = {m:comparison([r for r in group if r["model"] == m]) for m in b.MODELS}
        for kind in ("all","numeric","zero",b.MISSING,b.NOFILE,b.ABSENT):
            def include(r):
                if kind == "all":
                    return r["kind"] != b.ABSENT
                if kind == "zero":
                    return q.TASKS[r["key"]].expected == "0"
                return r["kind"] == kind
            result[kind] = {a:counts([r for r in group if r["arm"] == a and include(r)]) for a in ARMS}
        out[site] = result
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths", action="store_true", help="Include private paths and synthetic checks")
    args = parser.parse_args()
    rows, tests, data = run.collect()
    result = report(rows, tests, data)
    if args.paths:
        result.update(paths=rows, probes=tests)
    print(json.dumps(result, indent=2))

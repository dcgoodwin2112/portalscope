"""Reconcile the five sealed policies and split recovery from source refusal."""
import argparse
from collections import Counter, defaultdict
import json
from tools import cms_targeted_score as run, cms_outcome_report as old

q, b, policy, require = run.q, run.b, run.policy, run.require
ARMS = policy.ARMS
PAIRS = (("outcome","level"), ("level","full"), ("full","refined"),
         ("outcome","refined"), ("refined","targeted"), ("outcome","targeted"))


def audit_check(step, arm, question, card, counts):
    require(step["raw"] in ("accepted","mismatch","invalid","uncertain"))
    require(step["fixed"] in ("accepted","mismatch","invalid","uncertain"))
    require(step["raw"] == "invalid" or step["raw"] == step["fixed"])
    decision = policy.decide(arm, question, card, counts, step["fixed"])
    require(decision == (step["verdict"], step["reason"]))
    require(step["verdict"] != "accepted" or step["fixed"] == "accepted")


def inspect(row, cards, counts, orders, terms):
    key, arm = row["key"], row["arm"]
    task = q.TASKS[key]
    steps = row["history"]
    require(1 <= len(steps) <= 2)
    initial, broad = terms
    require((row["initial"], row["broad"]) == terms)
    start, end = steps[0], steps[-1]
    for s in steps:
        require(s["term"] is None or s["term"] in orders)
        require(s["ids"] == orders.get(s["term"], []))
        n = s["choice"]
        require(n is None or type(n) is int and 0 <= n <= len(s["ids"]))
        require(s["proposed"] == (s["ids"][n-1] if n else None))
        if n:
            audit_check(s, arm, task.question, cards[s["proposed"]], counts)
        else:
            require(s["reason"] == "none")
            require(s["raw"] == s["fixed"] == s["verdict"] == "skipped")
    alternate, cause = broad, "ineligible"
    if arm == "targeted" and initial and start["verdict"] != "accepted":
        alternate, cause = policy.retry(task.question, cards.get(start["proposed"]), initial, broad)
    require((row["alternate"],row["cause"]) == (alternate,cause))
    expected = [("first", initial)]
    if alternate and not initial:
        expected = [("final",alternate)]
    elif alternate and start["verdict"] != "accepted":
        expected.append(("final",alternate))
    require([(s["step"],s["term"]) for s in steps] == expected)
    require(row["firstRank"] == b.rank(orders.get(initial, []), task))
    require(row["rank"] == b.rank(end["ids"],task))
    selected = end["proposed"] if end["verdict"] == "accepted" else None
    require(row["selected"] == selected)
    require(row["right"] == bool(selected and selected == task.key))
    require(row["wrong"] == bool(selected and selected != task.key))
    require(row["kind"] == (task.expected if task.expected in (b.MISSING,b.NOFILE,b.ABSENT) else "numeric"))
    require(not row["cited"] or (row["contract"] and row["right"]))
    require(bool(task.key) == (row["kind"] != b.ABSENT))
    require(row["supported"] == ((row["factual"] and row["cited"]) if task.key else None))
    return row | dict(proposed=start["proposed"], verifiedCorrect=old.correct(start, task.key))


def counts(rows):
    result = Counter()
    reasons = Counter()
    for r in rows:
        steps = r["history"]
        checks = sum(bool(s["proposed"]) for s in steps)
        repairs = sum(s["raw"] == "invalid" for s in steps)
        selections = sum(bool(s["ids"]) for s in steps)
        reasons.update(s["reason"] for s in steps if s["reason"] not in ("model","none"))
        result.update(dict(paths=1, right=r["right"], wrong=r["wrong"], supported=bool(r["supported"]),
                           firstChecks=bool(r["initial"] and r["proposed"]),
                           correctFirst=bool(r["initial"] and r["verifiedCorrect"]),
                           alternateOnly=not r["initial"] and bool(r["alternate"]),
                           alternateChecks=not r["initial"] and bool(r["proposed"]),
                           alternateCorrect=not r["initial"] and r["verifiedCorrect"],
                           firstUncertain=bool(r["initial"] and steps[0]["verdict"] == "uncertain"),
                           searches=sum(bool(s["term"]) for s in steps), checks=checks, repairs=repairs,
                           actions=selections + checks + repairs + int(bool(r["selected"])),
                           fallback=len(steps) == 2, noSource=not r["selected"]))
    if any(r["kind"] == b.ABSENT for r in rows):
        require(all(r["kind"] == b.ABSENT for r in rows))
        del result["supported"]
    return dict(result, reasons=dict(reasons))


def recovery(before, after):
    reference = {(r["key"], r["repeat"]): r for r in before}
    delta = Counter()
    require(len(reference) == len(before) == len(after))
    for z in after:
        a = reference[z["key"], z["repeat"]]
        first = a["history"][0]
        require(first == z["history"][0] and a["broad"] == z["broad"])
        changed = z["cause"] in ("replace","missing")
        if not changed:
            require(a["history"] == z["history"] and a["supported"] == z["supported"])
        delta[z["cause"]] += 1
        if changed:
            require(len(z["history"]) == 2 and bool(first["proposed"]))
            require(a["alternate"] != z["alternate"])
            delta["newSupport"] += int(bool(z["supported"]) and not a["supported"])
            delta["lostSupport"] += int(bool(a["supported"]) and not z["supported"])
            delta["alreadyRejected" if first["fixed"] != "accepted" else "vetoed"] += 1
            for prefix,r in (("broad",a),("targeted",z)):
                repeated = len(r["history"]) == 2 and r["history"][-1]["proposed"] == first["proposed"]
                delta.update({prefix+"Support":bool(r["supported"]),prefix+"Right":r["right"],
                              prefix+"Wrong":r["wrong"],prefix+"Visible":bool(r["rank"]),
                              prefix+"RepeatWrong":repeated and first["proposed"] != q.TASKS[r["key"]].key})
    return dict(delta)


def comparison(rows):
    groups = {a:[r for r in rows if r["arm"] == a and r["kind"] != b.ABSENT] for a in ARMS}
    require(all(len(g)==60 for g in groups.values()))
    first = {(r["key"],r["repeat"]): r["proposed"] for r in groups["outcome"]}
    return dict(arms={a:counts(g) for a,g in groups.items()},
                passes={a:[counts([r for r in g if r["repeat"] == j]) for j in (1,2)]
                        for a,g in groups.items()},
                firstAttemptProposalFlips=sum(first[k,1] != first[k,2] for k,j in first if j == 1),
                retry=recovery(groups["refined"],groups["targeted"]),
                effects={a+"-"+z:old.contrast(groups[a],groups[z]) for a,z in PAIRS})


def diagnostic(tests, counts):
    prompts = {k:(task,options) for k,task,options in run.panel.challenges()}
    groups, shared = defaultdict(Counter), {}
    for r in tests:
        k, case, arm = r["key"],r["case"],r["arm"]
        task, options = prompts[k]
        audit_check(r, arm, task.question, options[case], counts)
        key = r["model"],r["repeat"],k,case
        require(shared.setdefault(key, (r["raw"],r["fixed"])) == (r["raw"],r["fixed"]))
        groups[r["model"],arm,case][r["verdict"]] += 1
    require(len(shared) == 128 and len(groups) == 40)
    require(all(sum(v.values()) == 16 for v in groups.values()))
    return {m:{a:{case:dict(groups[m,a,case]) for case in ("right","procedure","level","sparse")}
               for a in ARMS} for m in b.MODELS}


def report(rows, tests, data):
    entries, files, _ = q.verified()
    cards = q.base.t.old.policy.descriptions(entries,files)
    freq = policy.old.first.frequencies(cards)
    orders = {(s,j):q.get(f"{s}-{j}") for s,j in b.BLOCKS}
    pairs = {(j,m,k):q.pair(j,m,k) for j in (1,2) for m,k in q.schedule(j)}
    paths = [inspect(r,cards,freq,orders[r["site"],r["repeat"]],
                     pairs[r["repeat"],r["model"],r["key"]][:2]) for r in rows]
    require(len(paths)==len({(r["site"],r["repeat"],r["model"],r["key"],r["arm"]) for r in paths})==1280)
    require(len(tests)==len({(r["model"],r["repeat"],r["key"],r["case"],r["arm"]) for r in tests})==640)
    shared = {}
    for r in paths:
        for s in r["history"]:
            key = r["site"],r["model"],r["repeat"],r["key"],s["term"]
            value = s["choice"],s["raw"],s["fixed"]
            require(shared.setdefault(key,value) == value)
    usage = defaultdict(list)
    for record in pairs.values():
        usage["initial"].append(record[2])
        if record[3]:
            usage["alternate"].append(record[3])
    for key, receipt in data.items():
        usage[key.split("-")[0]].append(receipt["tokens"])
    result = dict(panel=diagnostic(tests,freq), usage={k:dict(calls=len(v),tokens=sum(v)) for k,v in usage.items()})
    for site in b.BASE:
        group = [r for r in paths if r["site"] == site]
        result[site] = {m:comparison([r for r in group if r["model"] == m]) for m in b.MODELS}
        for label in ("all","numeric","zero",b.NOFILE,b.MISSING,b.ABSENT):
            def include(r):
                if label == "all":
                    return r["kind"] != b.ABSENT
                if label == "zero":
                    return q.TASKS[r["key"]].expected == "0"
                return r["kind"] == label
            result[site][label] = {a:counts([r for r in group if r["arm"] == a and include(r)]) for a in ARMS}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths", action="store_true", help="Include private local evidence paths")
    args = parser.parse_args()
    rows, tests, data = run.collect()
    result = report(rows,tests,data)
    if args.paths:
        result.update(paths=rows, probes=tests)
    print(json.dumps(result,indent=2))

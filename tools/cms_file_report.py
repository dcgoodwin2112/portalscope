"""Reconcile the file-status prompts and procedure checks on sealed matched trials."""
import argparse
from collections import Counter, defaultdict
import json
from tools import cms_file_score as run, cms_outcome_report as old

q, b, policy, require = run.q, run.b, run.policy, run.require
ARMS = policy.ARMS
PAIRS = (("broad","targeted"), ("targeted","guard"), ("guard","rescue"), ("broad","rescue"))


def audit_check(step, arm, question, card, counts, present=False):
    require(step["raw"] in ("accepted","mismatch","invalid","uncertain"))
    require(step["fixed"] in ("accepted","mismatch","invalid","uncertain"))
    require(step["raw"] == "invalid" or step["raw"] == step["fixed"])
    decision = policy.decide(arm, question, card, counts, step["fixed"])
    link = policy.relation(question, card)
    require(step["relation"] == link)
    if present and arm in ("guard","rescue") and link == "family" and decision[0] == "accepted":
        decision = "uncertain", "family"
    require(decision == (step["verdict"], step["reason"]))
    require(step["verdict"] != "accepted" or step["fixed"] == "accepted")


def inspect(row, cards, counts, orders, terms, files):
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
            audit_check(s, arm, task.question, cards[s["proposed"]], counts, s["proposed"] in files)
        else:
            require(s["reason"] == "none" and s["relation"] == "none")
            require(s["raw"] == s["fixed"] == s["verdict"] == "skipped")
    alternate, cause = broad, "standard"
    if initial and start["verdict"] != "accepted":
        alternate, cause = policy.retry(arm, task.question, cards.get(start["proposed"]), initial, broad)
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
    require(row["file"] is (selected in files if selected else None))
    if selected:
        require(row["status"] in ("value",b.NOFILE,b.MISSING,"invalid"))
        if task.expected == b.NOFILE:
            require(row["factual"] == (row["right"] and row["status"] == b.NOFILE and row["emptyValue"]))
            require(row["cited"] == (row["contract"] and row["right"] and row["emptyField"] and row["emptyRows"]))
    else:
        require(row["status"] == "skipped" and not any(row[f] for f in run.sc.reader.FIELDS))
    return row | dict(proposed=start["proposed"], verifiedCorrect=old.correct(start, task.key))


def counts(rows):
    tally = Counter()
    for r in rows:
        h = r["history"]
        tally.update(dict(paths=1, right=r["right"], wrong=r["wrong"],
                          supported=bool(r["supported"]), answered=bool(r["selected"]),
                          correctStatus=r["right"] and r["file"] is False and r["status"] == b.NOFILE and r["emptyValue"],
                          falseNoFile=r["file"] is True and r["status"] == b.NOFILE,
                          fileMissing=r["file"] is False,
                          familyOnly=bool(r["selected"] and h[-1]["relation"] == "family"),
                          firstRight=bool(r["initial"] and h[0]["verdict"] == "accepted" and r["right"]),
                          firstWrong=bool(r["initial"] and h[0]["verdict"] == "accepted" and r["wrong"]),
                          firstVisible=bool(r["firstRank"]), finalVisible=bool(r["rank"]),
                          alternateOnly=bool(not r["initial"] and r["alternate"]),
                          retry=len(h) == 2, searches=sum(bool(s["term"]) for s in h),
                          actions=sum(bool(s["ids"]) + bool(s["proposed"]) + (s["raw"]=="invalid")
                                      for s in h) + bool(r["selected"])))
    if rows and all(r["kind"] == b.ABSENT for r in rows):
        del tally["supported"]
    return dict(tally)


def split(rows, kind):
    if kind == "zero":
        return [r for r in rows if q.TASKS[r["key"]].expected == "0"]
    if kind == "outside":
        return [r for r in rows if "colonoscopy" not in q.TASKS[r["key"]].question.lower()]
    return [r for r in rows if r["kind"] == kind]


def compare(before, after):
    ref = {(r["key"],r["repeat"]):r for r in before}
    moves = Counter()
    for r in after:
        a = ref[r["key"], r["repeat"]]
        require(a["proposed"] == r["proposed"])
        if a["arm"] == r["arm"]:
            require(a["history"] == r["history"] and a["selected"] == r["selected"])
        moves.update(dict(lostRight=a["right"] and not r["right"], newRight=r["right"] and not a["right"],
                          newWrong=r["wrong"] and not a["wrong"], lostWrong=a["wrong"] and not r["wrong"],
                          newFalseNoFile=r["file"] is True and r["status"] == b.NOFILE
                          and not (a["file"] is True and a["status"] == b.NOFILE)))
    return dict(transitions=dict(moves),
                **{key:old.earlier.paired(before, after, key) for key in ("supported","wrong")})


def group(rows):
    cohorts, totals, contrasts = {}, {}, {}
    for arm in ARMS:
        for prompt in policy.PROMPTS:
            label = arm + "-" + prompt
            rr = [r for r in rows if r["arm"] == arm and r["prompt"] == prompt]
            graded = [r for r in rr if r["kind"] != b.ABSENT]
            require(len(graded) == 60 and len(rr) == 64)
            cohorts[label] = graded
            totals[label] = dict(all=counts(graded), absent=counts(split(rr, b.ABSENT)),
                                 passes=[counts([r for r in graded if r["repeat"] == j]) for j in (1,2)],
                                 **{k:counts(split(graded,k)) for k in
                                    ("numeric","zero",b.NOFILE,b.MISSING,"outside")})
    def paired(a, z):
        x, y = cohorts[a], cohorts[z]
        return dict(all=compare(x,y), **{k:compare(split(x,k),split(y,k)) for k in (b.NOFILE,"outside")})
    for arm in ARMS:
        contrasts[arm] = paired(arm+"-original",arm+"-explicit")
    for a,z in PAIRS:
        contrasts[a+"-"+z] = paired(a+"-original", z+"-original")
    contrasts["combined"] = paired("broad-original", "rescue-explicit")
    return dict(totals=totals, contrasts=contrasts)


def report(rows, tests, data):
    entries, files, _ = q.verified()
    cards = q.base.t.old.policy.descriptions(entries, files)
    freq = policy.prior.old.first.frequencies(cards)
    orders = {(s,j):q.get(f"{s}-{j}") for s,j in b.BLOCKS}
    pairs = {(j,m,k):q.pair(j,m,k) for j in (1,2) for m,k in q.schedule(j)}
    paths = [inspect(r,cards,freq,orders[r["site"],r["repeat"]],
                     pairs[r["repeat"],r["model"],r["key"]][:2],files) for r in rows]
    require(len(paths)==len({(r["site"],r["repeat"],r["model"],r["key"],r["arm"],r["prompt"])
                              for r in paths})==2048)
    shared, answers = {}, {}
    for r in paths:
        ctx = r["site"],r["model"],r["repeat"],r["key"]
        for s in r["history"]:
            key = ctx,s["term"]
            value = s["choice"],s["raw"],s["fixed"]
            require(shared.setdefault(key,value) == value)
        key = ctx,r["prompt"],r["selected"]
        value = tuple(r[k] for k in (*run.sc.reader.FIELDS,"status","emptyField","emptyValue","emptyRows"))
        require(answers.setdefault(key,value) == value)
    prompts = {k:(task,options) for k,task,options in run.panel.challenges()}
    panel, present, panel_inputs = defaultdict(Counter), defaultdict(Counter), {}
    require(len(tests)==len({(r["model"],r["repeat"],r["key"],r["case"],r["arm"]) for r in tests})==768)
    for t in tests:
        task, options = prompts[t["key"]]
        audit_check(t,t["arm"],task.question,options[t["case"]],freq)
        require(t["withFile"] == ("uncertain" if t["arm"] in ("guard","rescue")
                and t["relation"]=="family" and t["verdict"]=="accepted" else t["verdict"]))
        present[t["model"],t["arm"],t["case"]][t["withFile"]] += 1
        key = t["model"],t["repeat"],t["key"],t["case"]
        value = t["raw"],t["fixed"]
        require(panel_inputs.setdefault(key,value)==value)
        panel[t["model"],t["arm"],t["case"]][t["verdict"]] += 1
    require(len(panel_inputs)==192 and all(sum(c.values())==16 for c in panel.values()))
    usage = defaultdict(list)
    for record in pairs.values():
        usage["initial"].append(record[2])
        if record[3]:
            usage["alternate"].append(record[3])
    for key, receipt in data.items():
        usage[key.split("-")[0]].append(receipt["tokens"])
    result = dict(usage={k:dict(calls=len(v),tokens=sum(v)) for k,v in usage.items()})
    result["panel"] = {m:{a:{c:dict(panel[m,a,c]) for c in prompts["0"][1]} for a in ARMS} for m in b.MODELS}
    result["withFile"] = {m:{a:{c:dict(present[m,a,c]) for c in prompts["0"][1]} for a in ARMS} for m in b.MODELS}
    for site in b.BASE:
        result[site] = {m:group([r for r in paths if r["site"] == site and r["model"] == m]) for m in b.MODELS}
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

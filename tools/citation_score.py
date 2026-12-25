"""Compare field choice and one same-file evidence retry on local DKAN and CKAN."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import random

from tools import citation_lab as lab, citation_reader as reader, transfer_flat as flat

q, b, require = lab.q, lab.b, lab.require
ROOT = lab.ROOT/"trials"
LIMIT = 768
PANELS = ("repeat", "challenge", "missing")
STAGES = ("first", *reader.RETRIES)


def schedule(j):
    require(j in (1,2))
    jobs = [(m,i) for m in b.MODELS for i in range(16)]
    random.Random(22837).shuffle(jobs)
    return jobs if j == 1 else jobs[::-1]


def grade(answer, truth):
    field, pairs = truth
    claims = answer["claims"]
    correct, rows, linked = set(), set(), set()
    header = bool(field and answer["header"] == field)
    for c in claims:
        label = c["label"]
        if label not in pairs:
            continue
        value, row = pairs[label]
        if row == c["row"]:
            rows.add(label)
        if c["number"] is not None and Decimal(c["number"]) == Decimal(value):
            correct.add(label)
            if c["row"] == row and header:
                linked.add(label)
    factual = len(correct) == len(claims) == answer["numbers"] == 2
    supported = answer["status"] == "values" and factual and len(linked) == 2
    return dict(factual=factual, supported=supported, field=header, bothRows=len(rows)==2,
                correct=len(correct), rows=len(rows), linked=len(linked), numbers=answer["numbers"],
                unknownField=not answer["membership"], invalid=answer["status"]=="invalid",
                abstained=answer["status"]=="unavailable", numeric=answer["numbers"]>0,
                unsupported=bool(answer["numbers"] and not supported))


def trial(calls, context, task, card, table, truth):
    site,j,m,i = context
    reverse = bool((i + j + b.MODELS.index(m) + int(site=="ckan")) % 2)
    retry_reverse = bool((i // 2 + j + b.MODELS.index(m)) % 2)
    arms = {}
    for mode in (reader.FIELDS[::-1] if reverse else reader.FIELDS):
        path = reader.path(calls,context,task.question,card,table,task.state,mode,retry_reverse)
        require(set(path) == (set(STAGES) if path["first"]["issues"] else {"first"}))
        for value in path.values():
            value["grade"] = grade(value["answer"],truth)
        arms[mode] = path
    return dict(site=site, repeat=j, model=m, case=i+1, enumFirst=reverse, targetedFirst=retry_reverse, arms=arms,
                panel="missing" if not truth[1] else "repeat" if i < 8 else "challenge")


def pin():
    require(ROOT.resolve() == ROOT)
    return dict(inputs=lab.verify(), limit=LIMIT, code=[b.snap.digest(Path(f).read_bytes()) for f in
                (__file__,reader.__file__,reader.old.__file__,reader.old.prior.__file__,flat.__file__,
                 flat.p.__file__,b.api.__file__)], prompts=q.digest([reader.PROMPT,reader.RETRY,reader.HINTS,flat.TOOL]))


def collect(live=False):
    tasks, entries, tables, truth = lab.cases.cases()
    frozen = pin()
    if live:
        q.old.generator.pins()
        ROOT.mkdir(mode=0o700)
        q.save(ROOT,"plan",frozen)
    require(q.get(ROOT,"plan") == frozen)
    rows = []
    with lab.base.settings(flat.p, ROOT=ROOT, CAP=LIMIT):
        calls = flat.p.Calls(live)
        for site,j in b.BLOCKS:
            for model,i in schedule(j):
                task = tasks[i]
                rows.append(trial(calls,[site,j,model,i],task,entries[task.key],tables[task.key],truth[i]))
            require(pin() == frozen)
            if live:
                q.old.generator.pins()
                print(site,j,len(rows),"starts",len(calls.data),"calls",flush=True)
    require(len(rows) == 128 and len(calls.data) == sum(len(a) for r in rows for a in r["arms"].values()))
    end = dict(plan=frozen, results=q.digest(rows), calls=q.digest(calls.data))
    if live:
        q.save(ROOT,"closed",end)
    require(q.get(ROOT,"closed") == end)
    require({p.name for p in ROOT.iterdir()} == {"plan.json","closed.json"} | {k+".json" for k in calls.data})
    return rows, calls.data


def result(row, arm):
    mode, stage = arm.split("_")
    path = row["arms"][mode]
    return path.get(stage, path["first"])["grade"]


ARMS = tuple(m+"_"+s for m in reader.FIELDS for s in STAGES)
CONTRASTS = (("free_first","enum_first"), ("free_first","enum_targeted"),
             ("free_targeted","enum_targeted")) + tuple(
    (mode+"_"+a,mode+"_"+z) for mode in reader.FIELDS
    for a,z in (("first","targeted"),("neutral","targeted"),("first","neutral")))


def summarize(rows):
    totals = {}
    for arm in ARMS:
        grades = [result(r,arm) for r in rows]
        mode, stage = arm.split("_")
        totals[arm] = {k:sum(g[k] for g in grades) for k in grades[0]}
        totals[arm]["retries"] = sum(stage != "first" and stage in r["arms"][mode] for r in rows)
    effects = {}
    for a,z in CONTRASTS:
        effects[a+"-"+z] = {k:{label:sorted(r["case"] for r in rows if result(r,z)[k] == value
                              and result(r,a)[k] != value) for label,value in (("added",True),("lost",False))}
                              for k in ("supported","factual","unsupported","numeric","abstained","field","bothRows")}
    return dict(n=len(rows), totals=totals, effects=effects)


def report(rows, calls):
    expected = {(site,j,m,i+1) for site,j in b.BLOCKS for m in b.MODELS for i in range(16)}
    require(len(rows) == 128 and {(r["site"],r["repeat"],r["model"],r["case"]) for r in rows} == expected)
    cells = []
    for site,j in b.BLOCKS:
        for m in b.MODELS:
            for panel in PANELS:
                subset = [r for r in rows if (r["site"],r["repeat"],r["model"],r["panel"]) == (site,j,m,panel)]
                require(len(subset) == (8 if panel == "repeat" else 4))
                cells.append(dict(site=site,repeat=j,model=m,panel=panel,**summarize(subset)))
    comparisons = []
    for m in b.MODELS:
        for a,z in CONTRASTS:
            def changes(panel):
                return [c["effects"][a+"-"+z] for c in cells if c["model"] == m and c["panel"] == panel]
            for panel in PANELS[:2]:
                effect = changes(panel)
                harm = any(x["supported"]["lost"] or x["factual"]["lost"] or x["unsupported"]["added"]
                           for x in effect) or any(x["numeric"]["added"] for x in changes("missing"))
                gains = all(x["supported"]["added"] for x in effect)
                comparisons.append(dict(model=m,panel=panel,control=a,test=z,harm=harm,
                                        ceiling=any(c["totals"][a]["supported"] == c["n"] for c in cells
                                                    if c["model"] == m and c["panel"] == panel),
                                        recurringSupport=bool(gains and not harm) if panel=="repeat" else None))
    index = {(r["site"],r["model"],r["case"],r["repeat"]):r for r in rows}
    variation = {a:sum(result(index[s,m,i,1],a) != result(index[s,m,i,2],a)
                       for s in b.BASE for m in b.MODELS for i in range(1,17)) for a in ARMS}
    return dict(variation=variation, starts=len(rows), calls=len(calls), tokens=sum(c["tokens"] for c in calls.values()),
                first=256, retries=len(calls)-256, cohorts=cells, comparisons=comparisons)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("score","verify","report"))
    parser.add_argument("--paths",action="store_true",help="Include private normalized citations")
    args = parser.parse_args()
    rows, calls = collect(args.step == "score")
    output = report(rows,calls)
    if args.step == "report":
        if args.paths:
            output["paths"] = rows
        print(json.dumps(output,indent=2))
    else:
        print(len(rows),"matched starts",len(calls),"calls",output["tokens"],"tokens")

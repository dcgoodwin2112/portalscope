"""Run or replay the matched reader experiment against verified local portal evidence."""
import argparse
import inspect
from decimal import Decimal
import json
from pathlib import Path
import random

from tools import column_lab as lab, column_reader as reader, citation_score as prior
from opendata_agent_check.workspace import source_choice as config

q, b, require, flat = lab.q, lab.b, lab.require, prior.flat
ROOT = lab.ROOT/"trials"
LIMIT = 1152
MODES, STAGES = reader.MODES, reader.STAGES
PANELS = ("answerable","missing")


def schedule(j):
    require(j in (1,2))
    jobs = [(m,i) for m in b.MODELS for i in range(12)]
    random.Random(49133).shuffle(jobs)
    return jobs if j==1 else jobs[::-1]


def order(ctx):
    site,j,m,i = ctx
    offset = (i + 2*b.MODELS.index(m) + int(site=="ckan"))%4
    modes = MODES[offset:]+MODES[:offset]
    return modes if j==1 else modes[::-1]


def trial(calls, ctx, fixtures):
    tasks, cards, tables, truth = fixtures
    site,j,m,i = ctx
    arms = {}
    for mode in order(ctx):
        t = i*2 + (mode in ("named","both"))
        task = tasks[t]
        reverse = bool((i//2+j+b.MODELS.index(m)+MODES.index(mode)+int(site=="ckan"))%2)
        steps = reader.path(calls,ctx,task,cards[task.key],tables[task.key],mode,reverse)
        require(set(steps)==(set(STAGES[:3]) if steps["first"]["issues"] else {"first"}))
        for step in steps.values():
            step["grade"] = prior.grade(step["answer"],truth[t])
        arms[mode] = dict(steps=steps,shortFirst=reverse)
    return dict(site=site,repeat=j,model=m,case=i+1,panel=PANELS[int(i>=8)],
                order=list(order(ctx)),arms=arms)


def pin():
    require(ROOT.resolve()==ROOT and (config.TEMPERATURE,config.SEED,b.runtime.source.TOKENS)==(0,41,2048))
    modules = [__file__, reader.__file__, prior.__file__, prior.reader.__file__, prior.reader.old.__file__,
               prior.reader.old.prior.__file__, flat.__file__, flat.p.__file__, b.__file__, b.api.__file__,
               config.__file__, b.runtime.providers.__file__, b.snap.__file__, q.__file__, inspect.getfile(q.save)]
    return dict(inputs=lab.verify(),limit=LIMIT,code=[b.snap.digest(Path(f).read_bytes()) for f in modules])


def collect(live=False):
    fixtures = lab.cases.cases()
    frozen = pin()
    if live:
        q.old.generator.pins()
        q.save(ROOT.parent,"column-attempt",frozen)
        ROOT.mkdir(mode=0o700)
        q.save(ROOT,"plan",frozen)
    require(q.get(ROOT.parent,"column-attempt")==q.get(ROOT,"plan")==frozen)
    rows = []
    with lab.base.settings(flat.p, ROOT=ROOT, CAP=LIMIT):
        calls = flat.p.Calls(live)
        for site,j in b.BLOCKS:
            for model,i in schedule(j):
                rows.append(trial(calls,[site,j,model,i],fixtures))
            require(pin()==frozen)
            if live:
                q.old.generator.pins()
                print(site,j,len(rows),"starts",len(calls.data),"calls",flush=True)
    require(len(rows)==96 and len(calls.data)==sum(len(a["steps"]) for r in rows for a in r["arms"].values()))
    require(len({a["steps"]["first"]["prompt"] for r in rows for a in r["arms"].values()})==48)
    end = dict(plan=frozen,results=q.digest(rows),calls=q.digest(calls.data))
    if live:
        q.save(ROOT,"closed",end)
    require(q.get(ROOT,"closed")==end)
    require({p.name for p in ROOT.iterdir()}=={"plan.json","closed.json"}|{k+".json" for k in calls.data})
    return rows,calls.data


def result(row, arm):
    mode, stage = arm.split("_")
    steps = row["arms"][mode]["steps"]
    step, blocked = reader.choose(steps,stage)
    first = steps["first"]
    old, new = first["answer"],step["answer"]
    def numbers(answer):
        return sorted(Decimal(c["number"]) for c in answer["claims"] if c["number"] is not None)
    return step["grade"] | dict(blocked=blocked,caseOnly=step["caseOnly"],shortForm=step["shortForm"],
        retries=stage!="first" and bool(first["issues"]),
        changedNumbers=bool(old["numbers"] and new["numbers"] and numbers(old)!=numbers(new)),
        supportToRefusal=first["grade"]["supported"] and step["grade"]["abstained"])


ARMS = tuple(m+"_"+s for m in MODES for s in STAGES)
CONTRASTS = [(a+"_first",z+"_first") for a,z in
             (("generic","named"),("typed","both"),("generic","typed"),("named","both"),("generic","both"))]
CONTRASTS += [(m+"_"+a,m+"_"+z) for m in MODES for a,z in
              (("first","neutral"),("first","safe"),("neutral","short"),("neutral","guarded"),
               ("short","safe"),("neutral","safe"))]


def report(rows, calls):
    expected = {(site,j,m,i+1) for site,j in b.BLOCKS for m in b.MODELS for i in range(12)}
    index = {(r["site"],r["repeat"],r["model"],r["case"]):r for r in rows}
    require(len(rows)==96 and set(index)==expected)
    obs = [step for r in rows for a in r["arms"].values() for step in a["steps"].values()]
    require(len(obs)==len(calls)==384+2*sum(bool(a["steps"]["first"]["issues"])
                                            for r in rows for a in r["arms"].values()))
    cells, comparisons = [],[]
    for model in b.MODELS:
        groups = {}
        for site,j in b.BLOCKS:
            for panel,n in zip(PANELS,(8,4)):
                sub = [r for r in rows if (r["site"],r["repeat"],r["model"],r["panel"])==(site,j,model,panel)]
                require(len(sub)==n)
                totals = {}
                for arm in ARMS:
                    g = {r["case"]:result(r,arm) for r in sub}
                    groups[site,j,panel,arm] = g
                    totals[arm] = {k:sum(v[k] for v in g.values()) for k in next(iter(g.values()))}
                cells.append(dict(site=site,repeat=j,model=model,panel=panel,n=n,totals=totals))
        for a,z in CONTRASTS:
            recovery = not z.endswith("_first")
            harm, gains, enough = False, True, True
            changes = []
            for site,j in b.BLOCKS:
                for panel in PANELS:
                    x,y = groups[site,j,panel,a],groups[site,j,panel,z]
                    change = {k:{op:sorted(i for i in x if x[i][k]!=y[i][k] and y[i][k]==v)
                                 for op,v in (("lost",False),("added",True))}
                              for k in ("supported","factual","unsupported","abstained","numeric")}
                    changes.append(dict(site=site,repeat=j,panel=panel,effects=change))
                    missing = panel=="missing"
                    if (change["supported"]["lost"] or change["factual"]["lost"]
                            or change["unsupported"]["added"] or change["abstained"]["lost" if missing else "added"]):
                        harm = True
                    if recovery and missing:
                        enough &= sum(v["retries"] for v in y.values())>=2
                        gains &= len(change["numeric"]["lost"])>len(change["numeric"]["added"])
                    if not recovery and not missing:
                        gains &= len(change["supported"]["added"])>len(change["supported"]["lost"])
            comparisons.append(dict(model=model,control=a,test=z,harm=harm,enough=enough,
                                    recurring=bool(gains and enough and not harm),changes=changes))
    variation = {arm:sum(result(index[s,1,m,i],arm)!=result(index[s,2,m,i],arm)
                         for s in b.BASE for m in b.MODELS for i in range(1,13)) for arm in ARMS}
    breakdown = []
    for m in b.MODELS:
        for mode in MODES:
            for panel in ("repeat","fresh","missing"):
                sample = [r for r in rows if r["model"]==m and
                          ("repeat" if r["case"]<=2 else "fresh" if r["case"]<=8 else "missing")==panel]
                for stage in STAGES:
                    arm = mode+"_"+stage
                    graded = [result(r,arm) for r in sample]
                    source = {"guarded":"neutral","safe":"short"}.get(stage,stage)
                    costs = [r["arms"][mode]["steps"][source]["tokens"] for r in sample
                             if source in r["arms"][mode]["steps"]]
                    by_order = {}
                    for label,indices in (("position",[r["order"].index(mode) for r in sample]),
                                          ("shortFirst",[int(r["arms"][mode]["shortFirst"]) for r in sample])):
                        by_order[label] = [[k,len(g),sum(v["supported"] for v in g),sum(v["unsupported"] for v in g)]
                                           for k in sorted(set(indices))
                                           for g in [[v for v,i in zip(graded,indices,strict=True) if k==i]]]
                    breakdown.append(dict(model=m,panel=panel,arm=arm,n=len(sample),order=by_order,
                                          calls=len(costs),tokens=sum(costs),
                                          totals={k:sum(v[k] for v in graded) for k in graded[0]}))
    return dict(breakdown=breakdown,starts=len(rows),first=384,calls=len(calls),tokens=sum(c["tokens"] for c in calls.values()),
                distinctRequests=len({v["prompt"] for v in obs}),distinctReplies=len({q.digest(v["answer"]) for v in obs}),
                variation=variation,cohorts=cells,comparisons=comparisons)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("step",choices=("score","verify","report"))
    p.add_argument("--paths",action="store_true",help="Include private normalized paths in report")
    args = p.parse_args()
    rows,calls = collect(args.step=="score")
    data = report(rows,calls)
    if args.step=="report":
        if args.paths:
            data["paths"] = rows
        print(json.dumps(data,indent=2))
    else:
        print(data["starts"],"matched starts",data["calls"],"calls",data["tokens"],"tokens")

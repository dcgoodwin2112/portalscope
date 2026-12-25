"""Collect and replay a matched local experiment without feeding grades to the models."""
import argparse
import inspect
import json
from pathlib import Path
import random

from tools import row_lab as lab, row_policy as policy, column_score as previous

b,q,require,reader = lab.b,lab.q,lab.require,policy.reader
ROOT = lab.ROOT/"trials"
LIMIT = 640
DECISIONS = policy.DECISIONS
BLOCK = ("citation",*DECISIONS)
ARMS = ("first","neutral","guard","format","verified") + tuple(
    d+suffix for d in DECISIONS for suffix in ("","_verified"))
PAIRS = (("neutral","verified"),("guard","verified"),("format","verified"),("first","neutral"),
         ("neutral","plain"),("plain","schema"),("schema","marked"),
         ("verified","schema_verified"),("verified","marked_verified"))


def schedule(j):
    require(j in (1,2))
    jobs = [(m,i) for m in b.MODELS for i in range(16)]
    random.Random(49661).shuffle(jobs)
    return jobs if j==1 else jobs[::-1]


def order(ctx):
    site,j,m,i = ctx
    start = (i + int(site=="ckan") + 2*b.MODELS.index(m))%4
    arms = BLOCK[start:]+BLOCK[:start]
    return arms if j==1 else arms[::-1]


def trial(calls,ctx,fixtures):
    tasks,cards,tables,keys = fixtures
    site,j,m,i = ctx
    t = tasks[i]
    card,table = cards[t.key],tables[t.key]
    steps,decisions = {},{}
    for mode in order(ctx):
        if mode=="citation":
            args = (calls,ctx,t.question,card,table,t.state,"both")
            first = steps["first"] = reader.read(*args,"first")
            if first["issues"]:
                steps["neutral"] = reader.read(*args,"neutral",first)
        else:
            decisions[mode] = policy.decide(calls,ctx,t.question,card,table,mode)
    for step in steps.values():
        step["check"] = policy.check(t.question,b.rows_for(table,t.state),step["answer"])
        step["grade"] = previous.prior.grade(step["answer"],keys[i])
    return dict(site=site,repeat=j,model=m,case=i+1,panel="answerable" if keys[i][1] else "missing",
                order=list(order(ctx)),decisions=decisions,steps=steps)


def outcome(r,arm):
    """Keep unobserved routing effects, host holds and explicit refusals distinct."""
    require(arm in ARMS)
    mode = arm.split("_")[0]
    decision = r["decisions"].get(mode)
    stop = decision is not None and decision["status"]!="answerable"
    steps = r["steps"]
    step,blocked = reader.choose(steps,{"guard":"guarded","first":"first"}.get(arm,"neutral"))
    g = step["grade"]
    held = not stop and arm.endswith("verified") and step["check"] not in ("verified","refusal")
    if arm=="format":
        held = step["check"]=="format"
    passed = not stop and not held
    refusal = decision["status"]=="unavailable" if stop else g["abstained"]
    retry = not stop and arm!="first" and "neutral" in steps
    cost = (decision["tokens"] if decision else 0) + (0 if stop else steps["first"]["tokens"])
    if retry:
        cost += steps["neutral"]["tokens"]
    return dict(supported=passed and g["supported"],factual=passed and g["factual"],
                numeric=passed and g["numeric"],unsupported=passed and g["unsupported"],
                refused=refusal,invalid=decision["status"]=="invalid" if stop else passed and g["invalid"],
                held=held,formatHold=held and step["check"]=="format",rowHold=held and step["check"]!="format",
                falseHold=held and g["supported"],heldFactual=held and g["factual"],
                heldNumeric=held and g["numeric"],guarded=blocked,retry=retry,
                decidedMissing=bool(decision and decision["status"]=="unavailable"),
                decidedAnswer=bool(decision and decision["status"]=="answerable"),
                badDecision=bool(decision and decision["status"]=="invalid"),
                calls=int(bool(decision))+int(not stop)+int(retry),tokens=cost)


def pin():
    c = previous.config
    require(ROOT.resolve()==ROOT and (c.TEMPERATURE,c.SEED,b.runtime.source.TOKENS)==(0,41,2048))
    modules = (policy,lab,lab.old,lab.cases,lab.cases.prior,lab.cases.dental,reader,reader.prior,reader.prior.old,
               reader.prior.old.prior,previous,previous.prior,previous.flat,previous.flat.p,
               b,b.snap,b.api,b.runtime,b.runtime.providers,c,q)
    files = [__file__,inspect.getfile(q.save)]+[m.__file__ for m in modules]
    return dict(lab=lab.verify(),code=[b.snap.digest(Path(f).read_bytes()) for f in files],limit=LIMIT)


def collect(live=False):
    fx = lab.cases.cases()
    frozen = pin()
    if live:
        q.old.generator.pins()
        q.save(ROOT.parent,"row-attempt",frozen)
        ROOT.mkdir(mode=0o700)
        q.save(ROOT,"plan",frozen)
    require(q.get(ROOT.parent,"row-attempt")==q.get(ROOT,"plan")==frozen)
    rows = []
    store = previous.flat.p
    with lab.base.settings(store,ROOT=ROOT,CAP=LIMIT):
        calls = store.Calls(live)
        for site,j in b.BLOCKS:
            for model,i in schedule(j):
                rows.append(trial(calls,[site,j,model,i],fx))
            require(pin()==frozen)
            if live:
                q.old.generator.pins()
                print(site,j,len(rows),"starts",len(calls.data),"calls",flush=True)
    end = dict(plan=frozen,results=q.digest(rows),calls=q.digest(calls.data))
    require(len(calls.data)==512+sum("neutral" in r["steps"] for r in rows))
    require(len({r["steps"]["first"]["prompt"] for r in rows})==16)
    require(len({v["request"] for r in rows for v in r["decisions"].values()})==96)
    if live:
        q.save(ROOT,"closed",end)
    require(q.get(ROOT,"closed")==end)
    require({p.name for p in ROOT.iterdir()}=={"plan.json","closed.json"}|{k+".json" for k in calls.data})
    return rows,calls.data


def summarize(rows):
    return {arm:{k:sum(g[k] for g in grades) for k in grades[0]}
            for arm in ARMS for grades in [[outcome(r,arm) for r in rows]]}


def compare(rows,a,z):
    verification = z=="verified"
    decision = a in DECISIONS and z in DECISIONS
    harm,recurs = False,True
    opportunity, judgments, switchable = True,True,True
    changes = []
    for site,j in b.BLOCKS:
        for panel in ("answerable","missing"):
            subset = [r for r in rows if (r["site"],r["repeat"],r["panel"])==(site,j,panel)]
            require(len(subset)==8)
            x,y = [{r["case"]:outcome(r,arm) for r in subset} for arm in (a,z)]
            effect = {k:{op:sorted(i for i in x if x[i][k]!=y[i][k] and y[i][k]==v)
                         for op,v in (("lost",False),("added",True))}
                      for k in ("supported","factual","unsupported","refused","invalid",
                                "badDecision","decidedMissing","held")}
            gains = effect["decidedMissing"]["added"]
            switched = [i for i in gains if x[i]["decidedAnswer"]]
            repaired = [i for i in gains if x[i]["badDecision"]]
            changes.append(dict(site=site,repeat=j,panel=panel,effects=effect,
                                answerToRefusal=switched,invalidToRefusal=repaired))
            if (effect["supported"]["lost"] or effect["unsupported"]["added"] or
                    effect["refused"]["added" if panel=="answerable" else "lost"] or
                    effect["badDecision"]["added"] or
                    panel=="answerable" and effect["decidedMissing"]["added"]):
                harm = True
            if verification and any(g["unsupported"] or g["falseHold"] for g in y.values()):
                harm = True
            if panel=="missing":
                if verification:
                    opportunity &= any(g["unsupported"] for g in x.values())
                    recurs &= bool(effect["unsupported"]["lost"])
                elif decision:
                    opportunity &= any(not g["decidedMissing"] for g in x.values())
                    switchable &= any(g["decidedAnswer"] for g in x.values())
                    judgments &= bool(switched)
                    recurs &= len(effect["decidedMissing"]["added"])>len(effect["decidedMissing"]["lost"])
                    harm |= bool(effect["decidedMissing"]["lost"])
    primary = (a,z) in (("neutral","verified"),("plain","schema"),("schema","marked"))
    return dict(control=a,test=z,harm=harm,opportunity=opportunity if primary else None,
                passed=bool(recurs and not harm) if primary and opportunity else None,
                judgmentPassed=bool(judgments and not harm) if decision and switchable else None,
                changes=changes)


def report(rows,calls):
    index = {(r["site"],r["repeat"],r["model"],r["case"]):r for r in rows}
    expected = {(site,j,m,n) for site,j in b.BLOCKS for m in b.MODELS for n in range(1,17)}
    require(len(rows)==128 and set(index)==expected)
    require(all(set(r["decisions"])==set(DECISIONS) and
                set(r["steps"])==({"first","neutral"} if r["steps"]["first"]["issues"] else {"first"})
                for r in rows))
    observations = [v for r in rows for group in ("steps","decisions") for v in r[group].values()]
    tokens = sum(v["tokens"] for v in observations)
    require(len(observations)==len(calls)<=LIMIT and tokens==sum(v["tokens"] for v in calls.values()))
    cohorts,comparisons = [],[]
    for model in b.MODELS:
        current = [r for r in rows if r["model"]==model]
        for site,j in b.BLOCKS:
            for panel in ("answerable","missing"):
                sub = [r for r in current if (r["site"],r["repeat"],r["panel"])==(site,j,panel)]
                cohorts.append(dict(model=model,site=site,repeat=j,panel=panel,n=len(sub),totals=summarize(sub)))
        comparisons.extend(dict(model=model,**compare(current,a,z)) for a,z in PAIRS)
    def grade(r,arm):
        return {k:v for k,v in outcome(r,arm).items() if k!="tokens"}
    variation = {a:sum(grade(index[site,1,m,i],a)!=grade(index[site,2,m,i],a)
                       for site in b.BASE for m in b.MODELS for i in range(1,17)) for a in ARMS}
    reasons = {}
    for r in rows:
        for stage,step in r["steps"].items():
            key = (r["model"],r["panel"],stage,step["check"])
            reasons[key] = reasons.get(key,0)+1
    checks = [dict(model=m,panel=p,stage=a,reason=k,n=count) for (m,p,a,k),count in reasons.items()]
    return dict(checks=checks,starts=len(rows),calls=len(calls),tokens=tokens,retries=len(calls)-512,
                cohorts=cohorts,comparisons=comparisons,variation=variation)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("step",choices=("score","verify","report"))
    p.add_argument("--paths",action="store_true",help="Include private normalized citations and decisions")
    args = p.parse_args()
    rows,calls = collect(args.step=="score")
    data = report(rows,calls)
    if args.step=="report":
        if args.paths:
            data["paths"] = rows
        print(json.dumps(data,indent=2))
    else:
        print(len(rows),"starts",len(calls),"calls",data["tokens"],"tokens")

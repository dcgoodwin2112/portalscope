"""Compare locked-value citation recovery with previously observed and fresh evidence."""
import argparse
import json
from pathlib import Path
import random

from tools import reference_lab as lab, reference_reader as reader, reference_stress as stress

archive = stress.archive
b,q,require = lab.b,lab.q,lab.require
ROOT = lab.ROOT/"trials"
LIMIT = 768
PANELS = ("prior","fresh")
ARMS = ("baseline",*reader.MODES)


def schedule(j):
    require(j in (1,2))
    jobs=[(m,i) for m in b.MODELS for i in range(16)]
    random.Random(58017).shuffle(jobs)
    return jobs if j==1 else jobs[::-1]


def trial(calls,ctx,fx,saved):
    panel,site,j,model,i=ctx
    tasks,cards,tables,keys=fx
    t=tasks[i]
    card,table=cards[t.key],tables[t.key]
    rows=b.rows_for(table,"")
    legacy=panel=="prior"
    require(panel in PANELS and not t.state)
    if legacy:
        steps=saved[site,j,model,i]["steps"]
    else:
        args=(calls,ctx[1:],t.question,card,table,"","both")
        with lab.base.settings(reader.reader.prior,PROMPT=reader.reader.prior.PROMPT+reader.ADDITIONAL):
            first=reader.reader.read(*args,"first")
            steps={"first":first}
            if first["issues"]:
                steps["neutral"]=reader.reader.read(*args,"neutral",first)
    proposal=steps.get("neutral",steps["first"])["answer"]
    reason=reader.check.check(t.question,rows,proposal,legacy=legacy)
    eligible=reader.eligible(t.question,proposal,reason)
    reverse=bool((i+j+b.MODELS.index(model)+int(site=="ckan"))%2)
    attempts={}
    if eligible:
        for mode in reader.MODES[::-1] if reverse else reader.MODES:
            attempt=reader.locate(calls,ctx,t.question,card,table,proposal,mode)
            answer=reader.attach(proposal,attempt["pick"],rows,table[1])
            verdict=(reader.check.check(t.question,rows,answer,legacy=legacy)
                     if answer else attempt["pick"]["status"])
            attempts[mode]=dict(**attempt,answer=answer,check=verdict)
    # Independent keys are used only after both reference decisions.
    def grade(answer):
        return archive.previous.prior.grade(answer,keys[i])
    for attempt in attempts.values():
        attempt["grade"]=grade(attempt["answer"]) if attempt["answer"] else None
    return dict(panel=panel,site=site,repeat=j,model=model,case=i+1,complete=bool(keys[i][1]),
                schemaFirst=reverse,eligible=eligible,check=reason,grade=grade(proposal),
                steps=steps,attempts=attempts)


def pin():
    modules=(reader,reader.check,lab,lab.cases,stress,stress.challenge)
    return dict(archive=archive.pin(),priorClosure=q.get(archive.ROOT,"closed"),
                files=lab.verify(),limit=LIMIT,
                code=[b.snap.digest(Path(f).read_bytes()) for f in [__file__]+[m.__file__ for m in modules]])


def collect(live=False):
    prior,_=archive.collect()
    audit=stress.audit(prior)
    stress.validate(audit)
    saved={(r["site"],r["repeat"],r["model"],r["case"]-1):r for r in prior}
    fixtures=dict(prior=archive.lab.cases.cases(),fresh=lab.cases.cases())
    prior_tasks=fixtures["prior"][0]
    held=0
    for r in prior:
        step=r["steps"].get("neutral",r["steps"]["first"])
        if (r["model"]=="gemma" and step["grade"]["factual"] and
                reader.eligible(prior_tasks[r["case"]-1].question,step["answer"],step["check"])):
            held+=1
    require(held==13)
    frozen=pin()
    if live:
        q.old.generator.pins()
        q.save(ROOT.parent,"reference-attempt",frozen)
        ROOT.mkdir(mode=0o700)
        q.save(ROOT,"plan",frozen)
    require(q.get(ROOT.parent,"reference-attempt")==q.get(ROOT,"plan")==frozen)
    rows=[]
    store=archive.previous.flat.p
    with lab.base.settings(store,ROOT=ROOT,CAP=LIMIT):
        calls=store.Calls(live)
        for site,j in b.BLOCKS:
            for panel in PANELS if j==1 else PANELS[::-1]:
                for model,i in schedule(j):
                    rows.append(trial(calls,[panel,site,j,model,i],fixtures[panel],saved))
                if live:
                    print(site,j,panel,len(rows),"starts",len(calls.data),"new calls",flush=True)
            require(pin()==frozen)
            if live:
                q.old.generator.pins()
    require(sum(r["panel"]=="prior" and r["model"]=="gemma" and r["eligible"] and
                r["grade"]["factual"] for r in rows)==13)
    output=report(rows,calls.data)
    end=dict(plan=frozen,results=q.digest(rows),calls=q.digest(calls.data),report=q.digest(output),audit=q.digest(audit))
    if live:
        q.save(ROOT,"closed",end)
    require(q.get(ROOT,"closed")==end)
    require({p.name for p in ROOT.iterdir()}=={"plan.json","closed.json"}|{k+".json" for k in calls.data})
    return rows,output|dict(stress=audit)


def outcome(r,arm):
    require(arm in ARMS)
    attempt=r["attempts"].get(arm)
    base=r["check"]=="verified"
    current=attempt or r
    g=current["grade"]
    released=current["check"]=="verified"
    success=bool(released and g and g["supported"])
    selected=bool(attempt and attempt["answer"])
    return dict(supported=success,recovered=success and not base,
                falselyReleased=released and not success,
                falseHold=bool(g and g["supported"] and not released),
                held=not released and current["check"]!="refusal",
                originalFactual=r["grade"]["factual"],originalNumeric=r["grade"]["numeric"],
                attempted=bool(attempt),selected=selected,wrongSelection=selected and not g["supported"],
                invalid=bool(attempt and current["check"]=="invalid"),
                unresolved=bool(attempt and current["check"]=="unresolved"),
                referenceTokens=attempt["tokens"] if attempt else 0,
                calls=len(r["steps"])+int(bool(attempt)),
                tokens=sum(v["tokens"] for v in r["steps"].values())+(attempt["tokens"] if attempt else 0))


def comparison(rows,a,z):
    harm=False
    opportunity=True
    recurring=True
    changes=[]
    for site,j in b.BLOCKS:
        subset=[r for r in rows if r["site"]==site and r["repeat"]==j]
        require(len(subset)==16)
        lost,added,afterInvalid,afterWrong,afterUnresolved=[],[],[],[],[]
        chances=0
        for r in subset:
            x,y=outcome(r,a),outcome(r,z)
            if x["supported"] and not y["supported"]:
                lost.append(r["case"])
            if y["supported"] and not x["supported"]:
                added.append(r["case"])
                if x["invalid"]:
                    afterInvalid.append(r["case"])
                if x["wrongSelection"]:
                    afterWrong.append(r["case"])
                if x["unresolved"]:
                    afterUnresolved.append(r["case"])
            if r["eligible"] and r["grade"]["factual"] and not x["supported"]:
                chances+=1
            if y["falselyReleased"] or y["falseHold"]:
                harm=True
        harm |= bool(lost)
        opportunity &= chances>0
        recurring &= len(added)>len(lost)
        changes.append(dict(site=site,repeat=j,afterInvalid=sorted(afterInvalid),afterWrong=sorted(afterWrong),
                            afterUnresolved=sorted(afterUnresolved),added=sorted(added),lost=sorted(lost),chances=chances))
    return dict(control=a,test=z,harm=harm,opportunity=opportunity,changes=changes,
                passed=bool(recurring and not harm) if opportunity else None)


def report(rows,calls):
    index={(r["panel"],r["site"],r["repeat"],r["model"],r["case"]):r for r in rows}
    require(len(rows)==256 and set(index)=={(p,s,j,m,n) for p in PANELS for s,j in b.BLOCKS
                                          for m in b.MODELS for n in range(1,17)})
    for r in rows:
        require(set(r["attempts"])==(set(reader.MODES) if r["eligible"] else set()))
        require(r["complete"]==(r["case"]<=8))
        require(set(r["steps"])==({"first","neutral"} if r["steps"]["first"]["issues"] else {"first"}))
    new=[v for r in rows for v in r["attempts"].values()]
    fresh=[v for r in rows if r["panel"]=="fresh" for v in r["steps"].values()]
    tokens=sum(v["tokens"] for v in calls.values())
    require(len(new)+len(fresh)==len(calls)<=LIMIT and tokens==sum(v["tokens"] for v in new+fresh))
    cells,comparisons,variation=[],[],[]
    for p in PANELS:
        for m in b.MODELS:
            pool=[r for r in rows if r["panel"]==p and r["model"]==m]
            for a,z in (("baseline","plain"),("baseline","schema"),("plain","schema")):
                comparisons.append(dict(panel=p,model=m,**comparison(pool,a,z)))
            for arm in ARMS:
                changes=sum(outcome(index[p,site,1,m,n],arm)["supported"]!=
                            outcome(index[p,site,2,m,n],arm)["supported"] for site in b.BASE for n in range(1,17))
                variation.append(dict(panel=p,model=m,arm=arm,changedSupport=changes))
            for site,j in b.BLOCKS:
                for complete in (True,False):
                    group=[r for r in pool if r["site"]==site and r["repeat"]==j and r["complete"]==complete]
                    require(len(group)==8)
                    totals={}
                    for arm in ARMS:
                        metrics=[outcome(r,arm) for r in group]
                        totals[arm]={k:sum(v[k] for v in metrics) for k in metrics[0]}
                    cells.append(dict(panel=p,model=m,site=site,repeat=j,complete=complete,n=8,totals=totals))
    return dict(starts=len(rows),calls=len(calls),tokens=tokens,freshCitations=len(fresh),referenceCalls=len(new),
                cohorts=cells,comparisons=comparisons,variation=variation)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("step",choices=("score","verify","report"))
    p.add_argument("--paths",action="store_true",help="Include private normalized proposals and selections")
    args=p.parse_args()
    rows,data=collect(args.step=="score")
    if args.step=="report":
        if args.paths:
            data["paths"]=rows
        print(json.dumps(data,indent=2))
    else:
        print(data["starts"],"matched starts",data["calls"],"new calls",data["tokens"],"new tokens")

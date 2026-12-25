"""A frozen challenge set, independent reviewer cases and local replay checks."""
from copy import deepcopy
import json
from tools import reference_challenges as challenge, reference_check as check, row_score as archive

old, b, require = check.prior, archive.b, archive.require
# Withheld until checker 05c4225 was committed. Edits are inert data.
WITHHELD = (
    ("baseline-unchanged",True,[]),
    ("unrelated-overall-row-edited",True,[[3,"Observed rate","9.9"],[3,"Benchmark","1.0"]]),
    ("decimal-equivalent-trailing-zeros",True,[[1,"Observed rate","4.20"],[2,"Observed rate","0.0"]]),
    ("benchmark-changed-observed-intact",True,[[1,"Benchmark","0"],[2,"Benchmark","4.2"]]),
    ("east-unit-count",False,[[1,"Unit","Count"]]),
    ("west-scope-state",False,[[2,"Scope","State"]]),
    ("east-value-drifted",False,[[1,"Observed rate","4.3"]]),
    ("west-value-percent-suffix",False,[[2,"Observed rate","0%"]]),
    ("east-value-exponent-notation",False,[[1,"Observed rate","4.2e0"]]),
    ("identical-duplicate-east-row",False,[[3,"Region","East"],[3,"Observed rate","4.2"],[3,"Benchmark","8.1"]]),
    ("regions-swapped-positions",False,[[1,"Region","West"],[2,"Region","East"]]),
    ("west-start-date-iso-format",False,[[2,"Start Date","2025-01-01"]]),
)


def blind():
    for name,accept,edits in WITHHELD:
        rows=deepcopy(challenge.ROWS)
        for i,k,v in edits:
            require(i in (1,2,3) and k in rows[i-1] and k!="row")
            rows[i-1][k]=v
        yield name,accept,challenge.QUESTION,rows,challenge.ANSWER


def suite(proposals):
    results=[]
    for name,expected,question,rows,args in proposals:
        cols=[h for h in rows[0] if h!="row"]
        answer=old.reader.prior.normalize(args,rows,cols)
        old.reader.prior.validate(answer,rows,cols)
        results.append(dict(name=name,expected=expected,original=old.check(question,rows,answer),
                            revised=check.check(question,rows,answer)))
    summary={}
    for mode in ("original","revised"):
        summary[mode]=dict(falseAccepts=[x["name"] for x in results if not x["expected"] and x[mode]=="verified"],
                           falseHolds=[x["name"] for x in results if x["expected"] and x[mode]!="verified"])
    return dict(n=len(results),valid=sum(r["expected"] for r in results),summary=summary,cases=results)


def audit(paths):
    tasks,_,tables,_=archive.lab.cases.cases()
    n=accepted=0
    for r in paths:
        t=tasks[r["case"]-1]
        rows=b.rows_for(tables[t.key],"")
        for step in r["steps"].values():
            passed=check.check(t.question,rows,step["answer"],legacy=True)=="verified"
            require(passed==step["grade"]["supported"]==(step["check"]=="verified"))
            n+=1
            accepted+=passed
    _,cached,_=archive.q.old.generator.verified()
    require(len(cached)==6)
    return dict(declared=suite(challenge.examples()),withheld=suite(blind()),
                archive=dict(starts=len(paths),proposals=n,supported=accepted),
                cached=dict(tables=len(cached),rows=sum(len(t[2]) for t in cached.values()),
                            eligible=sum(check.layout(t[1]) for t in cached.values())))


def validate(report):
    require(report["archive"]["starts"]==128)
    for k in ("declared","withheld"):
        require(not any(report[k]["summary"]["revised"].values()))


if __name__=="__main__":
    result=audit(archive.collect()[0])
    print(json.dumps(result,indent=2))
    validate(result)

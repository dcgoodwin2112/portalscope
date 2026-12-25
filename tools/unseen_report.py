"""Keep fresh and repeated questions, absent targets and assigned controls separate."""
import argparse
from collections import Counter
import json
from tools import unseen_score as run, coverage_report as prior

require = run.require
PANELS = run.PANELS


def counts(rows, arm):
    base = prior.metrics(rows,arm)
    extra = Counter()
    for r in rows:
        y = r["results"][arm]
        steps = y["steps"]
        first = r["results"]["original"]["steps"]
        initial = bool(first and first[0]["slot"]==0 and first[0]["verdict"]=="accepted")
        require(len(steps)<=2 and not any(x["verdict"]=="accepted" for x in steps[:-1]))
        require(not steps or steps[-1]["verdict"]!="accepted" or y["selected"]==steps[-1]["proposed"])
        require(all(x["fixed"]==x["raw"] or x["raw"]=="invalid" for x in steps))
        extra.update(dict(wrongField=bool(y["right"] and not y["details"]["fieldMatch"]),
                          wrongValue=bool(y["right"] and not y["details"]["factual"]),
                          originalFirstAccepted=initial, lostFirst=initial and r["results"]["original"]["right"]
                          and not y["right"], attempts=len(steps), fallback=any(x["slot"] for x in steps),
                          changedFallback=any(x["changed"] for x in steps),
                          fallbackVisible=any(x["slot"] and x["targetRank"]>0 for x in steps),
                          recoveredByFallback=bool(y["supported"] and steps[-1]["slot"]),
                          unknown=any(x.get("evidence",{}).get("unknown") for x in steps)))
    return base | dict(extra)


def assigned(rows, match):
    cases = [c for r in rows for c in r["controls"] if c["match"]==match]
    require(len(cases)==16)
    data = dict(n=len(cases),invalid=sum(t["fixed"]=="invalid" for t in cases))
    for rule in ("none","semantic","explicit"):
        before = [c["fixed"]=="accepted" for c in cases]
        after = [c["checks"][rule]["verdict"]=="accepted" for c in cases]
        require(all(not y or x for x,y in zip(before,after)))
        data[rule] = dict(admitted=sum(after), lost=sum(before)-sum(after))
    return data


def fallback(rows):
    out = {}
    for method in run.METHODS:
        tests = [r["misses"][method] for r in rows]
        for t in tests:
            require(len(t["steps"])<=1 and all(s["slot"]==1 for s in t["steps"]))
        out[method] = dict(starts=len(tests), available=sum(bool(t["steps"]) for t in tests),
                           changed=sum(any(z["changed"] for z in t["steps"]) for t in tests),
                           visible=sum(any(z["targetRank"]>0 for z in t["steps"]) for t in tests),
                           right=sum(t["right"] for t in tests),wrong=sum(t["wrong"] for t in tests),
                           supported=sum(t["supported"] for t in tests))
    return out


def group(rows):
    positive = [r for r in rows if not r["absent"]]
    absent = [r for r in rows if r["absent"]]
    require(len(positive)==16 and len(absent)==12)
    for r in rows:
        require(len(r["controls"])==(0 if r["absent"] else 2))
        if not r["absent"]:
            require({c["match"] for c in r["controls"]}=={True,False})
            require(set(r["misses"])==set(run.METHODS))
        else:
            require(not r["misses"])
        for left,right in (("original","subject"),("semantic","combined"),
                           ("original","previous"),("semantic","priorBoth")):
            x,y = (r["results"][a] for a in (left,right))
            if not any(t["changed"] for t in y["steps"]):
                require(x==y)
            if r["terms"][0]:
                require(x["steps"][0]==y["steps"][0])
    contrasts = [("original",a) for a in run.ARMS if a!="original"]
    contrasts.extend([("semantic","combined"),("subject","combined"),("previous","subject"),
                      ("priorBoth","combined"),("combined","explicit")])
    return dict(fallback=fallback(positive),arms={a:counts(positive,a) for a in run.ARMS},
                absent={a:counts(absent,a) for a in run.ARMS},
                passes=[{a:counts([r for r in positive if r["repeat"]==j],a) for a in run.ARMS}
                        for j in (1,2)],
                effects={x+"-"+y:prior.compare(positive,x,y) for x,y in contrasts},
                absentEffects={x+"-"+y:prior.compare(absent,x,y)["wrong"] for x,y in contrasts},
                compatible=assigned(positive,True),competing=assigned(positive,False))


def report(rows,calls,tokens):
    require(len(rows)==224 and {(r["site"],r["repeat"],r["model"],r["key"]) for r in rows}
            == {(s,j,m,i) for s,j in run.b.BLOCKS for m,i in run.q.schedule(j)})
    require(all(r["panel"]==PANELS[r["key"]//14] and r["absent"]==(r["key"]%14>=8) for r in rows))
    usage = dict(query=dict(calls=224,tokens=tokens))
    for stage in sorted({name.split("-")[0] for name in calls}):
        costs = [v["tokens"] for k,v in calls.items() if k.startswith(stage+"-")]
        usage[stage] = dict(calls=len(costs),tokens=sum(costs))
    data = dict(usage=usage)
    for panel in PANELS:
        data[panel] = {s:{m:group([r for r in rows if (r["panel"],r["site"],r["model"])==(panel,s,m)])
                          for m in run.b.MODELS} for s in run.b.BASE}
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths",action="store_true",help="Include private model and query diagnostics")
    args = parser.parse_args()
    rows, calls, tokens = run.collect()
    data = report(rows,calls,tokens)
    if args.paths:
        data["paths"] = rows
    print(json.dumps(data, indent=2))

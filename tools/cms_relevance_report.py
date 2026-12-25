"""Summarize verified source selections on local portal results without model or portal access."""
import json
from tools import cms_relevance_score as score

s,b,require = score.s,score.b,score.require


def totals(rows):
    numeric = [r for r in rows if r["kind"]=="numeric"]
    return dict(paths=len(rows),first=sum(bool(r["firstRank"]) for r in rows),
                visible=sum(bool(r["rank"]) for r in rows),
                right=sum(r["right"] for r in rows),wrong=sum(r["wrong"] for r in rows),
                declined=sum(r["declined"] for r in rows),invalid=sum(r["invalid"] for r in rows),
                noQuery=sum(not r["query"] for r in rows),
                blocked=sum(r["blocked"] for r in rows),
                invalidCheck=sum(r["verdict"]=="invalid" for r in rows),
                blockedRight=sum(r["blocked"] and r["proposed"]==s.TASKS[r["key"]].key for r in rows),
                blockedWrong=sum(r["blocked"] and r["proposed"]!=s.TASKS[r["key"]].key for r in rows),
                numeric=len(numeric),accurate=sum(r["factual"] for r in numeric),
                supported=sum(r["supported"] for r in rows) if all(r["kind"]!=b.ABSENT for r in rows) else None)


def compare(group,before,after,field):
    pairs = {(r["key"],r["repeat"],r["arm"]):r for r in group}
    require(len(group)==len(pairs) and len({(r["site"],r["model"]) for r in group})==1)
    keys = [k for k,t in s.TASKS.items() if t.key]
    def good(k,j,a):
        value = pairs[k,j,a][field]
        require(type(value) is bool)
        return not value if field=="wrong" else value
    flips = [sum(good(k,1,a)!=good(k,2,a) for k in keys) for a in (before,after)]
    def gains(x,y):
        return [{k for k in keys if not good(k,j,x) and good(k,j,y)} for j in (1,2)]
    wins,losses = gains(before,after),gains(after,before)
    result = "inconclusive"
    for up,down,label in ((wins,losses,"gain"),(losses,wins,"harm")):
        if not any(down) and len(up[0]&up[1])>=2 and min(map(len,up))>max(flips):
            result = label
    return dict(verdict=result,flips=flips,gains=list(map(sorted,wins)),losses=list(map(sorted,losses)))


def report():
    rows,scores = score.collect()
    require(len({(r["site"],r["model"],r["key"],r["repeat"],r["arm"]) for r in rows})==480)
    costs = {}
    for stage in ("selection","verification","answer"):
        values = [d["costs"][stage] for d in scores.values() if stage in d["costs"]]
        costs[stage] = dict(calls=len(values),tokens=sum(values))
    for stem in ("q","retry"):
        names = {f"{stem}-{r['repeat']}-{r['model']}-{r['key']}-{r['arm']}" for r in rows
                 if r["arm"] in s.SEARCH and (stem=="q" or r["method"]=="model")}
        costs[stem] = dict(calls=len(names),tokens=sum(s.get(n)["tokens"] for n in sorted(names)))
    output = dict(usage=costs,contexts=len(scores),distinct=[s.get(f"block-{i}")["distinct"] for i in range(4)])
    main = [r for r in rows if r["kind"]!=b.ABSENT]
    output["all"] = {a:totals([r for r in main if r["arm"]==a]) for a in score.ARMS}
    output["absent"] = {a:totals([r for r in rows if r["arm"]==a and r["kind"]==b.ABSENT]) for a in score.ARMS}
    for site in b.BASE:
        for model in b.MODELS:
            cohort = [r for r in main if (r["site"],r["model"])==(site,model)]
            cell = {a:totals([r for r in cohort if r["arm"]==a]) for a in score.ARMS}
            for before,after in (("subject","slots"),("subject","verified"),("slots","verified"),
                                 ("slots","described"),("described","both"),("verified","both"),
                                 ("subject","described"),("subject","both"),("slots","both")):
                cell[before+"-"+after] = {k:compare(cohort,before,after,k) for k in ("wrong","supported")}
            output[site+"-"+model] = cell
    return output


if __name__=="__main__":
    print(json.dumps(report(),indent=2))

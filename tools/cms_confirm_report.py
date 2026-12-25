"""Offline comparisons of the sealed CMS confirmation study. No model or portal calls."""
import argparse
from collections import Counter
import json
from tools import cms_confirm_score as scoring

t,b,require = scoring.t,scoring.b,scoring.require
ARMS = scoring.policy.POLICIES
INDEXES = ("control","edited")
KINDS = ("numeric",b.MISSING,b.NOFILE)
EFFECTS = (("prior","repair"),("prior","scope"),("scope","combined"),("prior","combined"),
           ("repair","combined"),("open","combined"))


def counts(rows):
    totals = Counter()
    for r in rows:
        check = r["checked"]
        has_choice = bool(r["proposed"])
        correct = r["proposedRight"]
        numeric = r["kind"]=="numeric"
        require(r["right"] == (correct and r["status"] in ("available","no_file")))
        require(not r["supported"] or (r["right"] and r["cited"] and r["contract"] and r["factual"]))
        require(r["verifiedCorrect"] == (check and (
            (r["verdict"]=="accepted" and correct) or (r["verdict"]=="mismatch" and not correct))))
        totals.update(dict(
            paths=1,firstVisible=bool(r["firstRank"]),visible=bool(r["rank"]),
            noResults=not r["ids"],declined=r["choice"]==0,
            invalidChoice=bool(r["ids"]) and r["choice"] is None,selected=has_choice,
            proposedRight=correct,proposedWrong=has_choice and not correct,
            checks=check,correctChecks=r["verifiedCorrect"],invalidBefore=r["raw"]=="invalid",
            invalid=r["verdict"]=="invalid",uncertain=r["verdict"]=="uncertain",
            repairs=r["attemptedFix"],repaired=r["attemptedFix"] and r["verdict"]!="invalid",
            repairedCorrect=r["attemptedFix"] and r["verifiedCorrect"],
            blockedRight=r["blockedRight"],blockedWrong=r["blockedWrong"],
            right=r["right"],wrong=r["wrong"],numeric=numeric,
            numberMatches=numeric and r["factual"],matchedOnRightSource=numeric and r["factual"] and r["right"],
            numericSupported=numeric and r["supported"],
            withoutFile=r["status"]=="no_file",rightUnsupported=r["right"] and not r["supported"],
            supported=bool(r["supported"])))
    require(totals["paths"]==totals["noResults"]+totals["declined"]+totals["invalidChoice"]+totals["selected"])
    require(totals["proposedRight"]==totals["right"]+totals["blockedRight"])
    require(totals["proposedWrong"]==totals["wrong"]+totals["blockedWrong"])
    require(totals["repairs"]==totals["repaired"]+sum(r["attemptedFix"] and r["verdict"]=="invalid" for r in rows))
    if any(r["kind"]==b.ABSENT for r in rows):
        require(all(r["kind"]==b.ABSENT and r["supported"] is None for r in rows))
        del totals["supported"]
    return dict(totals)


def paired(left,right,field):
    """Positive means better, including fewer wrong accepts and fewer false rejections."""
    require(field in ("rank","firstRank","supported","wrong","blockedRight","verifiedCorrect"))
    groups = []
    for rows in (left,right):
        require(all(r["kind"]!=b.ABSENT for r in rows))
        values = {(r["key"],r["repeat"]):bool(r[field]) for r in rows}
        require(len(rows)==len(values))
        if field in ("wrong","blockedRight"):
            values = {k:not v for k,v in values.items()}
        groups.append(values)
    x,y = groups
    require(x.keys()==y.keys() and len({(r["site"],r["model"]) for r in left+right})==1)
    if field in ("blockedRight","verifiedCorrect"):
        def choices(items):
            return {(r["key"],r["repeat"]):r["proposed"] for r in items}
        require(choices(left)==choices(right))
    keys = {k for k,j in x}
    require(set(x)=={(k,j) for k in keys for j in (1,2)})
    flips = [sum(v[k,1]!=v[k,2] for k in keys) for v in groups]
    def changes(a,z):
        return [{k for k in keys if not a[k,j] and z[k,j]} for j in (1,2)]
    gains,losses = changes(x,y),changes(y,x)
    effect = "inconclusive"
    for up,down,status in ((gains,losses,"gain"),(losses,gains,"harm")):
        if not any(down) and len(up[0]&up[1])>=2 and min(map(len,up))>max(flips):
            effect = status
    return dict(effect=effect,gains=[sorted(g) for g in gains],losses=[sorted(g) for g in losses],flips=flips)


def usage(rows,data):
    costs = {stage:[v["tokens"] for key,v in data.items() if key.startswith(stage+"-")]
             for stage in ("select","verify","fix","answer")}
    require(sum(map(len,costs.values()))==len(data))
    costs["proposal"] = [t.proposal(j,m,k)["tokens"] for j in (1,2) for m,k in t.schedule(j)]
    repairs = {f"retry-{r['repeat']}-{r['model']}-{r['key']}" for r in rows if r["method"]=="model"}
    costs["rewrite"] = [t.get(name)["tokens"] for name in repairs]
    return {stage:dict(calls=len(values),tokens=sum(values)) for stage,values in costs.items()}


def cell(rows):
    result = {}
    for stage in INDEXES:
        group = [r for r in rows if r["index"]==stage]
        initial = [r for r in group if r["arm"]=="open"]
        result[stage] = dict(proposals=len(initial),retries=dict(Counter(r["method"] for r in initial)),
                             invalid=sum(not r["initial"] for r in initial))
        for arm in ARMS:
            sub = [r for r in group if r["arm"]==arm]
            main = [r for r in sub if r["kind"]!=b.ABSENT]
            require(len(main)*16==len(sub)*15)
            result[stage][arm] = dict(total=counts(main),
                passes=[counts([r for r in main if r["repeat"]==j]) for j in (1,2)],
                kinds={kind:counts([r for r in sub if r["kind"]==kind]) for kind in (*KINDS,b.ABSENT)},
                zero=counts([r for r in main if t.TASKS[r["key"]].expected=="0"]))
    return result


def effects(rows):
    groups = {(index,arm):[r for r in rows if r["kind"]!=b.ABSENT and r["index"]==index and r["arm"]==arm]
              for index in INDEXES for arm in ARMS}
    out = {"metadata":{arm:{field:paired(groups["control",arm],groups["edited",arm],field)
                   for field in ("firstRank","rank","supported","wrong")} for arm in ARMS}}
    for stage in INDEXES:
        out[stage] = {}
        for a,z in EFFECTS:
            fields = ("supported","wrong","blockedRight") + (("verifiedCorrect",) if a!="open" else ())
            out[stage][a+"-"+z] = {f:paired(groups[stage,a],groups[stage,z],f) for f in fields}
    return out


def report(rows,data):
    require(len(rows)==len({(r["site"],r["repeat"],r["model"],r["key"],r["index"],r["arm"]) for r in rows})==2560)
    grouped = {(r["site"],r["repeat"],r["model"],r["key"],r["index"],r["arm"]):r for r in rows}
    for r in rows:
        if r["arm"] in ("repair","combined"):
            initial = "prior" if r["arm"]=="repair" else "scope"
            prior = grouped[r["site"],r["repeat"],r["model"],r["key"],r["index"],initial]
            require(r["raw"]==prior["verdict"] and prior["proposed"]==r["proposed"])
            require(r["attemptedFix"]==(prior["verdict"]=="invalid"))
            require(r["attemptedFix"] or r["verdict"]==prior["verdict"])
    result = dict(usage=usage(rows,data))
    for site in b.BASE:
        group = [r for r in rows if r["site"]==site]
        result[site] = dict(all=cell(group),searches={a:[t.get(scoring.cap.tag(site,a,j))["distinct"]
                            for j in (1,2)] for a in scoring.cap.STAGES})
        for m in b.MODELS:
            sub = [r for r in group if r["model"]==m]
            result[site][m] = cell(sub) | dict(effects=effects(sub))
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths",action="store_true",help="Emit the verified private paths instead of counts")
    args = parser.parse_args()
    rows,data = scoring.collect()
    print(json.dumps(rows if args.paths else report(rows,data),indent=2))

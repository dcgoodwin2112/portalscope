"""Separate natural source and answer outcomes from assigned challenges."""
import argparse
from collections import Counter
import json
from tools import coverage_score as run, cms_confirm_report as paired

require = run.require


def metrics(rows, arm):
    counts = Counter()
    for r in rows:
        x, y = r["results"]["original"], r["results"][arm]
        require(bool(y["selected"]) == (y["right"] or y["wrong"]))
        require(not y["right"] or not y["wrong"])
        require(not y["supported"] or y["right"])
        require(not r["absent"] or not y["right"])
        steps = y["steps"]
        require(not y["selected"] or steps[-1]["verdict"] == "accepted")
        counts.update(dict(visible=any(s["targetRank"] for s in steps),
                           first=bool(steps and steps[0]["targetRank"]),
                           offeredTogether=any(s["targetRank"] and s["competitorRank"] for s in steps),
                           blockedRight=any(s["block"] and s["choice"]==s["targetRank"] for s in steps),
                           blockedWrong=any(s["block"] and s["choice"]!=s["targetRank"] for s in steps),
                           malformed=any(s["raw"]=="invalid" for s in steps),
                           unresolved=any(s["fixed"]=="invalid" for s in steps),
                           starts=1, right=y["right"], wrong=y["wrong"], none=not y["selected"],
                           supported=y["supported"], reader=y["reader"], invalidAnswer=y["invalid"],
                           lostRight=x["right"] and not y["right"], newWrong=y["wrong"] and not x["wrong"],
                           avoided=x["wrong"] and not y["wrong"], recovered=y["right"] and not x["right"],
                           gained=y["supported"] and not x["supported"], lost=x["supported"] and not y["supported"]))
    return dict(counts)


def compare(rows, left, right):
    def side(arm, k):
        return [dict(site=r["site"], model=r["model"], repeat=r["repeat"], key=r["key"], kind="numeric",
                     wrong=r["results"][arm]["wrong"], supported=r["results"][arm][k]) for r in rows]
    return {k:paired.paired(side(left,k), side(right,k), "wrong" if k=="wrong" else "supported")
            for k in ("right","wrong","supported")}


def assigned(rows, match):
    cases = [c for r in rows for c in r["controls"] if c["match"] == match]
    require(len(cases) == 16)
    data = {}
    for mode in run.PROMPTS:
        data[mode+"Checks"] = dict(Counter(t["check"][mode] for t in cases))
    for a,(mode,screen,extra) in run.ARMS.items():
        if not mode or extra:
            continue
        for c in cases:
            require(c["admitted"][a] == (c["check"][mode]=="accepted" and not (screen and c["reason"])))
        data[a] = dict(admitted=sum(t["admitted"][a] for t in cases),
                       lost=sum(t["admitted"]["original"] and not t["admitted"][a] for t in cases),
                       added=sum(t["admitted"][a] and not t["admitted"]["original"] for t in cases))
    return data | dict(n=len(cases), holds=dict(Counter(t["reason"] or "clear" for t in cases)))


def group(rows):
    positive = [r for r in rows if not r["absent"]]
    absent = [r for r in rows if r["absent"]]
    require(len(positive)==16 and len(absent)==12)
    for r in rows:
        require(len(r["controls"]) == (0 if r["absent"] else 2))
        if not r["absent"]:
            require({c["match"] for c in r["controls"]} == {True,False})
        results = r["results"]
        if not any(x["raw"]=="invalid" for x in results["strict"]["steps"]):
            require(results["original"] == results["strict"] == results["prompt"])
        if results["search"]["extra"] in ("unused","no_new_term"):
            require(results["combined"] == results["search"] | dict(extra="unused"))
    order = {}
    for name in ("rightFirst","wrongFirst"):
        choices = [r["orders"][name] for r in positive]
        order[name] = dict(n=len(choices), right=sum(c["right"] for c in choices),
                           wrong=sum(c["wrong"] for c in choices),
                           declined=sum(c["choice"]==0 for c in choices),
                           invalid=sum(c["choice"] is None for c in choices))
    return dict(arms={a:metrics(positive,a) for a in run.ARMS},
                absent={a:metrics(absent,a) for a in run.ARMS},
                passes=[{a:metrics([r for r in positive if r["repeat"]==j],a) for a in run.ARMS}
                        for j in (1,2)],
                effects={a:compare(positive,"original",a) for a in run.ARMS if a!="original"},
                absentEffects={a:compare(absent,"original",a)["wrong"] for a in run.ARMS if a!="original"},
                extra=dict(Counter(r["results"]["search"]["extra"] for r in rows)),
                compatible=assigned(positive,True), competing=assigned(positive,False), order=order)


def report(rows, calls, tokens):
    require(len(rows) == 112 and {(r["site"],r["repeat"],r["model"],r["key"]) for r in rows}
            == {(s,j,m,k) for s,j in run.b.BLOCKS for m,k in run.q.cases.schedule(j)})
    usage = dict(query=dict(calls=112,tokens=tokens))
    for stage in sorted({name.split("-")[0] for name in calls}):
        costs = [v["tokens"] for k,v in calls.items() if k.startswith(stage+"-")]
        usage[stage] = dict(calls=len(costs),tokens=sum(costs))
    data = dict(usage=usage)
    for s in run.b.BASE:
        data[s] = {m:group([r for r in rows if r["site"] == s and r["model"] == m]) for m in run.b.MODELS}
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

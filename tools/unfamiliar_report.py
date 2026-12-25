"""Separate natural source and answer outcomes from assigned challenges."""
import argparse
from collections import Counter
import json
from tools import unfamiliar_score as run, cms_confirm_report as paired

require = run.require


def metrics(rows, arm):
    counts = Counter()
    for r in rows:
        x, y = r["results"]["strict"], r["results"][arm]
        require(bool(y["selected"]) == (y["right"] or y["wrong"]))
        require(not y["right"] or not y["wrong"])
        require(not y["supported"] or y["right"])
        require(not r["absent"] or not y["right"])
        counts.update(dict(starts=1, right=y["right"], wrong=y["wrong"], none=not y["selected"],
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


def assigned(rows, good):
    tests = [c for r in rows for c in r["controls"] if c["match"] == good]
    require(len(tests) == 16)
    for t in tests:
        require(t["repairAccepted"] == (t["repair"] == "accepted"))
        require(t["repairRight"] == (good and t["repairAccepted"]))
        require(t["repairWrong"] == (not good and t["repairAccepted"]))
    data = dict(admittedRight=sum(t["repairRight"] for t in tests),
                admittedWrong=sum(t["repairWrong"] for t in tests), n=len(tests), flagged=sum(t["flagged"] for t in tests),
                repaired=dict(Counter(t["repair"] for t in tests)),
                screened=sum(t["screened"] for t in tests))
    triggered = [t for t in tests if t["flagged"]]
    data["paired"] = dict(
        triggered=len(triggered),
        same=sum(bool(t["keyword"]["term"]) and t["keyword"]["term"] == t["fallback"]["term"]
                 for t in triggered),
        bothTried=sum(bool(t["keyword"]["term"] and t["fallback"]["term"]) for t in triggered),
        keywordOnly=sum(t["keyword"]["right"] and not t["fallback"]["right"] for t in triggered),
        fallbackOnly=sum(t["fallback"]["right"] and not t["keyword"]["right"] for t in triggered))
    for method in ("keyword","fallback"):
        values = Counter()
        for t in tests:
            z = t[method]
            require((z["status"] == "unflagged") == (not t["flagged"]))
            require(not z["supported"] or z["right"])
            if not t["flagged"]:
                require(z["supported"] is None and z["selected"] == t["proposed"] and z["right"] == good)
            else:
                require(type(z["supported"]) is bool)
            values.update(dict(recovered=t["flagged"] and z["right"], retained=not t["flagged"] and z["right"],
                               wrongAfterSearch=t["flagged"] and z["wrong"], attempted=z["status"] not in ("skipped","unflagged"),
                               visible=z["visible"], correct=z["right"], wrong=z["wrong"],
                               withheld=not z["selected"], supported=z["supported"] is True,
                               displaced=good and not z["right"]))
        data[method] = dict(values)
    return data


def group(rows):
    positive = [r for r in rows if not r["absent"]]
    absent = [r for r in rows if r["absent"]]
    require(len(positive) == 16 and len(absent) == 4)
    for r in rows:
        require(len(r["controls"]) == (0 if r["absent"] else 2))
        if not r["absent"]:
            require({c["match"] for c in r["controls"]} == {True,False})
        if not any(x["raw"] == "invalid" for x in r["history"]["strict"]):
            require(r["results"]["strict"] == r["results"]["repair"])
    return dict(arms={a:metrics(positive,a) for a in run.ARMS},
                absent={a:metrics(absent,a) for a in run.ARMS},
                passes=[{a:metrics([r for r in positive if r["repeat"] == j],a) for a in run.ARMS}
                        for j in (1,2)],
                effects={left+"-"+right:compare(positive,left,right) for left,right in (
                    ("strict","repair_search"), ("strict","repair"), ("strict","search"),
                    ("hold","search"), ("repair_hold","repair_search"), ("search","repair_search"))},
                search={a:dict(Counter(r["results"][a]["status"] for r in positive))
                        for a in ("search","repair_search")},
                invalidChecks={a:dict(Counter(x["fixed"] for r in rows for x in r["history"][a]
                                             if x["raw"] == "invalid")) for a in ("strict","repair")},
                compatible=assigned(positive,True), competing=assigned(positive,False))


def report(rows, calls, tokens):
    require(len(rows) == 80 and {(r["site"],r["repeat"],r["model"],r["key"]) for r in rows}
            == {(s,j,m,k) for s,j in run.b.BLOCKS for m,k in run.q.cases.schedule(j)})
    usage = dict(query=dict(calls=80,tokens=tokens))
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

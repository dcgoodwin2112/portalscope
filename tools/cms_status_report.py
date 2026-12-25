"""Summarize sealed status and scope checks without running models or portals."""
import argparse
from collections import Counter
import json

from tools import cms_status_score as run, cms_confirm_report as prior

require, b = run.require, run.b


def effect(rows, left, right):
    def side(key):
        return [dict(site=x["site"],model=x["model"],repeat=x["repeat"],key=x["key"],
                     kind=x["kind"],supported=x[key]) for x in rows]
    return prior.paired(side(left),side(right),"supported")


def tally(rows):
    result = Counter()
    for r in rows:
        answer = bool(r["selected"])
        keep = r["scope"] == "accepted"
        require((r["scope"] == "skipped") == (not answer))
        require(answer == (r["right"] or r["wrong"]) and not (r["right"] and r["wrong"]))
        require(not (r["original"] or r["full"] or r["compact"]) or r["right"])
        require(r["auto"] == (r["right"] and r["kind"] == b.NOFILE and r["file"] is False))
        require(not r["fieldRemoval"] or (r["auto"] and not r["full"]))
        if r["file"] is False:
            require(r["compact"] == (r["auto"] and r["label"] == b.NOFILE))
        else:
            require(r["original"] == r["full"] == r["compact"])
        require(not r["falseMissing"] or r["file"] is True)
        result.update(dict(starts=1,selected=answer,right=r["right"],wrong=r["wrong"],
                           original=r["original"],full=r["full"],compact=r["compact"],
                           observedMissing=r["file"] is False,autoRight=r["auto"],
                           originalStatus=r["auto"] and r["originalLabel"]==b.NOFILE,
                           fullStatus=r["auto"] and r["fullLabel"]==b.NOFILE,
                           fieldOnly=r["fieldRemoval"],shadow=r["file"] is True,
                           falseMissing=r["falseMissing"],invalid=r["label"]=="invalid",
                           wrongBlocked=r["wrong"] and not keep,rightLost=r["right"] and not keep,
                           compactLost=r["compact"] and not keep,
                           scopeUncertain=r["scope"]=="uncertain",scopeInvalid=r["scope"]=="invalid"))
    return dict(result)


def group(rows):
    graded = [x for x in rows if x["kind"] != b.ABSENT]
    missing = [x for x in graded if x["kind"] == b.NOFILE]
    require(len(rows)==64 and len(graded)==60 and len(missing)==28)
    return dict(all=tally(graded),no_file=tally(missing),
                numeric=tally([x for x in graded if x["kind"]=="numeric"]),
                zero=tally([x for x in graded if run.q.TASKS[x["key"]].expected=="0"]),
                unavailable=tally([x for x in graded if x["kind"]==b.MISSING]),
                absent=tally([x for x in rows if x["kind"]==b.ABSENT]),
                passes=[tally([x for x in graded if x["repeat"]==j]) for j in (1,2)],
                schema=effect(missing,"full","compact"), conditional=effect(graded,"original","compact"))


def panel(rows):
    require(len(rows)==72)
    cells = {}
    for case in run.panel.CASES:
        sub = [x for x in rows if x["case"]==case]
        require(len(sub)==12)
        cells[case] = {k:dict(Counter(r[k] for r in sub)) for k in ("guard","final")}
    paired = []
    for k in run.panel.PROBES:
        for j in (1,2):
            conflicts = [x for x in rows if x["key"]==k and x["repeat"]==j
                         and run.panel.EXPECTED[x["case"]]=="mismatch"]
            require(len(conflicts)==4)
            paired.append(dict(key=k, repeat=j, site="panel",model=rows[0]["model"],kind="probe",
                               **{a:sum(r[a]=="accepted" for r in conflicts) for a in ("guard","final")}))
    # Paired effect over counts, not over individual cards.
    baseline, extra = [{(x["key"],x["repeat"]):x[a] for x in paired} for a in ("guard","final")]
    changes = [sorted(k for k in run.panel.PROBES if extra[k,j]<baseline[k,j]) for j in (1,2)]
    flips = [sum(v[k,1]!=v[k,2] for k in run.panel.PROBES) for v in (baseline,extra)]
    repeated = len(set.intersection(*map(set,changes))) >= 2 and min(map(len,changes))>max(flips)
    right_lost = cells["right"]["guard"].get("accepted",0)-cells["right"]["final"].get("accepted",0)
    return dict(cells=cells,gains=changes,flips=flips,rightLost=right_lost,
                repeatedConflictReduction=repeated,passesSafetyGate=repeated and not right_lost)


def report(rows, tests, records):
    require(len(rows)==256 and len(tests)==144)
    require({(r["site"],r["model"],r["repeat"],r["key"]) for r in rows}
            =={(s,m,j,k) for s,j in b.BLOCKS for m,k in run.q.schedule(j)})
    require({(r["model"],r["repeat"],r["key"],r["case"]) for r in tests}
            =={(m,j,k,c) for m in b.MODELS for j in (1,2) for k,c,_,_ in run.panel.cases()})
    for r in tests:
        require((r["guard"]=="accepted") == (r["scope"]!="skipped"))
        require(r["final"] == (r["guard"] if r["scope"]=="skipped" else r["scope"]))
    count, tokens = Counter(), Counter()
    for key,value in records.items():
        stage = key.split("-")[0]
        count[stage]+=1
        tokens[stage]+=value["tokens"]
    require(count["original"]==count["status"]==sum(bool(x["selected"]) for x in rows))
    require(count["full"]==sum(x["file"] is False for x in rows))
    require(count["verify"]==count["status"]+len(tests)+sum(t["guard"]=="accepted" for t in tests))
    require(count["repair"]==sum(x["scopeRaw"]=="invalid" for x in rows+tests)+sum(x["raw"]=="invalid" for x in tests))
    data = dict(calls=dict(count),tokens=dict(tokens),
                probes={m:panel([r for r in tests if r["model"]==m]) for m in b.MODELS})
    for site in b.BASE:
        data[site]={m:group([x for x in rows if x["model"]==m and x["site"]==site]) for m in b.MODELS}
    return data


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths",action="store_true")
    args=parser.parse_args()
    native, tests, records=run.collect()
    summary=report(native,tests,records)
    if args.paths:
        summary.update(native=native, diagnostics=tests)
    print(json.dumps(summary,indent=2))

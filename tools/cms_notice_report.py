"""Reconcile reader observations and original, neutral and warned source choices."""
import argparse
from collections import Counter
import json
from tools import cms_notice_score as run, cms_confirm_report as paired

require, b = run.require, run.b


def evidence(rows):
    scored = [r for r in rows if r["kind"]!=b.ABSENT]
    require(len(rows)==64 and len(scored)==60)
    def count(group):
        values = Counter()
        for r in group:
            require(r["notice"] in ("available","no_local_file","not_selected"))
            require((r["notice"]=="not_selected")== (not r["selected"]))
            require(not r["adjusted"] or (not r["full"] and r["notice"]=="no_local_file"))
            require(r["corrected"]==(r["full"] or (r["adjusted"] and r["right"] and r["kind"]==b.NOFILE)))
            if r["notice"]=="no_local_file":
                require(r["reader"]==(r["right"] and r["kind"]==b.NOFILE))
            else:
                require(r["original"]==r["full"]==r["compact"]==r["reader"])
            values.update(dict(starts=1, right=r["right"], wrong=r["wrong"],
                               missing=r["notice"]=="no_local_file", observed=r["notice"]=="available",
                               original=r["original"], full=r["full"], compact=r["compact"],
                               modified=r["adjusted"], corrected=r["corrected"], reader=r["reader"],
                               correctNotice=r["provenance"]=="reader" and r["reader"],
                               wrongNotice=r["provenance"]=="reader" and r["wrong"]))
        return dict(values)
    return dict(all=count(scored),absent=count([r for r in rows if r["kind"]==b.ABSENT]),
                **{k:count([r for r in scored if r["kind"]==k]) for k in ("numeric",b.MISSING,b.NOFILE)},
                zero=count([r for r in scored if run.q.TASKS[r["key"]].expected=="0"]),
                passes=[count([r for r in scored if r["repeat"]==j]) for j in (1,2)])


def classify(choice, target):
    if choice is None:
        return "no_start"
    if not choice:
        return "decline"
    return "right" if choice==target else "wrong"


def choices(rows, name):
    totals = Counter()
    for r in rows:
        first, final = r["current"],r[name]
        target = r["target"]
        invalid = r.get(name+"Invalid",False)
        if not r["warning"] or invalid:
            require(first==final)
        require(not r["warning"] or first)
        require(not invalid or r["warning"])
        require(final is None or type(final) is int and 0<=final<=r["size"])
        a, z = classify(first,target),classify(final,target)
        success = z=="right" or (z=="decline" and target is None)
        totals.update(dict(starts=1,selected=first is not None, flagged=bool(r["warning"]),
                           triggeredRight=bool(r["warning"] and a=="right"),
                           unflaggedWrong=not r["warning"] and a=="wrong",
                           visible=target is not None, wrong=z=="wrong",right=z=="right",
                           decline=z=="decline", declinedAbsent=z=="decline" and target is None,
                           recovered=a=="wrong" and z=="right", blocked=a=="wrong" and z=="decline",
                           rightLost=a=="right" and z!="right", invalid=invalid,
                           newWrong=a!="wrong" and z=="wrong",
                           success=success, strict=success and not invalid))
    return dict(totals)


def contrast(rows, left, right):
    def side(name):
        return [dict(site=r["site"],model=r["model"],repeat=r["repeat"],key=r["key"],kind="selection",
                     wrong=classify(r[name],r["target"])=="wrong",
                     supported=classify(r[name],r["target"])=="right") for r in rows]
    a,z = side(left),side(right)
    return dict(wrong=paired.paired(a,z,"wrong"),right=paired.paired(a,z,"supported"),
                lostRight=sum(x["supported"] and not y["supported"] for x,y in zip(a,z,strict=True)),
                newWrong=sum(not x["wrong"] and y["wrong"] for x,y in zip(a,z,strict=True)))


def group(rows, native):
    graded = [r for r in rows if not native or run.q.TASKS[r["key"]].expected!=b.ABSENT]
    require(len(graded)==(60 if native else 40))
    controls = [r for r in graded if r["control"]]
    require(all(r["current"] and not r["warning"] for r in controls))
    require(all(r["controlInvalid"]==(r["controlPick"] is None) for r in controls))
    outcomes = [(classify(r["current"],r["target"]),
                 classify(run.policy.resolve(r["current"],r["size"],r["controlPick"]),r["target"]))
                for r in controls]
    arms = ("current","neutral","warned")
    excluded = [r for r in rows if native and run.q.TASKS[r["key"]].expected==b.ABSENT]
    return dict(**{a:choices(graded,a) for a in arms},
                absentControls={a:choices(excluded,a) for a in arms},
                controls=dict(count=len(controls),invalid=sum(r["controlInvalid"] for r in controls),
                              lostRight=sum(a=="right" and z!="right" for a,z in outcomes),
                              recovered=sum(a=="wrong" and z=="right" for a,z in outcomes),
                              before=sum(a=="right" for a,z in outcomes),after=sum(z=="right" for a,z in outcomes)),
                warningEffect=contrast(graded,"neutral","warned"),
                totalEffect=contrast(graded,"current","warned"),
                passes=[{a:choices([r for r in graded if r["repeat"]==j],a) for a in arms} for j in (1,2)])


def report(notices,native,probes,calls):
    keys={(site,m,j,k) for site,j in b.BLOCKS for m,k in run.q.schedule(j)}
    def key(r):
        return r["site"],r["model"],r["repeat"],r["key"]
    require(len(notices)==256 and {key(r) for r in notices}==keys)
    require(len(native)==512 and {(key(r),r["route"]) for r in native}
            =={(k,a) for k in keys for a in ("rescue","broad")})
    require(len(probes)==80 and {key(r) for r in probes}
            =={("local",m,j,k) for m in b.MODELS for j in (1,2) for k in run.panel.CASES})
    usage = {}
    for stage in ("warning","neutral"):
        vals = [v["tokens"] for k,v in calls.items() if k.startswith(stage+"-")]
        usage[stage] = dict(calls=len(vals),tokens=sum(vals))
    require(sum(item["calls"] for item in usage.values())==len(calls))
    result = dict(usage=usage, challenge={m:group([r for r in probes if r["model"]==m],False) for m in b.MODELS})
    for site in b.BASE:
        result[site]={}
        for m in b.MODELS:
            result[site][m]=dict(availability=evidence([r for r in notices if key(r)[:2]==(site,m)]),
                                **{a:group([r for r in native if r["route"]==a and key(r)[:2]==(site,m)],True)
                                   for a in ("rescue","broad")})
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths",action="store_true")
    args=parser.parse_args()
    a,n,p,c=run.collect()
    summary=report(a,n,p,c)
    if args.paths:
        summary.update(notices=a,native=n,probes=p)
    print(json.dumps(summary,indent=2))

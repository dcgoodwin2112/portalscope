"""Score DKAN and CKAN against their own controls, with independent receipts."""
import argparse
import json
from pathlib import Path
from tools import cms_relevance_control as control, cms_relevance_report as report

n = control.n
s,b,require,score = n.s,n.b,n.require,n.scoring


def lists(site):
    require(site in b.BASE)
    if site=="dkan":
        require(n.get("plan")==n.plan() and n.get("done-dkan")==s.e.prior.digest(n.receipts(site)))
        return {i:[n.get(stage+str(i))["results"] for stage in ("control-","edited-")] for i in (0,3)}
    with control.replica():
        require(control.receipt()==n.get("done"))
        return {i:[control.check(a,i)["results"] for a in ("second","edited")] for i in (1,2)}


def signature(job):
    _,_,_,j,m,k,_,path,options = job
    return j,m,k,s.previous.old.terminal(path),tuple(path["final"]),s.e.prior.digest(options)


def paired(site,blocks,entries,files):
    amended = s.policy.descriptions(entries,files)
    seen = {signature(job):job[1] for job in score.jobs(entries,files) if job[6]!="subject"}
    for i,(platform,j) in enumerate(b.BLOCKS):
        if site!=platform:
            continue
        for num,(m,k,a) in enumerate(s.schedule(j)):
            if a!="slots":
                continue
            name = f"{m}-{k}-{a}"
            term = n.queries(i,entries)[name]
            for variant in ((0,1) if (num+j)%2 else (1,0)):
                ids = blocks[i][variant][name]
                cards = score.cards(ids,amended if variant else entries,files)
                row = dict(first=dict(query=term),ids=ids,final=ids,retry=None,method="fixed")
                label = f"paired-{i}-{m}-{k}-{variant}"
                job = (label,label,site,j,m,k,"slots",row,cards)
                yield variant,(label,seen.setdefault(signature(job),label),*job[2:])


def frozen(site,blocks):
    return dict(base=s.get("closed"),site=site,ranks=s.e.prior.digest(blocks),
                code=b.snap.digest(Path(__file__).read_bytes()))


def evaluate(site,live=False):
    blocks = lists(site)
    token = frozen(site,blocks)
    _,scores = score.collect()
    entries,files,keys = s.verified(live)
    seen,cache = n.baseline(entries,files,scores)
    stem = "paired-"+site
    if live:
        s.save(stem,token)
    require(s.get(stem)==token)
    rows,extra = [],{}
    for variant,job in paired(site,blocks,entries,files):
        label,origin = job[:2]
        if label==origin:
            if live:
                s.save(label,score.run(job,entries,files,keys[job[5]],cache))
            extra[label]=scores[label]=s.get(label)
            score.check_reuse(job,scores[label],seen)
        for row in score.expand(job,scores[origin]):
            arm = ("indexed" if variant else "control") + ("_check" if row["arm"]=="verified" else "")
            rows.append(row | dict(arm=arm))
    require(len(rows)==192 and frozen(site,lists(site))==token)
    end = dict(inputs=token,scores=s.e.prior.digest(extra))
    if live:
        s.verified(True)
        s.save(stem+"-end",end)
    require(s.get(stem+"-end")==end)
    return rows,extra


ARMS = ("control","control_check","indexed","indexed_check")


def summarize(site,live=False):
    rows,extra = evaluate(site,live)
    out = dict(site=site,calls=sum(len(x["costs"]) for x in extra.values()),
               tokens=sum(sum(x["costs"].values()) for x in extra.values()))
    for model in (*b.MODELS,"all"):
        group = [x for x in rows if (model=="all" or x["model"]==model) and x["kind"]!=b.ABSENT]
        require(len(group)==(176 if model=="all" else 88))
        out[model] = {a:report.totals([x for x in group if x["arm"]==a]) for a in ARMS}
        if model!="all":
            for before,after in (("control","indexed"),("control_check","indexed_check"),
                                 ("indexed","indexed_check")):
                out[model][before+"-"+after] = {k:report.compare(group,before,after,k)
                                               for k in ("supported","wrong")}
    out["absent"] = {a:report.totals([x for x in rows if x["arm"]==a and x["kind"]==b.ABSENT]) for a in ARMS}
    return out


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site",choices=b.BASE)
    parser.add_argument("step",choices=("score","report"))
    args = parser.parse_args()
    print(json.dumps(summarize(args.site,args.step=="score"),indent=2))

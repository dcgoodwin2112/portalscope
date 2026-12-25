"""Verify the enforced CMS search study and summarize all paired paths offline."""
import json
from tools import cms_enforced_score as study, cms_search_results as previous

e,b,require = study.e,study.b,study.require


def row(job, score):
    label, origin, site, j, model, key, arm, path = job
    task = e.TASKS[key]
    initial, final = path["first"]["query"], study.old.terminal(path)
    kind = task.expected if task.expected in (b.NOFILE,b.MISSING,b.ABSENT) else "numeric"
    choice = score["choice"]
    if choice is not None:
        require(type(choice) is int and 0 <= choice <= len(path["final"]))
    selected = path["final"][choice-1] if choice else None
    require(selected == score["selected"])
    require(score["right"] is bool(selected and selected == task.key))
    require(score["wrong"] is bool(selected and selected != task.key))
    require(score["calls"] == int(bool(final)) + int(bool(choice)))
    if kind == b.ABSENT:
        # The preflight probe returned unrelated CKAN hits. There is no
        # accuracy credit for a schema-forced decline on either site.
        score = score | {"supported": None}
    else:
        require(score["supported"] is bool(score["right"] and score["contract"]
                                            and score["factual"] and score["cited"]))
    return dict(label=label,origin=origin,site=site,repeat=j,model=model,key=key,arm=arm,kind=kind,
                words=len((initial or "").split()), finalWords=len((final or "").split()),
                firstCount=len(path["ids"]), finalCount=len(path["final"]),
                firstRank=b.rank(path["ids"],task),rank=b.rank(path["final"],task),
                method=path["method"],retried=path["method"] != "none",**score)


def records():
    frozen = study.inputs()
    require(e.get("scoring.json") == frozen)
    entries,_,_ = e.verified()
    scores,rows = {}, []
    for job in study.jobs(entries):
        label,origin = job[:2]
        if label == origin:
            scores[label] = e.get(f"answer-{label}.json")
        rows.append(row(job,scores[origin]))
    require(len(rows)==384 and e.get("closed.json")==dict(inputs=frozen,scores=e.prior.digest(scores)))
    return rows


def violations(rows):
    return sum(x["arm"] in e.HARD and (x["words"] > 2 or (x["retried"] and x["finalWords"] > 1)) for x in rows)


def counts(rows):
    result = previous.totals(rows)
    # Prior study reported compliance to three words. The new maximum is two.
    del result["compliant"]
    result.update(
        withinTwo=sum(1 <= x["words"] <= 2 for x in rows),
        violations=violations(rows),
        firstSupport=sum(x["supported"] and not x["retried"] for x in rows),
        recovered=sum(x["supported"] and x["retried"] for x in rows),
        head=sum(x["method"]=="head" for x in rows),
        headHits=sum(x["method"]=="head" and bool(x["rank"]) for x in rows),
        headSupport=sum(x["method"]=="head" and x["supported"] for x in rows),
        invalidEnd=sum(not x["finalWords"] for x in rows))
    return result


def compare(rows, other, field):
    require(other in e.HARD and field in ("rank","firstRank","supported"))
    values = {(x["key"],x["repeat"],x["arm"]):x for x in rows}
    require(len(values)==len(rows) and len({(x["site"],x["model"]) for x in rows})==1)
    keys = [k for k,t in e.TASKS.items() if t.key]
    def at(k,j,a):
        return bool(values[k,j,a][field])
    flips = [sum(at(k,1,a)!=at(k,2,a) for k in keys) for a in ("subject",other)]
    def changes(a,z):
        return [{k for k in keys if not at(k,j,a) and at(k,j,z)} for j in (1,2)]
    gains,losses = changes("subject",other),changes(other,"subject")
    new_wrong = sorted({k for k in keys for j in (1,2) if values[k,j,other]["wrong"]
                        and not values[k,j,"subject"]["wrong"]})
    verdict = "inconclusive"
    for yes,no,status in ((gains,losses,"gain"),(losses,gains,"harm")):
        if not any(no) and len(yes[0] & yes[1])>=2 and min(map(len,yes))>max(flips):
            verdict = status
    return dict(verdict=verdict,flips=flips,gained=list(map(sorted,gains)),
                lost=list(map(sorted,losses)),newWrong=new_wrong)


def risks(rows, arm):
    comparator = {(x["site"],x["model"],x["repeat"],x["key"]):x for x in rows if x["arm"]=="subject"}
    selected = [x for x in rows if x["arm"]==arm]
    new = [x for x in selected if x["wrong"] and
           not comparator[x["site"],x["model"],x["repeat"],x["key"]]["wrong"]]
    return dict(newWrong=[x["label"] for x in new],
                absentWrong=sum(x["wrong"] and x["kind"]==b.ABSENT for x in selected),
                missingWrong=sum(x["wrong"] and x["kind"] in (b.MISSING,b.NOFILE) for x in selected))


def absent(rows):
    return dict(paths=len(rows),wrong=sum(x["wrong"] for x in rows),
                declined=sum(x["choice"] == 0 for x in rows),
                noChoice=sum(x["choice"] is None for x in rows),
                violations=violations(rows))


def usage(rows):
    result = dict(continuations=previous.usage(rows))
    for label,stem,jobs in (
        ("proposals","q",[(j,*slot) for j in (1,2) for slot in e.schedule(j,e.GENERATED)]),
        ("rewrites","retry",{(x["repeat"],x["model"],x["key"],x["arm"])
                              for x in rows if x["method"]=="model"})):
        result[label] = dict(calls=len(jobs),tokens=sum(e.get(f"{stem}-{j}-{m}-{k}-{a}.json")["tokens"]
                                                       for j,m,k,a in jobs))
    return result


def report():
    all_rows = records()
    rows = [x for x in all_rows if x["kind"] != b.ABSENT]
    result = dict(usage=usage(all_rows))
    for a in e.ARMS:
        group = [x for x in rows if x["arm"] == a]
        require(len(group)==88)
        result[a] = dict(totals=counts(group),risks=risks(all_rows,a),transitions=previous.transitions(group),
                         absent=absent([x for x in all_rows if x["arm"]==a and x["kind"]==b.ABSENT]),
                         byPass=[counts([x for x in group if x["repeat"]==j]) for j in (1,2)])
        if a in e.HARD:
            require(not result[a]["totals"]["violations"] and not result[a]["absent"]["violations"])
    for s in b.BASE:
        for m in b.MODELS:
            group = [x for x in rows if x["site"]==s and x["model"]==m]
            out = {a:counts([x for x in group if x["arm"]==a]) for a in e.ARMS}
            for a in e.HARD:
                out["vs-"+a] = {f:compare(group,a,f) for f in ("firstRank","rank","supported")}
            result[s+"-"+m] = out
    return result


if __name__ == "__main__":
    print(json.dumps(report(),indent=2))

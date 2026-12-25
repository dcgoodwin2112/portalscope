"""Reuse paired decisions on the exact same requests and score only novel calls."""
import argparse
import json
from pathlib import Path
from tools import unseen_subject as source, unseen_report as prior

q,b,require,p = source.q,source.b,source.require,source.primary
ROOT = source.ROOT/"trials"
LIMIT = 896


class Extension:
    def __init__(self,live,archive):
        self.live,self.archive,self.data = live,archive,{}

    def use(self,stage,key,call):
        name = stage+"-"+q.digest(key)
        if name in self.archive:
            return self.archive[name]["value"]
        if name not in self.data:
            require(len(self.data)<LIMIT)
            if self.live:
                require(not (ROOT/(name+".json")).exists())
                value,tokens = call()
                q.save(ROOT,name,dict(value=value,tokens=tokens))
            item = q.get(ROOT,name)
            require(set(item)=={"value","tokens"} and type(item["tokens"]) is int and item["tokens"]>0)
            self.data[name] = item
        return self.data[name]["value"]


def extend(calls,r,choices,rankings,collection,counts):
    site,j,m,i = ctx = [r["site"],r["repeat"],r["model"],r["key"]]
    task,entries,files,partners,cited = collection
    task = task[i]
    original = r["results"]["semantic"]
    previous = r["misses"].get("model")
    word,term = choices[j,m,i]
    base = original["steps"]
    first = [z for z in base if z["slot"]==0]
    success = bool(first and first[0]["verdict"]=="accepted")
    natural,forced = original,previous
    if term!=r["terms"][1] and (not success or previous is not None):
        require(bool(term))
        ids = rankings[site,j][term]
        step = p.prev.evaluate(calls,ctx,task,term,ids,entries,files,counts,"original",False)
        key = step["proposed"]
        if key:
            step.update(p.review(task.question,entries[key],step["verdict"],"semantic"))
        partner = partners.get(i)
        step.update(competitorRank=ids.index(partner)+1 if partner in ids else None,slot=1,changed=True)
        selected = answer = None
        if step["verdict"]=="accepted":
            selected = key
            answer = p.prev.prior.answer(calls,ctx,task,step|dict(ids=ids),entries,files,cited[i],"original")
        grade = q.old.base.grade(task,selected,files,answer)
        details = {k:answer[k] for k in ("factual","fieldMatch","rowsMatch","cited")} if answer else {}
        result = dict(selected=selected,steps=[step],details=details,**grade)
        if previous is not None:
            forced = result
        if not success:
            natural = result | dict(steps=first+[step])
    return {k:r[k] for k in ("site","repeat","model","key","panel","absent","terms")} | dict(
        word=word,term=term,changed=term!=r["terms"][1],preserved=success,
        results=dict(original=original,chosen=natural),assigned=dict(original=previous,chosen=forced))


def seal():
    return dict(code=[b.snap.digest(Path(f).read_bytes()) for f in
                      (__file__,prior.__file__,prior.prior.__file__,prior.prior.paired.__file__)],
                archive=source.pin(),rankings=q.get(source.RANKS,"closed"),limit=LIMIT)


def collect(live=False):
    original,archive,_ = p.collect()
    choices,tokens = source.generate()
    rankings = source.verify()
    data = q.collection(live)
    counts = p.prev.p.first.frequencies(data[1])
    frozen = seal()
    if live:
        require(ROOT.resolve()==ROOT and not ROOT.exists())
        q.save(ROOT.parent.parent,"subject-study-started",frozen)
        ROOT.mkdir(mode=0o700)
    require(q.get(ROOT.parent.parent,"subject-study-started")==frozen)
    calls = Extension(live,archive)
    rows = [extend(calls,r,choices,rankings,data,counts) for r in original]
    require(len(rows)==224 and seal()==frozen and source.verify()==rankings)
    end = dict(inputs=frozen,results=q.digest(rows),calls=q.digest(calls.data))
    if live:
        require(q.collection(True)==data)
        q.save(ROOT,"closed",end)
    require(q.get(ROOT,"closed")==end)
    require({x.name for x in ROOT.iterdir()}=={"closed.json"}|{k+".json" for k in calls.data})
    return rows,dict(proposals=len(choices),proposalTokens=tokens,novel=len(calls.data),
                     novelTokens=sum(x["tokens"] for x in calls.data.values()))


def summarize(rows,assigned):
    targets = [r|dict(results=r["assigned"]) for r in rows if not r["absent"]] if assigned else rows
    require(len(targets)==(16 if assigned else 28))
    require(all(r['results'][name] is not None for name in ('original','chosen') for r in targets))
    exposed = [{r["key"] for r in targets if r["repeat"]==j and r["changed"]
                and (assigned or not r["preserved"])} for j in (1,2)]
    positive = [r for r in targets if not r["absent"]]
    absent = [r for r in targets if r["absent"]]
    return dict(eligible=len(targets),executed=sum(map(len,exposed)),
                repeated=sorted(exposed[0]&exposed[1]),enough=len(exposed[0]&exposed[1])>=2,
                positive={a:prior.prior.metrics(positive,a) for a in ("original","chosen")},
                absent={a:prior.prior.metrics(absent,a) for a in ("original","chosen")} if absent else {},
                effects=prior.prior.compare(positive,"original","chosen"),
                absentEffect=prior.prior.compare(absent,"original","chosen")["wrong"] if absent else None)


def report(rows,usage):
    result = dict(usage=usage)
    for panel in p.PANELS:
        result[panel] = {}
        for site in b.BASE:
            result[panel][site] = {}
            for model in b.MODELS:
                sub = [r for r in rows if (r["panel"],r["site"],r["model"])==(panel,site,model)]
                require(all(r["results"]["chosen"]==r["results"]["original"] for r in sub
                            if r["preserved"] or not r["changed"]))
                result[panel][site][model] = dict(invalid=sum(r["word"] is None for r in sub),
                    proposed=sum(r["changed"] for r in sub),native=summarize(sub,False),
                    assigned=summarize(sub,True))
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("score","verify","report"))
    parser.add_argument("--paths",action="store_true")
    args = parser.parse_args()
    rows,usage = collect(args.step=="score")
    data = report(rows,usage)
    if args.paths:
        data["paths"] = rows
    print(json.dumps(data if args.step=="report" else usage,indent=2))

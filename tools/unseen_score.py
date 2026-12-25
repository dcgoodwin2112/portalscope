"""Unfamiliar paired trials with separate fallback and malformed-verification controls."""
import argparse
from pathlib import Path

from tools import unseen_capture as capture, semantic_score as old

q, b, require = capture.q, capture.b, capture.require
prev, policy = old.prev, q.policy
ROOT = q.BASE/"trials"
CAP = 3900
ARMS = {
    "original":("none","model"), "semantic":("semantic","model"),
    "previous":("none","previous"), "priorBoth":("semantic","previous"),
    "subject":("none","revised"), "combined":("semantic","revised"),
    "explicit":("explicit","revised"),
}
METHODS = ("model","previous","revised")
PANELS = ("oblique","direct")


class Calls:
    def __init__(self, live):
        self.live, self.data = live, {}

    def use(self, stage, key, call):
        name = stage + "-" + q.digest(key)
        if name not in self.data:
            require(len(self.data) < CAP)
            if self.live:
                require(not (ROOT / (name+".json")).exists())
                value, cost = call()
                q.save(ROOT, name, dict(value=value, tokens=cost))
            item = q.get(ROOT, name)
            require(set(item) == {"tokens","value"} and type(item["tokens"]) is int and item["tokens"] > 0)
            self.data[name] = item
        return self.data[name]["value"]


def review(question,card,verdict,rule):
    require(rule in ("none","semantic","explicit"))
    result = old.review(question,card,verdict,"semantic" if rule=="explicit" else rule)
    if rule=="explicit" and result["verdict"]=="accepted" and policy.missing_subject(question,card):
        result.update(verdict="held",block="subject_unconfirmed")
    return result


def route(terms,question,method,attempt,assigned=False):
    first, usual = terms
    second = policy.fallback(question,first,usual,method)
    steps = []
    for slot,term in enumerate((first,second)):
        if not term or assigned and slot==0:
            continue
        step = attempt(term)
        steps.append(step | dict(slot=slot,changed=bool(slot and term!=usual)))
        if step["verdict"]=="accepted":
            break
    return steps


def controls(calls, ctx, task, partner, entries):
    if not partner:
        return []
    checks = []
    pair = [task.key,partner]
    for key in (pair if (ctx[1]+ctx[3])%2 else pair[::-1]):
        card = entries[key]
        fixed = prev.decision(calls,ctx,task.question,card,"original",True)
        checks.append(dict(match=key==task.key, proposed=key, fixed=fixed,
                           checks={rule:review(task.question,card,fixed,rule)
                                   for rule in ("none","explicit","semantic")}))
    return checks


def trial(calls,ctx,terms,task,orders,entries,files,counts,cited,partner):
    site,j,model,i = ctx
    require(len(terms)==2 and bool(partner)==bool(task.key))
    require(not partner or partner!=task.key and partner in files and task.key in files)

    def run(rule,method,assigned=False):
        def attempt(term):
            ids = orders[term]
            step = prev.evaluate(calls,ctx,task,term,ids,entries,files,counts,"original",False)
            key = step["proposed"]
            if key:
                step.update(review(task.question,entries[key],step["verdict"],rule))
            step["competitorRank"] = ids.index(partner)+1 if partner in ids else None
            return step

        steps = route(terms,task.question,method,attempt,assigned)
        selected = answer = None
        if steps and steps[-1]["verdict"]=="accepted":
            end = steps[-1] | dict(ids=orders[steps[-1]["term"]])
            selected = end["proposed"]
            answer = prev.prior.answer(calls,ctx,task,end,entries,files,cited,"original")
        outcome = q.old.base.grade(task,selected,files,answer)
        details = {k:answer[k] for k in ("factual","fieldMatch","rowsMatch","cited")} if answer else {}
        return dict(selected=selected,steps=steps,details=details,**outcome)

    results = {a:run(*ARMS[a]) for a in (ARMS if j==1 else reversed(ARMS))}
    misses = {m:run("semantic",m,True) for m in (METHODS if j==1 else reversed(METHODS))} if partner else {}
    return dict(site=site,repeat=j,model=model,key=i,absent=not task.key,
                panel=PANELS[i//14],terms=terms,subject=policy.subject(task.question),
                previous=policy.previous.subject(task.question),results=results,misses=misses,
                controls=controls(calls,ctx,task,partner,entries))


def seal():
    from tools import cms_confirm_report, coverage_report
    paths = [Path(__file__),Path(__file__).with_name("unseen_report.py"),
             Path(cms_confirm_report.__file__),Path(coverage_report.__file__),Path(prev.__file__),Path(old.__file__)]
    return dict(code=[b.snap.digest(f.read_bytes()) for f in paths],inputs=q.pin(),
                capture=capture.pin(), rankings=q.get(capture.ROOT,"closed"),limit=CAP)


def collect(live=False):
    orders = capture.verify()
    work, tokens = q.generate()
    tasks, entries, files, partners, cited = q.collection(live)
    for (site, j), ranking in orders.items():
        for model, i in q.schedule(j):
            terms = work[j,model,i]
            choices = [policy.fallback(tasks[i].question,*terms,m) for m in METHODS]
            require(all(t in ranking for t in [*terms,*choices] if t))
    counts = prev.p.first.frequencies(entries)
    frozen = seal()
    if live:
        require(ROOT.resolve() == ROOT and not ROOT.exists())
        q.save(ROOT.parent, ROOT.name+"-started", frozen)
        ROOT.mkdir(mode=0o700)
        q.save(ROOT, "plan", frozen)
    require(q.get(ROOT.parent, ROOT.name+"-started") == q.get(ROOT,"plan") == frozen)
    rows = []
    calls = Calls(live)
    for site, j in b.BLOCKS:
        for model, i in q.schedule(j):
            rows.append(trial(calls, [site,j,model,i], work[j,model,i], tasks[i], orders[site,j],
                              entries, files, counts, cited[i], partners.get(i)))
        if live:
            print(site, j, len(rows), "paths", len(calls.data), "calls", flush=True)
    require(len(rows) == 224 and seal() == frozen and orders == capture.verify())
    end = dict(inputs=frozen, results=q.digest(rows), calls=q.digest(calls.data))
    if live:
        require(q.collection(True) == (tasks, entries, files, partners, cited))
        q.save(ROOT, "closed", end)
    require(q.get(ROOT,"closed") == end)
    require({x.name for x in ROOT.iterdir()} == {"plan.json","closed.json"} | {k+".json" for k in calls.data})
    return rows, calls.data, tokens


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("score","verify"))
    rows, calls, tokens = collect(parser.parse_args().step == "score")
    print(len(rows), "paths", len(calls), "scoring calls", tokens, "query tokens")

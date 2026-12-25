"""Matched live decisions and sealed offline replay for the semantic recovery study."""
import argparse
from pathlib import Path
from tools import semantic_capture as capture, coverage_score as prev

q, b, require = capture.q, capture.b, capture.require
policy = q.policy
ROOT = q.BASE/"trials"
CAP = 2300
ARMS = {"original":("none",False), "semantic":("semantic",False),
        "subject":("none",True), "combined":("semantic",True), "blanket":("blanket",False)}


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


def review(question, card, verdict, rule):
    require(rule in ("none","semantic","blanket"))
    info = policy.assess(question,card)
    block = None
    if verdict=="accepted":
        if rule=="semantic" and info["hold"]:
            block = info["hold"][0]
        if rule=="blanket":
            block = policy.old.coverage(question,card)
    return dict(verdict="held" if block else verdict, block=block, evidence=info)


def route(terms, question, replace, attempt):
    first, usual = terms
    second = policy.fallback(question, first, usual) if replace else usual
    steps = []
    for slot, term in enumerate((first,second)):
        if not term:
            continue
        step = attempt(term)
        steps.append(step | dict(slot=slot, changed=bool(slot and second!=usual)))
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
                                   for rule in ("none","blanket","semantic")}))
    return checks


def trial(calls, ctx, terms, task, orders, entries, files, counts, cited, partner):
    site, j, model, i = ctx
    require(len(terms)==2 and bool(partner)==bool(task.key))
    require(not partner or partner!=task.key and partner in files and task.key in files)
    results = {}
    for arm in (ARMS if j==1 else reversed(ARMS)):
        rule, replace = ARMS[arm]

        def attempt(term):
            ids = orders[term]
            step = prev.evaluate(calls,ctx,task,term,ids,entries,files,counts,"original",False)
            key = step["proposed"]
            if key:
                step.update(review(task.question,entries[key],step["verdict"],rule))
            step["competitorRank"] = ids.index(partner)+1 if partner in ids else None
            return step

        steps = route(terms,task.question,replace,attempt)
        selected = answer = None
        if steps and steps[-1]["verdict"]=="accepted":
            end = steps[-1] | dict(ids=orders[steps[-1]["term"]])
            selected = end["proposed"]
            answer = prev.prior.answer(calls,ctx,task,end,entries,files,cited,"original")
        outcome = q.old.base.grade(task,selected,files,answer)
        results[arm] = dict(selected=selected,steps=steps,**outcome)
    return dict(site=site,repeat=j,model=model,key=i,absent=not task.key,
                panel="repeat" if i<14 else "fresh",terms=terms,subject=policy.subject(task.question),
                results=results,controls=controls(calls,ctx,task,partner,entries))


def seal():
    from tools import cms_confirm_report, coverage_report
    paths = [Path(__file__),Path(__file__).with_name("semantic_report.py"),
             Path(cms_confirm_report.__file__),Path(coverage_report.__file__),Path(prev.__file__)]
    return dict(code=[b.snap.digest(f.read_bytes()) for f in paths],inputs=q.pin(),
                capture=capture.pin(), rankings=q.get(capture.ROOT,"closed"),limit=CAP)


def collect(live=False):
    orders = capture.verify()
    work, tokens = q.generate()
    tasks, entries, files, partners, cited = q.collection(live)
    for (site, j), ranking in orders.items():
        for model, i in q.schedule(j):
            terms = work[j,model,i]
            word = policy.fallback(tasks[i].question,*terms)
            require(all(t in ranking for t in [*terms, word] if t))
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

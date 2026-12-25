"""Measure native coverage, single-verdict repair and matched order controls."""
import argparse
from pathlib import Path

from tools import coverage_queries as q, coverage_policy as policy

b, require, lab = q.b, q.require, q.lab
prior, p = q.old.base.prior, policy.baseline
ROOT = lab.ROOT / "trials"
CAP = 1800
ARMS = {
    "strict": (None, False, False),
    "original": ("original", False, False),
    "prompt": ("scoped", False, False),
    "rule": ("original", True, False),
    "combined": ("scoped", True, False),
    "search": ("scoped", True, True),
}
PROMPTS = {"original":p.control.repair("scope"), "scoped":policy.PROMPT}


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


def decision(calls, ctx, question, card, mode, forced=False):
    candidate = {k:card[k] for k in ("title","description")}
    if mode == "verify":
        prompt, tool, parser = p.control.SCOPE, p.control.prior.VERIFY, p.control.prior.decision
    else:
        prompt, tool, parser = PROMPTS[mode], p.control.REPAIR, p.control.repaired
    stage = ("forced_" if forced else "") + mode

    def ask():
        args, cost = b.ask(ctx[2], b.Task(question,"",""), prompt, tool, candidate=candidate)
        return parser(args), cost

    verdict = calls.use(stage, [ctx, question, candidate, prompt, tool], ask)
    require(verdict in ("accepted","uncertain","mismatch","invalid"))
    return verdict


def select(calls, ctx, task, term, ids, entries, files, assigned=False):
    if not ids:
        return None
    require(0 < len(ids) == len(set(ids)) <= 8)
    options = prior.sc.reader.cards(ids,entries,files)
    def ask():
        return prior.sc.reader.select(ctx[2], b.Task(task.question,"",""), term, options)
    choice = calls.use("order" if assigned else "select", [ctx, task.question, term, options], ask)
    require(choice is None or type(choice) is int and 0 <= choice <= len(ids))
    return choice


def evaluate(calls, ctx, task, term, ids, entries, files, counts, mode, screen):
    choice = select(calls, ctx, task, term, ids, entries, files)
    key = ids[choice-1] if choice else None
    step = dict(term=term, proposed=key, choice=choice, size=len(ids), targetRank=b.rank(ids, task),
                raw="skipped", fixed="skipped", verdict="skipped", block=None)
    if key:
        card = entries[key]
        raw = decision(calls, ctx, task.question, card, "verify")
        fixed = decision(calls, ctx, task.question, card, mode) if raw == "invalid" and mode else raw
        base = prior.evaluate("rescue", task, card, counts, dict(fixed=fixed), key in files)
        verdict = base["verdict"]
        reason = policy.coverage(task.question, card) if screen and verdict == "accepted" else None
        step.update(raw=raw, fixed=fixed, verdict="held" if reason else verdict, block=reason)
    return step


def route(terms, question, attempt, retry):
    steps = []
    for term in terms:
        if term:
            steps.append(attempt(term))
            if steps[-1]["verdict"] == "accepted":
                return steps, "unused"
    if not retry or not any(s["block"] for s in steps):
        return steps, "unused"
    word = p.keyword(question, terms)
    if not word:
        return steps, "no_new_term"
    extra = attempt(word)
    if extra["verdict"] == "accepted" and any(s["proposed"] == extra["proposed"] for s in steps):
        extra = extra | dict(verdict="held", block="previous")
    return steps + [extra], extra["verdict"]


def paired_controls(calls, ctx, task, competitor, entries, files):
    left, right = task.key, competitor
    require(left != right and left in files and right in files)
    orders, controls = {}, []
    reverse = (ctx[1] + ctx[3]) % 2
    for match in ((True,False) if reverse else (False,True)):
        ids = [left,right] if match else [right,left]
        n = select(calls,ctx,task,"hospital",ids,entries,files,True)
        orders["rightFirst" if match else "wrongFirst"] = dict(choice=n, right=bool(n and ids[n-1]==left),
                                                               wrong=bool(n and ids[n-1]==right))
        card = entries[ids[0]]
        checks = {}
        for mode in (PROMPTS if ctx[1] == 1 else reversed(PROMPTS)):
            checks[mode] = decision(calls,ctx,task.question,card,mode,True)
        admission = {a:policy.admissible(task.question,card,checks[m],rule)
                     for a,(m,rule,extra) in ARMS.items() if m and not extra}
        controls.append(dict(match=match, proposed=ids[0], check=checks,
                             reason=policy.coverage(task.question,card), admitted=admission))
    return controls, orders


def trial(calls, ctx, terms, task, orders, entries, files, counts, cited, partner):
    site, j, model, i = ctx
    require(len(terms) == 2 and bool(partner) == bool(task.key))
    results = {}
    for arm in (ARMS if j == 1 else reversed(ARMS)):
        mode, screen, retry = ARMS[arm]

        def attempt(term):
            return evaluate(calls, ctx, task, term, orders[term], entries, files, counts, mode, screen)

        steps, status = route(terms, task.question, attempt, retry)
        selected = answer = None
        if steps and steps[-1]["verdict"] == "accepted":
            end = steps[-1] | dict(ids=orders[steps[-1]["term"]])
            selected = end["proposed"]
            answer = prior.answer(calls, ctx, task, end, entries, files, cited, "original")
        for step in steps:
            ids = orders[step["term"]]
            step["competitorRank"] = ids.index(partner)+1 if partner in ids else None
        outcome = q.old.base.grade(task, selected, files, answer)
        results[arm] = dict(selected=selected, steps=steps, extra=status, **outcome)

    controls, pairs = paired_controls(calls,ctx,task,partner,entries,files) if partner else ([],{})
    return dict(site=site, repeat=j, model=model, key=i, absent=not task.key,
                terms=terms, results=results, controls=controls, orders=pairs)


def seal():
    from tools import cms_confirm_report
    return dict(code=[b.snap.digest(f.read_bytes()) for f in
                      (Path(__file__), Path(__file__).with_name("coverage_report.py"),
                       Path(cms_confirm_report.__file__))], inputs=q.pin(),
                attempts=sorted(f.name for f in lab.RANKS.glob("attempt-*.json")),
                queries=q.get(q.ROOT,"closed"), rankings=q.get(lab.RANKS,"closed"), limit=CAP)


def collect(live=False):
    orders = lab.verify()
    work, tokens = q.generate()
    tasks, entries, files, partners, cited = q.collection(live)
    for (site, j), ranking in orders.items():
        for model, i in q.cases.schedule(j):
            terms = work[j,model,i]
            word = p.keyword(tasks[i].question, terms)
            require(all(t in ranking for t in [*terms, word] if t))
    counts = p.first.frequencies(entries)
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
        for model, i in q.cases.schedule(j):
            rows.append(trial(calls, [site,j,model,i], work[j,model,i], tasks[i], orders[site,j],
                              entries, files, counts, cited[i], partners.get(i)))
        if live:
            print(site, j, len(rows), "paths", len(calls.data), "calls", flush=True)
    require(len(rows) == 112 and seal() == frozen and orders == lab.verify())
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

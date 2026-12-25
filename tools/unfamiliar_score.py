"""Paired natural search and separate balanced forced-control trials."""
import argparse
import json
from pathlib import Path

from tools import unfamiliar_capture as cap

q, b, require = cap.q, cap.b, cap.require
p, prior = q.policy, q.base.prior
ROOT = cap.lab.ROOT / "trials"
LIMIT = 1500
ARMS = ("strict", "repair", "hold", "repair_hold", "search", "repair_search")


class Calls:
    def __init__(self, live):
        self.live, self.data = live, {}

    def use(self, stage, key, call):
        name = stage + "-" + q.digest(key)
        if name not in self.data:
            require(len(self.data) < LIMIT)
            if self.live:
                require(not (ROOT / (name+".json")).exists())
                value, cost = call()
                q.save(ROOT, name, dict(value=value, tokens=cost))
            record = q.get(ROOT, name)
            require(set(record) == {"value","tokens"} and type(record["tokens"]) is int and record["tokens"] > 0)
            self.data[name] = record
        return self.data[name]["value"]


def forced_repair(calls, ctx, question, card):
    candidate = {k:card[k] for k in ("title", "description")}
    prompt = p.control.repair("scope")

    def request():
        args, cost = b.ask(ctx[2], b.Task(question, "", ""), prompt, p.control.REPAIR, candidate=candidate)
        return p.control.repaired(args), cost

    result = calls.use("forced", [ctx, question, candidate, prompt, p.control.REPAIR], request)
    require(result in ("accepted","mismatch","uncertain","invalid"))
    return result


def judge(task, raw, entries, files, counts, repair):
    if not raw["proposed"]:
        return raw
    value = raw["fixed"] if repair and raw["raw"] == "invalid" else raw["raw"]
    require(raw["raw"] == "invalid" or raw["raw"] == raw["fixed"])
    key = raw["proposed"]
    return prior.evaluate("rescue", task, entries[key], counts, raw | dict(fixed=value), key in files)


def route(terms, attempt):
    steps = []
    for term in terms:
        if term:
            steps.append(attempt(term))
            if steps[-1]["verdict"] == "accepted":
                break
    return steps


def extra(task, steps, attempt, entries, term):
    used = {s["term"].casefold() for s in steps if s["term"]}
    rejected = {s["proposed"] for s in steps}
    if not term or term.casefold() in used:
        return None, "skipped", False
    next_step = attempt(term)
    visible = bool(task.key and task.key in next_step["ids"])
    chosen = next_step["proposed"]
    if not chosen:
        return None, "empty" if not next_step["ids"] else (
            "invalid_choice" if next_step["choice"] is None else "declined"), visible
    if next_step["verdict"] != "accepted":
        return None, next_step["verdict"], visible
    if chosen in rejected or not p.eligible(task.question, entries[chosen]):
        return None, "held", visible
    return next_step, "accepted", visible


def held(task, end, entries):
    return bool(end and p.conflict(task.question, entries[end["proposed"]]))


def profile(task, step, entries):
    return dict(term=step["term"], size=len(step["ids"]), visible=bool(task.key and task.key in step["ids"]),
                proposed=step["proposed"], raw=step["raw"], fixed=step["fixed"], verdict=step["verdict"],
                right=bool(step["proposed"] and step["proposed"] == task.key),
                invalidChoice=bool(step["ids"] and step["choice"] is None))


def trial(calls, ctx, terms, task, orders, entries, files, counts, cited, partner):
    site, j, model, i = ctx
    require(len(terms) == 2 and bool(partner) == bool(task.key))
    require(not partner or partner in entries and task.key in entries and partner != task.key
            and task.key in files and partner in files)

    def attempt(term, repair):
        require(term in orders)
        proposal = prior.previous.attempt(calls, ctx, task, "check", term, orders[term],
                                          entries, files, counts, "outcome")
        return judge(task, proposal, entries, files, counts, repair)

    def score(step):
        selected = step["proposed"] if step else None
        answer = prior.answer(calls, ctx, task, step, entries, files, cited, "original") if step else None
        outcome = q.base.grade(task, selected, files, answer)
        return dict(selected=selected, **outcome)

    result, histories = {}, {}
    for repair in ((False, True) if j == 1 else (True, False)):
        def choose(term):
            return attempt(term, repair)
        steps = route(terms, choose)
        end = steps[-1] if steps and steps[-1]["verdict"] == "accepted" else None
        name = "repair" if repair else "strict"
        histories[name] = [profile(task, x, entries) for x in steps]
        result[name] = score(end)
        flag = held(task, end, entries)
        prefix = "repair_" if repair else ""
        result[prefix+"hold"] = score(None if flag else end)
        status, visible = "unflagged", False
        word, final = None, end
        if flag:
            word = p.keyword(task.question, [x["term"] for x in steps])
            final, status, visible = extra(task, steps, choose, entries, word)
        result[prefix+"search"] = score(final) | dict(status=status, visible=visible, term=word)

    controls = []
    if partner:
        for key in ((task.key,partner) if (j+i)%2 else (partner,task.key)):
            card = entries[key]
            verdict = forced_repair(calls, ctx, task.question, card)
            initial = dict(term=None, proposed=key)
            flag = held(task, initial, entries)
            # Two independent interventions on the same card, never a sequential route.
            # The malformed-only diagnostic has its own verdict and admission grade.
            admitted = verdict == "accepted"
            control = dict(match=key == task.key, proposed=key, flagged=flag, repair=verdict,
                           repairAccepted=admitted, repairRight=admitted and key == task.key,
                           repairWrong=admitted and key != task.key,
                           screened=admitted and p.eligible(task.question, card))
            # Separately assign an accepted source. Unflagged choices have no new answer.
            # The prior synthetic invalid verdict plays no role in this counterfactual.
            # Both search methods use the same normal verification with malformed-only repair.
            for method in (("keyword","fallback") if j == 1 else ("fallback","keyword")):
                word = p.keyword(task.question, []) if method == "keyword" else terms[1]
                if flag:
                    final, status, visible = extra(task, [initial], lambda t:attempt(t, True), entries, word)
                    control[method] = score(final) | dict(status=status, visible=visible, term=word)
                else:
                    control[method] = dict(status="unflagged", visible=False, term=None, selected=key,
                                           right=key == task.key, wrong=key != task.key, supported=None)
            controls.append(control)

    return dict(site=site, repeat=j, model=model, key=i, absent=not task.key,
                terms=terms, history=histories, results=result, controls=controls)


def seal():
    attempts = sorted(cap.ROOT.glob("attempt-*.json"))
    require(len(attempts) == 2 and all(sum(f.name.startswith("attempt-"+site+"-")
                                         for f in attempts) == 1 for site in b.BASE))
    require(all(q.get(cap.ROOT, f.stem) == dict(plan=cap.pin(), install=True) for f in attempts))
    return dict(code=b.snap.digest(Path(__file__).read_bytes()), inputs=cap.pin(),
                attempts=[f.name for f in attempts],
                rankings=q.get(cap.ROOT,"closed"), limit=LIMIT)


def collect(live=False):
    orders = cap.verify()
    work, tokens = q.generate()
    tasks, entries, files, partners, cited = q.collection(live)
    counts = p.first.frequencies(entries)
    frozen = seal()
    if live:
        require(ROOT.resolve() == ROOT)
        ROOT.mkdir(mode=0o700)
        q.save(ROOT, "plan", frozen)
    require(q.get(ROOT,"plan") == frozen)
    rows = []
    calls = Calls(live)
    for site, j in b.BLOCKS:
        for model, i in q.cases.schedule(j):
            rows.append(trial(calls, [site,j,model,i], work[j,model,i], tasks[i], orders[site,j],
                              entries, files, counts, cited[i], partners.get(i)))
        if live:
            print(site, j, len(rows), "paths", len(calls.data), "calls", flush=True)
    require(len(rows) == 80 and seal() == frozen and orders == cap.verify())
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

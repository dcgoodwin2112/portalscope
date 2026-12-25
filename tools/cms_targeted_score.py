"""Paired safeguards on identical model decisions and fresh indexed searches."""
import argparse
import random
from tools import cms_targeted_capture as capture, cms_targeted_panel as panel

q, b, require, digest = capture.q, capture.b, capture.require, capture.digest
previous, policy, sc = capture.previous, q.policy, q.base.prior.sc


class Calls:
    """Exclusive normalized values, checked again on replay without making calls."""
    def __init__(self, live):
        self.live = live
        self.data = {}

    def use(self, stage, key, call):
        name = stage + "-" + digest(key)
        if name not in self.data:
            if self.live:
                value, tokens = call()
                q.save(name, dict(value=value, tokens=tokens))
            record = q.get(name)
            require(set(record) == {"value","tokens"} and type(record["tokens"]) is int and record["tokens"] > 0)
            self.data[name] = record
        return self.data[name]["value"]


def evaluate(arm, task, card, counts, checked):
    decision, reason = policy.decide(arm, task.question, card, counts, checked["fixed"])
    return checked | dict(verdict=decision, reason=reason)


def trial(calls, context, terms, orders, cards, entries, files, cited, counts, arm):
    site, j, model, k = context
    task = q.TASKS[k]
    first, broad = terms

    def step(name, term):
        checked = previous.attempt(calls, context, task, name, term, orders[term] if term else [],
                                   cards, files, counts, "outcome")
        if not checked["proposed"]:
            return checked
        source = cards[checked["proposed"]]
        card = {key:source[key] for key in ("title","description")}
        return evaluate(arm, task, card, counts, checked)

    steps = [step("first", first)] if first or not broad else [step("final", broad)]
    alternate, cause = broad, "ineligible"
    start = steps[0]
    if first and start["verdict"] != "accepted":
        if arm == "targeted":
            source = cards.get(start["proposed"])
            card = {key:source[key] for key in ("title","description")} if source else None
            alternate, cause = policy.retry(task.question, card, first, broad)
        if alternate:
            steps.append(step("final", alternate))

    end = steps[-1]
    selected = end["proposed"] if end["verdict"] == "accepted" else None
    grade = dict.fromkeys(sc.reader.FIELDS, False)
    if selected:
        path = dict(first=dict(query=end["term"]), retry=None, final=end["ids"])
        grade = sc.answer(calls, context, model, task, selected, path, entries, files, cited)
    kind = task.expected if task.expected in (b.MISSING, b.NOFILE, b.ABSENT) else "numeric"
    if kind == b.ABSENT:
        grade["supported"] = None
    return dict(site=site, repeat=j, model=model, key=k, arm=arm, kind=kind,
                initial=first, broad=broad, alternate=alternate, cause=cause, history=steps,
                selected=selected, right=bool(selected and selected == task.key),
                wrong=bool(selected and selected != task.key),
                firstRank=b.rank(orders.get(first, []), task), rank=b.rank(end["ids"], task), **grade)


def diagnostic(calls, counts):
    jobs = [(m, k, task, case, card) for k, task, cards in panel.challenges()
            for case, card in cards.items() for m in b.MODELS]
    random.Random(21121858).shuffle(jobs)
    for j in (1, 2):
        for m, k, task, case, card in jobs if j == 1 else reversed(jobs):
            context = ["panel", j, m, k]
            checked = policy.old.first.verify(calls, context, m, task, card, counts, False)
            for arm in policy.ARMS:
                result = evaluate(arm, task, card, counts, checked)
                yield dict(repeat=j, model=m, key=k, case=case, arm=arm, **result)


def collect(live=False):
    entries, files, keys = q.verified(live)
    cards = q.base.t.old.policy.descriptions(entries, files)
    counts = policy.old.first.frequencies(cards)
    pin = capture.seal(entries)
    require(pin == q.get("captured"))
    if live:
        q.save("scoring", pin)
    require(q.get("scoring") == pin)
    calls = Calls(live)
    rows = []
    for site, j in b.BLOCKS:
        orders = q.get(f"{site}-{j}")
        for i, (m, k) in enumerate(q.schedule(j), 1):
            terms = q.pair(j, m, k)[:2]
            for arm in policy.ARMS if j == 1 else reversed(policy.ARMS):
                rows.append(trial(calls, [site, j, m, k], terms, orders, cards,
                                  entries, files, keys[k], counts, arm))
            if live and not i % 16:
                print(site, j, i, "of 64,", len(calls.data), "calls", flush=True)
    tests = list(diagnostic(calls, counts))
    require(len(rows) == 1280 and len(tests) == 640 and capture.seal(entries) == pin)
    closure = dict(inputs=pin, calls=digest(calls.data), results=digest([rows, tests]))
    if live:
        q.verified(True)
        q.save("closed", closure)
    require(q.get("closed") == closure)
    return rows, tests, calls.data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("score", "verify"))
    rows, tests, data = collect(parser.parse_args().step == "score")
    print(len(rows), "paths,", len(tests), "panel paths,", len(data), "downstream calls")

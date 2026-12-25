"""Paired safeguards on identical model decisions and fresh indexed searches."""
import argparse
import random
from tools import cms_outcome_capture as capture, cms_outcome_panel as panel, cms_outcome_policy as policy

q, b, require, digest = capture.q, capture.b, capture.require, capture.digest
sc = q.prior.sc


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


def check(calls, context, task, card, counts, arm):
    model = context[2]
    check = policy.first.verify(calls, context, model, task, card, counts, False)
    verdict, reason = policy.apply(arm, task.question, card, counts, check["fixed"])
    return check | dict(verdict=verdict, reason=reason)


def attempt(calls, context, task, step, term, ids, cards, files, counts, arm):
    choice, key = None, None
    result = dict(raw="skipped", fixed="skipped", verdict="skipped", reason="none")
    if ids:
        require(bool(term))
        options = sc.reader.cards(ids, cards, files)
        require(len(options) == len(ids))
        choice = calls.use("select", [context, term, ids, options],
                           lambda: sc.reader.select(context[2], task, term, options))
        require(choice is None or type(choice) is int and 0 <= choice <= len(ids))
        if choice:
            key = ids[choice-1]
            result = check(calls, context, task, options[choice-1], counts, arm)
    return dict(step=step, term=term, ids=ids, choice=choice, proposed=key, **result)


def trial(calls, context, terms, orders, cards, entries, files, cited, counts, arm):
    site, j, model, k = context
    task = q.TASKS[k]
    first, last = terms
    def evaluate(step):
        term = first if step == "first" else last
        return attempt(calls, context, task, step, term, orders[term] if term else [],
                       cards, files, counts, arm)
    attempts = policy.first.route(first, last, evaluate, True)
    end = attempts[-1]
    selected = end["proposed"] if end["verdict"] == "accepted" else None
    grade = dict.fromkeys(sc.reader.FIELDS, False)
    if selected:
        path = dict(first=dict(query=end["term"]), retry=None, final=end["ids"])
        grade = sc.answer(calls, context, model, task, selected, path, entries, files, cited)
    kind = task.expected if task.expected in (b.MISSING, b.NOFILE, b.ABSENT) else "numeric"
    if kind == b.ABSENT:
        grade["supported"] = None
    return dict(site=site, repeat=j, model=model, key=k, arm=arm, kind=kind,
                initial=first, alternate=last, history=attempts, selected=selected,
                right=bool(selected and selected == task.key), wrong=bool(selected and selected != task.key),
                firstRank=b.rank(orders.get(first, []), task), rank=b.rank(end["ids"], task), **grade)


def diagnostic(calls, counts):
    jobs = [(m, k, task, case, card) for k, task, cards in panel.challenges()
            for case, card in cards.items() for m in b.MODELS]
    random.Random(21121807).shuffle(jobs)
    for j in (1, 2):
        for m, k, task, case, card in jobs if j == 1 else reversed(jobs):
            for arm in policy.ARMS:
                result = check(calls, ["panel", j, m, k], task, card, counts, arm)
                yield dict(repeat=j, model=m, key=k, case=case, arm=arm, **result)


def collect(live=False):
    entries, files, keys = q.verified(live)
    cards = q.t.old.policy.descriptions(entries, files)
    counts = policy.first.frequencies(cards)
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
    require(len(rows) == 1024 and len(tests) == 384 and capture.seal(entries) == pin)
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

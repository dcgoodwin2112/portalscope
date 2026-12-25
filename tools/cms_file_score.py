"""Paired safeguards on identical model decisions and fresh indexed searches."""
import argparse
import random
import re
from decimal import Decimal
from tools import cms_file_capture as capture, cms_file_panel as panel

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
                require(not (q.ROOT / (name + ".json")).exists())
                value, tokens = call()
                q.save(name, dict(value=value, tokens=tokens))
            record = q.get(name)
            require(set(record) == {"value","tokens"} and type(record["tokens"]) is int and record["tokens"] > 0)
            self.data[name] = record
        return self.data[name]["value"]


def evaluate(arm, task, card, counts, checked, present=False):
    decision, reason = policy.decide(arm, task.question, card, counts, checked["fixed"])
    link = policy.relation(task.question, card)
    if arm in ("guard","rescue") and decision == "accepted" and link == "family" and present:
        decision, reason = "uncertain", "family"
    return checked | dict(verdict=decision, reason=reason, relation=link)


def normalize(task, cited, selected, args):
    flags = b.grade(task, cited, selected, args)
    data = args if type(args) is dict else {}
    status = data.get("status")
    value = data.get("value")
    number = str(value) if (status == "value" and type(value) in (int,float,str)
                            and re.fullmatch(r"-?[0-9]{1,10}(?:\.[0-9]{1,10})?", str(value))) else None
    rows = data.get("rows")
    match = type(rows) is list and all(type(i) is int for i in rows) and sorted(rows) == cited
    return flags | dict(rowsMatch=match, fieldMatch=data.get("field") == task.field,
                        number=number, status=status if status in ("value", b.NOFILE, b.MISSING) else "invalid",
                        emptyValue=data.get("value") == "", emptyField=data.get("field") == "",
                        emptyRows=data.get("rows") == [])


def check_grade(grade, task, selected):
    keys = {"fieldMatch", "rowsMatch", "emptyValue", "emptyField", "emptyRows", *sc.reader.FIELDS}
    require(type(grade) is dict and set(grade) == keys | {"status","number"})
    require(all(type(grade[k]) is bool for k in keys))
    status = grade["status"]
    require(status in ("value", b.MISSING, b.NOFILE, "invalid"))
    require(not grade["contract"] or (status != "invalid" and grade["emptyValue"] == (status != "value")))
    number = grade["number"]
    require(number is None or (status == "value" and not grade["emptyValue"] and type(number) is str
                               and re.fullmatch(r"-?[0-9]{1,10}(?:\.[0-9]{1,10})?", number)))
    require(not grade["contract"] or status != "value" or number is not None)
    require(grade["cited"] == (grade["contract"] and selected == task.key
                               and grade["fieldMatch"] and grade["rowsMatch"]))
    require(grade["supported"] == (grade["cited"] and grade["factual"]))
    if task.expected in (b.NOFILE, b.MISSING):
        require(grade["factual"] == (selected == task.key and status == task.expected and grade["emptyValue"]))
    elif task.expected != b.ABSENT:
        require(grade["factual"] == (number is not None and Decimal(number) == Decimal(task.expected)))
    else:
        require(not grade["factual"])
    if task.expected == b.NOFILE:
        require(grade["cited"] == (grade["contract"] and selected == task.key
                                   and grade["emptyField"] and grade["emptyRows"]))


def answer(calls, context, task, end, entries, files, cited, prompt):
    require(prompt in policy.PROMPTS)
    selected = end["proposed"]
    require(end["verdict"] == "accepted" and selected in end["ids"])
    path = dict(first=dict(query=end["term"]), retry=None, final=end["ids"])
    evidence = sc.s.previous.old.View(entries, files, path).read(selected, task.state)
    require(evidence["file"] is (selected in files))
    original = sc.reader.cards([selected], entries, files)[0]
    del original["number"]

    def request():
        if prompt == "original":
            args, tokens = sc.reader.answer(context[2], task, original, evidence)
        else:
            args, tokens = b.ask(context[2], task, policy.EXPLICIT, b.ANSWER,
                                 dataset=original, evidence=evidence)
        return normalize(task, cited, selected, args), tokens

    key = [context, prompt, selected, digest([original, evidence])]
    grade = calls.use("answer", key, request)
    check_grade(grade, task, selected)
    return grade


def trial(calls, context, terms, orders, cards, entries, files, cited, counts, arm, reverse):
    site, j, model, k = context
    task = q.TASKS[k]
    first, broad = terms

    def step(name, term):
        checked = previous.attempt(calls, context, task, name, term, orders[term] if term else [],
                                   cards, files, counts, "outcome")
        if not checked["proposed"]:
            return checked | dict(relation="none")
        source = cards[checked["proposed"]]
        card = {key:source[key] for key in ("title","description")}
        return evaluate(arm, task, card, counts, checked, checked["proposed"] in files)

    steps = [step("first", first)] if first or not broad else [step("final", broad)]
    alternate, cause = broad, "standard"
    start = steps[0]
    if first and start["verdict"] != "accepted":
        source = cards.get(start["proposed"])
        card = {key:source[key] for key in ("title","description")} if source else None
        alternate, cause = policy.retry(arm, task.question, card, first, broad)
        if alternate:
            steps.append(step("final", alternate))

    end = steps[-1]
    selected = end["proposed"] if end["verdict"] == "accepted" else None
    kind = task.expected if task.expected in (b.MISSING, b.NOFILE, b.ABSENT) else "numeric"
    for prompt in reversed(policy.PROMPTS) if reverse else policy.PROMPTS:
        grade = dict.fromkeys(sc.reader.FIELDS, False) | dict(status="skipped", number=None, emptyValue=False,
                                                              emptyField=False, emptyRows=False)
        if selected:
            grade = answer(calls, context, task, end, entries, files, cited, prompt)
        if kind == b.ABSENT:
            grade = grade | dict(supported=None)
        yield dict(site=site, repeat=j, model=model, key=k, arm=arm, prompt=prompt, kind=kind,
                   initial=first, broad=broad, alternate=alternate, cause=cause, history=steps,
                   selected=selected, right=bool(selected and selected == task.key),
                   wrong=bool(selected and selected != task.key), file=selected in files if selected else None,
                   firstRank=b.rank(orders.get(first, []), task), rank=b.rank(end["ids"], task), **{k:v for k,v in grade.items() if k not in ("number","fieldMatch","rowsMatch")})


def diagnostic(calls, counts):
    jobs = [(m, k, task, case, card) for k, task, cards in panel.challenges()
            for case, card in cards.items() for m in b.MODELS]
    random.Random(21122002).shuffle(jobs)
    for j in (1, 2):
        for m, k, task, case, card in jobs if j == 1 else reversed(jobs):
            context = ["panel", j, m, k]
            checked = policy.prior.old.first.verify(calls, context, m, task, card, counts, False)
            for arm in policy.ARMS:
                result = evaluate(arm, task, card, counts, checked)
                present = evaluate(arm, task, card, counts, checked, True)
                yield dict(repeat=j, model=m, key=k, case=case, arm=arm,
                           withFile=present["verdict"], **result)


def collect(live=False):
    entries, files, keys = q.verified(live)
    cards = q.base.t.old.policy.descriptions(entries, files)
    counts = policy.prior.old.first.frequencies(cards)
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
                rows.extend(trial(calls, [site, j, m, k], terms, orders, cards,
                                  entries, files, keys[k], counts, arm, (q.schedule(1).index((m, k)) + j) % 2 == 0))
            if live and not i % 16:
                print(site, j, i, "of 64,", len(calls.data), "calls", flush=True)
    tests = list(diagnostic(calls, counts))
    require(len(rows) == 2048 and len(tests) == 768 and capture.seal(entries) == pin)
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

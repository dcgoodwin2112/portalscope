"""Recheck terminal proposals and replay one additional native keyword search."""
import argparse
import json
from pathlib import Path
import random

from tools import cms_notice_score as saved, cms_recheck_policy as policy, cms_recheck_panel as panel

prior, q, b, require, digest = saved.prior, saved.q, saved.b, saved.require, saved.digest
ROOT = b.lab.ROOT / "evidence-recheck" / "receipts"
CAP = 650


def put(name, record):
    with (ROOT / (name + ".json")).open("xb") as stream:
        stream.write(b.snap.encode(record))


def get(name):
    raw = b.snap.read_file(ROOT, name + ".json", 500000)
    return json.loads(raw, object_pairs_hook=b.snap.unique)


class Calls:
    def __init__(self, live):
        self.live = live
        self.data = {}

    def use(self, stage, key, call):
        name = stage + "-" + digest(key)
        if name not in self.data:
            require(len(self.data) < CAP)
            if self.live:
                require(not (ROOT / (name + ".json")).exists())
                value, tokens = call()
                put(name, dict(value=value, tokens=tokens))
            result = get(name)
            require(type(result) is dict and set(result) == {"value", "tokens"}
                    and type(result["tokens"]) is int and result["tokens"] > 0)
            self.data[name] = result
        return self.data[name]["value"]


def checks(calls, ctx, question, card):
    candidate = {k:card[k] for k in ("title", "description")}
    tool = policy.control.prior.VERIFY
    modes = [("repeat", policy.control.SCOPE), ("evidence", policy.EVIDENCE)]
    output = {}
    for mode, prompt in modes if ctx[1] == 1 else reversed(modes):
        def run():
            args, tokens = b.ask(ctx[2], b.Task(question, "", ""), prompt, tool, candidate=candidate)
            return policy.control.prior.decision(args), tokens
        value = calls.use(mode, [ctx, question, prompt, tool, candidate], run)
        require(value in ("accepted", "uncertain", "mismatch", "invalid"))
        output[mode] = value
    return output


def retry(calls, ctx, task, history, orders, cards, files, counts, route):
    term = policy.keyword(task.question, [x["term"] for x in history])
    if not term:
        return dict(status="no_new_term", term=None, visible=False), None
    require(term in orders)
    ids = orders[term]
    result = prior.previous.attempt(calls, ctx, task, "extra", term, ids, cards, files, counts, "outcome")
    selected = result["proposed"]
    if not ids:
        status = "empty"
    elif result["choice"] is None:
        status = "invalid_choice"
    elif not selected:
        status = "declined"
    else:
        verdict = prior.evaluate(route, task, cards[selected], counts, result, selected in files)
        status = verdict["verdict"]
        if status == "accepted" and (
                any(selected == step["proposed"] for step in history) or
                not policy.eligible(task.question, cards[selected])):
            status = "held"
    return (dict(status=status, term=term, visible=task.key in ids),
            result if status == "accepted" else None)


def grade(task, key, files, answer):
    right = bool(key and key == task.key)
    supported = bool(answer and answer["supported"])
    require(not supported or right)
    missing = bool(key and key not in files)
    return dict(right=right, wrong=bool(key and not right), supported=supported,
                reader=(right and task.expected == b.NOFILE) if missing else supported,
                fileless=missing, invalid=bool(answer and not answer["contract"]))


def trial(calls, row, orders, cards, entries, files, keys, counts):
    ctx = [row[k] for k in ("site", "repeat", "model", "key")]
    task, end = q.TASKS[row["key"]], row["history"][-1]
    verdict, proposed = end["verdict"], end["proposed"]
    require((proposed if verdict == "accepted" else None) == row["selected"])
    require(not proposed or proposed in end["ids"])
    require(verdict != "uncertain" or bool(proposed))
    card = cards[proposed] if proposed else None
    blocked = policy.conflict(task.question, card) if card else None
    allowed = bool(card and policy.eligible(task.question, card))
    check = checks(calls, ctx, task.question, card) if verdict == "uncertain" else {}
    search, alternative = None, None
    if verdict == "accepted" and blocked:
        search, alternative = retry(calls, ctx, task, row["history"], orders, cards, files, counts, row["arm"])
    decisions = policy.decide(verdict, blocked, allowed, check, alternative is not None)
    sources = {"original":end, "proposal":end | dict(verdict="accepted"), "replacement":alternative}
    results = {}
    for arm in policy.ARMS if ctx[1] == 1 else reversed(policy.ARMS):
        action = decisions[arm]
        final = sources[action] if action else None
        answer = prior.answer(calls, ctx, task, final, entries, files, keys[ctx[3]], "original") if final else None
        results[arm] = grade(task, final["proposed"] if final else None, files, answer)
    original = results["original"]
    require((original["right"], original["wrong"]) == (row["right"], row["wrong"]))
    return dict(site=ctx[0], repeat=ctx[1], model=ctx[2], key=ctx[3], kind=row["kind"],
                route=row["arm"], verdict=verdict, check=check, conflict=blocked, eligible=allowed,
                proposalRight=bool(proposed and proposed == task.key), search=search,
                previous=row["supported"], results=results)


def challenge(calls, model, j, i):
    question, title, description, match = panel.CASES[i]
    card = dict(title=title, description=description)
    observed = checks(calls, ["panel", j, model, i], question, card)
    allowed = policy.eligible(question, card)
    choices = policy.decide("uncertain", None, allowed, observed, False)
    return dict(model=model, repeat=j, case=i, match=match, check=observed,
                accepted={mode:bool(choices[mode]) for mode in policy.CHECKS})


def seal():
    deps = [__file__, panel.__file__, policy.__file__, policy.first.baseline.__file__,
            prior.previous.__file__, prior.capture.__file__, b.runtime.__file__,
            policy.files.prior.old.__file__, policy.files.prior.__file__]
    return dict(code=[b.snap.digest(Path(f).read_bytes()) for f in deps],
                inputs=saved.seal(), archive=saved.get("closed"), cap=CAP)


def collect(live=False):
    pin = seal()
    saved.collect()
    entries, files, keys = q.verified(live)
    source, _, _ = prior.collect()
    routes = [r for r in source if r["arm"] in ("rescue", "broad") and r["prompt"] == "original"]
    cards = q.base.t.old.policy.descriptions(entries, files)
    counts = policy.first.frequencies(cards)
    ranks = {(site, j):q.get(f"{site}-{j}") for site, j in b.BLOCKS}
    require(len(routes) == 512 and len(panel.CASES) == 16 and sum(t[3] for t in panel.CASES) == 8)
    if live:
        require(ROOT.resolve() == ROOT)
        ROOT.parent.mkdir(mode=0o700)
        ROOT.mkdir(mode=0o700)
        put("plan", pin)
    require(get("plan") == pin)
    calls = Calls(live)
    rows, probes = [], []
    for i, row in enumerate(routes, 1):
        orders = ranks[row["site"], row["repeat"]]
        rows.append(trial(calls, row, orders, cards, entries, files, keys, counts))
        if live and i % 128 == 0:
            print(i, "native paths,", len(calls.data), "calls", flush=True)
    jobs = [(m, k) for m in b.MODELS for k in range(len(panel.CASES))]
    random.Random(21122305).shuffle(jobs)
    for j in (1, 2):
        for model, i in jobs if j == 1 else reversed(jobs):
            probes.append(challenge(calls, model, j, i))
        if live:
            print("challenge pass", j, len(calls.data), "calls", flush=True)
    require(len(probes) == 64 and seal() == pin and prior.capture.seal(entries) == q.get("captured"))
    result = dict(inputs=pin, calls=digest(calls.data), results=digest([rows, probes]))
    if live:
        q.verified(True)
        put("closed", result)
    require(result == get("closed"))
    require({p.name for p in ROOT.iterdir()} ==
            {"plan.json", "closed.json"} | {name + ".json" for name in calls.data})
    return rows, probes, calls.data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("score", "verify"))
    records, probes, data = collect(parser.parse_args().step == "score")
    print(len(records), "native paths,", len(probes), "synthetic paths,", len(data), "calls")

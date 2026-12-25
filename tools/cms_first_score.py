"""Local paired replay on rechecked native first and terminal queries."""
import argparse
from pathlib import Path
import random

from tools import cms_first_capture as capture, cms_first_panel as panel, cms_first_policy as policy

sc, t, b = capture.previous, capture.t, capture.b
require, digest = capture.require, capture.digest
ARMS = ("fixed", "specific", "first", "both")


class Calls:
    """Share only identical stage inputs for this task, portal, model and pass."""
    def __init__(self, live):
        self.live = live
        self.data = {}

    def use(self, stage, key, call):
        name = stage + "-" + digest(key)
        if name not in self.data:
            if self.live:
                value, tokens = call()
                capture.save(name, dict(value=value, tokens=tokens))
            record = capture.get(name)
            require(set(record) == {"value", "tokens"} and type(record["tokens"]) is int and record["tokens"] > 0)
            self.data[name] = record
        return self.data[name]["value"]


def attempt(calls, job, cards, files, counts, strict, step):
    site, j, model, k, _, path, _ = job
    task = t.TASKS[k]
    context = [site, j, model, k]
    if step == "first":
        path = path | dict(final=path["ids"], retry=None)
    term = capture.terminal(path)
    ids = path["final"]
    options = sc.reader.cards(ids, cards, files)
    choice = None
    if ids:
        require(bool(term))
        choice = calls.use("select", [context, term, ids, options],
                           lambda: sc.reader.select(model, task, term, options))
        require(choice is None or type(choice) is int and 0 <= choice <= len(ids))
    check = dict(raw="skipped", fixed="skipped", verdict="skipped", reason="none")
    if choice:
        check = policy.verify(calls, context, model, task, options[choice-1], counts, strict)
    return dict(step=step, path=path, choice=choice, **check)


def result(calls, job, arm, steps, entries, files, keys):
    site, j, model, k, stage, original, reverse = job
    end = steps[-1]
    path, choice = end["path"], end["choice"]
    grade = {}
    if end["verdict"] == "accepted":
        require(bool(choice))
        key = path["final"][choice-1]
        grade = sc.answer(calls, [site, j, model, k], model, t.TASKS[k], key, path, entries, files, keys[k])
    matched = site, j, model, k, stage, path, reverse
    verdicts = dict(scope=end["raw"], combined=end["verdict"])
    row = sc.result(matched, choice, verdicts, grade, "combined", files)
    distinct = original["first"]["query"] != capture.terminal(original)
    history = []
    for a in steps:
        selected = a["path"]["final"][a["choice"]-1] if a["choice"] else None
        history.append(dict(step=a["step"], term=capture.terminal(a["path"]), proposed=selected,
                            raw=a["raw"], fixed=a["fixed"], verdict=a["verdict"], reason=a["reason"]))
    return row | dict(arm=arm, history=history, distinct=distinct,
                      finalRank=b.rank(original["final"], t.TASKS[k]),
                      early=distinct and end["step"] == "first" and row["verdict"] == "accepted",
                      fallback=len(steps) == 2, repairs=sum(a["raw"] == "invalid" for a in steps))


def trial(calls, job, cards, entries, files, keys, counts):
    path, reverse = job[-2:]
    first, last = path["first"]["query"], capture.terminal(path)
    for strict in (reverse, not reverse):
        def evaluate(step):
            return attempt(calls, job, cards, files, counts, strict, step)
        for adaptive in (job[1] == 2, job[1] != 2):
            steps = policy.route(first, last, evaluate, adaptive)
            arm = ARMS[int(strict) + 2 * int(adaptive)]
            yield result(calls, job, arm, steps, entries, files, keys)


def diagnostic(calls, cards, counts):
    jobs = [(m, k, i) for m in b.MODELS for k in panel.PANEL for i in range(3)]
    random.Random(122145).shuffle(jobs)
    for j in (1, 2):
        for n, (model, k, i) in enumerate(jobs if j == 1 else reversed(jobs)):
            task, other_level, other_topic = panel.PANEL[k]
            candidate = (task.key, other_level, other_topic)[i]
            for strict in (bool(n % 2), not n % 2):
                check = policy.verify(calls, ["panel", j, model, k], model, task, cards[candidate], counts, strict)
                yield dict(model=model, key=k, repeat=j, strict=strict, case=("right","level","topic")[i],
                           correct=check["verdict"] == ("accepted" if i == 0 else "mismatch"), **check)


def frozen(entries):
    require(capture.get("captured") == capture.seal(entries))
    return dict(inputs=capture.get("captured"), code=[b.snap.digest(Path(x).read_bytes())
                for x in (__file__, policy.__file__, panel.__file__)])


def collect(live=False):
    entries, files, keys = t.verified(live)
    cards = sc.s.policy.descriptions(entries, files)
    panel.validate(entries, files)
    for task in [*t.TASKS.values(), *(x[0] for x in panel.PANEL.values())]:
        require(policy.level(task.question) == ("State" if task.state else "National"))
    counts = policy.frequencies(cards)
    pins = frozen(entries)
    if live:
        capture.save("scoring", pins)
    require(capture.get("scoring") == pins)
    calls = Calls(live)
    rows = []
    for site, j in b.BLOCKS:
        paths = capture.cap.block(site, "edited", j, entries)["paths"]
        for i, (m, k) in enumerate(t.schedule(j)):
            job = (site, j, m, k, "edited", paths[m+"-"+k], bool(i % 2))
            rows.extend(trial(calls, job, cards, entries, files, keys, counts))
            if live and (i+1) % 16 == 0:
                print(site, j, i+1, "of 64,", len(calls.data), "calls", flush=True)
    tests = list(diagnostic(calls, cards, counts))
    require(len(rows) == 1024 and len(tests) == 192 and frozen(entries) == pins)
    end = dict(inputs=pins, calls=digest(calls.data), results=digest([rows, tests]))
    if live:
        t.verified(True)
        capture.save("closed", end)
    require(capture.get("closed") == end)
    return rows, tests, calls.data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("score", "verify"))
    rows, tests, data = collect(parser.parse_args().step == "score")
    print(len(rows), "paths,", len(tests), "panel checks,", len(data), "calls")

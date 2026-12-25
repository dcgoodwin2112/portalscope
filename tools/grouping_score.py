"""Matched grouping and verifier experiment. Verify and report without inference."""
import argparse
from pathlib import Path
import json

from tools import grouping_capture as capture

p, q, b = capture.previous, capture.q, capture.b
policy, require = capture.policy, capture.require
ROOT = capture.ROOT / "trials"
ARMS = {"semantic": (False, False), "grouping": (True, False),
        "verifier": (False, True), "combined": (True, True)}
LIMIT = 224 * 8  # per slot: selection, verification, one repair, answer


def trial(calls, ctx, terms, task, orders, entries, files, counts, cited):
    site, j, model, i = ctx
    require(len(terms) == 2)

    def run(groups, revised):
        def attempt(word):
            step = p.prev.evaluate(calls, ctx, task, word, orders[word], entries, files,
                                   counts, "original", False)
            key = step["proposed"]
            if key:
                base = p.prev.prior.evaluate("rescue", task, entries[key], counts, step, key in files)
                require(base["verdict"] == step["verdict"])
                step.update(policy.check(task.question, entries[key], files.get(key), step["fixed"],
                                         base, groups=groups, revised=revised))
                if not (groups or revised):
                    expected = p.review(task.question, entries[key], base["verdict"], "semantic")
                    require(step["verdict"] == expected["verdict"])
                require(step["verdict"] != "accepted" or step["fixed"] == "accepted")
            return step

        steps = p.route(terms, task.question, "model", attempt)
        selected = answer = None
        if steps and steps[-1]["verdict"] == "accepted":
            end = steps[-1]
            selected = end["proposed"]
            answer = p.prev.prior.answer(calls, ctx, task, end | {"ids": orders[end["term"]]},
                                         entries, files, cited, "original")
        grade = q.old.base.grade(task, selected, files, answer)
        number = bool(answer and answer["number"] is not None)
        veto = any(s["proposed"] == task.key and s["fixed"] == "accepted"
                   and s["verdict"] != "accepted" for s in steps) if task.key else False
        initial = bool(task.key and steps and steps[0]["slot"] == 0
                       and steps[0]["proposed"] == task.key and steps[0]["verdict"] == "accepted")
        return dict(steps=steps, selected=selected, number=number, firstRight=initial,
                    veto=veto, vetoLoss=veto and not grade["right"],
                    unsupported=number and not grade["supported"],
                    status=answer["status"] if answer else "no_read", **grade)

    results = {a: run(*ARMS[a]) for a in (ARMS if j == 1 else reversed(ARMS))}
    return dict(site=site, model=model, key=i, repeat=j, absent=not task.key, results=results)


def seal():
    return dict(protocol=capture.pin(), rankings=q.get(capture.RANKS, "closed"),
                score=b.snap.digest(Path(__file__).read_bytes()), limit=LIMIT)


def collect(live=False):
    orders = capture.verified()
    work, tokens = capture.queries()
    tasks, entries, files, partners, cited = q.collection(live)
    counts = p.prev.p.first.frequencies(entries)
    frozen = seal()
    require(ROOT.resolve() == ROOT)
    if live:
        q.save(ROOT.parent, "started", frozen)
        ROOT.mkdir(mode=0o700)
        q.save(ROOT, "plan", frozen)
    require(q.get(ROOT.parent, "started") == q.get(ROOT, "plan") == frozen)
    calls, rows = p.Calls(live), []
    with q.lab.prior.settings(p, ROOT=ROOT, CAP=LIMIT):
        for site, j in b.BLOCKS:
            for model, i in q.schedule(j):
                rows.append(trial(calls, [site, j, model, i], work[j, model, i], tasks[i],
                                  orders[site, j], entries, files, counts, cited[i]))
            if live:
                print(site, j, len(rows), "starts", len(calls.data), "calls", flush=True)
    require(len(rows) == 224 and seal() == frozen and orders == capture.verified())
    end = dict(inputs=frozen, results=q.digest(rows), calls=q.digest(calls.data))
    if live:
        require(q.collection(True) == (tasks, entries, files, partners, cited))
        q.save(ROOT, "closed", end)
    require(q.get(ROOT, "closed") == end)
    require({x.name for x in ROOT.iterdir()} == {"plan.json", "closed.json"}
            | {k+".json" for k in calls.data})
    return rows, calls.data, tokens


def summary(rows):
    positive = [r for r in rows if not r["absent"]]
    absent = [r for r in rows if r["absent"]]
    require(len(positive) == 16 and len(absent) == 12)
    totals = {}
    for arm in ARMS:
        out = {field: sum(r["results"][arm][field] for r in positive)
               for field in ("supported", "right", "firstRight", "veto", "vetoLoss")}
        out.update({field: sum(r["results"][arm][field] for r in absent)
                    for field in ("wrong", "unsupported")})
        out.update({"positive_" + field: sum(r["results"][arm][field] for r in positive)
                    for field in ("wrong", "unsupported")})
        steps = [s for r in rows for s in r["results"][arm]["steps"]]
        out["repairs"] = sum(s["raw"] == "invalid" for s in steps)
        out["malformed"] = sum(s["fixed"] == "invalid" for s in steps)
        out["changes"] = {}
        for field in ("supported", "wrong", "unsupported", "firstRight", "vetoLoss"):
            out["changes"][field] = {
                label: sorted(r["key"] for r in rows if r["results"][arm][field] == value
                              and r["results"]["semantic"][field] != value)
                for label, value in (("added", True), ("removed", False))}
        totals[arm] = out
    return totals


def report(rows, calls, tokens):
    expected = {(s, j, m, i) for s in b.BASE for j in (1, 2) for m in b.MODELS for i in range(28)}
    require(len(rows) == 224 and {(r["site"], r["repeat"], r["model"], r["key"]) for r in rows} == expected)
    return dict(queryCalls=224, queryTokens=tokens, scoreCalls=len(calls),
                scoreTokens=sum(c["tokens"] for c in calls.values()),
                cohorts=[dict(site=s, repeat=j, model=m,
                              arms=summary([r for r in rows if (r["site"], r["repeat"], r["model"]) == (s, j, m)]))
                         for s, j in b.BLOCKS for m in b.MODELS])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("score", "verify", "report"))
    parser.add_argument("--paths", action="store_true", help="Include private proposal details in report")
    args = parser.parse_args()
    rows, calls, tokens = collect(args.step == "score")
    data = report(rows, calls, tokens)
    if args.step == "report":
        if args.paths:
            data["paths"] = rows
        print(json.dumps(data, indent=2))
    else:
        print(len(rows), "matched starts", len(calls), "scoring calls", tokens, "query tokens")

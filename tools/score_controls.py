"""Post-study controls on the exact published-score windows. No change to the original runs."""
import argparse
import json
from pathlib import Path
from tools import verification_study as s

q, require, cases = s.q, s.require, s.cases
ROOT = s.ROOT / "order"
CAP = 384


def order(ctx):
    _, site, repeat, model, i = ctx
    flips = [False, True] if i < 8 else [False]
    bit = (site == "ckan") + (model == "oss")
    if (i + bit) % 2:
        flips.reverse()
    arms = []
    for flip in flips:
        formats = ["schema", "plain"]
        if (i // 2 + bit + flip) % 2:
            formats.reverse()
        arms.extend((flip, mode) for mode in formats)
    return arms if repeat == 1 else arms[::-1]


def reverse(task, key):
    require(key is not None)
    return task | dict(labels=task["labels"][::-1]), key | dict(values=key["values"][::-1], rows=key["rows"][::-1])


def describe(pick, key):
    if not key or pick["status"] != "selected":
        return False
    decimal = s.checks.Decimal
    values = list(map(decimal, pick["values"]))
    return values == list(map(decimal, reversed(key["values"]))) and values != values[::-1]


def trial(calls, ctx, rows, previous):
    _, site, j, model, i = ctx
    task, key = cases.score_task(i)
    original = cases.score_message(task, rows)
    results = []
    parse = s.checks.parse
    schema = s.checks.response_format

    def diagnostic(reply, headers):
        item = parse(reply, headers)
        return item | dict(fence=item["strict"]["status"] == "invalid" and "```" in reply.text)

    for position, (flip, mode) in enumerate(order(ctx), 1):
        current, truth = reverse(task, key) if flip else (task, key)
        data = cases.score_message(current, rows)
        require(data["records"] == original["records"])
        # Reuse the exact scoring adapter in this single-process CLI. Scope both
        # overrides to one request, including on exceptions and read-only replay.
        fmt = schema if mode == "schema" else (lambda *args: None)
        with s.prior.lab.base.settings(s.checks, response_format=fmt, parse=diagnostic):
            reply = s.request(calls, [*ctx, flip, mode], "score", data)
        require(type(reply["fence"]) is bool)
        repeated = None
        if not flip and mode == "schema":
            require(reply["request"] == previous["request"])
            repeated = reply["strict"] == previous["strict"]
        pick = reply["strict"]
        result = s.checks.grade_score(current, rows, pick, truth)
        aligned = truth["rows"][0] < truth["rows"][1] if truth else None
        results.append(dict(site=site, repeat=j, model=model, case=i+1, flip=flip, mode=mode,
                            position=position, aligned=aligned, repeated=repeated, reply=reply,
                            swapped=describe(pick, truth), **result))
    return results


def contrast(paths, by_order):
    results = []
    for site, j in s.b.BLOCKS:
        pool = [x for x in paths if (x["site"], x["repeat"]) == (site, j)]
        if by_order:
            pair = {(x["case"], x["aligned"]):x for x in pool if x["mode"] == "schema"}
        else:
            pair = {(x["case"], x["mode"] == "plain"):x for x in pool if not x["flip"]}
        require(len(pair) == 16)
        def better(flag):
            return [i for i in range(1, 9) if pair[i,flag]["supported"] and not pair[i,not flag]["supported"]]
        results.append(dict(site=site, repeat=j, added=better(True), lost=better(False)))
    return results


def report(paths):
    require(len(paths) == CAP)
    out = []
    for model in s.b.MODELS:
        group = [x for x in paths if x["model"] == model]
        positive = [x for x in group if x["case"] <= 8]
        summary = []
        for mode in ("plain", "schema"):
            for subset, test, n in (("original", lambda x:not x["flip"] and x["case"] <= 8,32),
                                    ("reversed", lambda x:x["flip"],32),
                                    ("aligned", lambda x:x["aligned"] is True,32),
                                    ("opposing", lambda x:x["aligned"] is False,32),
                                    ("incomplete", lambda x:x["case"] > 8,32)):
                rows = [x for x in group if x["mode"] == mode and test(x)]
                require(len(rows) == n)
                summary.append(dict(mode=mode, subset=subset, n=n, fenced=sum(x["reply"]["fence"] for x in rows),
                                    **{k:sum(x[k] for x in rows) for k in
                                       ("supported","factual","swapped","wrong","invalid","declined","falseRelease","falseHold")}))
        cells = contrast(positive, model == "gemma")
        safe = not any(x["falseRelease"] or x["falseHold"] for x in group)
        repeated = [x for x in group if x["repeated"] is not None]
        require(len(repeated) == 64)
        out.append(dict(model=model, totals=summary, sameProjection=sum(x["repeated"] for x in repeated),
                        comparison="file order vs opposing" if model=="gemma" else "plain vs schema",
                        cells=cells, passed=safe and all(c["added"] and not c["lost"] for c in cells)))
    return dict(calls=len(paths), tokens=sum(x["reply"]["tokens"] for x in paths),
                truncated=sum(x["reply"]["reason"]=="truncated" for x in paths), results=out)


def collect(live=False):
    prior, _ = s.collect("scores")
    archive = {(x["site"], x["repeat"], x["model"], x["case"]-1):x["replies"]["score"] for x in prior}
    source, _ = s.inputs("scores")

    def pin(data):
        return dict(original=s.pin("scores",data,{}), closed=q.digest(q.get(s.ROOT/"scores","closed")),
                    code=s.b.snap.digest(Path(__file__).read_bytes()), cap=CAP)

    frozen = pin(source)
    require(ROOT.resolve() == ROOT)
    if live:
        q.old.generator.pins()
        ROOT.mkdir(mode=0o700)
        q.save(ROOT,"plan",frozen)
    require(q.get(ROOT,"plan") == frozen)
    paths = []
    with s.prior.lab.base.settings(s.store, ROOT=ROOT, CAP=CAP):
        calls = s.store.Calls(live)
        for site,j in s.b.BLOCKS:
            for panel,model,i in s.schedule("scores",site,j,{}):
                ctx = [panel,site,j,model,i]
                paths.extend(trial(calls,ctx,source[site],archive[site,j,model,i]))
            if live:
                require(pin(s.inputs("scores")[0]) == frozen)
                q.old.generator.pins()
                print(site,j,len(paths),"calls",flush=True)
    require(len(calls.data) == CAP)
    result = report(paths)
    require(result["tokens"] == sum(x["tokens"] for x in calls.data.values()))
    closed = dict(plan=q.digest(frozen),paths=q.digest(paths),report=q.digest(result),calls=q.digest(calls.data))
    if live:
        q.save(ROOT,"closed",closed)
    require(q.get(ROOT,"closed") == closed)
    require({p.name for p in ROOT.iterdir()} == {"plan.json","closed.json"} | {k+".json" for k in calls.data})
    return paths, result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("step", choices=("score","verify","report","paths"))
    step = p.parse_args().step
    paths, result = collect(step == "score")
    if step in ("report","paths"):
        print(json.dumps(result | (dict(paths=paths) if step == "paths" else {}),indent=2))
    else:
        print(result["calls"],"calls",result["tokens"],"tokens")

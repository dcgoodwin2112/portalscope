"""Matched verification studies on immutable local DKAN and CKAN publications."""
import argparse
import json
from pathlib import Path
import random
import re
import time

from tools import verification_cases as cases, verification_checks as checks

prior, b, q, require = cases.prior, cases.b, cases.q, cases.require
store = prior.archive.previous.flat.p
ROOT = prior.lab.ROOT.parent / "verification-close"
LIMIT = {"citations": 456, "scores": 128}


def inputs(study):
    require(study in LIMIT)
    prior.lab.verify()
    if study == "scores":
        table = q.old.generator.verified()[1][cases.SCORES]
        return {site:cases.score_rows(cases.published(site, cases.SCORES, table)) for site in b.BASE}, {}
    saved = cases.natural(prior.collect()[0])
    tasks, cards, tables, keys = prior.lab.cases.cases()
    source = {}
    for site in b.BASE:
        source[site] = [(t.question, cards[t.key], cases.published(site, t.key, tables[t.key]), keys[i])
                        for i, t in sorted(tasks.items())]
    return source, saved


def pin(study, source, saved):
    paths = [__file__, cases.__file__, checks.__file__, prior.__file__, prior.reader.__file__,
             prior.reader.check.__file__, prior.reader.check.prior.__file__,
             prior.reader.reader.prior.__file__, prior.archive.previous.flat.__file__,
             prior.archive.previous.prior.__file__, prior.reader.reader.prior.old.__file__,
             prior.reader.reader.__file__, prior.lab.cases.__file__, b.__file__, q.__file__,
             store.__file__, b.api.__file__, b.runtime.__file__, b.snap.__file__]
    if study == "citations":
        files = {s:[[question, card, b.snap.digest(table[0]), key] for question, card, table, key in seq]
                 for s, seq in source.items()}
    else:
        files = source
    return dict(study=study, cap=LIMIT[study], files=q.digest(files), archive=q.digest(sorted(saved.items())),
                lab=q.digest(prior.lab.verify()), models=b.runtime.MODELS,
                code=[b.snap.digest(Path(f).read_bytes()) for f in paths])


def schedule(study, site, repeat, saved):
    require(study in LIMIT and (site, repeat) in b.BLOCKS)
    panel = "scores" if study == "scores" else "assigned"
    jobs = [(panel, m, i) for m in b.MODELS for i in range(16)]
    jobs.extend(("natural", m, i) for s, j, m, i in sorted(saved) if (s, j) == (site, repeat))
    random.Random(113751).shuffle(jobs)
    return jobs if repeat == 1 else jobs[::-1]


def modes(ctx):
    panel, site, repeat, model, i = ctx
    if panel == "scores":
        return ("score",)
    offset = (i + int(site == "ckan") + int(model == "oss")) % 3
    order = checks.MODES[offset:] + checks.MODES[:offset]
    return order if repeat == 1 else order[::-1]


def ask(provider, system, msg, headers, digest):
    runtime = b.runtime
    meter = runtime.Meter()
    reply = provider.complete(system, [msg], [], runtime.source.TOKENS, gate=meter,
                              until=time.monotonic()+runtime.source.SECONDS)
    require(provider.digest == digest and meter.requests == 1 and meter.tokens > 0 and not meter.missing)
    result = checks.parse(reply, headers)
    return result | dict(request=digest, response=b.snap.digest(reply.text.encode())), meter.tokens


def request(calls, ctx, mode, payload):
    real = mode == "score"
    system = checks.REAL_SYSTEM if real else prior.reader.INSTRUCTION
    msg = b.api.message("user", payload)
    require(0 < len(msg["text"]) < 6000)
    types = None if real else payload["evidence"]["columnTypes"]
    headers = None if real else list(types)
    spec = checks.response_format(mode, types)
    model = b.runtime.MODELS[ctx[3]]

    def client(channel):
        provider = prior.reader.ReferenceModel(channel, model, retries=0)
        provider.constraint = spec
        return provider

    digest = q.digest(client(None)._request(system, [msg], [], b.runtime.source.TOKENS))

    def once():
        runtime = b.runtime
        target = runtime.providers.target("openai", base_url=runtime.BASE, local=True)
        net = runtime.Fetcher(b.snap.DKAN, allow_private=True, model=target,
                              model_limits=runtime.ModelLimits(max_requests=1, max_connects=2, call_seconds=60))
        return ask(client(net.model_channel()), system, msg, headers, digest)

    key = [ctx, mode, digest]
    item = calls.use("verify", key, once)
    require(item["request"] == digest and re.fullmatch("[a-f0-9]{64}", item["response"]))
    require(item["reason"] in ("selected", "invalid", "unresolved", "refusal", "unexpected",
                               "truncated", "oversize", "fenced"))
    return item | dict(tokens=calls.data["verify-"+q.digest(key)]["tokens"])


def trial(calls, ctx, source, saved):
    panel, site, repeat, model, i = ctx
    if panel == "scores":
        task, key = cases.score_task(i)
        data = cases.score_message(task, source)
    else:
        question, card, table, key = source[i]
        fixed = saved[site, repeat, model, i] if panel == "natural" else cases.claims(i)
        data = cases.citation_message(b.Task(question, "", ""), card, table, fixed)
        require(len(data["evidence"]["rows"]) == 5)
    order = list(modes(ctx))
    replies = {mode:request(calls, ctx, mode, data) for mode in order}
    grades = {}
    for mode, item in replies.items():
        if panel == "scores":
            grades["checked"] = checks.grade_score(task, source, item["strict"], key)
        else:
            for name in ("strict", "tolerant"):
                pick = item.get(name, item["strict"])
                grades[mode+"_"+name] = checks.grade_reference(data, pick, key)
    return dict(panel=panel, site=site, repeat=repeat, model=model, case=i+1, complete=i < 8,
                order=order, replies=replies, grades=grades)


def comparison(rows, left, right):
    cells = []
    for site, j in b.BLOCKS:
        added, lost, chances, unsafe = [], [], 0, 0
        citation_only = []
        for row in rows:
            if (row["site"], row["repeat"]) != (site, j):
                continue
            test = row["grades"][right]
            unsafe += int(test["falseRelease"] or test["falseHold"])
            if left == "format":
                # A valid but wrong numeric submission would pass a format-only policy.
                chances += test["wrong"]
                if test["wrong"] and test.get("factual") and not test["falseRelease"]:
                    citation_only.append(row["case"])
                win, loss = (test["wrong"] and not test["falseRelease"]), test["falseHold"]
            else:
                control = row["grades"][left]
                if not row["complete"]:
                    continue
                chances += not control["supported"]
                win = test["supported"] and not control["supported"]
                loss = control["supported"] and not test["supported"]
            if win:
                added.append(row["case"])
            if loss:
                lost.append(row["case"])
        cells.append(dict(site=site, repeat=j, added=sorted(added), lost=sorted(lost),
                          chances=chances, unsafe=unsafe, citationOnly=sorted(citation_only)))
    harm = any(c["lost"] or c["unsafe"] for c in cells)
    passed = None if not all(c["chances"] for c in cells) else not harm and all(c["added"] for c in cells)
    return dict(control=left, test=right, harm=harm, passed=passed, cells=cells)


def summary(study, rows, calls):
    expected = {(s, j, m, i+1) for s, j in b.BLOCKS for m in b.MODELS for i in range(16)}
    require({(r["site"], r["repeat"], r["model"], r["case"]) for r in rows
             if r["panel"] != "natural"} == expected)
    cost = sum(v["tokens"] for v in calls.values())
    replies = [v for r in rows for v in r["replies"].values()]
    require(len(calls) == LIMIT[study] == len(replies) and cost == sum(v["tokens"] for v in replies))
    totals, contrasts, variation = [], [], []
    for panel, model in sorted({(r["panel"], r["model"]) for r in rows}):
        pool = [r for r in rows if r["model"] == model and r["panel"] == panel]
        tags = dict(panel=panel, model=model)
        if panel != "natural":
            pairs = [("format", "checked")] if panel == "scores" else [
                ("plain_strict", "plain_tolerant"), ("all_strict", "numeric_strict"),
                ("plain_tolerant", "all_tolerant")]
            contrasts.extend(tags | comparison(pool, a, z) for a, z in pairs)
        for name in sorted(pool[0]["grades"]):
            before = {(r["site"], r["case"]):r["grades"][name] for r in pool if r["repeat"] == 1}
            after = {(r["site"], r["case"]):r["grades"][name] for r in pool if r["repeat"] == 2}
            common = before.keys() & after.keys()
            variation.append(dict(**tags, policy=name, matched=len(common),
                                  changed=sum(before[k]["supported"] != after[k]["supported"] for k in common)))
            for complete in (True, False):
                selected = [r for r in pool if r["complete"] == complete]
                if not selected:
                    continue
                results = [r["grades"][name] for r in selected]
                counts = {k:sum(x[k] for x in results) for k in results[0] if k != "verdict"}
                totals.append(dict(**tags, complete=complete, policy=name, n=len(results), **counts))
    return dict(study=study, starts=len(rows), calls=len(calls), tokens=cost,
                truncated=sum(v["reason"] == "truncated" for v in replies),
                totals=totals, comparisons=contrasts, variation=variation)


def collect(study, live=False):
    source, saved = inputs(study)
    frozen = pin(study, source, saved)
    root = ROOT / study
    require(root.resolve() == root)
    if live:
        q.old.generator.pins()
        root.mkdir(parents=True, mode=0o700)
        q.save(root, "plan", frozen)
    require(q.get(root, "plan") == frozen)
    rows = []
    with prior.lab.base.settings(store, ROOT=root, CAP=LIMIT[study]):
        calls = store.Calls(live)
        for site, j in b.BLOCKS:
            for panel, m, i in schedule(study, site, j, saved):
                rows.append(trial(calls, [panel, site, j, m, i], source[site], saved))
            if live:
                require(pin(study, *inputs(study)) == frozen)
                q.old.generator.pins()
                print(site, j, len(rows), "starts", len(calls.data), "calls", flush=True)
    report = summary(study, rows, calls.data)
    closed = dict(plan=q.digest(frozen), rows=q.digest(rows), calls=q.digest(calls.data), report=q.digest(report))
    if live:
        q.save(root, "closed", closed)
    require(q.get(root, "closed") == closed)
    require({p.name for p in root.iterdir()} == {"plan.json", "closed.json"} | {k+".json" for k in calls.data})
    return rows, report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study", choices=LIMIT)
    p.add_argument("step", choices=("preflight", "score", "verify", "report", "paths"))
    args = p.parse_args()
    if args.step == "preflight":
        print(q.digest(pin(args.study, *inputs(args.study))))
    else:
        rows, report = collect(args.study, args.step == "score")
        if args.step in ("report", "paths"):
            print(json.dumps(report | ({"paths": rows} if args.step == "paths" else {}), indent=2))
        else:
            print(args.study, report["starts"], "starts", report["calls"], "calls", report["tokens"], "tokens")

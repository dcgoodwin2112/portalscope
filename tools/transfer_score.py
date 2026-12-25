"""Match source selection, complete grouped citations and scalar support."""
import argparse
import json

from tools import transfer_queries as lab, transfer_reader as reader

p, q, b, require = lab.old.previous, lab.q, lab.b, lab.require
ROOT = lab.ROOT/"trials"
ARMS = ("semantic", "previous", "paired")
LIMIT = 160 * 8 + 64


def trial(calls, ctx, terms, task, orders, entries, files, counts, cited, expected):
    site, j, model, i = ctx
    grouped = bool(reader.request(task.question))
    require(grouped == (i < 12) and bool(expected) == bool(grouped and task.key))

    def pair(key):
        rows = b.rows_for(files[key], task.state) if key in files else []
        response = reader.read(calls, ctx, task.question, entries[key], rows, key in files)
        return reader.grade(response, expected if key == task.key else {})

    def run(arm):
        def attempt(term):
            step = p.prev.evaluate(calls, ctx, task, term, orders[term], entries, files,
                                   counts, "original", False)
            key = step["proposed"]
            if key:
                base = p.prev.prior.evaluate("rescue", task, entries[key], counts, step, key in files)
                verdict, reason = reader.check(task.question, entries[key], files.get(key), step["fixed"], base, arm)
                require(verdict != "accepted" or step["fixed"] == "accepted")
                step.update(verdict=verdict, reason=reason)
            return step

        steps = p.route(terms, task.question, "model", attempt)
        key = None
        result = dict(status="no_read", number=False, supported=False, invalid=False, factual=False)
        if steps and steps[-1]["verdict"] == "accepted":
            end = steps[-1]
            key = end["proposed"]
            if grouped:
                result = pair(key)
            else:
                answer = p.prev.prior.answer(calls, ctx, task, end | dict(ids=orders[end["term"]]),
                                             entries, files, cited, "original")
                result = dict(status=answer["status"], number=answer["number"] is not None,
                              supported=answer["supported"], invalid=not answer["contract"],
                              factual=answer["factual"])
        right = bool(key and key == task.key)
        require(not result["supported"] or right)
        veto = any(s["proposed"] == task.key and s["fixed"] == "accepted"
                   and s["verdict"] != "accepted" for s in steps) if task.key else False
        return dict(selected=key, steps=steps, right=right, wrong=bool(key and not right),
                    visible=any(s["targetRank"] for s in steps),
                    firstRight=bool(right and steps[-1]["slot"] == 0), veto=veto,
                    vetoLoss=veto and not right, unsupported=result["number"] and not result["supported"],
                    **result)

    results = {arm: run(arm) for arm in (ARMS if j == 1 else reversed(ARMS))}
    assigned = pair(task.key) if expected else None
    if assigned:
        require(all(not r["right"] or all(r[k] == v for k,v in assigned.items()) for r in results.values()))
    return dict(site=site, repeat=j, model=model, key=i, absent=not task.key,
                grouped=grouped, results=results, assigned=assigned)


def collect(live=False):
    work, orders, tokens = lab.verify()
    tasks, entries, files, cited = lab.collection(live)
    counts = p.prev.p.first.frequencies(entries)
    frozen = dict(inputs=lab.pin(), orders=q.get(lab.RANKS, "closed"), limit=LIMIT)
    require(ROOT.resolve() == ROOT)
    if live:
        q.save(lab.ROOT, "started", frozen)
        ROOT.mkdir(mode=0o700)
        q.save(ROOT, "plan", frozen)
    require(q.get(lab.ROOT, "started") == q.get(ROOT, "plan") == frozen)
    rows = []
    with lab.lab.settings(p, ROOT=ROOT, CAP=LIMIT):
        calls = p.Calls(live)
        for site, j in b.BLOCKS:
            for model, i in lab.schedule(j):
                expected = lab.lab.cases.PAIRS[i] if i < 8 else {}
                rows.append(trial(calls, [site,j,model,i], work[j,model,i], tasks[i],
                                  orders[site,j], entries, files, counts, cited[i], expected))
            if live:
                print(site, j, len(rows), "starts", len(calls.data), "scoring calls", flush=True)
    require(len(rows) == 160 and lab.verify() == (work, orders, tokens))
    end = dict(plan=frozen, rows=q.digest(rows), calls=q.digest(calls.data))
    if live:
        require(lab.collection(True) == (tasks, entries, files, cited))
        q.save(ROOT, "closed", end)
    require(q.get(ROOT, "closed") == end)
    require({p.name for p in ROOT.iterdir()} == {"plan.json", "closed.json"} | {k+".json" for k in calls.data})
    return rows, calls.data, tokens


def metrics(rows, arm):
    results = [r["results"][arm] for r in rows]
    totals = {k:sum(v[k] for v in results) for k in
              ("visible","firstRight","right","wrong","supported","factual","number",
               "unsupported","invalid","veto","vetoLoss")}
    if rows[0]["grouped"]:
        totals.update(numericClaims=sum(v.get("numericClaims", 0) for v in results),
                      unmatchedClaims=sum(v.get("unmatchedClaims", 0) for v in results))
    totals.update(noRead=sum(v["status"] == "no_read" for v in results),
                  abstained=sum(v["status"] == "unavailable" and not v["invalid"] for v in results),
                  repairs=sum(s["raw"] == "invalid" for v in results for s in v["steps"]),
                  malformed=sum(s["fixed"] == "invalid" for v in results for s in v["steps"]))
    if rows[0]["assigned"]:
        totals.update(correctGroups=sum(v.get("correctGroups", 0) for v in results),
                      citedGroups=sum(v.get("citedGroups", 0) for v in results))
    return totals


def compare(cells, model, ref, grouped):
    group = [c for c in cells if c["model"] == model and c["grouped"] == grouped]
    require(len(group) == 8)
    harm = any(c["changes"][ref]["supported"]["removed"] or c["changes"][ref]["wrong"]["added"]
               or c["changes"][ref]["unsupported"]["added"] for c in group)
    def improved(absent):
        field = "unsupported" if absent else "supported"
        direction = "removed" if absent else "added"
        return all(c["changes"][ref][field][direction] for c in group if c["absent"] == absent)
    return dict(harm=harm, supportGain=not harm and improved(False),
                fewerUnsupported=not harm and improved(True))


def report(rows, calls, tokens):
    expected = {(s,j,m,i) for s,j in b.BLOCKS for m in b.MODELS for i in range(20)}
    require(len(rows) == 160 and {(r["site"],r["repeat"],r["model"],r["key"]) for r in rows} == expected)
    cells = []
    for site, j in b.BLOCKS:
        for model in b.MODELS:
            for group, absent in ((True,False),(True,True),(False,False),(False,True)):
                section = [r for r in rows if (r["site"],r["repeat"],r["model"],r["grouped"],r["absent"])
                           == (site,j,model,group,absent)]
                require(len(section) == (8 if group and not absent else 4))
                cell = dict(site=site, repeat=j, model=model, grouped=group, absent=absent, n=len(section),
                            arms={arm:metrics(section,arm) for arm in ARMS})
                if group and not absent:
                    cell["assigned"] = {k:sum(r["assigned"][k] for r in section) for k in
                                        ("supported","factual","correctGroups","citedGroups","invalid")}
                cell["changes"] = {ref:{field:{label:sorted(r["key"] for r in section
                    if r["results"]["paired"][field] == flag and r["results"][ref][field] != flag)
                    for label,flag in (("added", True),("removed",False))}
                    for field in ("supported","wrong","unsupported","vetoLoss")} for ref in ARMS[:2]}
                cells.append(cell)
    comparisons = [dict(model=m, grouped=g, reference=a, **compare(cells,m,a,g))
                   for m in b.MODELS for g in (True,False) for a in ARMS[:2]]
    return dict(comparisons=comparisons, queryCalls=160, queryTokens=tokens, scoreCalls=len(calls),
                scoreTokens=sum(c["tokens"] for c in calls.values()), cohorts=cells)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("score","verify","report"))
    parser.add_argument("--paths", action="store_true", help="Include private proposals and normalized trial results")
    args = parser.parse_args()
    rows, calls, tokens = collect(args.step == "score")
    data = report(rows, calls, tokens)
    if args.step == "report":
        if args.paths:
            data["paths"] = rows
        print(json.dumps(data, indent=2))
    else:
        print(len(rows), "starts", len(calls), "scoring calls", tokens, "query tokens")

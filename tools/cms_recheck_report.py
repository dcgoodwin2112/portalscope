"""Matched source and answer changes after terminal verification and recovery."""
import argparse
from collections import Counter
import json

from tools import cms_recheck_score as run, cms_confirm_report as paired

require, b, p = run.require, run.b, run.policy


def totals(rows, arm):
    values = Counter()
    for row in rows:
        before, final = row["results"]["original"], row["results"][arm]
        require(not (final["wrong"] and final["right"]))
        require(not (final["supported"] or final["reader"]) or final["right"])
        require(not final["supported"] or final["reader"])
        values.update(final)
        values.update(dict(starts=1, none=not final["right"] and not final["wrong"],
                           newWrong=final["wrong"] and not before["wrong"],
                           lostRight=before["right"] and not final["right"],
                           recovered=final["right"] and not before["right"],
                           avoided=before["wrong"] and not final["wrong"],
                           gained=final["supported"] and not before["supported"],
                           lost=before["supported"] and not final["supported"]))
    return dict(values)


def change(rows, left, right):
    def side(arm, field):
        return [dict(site=r["site"], model=r["model"], key=r["key"], kind=r["kind"],
                     repeat=r["repeat"], supported=r["results"][arm][field],
                     wrong=r["results"][arm]["wrong"]) for r in rows]
    return {field:paired.paired(side(left, field), side(right, field),
                               "wrong" if field == "wrong" else "supported")
            for field in ("right", "wrong", "supported", "reader")}


def group(rows):
    scored = [r for r in rows if r["kind"] != b.ABSENT]
    controls = [r for r in rows if r["kind"] == b.ABSENT]
    require(len(scored) == 60 and len(controls) == 4)
    uncertain = [r for r in scored if r["verdict"] == "uncertain"]
    searches = [r["search"] for r in scored if r["search"]]
    require(all(r["verdict"] == "accepted" and r["conflict"] for r in scored if r["search"]))
    first = [r["results"]["original"]["supported"] for r in scored]
    arms = {a:totals(scored, a) for a in p.ARMS}
    for k in ("right", "wrong", "supported", "reader"):
        for mode in ("screen", "repeat", "evidence"):
            require(arms[mode+"_search"][k] - arms[mode][k] == arms["search"][k] - arms["original"][k])
    return dict(arms=arms, controls={a:totals(controls, a) for a in p.ARMS},
                passes=[{a:totals([r for r in scored if r["repeat"] == j], a) for a in p.ARMS}
                        for j in (1, 2)],
                effects={a:change(scored, "original", a) for a in p.ARMS[1:]},
                promptEffect=change(scored, "repeat", "evidence"),
                searchEffect=change(scored, "hold", "search"),
                drift=dict(previous=sum(r["previous"] for r in scored),
                           gained=sum(z and not r["previous"] for z, r in zip(first, scored, strict=True)),
                           lost=sum(r["previous"] and not z for z, r in zip(first, scored, strict=True))),
                uncertain=dict(count=len(uncertain), right=sum(r["proposalRight"] for r in uncertain),
                               allowed=sum(r["eligible"] for r in uncertain),
                               **{a:dict(Counter(r["check"][a] for r in uncertain)) for a in ("repeat","evidence")}),
                searches=dict(count=len(searches), visible=sum(x["visible"] for x in searches),
                              status=dict(Counter(x["status"] for x in searches))))


def panel(rows, mode):
    require(len(rows) == 32 and sum(r["match"] for r in rows) == 16)
    values = Counter()
    for row in rows:
        accept, match = row["accepted"][mode], row["match"]
        invalid = row["check"].get(mode) == "invalid"
        require(not invalid or not accept)
        values.update(dict(right=accept and match, wrong=accept and not match, invalid=invalid,
                           held=not accept and not match and not invalid,
                           correct=accept == match and not invalid))
    return dict(values)


def report(rows, probes, calls):
    keys = {(s, j, m, k, a) for s, j in b.BLOCKS for m, k in run.q.schedule(j) for a in ("broad", "rescue")}
    require(len(rows) == len(keys) and keys == {
        (r["site"], r["repeat"], r["model"], r["key"], r["route"]) for r in rows})
    require(len(probes) == 64 and {(r["model"],r["repeat"],r["case"]) for r in probes} ==
            {(m, j, i) for m in b.MODELS for j in (1, 2) for i in range(16)})
    usage = {}
    for stage in sorted({name.split("-")[0] for name in calls}):
        tokens = [v["tokens"] for k, v in calls.items() if k.startswith(stage + "-")]
        usage[stage] = dict(calls=len(tokens), tokens=sum(tokens))
    data = dict(usage=usage, challenge={m:{a:panel([r for r in probes if r["model"] == m], a)
                                          for a in p.CHECKS} for m in b.MODELS})
    for site in b.BASE:
        data[site] = {m:{a:group([r for r in rows if r["site"] == site and r["model"] == m and r["route"] == a])
                         for a in ("rescue", "broad")} for m in b.MODELS}
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths", action="store_true", help="Include private diagnostic paths")
    args = parser.parse_args()
    rows, probes, calls = run.collect()
    data = report(rows, probes, calls)
    if args.paths:
        data.update(paths=rows, probes=probes)
    print(json.dumps(data, indent=2))

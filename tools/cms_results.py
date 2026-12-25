"""Summarize sealed CMS trials without reading model replies or using the network."""
import json

from tools import cms_replay as replay

run = replay.run
b = run.b
require = b.require


def records():
    """Return site paths, retaining a shared origin for identical diagnostic contexts."""
    require(not list(run.ROOT.glob("control-aborted*.json")))
    require(run.get("control-done.json") == replay.summary())
    require(run.get("control-plan.json") == replay.fingerprint())
    origins = {label: origin for label, origin, *_ in replay.jobs()}
    rows = []
    for i, (site, repeat) in enumerate(b.BLOCKS):
        for model, key in b.order(repeat):
            label = f"{i}-{model}-{key}"
            task = b.TASKS[key]
            kind = task.expected if task.expected in (b.NOFILE, b.MISSING, b.ABSENT) else "numeric"
            for arm in ("independent", "control"):
                if arm == "control" and label not in origins:
                    continue
                origin = label if arm == "independent" else origins[label]
                prefix = "result" if arm == "independent" else "control"
                row = run.get(f"{prefix}-{origin}.json")
                rows.append(row | dict(arm=arm, site=site, repeat=repeat, model=model, key=key,
                                       kind=kind, origin=origin))
    require(len(rows) == 184)
    return rows


def totals(rows):
    def count(field):
        return sum(bool(r[field]) for r in rows)
    return dict(paths=len(rows), distinct=len({r["origin"] for r in rows}),
                firstVisible=count("initialRank"), finalVisible=count("rank"),
                right=count("right"), wrong=count("wrong"), supported=count("supported"),
                recovered=sum(r["supported"] and r["repaired"] for r in rows if r["kind"] != b.ABSENT),
                numericMatches=sum(r["kind"] == "numeric" and r["factual"] for r in rows),
                invalidQueries=sum(not r["initialValid"] for r in rows),
                finalInvalidQueries=sum(not r["valid"] for r in rows),
                choicesWithoutValidAnswer=sum(bool(r["selected"]) and not r["contract"] for r in rows),
                invalidChoices=sum(r["valid"] and r["choice"] is None for r in rows),
                declined=sum(r["choice"] == 0 for r in rows),
                validAnswers=count("contract"))


def usage(rows):
    unique = {(r["arm"], r["origin"]): r for r in rows}
    result = {}
    for arm in ("independent", "control"):
        group = [r for r in unique.values() if r["arm"] == arm]
        result[arm] = dict(calls=sum(r["calls"] for r in group),
                           tokens=sum(r["tokens"] for r in group))
    pairs = {(r["repeat"], r["model"], r["key"]) for r in rows if r["arm"] == "independent"}
    retries = {(r["repeat"], r["model"], r["key"]) for r in rows if r["repaired"]}
    for label, prefix, keys in (("queries", "", pairs), ("repairs", "retry-", retries)):
        token_count = sum(run.get(f"{prefix}{j}-{model}-{key}.json")["tokens"] for j,model,key in keys)
        result[label] = dict(calls=len(keys), tokens=token_count)
    return result


def report():
    rows = records()
    groups = {}
    for arm in ("independent", "control"):
        for site in b.BASE:
            for model in b.MODELS:
                paths = [r for r in rows if (r["arm"],r["site"],r["model"]) == (arm,site,model)]
                present = [r for r in paths if r["kind"] != b.ABSENT]
                require(len(present) == 22)
                groups[f"{arm}-{site}-{model}"] = dict(
                    present=totals(present),
                    byPass=[totals([r for r in present if r["repeat"] == j]) for j in (1,2)],
                    byKind={k:totals([r for r in paths if r["kind"] == k])
                            for k in ("numeric", b.MISSING, b.NOFILE, b.ABSENT)
                            if any(r["kind"] == k for r in paths)},
                    flips=sum(len({r["supported"] for r in present if r["key"] == key}) > 1
                              for key in b.TASKS))
    return dict(groups=groups, usage=usage(rows))


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))

"""Summarize sealed search arms and paired first-query probes without network access."""
from collections import Counter
import json

from tools import cms_prefix as prefix

study = prefix.study
q = study.q
b = q.b
require = q.require


def approved():
    doc, files = b.snap.read(b.lab.ROOT/"source", b.lab.APPROVED)
    entries = {e["id"]:e for e in doc["entries"]}
    for t in b.TASKS.values():
        b.evidence(t, files, entries)
    return entries


def record(job, score):
    label, origin, site, j, model, key, arm, path = job
    task = b.TASKS[key]
    kind = task.expected if task.expected in (b.NOFILE,b.MISSING,b.ABSENT) else "numeric"
    initial, final = path["first"]["query"], study.terminal(path)
    if score is None:
        require(origin is None and arm in prefix.WIDTHS and not path["ids"])
        score = dict(choice=None, selected=None, right=False, wrong=False, supported=False,
                     cited=False, factual=False, contract=False, calls=0, tokens=0)
    if score["selected"]:
        require(score["selected"] in path["final"])
    require(not score["right"] or score["selected"] == task.key)
    require(not score["supported"] or score["right"] or kind == b.ABSENT)
    return dict(label=label, origin=origin, site=site, repeat=j, model=model, key=key,
                kind=kind, arm=arm, words=len((initial or "").split()),
                finalWords=len((final or "").split()), retried=path["retry"] is not None,
                firstCount=len(path["ids"]), finalCount=len(path["final"]),
                firstRank=b.rank(path["ids"],task), rank=b.rank(path["final"],task), **score)


def records(diagnostic=False):
    entries = approved()
    jobs, plan, close, name, frozen, size = (
        (prefix.jobs, "prefix-plan", "prefix-done", "prefix", prefix.inputs(), 224)
        if diagnostic else (study.jobs, "scoring", "closed", "answer", study.inputs(), 288))
    require(q.get(plan+".json") == frozen)
    unique = {}
    rows = []
    for job in jobs(entries):
        label, origin = job[:2]
        if label == origin:
            unique[label] = q.get(f"{name}-{label}.json")
        rows.append(record(job, unique[origin] if origin else None))
    require(len(rows) == size)
    require(q.get(close+".json") == dict(inputs=frozen, scores=q.digest(unique)))
    return rows


def totals(rows):
    def count(field):
        return sum(bool(r[field]) for r in rows)
    return dict(paths=len(rows), invalid=sum(not r["words"] for r in rows),
                compliant=sum(1 <= r["words"] <= 3 for r in rows),
                empty=sum(r["words"] > 0 and not r["firstCount"] for r in rows),
                first=count("firstRank"), retries=count("retried"), final=count("rank"),
                chosen=count("right"), wrong=count("wrong"), supported=count("supported"),
                numeric=sum(r["kind"] == "numeric" for r in rows),
                accurate=sum(r["kind"] == "numeric" and r["factual"] for r in rows),
                numericSupport=sum(r["kind"] == "numeric" and r["supported"] for r in rows))


def compare(rows, left, right, metric):
    """Apply the frozen two-pass rule to one site, model and metric."""
    values = {(r["key"],r["repeat"],r["arm"]):bool(r[metric]) for r in rows}
    keys = [k for k,t in b.TASKS.items() if t.key]
    require(len(values) == len(rows) and left != right)
    def changes(a, z):
        return [{k for k in keys if not values[k,j,a] and values[k,j,z]} for j in (1,2)]
    flips = [sum(values[k,1,a] != values[k,2,a] for k in keys) for a in (left,right)]
    gains, losses = changes(left,right), changes(right,left)
    verdict = "inconclusive"
    for yes,no,status in ((gains,losses,"gain"),(losses,gains,"harm")):
        if not any(no) and len(yes[0] & yes[1]) >= 2 and min(map(len,yes)) > max(flips):
            verdict = status
    return dict(verdict=verdict, flips=flips, gains=list(map(len,gains)), losses=list(map(len,losses)),
                repeatedGains=sorted(gains[0] & gains[1]), repeatedLosses=sorted(losses[0] & losses[1]))


def usage(rows):
    unique = {r["origin"]:r for r in rows if r["origin"]}
    return dict(unique=len(unique), calls=sum(r["calls"] for r in unique.values()),
                tokens=sum(r["tokens"] for r in unique.values()))


def transitions(rows):
    counts = Counter()
    for r in rows:
        start = "invalid" if not r["words"] else "empty" if not r["firstCount"] else "hits"
        end = ("invalid" if not r["finalWords"] else "empty" if not r["finalCount"] else
               "supported" if r["supported"] else "wrong" if r["wrong"] else "other")
        counts[start+"-"+end] += 1
    return dict(counts)


def report():
    all_rows, diagnostic = records(), records(True)
    present = [r for r in all_rows if r["kind"] != b.ABSENT]
    output = {}
    for arm in q.ARMS:
        group = [r for r in present if r["arm"] == arm]
        output[arm] = dict(totals=totals(group), transitions=transitions(group),
                           compliant=totals([r for r in group if 1 <= r["words"] <= 3]),
                           absent=totals([r for r in all_rows if r["arm"] == arm and r["kind"] == b.ABSENT]))
    for site in b.BASE:
        for model in b.MODELS:
            group = [r for r in present if r["site"] == site and r["model"] == model]
            out = {arm:totals([r for r in group if r["arm"] == arm]) for arm in q.ARMS}
            for a,z in (("plain","short"), ("plain","subject"), ("short","subject")):
                out[a+"-"+z] = {field:compare(group,a,z,field) for field in ("firstRank","rank","supported")}
            output[site+"-"+model] = out
    output["prefix"] = {a:totals([r for r in diagnostic if r["arm"] == a]) for a in prefix.WIDTHS}
    output["usage"] = dict(selection=usage(all_rows), prefix=usage(diagnostic))
    for label, keys in (("queries",all_rows), ("repairs",[r for r in all_rows if r["retried"]])):
        stem = "q" if label == "queries" else "retry"
        files = {f"{stem}-{r['repeat']}-{r['model']}-{r['key']}-{r['arm']}.json" for r in keys}
        output["usage"][label] = dict(calls=len(files), tokens=sum(q.get(n)["tokens"] for n in files))
    return output


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))

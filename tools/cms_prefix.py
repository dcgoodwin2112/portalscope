"""Separate first-attempt truncation diagnostic on the frozen native CMS searches."""
from pathlib import Path

from tools import cms_subject as study

q = study.q
b = q.b
require = q.require
WIDTHS = ("one", "two", "three", "full")


def variants(row):
    first = row["first"]["query"]
    terms = study.capture.prefixes(first)
    require(len(terms) == len(row["sweep"]) == 3)
    return zip(WIDTHS, terms + [first], row["sweep"] + [row["ids"]], strict=True)


def jobs(entries):
    shared = {}
    for name, _, site, j, model, key, arm, row in study.jobs(entries):
        if arm != "plain" or not b.TASKS[key].key or not row["sweep"]:
            continue
        for width, term, ids in variants(row):
            label = name+"-"+width
            signature = (j, model, key, term, tuple(ids))
            origin = shared.setdefault(signature, label) if ids else None
            path = dict(first=dict(query=term), ids=ids, retry=None, final=ids)
            yield label, origin, site, j, model, key, width, path


def inputs():
    return dict(main=study.inputs(), prefix=b.snap.digest(Path(__file__).read_bytes()))


def main():
    frozen = inputs()
    entries, files, keys = q.base.pins()
    schedule = list(jobs(entries))
    require(len(schedule) == 224)
    q.save("prefix-plan.json", frozen)
    scores = {}
    for label, origin, _, _, model, key, _, path in schedule:
        if label != origin:
            continue
        result = study.continuation(model, key, path, entries, files, keys[key])
        q.save(f"prefix-{origin}.json", result)
        scores[origin] = result
        if len(scores) % 12 == 0:
            print("prefix continuations", len(scores), flush=True)
    q.base.pins()
    require(inputs() == frozen)
    q.save("prefix-done.json", dict(inputs=frozen, scores=q.digest(scores)))
    print("scored", len(scores), "prefix continuations")


if __name__ == "__main__":
    main()

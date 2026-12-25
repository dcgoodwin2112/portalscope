"""Freeze two fresh subject searches per task for replay on both local portals."""
import argparse
import json
from pathlib import Path

from tools import unfamiliar_cases as cases, unfamiliar_lab as lab
from tools import cms_enforced as generator, cms_enforced_capture as capture
from tools import cms_recheck_policy as policy, cms_recheck_score as base

b, require, digest = cases.b, cases.b.require, base.digest
ROOT = lab.ROOT / "queries"


def save(root, name, value):
    with (root / (name + ".json")).open("xb") as f:
        f.write(b.snap.encode(value))


def get(root, name):
    return json.loads(b.snap.read_file(root, name+".json", 500000), object_pairs_hook=b.snap.unique)


def collection(live=False):
    tasks, entries, files, partners = cases.cases()
    cited = cases.evidence(tasks, entries, files)
    old, tables, _ = generator.pins() if live else generator.verified()
    require(not set(entries).intersection(old))
    entries.update(old)
    files.update(tables)
    require(len(entries) == 37 and len(tasks) == 10 and len(files) == 22)
    for card in entries.values():
        text = (card["title"] + card["description"]).lower()
        require("silicosis" not in text and "tympanoplasty" not in text)
    return tasks, entries, files, partners, cited


def pin():
    modules = (cases, generator, capture, policy, policy.previous, base, b, b.runtime, b.api,
               base.prior, base.prior.previous, policy.files, policy.files.prior,
               policy.files.prior.old, policy.first, policy.control, policy.control.prior,
               base.prior.sc.reader, b.snap, b.st)
    return dict(snapshot=b.lab.APPROVED, code=[b.snap.digest(Path(f).read_bytes()) for f in
                [__file__, *(m.__file__ for m in modules)]])


def generate(live=False):
    tasks = collection(live)[0]
    frozen = pin()
    if live:
        require(ROOT.resolve() == ROOT)
        ROOT.mkdir(mode=0o700)
        save(ROOT, "plan", frozen)
    require(get(ROOT, "plan") == frozen)
    data, work = {}, {}
    for j in (1, 2):
        for m, i in cases.schedule(j):
            prior = None
            terms = []
            for stage in (1, 2):
                name = f"{j}-{m}-{i}-{stage}"
                if live:
                    save(ROOT, name, generator.generate(m, tasks[i], "slots", prior))
                record = get(ROOT, name)
                require(set(record) == {"query","tokens"} and type(record["tokens"]) is int and record["tokens"]>0)
                word = capture.validate(record["query"], "slots", stage == 2)
                require(not prior or not word or word.lower() != (prior["query"] or "").lower())
                terms.append(word)
                data[name] = prior = record
            work[j,m,i] = terms
        if live:
            print("query pass", j, len(data), flush=True)
    require(len(data) == 80 and pin() == frozen)
    end = digest([frozen,data])
    if live:
        collection(True)
        save(ROOT, "closed", end)
    require(get(ROOT, "closed") == end)
    require(set(p.name for p in ROOT.iterdir()) ==
            {k+".json" for k in data} | {"plan.json","closed.json"})
    return work, sum(v["tokens"] for v in data.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("generate","verify"))
    print("Query tokens", generate(parser.parse_args().step == "generate")[1])

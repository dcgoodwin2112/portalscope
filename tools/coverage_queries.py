"""Fresh local search terms for the coverage study."""
import argparse
from pathlib import Path
from tools import coverage_lab as lab, coverage_cases as cases, coverage_policy as policy
from tools import unfamiliar_queries as old

ROOT = lab.ROOT / "queries"
save, get, digest, require, b = old.save, old.get, old.digest, old.require, old.b


def collection(live=False):
    tasks, entries, files, partners = cases.cases()
    cited = cases.old.evidence(tasks, entries, files)
    others, tables, _ = old.generator.pins() if live else old.generator.verified()
    require(not set(others).intersection(entries) and len(entries) == len(files) == 16)
    require(set(tasks) == set(range(14)) and set(partners) == set(range(8)))
    require(len({t.question for t in tasks.values()}) == 14)
    require(all(t.question.count("2025") == 1 and
                policy.baseline.first.level(t.question) == ("State" if t.state else "National")
                for t in tasks.values()))
    for e in entries.values():
        b.snap.checked_text(e["title"])
        b.snap.checked_text(e["description"], 240)
    return tasks, entries | others, files | tables, partners, cited


def pin():
    return dict(previous=old.pin(), code=[b.snap.digest(Path(f).read_bytes()) for f in
                (__file__, cases.__file__, lab.__file__, policy.__file__, lab.capture.__file__,
                 lab.lab.__file__, lab.lab.clone.__file__)])


def generate(live=False):
    tasks = collection(live)[0]
    frozen = pin()
    if live:
        require(ROOT.resolve() == ROOT)
        ROOT.mkdir(mode=0o700)
        save(ROOT,"plan",frozen)
    require(get(ROOT,"plan") == frozen)
    data, work = {}, {}
    for j in (1,2):
        for model,i in cases.schedule(j):
            prior = None
            terms = []
            for n in (1,2):
                name = f"{j}-{model}-{i}-{n}"
                if live:
                    save(ROOT,name,old.generator.generate(model,tasks[i],"slots",prior))
                r = get(ROOT,name)
                require(set(r) == {"query","tokens"} and type(r["tokens"]) is int and r["tokens"]>0)
                word = old.capture.validate(r["query"], "slots", n == 2)
                require(not prior or not word or word.lower() != (prior["query"] or "").lower())
                data[name] = prior = r
                terms.append(word)
            work[j,model,i] = terms
        if live:
            print("query pass", j, len(data), flush=True)
    require(len(data) == 112 and pin() == frozen)
    end = digest([frozen,data])
    if live:
        collection(True)
        save(ROOT,"closed",end)
    require(get(ROOT,"closed") == end)
    require(set(x.name for x in ROOT.iterdir()) == {k+".json" for k in data} | {"plan.json","closed.json"})
    return work, sum(x["tokens"] for x in data.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("generate","verify"))
    print("Query tokens", generate(parser.parse_args().step=="generate")[1])

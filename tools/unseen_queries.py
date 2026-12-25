"""Propose search terms for the new isolated catalogue. No public access."""
import argparse
import random
from pathlib import Path
from tools import semantic_queries as prior, unseen_policy as policy
from tools import unseen_lab as lab, unseen_cases as cases

old,b,require = prior.old, prior.b, prior.require
save,get,digest = prior.save, prior.get, prior.digest
BASE, ROOT = lab.ROOT, lab.ROOT/"queries"


def collection(live=False):
    tasks, entries, files, partners = cases.cases()
    for i,question in enumerate(cases.REVERSE):
        state = "OH" if "(OH)" in question else ""
        if i<8:
            partners[i+14] = tasks[i].key
            tasks[i+14] = b.Task(question,"",partners[i],state,"Score",(),cases.VALUES[i][1])
        else:
            tasks[i+14] = b.Task(question,"","",state,expected=b.ABSENT)
    require(len(tasks)==len({t.question for t in tasks.values()})==28)
    require(len(set(partners.values()))==len(entries)==len(files)==16)
    for i,t in tasks.items():
        require(t.question.count("2025")==1 and policy.previous.old.baseline.first.level(t.question)
                == ("State" if t.state else "National"))
        require(bool(t.key)==(i%14<8))
        if t.key:
            card = entries[t.key]
            require(t.expected not in card["description"] and t.expected not in card["title"])
            b.snap.checked_text(card["title"])
            b.snap.checked_text(card["description"],240)
    cited = cases.old.evidence(tasks,entries,files)
    others, tables, _ = old.generator.pins() if live else old.generator.verified()
    require(len(others)==21 and not others.keys() & entries.keys())
    return tasks, entries | others, files | tables, partners, cited


def schedule(j):
    require(j in (1,2))
    jobs = [(m,i) for m in b.MODELS for i in range(28)]
    random.Random(221239).shuffle(jobs)
    return jobs if j==1 else jobs[::-1]


def pin():
    return dict(inputs=prior.pin(), code=[b.snap.digest(Path(f).read_bytes()) for f in
                (__file__, policy.__file__, cases.__file__, lab.__file__)])


def words(work,tasks,j):
    terms = []
    for m,i in schedule(j):
        first,usual = work[j,m,i]
        terms.append(first)
        for method in ("model","previous","revised"):
            word = policy.fallback(tasks[i].question,first,usual,method)
            old.capture.validate(word,"slots",True)
            require(not word or not first or word.lower()!=first.lower())
            terms.append(word)
    unique = list(dict.fromkeys(t for t in terms if t))
    require(0<len(unique)<=168)
    return unique


def generate(live=False):
    tasks = collection(live)[0]
    frozen = pin()
    if live:
        require(ROOT.resolve() == ROOT)
        get(BASE,'clone')
        ROOT.mkdir(mode=0o700)
        save(ROOT,"plan",frozen)
    require(get(ROOT,"plan") == frozen)
    data, work = {}, {}
    for j in (1,2):
        for model,i in schedule(j):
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
    require(len(data) == 224 and pin() == frozen)
    end = digest([frozen,data,[words(work,tasks,j) for j in (1,2)]])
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

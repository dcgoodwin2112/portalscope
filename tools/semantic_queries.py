"""New local proposals for the repeat and reversed-target questions."""
import argparse
import random
from pathlib import Path
from tools import coverage_queries as prior, semantic_policy as policy

old, lab, b, require = prior.old, prior.lab, prior.b, prior.require
save, get, digest = prior.save, prior.get, prior.digest
BASE = lab.ROOT.parent/"semantic"
ROOT = BASE/"queries"
FRESH = [
    "What was the national 2025 readmission rate for epilepsy patients discharged from urban hospitals?",
    "In Ohio (OH), what was the 2025 rate of unplanned inpatient readmissions only, excluding other unplanned visits, after migraine treatment?",
    "What was the national 2025 pneumonia rate combining all return visits (readmissions, emergency visits and observation stays) into a single figure?",
    "In Ohio (OH), what was the 2025 death rate after appendectomy for children and adults combined?",
    "What was the national 2025 rate of unplanned visits among asthma patients aged eighteen and older?",
    "In Ohio (OH), what was the 2025 complication rate for dialysis sessions performed on Saturday or Sunday?",
    "What was the national 2025 90-day mortality rate after concussion?",
    "In Ohio (OH), what was the 2025 complication rate for burns treated at specialty burn centers only?",
    "What was the national 2025 rate of scheduled follow-up visits among children with asthma?",
    "In Ohio (OH), what was the 2025 complication rate for dialysis sessions performed on Tuesdays specifically?",
    "What was the national 2025 14-day mortality rate after concussion?",
    "What was the national 2025 pneumonia rate of observation stays only, excluding readmissions and emergency visits?",
    "In Ohio (OH), what was the 2025 death rate after appendectomy among patients aged 65 and older only?",
    "In Ohio (OH), what was the 2025 complication rate for burns treated at teaching hospitals only?"
]


def collection(live=False):
    tasks, entries, files, partners, cited = prior.collection(live)
    for i, question in enumerate(FRESH):
        state = "OH" if "(OH)" in question else ""
        require(question.count("2025")==1 and policy.old.baseline.first.level(question)
                == ("State" if state else "National"))
        if i < 8:
            key = partners[i]
            partners[i+14] = tasks[i].key
            tasks[i+14] = b.Task(question,"",key,state,"Score",(),prior.cases.VALUES[i][1])
        else:
            tasks[i+14] = b.Task(question,"","",state,expected=b.ABSENT)
    require(len(tasks)==len({t.question for t in tasks.values()})==28 and len(entries)==37)
    return tasks, entries, files, partners, prior.cases.old.evidence(tasks, entries, files)


def schedule(j):
    require(j in (1,2))
    jobs = [(m,i) for m in b.MODELS for i in range(28)]
    random.Random(22121156).shuffle(jobs)
    return jobs if j == 1 else jobs[::-1]


def pin():
    return dict(inputs=prior.pin(), code=[b.snap.digest(Path(f).read_bytes()) for f in
                (__file__, policy.__file__)])


def words(work, tasks, j):
    terms = []
    for m,i in schedule(j):
        first, second = work[j,m,i]
        terms.extend((first,second,policy.fallback(tasks[i].question,first,second)))
    unique = list(dict.fromkeys(t for t in terms if t))
    require(0 < len(unique) <= 140 and all(b.st.checked({"query":t}) == t for t in unique))
    return unique


def generate(live=False):
    tasks = collection(live)[0]
    frozen = pin()
    if live:
        require(ROOT.resolve() == ROOT)
        BASE.mkdir(mode=0o700)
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

"""Pair two existing search policies on a new, disjoint CMS question set."""
import json
from pathlib import Path
import random
from tools import cms_enforced_score as previous, cms_relevance as policy

e, cap, b, require = previous.e, previous.cap, previous.b, previous.require
ROOT = b.lab.ROOT / "relevance"
T = b.Task
TASKS = {
    "oregon": T("What was Oregon's (OR) 2024 Medicare spending score per beneficiary for hospital care?",
                "", "rs6n-9qwg", "OR", "Score", ("MSPB-1",), "0.89"),
    "michigan": T("For Michigan (MI), what Medicare hospital spending ratio per patient was reported for calendar year 2024?",
                  "", "rs6n-9qwg", "MI", "Score", ("MSPB-1",), "0.95"),
    "recalls": T("What was the outpatient imaging score for breast cancer screening recalls in Pennsylvania (PA) for the year ending June 2025?",
                 "", "if5v-4x48", "PA", "Score", ("OP_39",), "8.6"),
    "difference": T("For Massachusetts (MA), how much higher was the outpatient imaging breast cancer screening recall score than the abdomen CT contrast score in the year ending June 2025?",
                    "", "if5v-4x48", "MA", "Score", ("OP_39","OP_10"), "2.3"),
    "bypass": T("What national hospital death rate was reported for CABG surgery patients from July 2022 to June 2025?",
                "", "qqw3-t4ie", "", "National Rate", ("MORT_30_CABG",), "2.4"),
    "kidney": T("What was the national rate for the hospital complication of postoperative acute kidney injury requiring dialysis, July 2023 through June 2025?",
                "", "qqw3-t4ie", "", "National Rate", ("PSI_10",), "1.56"),
    "sepsis": T("In Ohio (OH), how many hospitals were rated the same for postoperative sepsis from July 2023 to June 2025?",
                "", "bs2r-24vh", "OH", "Number of Hospitals Same", ("PSI_13",), "99"),
    "puncture": T("How many Ohio (OH) hospitals were rated worse on abdominopelvic accidental puncture or laceration during July 2023 to June 2025?",
                  "", "bs2r-24vh", "OH", b.WORSE, ("PSI_15",), "0"),
    "heart": T("How many hospitals in Ohio (OH) were rated better for the heart failure death rate between July 2022 and June 2025?",
               "", "bs2r-24vh", "OH", "Number of Hospitals Better", ("MORT_30_HF",), b.MISSING),
    "nurses": T("In the hospital patient survey (HCAHPS), what percentage in Oregon (OR) said nurses always communicated well?",
                "", "84jm-wiui", "OR", expected=b.NOFILE),
    "infections": T("What was the national healthcare associated infections standardized infection ratio for catheter-associated urinary tract infections?",
                    "", "yd3s-jyhd", expected=b.NOFILE),
    "absent": T("How many public school teachers worked in Ohio (OH) in 2024?", "", "", "OH", expected=b.ABSENT),
}
SEARCH = ("subject","slots")


def verified(live=False):
    entries, files, _ = e.pins() if live else e.verified()
    amended = policy.descriptions(entries,files)
    require(len(TASKS) == 12 and not any(
        word in (v["title"] + v["description"]).lower()
        for v in amended.values() for word in ("school","teacher")))
    for t in TASKS.values():
        for u in (*b.TASKS.values(), *e.TASKS.values()):
            require(t.question != u.question)
            if t.key and (t.key,t.state,t.field) == (u.key,u.state,u.field):
                require(t.measures and not set(t.measures).intersection(u.measures))
    keys = {k:b.evidence(t,files,entries) for k,t in TASKS.items()}
    return entries, files, keys


def schedule(j):
    require(j in (1,2))
    pairs = [(m,k) for m in b.MODELS for k in TASKS]
    random.Random(112211).shuffle(pairs)
    jobs = [(m,k,a) for i,(m,k) in enumerate(pairs) for a in (SEARCH if i%2 else SEARCH[::-1])]
    return jobs if j == 1 else jobs[::-1]


def save(name, data):
    with (ROOT/(name+".json")).open("xb") as stream:
        stream.write(b.snap.encode(data))


def get(name):
    return json.loads(b.snap.read_file(ROOT,name+".json",1_500_000),object_pairs_hook=b.snap.unique)


def freeze():
    modules = (e,cap,cap.native,previous,previous.old,previous.old.replay,policy,b.snap,b.lab,b.runtime)
    return dict(previous=e.plan(),code=[b.snap.digest(Path(x).read_bytes()) for x in
                (__file__,Path(__file__).with_name("cms_relevance_score.py"),*(mod.__file__ for mod in modules))])


def initial():
    require(freeze() == get("plan"))
    return e.prior.digest([e.base.check_proposal(get(f"q-{j}-{m}-{k}-{a}"))
                           for j in (1,2) for m,k,a in schedule(j)])


def start():
    verified(True)
    ROOT.mkdir(mode=0o700)
    save("plan",freeze())
    for j in (1,2):
        for m,k,a in schedule(j):
            save(f"q-{j}-{m}-{k}-{a}",e.base.check_proposal(e.generate(m,TASKS[k],a)))
        print("proposals",j,flush=True)
    verified(True)
    save("started",initial())


def closed(i, entries):
    site,j = b.BLOCKS[i]
    block = get(f"block-{i}")
    require(get(f"end-{i}") == e.prior.digest(block))
    require(block["site"] == site and block["pass"] == j and block["start"] == get("started"))
    paths = block["paths"]
    require(set(paths) == {"-".join(t) for t in schedule(j)})
    index = {}
    for m,k,a in schedule(j):
        tag = f"{m}-{k}-{a}"
        row = paths[tag]
        previous.checked(a,row,entries)
        require(row["first"]["query"] == get(f"q-{j}-{tag}")["query"])
        if row["method"] == "model":
            fix = e.base.check_proposal(get(f"retry-{j}-{tag}"))
            require(row["retry"]["query"] == fix["query"] and row["cost"] == fix["tokens"])
        else:
            require(row["cost"] == 0)
        for trial,ids in ((row["first"],row["ids"]),(row["retry"],row["final"])):
            if trial and trial["query"]:
                require(index.setdefault(trial["query"],ids) == ids)
    require(len(index) == block["distinct"] <= 96)
    return paths


def capture(i):
    require(type(i) is int and i in range(4))
    site,j = b.BLOCKS[i]
    require(initial() == get("started"))
    entries,files,_ = verified(True)
    for n in range(i):
        closed(n,entries)
    save(f"start-{i}",get("started"))
    cap.native.check(site)
    index = cap.native.Index(site,entries,files)
    paths = {}
    for m,k,a in schedule(j):
        tag = f"{m}-{k}-{a}"
        first = get(f"q-{j}-{tag}")["query"]
        cost = 0

        def repair():
            nonlocal cost
            name = f"retry-{j}-{tag}"
            if i%2 and get(f"block-{i-1}")["paths"][tag]["method"] == "model":
                data = e.base.check_proposal(get(name))
            else:
                data = e.base.check_proposal(e.generate(m,TASKS[k],a,dict(query=first)))
                save(name,data)
            cost = data["tokens"]
            return data

        row = cap.path(a,first,index.search,repair)
        paths[tag] = row | dict(cost=cost)
    index.confirm()
    cap.native.check(site)
    verified(True)
    require(initial() == get("started"))
    block = dict(site=site,paths=paths,distinct=len(index.cache),start=get("started"))
    block["pass"] = j
    save(f"block-{i}",block)
    save(f"end-{i}",e.prior.digest(block))
    closed(i,entries)
    print("sealed",site,j,flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("start","0","1","2","3"))
    step = parser.parse_args().step
    start() if step == "start" else capture(int(step))

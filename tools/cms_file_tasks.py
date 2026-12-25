"""Fresh evaluation on the unchanged indexed snapshot."""
import json
from pathlib import Path
import random
from tools import cms_targeted as earlier_run

from tools import cms_outcomes as base, cms_file_policy as policy

b, require, digest = base.b, base.require, base.digest
T, STATE, WORSE, SAME = b.Task, base.STATE, b.WORSE, base.SAME
VISITS, RETURNS = base.VISITS, base.RETURNS
ROOT = b.lab.ROOT / "file-procedure"

TASKS = {
    "cosepsis": T("How many Colorado (CO) hospitals were worse on postoperative sepsis for July 2023 through June 2025?",
                  "", STATE, "CO", WORSE, ("PSI_13",), "0"),
    "mnlungs": T("For postoperative respiratory failure from July 2023 to June 2025, how many hospitals rated worse in Minnesota (MN)?",
                 "", STATE, "MN", WORSE, ("PSI_11",), "0"),
    "utwound": T("In Utah (UT), how many hospitals rated worse on the complication of postoperative wound dehiscence from July 2023 to June 2025?",
                 "", STATE, "UT", WORSE, ("PSI_14",), "0"),
    "orsepsis": T("How many Oregon (OR) hospitals rated worse for postoperative sepsis from July 2023 through June 2025?",
                  "", STATE, "OR", WORSE, ("PSI_13",), "1"),
    "valung": T("How many Virginia (VA) hospitals rated the same on postoperative respiratory failure between July 2023 and June 2025?",
                "", STATE, "VA", SAME, ("PSI_11",), "52"),
    "wawound": T("For the complication of postoperative wound dehiscence in Washington (WA), how many hospitals rated the same from July 2023 through June 2025?",
                 "", STATE, "WA", SAME, ("PSI_14",), "44"),
    "nmcost": T("What was New Mexico's (NM) 2024 hospital Medicare spending score per beneficiary?",
                "", base.SPENDING, "NM", "Score", ("MSPB-1",), "0.94"),
    "arcost": T("In Arkansas (AR), what was the Medicare spending per hospital beneficiary score in 2024?",
                "", base.SPENDING, "AR", "Score", ("MSPB-1",), "1.03"),
    "mnimage": T("What was the outpatient imaging score for abdomen CT use of contrast material in Minnesota (MN) for the year ending June 2025?",
                 "", base.IMAGING, "MN", "Score", ("OP_10",), "4.1"),
    "nmgap": T("For New Mexico (NM) outpatient imaging from July 2024 to June 2025 what was the breast cancer screening recall score minus the abdomen CT contrast score?",
               "", base.IMAGING, "NM", "Score", ("OP_39","OP_10"), "1.1"),
    "cojoint": T("In Colorado (CO), how many hospitals were rated worse for hip or knee replacement complications between April 2023 and March 2025?",
                 "", STATE, "CO", WORSE, base.JOINT, b.MISSING),
    "mnjoint": T("How many Minnesota (MN) hospitals rated the same for complications after hip and knee replacement for April 2023 through March 2025?",
                 "", STATE, "MN", SAME, base.JOINT, b.MISSING),
    "orjoint": T("How many Oregon (OR) hospitals were worse on complications from hip or knee replacement between April 2023 and March 2025?",
                 "", STATE, "OR", WORSE, base.JOINT, b.MISSING),
    "utjoint": T("For hip or knee replacement complications in Utah (UT), how many hospitals rated the same from April 2023 to March 2025?",
                 "", STATE, "UT", SAME, base.JOINT, b.MISSING),
    "vahf": T("For heart failure mortality from July 2022 to June 2025, how many Virginia (VA) hospitals rated worse?",
              "", STATE, "VA", WORSE, ("MORT_30_HF",), b.MISSING),
    "wahf": T("How many Washington (WA) hospitals were rated the same for heart failure death rates between July 2022 and June 2025?",
              "", STATE, "WA", SAME, ("MORT_30_HF",), b.MISSING),
    "covisit": T("In Colorado (CO), what was the unplanned hospital visit rate after outpatient colonoscopy?",
                 "", VISITS, "CO", expected=b.NOFILE),
    "mnvisit": T("How often did unplanned hospital visits follow outpatient colonoscopy in Minnesota (MN)?",
                 "", VISITS, "MN", expected=b.NOFILE),
    "orvisit": T("After outpatient colonoscopy in Oregon (OR), what rate of unplanned hospital visits was reported?",
                 "", VISITS, "OR", expected=b.NOFILE),
    "usvisit": T("After an outpatient colonoscopy, what was the national rate of unplanned hospital visits?",
                 "", RETURNS, expected=b.NOFILE),
    "cofollow": T("What colonoscopy follow-up score was reported for Colorado (CO) in timely and effective care?",
                  "", "apyc-v239", "CO", expected=b.NOFILE),
    "mnfollow": T("For Minnesota (MN), what was the colonoscopy follow-up measure score?",
                  "", "apyc-v239", "MN", expected=b.NOFILE),
    "usfollow": T("For the national timely and effective care measure, what was the colonoscopy follow-up score?",
                  "", "isrn-hqyy", expected=b.NOFILE),
    "utreturn": T("For Utah (UT), what rate of readmissions followed hip or knee replacement surgery?",
                  "", VISITS, "UT", expected=b.NOFILE),
    "mnreturn": T("How often did patients have hospital readmissions after hip or knee replacement in Minnesota (MN)?",
                  "", VISITS, "MN", expected=b.NOFILE),
    "coreturn": T("What was the hospital readmission rate after hip and knee replacement in Colorado (CO)?",
                  "", VISITS, "CO", expected=b.NOFILE),
    "orreturn": T("For hip or knee replacement patients in Oregon (OR), what was the hospital readmission rate?",
                  "", VISITS, "OR", expected=b.NOFILE),
    "vahfr": T("What was the rate of readmissions among heart failure patients in Virginia (VA)?",
               "", VISITS, "VA", expected=b.NOFILE),
    "wahfr": T("For Washington (WA) heart failure patients, how many excess days in acute care were reported?",
               "", VISITS, "WA", expected=b.NOFILE),
    "usreturn": T("What national readmission rate did hospitals report for patients with pneumonia?",
                  "", RETURNS, expected=b.NOFILE),
    "ferries": T("How many ferries operated in Washington (WA) in 2024?", "", "", "WA", expected=b.ABSENT),
    "lumber": T("What was the national lumber output in 2024?", "", "", expected=b.ABSENT),
}


def verified(live=False):
    entries, files, _ = earlier_run.verified(live)
    earlier = [v for src in (b, base.e, base.t.old, base.t, base, earlier_run) for v in src.TASKS.values()]
    earlier.extend(x[0] for x in base.prior.panel.PANEL.values())
    require(len(TASKS) == 32)
    for task in TASKS.values():
        require(all(task.question != x.question and not (task.measures and base.t.cells(task) & base.t.cells(x))
                    for x in earlier))
        require(policy.prior.old.first.level(task.question) == ("State" if task.state else "National"))
        earlier.append(task)
    cards = base.t.old.policy.descriptions(entries, files)
    require(not any(word in (c["title"] + c["description"]).lower()
                    for c in cards.values() for word in ("ferries","lumber")))
    return entries, files, {k:base.evidence(task, files, entries) for k, task in TASKS.items()}


def schedule(j):
    require(j in (1, 2))
    jobs = [(m,k) for m in b.MODELS for k in TASKS]
    random.Random(21122001).shuffle(jobs)
    return jobs if j == 1 else jobs[::-1]


def save(name, value):
    with (ROOT / (name+".json")).open("xb") as stream:
        stream.write(b.snap.encode(value))


def get(name):
    return json.loads(b.snap.read_file(ROOT, name+".json", 1_500_000), object_pairs_hook=b.snap.unique)


def pins():
    modules = (__file__, policy.__file__, base.prior.sc.reader.__file__,
               base.prior.sc.s.previous.old.__file__, base.prior.sc.s.previous.old.replay.__file__)
    return dict(previous=earlier_run.pins(), code=[b.snap.digest(Path(f).read_bytes()) for f in modules])


def pair(j, m, k, live=False):
    def propose(tag, previous=None):
        name = f"{tag}-{j}-{m}-{k}"
        if live:
            save(name, base.e.generate(m, TASKS[k], "slots", previous))
        data = base.e.base.check_proposal(get(name))
        term = base.t.old.cap.validate(data["query"], "slots", previous is not None)
        return term, data["tokens"]

    first, cost = propose("initial")
    if first and " " in first:
        return first, base.e.limit(first, 1), cost, 0
    last, extra = propose("alternate", dict(query=first))
    require(not last or last.lower() != (first or "").lower())
    return first, last, cost, extra


def terms():
    require(pins() == get("plan"))
    return digest([pair(j,m,k) for j in (1,2) for m,k in schedule(j)])


def start():
    verified(True)
    require(ROOT.resolve() == ROOT)
    ROOT.mkdir(mode=0o700)
    save("plan", pins())
    for j in (1,2):
        for i,(m,k) in enumerate(schedule(j),1):
            pair(j,m,k,True)
            if not i % 16:
                print("terms", j, i, flush=True)
    verified(True)
    save("terms",terms())


if __name__ == "__main__":
    start()

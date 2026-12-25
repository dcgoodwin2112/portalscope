"""New held-out evaluation on the unchanged indexed snapshot."""
import json
from pathlib import Path
import random

from tools import cms_outcomes as base, cms_targeted_policy as policy

b, require, digest = base.b, base.require, base.digest
T, STATE, WORSE, SAME = b.Task, base.STATE, b.WORSE, base.SAME
VISITS, RETURNS = base.VISITS, base.RETURNS
ROOT = b.lab.ROOT / "targeted-recovery"

TASKS = {
    "kysepsis": T("How many Kentucky (KY) hospitals were rated worse on postoperative sepsis between July 2023 and June 2025?",
                  "", STATE, "KY", WORSE, ("PSI_13",), "2"),
    "lasepsis": T("In Louisiana (LA), how many hospitals rated worse on postoperative sepsis for July 2023 to June 2025?",
                  "", STATE, "LA", WORSE, ("PSI_13",), "0"),
    "azclot": T("In Arizona (AZ), how many hospitals were worse for the complication of perioperative pulmonary embolism or deep vein thrombosis during July 2023 through June 2025?",
                "", STATE, "AZ", WORSE, ("PSI_12",), "5"),
    "gawound": T("How many Georgia (GA) hospitals rated worse for complications involving postoperative wound dehiscence for July 2023 to June 2025?",
                 "", STATE, "GA", WORSE, ("PSI_14",), "0"),
    "makidney": T("How many Massachusetts (MA) hospitals were rated the same for postoperative acute kidney injury requiring dialysis from July 2023 to June 2025?",
                  "", STATE, "MA", SAME, ("PSI_10",), "44"),
    "oklung": T("How many Oklahoma (OK) hospitals were worse on iatrogenic pneumothorax during July 2023 through June 2025?",
                "", STATE, "OK", WORSE, ("PSI_06",), "1"),
    "kycost": T("How did Kentucky (KY) score for Medicare spending per hospital beneficiary during 2024?",
                "", base.SPENDING, "KY", "Score", ("MSPB-1",), "1.01"),
    "lacost": T("What was the Louisiana (LA) hospital Medicare spending per beneficiary score for 2024?",
                "", base.SPENDING, "LA", "Score", ("MSPB-1",), "1.06"),
    "ksrecall": T("For Kansas (KS), what was the breast cancer screening recall score for outpatient imaging from July 2024 to June 2025?",
                  "", base.IMAGING, "KS", "Score", ("OP_39",), "7.2"),
    "iagap": T("In Iowa (IA), what was the outpatient imaging breast cancer screening recall score minus the abdomen CT contrast score for the year ending June 2025?",
               "", base.IMAGING, "IA", "Score", ("OP_39","OP_10"), "2.6"),
    "kyjoint": T("How many Kentucky (KY) hospitals were rated worse for hip or knee replacement complications from April 2023 to March 2025?",
                 "", STATE, "KY", WORSE, base.JOINT, b.MISSING),
    "lajoint": T("How many Louisiana (LA) hospitals were rated the same for complications following hip and knee replacement between April 2023 and March 2025?",
                 "", STATE, "LA", SAME, base.JOINT, b.MISSING),
    "ksjoint": T("For Kansas (KS), how many hospitals rated worse on complications after hip or knee replacement from April 2023 through March 2025?",
                 "", STATE, "KS", WORSE, base.JOINT, b.MISSING),
    "okjoint": T("In Oklahoma (OK), how many hospitals rated the same for the hip and knee replacement complication measure during April 2023 through March 2025?",
                 "", STATE, "OK", SAME, base.JOINT, b.MISSING),
    "kypn": T("How many hospitals in Kentucky (KY) were rated worse on pneumonia patient mortality from July 2022 through June 2025?",
              "", STATE, "KY", WORSE, ("MORT_30_PN",), b.MISSING),
    "lahf": T("How many Louisiana (LA) hospitals were rated the same for heart failure death rates between July 2022 and June 2025?",
              "", STATE, "LA", SAME, ("MORT_30_HF",), b.MISSING),
    "ksami": T("How many Kansas (KS) hospitals were rated worse for the death rate among heart attack patients for July 2022 to June 2025?",
               "", STATE, "KS", WORSE, ("MORT_30_AMI",), b.MISSING),
    "okcopd": T("How many Oklahoma (OK) hospitals rated the same for COPD mortality during July 2022 to June 2025?",
                "", STATE, "OK", SAME, ("MORT_30_COPD",), b.MISSING),
    "kyreturn": T("In Kentucky (KY), what was the hospital readmission rate for hip or knee replacement patients?",
                  "", VISITS, "KY", expected=b.NOFILE),
    "lareturn": T("For hip and knee replacement surgery in Louisiana (LA), what was the unplanned readmission rate?",
                  "", VISITS, "LA", expected=b.NOFILE),
    "ksreturn": T("What rate of readmissions followed hip or knee replacement procedures in Kansas (KS)?",
                  "", VISITS, "KS", expected=b.NOFILE),
    "okreturn": T("After hip or knee replacement, what rate of hospital readmission did Oklahoma (OK) report?",
                  "", VISITS, "OK", expected=b.NOFILE),
    "usjoint": T("For hip and knee replacement patients, what was the national hospital readmission rate?",
                 "", RETURNS, expected=b.NOFILE),
    "kypnr": T("What rate of hospital readmission was reported for pneumonia patients in Kentucky (KY)?",
               "", VISITS, "KY", expected=b.NOFILE),
    "lahfr": T("What were the excess days in acute care for heart failure patients in Louisiana (LA)?",
               "", VISITS, "LA", expected=b.NOFILE),
    "ksamir": T("For heart attack patients in Kansas (KS), what hospital readmission rate was reported?",
                "", VISITS, "KS", expected=b.NOFILE),
    "okcopdr": T("What readmission rate did Oklahoma (OK) hospitals report for COPD patients?",
                 "", VISITS, "OK", expected=b.NOFILE),
    "uspn": T("What was the national measure of excess days in acute care for pneumonia patients?",
              "", RETURNS, expected=b.NOFILE),
    "usvisit": T("What was the national rate of unplanned hospital visits following outpatient colonoscopy?",
                 "", RETURNS, expected=b.NOFILE),
    "kycare": T("What was the timely and effective care score for colonoscopy follow-up in Kentucky (KY)?",
                "", "apyc-v239", "KY", expected=b.NOFILE),
    "dams": T("How many dams were inspected in Kentucky (KY) last year?", "", "", "KY", expected=b.ABSENT),
    "harvest": T("What was the national wheat harvest in 2024?", "", "", expected=b.ABSENT),
}


def verified(live=False):
    entries, files, _ = base.verified(live)
    earlier = [v for src in (b, base.e, base.t.old, base.t, base) for v in src.TASKS.values()]
    earlier.extend(x[0] for x in base.prior.panel.PANEL.values())
    require(len(TASKS) == 32)
    for task in TASKS.values():
        require(all(task.question != x.question and not (task.measures and base.t.cells(task) & base.t.cells(x))
                    for x in earlier))
        require(policy.old.first.level(task.question) == ("State" if task.state else "National"))
        earlier.append(task)
    cards = base.t.old.policy.descriptions(entries, files)
    require(not any(word in (c["title"] + c["description"]).lower()
                    for c in cards.values() for word in ("wheat","dams")))
    return entries, files, {k:base.evidence(task, files, entries) for k, task in TASKS.items()}


def schedule(j):
    require(j in (1, 2))
    jobs = [(m,k) for m in b.MODELS for k in TASKS]
    random.Random(21121855).shuffle(jobs)
    return jobs if j == 1 else jobs[::-1]


def save(name, value):
    with (ROOT / (name+".json")).open("xb") as stream:
        stream.write(b.snap.encode(value))


def get(name):
    return json.loads(b.snap.read_file(ROOT, name+".json", 1_500_000), object_pairs_hook=b.snap.unique)


def pins():
    return dict(previous=base.pins(), code=[b.snap.digest(Path(f).read_bytes())
                for f in (__file__, policy.__file__, policy.old.__file__)])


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

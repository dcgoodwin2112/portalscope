"""Fresh questions, answer checks and matched local search proposals."""
import json
import random
from pathlib import Path

from tools import cms_first_score as prior

t, b, require, digest = prior.t, prior.b, prior.require, prior.digest
T, e = b.Task, t.e
ROOT = b.lab.ROOT / "outcome-check"
NATIONAL, STATE = "qqw3-t4ie", "bs2r-24vh"
IMAGING, SPENDING = "if5v-4x48", "rs6n-9qwg"
VISITS, RETURNS = "4gkm-5ypv", "cvcs-xecj"
SAME, BETTER = "Number of Hospitals Same", "Number of Hospitals Better"
JOINT = ("COMP_HIP_KNEE",)

TASKS = {
    "joint": T("What national complication rate was reported after hip or knee replacement from April 2023 through March 2025?",
               "", NATIONAL, "", "National Rate", JOINT, "4.1"),
    "fall": T("For July 2023 to June 2025, what was the national rate of hospital fall-associated fractures?",
              "", NATIONAL, "", "National Rate", ("PSI_08",), "0.24"),
    "bleed": T("What was the national postoperative hemorrhage or hematoma rate from July 2023 to June 2025?",
               "", NATIONAL, "", "National Rate", ("PSI_09",), "2.25"),
    "lung": T("What was the national rate for postoperative respiratory failure between July 2023 and June 2025?",
              "", NATIONAL, "", "National Rate", ("PSI_11",), "8.15"),
    "wound": T("What national rate did hospitals report for postoperative wound dehiscence in July 2023 through June 2025?",
               "", NATIONAL, "", "National Rate", ("PSI_14",), "1.70"),
    "puncture": T("What was the national rate for abdominopelvic accidental puncture or laceration for July 2023 to June 2025?",
                  "", NATIONAL, "", "National Rate", ("PSI_15",), "1.04"),
    "nv": T("How many Nevada (NV) hospitals rated worse on postoperative wound dehiscence from July 2023 to June 2025?",
            "", STATE, "NV", b.WORSE, ("PSI_14",), "0"),
    "wi": T("For July 2023 to June 2025, how many Wisconsin (WI) hospitals were worse for postoperative respiratory failure?",
            "", STATE, "WI", b.WORSE, ("PSI_11",), "0"),
    "md": T("In Maryland (MD), how many hospitals rated the same for postoperative respiratory failure in July 2023 to June 2025?",
            "", STATE, "MD", SAME, ("PSI_11",), "38"),
    "tn": T("How many Tennessee (TN) hospitals rated the same on postoperative sepsis between July 2023 and June 2025?",
            "", STATE, "TN", SAME, ("PSI_13",), "49"),
    "mo": T("How many Missouri (MO) hospitals were better for pressure ulcer rate from July 2023 through June 2025?",
            "", STATE, "MO", BETTER, ("PSI_03",), "2"),
    "ind": T("For Indiana (IN), how many hospitals were rated worse on iatrogenic pneumothorax from July 2023 to June 2025?",
             "", STATE, "IN", b.WORSE, ("PSI_06",), "1"),
    "spend": T("What was the 2024 Medicare spending per beneficiary score in Nevada (NV)?",
               "", SPENDING, "NV", "Score", ("MSPB-1",), "1.05"),
    "cost": T("For 2024, what hospital Medicare spending score per patient did Wisconsin (WI) report?",
              "", SPENDING, "WI", "Score", ("MSPB-1",), "0.90"),
    "contrast": T("What was the Missouri (MO) score for abdomen CT use of contrast material in the year ending June 2025?",
                  "", IMAGING, "MO", "Score", ("OP_10",), "4.9"),
    "recall": T("For Indiana (IN), what outpatient imaging breast cancer screening recall score was recorded from July 2024 through June 2025?",
                "", IMAGING, "IN", "Score", ("OP_39",), "6.7"),
    "gap": T("In Nevada (NV) outpatient imaging, what was breast cancer screening recall minus abdomen CT contrast score in the year ending June 2025?",
             "", IMAGING, "NV", "Score", ("OP_39","OP_10"), "2.9"),
    "diff": T("For Wisconsin (WI), subtract the outpatient abdomen CT contrast score from the breast cancer screening recall score for July 2024 through June 2025.",
              "", IMAGING, "WI", "Score", ("OP_39","OP_10"), "0.8"),
    "jointnv": T("In Nevada (NV), how many hospitals were rated worse for complications after hip or knee replacement between April 2023 and March 2025?",
                 "", STATE, "NV", b.WORSE, JOINT, b.MISSING),
    "jointwi": T("How many Wisconsin (WI) hospitals were rated the same for hip and knee replacement complications from April 2023 through March 2025?",
                 "", STATE, "WI", SAME, JOINT, b.MISSING),
    "death": T("In Tennessee (TN), how many hospitals were rated better for heart failure death rates from July 2022 to June 2025?",
               "", STATE, "TN", BETTER, ("MORT_30_HF",), b.MISSING),
    "mortality": T("For Missouri (MO), how many hospitals rated worse on heart attack patient mortality for July 2022 to June 2025?",
                   "", STATE, "MO", b.WORSE, ("MORT_30_AMI",), b.MISSING),
    "returnnv": T("What was the unplanned readmission rate after hip or knee replacement in Nevada (NV)?",
                  "", VISITS, "NV", expected=b.NOFILE),
    "returnwi": T("In Wisconsin (WI), what rate of hospital readmission was reported following hip and knee replacement?",
                  "", VISITS, "WI", expected=b.NOFILE),
    "returnus": T("What was the national rate of unplanned hospital readmissions after hip or knee replacement?",
                  "", RETURNS, expected=b.NOFILE),
    "returnhf": T("For Tennessee (TN), what was the unplanned readmission rate for heart failure patients?",
                  "", VISITS, "TN", expected=b.NOFILE),
    "returnami": T("What national hospital readmission rate was reported for heart attack patients?",
                   "", RETURNS, expected=b.NOFILE),
    "visits": T("For Missouri (MO), what was the rate of unplanned hospital visits after outpatient procedures?",
                "", VISITS, "MO", expected=b.NOFILE),
    "followup": T("What national score was reported for colonoscopy follow-up in timely and effective care?",
                  "", "isrn-hqyy", expected=b.NOFILE),
    "maternal": T("What percentage of Maryland (MD) hospitals participated in maternal health quality initiatives?",
                  "", "by6q-6tc4", "MD", expected=b.NOFILE),
    "rail": T("How many railway stations were open in Nevada (NV) in 2024?", "", "", "NV", expected=b.ABSENT),
    "timber": T("What was the national volume of timber harvested in 2024?", "", "", expected=b.ABSENT),
}


def evidence(task, files, entries):
    if task.measures != JOINT:
        return b.evidence(task, files, entries)
    # The joint replacement series has its own reporting period.
    require(task.key in entries and len(JOINT) == 1)
    row, = [x for x in b.rows_for(files[task.key], task.state) if x["Measure ID"] == JOINT[0]]
    require((row["Start Date"], row["End Date"]) == ("04/01/2023", "03/31/2025"))
    require(row[task.field] == ("Not Available" if task.expected == b.MISSING else task.expected))
    return [row["row"]]


def verified(live=False):
    entries, files, _ = t.verified(live)
    earlier = [v for src in (b, e, t.old, t) for v in src.TASKS.values()]
    earlier.extend(p[0] for p in prior.panel.PANEL.values())
    require(len(TASKS) == 32)
    for task in TASKS.values():
        require(all(task.question != x.question and not (task.measures and t.cells(task) & t.cells(x))
                    for x in earlier))
        earlier.append(task)
        require(prior.policy.level(task.question) == ("State" if task.state else "National"))
    cards = t.old.policy.descriptions(entries, files)
    require(not any(w in (c["title"] + c["description"]).lower()
                    for w in ("railway", "timber") for c in cards.values()))
    return entries, files, {k: evidence(task, files, entries) for k, task in TASKS.items()}


def schedule(j):
    require(j in (1, 2))
    jobs = [(m, k) for m in b.MODELS for k in TASKS]
    random.Random(21121803).shuffle(jobs)
    return jobs if j == 1 else jobs[::-1]


def save(name, data):
    with (ROOT / (name+".json")).open("xb") as stream:
        stream.write(b.snap.encode(data))


def get(name):
    return json.loads(b.snap.read_file(ROOT, name+".json", 1_500_000), object_pairs_hook=b.snap.unique)


def pins():
    modules = [__file__, b.__file__, e.__file__, t.__file__, t.old.__file__, prior.__file__, prior.panel.__file__, prior.policy.__file__,
               prior.policy.baseline.__file__, prior.sc.__file__, prior.capture.__file__, prior.capture.cap.__file__]
    return dict(base=t.plan(), code=[b.snap.digest(Path(x).read_bytes()) for x in modules])


def pair(j, model, key, live=False):
    task = TASKS[key]

    def proposal(label, previous=None):
        name = f"{label}-{j}-{model}-{key}"
        if live:
            save(name, e.generate(model, task, "slots", previous))
        record = e.base.check_proposal(get(name))
        query = t.old.cap.validate(record["query"], "slots", previous is not None)
        return query, record["tokens"]

    first, cost = proposal("initial")
    if first and " " in first:
        return first, e.limit(first, 1), cost, 0
    last, retry = proposal("alternate", dict(query=first))
    require(not last or last.lower() != (first or "").lower())
    return first, last, cost, retry


def terms():
    require(get("plan") == pins())
    return digest([pair(j, m, k) for j in (1, 2) for m, k in schedule(j)])


def start():
    verified(True)
    require(ROOT.resolve() == ROOT)
    ROOT.mkdir(mode=0o700)
    save("plan", pins())
    for j in (1, 2):
        for i, (m, k) in enumerate(schedule(j), 1):
            pair(j, m, k, True)
            if not i % 16:
                print("terms", j, i, flush=True)
    verified(True)
    save("terms", terms())


if __name__ == "__main__":
    start()

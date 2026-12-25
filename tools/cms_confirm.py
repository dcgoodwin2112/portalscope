"""Frozen held-out questions and local subject proposals."""
from pathlib import Path
import json
import random
from tools import cms_relevance_search as old

e,b,require = old.e,old.b,old.require
ROOT = b.lab.ROOT/"confirmation"
T = b.Task
TASKS = {
    "fl":T("What was Florida's (FL) hospital Medicare spending score per beneficiary for 2024?",
           "", "rs6n-9qwg","FL","Score",("MSPB-1",),"1.02"),
    "nj":T("In New Jersey (NJ), what ratio was reported for Medicare hospital spending per patient in 2024?",
           "", "rs6n-9qwg","NJ","Score",("MSPB-1",),"1.08"),
    "mn":T("How did Minnesota (MN) score on Medicare spending per beneficiary for 2024?",
           "", "rs6n-9qwg","MN","Score",("MSPB-1",),"0.90"),
    "ga":T("For Georgia (GA) hospital care, what was the 2024 Medicare spending per patient score?",
           "", "rs6n-9qwg","GA","Score",("MSPB-1",),"0.97"),
    "ct":T("What score did outpatient imaging report for abdomen CT use of contrast material in Arizona (AZ) for the year ending June 2025?",
           "", "if5v-4x48","AZ","Score",("OP_10",),"3.8"),
    "va":T("What was Virginia's (VA) abdomen CT contrast material score for July 2024 to June 2025?",
           "", "if5v-4x48","VA","Score",("OP_10",),"4.8"),
    "il":T("In Illinois (IL) outpatient imaging, what was the breast cancer screening recall score for the year ending June 2025?",
           "", "if5v-4x48","IL","Score",("OP_39",),"9.7"),
    "co":T("What was Colorado's (CO) breast cancer screening recall score from July 2024 to June 2025?",
           "", "if5v-4x48","CO","Score",("OP_39",),"8.7"),
    "gap":T("In North Carolina (NC), by how much did the outpatient imaging breast cancer screening recall score exceed the abdomen CT contrast score for the year ending June 2025?",
            "", "if5v-4x48","NC","Score",("OP_39","OP_10"),"2.2"),
    "diff":T("For Michigan (MI) outpatient imaging, subtract the abdomen CT contrast score from the breast cancer screening recall score for July 2024 through June 2025.",
             "", "if5v-4x48","MI","Score",("OP_39","OP_10"),"1.5"),
    "ami":T("What national death rate for heart attack patients did hospitals report for July 2022 to June 2025?",
            "", "qqw3-t4ie","","National Rate",("MORT_30_AMI",),"11.9"),
    "copd":T("Among COPD patients, what was the national hospital death rate from July 2022 through June 2025?",
             "", "qqw3-t4ie","","National Rate",("MORT_30_COPD",),"8.6"),
    "ulcer":T("What was the national pressure ulcer rate for hospital complications from July 2023 through June 2025?",
              "", "qqw3-t4ie","","National Rate",("PSI_03",),"0.55"),
    "lungs":T("For July 2023 through June 2025, what national rate did hospitals report for iatrogenic pneumothorax?",
              "", "qqw3-t4ie","","National Rate",("PSI_06",),"0.18"),
    "clot":T("What was the national hospital complication rate for perioperative pulmonary embolism or deep vein thrombosis in July 2023 to June 2025?",
             "", "qqw3-t4ie","","National Rate",("PSI_12",),"3.31"),
    "sepsis":T("What was the national postoperative sepsis rate for July 2023 through June 2025?",
               "", "qqw3-t4ie","","National Rate",("PSI_13",),"4.89"),
    "fracture":T("How many Illinois (IL) hospitals were rated worse for in-hospital fall-associated fractures between July 2023 and June 2025?",
                 "", "bs2r-24vh","IL",b.WORSE,("PSI_08",),"0"),
    "wound":T("In Pennsylvania (PA), how many hospitals were rated worse for postoperative wound dehiscence during July 2023 to June 2025?",
              "", "bs2r-24vh","PA",b.WORSE,("PSI_14",),"0"),
    "dialysis":T("How many Arizona (AZ) hospitals were rated worse for postoperative acute kidney injury requiring dialysis in July 2023 through June 2025?",
                 "", "bs2r-24vh","AZ",b.WORSE,("PSI_10",),"2"),
    "bleed":T("In North Carolina (NC), how many hospitals were rated the same for postoperative hemorrhage or hematoma for July 2023 to June 2025?",
              "", "bs2r-24vh","NC","Number of Hospitals Same",("PSI_09",),"78"),
    "breathing":T("How many Pennsylvania (PA) hospitals were rated better on postoperative respiratory failure during July 2023 to June 2025?",
                  "", "bs2r-24vh","PA","Number of Hospitals Better",("PSI_11",),"4"),
    "embolism":T("For Illinois (IL) hospital complications during July 2023 to June 2025, how many hospitals were rated worse for perioperative pulmonary embolism or deep vein thrombosis?",
                 "", "bs2r-24vh","IL",b.WORSE,("PSI_12",),"6"),
    "missingami":T("In Illinois (IL), how many hospitals were rated the same for heart attack patient death rates in July 2022 to June 2025?",
                   "", "bs2r-24vh","IL","Number of Hospitals Same",("MORT_30_AMI",),b.MISSING),
    "missingpn":T("How many hospitals in Arizona (AZ) were rated worse for pneumonia patient death rates from July 2022 to June 2025?",
                  "", "bs2r-24vh","AZ",b.WORSE,("MORT_30_PN",),b.MISSING),
    "care":T("What national result was reported for cataract surgery outcomes in timely and effective care?",
             "", "isrn-hqyy",expected=b.NOFILE),
    "followup":T("In Virginia (VA), what score did hospitals report for colonoscopy follow-up in timely and effective care?",
                 "", "apyc-v239","VA",expected=b.NOFILE),
    "returns":T("For the national unplanned hospital visits measures, what was the excess days in acute care result for heart failure?",
                "", "cvcs-xecj",expected=b.NOFILE),
    "readmit":T("For Colorado (CO), what was the unplanned hospital readmission rate after hip or knee replacement?",
                "", "4gkm-5ypv","CO",expected=b.NOFILE),
    "maternal":T("What national percentage of hospitals participated in a maternal health quality initiative?",
                 "", "anxg-51lp",expected=b.NOFILE),
    "mental":T("In Michigan (MI), what was the screening for metabolic disorders rate in inpatient psychiatric facilities?",
               "", "dc76-gh7x","MI",expected=b.NOFILE),
    "roads":T("How many road bridges were inspected in Minnesota (MN) in 2024?","","","MN",expected=b.ABSENT),
    "housing":T("What was the national count of housing permits issued in 2024?","","",expected=b.ABSENT),
}


def cells(t):
    return {(t.key,t.state,t.field,m) for m in t.measures} or ({(t.key,)} if t.key else set())


def verified(live=False):
    entries,files,_ = old.verified(live)
    prior = [*b.TASKS.values(),*e.TASKS.values(),*old.TASKS.values()]
    seen = set().union(*(cells(t) for t in prior))
    require(len(TASKS)==32 and not any(word in (x["title"]+x["description"]).lower()
            for word in ("bridge","housing") for x in old.policy.descriptions(entries,files).values()))
    for t in TASKS.values():
        require(t.question not in {v.question for v in prior} and not cells(t)&seen)
        seen.update(cells(t))
    return entries,files,{k:b.evidence(t,files,entries) for k,t in TASKS.items()}


def schedule(j):
    require(j in (1,2))
    jobs = [(m,k) for m in b.MODELS for k in TASKS]
    random.Random(122132).shuffle(jobs)
    return jobs if j==1 else jobs[::-1]


def save(name,value):
    with (ROOT/(name+".json")).open("xb") as stream:
        stream.write(b.snap.encode(value))


def get(name):
    return json.loads(b.snap.read_file(ROOT,name+".json",1_500_000),object_pairs_hook=b.snap.unique)


def plan():
    return dict(base=old.freeze(),generator=b.snap.digest(Path(__file__).read_bytes()),
                tasks=e.prior.digest({k:vars(t) for k,t in TASKS.items()}))


def proposal(j,m,k):
    return e.base.check_proposal(get(f"q-{j}-{m}-{k}"))


def seal():
    require(plan()==get("plan"))
    return e.prior.digest([proposal(j,m,k) for j in (1,2) for m,k in schedule(j)])


def start():
    verified(True)
    ROOT.mkdir(mode=0o700)
    save("plan",plan())
    for j in (1,2):
        for i,(m,k) in enumerate(schedule(j),1):
            save(f"q-{j}-{m}-{k}",e.base.check_proposal(e.generate(m,TASKS[k],"slots")))
            if i%16==0:
                print("proposals",j,i,flush=True)
    verified(True)
    save("initial",seal())


if __name__=="__main__":
    start()

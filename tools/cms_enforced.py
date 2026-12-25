"""Fresh CMS tasks and two enforced search policies for the isolated research lab."""
import json
from pathlib import Path
import random
import re

from tools import cms_queries as prior

base = prior.base
b = prior.b
require = b.require
ROOT = b.lab.ROOT / "enforced"
ARMS = ("plain", "subject", "clip", "slots")
GENERATED = ("plain", "subject", "slots")
HARD = ("clip", "slots")
T = b.Task
TASKS = {
    "ratio": T("For calendar 2024, what was the US Medicare hospital spending score per patient, expressed as a ratio?",
               "Spending", "3n5g-6b7f", "", "Score", ("MSPB_1",), "0.99"),
    "texas": T("How did Texas (TX) score on Medicare hospital spending per beneficiary during 2024?",
               "Spending", "rs6n-9qwg", "TX", "Score", ("MSPB-1",), "1.03"),
    "screen": T("For the year ending June 2025, what national score was reported for breast cancer screening recalls in outpatient imaging?",
                "Imaging", "di9i-zzrc", "", "Score", ("OP_39",), "9"),
    "abdomen": T("In Texas (TX), what score did outpatient imaging report for abdomen CT use of contrast material from July 2024 to June 2025?",
                 "Imaging", "if5v-4x48", "TX", "Score", ("OP_10",), "8"),
    "gap": T("For Washington (WA) outpatient imaging in the year ending June 2025, subtract the abdomen CT contrast score from the breast cancer screening recall score. What is the difference?",
             "Imaging", "if5v-4x48", "WA", "Score", ("OP_39","OP_10"), "0.5"),
    "pneumonia": T("What national death rate was reported for pneumonia patients in hospital outcomes for July 2022 to June 2025?",
                   "Deaths", "qqw3-t4ie", "", "National Rate", ("MORT_30_PN",), "15.2"),
    "respiratory": T("In Florida (FL), how many hospitals were rated the same for postoperative respiratory failure rate between July 2023 and June 2025?",
                     "Complications", "bs2r-24vh", "FL", "Number of Hospitals Same", ("PSI_11",), "145"),
    "bleeding": T("How many Florida (FL) hospitals were rated worse for postoperative hemorrhage or hematoma in July 2023 through June 2025?",
                  "Complications", "bs2r-24vh", "FL", b.WORSE, ("PSI_09",), "0"),
    "copd": T("For July 2022 through June 2025, how many Florida (FL) hospitals were rated better for the death rate among COPD patients?",
              "Deaths", "bs2r-24vh", "FL", "Number of Hospitals Better", ("MORT_30_COPD",), b.MISSING),
    "maternal": T("What percentage of hospitals in Texas (TX) reported participating in a maternal health quality initiative?",
                  "Maternal", "by6q-6tc4", "TX", expected=b.NOFILE),
    "psychiatric": T("What national rate of physical restraint was reported for inpatient psychiatric facilities?",
                     "Psychiatric", "s5xg-sys6", expected=b.NOFILE),
    "absent": T("How many passengers boarded public transit buses in Florida (FL) in 2024?",
                "transit", "", "FL", expected=b.ABSENT),
}


def verified():
    doc, files = b.snap.read(b.lab.ROOT/"source", b.lab.APPROVED)
    entries = {e["id"]:e for e in doc["entries"]}
    require(not any("transit" in e["title"].lower() for e in entries.values()))
    require(len(TASKS) == 12 and len(entries) == 21)
    for t in TASKS.values():
        require(t.question not in {u.question for u in b.TASKS.values()})
        if t.key:
            for u in b.TASKS.values():
                if (t.key, t.state, t.field) == (u.key, u.state, u.field):
                    require(t.measures and not set(t.measures).intersection(u.measures))
    keys = {k:b.evidence(t, files, entries) for k,t in TASKS.items()}
    return entries, files, keys


def schedule(j, arms=ARMS):
    require(j in (1,2))
    pairs = [(m,k) for m in b.MODELS for k in TASKS]
    random.Random(211226).shuffle(pairs)
    jobs = []
    for i,(m,k) in enumerate(pairs):
        offset = i % len(arms)
        jobs.extend((m,k,a) for a in arms[offset:]+arms[:offset])
    return jobs if j == 1 else jobs[::-1]


def keyword(value):
    return (type(value) is str and bool(re.fullmatch("[A-Za-z]{1,24}", value))
            and b.st.checked({"query":value}) == value)


def parse(args, single):
    allowed = {"topic"} if single else {"topic","modifier"}
    if type(args) is not dict or not set(args) <= allowed or not keyword(args.get("topic")):
        return None
    first, second = args["topic"], args.get("modifier","")
    if second != "" and (not keyword(second) or first.lower() == second.lower()):
        return None
    return b.st.checked({"query":first+" "+second if second else first})


def limit(text, size):
    require(size in (1,2))
    if text is None:
        return None
    require(b.st.checked(dict(query=text)) == text)
    result = " ".join(text.split(" ")[:size])
    require(b.st.checked(dict(query=result)) == result)
    return result


def generate(model, task, arm, previous=None):
    if arm in ("plain","subject"):
        return prior.proposal(model, task, arm, previous)
    require(arm in HARD)
    single = previous is not None
    fields = dict(topic=dict(type="string", pattern="^[A-Za-z]{1,24}$",
                             description="One broad topic word. This should work by itself."))
    if not single:
        fields["modifier"] = dict(type="string", pattern="^[A-Za-z]{0,24}$",
                                  description="One more topic word, or an empty string.")
    tool = b.tool("search","Find a dataset by subject. One word per field.",**fields)
    tool["schema"]["required"] = ["topic"]
    instruction = ("Call search with the broad subject of the dataset. Use only a single word in each field. "
                   "Save place, dates, units, specific measures and calculations for later.")
    extra = {}
    if single:
        instruction += " The earlier attempt failed. Try one different subject word."
        if previous["query"]:
            extra["previous"] = previous["query"]
    args, tokens = b.ask(model, task, instruction, tool, **extra)
    term = parse(args, single)
    if single and term and term.lower() == (previous["query"] or "").lower():
        term = None
    return dict(query=term, tokens=tokens)


def save(name, value):
    with (ROOT/name).open("xb") as f:
        f.write(b.snap.encode(value))


def get(name):
    return json.loads(b.snap.read_file(ROOT, name, 1_500_000), object_pairs_hook=b.snap.unique)


def pins():
    require(b.runtime.installation() == json.loads(base.ANCHOR.read_text()))
    return verified()


def plan():
    return dict(generator=b.snap.digest(Path(__file__).read_bytes()), lab=prior.identity())


def initial():
    require(plan() == get("plan.json"))
    return prior.digest([base.check_proposal(get(f"q-{j}-{m}-{k}-{a}.json"))
                         for j in (1,2) for m,k,a in schedule(j,GENERATED)])


def start():
    pins()
    ROOT.mkdir(mode=0o700)
    save("plan.json",plan())
    for j in (1,2):
        for i,(m,k,a) in enumerate(schedule(j,GENERATED),1):
            proposal = generate(m,TASKS[k],a)
            save(f"q-{j}-{m}-{k}-{a}.json",base.check_proposal(proposal))
            if i % 18 == 0:
                print("pass",j,"proposals",i,flush=True)
    pins()
    save("initial.json",initial())


if __name__ == "__main__":
    start()

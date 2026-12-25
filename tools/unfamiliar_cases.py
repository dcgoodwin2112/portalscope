"""Fictional 2025 hospital rates. No benchmark labels in search requests."""
import csv
import io
import random
from tools import cms_baseline as b

# Question, correct catalogue card, competing card. Written independently.
PAIRS = (
    ("What was the national rate of readmissions for diabetes patients in 2025?",
     "Diabetes Readmissions - National",
     "National rate of hospital readmissions among patients admitted for diabetes, reporting year 2025.",
     "Diabetes Deaths - National",
     "National rate of deaths among patients admitted to hospital for diabetes, reporting year 2025."),
    ("In Ohio (OH), what was the rate of readmissions for sepsis patients treated at rural hospitals in 2025?",
     "Sepsis Readmissions at Rural Hospitals - State",
     "State-level rate of readmissions among sepsis patients treated at rural hospitals only, 2025.",
     "Sepsis Readmissions at Urban Hospitals - State",
     "State-level rate of readmissions among sepsis patients treated at urban hospitals only, 2025."),
    ("What was the national rate of unplanned visits after cataract surgery in 2025?",
     "Cataract Surgery Unplanned Visits - National",
     "National rate of unplanned hospital visits following outpatient cataract surgery, reporting year 2025.",
     "Cataract Surgery Complications - National",
     "National rate of surgical complications recorded during or after cataract surgery, reporting year 2025."),
    ("In Ohio (OH), what was the rate of unplanned visits after hernia repair in 2025?",
     "Hernia Repair Unplanned Visits - State",
     "State-level rate of unplanned hospital visits following hernia repair procedures, reporting year 2025.",
     "Hernia Repair Readmissions - State",
     "State-level rate of inpatient readmissions following hernia repair procedures, reporting year 2025."),
    ("What was the national mortality rate for children with kidney failure in 2025?",
     "Kidney Failure Deaths Among Children - National",
     "National rate of deaths among pediatric patients under age eighteen with kidney failure, 2025.",
     "Kidney Failure Deaths Among Older Adults - National",
     "National rate of deaths among patients aged sixty-five and older with kidney failure, 2025."),
    ("In Ohio (OH), what was the mortality rate for pancreatitis patients in 2025?",
     "Pancreatitis Deaths - State",
     "State-level rate of deaths among patients admitted to hospital for pancreatitis, reporting year 2025.",
     "Pancreatitis Readmissions - State",
     "State-level rate of hospital readmissions among patients admitted for pancreatitis, reporting year 2025."),
    ("What was the national rate of complications after spinal fusion surgery in 2025?",
     "Spinal Fusion Complications - National",
     "National rate of surgical complications following spinal fusion procedures, reporting year 2025.",
     "Spinal Fusion Unplanned Visits - National",
     "National rate of unplanned hospital visits following spinal fusion procedures, reporting year 2025."),
    ("In Ohio (OH), what was the rate of complications after gallbladder removal in 2025?",
     "Gallbladder Removal Complications - State",
     "State-level rate of surgical complications following gallbladder removal, reporting year 2025.",
     "Gallbladder Removal Deaths - State",
     "State-level rate of deaths among patients following gallbladder removal surgery, reporting year 2025."),
)
VALUES = (("7.6","3.2"), ("11.8","9.2"), ("1.3","0.4"), ("5.4","2.2"),
          ("0","14.3"), ("1.7","8.2"), ("6.2","10.1"), ("3.9","0.2"))
ABSENT = ("What was the national rate of readmissions for silicosis in 2025?",
          "In Ohio (OH), what was the rate of complications after tympanoplasty in 2025?")


def ids():
    keys = [f"ps26-{i:04}" for i in range(1, 17)]
    random.Random(21122329).shuffle(keys)
    return tuple(zip(keys[::2], keys[1::2], strict=True))


def cases():
    tasks, entries, files, partners = {}, {}, {}, {}
    for i, (pair, rates, keys) in enumerate(zip(PAIRS, VALUES, ids(), strict=True)):
        question = pair[0]
        state = "OH" if "(OH)" in question else ""
        tasks[i] = b.Task(question, "", keys[0], state, "Score", (), rates[0])
        partners[i] = keys[1]
        for j, key in enumerate(keys):
            title, description = pair[1+2*j:3+2*j]
            b.require(title.endswith(" - State" if state else " - National"))
            entries[key] = dict(id=key, file=key+".csv", title=title, description=description,
                                publisher="PortalScope fictional hospital series",
                                issued="2026-01-10", modified="2026-01-10", keywords=["simulation"])
            stream = io.StringIO()
            writer = csv.writer(stream)
            writer.writerow((["State"] if state else []) +
                            ["Measure ID","Measure Name","Score","Start Date","End Date"])
            for region in (["MI","OH"] if state else [""]):
                for year in ((2025, 2024) if (i+j) % 2 else (2024, 2025)):
                    value = rates[j] if year == 2025 and region == state else str(21+i+j)
                    writer.writerow(([region] if state else []) + [key, title, value,
                                    f"01/01/{year}", f"12/31/{year}"])
            body = stream.getvalue().encode()
            files[key] = (body, *b.snap.table(body))
    for i, question in enumerate(ABSENT, 8):
        tasks[i] = b.Task(question, "", "", "OH" if "(OH)" in question else "", expected=b.ABSENT)
    return tasks, entries, files, partners


def evidence(tasks, entries, files):
    cited = {}
    for i, t in tasks.items():
        if t.expected == b.ABSENT:
            b.require(not t.key)
            cited[i] = []
            continue
        rows = b.rows_for(files[t.key], t.state)
        selected = [r for r in rows if r["Measure ID"] == t.key and r["Measure Name"] == entries[t.key]["title"]
                    and r["Start Date"] == "01/01/2025" and r["End Date"] == "12/31/2025"]
        b.require(len(selected) == 1 and selected[0][t.field] == t.expected)
        cited[i] = [selected[0]["row"]]
    return cited


def schedule(j):
    b.require(j in (1, 2))
    order = [(m, i) for m in b.MODELS for i in range(10)]
    random.Random(21122330).shuffle(order)
    return order if j == 1 else order[::-1]

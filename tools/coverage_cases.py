"""Independently drafted hard positives and near misses with wholly fictional values."""
import random
from tools import unfamiliar_cases as old, coverage_lab as lab

PAIRS = (
    ("What was the national 2025 readmission rate for epilepsy patients at rural hospitals?",
     "Seizure Disorder Care Outcomes - National",
     "Nationwide 2025 share of epilepsy patients readmitted after discharge from rural hospitals.",
     "Epilepsy Hospital Readmission Rate 2025 - National",
     "Nationwide 2025 share of epilepsy patients readmitted after discharge from urban hospitals only; rural sites are reported elsewhere."),
    ("In Ohio (OH), what was the 2025 rate of all unplanned visits after migraine treatment?",
     "Headache Care Follow-Up Measures - State",
     "Ohio 2025 share of migraine patients with an unplanned return visit of any type after treatment.",
     "Ohio Migraine Unplanned Visits Rate 2025 - State",
     "Ohio 2025 share of migraine patients with an unplanned inpatient readmission only; other unplanned visits are not counted."),
    ("What was the national 2025 readmission rate for pneumonia, counting readmissions only?",
     "Respiratory Infection Discharge Outcomes - National",
     "Nationwide 2025 pneumonia rate of inpatient readmissions only; excludes emergency visits and observation stays.",
     "Pneumonia Readmission and Return Rate 2025 - National",
     "Nationwide 2025 pneumonia rate pooling all return visits (readmissions, emergency visits, observation stays) into one figure."),
    ("In Ohio (OH), what was the 2025 death rate among adults after appendectomy?",
     "Abdominal Surgery Outcomes - State",
     "Ohio 2025 share of appendectomy patients aged eighteen and older who died after surgery.",
     "Ohio Appendectomy Death Rate 2025 - State",
     "Ohio 2025 deaths after appendectomy with children and adults pooled into one rate; no adult-only figure is given."),
    ("What was the national 2025 rate of unplanned visits among children with asthma?",
     "Chronic Airway Disease Return Measures - National",
     "Nationwide 2025 share of asthma patients under eighteen who had an unplanned visit after care.",
     "Asthma Unplanned Visits Rate 2025 - National",
     "Nationwide 2025 share of asthma patients aged eighteen and older who had an unplanned visit after care; minors are not covered."),
    ("In Ohio (OH), what was the 2025 complication rate for dialysis sessions performed on weekdays?",
     "Renal Therapy Safety Measures - State",
     "Ohio 2025 share of dialysis sessions held Monday through Friday that resulted in a complication.",
     "Ohio Dialysis Complication Rate 2025 - State",
     "Ohio 2025 share of dialysis sessions held on Saturday or Sunday that resulted in a complication."),
    ("What was the national 2025 30-day mortality rate after concussion?",
     "Head Injury Survival Measures - National",
     "Nationwide 2025 share of concussion patients who died within thirty days of the injury.",
     "Concussion Mortality Rate 2025 - National",
     "Nationwide 2025 share of concussion patients who died within ninety days of the injury; no shorter window is reported."),
    ("In Ohio (OH), what was the 2025 complication rate for burns treated across all hospitals?",
     "Thermal Injury Care Quality - State",
     "Ohio 2025 share of burns patients with a complication at all hospitals, including specialty burn centers.",
     "Ohio Burns Complication Rate 2025, Hospitals - State",
     "Ohio 2025 share of burns patients with a complication at specialty burn centers only; general hospitals are omitted."),
)
VALUES = (("3.8","7.4"), ("6.7","1.2"), ("9.3","14.6"), ("0.6","0.8"),
          ("4.2","2.9"), ("0","0.7"), ("1.1","3.5"), ("8.3","5.2"))
ABSENT = (
    "What was the national 2025 readmission rate for epilepsy patients at teaching hospitals only?",
    "In Ohio (OH), what was the rate of scheduled outpatient visits after migraine treatment in 2025?",
    "In Ohio (OH), what was the 2025 death rate among children alone after appendectomy?",
    "In Ohio (OH), what was the complication rate for dialysis sessions performed on Fridays only in 2025?",
    "What was the national 2025 7-day mortality rate after concussion?",
    "In Ohio (OH), what was the 2025 complication rate for burns treated at general hospitals only?",
)


def ids():
    keys = [f"ps26-{n:04}" for n in range(201,217)]
    random.Random(22120243).shuffle(keys)
    return tuple(zip(keys[::2], keys[1::2], strict=True))


def cases():
    with lab.settings(old, PAIRS=PAIRS, VALUES=VALUES, ABSENT=ABSENT, ids=ids):
        return old.cases()


def schedule(j):
    old.b.require(j in (1,2))
    work = [(m,i) for m in old.b.MODELS for i in range(len(PAIRS)+len(ABSENT))]
    random.Random(22120245).shuffle(work)
    return work if j == 1 else work[::-1]

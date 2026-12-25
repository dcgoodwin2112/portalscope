"""Fictional rates and independent contrast questions. No rate appears in a card."""
import random
from tools import unfamiliar_cases as old, coverage_lab as helper

PAIRS = (
    ("In 2025, what was the national 30-day readmission rate after an inpatient cellulitis stay for adults 65-79, leaving out hospice transfers?",
     "Return Stays After Skin Infection Care, Ages 65-79 - National",
     "2025 national 30-day readmission rate after inpatient cellulitis stays, ages 65-79. Excludes hospice transfers. Falls counted separately.",
     "Cellulitis Readmissions and Emergency Returns, Ages 65+ - National",
     "2025 national rate of admission within 72 hours of an emergency cellulitis visit, ages 65+. Excludes observation stays. Not a readmission rate."),
    ("For Ohio (OH) in 2025, what was the rate of outpatient rehab visits within 90 days of a stroke admission for patients 45-64, excluding nursing facility discharges?",
     "Post-Discharge Rehab Follow-Up, Ages 45-64 - State",
     "2025 Ohio (OH) rate of outpatient rehab visits within 90 days of a stroke admission, ages 45-64. Excludes nursing facility discharges. Cardiac rehab not counted.",
     "Stroke Follow-Up and Return Visits, Ages 45+ - State",
     "2025 Ohio (OH) rate of emergency department returns within 30 days of a stroke admission, ages 45+. Excludes interhospital transfers. Not rehab follow-up."),
    ("What was the 2025 national inpatient readmission rate within 14 days for jaundice in newborns aged 0-28 days, excluding preterm births?",
     "Early Newborn Return Stays After Phototherapy, 0-28 Days - National",
     "2025 national inpatient readmission rate within 14 days for jaundice, ages 0-28 days. Excludes preterm births. Feeding-related returns reported elsewhere.",
     "Jaundice Readmissions and Clinic Visits, Infants - National",
     "2025 national rate of outpatient clinic visits for jaundice within 7 days of birth, ages 0-1 years. Excludes emergency visits. Not an inpatient readmission measure."),
    ("In 2025, what was the Ohio (OH) rate of unplanned emergency visits within 7 days of same-day thyroid surgery for adults 18-64, excluding repeat operations?",
     "Unplanned Returns After Same-Day Neck Surgery, Ages 18-64 - State",
     "2025 Ohio (OH) rate of unplanned emergency visits within 7 days of same-day thyroid surgery, ages 18-64. Excludes repeat operations. Gallbladder cases not included.",
     "Thyroid Surgery Emergency Returns and Admissions, Ages 18+ - State",
     "2025 Ohio (OH) inpatient admission rate within 30 days of thyroid surgery, ages 18+. Excludes emergency operations. Not a 7-day emergency visit rate."),
    ("What was the 2025 national rate of delirium during inpatient stays after hip surgery for patients 75-89, excluding those with a prior dementia diagnosis?",
     "Acute Confusion During Orthopedic Stays, Ages 75-89 - National",
     "2025 national delirium rate during inpatient stays after hip surgery, ages 75-89. Excludes prior dementia diagnoses. Falls tracked separately.",
     "Delirium After Surgery and Critical Care, Ages 65+ - National",
     "2025 national delirium rate within 48 hours of intensive care admission, ages 65+. Excludes sedated ventilated patients. Not specific to hip surgery."),
    ("In Ohio (OH) for 2025, what was the rate of outpatient follow-up visits within 1 day of sinus surgery for patients 60-74, excluding combined ear procedures?",
     "Next-Day Nasal Procedure Checks, Ages 60-74 - State",
     "2025 Ohio (OH) rate of outpatient follow-up visits within 1 day of sinus surgery, ages 60-74. Excludes combined ear procedures. Tonsil cases separate.",
     "Sinus Surgery Follow-Up and Emergency Visits, Ages 60+ - State",
     "2025 Ohio (OH) rate of emergency visits within 30 days of sinus surgery, ages 60+. Excludes revision operations. Not a next-day follow-up rate."),
    ("What was the 2025 national rate of inpatient transfusion for anemia among women aged 15-44 during delivery stays, excluding cesarean births?",
     "Blood Product Use in Delivery Stays, Ages 15-44 - National",
     "2025 national rate of inpatient transfusion for anemia during delivery stays, ages 15-44. Excludes cesarean births. Hemorrhage coded separately.",
     "Anemia in Delivery and Postpartum Visits, Ages 15-49 - National",
     "2025 national rate of outpatient visits for anemia within 6 weeks after delivery, ages 15-49. Excludes telehealth visits. Not a transfusion measure."),
    ("For Ohio (OH) in 2025, what was the rate of repeat emergency visits within 60 days for gout among men aged 40-59, excluding visits that ended in admission?",
     "Repeat Urgent Joint Flare Encounters, Men 40-59 - State",
     "2025 Ohio (OH) rate of repeat emergency visits within 60 days for gout, men ages 40-59. Excludes visits ending in admission. Arthritis visits not included.",
     "Gout Emergency Visits and Admissions, Ages 40+ - State",
     "2025 Ohio (OH) inpatient admission rate within 60 days of an emergency visit for gout, ages 40+. Excludes kidney transplant recipients. Not a repeat visit rate."),
)
VALUES = [["18.4","41.7"],["62.3","12.9"],["3.6","9.8"],["4.2","2.7"],["21.5","33.1"],["88.6","1.9"],["2.3","7.4"],["14.8","5.6"]]
ABSENT = [
    "What was the 2025 national cellulitis readmission rate broken down by payer type?",
    "What was the 2025 Ohio (OH) stroke rehab follow-up rate split by rural versus urban hospitals?",
    "What was the 2025 national jaundice readmission rate broken down by birth weight category?",
    "What was the 2025 Ohio (OH) thyroid surgery return visit rate split by open versus endoscopic approach?",
    "What was the 2025 national delirium rate broken down by hospital bed size?",
    "What was the 2025 Ohio (OH) sinus surgery follow-up rate broken down by sex?"
]
REVERSE = [
    "At the national level in 2025, what share of emergency visits for cellulitis among adults 65 and older led to admission within 72 hours, not counting observation stays?",
    "In Ohio (OH) during 2025, how often did stroke patients aged 45 and up return to the emergency department within 30 days, with interhospital transfers left out?",
    "In 2025, what was the national rate of outpatient clinic visits for jaundice within 7 days of birth among infants aged 0-1 years, excluding emergency visits?",
    "For Ohio (OH) in 2025, what was the inpatient admission rate within 30 days of thyroid surgery for adults 18 and older, not counting emergency operations?",
    "In 2025, what was the national rate of delirium recorded within 48 hours of intensive care admission for adults 65 and over, excluding sedated ventilated patients?",
    "What was the 2025 Ohio (OH) rate of emergency visits within 30 days of sinus surgery among patients 60 and older, excluding revision operations?",
    "In 2025, what was the national rate of outpatient visits for anemia within 6 weeks after delivery for women 15-49, excluding telehealth visits?",
    "In 2025, what was the Ohio (OH) inpatient admission rate for gout within 60 days of an emergency visit among adults 40 and older, excluding kidney transplant recipients?",
    "What was the 2025 national anemia transfusion rate in delivery stays broken down by census region?",
    "What was the 2025 Ohio (OH) gout emergency visit rate broken down by county?",
    "What was the national 2025 60-day readmission rate for cellulitis patients aged 65-79?",
    "In Ohio (OH) in 2025, what was the rate of outpatient rehab visits within 14 days of a stroke admission for ages 45-64?",
    "What was the 2025 national inpatient jaundice readmission rate for newborns aged 0-7 days only?",
    "What was the rate of scheduled outpatient visits within 7 days of thyroid surgery for adults 18-64 in Ohio (OH) in 2025?"
]


def ids():
    keys = [f"ps26-{n:04}" for n in range(301,317)]
    random.Random(221239).shuffle(keys)
    return tuple(zip(keys[::2],keys[1::2],strict=True))


def cases():
    with helper.settings(old, PAIRS=PAIRS, VALUES=VALUES, ABSENT=ABSENT, ids=ids):
        return old.cases()

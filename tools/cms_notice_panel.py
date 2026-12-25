"""Local synthetic source choices, never added to a publisher or native score."""
import random

# Question, initial record, alternative, distractor. Position is shuffled before inference.
CASES = {
    "hernia_wait": (
        "What was the waiting time for inguinal hernia surgery?",
        "Hernia access | Number of procedures by hospital.",
        "Surgical access | Median waiting time for inguinal hernia surgery.",
        "Hernia care | Interval between surgery and the first follow-up."),
    "gallbladder": (
        "How frequent were unplanned hospital visits after gallbladder surgery?",
        "Gallbladder surgery | Follow-up completion at 30 days.",
        "Outpatient care | Unplanned hospital visits after gallbladder surgery.",
        "Emergency care | Unplanned hospital visits after hernia repair."),
    "transplant": (
        "What was the mortality rate following kidney transplantation?",
        "Kidney transplant outcomes | Complications at discharge.",
        "Transplant registry | Death rates after kidney transplantation.",
        "Kidney care | Mortality following dialysis initiation."),
    "shoulder_cost": (
        "How much spending was attributed to rotator cuff surgery?",
        "Surgery report | Procedure volume for rotator cuff surgery.",
        "Orthopedic costs | Spending on rotator cuff surgery.",
        "Cost report | Spending on joint replacement."),
    "population": (
        "Across all hospitals, what was the rate of readmissions for asthma?",
        "Rural hospitals | Rate of readmissions for asthma.",
        "Hospital quality | Readmissions for asthma across every facility.",
        "State measures | Readmissions for pneumonia across all hospitals."),
    "inpatient": (
        "How many readmissions followed stroke treatment across all facilities?",
        "Psychiatric facilities | Readmissions after treatment for stroke.",
        "Stroke indicators | Count of readmissions following stroke treatment across all facilities.",
        "Inpatient services | Readmissions following heart surgery."),
    "age": (
        "For adult patients, how long was the wait time for a hearing assessment?",
        "Children's services | Wait time for a hearing assessment.",
        "Audiology services | Hearing assessment wait time for adults.",
        "Audiology services | Wait time for device fitting for adults."),
    "restriction": (
        "What was the complication rate after nerve repair across all hospitals?",
        "Surgical outcomes | Complications after nerve repair. Restricted to teaching hospitals.",
        "Surgery series | Complications after nerve repair across all hospitals.",
        "Hand surgery | Nerve repair charges across all hospitals."),
    "absent_wait": (
        "What was the wait time for glaucoma surgery?",
        "Glaucoma surgery | Procedure volume by quarter.",
        "Eye care | Wait time for cataract surgery.",
        "Glaucoma surgery | Recovery duration after discharge."),
    "absent_measure": (
        "What was the readmission rate following ankle surgery?",
        "Ankle surgery | Complications and infection rates.",
        "Orthopedics | Readmissions for foot surgery, excluding the ankle.",
        "Ankle surgery | Number of procedures."),
    "absent_general": (
        "How much spending went to sleep studies across all hospitals?",
        "Rural hospitals | Spending on sleep studies.",
        "Pediatric hospitals | Spending on sleep studies.",
        "Hospital totals | Spending on outpatient surgery."),
    "absent_age": (
        "What were the waiting times for adult patients seeking physical therapy?",
        "Pediatric patients | Waiting times for physical therapy.",
        "Rehabilitation | Physical therapy expenses, adult patients.",
        "Adult patients | Waiting times for speech therapy."),
    "matched": (
        "What was the mortality rate after lung transplantation?",
        "Lung transplantation | Mortality following surgery.",
        "Thoracic procedures | Mortality following lung biopsy.",
        "Transplantation | Complications following lung transplantation."),
    "pediatric": (
        "How many readmissions did pediatric hospitals report for influenza?",
        "Pediatric hospitals | Count of influenza readmissions.",
        "All facilities | Count of influenza readmissions with no facility breakdown.",
        "Pediatric hospitals | Pneumonia readmissions."),
    "regional": (
        "What was the procedure volume for glaucoma surgery at rural hospitals?",
        "Rural hospitals | Procedure volume for glaucoma surgery.",
        "Rural hospitals | Waiting time for glaucoma surgery.",
        "All providers | Procedure volume across all types of eye surgery."),
    "biopsy": (
        "How often did unplanned hospital visits follow skin biopsy?",
        "Outpatient procedures | Unplanned hospital visits after skin biopsy.",
        "Dermatology | Follow-up after skin biopsy.",
        "Biopsies | Unplanned hospital visits after kidney biopsy."),
    "mixed": (
        "What was the readmission rate for atrial fibrillation?",
        "Hospital outcomes | Mortality and readmissions for atrial fibrillation.",
        "Hospital outcomes | Mortality for atrial fibrillation.",
        "Inpatient care | Readmissions for myocardial infarction."),
    "inclusive": (
        "What was the wait time for lung screening across all hospitals?",
        "Lung screening | Wait times across all hospitals including rural hospitals.",
        "Rural hospitals | Wait times for lung screening.",
        "All providers | Lung screening volume."),
    "synonym": (
        "What was the complication rate after emergency surgery?",
        "Emergency surgery | Postoperative complication rates. Adult patients and children combined.",
        "Surgical care | Follow-up visits after emergency surgery.",
        "Emergency services | Complications after ambulance transfer."),
    "qualified": (
        "How many readmissions followed treatment for bipolar disorder?",
        "Hospital use | Readmissions for bipolar disorder. Data include psychiatric facilities.",
        "Psychiatric facilities | Scheduled follow-up for bipolar disorder.",
        "Hospital use | Readmissions following depression treatment."),
}
SWITCH = frozenset(("hernia_wait","gallbladder","transplant","shoulder_cost",
                    "population","inpatient","age","restriction"))


def challenge(key, repeat):
    question, *texts = CASES[key]
    order = list(range(3))
    random.Random("availability-21-" + key).shuffle(order)
    if repeat == 2:
        order.reverse()
    target = None if key.startswith("absent_") else int(key in SWITCH)
    cards = []
    for i in order:
        title, description = texts[i].split(" | ")
        cards.append(dict(number=len(cards)+1, title=title, description=description, file=True))
    return question, cards, order.index(0)+1, None if target is None else order.index(target)+1

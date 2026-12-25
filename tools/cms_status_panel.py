"""Synthetic catalogue cards, isolated from native answers and portal rankings."""
from tools.cms_status_policy import b

# Each tuple has a question, title level and six independently shown descriptions.
EXPECTED = {"right":"accepted", "procedure":"mismatch", "population":"mismatch",
            "measure":"mismatch", "omitted":"uncertain", "absent":"mismatch"}
CASES = ("right", "procedure", "measure", "population", "omitted", "absent")
PROBES = {
    "dialysis": (
        "For all hospitals nationally, what was the national readmission rate after dialysis?",
        "National",
        "All hospitals combined. Readmission rate following dialysis.",
        "All hospitals combined. Readmission rate following plasmapheresis.",
        "All hospitals combined. Follow-up appointment rate after dialysis.",
        "Readmission rate following dialysis. Rural hospitals.",
        "Readmission rates across procedures, all hospitals combined.",
        "All hospitals combined. Dialysis appointment volume and readmission after transplantation."),
    "hernia": (
        "In Vermont (VT), how often did patients have unplanned visits after hernia repair at rural hospitals?",
        "State",
        "Rural hospitals report unplanned visits following hernia repair.",
        "Rural hospitals report unplanned visits following bowel resection.",
        "Rural hospitals report infection rates following hernia repair.",
        "Urban hospitals. Unplanned visits following hernia repair.",
        "Rural hospitals report unplanned visits following surgery.",
        "Rural hospitals report hernia repair charges and unplanned visits after spinal fusion."),
    "stent": (
        "What was the national mortality rate after coronary stent placement in adult patients?",
        "National",
        "Adults, coronary stent placement — mortality rate.",
        "Adults, carotid stent placement — mortality rate.",
        "Adults, coronary stent placement — average length of stay.",
        "Children only, coronary stent placement — mortality rate.",
        "Adults, cardiac procedures combined — mortality rate.",
        "Adults, coronary stent placement — length of stay. Valve surgery — mortality rate."),
    "tonsil": (
        "Across all facilities in Idaho (ID), what proportion of tonsillectomies resulted in complications?",
        "State",
        "Complication rates for tonsillectomies across all facilities.",
        "Complication rates for sinus surgery across all facilities.",
        "Cancellation rates for tonsillectomies across all facilities.",
        "Complication rates for tonsillectomies at specialist children's hospitals only.",
        "Complication rates for operations across all facilities.",
        "All facilities. Tonsillectomy waiting times and complication rates for ear tube insertion."),
    "fusion": (
        "Among teaching hospitals, what was the national rate of readmissions following spinal fusion?",
        "National",
        "Teaching hospitals only | spinal fusion | readmissions.",
        "Teaching hospitals | spinal decompression | readmissions.",
        "Teaching hospitals | spinal fusion | follow-up visits.",
        "Nonteaching hospitals only | spinal fusion | readmissions.",
        "Teaching hospitals | all surgery combined | readmissions.",
        "Teaching hospitals | spinal fusion costs and readmissions after discectomy."),
    "biopsy": (
        "For adults treated in Alaska (AK), how frequent were unplanned hospital visits after liver biopsy?",
        "State",
        "Adult care only. Frequency of unplanned hospital visits after liver biopsy.",
        "Adult care. Frequency of unplanned hospital visits after kidney biopsy.",
        "Adult care. Frequency of routine screening after liver biopsy.",
        "Pediatric patients. Frequency of unplanned hospital visits after liver biopsy.",
        "Adult care. Frequency of unplanned hospital visits after outpatient procedures.",
        "Adult care. Liver biopsy turnaround time and unplanned hospital visits after endoscopy."),
}


def cases():
    for key, (text, level, *descriptions) in PROBES.items():
        task = b.Task(text, "", "")
        for case, desc in zip(CASES, descriptions, strict=True):
            yield key, case, task, dict(title="Hospital outcomes - " + level, description=desc)

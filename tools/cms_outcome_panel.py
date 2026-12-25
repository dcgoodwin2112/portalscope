"""Separate matched synthetic probes. Never indexed or used for native answers."""
from tools.cms_outcome_policy import first

# Contrast two plausible outcomes of the same procedure or condition in both directions.
PAIRS = (
    ("knee arthroplasty", "readmission rate", "complication rate"),
    ("coronary bypass surgery", "mortality rate", "readmission rate"),
    ("outpatient endoscopy", "unplanned hospital visits", "complication rate"),
    ("heart failure treatment", "excess days in acute care", "mortality rate"),
)


def challenges():
    for i, (topic, left, right) in enumerate(PAIRS):
        for j, (wanted, other) in enumerate(((left, right), (right, left))):
            state = (i + j) % 2 == 0
            level, opposite = ("State", "National") if state else ("National", "State")
            place = "in Kansas (KS)" if state else "at the national level"
            wording = {"readmission rate": "rate of readmissions", "mortality rate": "death rate",
                       "complication rate": "rate of complications", "excess days in acute care": "EDAC",
                       "unplanned hospital visits": "unexpected hospital visits"}[wanted]
            task = first.b.Task(f"What was the reported {wording} following {topic} {place}?", "", "")
            def card(outcome, scope):
                return dict(title=f"Hospital results for {topic} - {scope}",
                            description=f"Reported {outcome} following {topic}.")
            values = {"right": card(wanted, level), "outcome": card(other, level),
                      "level": card(wanted, opposite)}
            first.b.require(first.level(task.question) == level)
            yield str(2*i+j), task, values

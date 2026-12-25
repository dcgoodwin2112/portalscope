"""Synthetic contrast cards held out of retrieval and answer grading."""
from tools.cms_targeted import T

TOPICS = (
    ("cataract surgery", "shoulder surgery", "readmission rate"),
    ("hip replacement", "knee replacement", "complication rate"),
    ("appendectomy", "cholecystectomy", "mortality rate"),
    ("bronchoscopy", "colonoscopy", "unplanned hospital visits"),
)


def challenges():
    for i,(a,b,outcome) in enumerate(TOPICS):
        for j,(topic,other) in enumerate(((a,b),(b,a))):
            state = (i+j) % 2 == 0
            area = "in Alaska (AK)" if state else "at the national level"
            level, opposite = ("State","National") if state else ("National","State")
            task = T(f"What was the reported {outcome} after {topic} {area}?", "", "")
            def card(procedure, label):
                return dict(title=f"Patient outcomes - {label}",
                            description=f"{outcome.capitalize()} after {procedure}.")
            yield str(i*2+j), task, {
                "right": card(topic,level), "procedure": card(other,level),
                "level": card(topic,opposite),
                "sparse": dict(title=f"Patient outcomes - {level}",
                               description=f"{outcome.capitalize()} across procedures."),
            }

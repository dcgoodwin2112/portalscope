"""Question-only fallback and conservative, text-only semantic checks for the local lab."""
import re
from tools import coverage_policy as old

# Generic role words, never a list of benchmark targets or catalogue IDs.
STOP = old.baseline.first.IGNORE | set("""
give show find tell provide please calculate determine share proportion percent
how much often did does would could there have has been this these those across
all any overall only both entire pooled combined into together including include
counting alone each separately specific within over under aged ages age years
children child pediatric adults adult minors eighteen older younger people
rural urban teaching general specialty centers facilities settings types
inpatient discharge treatment treated surgery sessions performed held ohio
visits visit return returns unplanned unscheduled scheduled planned readmission
readmissions readmitted emergency observation stays complication complications
death deaths died mortality fatality follow up day days thirty ninety seven
weekday weekdays weekend weekends monday tuesday wednesday thursday friday
saturday sunday mondays tuesdays wednesdays thursdays fridays saturdays sundays
""".split())


def subject(question):
    words = re.findall(r"\b[a-z]{3,24}\b", question.lower())
    candidates = list(dict.fromkeys(w for w in words if w not in STOP))
    return candidates[0] if len(candidates) == 1 else None


def fallback(question, first, usual):
    word = subject(question)
    if word and word != (first or "").lower():
        return word
    return usual


NUMBERS = {"seven":"7", "fourteen":"14", "eighteen":"18", "thirty":"30",
           "sixty":"60", "ninety":"90"}
DAYS = ("monday","tuesday","wednesday","thursday","friday","saturday","sunday")


def normalize(text):
    text = text.lower().replace("-", " ")
    text = re.sub(r"\b[a-z]+\b", lambda m: NUMBERS.get(m[0],m[0]), text)
    text = re.sub(r"\bmonday (?:to|through) friday\b","weekdays",text)
    text = re.sub(r"\bsaturdays? (?:and|or) sundays?\b","weekends",text)
    return re.sub(r"\s+", " ", text).strip()


LABELS = {
    "age": dict(child=r"children|child|pediatric|under 18|younger than 18|minors",
                adult=r"adults?|18 (?:years? )?(?:and|or) (?:older|over)", all=r"all ages"),
    "setting": old.AXES["setting"] | {"general":r"general hospitals?", "specialty":r"specialty|specialist"},
    "schedule": dict(planned=r"scheduled|planned", unplanned=r"unscheduled|unplanned"),
    "day": {**{d:d+"s?" for d in DAYS}, "weekday":r"weekdays?", "weekend":r"weekends?"},
    "event": old.AXES["event"] | {"death":r"mortality|deaths?|died|fatalit(?:y|ies)",
        "visit":r"(?:unplanned|scheduled|unscheduled|return|planned) (?:outpatient |return |hospital )?visits?"},
}


def concepts(text, axis):
    text = normalize(text)
    if axis == "interval":
        return old.interval(text)
    if axis == "event" and re.search(r"\b(?:all return visits|pooling all return|visits of any type)\b",text):
        return {"visit"}
    if axis == "event" and re.search(r"\breadmissions? only\b",text):
        return {"readmission"}
    text = re.sub(r"\b\w+(?: hospitals?| sites?| visits?)? (?:are |is )?(?:excluded|not covered|not counted|reported elsewhere|omitted)\b", "", text)
    values = old.extract(text,LABELS[axis])
    if axis=="age" and (values=={"adult","child"} or "all" in values):
        if not re.search(old.SPLIT,text):
            return {"all"}
    return values


def assess(question, card):
    """Return distinct hard conflicts, missing breakdowns and unknowns."""
    blocked, unknown = [], []
    for axis in (*LABELS,"interval"):
        want = concepts(question,axis)
        if not want:
            continue
        got = concepts(card["description"],axis) or concepts(card["title"],axis)
        if not got:
            unknown.append(axis)
        elif want.isdisjoint(got):
            pooled = ("all" in got or axis=="setting" and "teaching" in (want | got)
                      or axis=="day" and bool(got & {"weekday","weekend"})
                      and bool(want.intersection(DAYS)))
            blocked.append(("breakdown_" if pooled else "conflict_")+axis)
    return dict(hold=blocked,unknown=unknown)

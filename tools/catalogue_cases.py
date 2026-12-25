"""Small invented catalogues for calibration and a separate withheld evaluation."""
from opendata_agent_check.workspace import selection

# Every dimension is balanced. Two labels can suffice. Descriptions have no row counts.
PATTERNS = ("000", "011", "101", "110")
SPECS = {
    "contracts": (
        "How many separate agreements did the East office sign during calendar year 2025?",
        "Contract register", ("Indigo","Amber","Green","Slate"),
        (("East office","West office"), ("calendar 2025","fiscal year ending June 2025"),
         ("one row per agreement signed","one row per change to an agreement")),
        "000", (13,21,13,25)),
    "requests": (
        "How many distinct cases did the South desk close from July 2024 through June 2025?",
        "Service records", ("Pearl","Quartz","Onyx","Jade"),
        (("North desk","South desk"), ("January to December 2025","July 2024 to June 2025"),
         ("one entry per closed case","one entry per status update")),
        "110", (9,18,24,9)),
    "inspections": (
        "For the River division, how many individual visits took place in the first half of 2024?",
        "Inspection activity", ("Oak","Ash","Birch","Pine"),
        (("Hill division","River division"), ("January through June 2024","July through December 2024"),
         ("an inspected address","a visit, including a return trip")),
        "101", (29,15,15,23)),
    "permits": (
        "During October 2024 through September 2025, how many renewal events did the Lake bureau approve?",
        "Permit decisions", ("Violet","Teal","Blue","Gold"),
        (("Lake bureau","Dune bureau"), ("January through December 2025","October 2024 through September 2025"),
         ("a permit with any approval","an approved renewal, including repeat renewals")),
        "011", (12,12,31,20)),
}
CALIBRATION = ("contracts","requests")
HELD = ("inspections","permits")


def fixture(name):
    question, title, labels, fields, wanted, sizes = SPECS[name]
    # Synthetic event IDs are unique only inside the corresponding table.
    events = [(bits, i) for bits, count in zip(PATTERNS, sizes, strict=True) for i in range(count)]
    records = []
    for label, bits in zip(labels, PATTERNS, strict=True):
        who, when, unit = (values[int(bit)] for values, bit in zip(fields, bits, strict=True))
        description = (f"{who}. Period covered is {when}. Grain is {unit}." if name in CALIBRATION
                       else f"Each record represents {unit}. Reporting unit is {who}. Includes {when}.")
        card = dict(dataset=f"{title} · {label}", table=title, description=description)
        records.append(dict(card=card, rows=len({i for scope,i in events if scope == bits})))
    return dict(question=question, records=records, target=PATTERNS.index(wanted)+1)


def cases(which):
    return {name:fixture(name) for name in which}


def freeze():
    return selection.digest(dict(calibration=cases(CALIBRATION), withheld=cases(HELD)))

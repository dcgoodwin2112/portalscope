"""Synthetic group citations. Keep published data separate from manual references."""
from tools import transfer_cases as prior

b, require = prior.b, prior.require
# Each table has the requested metric and a plausible numeric alternative.
# Column order and relevant row positions vary across records.
NEW = (
    ("Respiratory rehabilitation", "Region", "West", "South", "Completion rate", "Referral rate",
     "74.1", "62.4", "31.8", "44.5"),
    ("Diabetes screening", "Age group", "25-44", "45-60", "Uptake percentage", "Eligibility percentage",
     "51.2", "80.7", "65.3", "98.2"),
    ("Vision screening", "Payer", "Medicaid", "Commercial", "Follow-up rate", "Screening rate",
     "0", "28.6", "47.3", "82.1"),
    ("Burn therapy", "Hospital size", "Medium", "Major", "Recovery percent", "Transfer percent",
     "85.4", "71.2", "9.1", "12.3"),
)
QUESTIONS = (
    "For West and South, give the national respiratory rehabilitation completion rate in 2025 by region.",
    "For 25-44 and 45-60, report the 2025 national diabetes screening uptake percentage by age group.",
    "For Medicaid and Commercial, what was the 2025 national vision screening follow-up rate by payer?",
    "For Medium and Major hospitals, give the national burn therapy recovery percent for 2025 by hospital size.",
)
KEYS = (
    ("Completion rate", {"West": ("74.1", 2), "South": ("62.4", 4)}),
    ("Uptake percentage", {"25-44": ("51.2", 4), "45-60": ("80.7", 1)}),
    ("Follow-up rate", {"Medicaid": ("0", 3), "Commercial": ("28.6", 2)}),
    ("Recovery percent", {"Medium": ("85.4", 1), "Major": ("71.2", 3)}),
)
ORDER = ((2,0,3,1), (1,3,2,0), (3,1,0,2), (0,2,1,3))


def fresh(index):
    name, dim, left, right, target, other, a, z, x, y = NEW[index]
    key = f"ps26-{550+index:04}"
    title = name+" outcomes - National"
    desc = f"National {name.lower()} by {dim.lower()}. Annual {target.lower()} and {other.lower()} for 2024 and 2025."
    card = dict(id=key, title=b.snap.checked_text(title), file=key+".csv",
                description=b.snap.checked_text(desc), keywords=["simulation"],
                publisher="PortalScope fictional hospital series", issued="2026-01-10", modified="2026-01-10")
    fields = ["Measure Name", dim, target, other, "Start Date", "End Date"]
    records = [[name, group, v, w, f"01/01/{year}", f"12/31/{year}"] for group,v,w,year in
               ((left,a,x,2025), (right,z,y,2025), ("Overall","48.3","30.9",2025),
                (left,"19.6","53.7",2024))]
    columns = ((0,2,1,3,4,5), (1,3,0,4,2,5), (0,3,1,2,4,5), (2,0,4,5,3,1))[index]
    def reorder(row):
        return [row[i] for i in columns]
    return card, prior.table(reorder(fields), [reorder(records[i]) for i in ORDER[index]])


def cases():
    """All 16 assigned files exist. Four deliberately lack a complete answer."""
    tasks, entries, files, _ = prior.cases()
    cards, tables, jobs, truth = {}, {}, {}, {}
    for i in range(16):
        if i < 12:
            key = list(entries)[i]
            card, table = entries[key], files[key]
            question, state = tasks[i].question, tasks[i].state
            field, pairs = ("Score", prior.PAIRS[i]) if i < 8 else (None, {})
            dim = prior.SERIES[i][3]
        else:
            card, table = fresh(i-12)
            question, state = QUESTIONS[i-12], ""
            field, pairs = KEYS[i-12]
            dim = NEW[i-12][1]
        k = card["id"]
        jobs[i] = b.Task(b.snap.checked_text(question), "", k, state)
        cards[k], tables[k], truth[i] = card, table, (field, pairs)
        rows = b.rows_for(table, state)
        for label,(value,n) in pairs.items():
            r = rows[n-1]
            require(r[dim] == label and label in question and r[field] == value)
            require(r["Start Date"] == "01/01/2025" and r["End Date"] == "12/31/2025")
            require(r.get("Geography Type","County") == "County")
    require(len(jobs) == len(cards) == len(tables) == 16)
    return jobs, cards, tables, truth

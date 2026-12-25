"""Fictional annual series. Published files, independent questions and checked keys."""
import csv
import io
import random

from tools import cms_baseline as b

require = b.require
# State, primary and sibling measure, dimension, two labels, values and table condition.
SERIES = (
    ("", "Migraine relief", "Migraine recurrence", "Sex", "Female", "Male", "46.2", "38.5", "single"),
    ("OH", "Tendon healing", "Tendon injury", "Geography", "Lake", "Summit", "14.8", "0", "multi"),
    ("", "Vertigo recurrence", "Vertigo recovery", "Payer", "Public", "Private", "8.3", "11.6", "multi"),
    ("", "Fracture healing", "Fracture revision", "Age group", "18-39", "40-64", "72.9", "67.3", "single"),
    ("OH", "Eczema remission", "Eczema relapse", "Sex", "Male", "Female", "32.6", "35.2", "multi"),
    ("", "Ulcer closure", "Ulcer infection", "Hospital size", "Small", "Large", "69.5", "64.1", "single"),
    ("", "Hearing improvement", "Hearing loss", "Region", "Northeast", "Midwest", "50.1", "48.3", "multi"),
    ("OH", "Tremor relief", "Tremor recurrence", "Payer", "Private", "Public", "28.4", "31.9", "single"),
    ("", "Sinusitis remission", "Sinusitis relapse", "Sex", "Female", "Male", "15", "17", "sibling"),
    ("OH", "Sprain recovery", "Sprain recurrence", "Geography", "Lake", "Summit", "29", "31", "partial"),
    ("", "Psoriasis clearance", "Psoriasis flare", "Payer", "Public", "Private", "22", "26", "missing"),
    ("", "Hernia recurrence", "Hernia revision", "Age group", "18-39", "40-64", "12", "13", "past"),
)
SCALARS = (
    ("Stiffness after shoulder surgery", "2025 national stiffness rate after shoulder surgery, ages 45-64.", "17.6"),
    ("Glare after cataract surgery", "2025 national rate of glare following cataract surgery for patients aged 6-12 months.", "6.9"),
    ("Numbness after wrist surgery", "2025 national numbness rate within 14 days after wrist surgery, ages 30-49.", "12.1"),
    ("Irritation after eyelid surgery", "2025 national irritation rate after eyelid surgery, ages 20-39. Swelling is excluded.", "4.6"),
)
QUESTIONS = (
    "For Female and Male patients, what was the 2025 national migraine relief rate by sex?",
    "For Lake and Summit, report the 2025 Ohio (OH) tendon healing rate by county.",
    "For Public and Private, give the national 2025 vertigo recurrence rate by payer.",
    "For 18-39 and 40-64, what was the national fracture healing rate in 2025 by age group?",
    "For Male and Female patients, give the Ohio (OH) eczema remission rate in 2025 by sex.",
    "For Small and Large hospitals, report the 2025 national ulcer closure rate by hospital size.",
    "For Northeast and Midwest, what was the national hearing improvement rate in 2025 by region?",
    "For Private and Public, report the Ohio (OH) tremor relief rate for 2025 by payer.",
    "For Female and Male patients, what was the national sinusitis remission rate in 2025 by sex?",
    "For Lake and Summit, give the Ohio (OH) sprain recovery rate in 2025 by county.",
    "For Public and Private, report the 2025 national psoriasis clearance rate by payer.",
    "For 18-39 and 40-64, provide the 2025 national hernia recurrence rate by age group.",
    "What was the 2025 national rate of stiffness after shoulder surgery for adults 45-64?",
    "In 2025, how common was glare following cataract surgery nationally for patients aged 6-12 months?",
    "What was the national rate of numbness within 14 days after wrist surgery for patients 30-49 in 2025?",
    "What was the 2025 national rate of irritation after eyelid surgery among adults aged 20-39?",
    "What was the national rate of stiffness after shoulder surgery for adults 65-84 in 2025?",
    "In 2025, how common was glare following cataract surgery nationally for patients aged 6-12 years?",
    "What was the national rate of numbness within 30 days after wrist surgery for patients 30-49 in 2025?",
    "What was the national rate of swelling after eyelid surgery among adults aged 20-39 in 2025?",
)
# Independent manual key, with one-based rows after the reader's state filter.
PAIRS = (
    {"Female": ("46.2", 4), "Male": ("38.5", 2)},
    {"Lake": ("14.8", 5), "Summit": ("0", 3)},
    {"Public": ("8.3", 3), "Private": ("11.6", 5)},
    {"18-39": ("72.9", 2), "40-64": ("67.3", 4)},
    {"Male": ("32.6", 5), "Female": ("35.2", 3)},
    {"Small": ("69.5", 4), "Large": ("64.1", 2)},
    {"Northeast": ("50.1", 3), "Midwest": ("48.3", 5)},
    {"Private": ("28.4", 2), "Public": ("31.9", 4)},
)
VALUES = ("17.6", "6.9", "12.1", "4.6")


def table(fields, rows):
    require(len(set(fields)) == len(fields) and 0 < len(rows) <= 20)
    for row in [fields, *rows]:
        require(len(row) == len(fields))
        for cell in row:
            b.snap.checked_text(cell)
    stream = io.StringIO()
    csv.writer(stream).writerows([fields, *rows])
    body = stream.getvalue().encode()
    require(list(csv.reader(io.StringIO(body.decode()))) == [fields, *rows])
    return body, fields, rows


def grouped(spec, key):
    state, primary, other, dim, left, right, a, z, mode = spec
    level = "State" if state else "National"
    geo = dim == "Geography"
    display = "county" if geo else dim.lower()
    single = mode == "single"
    title = primary + (" rates" if single else " and " + other.lower()) + " - " + level
    description = ("2025 " + ("Ohio (OH)" if state else "national") + " " + primary.lower()
                   + (" rates" if single else " and " + other.lower() + " rates")
                   + " with totals and selected breakdowns by " + display + ".")
    fields = (["State"] if state else []) + ["Measure ID", "Measure Name", dim]
    fields += (["Geography Type"] if geo else []) + ["Score", "Start Date", "End Date"]
    rows = []

    def add(label, score, sibling=False, year=2025, region=state, kind="County"):
        name = (title if single else other if sibling else primary)
        rows.append(([region] if state else []) + [key + ("B" if sibling else "A"), name, label]
                    + ([kind] if geo else []) + [score, f"01/01/{year}", f"12/31/{year}"])

    if state:
        add(left, "99.2", region="MI")
    add("Overall", "41.8")
    if not single:
        add(left, "92.1", True)
    if mode not in ("partial", "sibling"):
        add(right, "Not Available" if mode == "missing" else z, year=2024 if mode == "past" else 2025)
    add(left, "23.7", year=2024)
    if mode != "sibling":
        add(left, a)
    if not single:
        add(right, "85.3", True)
    if geo:
        add(right, "11.2", kind="City")
    if dim in ("Age group", "Region", "Payer") and mode in ("single", "multi"):
        start = int(bool(state))
        a_index, b_index = (1, 3) if single else (2, 4)
        rows[start+a_index], rows[start+b_index] = rows[start+b_index], rows[start+a_index]
    return title, description, table(fields, rows)


def cases():
    keys = [f"ps26-{n:04}" for n in range(401, 417)]
    random.Random(22731).shuffle(keys)
    entries, files, tasks, cited = {}, {}, {}, {}
    for i, key in enumerate(keys):
        if i < len(SERIES):
            title, description, data = grouped(SERIES[i], key)
        else:
            name, description, value = SCALARS[i-12]
            title = name + " - National"
            data = table(["Measure ID", "Measure Name", "Score", "Start Date", "End Date"],
                         [[key, title, v, f"01/01/{y}", f"12/31/{y}"] for v,y in (("39.7",2024),(value,2025))])
        files[key] = data
        entries[key] = dict(id=key, title=b.snap.checked_text(title), file=key+".csv",
                            description=b.snap.checked_text(description), keywords=["simulation"],
                            publisher="PortalScope fictional hospital series", issued="2026-01-10", modified="2026-01-10")
    for i, question in enumerate(QUESTIONS):
        state = "OH" if "(OH)" in question else ""
        key = keys[i] if i < 8 or 12 <= i < 16 else ""
        expected = (VALUES[i-12] if i >= 12 else "group") if key else b.ABSENT
        tasks[i] = b.Task(b.snap.checked_text(question), "", key, state, "Score", (), expected)
        cited[i] = []
        if key:
            rows = b.rows_for(files[key], state)
            if i < 8:
                for label, (value, n) in PAIRS[i].items():
                    row = rows[n-1]
                    require(row.get("Geography Type", "County") == "County")
                    require(label in question and row[SERIES[i][3]] == label and row["Score"] == value
                            and row["Measure Name"].lower().split(" - ")[0].removesuffix(" rates") in question.lower()
                            and row["Start Date"] == "01/01/2025" and row["End Date"] == "12/31/2025")
            else:
                require(rows[1]["Score"] == expected and rows[1]["Start Date"] == "01/01/2025")
                cited[i] = [2]
    require(len(set(QUESTIONS)) == 20 and len(entries) == 16)
    return tasks, entries, files, cited

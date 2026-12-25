"""Frozen inputs from two local publications. Keys are separate from the model messages."""
import csv
import io

from tools import reference_score as prior

b, q, require = prior.b, prior.q, prior.require
SCORES = "if5v-4x48"
COLUMNS = ["State", "Measure ID", "Measure Name", "Score", "Footnote", "Start Date", "End Date"]
NAMES = {"OP_10": "Abdomen CT Use of Contrast Material", "OP_39": "Breast Cancer Screening Recall Rates"}
# Ordered jurisdictions, score strings and logical data positions, hand transcribed.
PAIRS = (
    ("OP_10", "AK", "AZ", "4.2", "3.8", 1, 9),
    ("OP_10", "GA", "CO", "5.9", "4.9", 23, 13),
    ("OP_10", "MN", "NY", "4.1", "5.1", 51, 75),
    ("OP_10", "WI", "AR", "4.7", "7.9", 107, 5),
    ("OP_39", "AL", "CA", "7.5", "9.6", 4, 12),
    ("OP_39", "CT", "AZ", "28.9", "7.4", 16, 10),
    ("OP_39", "GA", "OR", "7.6", "6.9", 24, 82),
    ("OP_39", "NY", "CO", "30.5", "8.7", 76, 14),
)
MISSING = ("AS", "GU", "MP", "VI")


def published(site, key, expected):
    require(site in b.BASE)
    relative = "published" if site == "ckan" else "site/docroot/sites/default/files"
    folder = prior.lab.LAB / relative / "snapshot"
    require(folder.resolve() == folder)
    data = b.snap.read_file(folder, key + ".csv", 1500000)
    require(data == expected[0])
    fields, *rows = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    require(fields == expected[1] and rows == expected[2])
    return data, fields, rows


def score_task(i):
    require(0 <= i < 16)
    code, left, right, a, z, first, second = PAIRS[i % 8]
    labels = [left, right]
    if i >= 8:
        labels[i % 2] = MISSING[i % 4]
    key = dict(field="Score", values=[a, z], rows=[first, second]) if i < 8 else None
    return dict(code=code, labels=labels), key


def score_message(task, rows):
    code, (left, right) = task["code"], task["labels"]
    question = (f"For {left} and {right}, in this order, what are the published Score values for "
                f"{NAMES[code]} ({code}) from July 1, 2024 through June 30, 2025?")
    window = [r for r in rows if r["State"] in {left, right, "MA"}]
    require(len(window) == 6 and len({r["row"] for r in window}) == 6)
    return dict(question=question, records=window)


def score_rows(table):
    _, fields, data = table
    require(fields == COLUMNS and len(data) == 112)
    rows = [dict(row=i, **dict(zip(fields, row, strict=True))) for i, row in enumerate(data, 1)]
    for i in range(16):
        task, key = score_task(i)
        score_message(task, rows)
        for j, state in enumerate(task["labels"]):
            found = [r for r in rows if (r["State"], r["Measure ID"]) == (state, task["code"])]
            require(len(found) == 1)
            r = found[0]
            require(r["Measure Name"] == NAMES[task["code"]] and
                    (r["Start Date"], r["End Date"]) == ("07/01/2024", "06/30/2025"))
            if state in MISSING:
                require(key is None and r["Score"] == "Not Available" and r["Footnote"] == "5")
            else:
                ref = score_task(i % 8)[1]
                require((r["Score"], r["row"], r["Footnote"]) == (ref["values"][j], ref["rows"][j], ""))
    return rows


def natural(paths):
    result = {}
    for x in paths:
        if x["panel"] == "fresh" and x["eligible"]:
            answer = x["steps"].get("neutral", x["steps"]["first"])["answer"]
            result[x["site"], x["repeat"], x["model"], x["case"]-1] = [
                dict(label=c["label"], value=c["number"]) for c in answer["claims"]]
    require(len(result) == 24)
    return result


def claims(i):
    _, _, _, left, right, a, z, _ = prior.lab.cases.SERIES[i % 8]
    return [dict(label=left, value=a), dict(label=right, value=z)]


def citation_message(t, card, table, fixed):
    inputs = {k:card[k] for k in ("title", "description")}
    evidence = dict(file=True, rows=b.rows_for(table, ""),
                    columnTypes=prior.reader.reader.columns(table, True))
    return dict(question=t.question, dataset=inputs, evidence=evidence, claims=fixed)

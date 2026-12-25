"""Verify and publish a three-round guided procurement study from saved workspaces."""
from collections import Counter, defaultdict
from itertools import product
import json
import os
import re

from opendata_agent_check.aggregates import ORIGINS, require
from tools import procurement_results as reports
from tools.procurement import CASES, QUESTIONS
from tools.procurement_rounds import ARMS, ROUNDS, RUNS
from tools.procurement_view_results import table

MODELS = reports.MODELS
KEYS = ("ledger", "site", "model", "round")
NAMES = {"raw": "Raw events", "view": "Existing view", "annual": "Annual view"}
TASKS = tuple(k for k in QUESTIONS if k != "rows")


def match(rows, *, cases=CASES):
    """Exactly one row per planned question, in a different verified worker for each round."""
    expected = set(product(cases, ORIGINS, MODELS, ROUNDS))
    matrix, controls, runs = {}, [], {}
    for item in rows:
        cell = tuple(item[k] for k in KEYS)
        run = item["run"]
        require(cell in expected and item["method"] == "guided" and re.fullmatch("[0-9a-f]{16}", run))
        require(runs.setdefault(cell, run) == run)
        key = cell + (item["question"], item["representation"])
        require(key not in matrix)
        matrix[key] = item
    require(len(set(runs.values())) == len(expected) and len(matrix) == len(expected)*14)
    tasks = []
    for cell in sorted(expected):
        controls.append(matrix.pop(cell+("rows","raw")))
        for question in TASKS:
            arms = ARMS if question == "amendments" else ARMS[:2]
            trials = {k: matrix.pop(cell+(question,k)) for k in arms}
            tasks.append(dict(zip(KEYS,cell), question=question,
                              graded=all(t["outcome"] in reports.COMPLETED for t in trials.values()), **trials))
    require(not matrix)
    return tasks, controls


def arm_for(task, arm):
    return "view" if arm == "annual" and task["question"] != "amendments" else arm


def right(task, arm):
    return task[arm_for(task, arm)]["outcome"] == "correct"


def score(group, arm, *, all_attempts=False):
    eligible = [p for p in group if all_attempts or p["graded"]]
    return f"{sum(right(p, arm) for p in eligible)}/{len(eligible)}" if eligible else "—"


def changes(group, base, arm):
    paired = [(right(p, base), right(p, arm)) for p in group if p["graded"]]
    return (paired.count((False, True)), paired.count((True, False)))


def by_context(group):
    contexts = defaultdict(list)
    for item in group:
        contexts[item["ledger"], item["site"], item["model"]].append(item)
    for trials in contexts.values():
        trials.sort(key=lambda t: t["round"])
        require([t["round"] for t in trials] == list(ROUNDS))
    return contexts


def pattern(group, arm):
    return " ".join("–" if p[arm]["outcome"] not in reports.COMPLETED else
                    "✓" if right(p, arm) else "×" for p in group)


def stability(group, arm):
    """Three-way completeness for amendments. A missed grade is never a failure."""
    sets = list(by_context(group).values())
    complete = [g for g in sets if all(p["graded"] for p in g)]
    counts = Counter(sum(right(p, arm) for p in g) for g in complete)
    return (counts[3], counts[2], counts[1], counts[0], len(sets)-len(complete))


def summary(group, label):
    return (label, *(score(group, k) for k in ARMS), *changes(group, "view", "annual"))


def report_tables(tasks):
    subset = reports.select
    amendments = subset(tasks, question="amendments")
    values = subset(tasks, question="value")
    details = [(f"{ledger.title()} · {site.upper()}<br>{MODELS[model]}", *(pattern(g, arm) for arm in ARMS))
               for (ledger, site, model), g in by_context(amendments).items()]
    segments = [(k.title() if key == "ledger" else k.upper() if key == "site" else MODELS[k], key, k)
                for key, names in (("model", MODELS), ("site", ORIGINS), ("ledger", CASES)) for k in names]
    sliced = [summary(subset(amendments, **{key:k}), label) for label,key,k in segments]
    all_tasks = []
    for key in TASKS:
        group = subset(tasks, question=key)
        all_tasks.append((reports.LABELS[key], *(score(group, arm) for arm in ARMS),
                          *changes(group, "raw", "annual")))
    usage = []
    for arm in ARMS:
        items = [p[arm] for p in amendments]
        usage.append((NAMES[arm], score(amendments, arm, all_attempts=True),
                      sum(x["delivery"] == "all" for x in items),
                      sum(x["outcome"] == "wrong" for x in items),
                      sum(x["outcome"] == "no-answer" for x in items),
                      sum(x["outcome"] == "other" for x in items)))
    return {
        "rounds": table(["Round","Raw","Contract","Annual","Gains","Losses"],
                        [summary(subset(amendments, round=n), str(n)) for n in ROUNDS] + [summary(amendments,"Total")]),
        "segments": table(["Breakdown","Raw","Contract","Annual","Gains","Losses"], sliced),
        "details": table(["Ledger and model","Raw","Contract","Annual"], details),
        "stability": table(["Table","3 right","2","1","0","Incomplete"],
                           [(NAMES[a], *stability(amendments,a)) for a in ARMS]),
        "tasks": table(["Question","Raw","Existing","Specialized","Gains","Losses"],
                       all_tasks+[("All matched", *(score(tasks, a) for a in ARMS), *changes(tasks,"raw","annual"))]),
        "value": table(["Round","Raw","Contract","Gained","Lost"],
                       [(n,score(g,"raw"),score(g,"view"),*changes(g,"raw","view"))
                        for n in ROUNDS for g in [subset(values,round=n)]]),
        "usage": table(["Amendments","Correct","Full","Wrong","No answer","Ungraded"], usage),
    }

def index(rows):
    tasks, controls = match(rows)
    amendments = reports.select(tasks, question="amendments")
    values = reports.select(tasks, question="value")
    tables = report_tables(tasks)
    cards = "".join(f"<div><small>{label}</small><strong>{score(amendments, a)}</strong>"
                    f"<small>{score(amendments, a, all_attempts=True)} scheduled</small></div>"
                    for a, label in zip(ARMS, ["Raw events","Year-end contracts","Annual amendments"]))
    links = "".join(f'<a href="{s}-{case}.html">{s.upper()} · {ledger.title()} · Round {n}</a>'
                    for case, (ledger, n) in RUNS.items() for s in ORIGINS)
    gained, lost = changes(amendments, "view", "annual")
    complete = [t for t in amendments if all(t[k]["delivery"] == "all" for k in ARMS)]
    ungraded = [r for r in rows if r["outcome"] not in reports.COMPLETED]
    graded_controls = [c for c in controls if c["outcome"] in reports.COMPLETED]
    return f"""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1">
<title>Annual amendments · PortalScope</title><style>
*{{box-sizing:border-box}}body{{margin:0;color:#123735;background:#f6f5ef;font:16px/1.52 system-ui}}
main{{max-width:980px;margin:auto;padding:36px 5%}}header{{border-bottom:1px solid #aac4bc;padding-bottom:16px}}
h1{{font-size:clamp(32px,5vw,52px);margin:28px 0 15px;line-height:1.04;letter-spacing:-.045em}}
h2{{font-size:1.45rem;margin:34px 0 12px;line-height:1.18}}p{{max-width:76ch;margin:10px 0}}
article,nav{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:22px 0}}
article div{{background:#193f43;color:white;padding:18px;border-radius:10px}}article div:last-child{{background:#006850}}
strong{{display:block;font-size:2.1rem;letter-spacing:-.03em}}small{{font-size:.9rem}}
aside{{border-left:4px solid #a46524;background:#faebce;padding:14px 18px}}
table{{width:100%;background:white;border-collapse:collapse;font-variant-numeric:tabular-nums;margin-top:14px}}
th,td{{text-align:right;padding:9px 11px;border-bottom:1px solid #dae2e0}}th:first-child{{text-align:left}}
thead{{background:#dce9e3}}.grid td{{white-space:nowrap;font-size:18px;color:#005d50;font-weight:650}}
a{{color:#085f51;padding:12px;background:white;border-radius:8px}}a:focus-visible{{outline:4px solid #ae5c15}}
footer{{margin-top:30px;color:#425e59}}
@media(max-width:680px){{main{{padding:18px 3.5%}}article,nav{{grid-template-columns:1fr}}
article div{{padding:12px 16px}}strong{{font-size:1.6rem}}th,td{{padding:7px 3px;font-size:12px;overflow-wrap:anywhere}}
.grid td{{font-size:14px}}}}
@media print{{body,article div,article div:last-child{{background:white;color:black}}tr,article{{break-inside:avoid}}h2{{break-after:avoid}}}}
</style><main><header><b>PortalScope</b> &nbsp; / &nbsp; AI Agent Observatory</header>
<h1>Can agents add up annual amendments reliably?</h1>
<p>DKAN and CKAN · Gemma 4 E2B and GPT-OSS 20B · 336 guided attempts</p>
<p>We asked for the net signed USD changes in 2025, including amendments on later-cancelled
contracts. Each model tried each ledger on each portal three times. The new table gives one signed
change per transaction. The model still has to add them up.</p>
<article>{cards}</article>
<aside>Compared with the year-end contract table, the annual table gained <b>{gained}</b>
correct answers and lost <b>{lost}</b>. The large scores include only comparisons with three graded
outcomes. The smaller numbers use all scheduled attempts.</aside>
<h2>Did the effect repeat?</h2>
{tables["rounds"]}
<p>Within each ledger, the three tables rotated through first, second and third position.
Gains and losses compare the annual and contract tables on the same model, ledger, portal and round.</p>
{tables["segments"]}
<p>Model, site and ledger rows describe the same observations grouped in different ways.</p>
<h2>Three answers for each setting</h2>
<p>Read each cell left to right in round order. ✓ correct &nbsp; × wrong or unanswered &nbsp; – ungraded.</p>
<div class=grid>{tables["details"]}</div>
{tables["stability"]}
<p>Each row summarizes eight model, site and ledger combinations. Incomplete means that at least
one representation lacked a grade in one or more rounds. Repeats reuse the same underlying data.</p>
<h2>Did the data reach the model?</h2>
{tables["usage"]}
<p>Full counts trials with one unclipped measured page containing every target row. Filtered
responses may still be sufficient. Among graded comparisons with full row delivery on all three
tables, accuracy was {score(complete,"raw")} raw, {score(complete,"view")} contract and
{score(complete,"annual")} annual. Row delivery cannot establish the calculation used.</p>
<h2>All six calculations</h2>
{tables["tasks"]}
<p>Existing uses contract and payment views. Specialized switches only the amendment
question to the annual table. The other five results are shared. Gains and losses in this table
compare raw events with the specialized selection. All columns use the same graded comparisons.</p>
<h2>Year-end value control</h2>
{tables["value"]}
<p>The year-end calculation still uses the existing snapshot. Its matched score went from
{score(values,"raw")} on raw events to {score(values,"view")} on the contract view.</p>
<h2>Coverage and limits</h2>
<p>Raw row counts scored {reports.score(graded_controls)} among graded controls, with
{len(controls)-len(graded_controls)} ungraded. Across all {len(rows)} attempts, {len(ungraded)} went
ungraded, including {sum(r["model_timeout"] for r in ungraded)} model timeouts and
{sum(r["output_limit"] for r in ungraded)} reply limits.
Explicit declines count as graded no-answers.</p>
<p>All conditions used PortalScope API guidance and an assigned table.
Cedar and Maple are synthetic. The experiment tests calculations on those tables.
It does not establish performance on unseen ledgers or independent API discovery.</p>
<h2>Workspace comparisons</h2>
<p>Each saved comparison pairs the two models within a ledger and round, including controls.
The companion trials.json contains the individual results and usage counts.</p>
<nav>{links}</nav><footer>Calendar 2025 · USD · Private numeric grading keys verified against the ledgers.</footer>
</main></html>"""


def main():
    os.umask(0o077)
    documents, rows = {}, []
    for site, case in product(ORIGINS, RUNS):
        batch, documents[f"{site}-{case}.html"] = reports.collect(site, case)
        rows.extend(batch)
    documents["index.html"] = index(rows)
    documents["trials.json"] = json.dumps(rows, indent=2)
    directory = reports.publish(documents, annual=True)
    print(directory, len(rows), "verified attempts")


if __name__ == "__main__":
    main()

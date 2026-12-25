"""Audit the paired full and brief fetch glossaries. Offline after inference."""
from collections import Counter
from itertools import product
import json
import os

from opendata_agent_check.aggregates import require, ORIGINS
from opendata_agent_check.workspace import procurement
from tools import procurement_scope_results as scope, run_procurement_scopes as design
from tools.procurement_view_results import table

study, reports = design.study, scope.reports
ARMS = tuple(study.LENGTH_ROOTS)


def match(rows):
    matrix = {}
    for arm in ARMS:
        batch = [t for t in rows if t["arm"] == arm]
        scope.annual.match(batch, cases=study.TRANSFER)
        matrix[arm] = {tuple(t[k] for k in scope.verified.KEYS): t for t in batch}
        for t in batch:
            require(not t["calculations"] and type(t["declined"]) is bool)
            require(not t["declined"] or t["outcome"] == "no-answer")
    require(len(rows) == 672 and len({r["run"] for r in rows}) == 48)
    require(matrix["full"].keys() == matrix["brief"].keys())
    business, controls = [], []
    for cell in sorted(matrix["full"]):
        row = dict(zip(scope.verified.KEYS, cell, strict=True))
        group = controls if row["question"] == "rows" else business
        group.append(dict(row, **{k: matrix[k][cell] for k in ARMS}))
    return business, controls


def summary(label, group):
    matched = scope.graded(group, ARMS)
    return [label, len(matched), *(scope.score(matched, k) for k in ARMS),
            *(sum(r[k]["declined"] for r in matched) for k in ARMS),
            *scope.changes(matched, *ARMS)]


def outcome(row):
    if row["declined"]:
        return "declined"
    return row["outcome"]


def flows(common):
    return Counter((outcome(r["full"]), outcome(r["brief"])) for r in common)


def index(rows):
    business, controls = match(rows)
    common = scope.graded(business, ARMS)
    results = [summary("Business trials", business)]
    for model, site in product(study.MODELS, ORIGINS):
        results.append(summary(reports.MODELS[model]+" · "+site.upper(),
                               reports.select(business, model=model, site=site)))
    results += [summary(f"Round {n}", reports.select(business, round=n)) for n in (1, 2, 3)]
    results += [summary(k.title(), reports.select(business, ledger=k)) for k in study.TRANSFER]
    results += [summary(reports.LABELS[q], reports.select(business, question=q)) for q in scope.annual.TASKS]
    results.append(summary("Physical rows · separate", controls))
    status, cards = [], ""
    for arm in ARMS:
        batch = [r[arm] for r in business]
        answers = Counter(outcome(r) for r in batch)
        missing = [r for r in batch if r["outcome"] == "other"]
        status.append((arm.title(), len(batch), answers["correct"], answers["wrong"], answers["declined"],
                       answers["no-answer"], len(missing), sum(r["model_timeout"] for r in missing),
                       sum(r["output_limit"] for r in missing)))
        correct = scope.score(common, arm)
        rate = f"{100*correct/len(common):.1f}%" if common else "—"
        cards += (f"<section>{arm.title()} glossary<strong>{rate}</strong>{correct}/{len(common)} correct · "
                  f'{sum(r[arm]["declined"] for r in common)} declines</section>')
    states = ("correct", "wrong", "declined", "no-answer")
    moves = flows(common)
    transitions = [(a, *(moves[a,b] for b in states)) for a in states]
    sizes = [(k.title(), len(procurement.glossary(k)), len(procurement.brief_glossary(k))) for k in procurement.SCOPES]
    links = "".join(f'<a href="{arm}-{site}-{case}.html">{arm.title()} · {site.upper()} · {ledger.title()} {n}</a>'
                    for arm, site in product(ARMS, ORIGINS) for case,(ledger,n) in study.rounds.TRANSFER_RUNS.items())
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Procurement glossary comparison</title>
<style>{scope.STYLE}
aside{{grid-template-columns:1fr 1fr}}@media(max-width:460px){{aside{{grid-template-columns:1fr}}}}</style>
<main><article><header>PORTALSCOPE / PROCUREMENT · 06</header>
<h1>Does shorter guidance reduce declines?</h1>
<p>Birch and Willow · Three fresh rounds · Both models could fetch portal rows.
Neither received a calculation tool. Scores use {len(common)} of 312 matched business attempts.</p>
<aside>{cards}</aside></article>
<h2>Accuracy and explicit declines</h2><p>Gains and losses count changes in correctness from the full to the brief wording.
A decline or other unusable reply counts as a miss. The rows regroup the same trials.</p>
<div>{table(("Group","Pairs","Full correct","Brief correct","Full declines","Brief declines","Gains","Losses"),results)}</div>
<h2>How answers changed</h2>
<p>Each row starts with the full glossary. Columns show the outcome with the brief glossary.
Declines are explicit. Other no-answers include unusable replies.</p>
<div>{table(("Full → brief","Correct","Wrong","Declined","Other no-answer"),transitions)}</div>
<h2>Coverage</h2><div>{table(("All business","Planned","Correct","Wrong","Declined","Other no-answer","Incomplete","Timeouts","Output limits"),status)}</div>
<p>Timeouts and output limits are subsets of incomplete attempts. Either partner being incomplete excludes
the pair from both scores. The physical-row control is scored separately.</p>
<h2>What changed</h2>
<p>Each table received the same scope names in the same order. The brief descriptions used fewer words.
Both groups had identical question text, sampling, model limits, table verification and API instructions.
These results compare two wordings. They cannot distinguish length from phrasing or predict performance on
other data. The same synthetic ledgers were used for the four-way transfer study.</p>
<div>{table(("Table","Full characters","Brief characters"),sizes)}</div>
<h2>Workspace evidence</h2><p>Each report compares models on the same site, round, ledger and glossary.
<a href="trials.json">Trial records</a></p><nav>{links}</nav></main></html>"""


def collect():
    design.check_stores(study.LENGTH_ROOTS)
    rows, documents = [], {}
    for arm, root in study.LENGTH_ROOTS.items():
        for site, case in product(ORIGINS, study.rounds.TRANSFER_RUNS):
            batch, html = reports.collect(site, case, root=root, inspect_trial=scope.verified.audit)
            for item in batch:
                require(item["arm"] == "control")
                item["arm"] = arm
            rows.extend(batch)
            documents[f"{arm}-{site}-{case}.html"] = html
    documents["index.html"] = index(rows)
    documents["trials.json"] = json.dumps(rows, indent=2)
    return documents


if __name__ == "__main__":
    os.umask(0o077)
    print(reports.publish(collect(), brief=True))

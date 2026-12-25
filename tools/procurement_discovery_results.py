"""Audit the complete saved procurement discovery matrix and export static reports. No requests."""
from collections import Counter
from html import escape
from itertools import product
import json
import os

from opendata_agent_check.aggregates import require
from tools import run_procurement_discovery as study
from tools.procurement_results import LABELS, MODELS, publish
from tools.procurement_scope_results import STYLE
from tools.procurement_view_results import table

ARMS = study.ARMS
TITLES = dict(rows="Rows only", linked="Directory link", inline="Inline operations")
SITES = tuple(study.ORIGINS)


def collect(root=study.ROOT):
    return [study.load(root, j) for batch in study.schedule() for j in batch]


def match(records):
    groups, seen = {}, set()
    expected = {study.filename(j): j for batch in study.schedule() for j in batch}
    for r in records:
        job = r["job"]
        study.validate(r, expected.pop(study.filename(job)))
        require(r["id"] not in seen)
        seen.add(r["id"])
        key = tuple(job[f] for f in study.FIELDS[:-1])
        groups.setdefault(key, {})[job["arm"]] = r
    require(not expected and len(groups)==168)
    for g in groups.values():
        require(set(g)==set(ARMS) and len({r["first_request"] for r in g.values()})==1)
    return [groups[k] for k in sorted(groups)]


def select(groups, **filters):
    return [g for g in groups if all(g["rows"]["job"][k]==v for k,v in filters.items())]


def graded(groups):
    return [g for g in groups if all(r["outcome"] in study.GRADED for r in g.values())]


def correct(record):
    return record["outcome"]=="correct"


def supported(record):
    return correct(record) and record["progress"]["evidence"]


def summary(label, groups):
    common = graded(groups)
    return [label, len(groups), len(common), *(sum(correct(g[a]) for g in common) for a in ARMS),
            *(sum(supported(g[a]) for g in common) for a in ARMS)]


def stages(label, groups, arm):
    batch = [g[arm] for g in groups]
    def count(k):
        return sum(r["progress"][k] for r in batch)
    return [label, TITLES[arm], len(batch), count("catalogue"), count("found"), count("rows"),
            *([count(k) for k in ("listed","executed","first","intended")] if arm!="rows" else ["—"]*4),
            sum(correct(r) for r in batch), sum(supported(r) for r in batch)]


def stage(record):
    """A partition of scheduled attempts. Describe observed evidence, not the model's reasoning."""
    if record["outcome"] not in study.GRADED:
        return "incomplete"
    p = record["progress"]
    if correct(record):
        return "supported" if p["evidence"] else "unsupported"
    if not p["found"]:
        return "source"
    if p["intended"]:
        return "after calculation"
    if p["rows"]:
        return "after rows"
    if p["executed"]:
        return "other calculation"
    return "menu only" if p["listed"] else "metadata only"


def diagnoses(groups):
    keys = ("source","metadata only","menu only","other calculation","after rows",
            "after calculation","unsupported","supported","incomplete")
    result = []
    for model in MODELS:
        for arm in ARMS:
            counts = Counter(stage(g[arm]) for g in select(groups,model=model))
            result.append([MODELS[model], TITLES[arm], *(counts[k] for k in keys)])
    return result


def visibility(groups):
    bars = []
    for arm in ARMS[1:]:
        counts = [sum(g[arm]["progress"][k] for g in groups) for k in ("found","listed","intended")]
        counts.append(sum(g[arm]["progress"]["intended"] and correct(g[arm]) for g in groups))
        steps = ("Suitable source", "Relevant menu", "Right calculation", "Right calculation and answer")
        items = "".join(f'<p>{step} <b>{n}/{len(groups)}</b><meter min="0" max="{len(groups)}" value="{n}" '
                        f'aria-label="{step}"></meter></p>' for n,step in zip(counts, steps))
        bars.append(f'<div class="panel"><h3>{TITLES[arm]}</h3>{items}</div>')
    return '<div class="compare">'+"".join(bars)+'</div>'


def coverage(groups, arm):
    rows = [g[arm] for g in groups]
    counts = Counter(r["outcome"] for r in rows)
    return [TITLES[arm], len(rows), *(counts[k] for k in (*study.GRADED,"limit","provider-error")),
            sum(r["declined"] for r in rows), sum(r["refused"] for r in rows),
            sum(r["tokens"] for r in rows),sum(r["estimated"] for r in rows)]


def changes(groups, before, after):
    common = [g for g in groups if all(g[a]["outcome"] in study.GRADED for a in (before,after))]
    gain = sum(correct(g[after]) and not correct(g[before]) for g in common)
    lost = sum(correct(g[before]) and not correct(g[after]) for g in common)
    return [TITLES[before]+" → "+TITLES[after], len(common), gain, lost,
            f"{100*(gain-lost)/len(common):+.1f} points" if common else "—"]


def card(groups, arm):
    common = graded(groups)
    n = sum(correct(g[arm]) for g in common)
    score = f"{n/len(common):.1%}" if common else "—"
    backed = sum(supported(g[arm]) for g in common)
    return f"<section>{TITLES[arm]}<strong>{score}</strong>{n}/{len(common)} correct · {backed} with evidence</section>"


def trail(r):
    steps = []
    for e in r["events"]:
        k = e["kind"]
        label = k.title()
        if k == "dataset":
            label = e["source"].title()
        if k == "calculation":
            c = e["receipt"]
            label = f'{c["operation"]} {c["scope"]} on {e["source"]} = {c["result"]:,}'
        elif k in ("rows", "directory"):
            label += " · "+e["source"]
        steps.append(escape(label)+("" if e["delivered"] else " (unsent)"))
    return " → ".join(steps) or "No results"


def path_report(groups, model, site):
    title = MODELS[model]+" · "+site.upper()
    body = ""
    for group in select(groups,model=model,site=site):
        job=group["rows"]["job"]
        text=escape(study.question(job).sentence)
        body += f'<h2>Round {job["round"]} · {job["ledger"].title()} · {LABELS[job["question"]]}</h2>'
        body += f'<p>{text} <b>Reference answer {study.expected(job):,}</b></p>'
        for a in ARMS:
            r=group[a]
            state="declined" if r["declined"] else r["outcome"]
            if r["reason"]:
                state += " · "+r["reason"]
            evidence="Relevant evidence delivered" if r["progress"]["evidence"] else "No qualifying evidence"
            body += (f'<div class="path"><b>{TITLES[a]} · {escape(state)}</b> · {evidence} · '
                     f'{r["refused"]} refused<br>{trail(r)}</div>')
    return head(title)+f"""<main><a href="index.html">← All results</a><h1>{title}</h1>
<p>Paths show successful reads in call order. Unsent results were never included in a model request.
Refused calls count separately. PortalScope computed every calculation over checked portal rows.
The reference answer was withheld from the model. Physical row counts are controls.</p>{body}</main></html>"""


def head(title):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · PortalScope</title>
<style>{STYLE}
aside{{grid-template-columns:repeat(3,1fr)}}nav{{grid-template-columns:repeat(2,1fr)}}
.compare{{display:grid;grid-template-columns:1fr 1fr;gap:16px;background:transparent}}
.panel{{padding:10px 20px;margin:0}}.panel b{{float:right}}meter{{width:100%;height:18px}}
meter::-webkit-meter-optimum-value{{background:#087e70}}
.path{{padding:14px;overflow-wrap:anywhere}}a:focus-visible{{outline:3px solid #b04a12}}
@media(max-width:610px){{aside,nav,.compare{{grid-template-columns:1fr}}}}
@media print{{table{{white-space:normal}}td,th{{overflow-wrap:anywhere}}}}
</style>"""


def index(groups):
    controls = select(groups, question="rows")
    business = [g for g in groups if g["rows"]["job"]["question"]!="rows"]
    common = graded(business)
    scores = [summary("All business questions",business)]
    paths = [stages("All",business,arm) for arm in ARMS]
    links = ""
    for model,site in product(MODELS,SITES):
        segment=select(business,model=model,site=site)
        name=MODELS[model]+" · "+site.upper()
        scores.append(summary(name,segment))
        paths.extend(stages(name,segment,arm) for arm in ARMS)
        links+=f'<a href="{model}-{site}.html">{name} ↗</a>'
    scores += [summary(k.title(),select(business,ledger=k)) for k in study.raw.TRANSFER]
    scores += [summary(f"Round {n}",select(business,round=n)) for n in (1,2,3)]
    scores += [summary(LABELS[k],select(business,question=k)) for k in study.QUESTIONS if k!="rows"]
    scores.append(summary("Physical rows · separate",controls))
    contrasts = [changes(business,*pair) for pair in [("rows","linked"),("rows","inline"),("linked","inline")]]
    return head("Independent operation discovery")+f"""<main><article>
<header>PORTALSCOPE / PROCUREMENT · 07</header>
<h1>Can agents find the right calculation?</h1>
<p>Each model started with a portal URL, one question and a read tool. It could choose a dataset and follow links.
Scores cover {len(common)} of {len(business)} business cases graded in every condition.</p>
<aside>{''.join(card(business,a) for a in ARMS)}</aside></article>
<h2>What changed after opening a dataset</h2>
<p><b>Rows only</b> exposed the complete table. <b>Directory link</b> added a link to a separate list
of calculations. <b>Inline operations</b> showed that same list immediately. Both retained the row link.
The initial request was identical across the three conditions for each case.</p>
<p>The browser projected the 16 registered procurement datasets from each local catalogue.
PortalScope supplied the navigation links and ran the calculations on verified DKAN and CKAN rows.
This tests discovery inside that view. It does not measure unaided web search or native API availability.</p>
<h2>From finding the source to using it</h2>
<p>All business attempts with operations available. Each step requires the previous one.
Correct answers from rows alone are included in accuracy below.</p>{visibility(business)}
<h2>Matched accuracy</h2>
<p>Numbers are counts. The final three columns require both a correct answer and delivery of
the relevant rows or the requested calculation on a suitable dataset. Delivery cannot prove reliance.
Each section regroups the same sample.</p>
<div>{table(("Group","Planned","Matched","Rows","Link","Inline","Rows + evidence","Link + evidence","Inline + evidence"),scores)}</div>
<h2>Changes in correct answers</h2>
<p>Each comparison uses every case graded in those two conditions. Gains and losses refer to the second condition.</p>
<div>{table(("Comparison","Pairs","Gained","Lost","Net change"),contrasts)}</div>
<h2>What reached the model</h2>
<p>All scheduled business attempts, including incomplete trials. Delivery means a provider request containing the result was sent, even if the response timed out. A source is a dataset that can answer
the question. Menu means the relevant calculation list was sent. Ran any includes calculations
on the wrong dataset. First right and ever right check the source, scope and operation.
Rows and calculations can overlap. A dash means unavailable.</p>
<div>{table(("Group","Access","Attempts","Catalogue","Source","Rows","Menu","Ran any","First right","Ever right","Correct","With evidence"),paths)}</div>
<h2>Where attempts ended</h2>
<p>Each business attempt appears once. The first six outcome columns count misses.
Metadata only means a suitable source was opened without relevant rows, a relevant menu or a calculation.
Menu only means the list was sent without a calculation or relevant rows.
A miss after both relevant rows and the right calculation counts under the calculation.
The last three columns separate correct answers without and with evidence, and incomplete attempts.</p>
<div>{table(("Model","Access","No source","Metadata only","Menu only","Other calculation","After rows",
"After right calculation","Correct unsupported","Correct supported","Incomplete"),diagnoses(business))}</div>
<h2>Coverage and resources</h2>
<p>Declines are a subset of no-answers. No-answers count as misses. Limits and provider errors exclude a
case from matched accuracy. Refusals count individual calls. Measured and estimated tokens are separate.</p>
<div>{table(("Access","Attempts","Correct","Wrong","No answer","Limit","Provider","Declines","Refusals","Measured","Estimated"),
[coverage(business,a) for a in ARMS])}</div>
<h2>Follow each attempt</h2><nav>{links}</nav>
<p><a href="trials.json">Download trial records</a></p>
<p>Birch and Willow are synthetic. Three rounds reuse each question on both sites.
Repeated observations are correlated. Row controls are excluded from business scores.</p></main></html>"""


def export(records):
    groups=match(records)
    docs={"index.html":index(groups)}
    for model,site in product(MODELS,SITES):
        docs[f"{model}-{site}.html"]=path_report(groups,model,site)
    # No model replies, private job identifiers, addresses or original request bodies.
    public=[{k:v for k,v in r.items() if k not in ("answer","id","protocol","first_request")} for r in records]
    docs["trials.json"]=json.dumps(public,indent=2)
    return docs


if __name__ == "__main__":
    os.umask(0o077)
    print(publish(export(collect()), discovery=True))

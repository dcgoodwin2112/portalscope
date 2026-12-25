"""Audit the complete native procurement matrix and export matching first and final results offline."""
from html import escape
from itertools import product
import json
import os

from opendata_agent_check.aggregates import require
from tools import run_native_procurement as study
from tools.procurement_discovery_results import head, trail, correct, supported
from tools.procurement_results import LABELS, MODELS, publish
from tools.procurement_view_results import table

base, ARMS = study.base, study.ARMS
TITLES = dict(rows="Rows only",linked="Directory link",inline="Client inline",native="Portal metadata")
RECOVERY = {"continue":"Continue reading","format":"Answer format"}


def collect(root=study.ROOT):
    return [study.load(root,j) for batch in study.schedule() for j in batch]


def last(r):
    return r["followup"] or r["initial"]


def first(r):
    return r["initial"]


def match(records):
    expected = {base.filename(j):j for batch in study.schedule() for j in batch}
    seen, groups = set(), {}
    for r in records:
        j = first(r)["job"]
        filename = base.filename(j)
        require(filename in expected)
        study.validate(r,expected.pop(filename))
        key = tuple(j[f] for f in base.FIELDS[:-1])
        require(first(r)["id"] not in seen)
        seen.add(first(r)["id"])
        groups.setdefault(key,{})[j["arm"]] = r
    require(not expected and len(groups)==168)
    for g in groups.values():
        require(set(g)==set(ARMS) and len({first(r)["first_request"] for r in g.values()})==1)
    return [groups[k] for k in sorted(groups)]


def business(groups):
    return [g for g in groups if first(g["rows"])["job"]["question"]!="rows"]


def select(groups, **filters):
    return [g for g in groups if all(first(g["rows"])["job"][k]==v for k,v in filters.items())]


def common(groups, arms=ARMS, times=(first,last)):
    return [g for g in groups if all(t(g[a])["outcome"] in base.GRADED for t in times for a in arms)]


def score(group, arm, when, metric=correct):
    return sum(metric(when(g[arm])) for g in group)


def summary(label, groups):
    cohort = common(groups)
    return [label, len(groups), len(cohort), *(score(cohort,a,t) for a in ARMS for t in (first,last))]


def stages(label, group, arm):
    def count(t,k):
        return sum(t(g[arm])["progress"][k] for g in group)
    return [label, TITLES[arm],len(group),count(first,"found"),
            *([count(first,"listed"), count(first,"intended"), count(last,"intended")] if arm!="rows" else ["—"]*3),
            score(group,arm,first),score(group,arm,last),score(group,arm,last,supported)]


def recover(label, batch, kind):
    selected = [r for r in batch if r["recovery"]==kind]
    def delta(k):
        return sum(last(r)[k]-first(r)[k] for r in selected)
    return [label, RECOVERY[kind],len(selected),sum(last(r)["requests"]>first(r)["requests"] for r in selected),
            sum(not first(r)["progress"]["intended"] and last(r)["progress"]["intended"] for r in selected),
            sum(not correct(first(r)) and correct(last(r)) for r in selected),
            sum(correct(first(r)) and last(r)["outcome"] in ("wrong","no-answer") for r in selected),
            sum(last(r)["outcome"] not in base.GRADED for r in selected),
            delta("requests"),delta("calls"),delta("tokens"),delta("estimated")]


def coverage(groups,arm):
    batch = [g[arm] for g in groups]
    return [TITLES[arm],len(batch),*(sum(t(r)["outcome"]==k for r in batch)
            for t in (first,last) for k in (*base.GRADED,"limit","provider-error"))]


def card(cohort, arm):
    start, end = [score(cohort,arm,t) for t in (first,last)]
    percent = f"{end/len(cohort):.1%}" if cohort else "—"
    return f"<section>{TITLES[arm]}<strong>{percent}</strong>{start} → {end} of {len(cohort)} correct</section>"


def index(groups):
    cases = business(groups)
    cohort = common(cases)
    scores = [summary("All business attempts",cases)]
    paths, recovery = [], []
    links = ""
    for model,site in product(MODELS,study.ORIGINS):
        label = MODELS[model]+" · "+site.upper()
        scores.append(summary(label,select(cases,model=model,site=site)))
        links += f'<a href="{model}-{site}.html">{label} ↗</a>'
    for model in (None,*MODELS):
        segment = select(cases,model=model) if model else cases
        label = MODELS[model] if model else "Both"
        paths.extend(stages(label,segment,a) for a in ARMS)
        batch = [r for g in segment for r in g.values()]
        recovery.extend(recover(label,batch,k) for k in RECOVERY)
    for arm in ARMS[1:]:
        recovery.extend(recover(TITLES[arm],[g[arm] for g in cases],k) for k in RECOVERY)
    scores.extend(summary(f"Round {n}",select(cases,round=n)) for n in (1,2,3))
    scores.extend(summary(k.title(),select(cases,ledger=k)) for k in base.raw.TRANSFER)
    scores.extend(summary(LABELS[q],select(cases,question=q)) for q in base.QUESTIONS if q!="rows")
    scores.append(summary("Physical rows · control",select(groups,question="rows")))
    return head("Published calculations and continuation")+f"""
<style>aside{{grid-template-columns:repeat(4,1fr)}}@media(max-width:850px){{aside{{grid-template-columns:1fr 1fr}}}}
@media(max-width:480px){{aside{{grid-template-columns:1fr}}}}.panel h3{{font-size:1.3em}}</style>
<main><article><header>PORTALSCOPE / PROCUREMENT · 08</header>
<h1>Can agents use portal-published calculations?</h1>
<p>Each model started with a portal URL, a business question and one read tool.
Final accuracy and first → final counts cover {len(cohort)} of {len(cases)} cases graded throughout.</p>
<aside>{''.join(card(cohort,a) for a in ARMS)}</aside></article>
<h2>What changed</h2>
<p>The model could read complete rows in every condition. The directory added one link.
Client inline listed operations when the model opened a dataset. Portal metadata showed the same list,
read from the DKAN data dictionary or CKAN resource description and checked on every open.
Eight study datasets had operations. Eight alternatives had rows only.</p>
<p>PortalScope provided the catalogue reader and calculated results over verified site rows.
The client and portal lists have the same presentation, so differences between them can reflect
run variability. Only the source of the list changed.</p>
<h2>First and final answers</h2>
<p>Each pair of columns gives correct counts on the same matched cases.
No-answers count as misses. An incomplete first or final attempt excludes that case from all eight scores.
The final row is a separate control. Other sections regroup the business attempts.</p>
<div>{table(("Group","Planned","Matched",*(f"{a} {t}" for a in ("Rows","Link","Client","Portal") for t in ("first","final"))),scores)}</div>
<h2>What the models received</h2>
<p>All scheduled business attempts. Source and menu mean the appropriate dataset and operation list were
sent before the first answer. Used means the intended result was sent, even if the provider later failed.
Supported counts correct final answers with suitable rows or the intended result delivered.</p>
<div>{table(("Model","Access","Trials","Source","Menu","Used first","Used final","First correct","Final correct","Supported"),paths)}</div>
<h2>One more opportunity</h2>
<p>A model that stopped after a menu without reading data could continue once. After a calculation,
a missing answer line could instead trigger a reminder with tools disabled. Neither depends on correctness.
Gains and losses compare graded replies. Incomplete follow-ups appear separately.
Extra calls count tool attempts, including refusals. Token columns show only added usage.</p>
<div>{table(("Group","Reminder","Eligible","Sent","New right operation","Gained","Lost","Incomplete",
"Extra model requests","Extra calls","Measured","Estimated"),recovery)}</div>
<h2>Coverage</h2>
<p>Each block gives correct, wrong, no-answer, limit and provider-error counts. Repeated questions on
the same synthetic ledgers are correlated. The experiment does not test general web navigation.</p>
<div>{table(("Access","Planned",*(t+" "+k for t in ("First","Final") for k in ("correct","wrong","no answer","limit","error"))),
[coverage(cases,a) for a in ARMS])}</div>
<h2>Inspect individual journeys</h2><nav>{links}</nav><p><a href="trials.json">Trial records</a></p></main></html>"""


def label(row):
    state = "declined" if row["declined"] else row["outcome"]
    return escape(state+(" · "+row["reason"] if row["reason"] else ""))


def journey(groups,model,site):
    title = MODELS[model]+" · "+site.upper()
    body = ""
    for g in select(groups,model=model,site=site):
        job = first(g["rows"])["job"]
        body += f'<h2>Round {job["round"]} · {job["ledger"].title()} · {LABELS[job["question"]]}</h2>'
        body += f'<p>{escape(base.question(job).sentence)} <b>Reference answer {base.expected(job):,}</b></p>'
        for a in ARMS:
            r = g[a]
            before, after = first(r), last(r)
            text = f"<b>{TITLES[a]} · {label(before)}</b><br>{trail(before)}"
            if r["recovery"]:
                extra = after["events"][len(before["events"]):]
                sent = after["requests"]>before["requests"]
                text += f'<br><b>{RECOVERY[r["recovery"]]} · {label(after)}</b> · '
                text += (trail(dict(events=extra)) if extra else "No further reads") if sent else "Reminder not sent"
            if a=="native":
                text += f'<br>Verified metadata reads · {len(r["publication"])}'
            body += f'<div class="path">{text}<br>Refused reads · {after["refused"]}</div>'
    return head(title)+f"""<main><a href="index.html">← All results</a><h1>{title}</h1>
<p>The reference answer was withheld. Paths show successful actions. Unsent results were never sent to
the provider. Calculations ran in PortalScope. Physical rows are separate controls.</p>{body}</main></html>"""


def public(row):
    if row is None:
        return None
    return {k:row[k] for k in ("job","turns","requests","calls","refused","tokens","estimated","milliseconds",
                               "events","outcome","reason","declined","progress")}


def export(records):
    groups=match(records)
    docs={"index.html":index(groups)}
    for model, site in product(MODELS,study.ORIGINS):
        docs[f"{model}-{site}.html"]=journey(groups,model,site)
    docs["trials.json"]=json.dumps([dict(initial=public(first(r)),followup=public(r["followup"]),
                                          recovery=r["recovery"],publication=r["publication"]) for r in records],indent=2)
    return docs


if __name__=="__main__":
    os.umask(0o077)
    print(publish(export(collect()), native=True))

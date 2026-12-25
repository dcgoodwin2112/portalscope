"""Replay the two complete local matrices and export aggregate findings and sanitized journeys."""
from itertools import product
import json
import os

from opendata_agent_check.aggregates import require
from tools import run_procurement_receipts as study, run_payment_discovery as pay
from tools.native_procurement_results import first, last, correct, supported
from tools.procurement_discovery_results import head
from tools.procurement_results import MODELS, publish
from tools.procurement_view_results import table

base = study.base
LABELS = {"plain-generic":"Original · generic","plain-targeted":"Original · targeted",
          "net-generic":"Signed net · generic","net-targeted":"Signed net · targeted",
          "existing":"Existing operations","extended":"With payment operations"}


def collect(root=study.ROOT):
    return [study.load(root,j,exp.validate) for exp in (study,pay) for batch in exp.schedule() for j in batch]


def match(records):
    pending = {study.filename(j):(j,exp) for exp in (study,pay) for batch in exp.schedule() for j in batch}
    seen,groups = set(),{}
    for r in records:
        key = study.filename(first(r)["job"])
        require(key in pending)
        j,exp = pending.pop(key)
        exp.validate(r,j)
        require(first(r)["id"] not in seen)
        seen.add(first(r)["id"])
        group = tuple(j[k] for k in base.FIELDS[:-1])
        groups.setdefault(group,{})[j["variant"]]=r
    require(not pending and len(groups)==160)
    for g in groups.values():
        arms = pay.ARMS if "existing" in g else study.ARMS
        require(set(g)==set(arms) and len({first(r)["first_request"] for r in g.values()})==1)
    return [groups[k] for k in sorted(groups)]


def case(g):
    return first(next(iter(g.values())))["job"]


def select(groups,**filters):
    return [g for g in groups if all(case(g)[k]==v for k,v in filters.items())]


def common(groups):
    return [g for g in groups if all(t(r)["outcome"] in base.GRADED for r in g.values() for t in (first,last))]


def paired(label,groups,arms=study.ARMS):
    cohort=common(groups)
    def cell(a):
        scores = [sum(correct(t(g[a])) for g in cohort) for t in (first,last)]
        return " → ".join(map(str,scores)) if a in study.ARMS else scores[-1]
    return [label,len(groups),len(cohort),*(cell(a) for a in arms)]


def recovery(label,rs):
    eligible=[r for r in rs if r["recovery"]]
    def delta(k):
        return sum(last(r)[k]-first(r)[k] for r in eligible)
    return [label,len(rs),len(eligible),sum(last(r)["requests"]>first(r)["requests"] for r in eligible),
            sum(last(r)["progress"]["intended"] for r in eligible),
            sum(correct(last(r)) and not correct(first(r)) for r in eligible),
            sum(correct(first(r)) and last(r)["outcome"] in ("wrong","no-answer") for r in eligible),
            sum(last(r)["outcome"] not in base.GRADED for r in eligible),
            delta("requests"),delta("calls"),delta("tokens"),delta("estimated")]


def coverage(label,rs):
    rows=[last(r) for r in rs]
    return [label,len(rs),sum(correct(first(r)) for r in rs),sum(correct(x) for x in rows),
            sum(supported(x) for x in rows),*(sum(x["progress"][k] for x in rows) for k in ("rows","listed","intended")),
            *(sum(x["outcome"]==k for x in rows) for k in ("wrong","no-answer","limit","provider-error"))]


def exposure(label,rs):
    def seen(row):
        return any(e["delivered"] and e["kind"]=="calculation" and
                   (e["receipt"]["scope"],e["receipt"]["operation"])==("amendments_2025","sum")
                   for e in row["events"])
    return [label,len(rs),sum(seen(first(r)) for r in rs),sum(seen(last(r)) for r in rs),
            *(sum(seen(last(r)) and first(r)["job"]["question"]==q for r in rs) for q in study.QUESTIONS)]


def public(row):
    if row is None:
        return None
    events=[]
    for e in row["events"]:
        item={k:e[k] for k in ("kind","turn","delivered","source") if k in e}
        if "receipt" in e:
            item.update({k:e["receipt"][k] for k in ("scope","operation")})
        events.append(item)
    return dict(events=events,**{k:row[k] for k in ("job","requests","calls","turns","refused","tokens",
                "estimated","milliseconds","outcome","reason","declined","progress")})


def journey(groups,model,site):
    title=MODELS[model]+" · "+site.upper()
    html=head(title)+f'<main><a href="index.html">← All results</a><h1>{title}</h1>'
    html+="<p>Successful reads in order. Unsent results never reached the provider. Answers and calculation values are withheld.</p>"
    for g in select(groups,model=model,site=site):
        j=case(g)
        q=pay.question(j) if "existing" in g else base.question(j)
        html+=f'<h2>Round {j["round"]} · {j["ledger"].title()} · {j["question"].title()}</h2><p>{q.sentence}</p>'
        for arm in (pay.ARMS if "existing" in g else study.ARMS):
            r=g[arm]
            paths=[]
            for t in ((first,last) if r["recovery"] else (first,)):
                x=public(t(r))
                start = len(first(r)["events"]) if t==last else 0
                steps=[" ".join(str(e[k]) for k in ("kind","source","operation","scope") if k in e)
                       +("" if e["delivered"] else " (unsent)") for e in x["events"][start:]]
                label=LABELS[arm] if t==first else ("Retry" if x["requests"]>first(r)["requests"] else "Retry not sent")
                outcome="declined" if x["declined"] else x["outcome"]
                paths.append(f'<b>{label} · {outcome}</b><br>'+(" → ".join(steps) or "No new reads"))
            html+='<div class="path">'+"<br>".join(paths)+"</div>"
    return html+"</main></html>"


def index(groups):
    main=[g for g in groups if "existing" not in g]
    payments=[g for g in groups if "existing" in g]
    amendments=select(main,question="amendments")
    summary,pairs,paths,retries,shown=[],[],[],[],[]
    nav=""
    def add(label,sub,arms,out):
        out.append(paired(label,sub,arms))
    add("All questions",main,study.ARMS,summary)
    for q in study.QUESTIONS:
        add(q.title(),select(main,question=q),study.ARMS,summary)
    for m in MODELS:
        add(MODELS[m]+" · amendments",select(amendments,model=m),study.ARMS,summary)
    for m,s in product(MODELS,study.native.ORIGINS):
        label=MODELS[m]+" · "+s.upper()
        nav+=f'<a href="{m}-{s}.html">{label} ↗</a>'
        add(label,select(main,model=m,site=s),study.ARMS,summary)
        add(label,select(payments,model=m,site=s),pay.ARMS,pairs)
    for a in study.ARMS:
        rs=[g[a] for g in main]
        paths.append(coverage(LABELS[a],rs))
        retries.append(recovery(LABELS[a],rs))
        shown.append(exposure(LABELS[a],rs))
    for q in pay.QUESTIONS:
        sub=select(payments,question=q)
        add(q.title(),sub,pay.ARMS,pairs)
        for a in pay.ARMS:
            paths.append(coverage(q.title()+" · "+LABELS[a], [g[a] for g in sub]))
    for prompt in study.PROMPTS:
        retries.append(recovery("All · "+prompt,[g[a] for g in main for a in study.ARMS if a.endswith(prompt)]))
    def card(title,gs,arms):
        subset=common(gs)
        n=len(subset)*len(arms)
        counts=[sum(correct(t(g[a])) for a in arms for g in subset) for t in (first,last)]
        value=f"{counts[1]/n:.1%}" if n else "—"
        return f"<section>{title}<strong>{value}</strong>{counts[0]} → {counts[1]} of {n} correct</section>"
    cards="".join(card(title,amendments,[a for a in study.ARMS if a.startswith(k)])
                  for k,title in (("plain","Original receipt"),("net","Signed net receipt")))
    headers=("Group","Planned","Matched")
    return head("How agents interpret calculations")+f"""
<style>aside{{grid-template-columns:repeat(2,1fr)}}@media(max-width:480px){{aside,nav{{grid-template-columns:1fr}}}}</style>
<main><article><header>PORTALSCOPE / PROCUREMENT · 09</header>
<h1>Do agents understand net amendments?</h1>
<p>Correct answers before and after one optional retry. Each matched amendment case contributes
two starts per receipt, one per retry policy. Both use operations published on local DKAN and CKAN.</p>
<aside>{cards}</aside></article>
<h2>Receipt and retry comparison</h2>
<p>384 fresh starts on two synthetic ledgers. The signed net receipt explains that the annual,
contract and raw totals describe one measure. Only the amendment sum changes wording. Each row
counts the same cases across four conditions. A limit or provider error removes the whole case
from matched scores. Missing answers count as misses.</p>
<div>{table((*headers,*(LABELS[a] for a in study.ARMS)),summary)}</div>
<h2>Who saw the amendment receipt?</h2>
<p>Each start counts once if any amendment sum reached the model, even on an unrelated question.
The last three columns split final exposure by question. Receipt assignment alone does not imply delivery.</p>
<div>{table(("Condition","Starts","Before retry","Final","Amendments","Year-end value","Cash paid"),shown)}</div>
<h2>When the agent stopped at the menu</h2>
<p>One opportunity to continue after a menu and no data read. The generic reminder asks for another
attempt. The targeted reminder points out the unread data. Neither reveals the grade. These are
independent conversations. Different trials can stall under each policy. Gains and losses compare
graded answers. Tokens and requests show additional cost.</p>
<div>{table(("Policy","Starts","Eligible","Sent","Intended result","Gained","Lost","Incomplete",
"Requests","Tool calls","Measured tokens","Estimated"),retries)}</div>
<h2>Counting paid contracts and transactions</h2>
<p>128 separate starts with no retry. PortalScope added two choices to the existing menu on
raw and payment tables. Distinct counts contracts. Halves counts transactions in January–June and
July–December, requiring a complete JSON object. All calculations ran in PortalScope.</p>
<div>{table((*headers,*(LABELS[a] for a in pay.ARMS)),pairs)}</div>
<h2>All scheduled attempts</h2>
<p>Supported means correct with suitable rows or the requested calculation delivered. Menu and
result refer to the requested operation. A matching number alone can be coincidental.
For example, Willow has as many payment transactions as paid contracts.</p>
<div>{table(("Condition","Starts","First","Final","Supported","Rows","Menu","Result","Wrong","No answer","Limit","Error"),paths)}</div>
<h2>Inspect the journeys</h2><nav>{nav}</nav><p><a href="trials.json">Sanitized trial records</a></p>
<small>Four rounds per model, portal and ledger. Repeated observations on fixed data are correlated.
The bounded reader verifies live metadata. This study does not measure unrestricted browsing.</small></main></html>"""


def export(records):
    groups=match(records)
    docs={"index.html":index(groups)}
    for m,s in product(MODELS,study.native.ORIGINS):
        docs[f"{m}-{s}.html"]=journey(groups,m,s)
    docs["trials.json"]=json.dumps([dict(initial=public(first(r)),followup=public(r["followup"]),
                                          recovery=r["recovery"]) for r in records],indent=2)
    return docs


if __name__=="__main__":
    os.umask(0o077)
    print(publish(export(collect()),receipts=True))

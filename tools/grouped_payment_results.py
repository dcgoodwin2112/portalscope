"""Offline grouped-payment comparison. Share outcome categories, never model prose or receipt values."""
from itertools import product
import json
import os

from opendata_agent_check.aggregates import require
from tools import run_grouped_payments as run
from tools.native_procurement_results import first, last, correct, supported
from tools.procurement_discovery_results import head
from tools.procurement_results import MODELS, publish
from tools.procurement_view_results import table

LABELS={"existing":"Ordinary menu","extended":"Added operations"}
ARMS=run.pay.ARMS


def collect(root=run.ROOT):
    return [run.study.load(root,j,run.validate) for b in run.schedule() for j in b]


def match(records):
    pending={run.study.filename(j):j for b in run.schedule() for j in b}
    groups,seen={},set()
    for r in records:
        filename=run.study.filename(first(r)["job"])
        require(filename in pending)
        j=pending.pop(filename)
        run.validate(r,j)
        require(first(r)["id"] not in seen)
        seen.add(first(r)["id"])
        key=tuple(j[k] for k in run.base.FIELDS[:-1])
        groups.setdefault(key,{})[j["variant"]]=r
    require(not pending and len(groups)==128)
    for g in groups.values():
        require(set(g)==set(ARMS) and len({first(r)["first_request"] for r in g.values()})==1)
    return [groups[k] for k in sorted(groups)]


def select(groups,**filters):
    return [g for g in groups if all(first(g["existing"])["job"][k]==v for k,v in filters.items())]


def common(groups):
    return [g for g in groups if all(t(r)["outcome"] in run.base.GRADED
                                     for r in g.values() for t in (first,last))]


def grade(r,t):
    if not r["grades"] or t(r)["outcome"] not in run.base.GRADED:
        return {}
    g=r["grades"][0 if t==first else -1]
    return {k:g[k] for k in ("shape","facts","compliant")}


def scores(rs,t):
    grades=[grade(r,t) for r in rs]
    return [sum(g.get("facts") is True for g in grades),sum(g.get("compliant") is True for g in grades),
            sum(correct(t(r)) for r in rs)]


def paired(label,groups):
    cohort=common(groups)
    def counts(a,t):
        return scores([g[a] for g in cohort],t)
    before,after=counts("extended",first),counts("extended",last)
    return [label,len(groups),len(cohort),counts("existing",last)[2],
            *(f"{x} → {y}" for x,y in zip(before,after)),sum(supported(last(g["extended"])) for g in cohort)]


def coverage(label,rs,t):
    facts,valid,both=scores(rs,t)
    wrong=sum(grade(r,t).get("facts") is False for r in rs)
    incomplete=sum(t(r)["outcome"] not in run.base.GRADED for r in rs)
    return [label,len(rs),sum(t(r)["progress"]["intended"] for r in rs),facts,wrong,
            len(rs)-incomplete-facts-wrong,valid,both,sum(supported(t(r)) for r in rs),incomplete]


def recovery(label,rs):
    retry=[r for r in rs if r["recovery"]]
    def delta(k):
        return sum(last(r)[k]-first(r)[k] for r in retry)
    return [label,len(retry),delta("requests"),sum(grade(r,first)["facts"] is True for r in retry),
            sum(grade(r,last).get("compliant") is True for r in retry),sum(correct(last(r)) for r in retry),
            sum(last(r)["outcome"] in run.base.GRADED and grade(r,first)["facts"] is True
                and grade(r,last).get("facts") is not True for r in retry),
            sum(last(r)["outcome"] not in run.base.GRADED for r in retry),
            delta("calls"),delta("tokens"),delta("estimated")]


def public(r,t):
    row=t(r)
    fields=("job","turns","requests","calls","refused","tokens","estimated","milliseconds","progress",
            "outcome","reason","declined")
    return dict(quality=grade(r,t),**{k:row[k] for k in fields})


def journey(groups,m,s):
    title=MODELS[m]+" · "+s.upper()
    html=head(title)+f'<main><a href="index.html">← Comparison</a><h1>{title}</h1>'
    html+="<p>Each retry uses the same evidence. Paths omit answers and identifying values.</p>"
    for g in select(groups,model=m,site=s):
        j=first(g["existing"])["job"]
        html+=f'<h2>Round {j["round"]} · {j["ledger"].title()} · {j["question"].title()}</h2>'
        html+=f'<p>{run.pay.question(j).sentence}</p>'
        for a in ARMS:
            r=g[a]
            steps=[]
            for e in first(r)["events"]:
                label=e["kind"]+" "+e.get("source","")
                if "receipt" in e:
                    label+=" "+e["receipt"]["operation"]+" "+e["receipt"]["scope"]
                steps.append(label+("" if e["delivered"] else " (unsent)"))
            html+=f'<div class="path"><b>{LABELS[a]}</b><br>'+(" → ".join(steps) or "No successful reads")
            for t in ([first,last] if r["recovery"] else [first]):
                x=grade(r,t)
                stage="First" if t==first else ("Retry" if last(r)["requests"]>first(r)["requests"] else "Retry blocked")
                html+=f'<br><b>{stage}</b> · {t(r)["outcome"]}'
                if x:
                    facts={None:"unknown",True:"correct",False:"wrong"}[x["facts"]]
                    fmt="valid" if x["compliant"] else "not valid"
                    html+=f' · facts {facts} · JSON {fmt} · {x["shape"]}'
            html+="</div>"
    return html+"</main></html>"


def index(groups):
    halves=select(groups,question="halves")
    distinct=select(groups,question="distinct")
    matched=common(halves)
    rs=[g["extended"] for g in matched]
    cards=""
    for label,x,y in zip(("Correct counts","Valid JSON","Correct and valid"),scores(rs,first),scores(rs,last)):
        value=f"{y/len(rs):.1%}" if rs else "—"
        cards+=f"<section>{label}<strong>{value}</strong>{x} → {y} of {len(rs)}</section>"
    rows,controls,retries,paths=[],[],[],[]
    def add(label,**filters):
        rows.append(paired(label,select(halves,**filters)))
        c=select(distinct,**filters)
        cm=common(c)
        controls.append([label,len(c),len(cm),*(sum(correct(last(g[a])) for g in cm) for a in ARMS)])
    add("Both models")
    nav=""
    for m,s in product(MODELS,run.native.ORIGINS):
        label=MODELS[m]+" · "+s.upper()
        add(label,model=m,site=s)
        nav+=f'<a href="{m}-{s}.html">{label} ↗</a>'
    for ledger in run.KEYS:
        add(ledger.title(),ledger=ledger)
    for m in (None,*MODELS):
        batch=select(halves,model=m) if m else halves
        label=MODELS[m] if m else "Both"
        retries.append(recovery(label,[r for g in batch for r in g.values()]))
        for a in ARMS:
            for t in ([first,last] if a=="extended" else [first]):
                stage="first" if t==first else "final"
                paths.append(coverage(label+" · "+LABELS[a]+" · "+stage,[g[a] for g in batch],t))
    return head("Grouped payment recovery")+f"""
<main><article><header>PORTALSCOPE / PROCUREMENT · 10</header>
<h1>Can agents report both half-year counts?</h1>
<p>Before and after a single tool-free retry on the expanded menu. These scores cover
{len(matched)} of {len(halves)} cases graded throughout. Each eligible agent
receives the same evidence again, with one reminder about the answer format.</p>
<aside>{cards}</aside></article>
<h2>Grouped answers on the same cases</h2>
<p>The ordinary menu has payment counts and sums. PortalScope adds a distinct contract count
and a payment count by half-year. Ordinary shows correct, compliant submissions. Arrows show
first and final results with the added operations. A case must have grades at both stages under
both menus. The model, portal and ledger rows regroup the same cases.</p>
<div>{table(("Group","Planned","Matched","Ordinary","Facts","JSON","Both","Supported final"),rows)}</div>
<h2>What changed after the reminder?</h2>
<p>Only a noncompliant answer after a grouped result can trigger a retry. Declines are excluded.
Lost facts counts initially correct facts that became wrong or unverifiable in a graded second submission.
Calls and tokens are additional usage. A retry may resolve missing facts as well as formatting.</p>
<div>{table(("Model","Eligible","Sent","Facts before","Valid after","Both after","Lost facts","Incomplete",
"Tool calls","Tokens","Estimated"),retries)}</div>
<h2>All scheduled grouped attempts</h2>
<p>Valid JSON requires exactly H1 and H2 with nonnegative integer counts. Facts also recognize
complete labeled counts, ordered pairs and certain wrapped objects. Unknown includes missing or
ambiguous replies. Incomplete covers a provider error or limit. Result means the requested
calculation was delivered. Supported means a correct, compliant answer with suitable rows or that result.</p>
<div>{table(("Condition","Starts","Result","Facts right","Wrong","Unknown","JSON","Both","Supported","Incomplete"),paths)}</div>
<h2>Distinct paid contracts</h2>
<p>These questions use the original numeric answer format with no retry. The table shows correct answers.</p>
<div>{table(("Group","Planned","Matched","Ordinary","Added operations"),controls)}</div>
<h2>Inspect individual trials</h2><nav>{nav}</nav><p><a href="trials.json">Sanitized trial records</a></p>
<small>256 fresh conversations · four rounds · four synthetic ledgers · local DKAN and CKAN.
Repeated observations are correlated. PortalScope reads a bounded catalogue and executes the calculations.</small>
</main></html>"""


def export(records):
    groups=match(records)
    docs={"index.html":index(groups)}
    for m,s in product(MODELS,run.native.ORIGINS):
        docs[f"{m}-{s}.html"]=journey(groups,m,s)
    docs["trials.json"]=json.dumps([dict(initial=public(r,first),followup=public(r,last) if r["followup"] else None,
                                          recovery=r["recovery"]) for r in records],indent=2)
    return docs


if __name__=="__main__":
    os.umask(0o077)
    print(publish(export(collect()),grouped=True))

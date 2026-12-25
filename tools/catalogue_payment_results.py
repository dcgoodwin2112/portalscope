"""Replay the local catalogue trial matrix into a portable report and public study snapshot."""
from collections import defaultdict
from itertools import product
import json
import os

from opendata_agent_check.aggregates import require
from opendata_agent_check.workspace import payments
from tools import run_catalogue_payments as run
from tools.grouped_payment_results import first, last, grade, correct
from tools.procurement_discovery_results import head
from tools.procurement_view_results import table
from tools.procurement_results import publish


def public(record):
    a, b = first(record), last(record)
    j = a["job"]
    def stage(t):
        g = grade(record,t)
        return dict(shape=g.get("shape"), facts=g.get("facts"), compliant=g.get("compliant"),
                    correct=correct(t(record)), incomplete=t(record)["outcome"] not in run.base.GRADED,
                    reason=t(record)["reason"])
    p = a["progress"]
    return dict(model=j["model"], site=j["site"], ledger=j["ledger"], round=j["round"],
                condition=j["condition"], catalogue=p["catalogue"], found=p["found"],
                delivered=p["intended"], evidence=p["evidence"], first=stage(first), final=stage(last),
                eligible=record["recovery"]=="format", sent=b["requests"]>a["requests"],
                tokens=b["tokens"], estimated=b["estimated"], retry_tokens=b["tokens"]-a["tokens"])


def collect(root=run.ROOT):
    ids, rows, prompts = set(), [], defaultdict(dict)
    for batch in run.schedule():
        for j in batch:
            r = run.load(j,root)
            row = first(r)
            require(row["id"] not in ids)
            ids.add(row["id"])
            key = tuple(j[k] for k in ("model","site","ledger","round"))
            prompts[key][j["condition"]] = row["first_request"]
            rows.append(public(r))
    for values in prompts.values():
        require(values["links"]==values["summaries"] and values["links-json"]==values["summaries-json"]
                and values["links"]!=values["links-json"])
    return payments.compare(rows)["trials"]


def comparison(data):
    def row(c,v):
        def change(k):
            return f'{v["first"][k]} → {v["final"][k]}'
        return [payments.CONDITIONS[c],v["starts"],v["catalogue"],v["found"],v["delivered"],
                change("facts"),change("compliant"),change("both"),v["supported"],
                f'{v["recovered"]}/{v["retries"]}' if v["retries"] else "—",v["final"]["incomplete"]]
    return "<div>"+table(("Condition","Starts","Catalogue","Found","Result","Facts","JSON","Both",
                          "Supported","Recovered","Incomplete"),
                         [row(c,v) for c,v in data["conditions"].items()])+"</div>"


def export(rows):
    all_cases = payments.compare(rows)
    common = payments.compare(rows,matched=True)
    counts = all_cases["conditions"]
    totals = table(("Condition","Measured tokens","On retries","Estimated tokens"),
                   [[payments.CONDITIONS[k],f'{v["tokens"]:,}',f'{v["retry_tokens"]:,}',v["estimated"]]
                    for k,v in counts.items()])
    def pair(field):
        def value(c):
            row = counts[c]
            return row[field] if field in row else row["final"][field]
        return f'{value("links")} → {value("summaries")}'
    html = head("Finding payment data")+f"""
<main><article><header>PORTALSCOPE / PROCUREMENT · 11</header>
<h1>Can agents find and report payment counts?</h1>
<p>256 conversations · 2 models · 2 local portals · 4 synthetic ledgers · 4 rounds.
Each agent starts with a portal URL and a question about USD payments in each half of 2025.</p>
<p>Links alone → links with summaries · original prompt · 64 starts each</p>
<aside><section>Dataset found<strong>{pair("found")}</strong></section>
<section>Calculation received<strong>{pair("delivered")}</strong></section>
<section>Correct final JSON<strong>{pair("both")}</strong></section></aside>
</article><h2>All scheduled attempts</h2>
<p>Summaries add verified titles and descriptions in link order. The reminder repeats the system
instruction to return plain JSON beside the question. All four conditions offer identical operations
and one optional tool-free retry after a grouped calculation. PortalScope presents the catalogue and executes
the calculations using the local portal data.</p>
{comparison(all_cases)}
<p>Found means an eligible dataset reached the model. Result means it received the requested calculation.
Arrows show first and final counts. Facts require both numbers to be verifiably right. JSON checks format.
Both requires both checks to pass. Supported also requires suitable rows or the intended result.
Recovered shows successes out of tool-free retries sent. A dash means no retries.</p>
<h2>Token use across all starts</h2><div>{totals}</div>
<p>Retry use is included in the measured total. A shorter run can reflect an agent stopping before it finds data.</p>
<h2>Matched cases · {common["comparable"]} of {common["planned"]}</h2>
<p>Every condition must have first and final grades on the same model, portal, ledger and round.
Provider errors and limits are incomplete. Missing answers are misses. Repeated trials are correlated.</p>
{comparison(common)}<h2>All attempts by model and portal</h2>"""
    for m,s in product(payments.MODELS,payments.SITES):
        html += f"<h3>{payments.MODELS[m]} · {s.upper()}</h3>"+comparison(payments.compare(rows,model=m,site=s))
    html += '<p><a href="trials.json">Sanitized trial measurements</a></p></main></html>'
    return {"index.html":html, "trials.json":"[\n"+",\n".join(json.dumps(r,separators=(",",":"))
                                                     for r in all_cases["trials"])+"\n]\n"}


if __name__=="__main__":
    os.umask(0o077)
    print(publish(export(collect()),catalogue=True))

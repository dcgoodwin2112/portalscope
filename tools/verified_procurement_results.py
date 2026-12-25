"""Audit the two fresh guided arms and publish a portable matched report. No inference."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
import json
import os

from opendata_agent_check.aggregates import ORIGINS, require
from opendata_agent_check.workspace import procurement as menu
from tools import procurement as raw, procurement_views as views, procurement_results as reports
from tools import procurement_annual_results as annual, run_verified_procurement as design
from tools.procurement_view_results import table

ARMS = ("control", "verified")
TARGET = {"rows": ("physical_rows", "count"), "awards": ("awards_2025", "count"),
          "active": ("active_year_end", "count"), "amendments": ("amendments_2025", "sum"),
          "value": ("active_year_end", "sum"), "payments": ("payments_2025", "count"),
          "paid": ("payments_2025", "sum")}
KEYS = (*annual.KEYS, "question", "representation")
REPS = {"raw": "Raw events", "view": "Existing views", "annual": "Annual table"}


@lru_cache
def oracle(ledger, kind, scope, operation):
    """Reconstruct contributions independently from the SQL-checked reference projections."""
    contracts = [r for r in views.tables(True, transfer=ledger in raw.TRANSFER)[ledger+"-contracts"].records if r["currency"] == "USD"]
    if scope == "physical_rows":
        pairs = [(r["row_id"], 1) for r in raw.rows(ledger)]
    elif scope == "active_year_end":
        pairs = [(r["contract_id"], r["amended_value"]) for r in contracts if r["status_at_year_end"] == "active"]
    elif scope == "awards_2025":
        pairs = [(r["contract_id"], r["original_award"]) for r in contracts if r["award_date"] >= "2025-01-01"]
    elif scope == "payments_2025":
        pairs = [(r["transaction_id"], r["amount"]) for r in views.tables(True, transfer=ledger in raw.TRANSFER)[ledger+"-payments"].records
                 if r["currency"] == "USD" and "2025-01-01" <= r["payment_date"] <= "2025-12-31"]
    elif scope == "amendments_2025" and kind == "contracts":
        pairs = [(r["contract_id"], r["net_amendments_2025"]) for r in contracts]
    else:
        require(scope == "amendments_2025")
        pairs = [(r["transaction_id"], r["signed_change"]) for r in views.annual_tables(transfer=ledger in raw.TRANSFER)[ledger+"-annual"].records
                 if r["currency"] == "USD"]
    require(len(dict(pairs)) == len(pairs))
    return dict(scope=scope, operation=operation, selected=sorted(dict(pairs)),
                result=len(pairs) if operation == "count" else sum(dict(pairs).values()))


def audit(item, trial, journey, row):
    """Recheck the operation against the assigned resource, recorded fetch and final grade."""
    site, ledger, key = item["site"], item["ledger"], item["question"]
    active = row["settings"].get("aggregates", False)
    prompt = row["view"]["questions"][journey["number"]-1]
    rid = prompt["fields"]["table_id"]
    case = f"{ledger}-round-{item['round']}"
    name = design.study.resource(case, item["representation"]+"-"+key)
    require(menu.TABLES[site][rid] == (name, prompt["fields"]["dataset_id"]))
    kind = name.partition("-")[2] or "raw"
    target = TARGET[key]
    require(oracle(ledger,kind,*target)["result"] == raw.EXPECTED[ledger][list(raw.QUESTIONS).index(key)])
    requests = {r["seq"]: r for r in row["requests"]}
    require(len(requests) == len(row["requests"]))
    calls = journey["calls"]
    require(sum(c["state"] != "stopped" for c in calls) <= trial["tool_calls"] <= len(calls))
    receipts = []
    for index, c in enumerate(calls, 1):
        require(c["trial"] == journey["trial"] and c["call"] == index)
        if c["tool"] != menu.NAME or c["state"] != "returned":
            require("calculation" not in c and not c.get("verified") and "answerAgrees" not in c)
            continue
        receipt = c["calculation"]
        scope, operation = receipt["scope"], receipt["operation"]
        require(active and c["verified"] is True and c["data"] is True and c["clipped"] is False
                and type(c["shown"]) is bool and type(receipt["result"]) is int
                and menu.allowed(kind,scope,operation) and receipt == oracle(ledger,kind,scope,operation))
        seq, = c["requests"]
        req = requests[seq]
        path = "/api/1/datastore/query/"+rid if site == "dkan" else "/api/3/action/datastore_search"
        require(req["sent"] is True and req["method"] == "GET" and req["purpose"] == "task-fetch"
                and req["status"] == 200 and req["outcome"] == "response" and req["truncated"] is False
                and req["url"].partition("?")[0] == ORIGINS[site]+path)
        agrees = c.get("answerAgrees")
        if c["shown"] and trial["outcome"] in ("correct","wrong"):
            require(type(agrees) is bool)
            same_value = receipt["result"] == oracle(ledger,kind,*target)["result"]
            if same_value or trial["outcome"] == "correct":
                require(agrees == (same_value and trial["outcome"] == "correct"))
        else:
            require("answerAgrees" not in c)
        receipts.append(dict(receipt, call=index, request=seq, shown=c["shown"], agrees=agrees,
                             intended=(scope,operation)==target, scope_matches=scope==target[0]))
    item.update(arm=ARMS[int(active)], calculations=receipts,
                requested=sum(c["tool"] == menu.NAME for c in calls),
                first_choice=bool(calls and calls[0]["tool"] == menu.NAME))
    if not active:
        # An unadvertised name can be generated and refused without executing it.
        require(not receipts and all(c["state"] in ("refused", "stopped") and not c["requests"]
                                     and not c.get("shown") and not c.get("data")
                                     for c in calls if c["tool"] == menu.NAME))


def match(rows):
    matrices = {}
    for arm in ARMS:
        selected = [r for r in rows if r["arm"] == arm]
        annual.match(selected)  # exact assignments, order-independent, with 24 distinct worker IDs
        matrices[arm] = {tuple(r[k] for k in KEYS):r for r in selected}
    require(len(rows) == 672 and len({r["run"] for r in rows}) == 48)
    require(matrices["control"].keys() == matrices["verified"].keys())
    pairs, controls = [], []
    for cell in sorted(matrices["control"]):
        a,b = [matrices[arm][cell] for arm in ARMS]
        graded = all(r["outcome"] in reports.COMPLETED for r in (a,b))
        calls = [r for r in b["calculations"] if r["shown"]]
        intended = any(r["intended"] for r in calls)
        group = controls if a["question"] == "rows" else pairs
        group.append(dict(zip(KEYS,cell),control=a,verified=b,graded=graded,delivered=bool(calls),target=intended,
                          agreement=any(r["intended"] and r["agrees"] for r in calls)))
    return pairs, controls


def counts(group):
    graded = [p for p in group if p["graded"]]
    outcomes = Counter((p["control"]["outcome"]=="correct",p["verified"]["outcome"]=="correct") for p in graded)
    return (sum(p["control"]["outcome"]=="correct" for p in graded),
            sum(p["verified"]["outcome"]=="correct" for p in graded),
            len(graded),outcomes[False,True],outcomes[True,False])


def stability(group):
    cells = defaultdict(list)
    for p in group:
        cells[tuple(p[k] for k in KEYS if k!="round")].append(p)
    changes = Counter()
    for g in cells.values():
        require(sorted(x["round"] for x in g)==[1,2,3])
        a,b,n,_,_ = counts(g)
        changes["incomplete" if n<3 else "improved" if b>a else "declined" if a>b else "tied"] += 1
    return changes


def summary(group,label):
    a,b,n,g,l = counts(group)
    return label, f"{a}/{n}", f"{b}/{n}", g, l, sum(p["target"] for p in group)


def usage(group):
    return [sum(p["verified"][k]>0 for p in group) for k in ("first_choice","requested")] + [
        sum(bool(p["verified"]["calculations"]) for p in group),
        *(sum(p[k] for p in group) for k in ("delivered","target","agreement"))]



def misses(group):
    """Disjoint outcomes. No inference about the model's reasoning from matching numbers."""
    failures = Counter()
    for pair in group:
        trial = pair["verified"]
        if trial["outcome"] not in ("wrong", "no-answer"):
            continue
        sent = [c for c in trial["calculations"] if c["shown"]]
        if not sent:
            label = "No verified result delivered" if trial["requested"] else "No calculation requested"
        elif any(c["intended"] for c in sent):
            label = "Intended result delivered, final answer missed"
        elif any(c["agrees"] for c in sent):
            label = "Answer matched a different operation or scope"
        else:
            label = "Only other results delivered, no matching answer"
        failures[label] += 1
    return failures


def choices(group):
    # At most one per trial for the same non-target choice, even on a retry.
    totals = Counter()
    for pair in group:
        t = pair["verified"]
        if t["outcome"] != "wrong":
            continue
        totals.update({(pair["question"],c["scope"],c["operation"]) for c in t["calculations"]
                       if c["shown"] and not c["intended"] and c["agrees"]})
    return [(reports.LABELS[q],scope.replace("_"," "),op,n)
            for (q,scope,op),n in sorted(totals.items(),key=lambda v:(-v[1],v[0]))]


def index(rows):
    pairs, controls = match(rows)
    sub = reports.select
    a,b,n,g,l = counts(pairs)
    stability_counts = stability(pairs)
    segments = [summary(sub(pairs,round=r),f"Round {r}") for r in annual.ROUNDS]
    segments += [summary(sub(pairs,model=m,site=s),label+" · "+s.upper())
                 for m,label in reports.MODELS.items() for s in ORIGINS]
    segments += [summary(sub(pairs,ledger=k),k.title()) for k in raw.CASES]
    segments += [summary(sub(pairs,representation=k),label) for k,label in REPS.items()]
    tasks = [summary(sub(pairs,question=k),reports.LABELS[k]) for k in annual.TASKS]
    amendments = sub(pairs,question="amendments")
    by_view = [summary(sub(amendments,representation=k),label) for k,label in REPS.items()]
    by_view += [summary(sub(amendments,representation="annual",site=s,model=m),label+" · "+s.upper()+" · annual")
                for m,label in reports.MODELS.items() for s in ORIGINS]
    headers = ["Matched trials","Fetch","With tool","Gained","Lost","Target sent"]
    funnel = usage(pairs)
    descriptions = ["Called the operation first","Requested it at least once","Verified a calculation",
                    "Received a verified result","Received the requested scope and operation",
                    "Submitted the matching number for that operation"]
    measures = "".join(f"<div class=m><span>{label}</span><b>{value}/{len(pairs)}</b>"
                       f"<meter min=0 max={len(pairs)} value={value}></meter></div>"
                       for label,value in zip(descriptions,funnel))
    def rate(hits):
        return f"{100*hits/n:.1f}%" if n else "—"
    exposure = []
    for label,group in [("Intended operation",sub(pairs,target=True)),
                        ("Other result only",sub(pairs,target=False,delivered=True)),
                        ("No verified result sent",sub(pairs,delivered=False))]:
        exposure.append(summary(group,label))
    attempts = []
    for arm,label in zip(ARMS,["Fetch","With tool"]):
        subset = [p[arm] for p in pairs]
        outcomes = Counter(r["outcome"] for r in subset)
        attempts.append((label,reports.score(subset),outcomes["wrong"],outcomes["no-answer"],outcomes["other"],
                         sum(r["calls"] for r in subset),f"{sum(r['tokens'] for r in subset):,}"))
    links = "".join(f'<a href="{arm}-{s}-{case}.html">{s.upper()} · {ledger.title()} · Round {r} · {label}</a>'
                    for case,(ledger,r) in annual.RUNS.items() for s in ORIGINS
                    for arm,label in zip(ARMS,["Fetch","With tool"]))
    target = sub(pairs,representation="annual",question="amendments",model="oss",ledger="maple")
    history = [(p["site"].upper()+" · "+str(p["round"]), p["control"]["outcome"], p["verified"]["outcome"],
                "Yes" if p["target"] else "No") for p in target]
    values = sub(pairs, question="value")
    value_rows = [summary(sub(values,representation=rep,model=m),label+" · "+name)
                  for rep,name in (("raw","Raw events"),("view","Contract snapshot"))
                  for m,label in reports.MODELS.items()]
    return f"""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1">
<title>Verified procurement calculations · PortalScope</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;color:#183737;background:#f6f6f1;font:16px/1.5 system-ui}}
main{{max-width:1020px;margin:auto;padding:32px 4%}}header{{color:#245553;font-size:.95rem}}
h1{{font-size:clamp(33px,5vw,56px);line-height:1.04;letter-spacing:-.045em;max-width:790px;margin:32px 0 15px}}
h2{{margin:34px 0 12px;line-height:1.2;letter-spacing:-.02em}}p{{max-width:79ch;margin:10px 0 15px}}
section,nav{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:24px 0}}
section div{{padding:18px 20px;border-radius:10px;background:#193f43;color:white}}
section div+div{{background:#006450}}section div:last-child{{background:#dcebe3;color:#164138}}
strong{{display:block;font-size:2.4rem;letter-spacing:-.03em;line-height:1.25}}small{{font-size:.91rem}}
aside{{background:#faebce;padding:16px 20px;border-left:4px solid #a46524}}
table{{width:100%;background:white;margin:14px 0;font-variant-numeric:tabular-nums;border-collapse:collapse}}
th,td{{padding:10px 12px;border-bottom:1px solid #dce5df;text-align:right}}th:first-child{{text-align:left}}
thead{{background:#dce9e3}}.m{{background:white;margin-top:3px;padding:10px 12px;display:grid;
grid-template-columns:1fr auto;gap:3px 12px}}meter{{grid-column:1/-1;width:100%;height:16px}}
a{{background:white;padding:12px;border-radius:8px;color:#095c4d}}a:focus-visible{{outline:4px solid #aa5400}}
@media(max-width:740px){{main{{padding:18px 3%}}th,td{{font-size:12px;padding:7px 3px;overflow-wrap:anywhere}}
section,nav{{grid-template-columns:1fr}}section div{{padding:12px 16px}}strong{{font-size:1.7rem}}}}
@media print{{body,section div,section div+div{{background:white;color:black}}tr,section,.m{{break-inside:avoid}}
h2{{break-after:avoid}}nav{{display:none}}}}
</style><main><header><b>PortalScope</b> &nbsp; / &nbsp; AI Agent Observatory &nbsp; / &nbsp; Procurement</header>
<h1>Do verified counts and sums improve accuracy?</h1>
<p>DKAN and CKAN · Gemma 4 E2B and GPT-OSS 20B · 672 fresh attempts</p>
<p>Both groups could fetch portal rows. One group could also ask PortalScope to count or add
verified records. Models chose whether to use the tool and which calculation to request.</p>
<section><div>Fetch only<strong>{rate(a)}</strong><small>{a} of {n} correct</small></div>
<div>With tool available<strong>{rate(b)}</strong><small>{b} of {n} correct</small></div>
<div>Net correct answers<strong>{b-a:+d}</strong><small>{g} gained · {l} lost</small></div></section>
<aside>Scores use {n} of 312 matched business calculations with grades on both sides.
A gain means a previous miss became correct. A loss means the reverse. Graded no-answers count as misses.
Physical row controls are separate.</aside>
<h2>Which calculations changed?</h2>{table(headers,tasks)}
<p>Target sent counts all scheduled attempts where the model received the intended scope and operation,
including any that ended without a grade. The other columns use matched grades.
Amendments use three tables. Each other question uses two.</p>
<h2>Did the effect repeat?</h2>{table(headers,segments)}
<p>The same 312 pairs are shown by round, model and portal, ledger, and table type.
Of 104 combinations repeated three times, {stability_counts['improved']} improved,
{stability_counts['tied']} tied, {stability_counts['declined']} declined and
{stability_counts['incomplete']} had incomplete grades. Repeats use the same synthetic data.</p>
<h2>Annual amendments</h2>{table(headers,by_view)}
<p>Raw events require date and transaction filtering. Contract snapshots use the net annual change
per USD contract. The annual table has one row per signed change, including changes before cancellation.</p>
<h2>Case study · GPT-OSS on Maple</h2>
<p>The dedicated table holds five changes. In the preceding experiment, GPT-OSS received all five
and missed the total three times. Here are the new trials on that table on both sites.</p>
{table(["Site · round","Fetch","With tool","Target sent"],history)}
<h2>Year-end value by table and model</h2>
<p>Raw events require reconstructing the value of active contracts from awards, amendments
and cancellations. The snapshot already gives an amended value and status for each contract.
Both menus offer a choice between awards made during 2025 and contracts active at year-end.</p>
{table(headers,value_rows)}
<h2>From tool choice to final answer</h2>{measures}
<p>Each step counts attempts once. A result counts as sent only when the next model request carried it
in full. A match checks the numeric answer against a delivered calculation. It cannot prove reliance.</p>
{table(headers,exposure)}
<p>The model chooses its own tools, so groups based on use are descriptive. The main comparison
includes every matched attempt regardless of tool choice.</p>
<h2>Where did answers still go wrong?</h2>
<p>These counts cover all graded misses with the tool available. Each miss appears once, including
declines. A verified calculation proves that the selected operation ran correctly on the table.
It can still answer a different question.</p>
{table(["Observed outcome","Misses"],list(misses(pairs).items())) if misses(pairs) else "<p>No graded misses.</p>"}
{table(["Requested in question","Model’s scope","Operation","Wrong answers matching result"],choices(pairs)) if choices(pairs) else ""}
<p>Matching choices count each distinct calculation once per wrong answer.
One answer can match several calculations.</p>
<h2>All scheduled business attempts</h2>
{table(["Access","Correct","Wrong","No answer","Ungraded","Calls","Tokens"],attempts)}
<p>Tool calls include fetch. Tokens cover model inputs and outputs, with
{sum(r["estimated"] for r in rows if r["question"]!="rows")} attempts using estimates.
Ungraded attempts include {sum(r["output_limit"] for r in rows if r["question"]!="rows")} reply limits
and {sum(r["model_timeout"] for r in rows if r["question"]!="rows")} model timeouts.</p>
{table(headers,[summary(controls,"Physical row count")])}
<h2>How to read these results</h2>
<p>Both arms use the same assigned tables, API guidance, question order, private numeric grading
and limits. The first arm alternates across batches. Calculations run in PortalScope after a fresh
check of the full portal table. The menu encodes year, USD, cancellation and identity rules.
This tests the menu and execution together. It does not test native SQL, independent dataset
discovery, or generalization to new ledgers.</p>
<h2>Workspace reports</h2><p>Each report compares the two models within one arm.
The companion trials.json contains the paired trial records and synthetic calculation receipts.</p>
<nav>{links}</nav></main></html>"""


def collect():
    rows, documents = [], {}
    for root,arm in zip(design.ROOTS, ARMS, strict=True):
        for site, case in product(ORIGINS,annual.RUNS):
            batch, html = reports.collect(site, case, root=root, inspect_trial=audit)
            require(all(row["arm"] == arm for row in batch))
            rows.extend(batch)
            documents[f"{arm}-{site}-{case}.html"] = html
    documents["index.html"] = index(rows)
    documents["trials.json"] = json.dumps(rows, indent=2)
    return documents


if __name__ == "__main__":
    os.umask(0o077)
    print(reports.publish(collect(),verified=True))

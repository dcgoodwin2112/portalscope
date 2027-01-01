"""Offline, question-level comparisons across two representations of the same ledger."""
from collections import Counter
from itertools import product
import json
import os

from opendata_agent_check.aggregates import ORIGINS, require
from tools import procurement_results as reports
from tools.procurement import CASES, QUESTIONS
from tools.procurement_study import MODELS

METHODS = ("guided", "direct")
BUSINESS = tuple(k for k in QUESTIONS if k != "rows")
GROUP = ("site", "ledger", "model", "method", "question")


def match(rows):
    """Pair the frozen meanings, never question IDs (those change with table identity)."""
    expected = set(product(ORIGINS, CASES, MODELS, METHODS, BUSINESS))
    by_arm = {"raw": {}, "view": {}}
    controls = {}
    for trial in rows:
        key = tuple(trial[k] for k in GROUP)
        arm = trial["representation"]
        require(arm in by_arm)
        if trial["question"] == "rows":
            require(arm == "raw" and key not in controls)
            controls[key] = trial
        else:
            require(key not in by_arm[arm])
            by_arm[arm][key] = trial
    require(set(controls) == set(product(ORIGINS, CASES, MODELS, METHODS, ("rows",))))
    require(set(by_arm["raw"]) == set(by_arm["view"]) == expected)
    pairs = []
    for key in sorted(expected):
        before, after = (by_arm[arm][key] for arm in ("raw", "view"))
        a, b = before["outcome"] == "correct", after["outcome"] == "correct"
        change = ("both" if b else "lost") if a else ("gained" if b else "neither")
        if before["outcome"] not in reports.COMPLETED or after["outcome"] not in reports.COMPLETED:
            change = "ungraded"
        pairs.append(dict(zip(GROUP, key), raw=before, view=after, change=change))
    return pairs, list(controls.values())


def counts(pairs):
    outcomes = Counter(p["change"] for p in pairs)
    return dict(raw=outcomes["both"]+outcomes["lost"], view=outcomes["both"]+outcomes["gained"],
                gained=outcomes["gained"], lost=outcomes["lost"], size=len(pairs)-outcomes["ungraded"])


def summary(pairs):
    n = counts(pairs)
    return (f'{n["raw"]}/{n["size"]}', f'{n["view"]}/{n["size"]}', n["gained"], n["lost"])


def table(headings, rows):
    head = "".join(f"<th scope=col>{h}</th>" for h in headings)
    body = "".join(f"<tr><th scope=row>{k}</th>"+ "".join(f"<td>{v}</td>" for v in values)+"</tr>"
                   for k, *values in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def performance(group, label):
    raw, view, gained, lost = summary(group)
    n = counts(group)["size"]
    delta = f"{100*(gained-lost)/n:+.1f} percentage points" if n else "No graded pairs"
    attempted = [reports.score([p[arm] for p in group]) for arm in ("raw", "view")]
    return f"""<section><h3>{label}</h3><div class=score>{raw} <span>→</span> {view}</div>
    <b>{delta}</b><p>{gained} gained · {lost} lost</p><p>Correct per attempt<br>{attempted[0]} → {attempted[1]}</p></section>"""


def usage(pairs):
    for method, arm in product(METHODS, ("raw", "view")):
        rows = [p[arm] for p in pairs if p["method"] == method]
        outcomes = Counter(r["outcome"] for r in rows)
        seen = sum(r["delivery"] != "unconfirmed" for r in rows)
        full = sum(r["delivery"] == "all" for r in rows)
        tokens = sum(r["tokens"] for r in rows)
        label = method.title()+" · "+arm
        yield (label, seen, full, outcomes["wrong"], outcomes["no-answer"], outcomes["other"], f"{tokens:,}")


def switch_table(pairs):
    # Use known study labels only. A full page does not prove how a calculation was made.
    changed = [(f'{p["ledger"].title()} · {p["site"].upper()}<br>{reports.MODELS[p["model"]]}',
                reports.LABELS[p["question"]], "Gain" if p["change"] == "gained" else "Loss",
                "Yes" if p["raw"]["delivery"] == p["view"]["delivery"] == "all" else "No")
               for p in pairs if p["change"] in ("gained", "lost")]
    if not changed:
        return "<p>No guided pair switched between correct and unsuccessful.</p>"
    return table(["Ledger and model", "Question", "Result", "Both full"], changed)


def index(pairs, controls):
    subset = reports.select
    guided, direct = (subset(pairs, method=method) for method in METHODS)
    value = subset(guided, question="value")
    full = [p for p in guided if p["raw"]["delivery"] == p["view"]["delivery"] == "all"]
    raw_score, view_score, _, _ = summary(value)
    raw_total, view_total, _, _ = summary(full)
    headers = ["Guided question", "Raw", "View", "Gained", "Lost"]
    items = [(reports.LABELS[k], *summary(subset(guided, question=k))) for k in BUSINESS]
    breakdown = [(s.upper()+"<br>"+label, *summary(subset(guided, site=s, model=m)))
                 for s in ORIGINS for m, label in reports.MODELS.items()]
    ledgers = [(k.title(), *summary(subset(guided, ledger=k))) for k in CASES]
    details = [(reports.LABELS[k], *summary(subset(direct, question=k))) for k in BUSINESS]
    links = "".join(f'<a href="{s}-{c}{suffix}.html">{s.upper()} · {c.title()} · {label}</a>'
                    for s, c in product(ORIGINS, CASES) for suffix, label in (("", "Raw"), ("-views", "Views")))
    control_rows = []
    for method in METHODS:
        scheduled = subset(controls, method=method)
        graded = [r for r in scheduled if r["outcome"] in reports.COMPLETED]
        control_rows.append((method.title(), len(scheduled), reports.score(graded), len(scheduled)-len(graded)))
    cuts = sum(p[arm]["output_limit"] for p in pairs for arm in ("raw", "view"))
    timeouts = sum(p[arm]["model_timeout"] for p in pairs for arm in ("raw", "view"))
    missing = len(subset(pairs, change="ungraded"))
    estimates = sum(p[arm]["estimated"] for p in pairs for arm in ("raw", "view"))
    return f"""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Procurement views · PortalScope</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f5ef;color:#103938;font:16px/1.5 system-ui}}
main{{max-width:960px;margin:auto;padding:36px 5% 54px}}header{{border-bottom:1px solid #abc4bd;padding-bottom:14px}}
h1{{font-size:clamp(33px,5vw,56px);margin:26px 0 16px;letter-spacing:-.045em;line-height:1.04}}
h2{{font-size:1.45rem;margin:32px 0 12px;line-height:1.18}}h3{{margin:0;font-size:1rem}}
p{{max-width:75ch;margin:10px 0}}article,nav{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:22px 0}}
section{{background:#103b40;color:white;padding:22px;border-radius:12px}}section+section{{background:#345056}}
section p{{margin-bottom:0}}.score{{font-size:clamp(25px,4vw,42px);font-weight:750;letter-spacing:-.04em}}
span{{color:#79e1b3}}aside{{background:#f8e9c5;border-left:4px solid #a4601b;padding:14px 18px}}
table{{width:100%;background:white;border-collapse:collapse;font-variant-numeric:tabular-nums}}
th,td{{padding:9px 12px;text-align:right;border-bottom:1px solid #dae2e0}}th:first-child{{text-align:left}}
thead{{background:#dce9e3}}tbody td:nth-child(3){{font-weight:700;color:#006550}}
nav a{{padding:13px 16px;background:white;border-radius:8px;color:#00584e;font-weight:600}}
a:focus-visible{{outline:4px solid #9a5307}}footer{{margin-top:22px;color:#435f5b}}
@media(max-width:680px){{main{{padding:18px 3.5%}}th,td{{padding:7px 4px;font-size:13px}}
section{{padding:14px}}article,nav{{grid-template-columns:1fr;gap:8px}}
.usage th,.usage td{{font-size:12px;padding:6px 2px;overflow-wrap:anywhere}}}}
@media print{{body{{background:white}}section,section+section{{background:white;color:black;border:1px solid}}
tr,aside,article{{break-inside:avoid}}h2{{break-after:avoid}}}}
</style><main><header><b>PortalScope</b> &nbsp; / &nbsp; AI Agent Observatory</header>
<h1>Do simpler tables improve procurement answers?</h1>
<p>DKAN and CKAN · Gemma 4 E2B and GPT-OSS 20B · 208 trials</p>
<p>Each method has 48 scheduled raw and view pairs. Scores count pairs with a graded outcome on both sides.
Across both methods, {missing} of 96 pairs lacked a grade on at least one side.
The views expose individual contracts and payments. Models still have to choose the right records and calculate totals.</p>
<article>{performance(guided, "With API guidance · Raw → View")}{performance(direct, "Direct access · Raw → View")}</article>
<aside><b>Year-end contract value</b><br>Guided accuracy went from {raw_score} to {view_score}.
The contract view carries the original award, signed changes, amended value and cancellation status.
The model must exclude cancelled contracts and other currencies before summing.</aside>
<h2>Which calculations changed?</h2>
{table(headers, items)}
<p>A gain is a newly correct answer. A loss is a previously correct answer that became wrong or unanswered.
Each pair keeps the same ledger, portal, model, method, question wording and numeric key.</p>
<h2>Did the pattern hold on both sites?</h2>
{table(["Guided trials", *headers[1:]],breakdown+ledgers)}
<p>Each ledger combines both sites and models. Cedar has 19 raw rows.
Maple has 26, including a copied payment. The payment view keeps equal amounts with distinct transaction IDs.</p>
<h2>Access and delivery</h2>
<div class=usage>{table(["Trials","Any","All","Wrong","No answer","Other","Tokens"],usage(pairs))}</div>
<p>Each row covers all 48 scheduled attempts. Other counts ungraded attempts.
Reply token limits affected {cuts} attempts. Model timeouts affected {timeouts}. Any means some target rows reached the model.
All means every row in that table appeared in one unclipped page. Filtered responses can still suffice.
No answer includes declines and unusable replies. Token totals include estimates for {estimates} attempts.</p>
<p>Among the {counts(full)["size"]} graded guided pairs with all rows visible on both sides, accuracy was {raw_total} on raw
events and {view_total} on views. This subset depends on retrieval behavior.</p>
<h2>Which guided answers changed?</h2>
{switch_table(guided)}
<p>Both full means all rows were visible on both sides of the pair. A loss here can happen
even with the entire view available. A numeric grade alone cannot identify the mistaken step.</p>
<h2>Without API instructions</h2>
{table(["Direct question",*headers[1:]],details)}
<p>Direct trials provide no adapter instructions. Guided trials add the same PortalScope API syntax
for both representations. Both approaches use the target resource for each question.
The task assigns a table. Independent catalog selection is outside this comparison.</p>
<h2>Controls and limits</h2>
{table(["Row control", "Scheduled", "Right / graded", "Ungraded"],control_rows)}
<p>Physical counts on raw ledgers are excluded from every paired score. Each condition ran once on each synthetic ledger.
The views change field names, table size and structure together. The results cannot isolate their separate effects.</p>
<h2>Saved workspace reports</h2>
<p>Each report compares the two models within one representation. Raw reports include the row control.</p>
<nav>{links}</nav><footer>Calendar year 2025 · USD · Supplied numeric keys checked against both ledgers.
The companion trials.json contains the individual outcomes and delivery measurements.</footer></main></html>"""


def main():
    os.umask(0o077)
    rows, documents = [], {}
    for site, ledger, suffix in product(ORIGINS, CASES, ("", "-views")):
        case = ledger+suffix
        batch, documents[f"{site}-{case}.html"] = reports.collect(site, case, paired=True)
        rows.extend(batch)
    documents["index.html"] = index(*match(rows))
    documents["trials.json"] = json.dumps(rows, indent=2)
    directory = reports.publish(documents, paired=True)
    print(directory, len(rows), "verified trials")


if __name__ == "__main__":
    main()

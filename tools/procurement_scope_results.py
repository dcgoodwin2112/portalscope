"""Offline four-way procurement comparison. Reads approved workspaces, never calls a model."""
import argparse
from itertools import product
import json
import os

from opendata_agent_check.aggregates import ORIGINS, require
from tools import procurement_results as reports, procurement_annual_results as annual
from tools import verified_procurement_results as verified
from tools.run_procurement_scopes import ARMS, ROOTS, study
from tools.procurement_view_results import table

STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f4f4ee;color:#102f37;font:16px/1.55 system-ui}
main{width:min(1120px,92%);margin:auto;padding:44px 0}header{color:#b3f1d8;letter-spacing:.16em;font:bold 13px monospace}
article{background:#10333c;color:white;padding:34px;border-radius:18px}h1{font-size:clamp(2rem,5vw,3.5rem);line-height:1.08;max-width:23ch}
h2{margin:44px 0 6px;line-height:1.15}p{max-width:82ch}aside,nav{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
section{background:#20505a;border-radius:10px;padding:16px;font-size:14px}section:last-child{background:#b3f1d8;color:#10333c}
strong{display:block;font-size:clamp(1.7rem,4vw,2.6rem)}div{overflow-x:auto;border-radius:10px;margin:16px 0;background:white}
table{width:100%;font-size:14px;white-space:nowrap;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{padding:11px;text-align:right;border-bottom:1px solid #d8e4df}th:first-child{text-align:left}thead{background:#d9eae4}
a{color:#095b60;font-size:14px}nav{grid-template-columns:repeat(3,1fr)}small{display:block;margin-top:20px}
@media(max-width:740px){article{padding:16px}aside{grid-template-columns:1fr 1fr}nav{grid-template-columns:1fr}section{padding:10px}}
@media print{main{width:100%;padding:0}div{overflow:visible}td,th{font-size:9px;padding:4px}tr,article{break-inside:avoid}h2{break-after:avoid}}
"""

TITLES = {"fetch": "Fetch", "guide": "Rules only", "original": "Original tool", "clear": "Clarified tool"}
CONTRASTS = (("original", "clear"), ("fetch", "guide"), ("guide", "clear"), ("fetch", "clear"))


def match(rows, *, transfer=False):
    """Match the full design before excluding ungraded attempts."""
    matrices = {}
    for arm in ARMS:
        trials = [r for r in rows if r["arm"] == arm]
        annual.match(trials, cases=study.TRANSFER if transfer else reports.CASES)
        matrices[arm] = {tuple(r[k] for k in verified.KEYS): r for r in trials}
        require(matrices[arm].keys() == matrices["fetch"].keys())
    require(len(rows) == 1344 and len({r["run"] for r in rows}) == 96)
    business, controls = [], []
    for cell in sorted(matrices["fetch"]):
        item = dict(zip(verified.KEYS, cell, strict=True))
        item.update({arm: matrices[arm][cell] for arm in ARMS})
        group = controls if item["question"] == "rows" else business
        group.append(item)
    return business, controls


def graded(group, arms=ARMS):
    return [r for r in group if all(r[k]["outcome"] in reports.COMPLETED for k in arms)]


def right(r, arm):
    return r[arm]["outcome"] == "correct"


def score(group, arm):
    return sum(right(r, arm) for r in group)


def changes(group, a, b):
    return (sum(not right(r, a) and right(r, b) for r in group),
            sum(right(r, a) and not right(r, b) for r in group))


def accuracy(label, group):
    return (label, *(f"{score(group, k)}/{len(group)}" for k in ARMS))


def comparison(group, a, b):
    gain, loss = changes(group, a, b)
    diff = f"{100*(gain-loss)/len(group):+.1f} pp" if group else "—"
    return (TITLES[a]+" → "+TITLES[b], len(group), score(group, a), score(group, b), gain, loss, diff)


def usage(group, arm):
    calls = [[c for c in r[arm]["calculations"] if c["shown"]] for r in group]
    return (len(group), sum(r[arm]["requested"] > 0 for r in group),
            sum(bool(r[arm]["calculations"]) for r in group), sum(bool(cs) for cs in calls),
            sum(any(c["intended"] for c in cs) for cs in calls),
            sum(any(not c["intended"] for c in cs) for cs in calls),
            sum(r[arm]["outcome"] == "wrong" and any(c["agrees"] and not c["intended"] for c in cs)
                for r, cs in zip(group, calls, strict=True)))


def scope_choices(group, arm):
    """One observation per year-end attempt. Refused arguments are deliberately unavailable."""
    paths = [r[arm]["calculations"] for r in group if r["question"] in ("active", "value")]
    verified_paths = [path for path in paths if path]
    return (len(paths), len(verified_paths),
            sum(path[0]["scope_matches"] for path in verified_paths),
            sum(path[0]["scope"] == "awards_2025" for path in verified_paths),
            sum(any(not c["scope_matches"] for c in path) for path in paths),
            sum(not path[0]["scope_matches"] and any(c["intended"] and c["shown"] for c in path[1:])
                for path in verified_paths))


def award_confusion(group, arm):
    """An observable match, without assuming the model used the last tool result."""
    return sum(r["question"] in ("active", "value") and r[arm]["outcome"] == "wrong"
               and any(c["shown"] and c["scope"] == "awards_2025" and c["agrees"]
                       for c in r[arm]["calculations"]) for r in group)


def transfer_summary(common, business):
    """Compare the published benchmark descriptively and use strict complete triplets for stability."""
    # Published matched totals from phases/procurement-scopes.md, in ARMS order.
    reference = dict(fetch=235, guide=219, original=296, clear=305)
    old = [(TITLES[k], f"{reference[k]}/307", f"{100*reference[k]/307:.1f}%",
            f"{score(common,k)}/{len(common)}", f"{100*score(common,k)/len(common):.1f}%" if common else "—")
           for k in ARMS]
    groups = {}
    for row in common:
        cell = tuple(row[k] for k in verified.KEYS if k != "round")
        groups.setdefault(cell, []).append(row)
    triples = [group for group in groups.values() if len(group) == 3]
    stability, coverage, incomplete = [], [], []
    for k in ARMS:
        missing = [r[k] for r in business if r[k]["outcome"] == "other"]
        provider = sum(r["incomplete"] == "provider-error" for r in missing)
        limit = sum(r["incomplete"] == "limit" for r in missing)
        incomplete.append((TITLES[k], len(missing), provider, sum(r["model_timeout"] for r in missing),
                           limit, sum(r["output_limit"] for r in missing), len(missing)-provider-limit))
        totals = [score(group, k) for group in triples]
        stability.append((TITLES[k], len(triples), totals.count(3), totals.count(2), totals.count(1), totals.count(0)))
        coverage.append((TITLES[k], score(common,k),
                         sum(r[k]["outcome"] == "wrong" for r in common),
                         sum(r[k]["outcome"] == "no-answer" for r in common),
                         sum(r[k]["declined"] for r in common),
                         sum(r[k]["calls"] for r in common),
                         f'{sum(r[k]["tokens"] for r in common):,}'))
    return f"""<h2>Did the gain transfer?</h2>
<p>The earlier study used Cedar and Maple. Birch and Willow have different award histories,
cancellations, duplicate records and signed changes. They retain the same questions and operation
descriptions. Compare conditions within each study. The two studies have different data and coverage.</p>
<div>{table(("Condition","Earlier correct","Earlier rate","New correct","New rate"),old)}</div>
<h2>Repeatability</h2><p>Each row groups the same question, model, site, ledger and table across three rounds.
Only groups graded in all four conditions on all three rounds count. {len(business)//3-len(triples)} of
{len(business)//3} groups were incomplete.</p>
<div>{table(("Condition","Groups","3 correct","2 correct","1 correct","0 correct"),stability)}</div>
<h2>Answers and usage</h2>
<div>{table(("Matched trials","Correct","Wrong","No answer","Of those, declined","Tool calls","Total tokens"),coverage)}</div>
<p>Tool calls include fetch and calculation attempts. Token totals include input, output and any estimated usage.
Results include repeated attempts on only two new synthetic ledgers.</p>
<h2>Which attempts were incomplete?</h2>
<div>{table(("Business trials","Incomplete","Provider errors","Of those, timeouts","Limits","Of those, output","Other"),incomplete)}</div>
<p>The four-way scores omit any attempt with an incomplete condition. A decline remains a graded miss.
Concurrent jobs were balanced by model overall. Within one model and ledger, condition order can differ
systematically. Use caution interpreting those subgroups.</p>"""


def index(rows, *, transfer=False):
    cases = study.TRANSFER if transfer else reports.CASES
    runs = study.rounds.TRANSFER_RUNS if transfer else annual.RUNS
    business, controls = match(rows, transfer=transfer)
    common = graded(business)
    select = reports.select
    headings = ("Business trials", *TITLES.values())
    breakdown = [accuracy("All matched", common)]
    for model, site in product(reports.MODELS, ORIGINS):
        breakdown.append(accuracy(reports.MODELS[model]+" · "+site.upper(), select(common, model=model, site=site)))
    breakdown += [accuracy(f"Round {n}", select(common, round=n)) for n in (1, 2, 3)]
    breakdown += [accuracy(k.title(), select(common, ledger=k)) for k in cases]
    tasks = [accuracy(reports.LABELS[q], select(common, question=q)) for q in annual.TASKS]
    contrasts = ("Change", "Matched", "Before", "After", "Gains", "Losses", "Net")
    choices, scope_rows, usage_rows, statuses = [], [], [], []
    for model, key, rep in product(reports.MODELS, ("active", "value"), ("raw", "view")):
        group = select(common, model=model, question=key, representation=rep)
        choices.append((reports.MODELS[model]+" · "+("Count" if key=="active" else "Value")+" · "+
                        ("events" if rep=="raw" else "snapshot"), len(group),
                        *(score(group, a) for a in ARMS), *(award_confusion(group, a) for a in ("original", "clear"))))
    for arm in ("original", "clear"):
        for model in reports.MODELS:
            scope_rows.append((TITLES[arm]+" · "+reports.MODELS[model], *scope_choices(select(common, model=model), arm)))
            usage_rows.append((TITLES[arm]+" · "+reports.MODELS[model], *usage(select(common, model=model), arm)))
    for arm in ARMS:
        statuses.append((TITLES[arm], len(business),
                         *(sum(r[arm]["outcome"] == k for r in business)
                           for k in ("correct", "wrong", "no-answer", "other")),
                         score(controls, arm), len(controls)-len(graded(controls, (arm,)))))
    links = "".join(f'<a href="{arm}-{site}-{case}.html">{TITLES[arm]} · {site.upper()} · '
                    f'{ledger.title()} {n}</a>' for arm, site in product(ARMS, ORIGINS)
                    for case, (ledger, n) in runs.items())
    cards = ""
    for a in ARMS:
        correct = score(common, a)
        rate = f"{100*correct/len(common):.1f}%" if common else "—"
        cards += f"<section>{TITLES[a]}<strong>{rate}</strong>{correct} of {len(common)} correct</section>"
    heading = "Do the gains hold on new ledgers?" if transfer else "Do clearer rules help agents choose the right calculation?"
    pairing = ("Pairings balanced within each model." if transfer else "Pairings differed within each model.")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Procurement scope study · PortalScope</title>
<style>{STYLE}</style><main><article><header>PORTALSCOPE / PROCUREMENT · {"05" if transfer else "04"}</header>
<h1>{heading}</h1>
<p>Two models, two portals, two synthetic ledgers and three rounds. Each score covers the same {len(common)}
of {len(business)} business questions and repetitions graded in all four conditions.</p><aside>{cards}</aside></article>
{transfer_summary(common, business) if transfer else ""}<h2>What changed</h2>
<p>All trials offered fetch and the same API instructions. The questions already supplied business rules.
Rules only added a table-specific glossary to fetch.
The original tool offered optional verified counts and signed sums. The clarified tool used the same calculator
and put the identical glossary in its operation description. No condition supplied the grading key.</p>
<div>{table(contrasts,[comparison(common,*pair) for pair in CONTRASTS])}</div>
<p>Gains and losses count changes in correctness on matched attempts. Net is the percentage point difference.
A missing or unusable answer counts as a miss when graded. Incomplete attempts appear below.</p>
<h2>Which results held up?</h2><div>{table(headings,breakdown)}</div><div>{table(headings,tasks)}</div>
<h2>New awards or active contracts?</h2>
<p>New awards start in 2025. Active contracts include earlier awards still in force on December 31.
The last two columns count wrong answers matching a delivered new-award calculation on these year-end questions.
A matching number alone cannot establish why the model chose it.</p>
<div>{table(("Year-end task","Trials",*TITLES.values(),"Mix-ups · original","Mix-ups · clarified"),choices)}</div>
<h2>Which scope ran first?</h2>
<div>{table(("Year-end questions","Trials","Verified","Active first","Awards first","Any wrong scope","Recovered"),scope_rows)}</div>
<p>First means the first verified calculation. Refused arguments are unavailable. Any wrong scope includes
later calls. Recovered means the first scope was wrong and the intended calculation was subsequently
delivered, regardless of the final answer. A correct scope can still use the wrong operation.</p>
<h2>Operation selection</h2>
<div>{table(("Matched business trials","Trials","Requested","Verified","Delivered","Intended","Other","Wrong match"),usage_rows)}</div>
<p>Each column counts trials. A trial can receive both intended and other results. Wrong match counts incorrect
answers agreeing with a delivered alternative scope or operation. PortalScope verified the selected rows
and performed the arithmetic locally. The agent chose whether to use it.</p>
<h2>Coverage and sensitivity</h2>
<div>{table(("All scheduled","Business","Correct","Wrong","No answer","Incomplete","Row checks correct / 24","Row checks incomplete"),statuses)}</div>
<p>Below, each comparison uses all trials graded on that pair alone. Row checks are always separate.</p>
<div>{table(contrasts,[comparison(graded(business,pair),*pair) for pair in CONTRASTS])}</div>
<p>Fresh trials on local DKAN and CKAN used the same question wording, numeric keys and limits. Conditions rotated
in pairs balanced across the full study. {pairing} Each scope guide or calculator setup verified the assigned tables before use. Fetch alone skipped this setup.
The guide moved between tool descriptions when calculations were available. Results measure offering the capability,
including that placement change. Repetitions share ledgers, questions and model settings. These are descriptive
comparisons with no claim about unseen data.</p>
<h2>Workspace evidence</h2><p>Each report compares the two models within one condition, site, ledger and round.
Its matched denominator can differ from the four-way comparison. <a href="trials.json">Trial records</a></p>
<nav>{links}</nav></main></html>"""


def collect(*, transfer=False):
    rows, documents = [], {}
    roots = study.TRANSFER_ROOTS if transfer else ROOTS
    runs = study.rounds.TRANSFER_RUNS if transfer else annual.RUNS
    for arm, root in roots.items():
        for site, case in product(ORIGINS, runs):
            batch, html = reports.collect(site, case, root=root, inspect_trial=verified.audit)
            for item in batch:
                require(item["arm"] == ("verified" if arm in ("original", "clear") else "control"))
                item["arm"] = arm
            rows.extend(batch)
            documents[f"{arm}-{site}-{case}.html"] = html
    documents["index.html"] = index(rows, transfer=transfer)
    documents["trials.json"] = json.dumps(rows, indent=2)
    return documents


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--transfer", action="store_true", help="Audit only the Birch and Willow study")
    transfer = parser.parse_args().transfer
    print(reports.publish(collect(transfer=transfer), scopes=True, transfer=transfer))

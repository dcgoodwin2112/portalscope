"""Verify and export the procurement study from completed workspace runs. No inference."""
from collections import Counter
from datetime import date
import json
import os
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from opendata_agent_check.tasks.record import COMPLETED
from tools import run_procurement as study
from tools.procurement import CASES, EXPECTED
from opendata_agent_check.aggregates import ORIGINS, require

LABELS = dict(rows="All physical rows", awards="New awards", active="Active contracts",
              amendments="Net amendments", value="Active contract value",
              payments="Payment count", paid="Cash paid")
MODELS = {"gemma": "Gemma 4 E2B", "oss": "GPT-OSS 20B"}


def delivery(calls, size):
    measured = [c for c in calls if c["shown"] and (c.get("coverage") or {}).get("state") == "measured"
                and c["coverage"]["rows_kept"] > 0]
    for call in measured:
        a = call["coverage"]
        if (a["scope"] == "page" and a.get("offset", 0) == 0 and a["rows_kept"] == a["rows"] == size
                and call.get("clipped") is False):
            return "all"
    return "some" if measured else "unconfirmed"


def observations(row, site, case, name):
    statuses = {r["seq"]: r["status"] for r in row["requests"] if r["sent"] and r["purpose"] == "task-fetch"}
    view = row["view"]
    lookup = dict(zip((q["id"] for q in view["questions"]), study.questions(case), strict=True))
    sizes = {case: EXPECTED[case][0]} if case in CASES else {
        key: len(table.records) for key, table in study.views.tables(True).items()}
    if case in study.rounds.TRANSFER_RUNS:
        sizes = {key: len(t.records) for key, t in study.views.transfer_tables().items()}
    elif case in study.rounds.ALL_RUNS:
        sizes.update({k: values[0] for k, values in EXPECTED.items()})
        sizes.update({k: len(t.records) for k, t in study.views.annual_tables().items()})
    for i, (trial, journey) in enumerate(zip(view["tasks"]["trials"], view["journeys"], strict=True), 1):
        require(journey["trial"] == i and journey["attempt"] == trial["attempt"]
                and journey["condition"] == trial["condition"]
                and journey["number"] == list(lookup).index(trial["question"])+1)
        guided = trial["condition"] == "fetch-guided"
        require(journey["guidance"] == ("adapter" if guided else None))
        calls = journey["calls"]
        first = next((statuses[k] for c in calls for k in c["requests"] if k in statuses), None)
        outcome = trial["outcome"]
        if outcome not in COMPLETED:
            outcome = "other"
        question = lookup[trial["question"]]
        yield dict(site=site, ledger=case.removesuffix("-views"), model=name, question=question,
                   method="guided" if guided else "direct", outcome=outcome,
                   declined=trial["declined"] is True, first=first if type(first) is int else None,
                   delivery=delivery(calls, sizes[study.resource(case, question)]))


def collect(site, case, *, paired=False, root=None, inspect_trial=None):
    annual = case in study.rounds.ALL_RUNS
    root = root or study.study_root(paired, annual)
    keys, rows = [], []
    selection = json.loads((root/f"{site}-{case}.json").read_text())
    for name in MODELS:
        _, approval = study.plan(site, case, name, selection["table"], root=root)
        marker = json.loads((root/f"{site}-{case}-{name}.json").read_text())
        row = study.verify_run(site, case, name, approval, marker, root=root)
        keys.append(row["id"])
        batch = list(observations(row, site, case, name))
        if paired or annual:
            for item, trial in zip(batch, row["view"]["tasks"]["trials"], strict=True):
                counts = [trial[k] for k in ("tokens_in", "tokens_out", "tokens_estimated", "tool_calls")]
                require(all(type(v) is int and v >= 0 for v in counts))
                item.update(representation="raw" if case in CASES else "view",
                            tokens=sum(counts[:3]), estimated=bool(trial["usage_estimated"]),
                            calls=counts[3], output_limit=trial["reason"] == "output-tokens",
                            model_timeout=trial["outcome"] == "provider-error" and trial["reason"] == "timeout")
        if case in study.rounds.TRANSFER_RUNS:
            for item, trial in zip(batch, row["view"]["tasks"]["trials"], strict=True):
                if item["outcome"] == "other":
                    item["incomplete"] = trial["outcome"] if trial["outcome"] in ("provider-error", "limit") else "other"
        if annual:
            require([item["question"] for item in batch] == list(study.questions(case)))
            for item in batch:
                item["run"] = row["id"]
                item["ledger"], item["round"] = study.rounds.ALL_RUNS[case]
                item["representation"], item["question"] = item["question"].split("-")
        if inspect_trial:
            for item, trial, journey in zip(batch, row["view"]["tasks"]["trials"], row["view"]["journeys"], strict=True):
                inspect_trial(item, trial, journey, row)
        rows.extend(batch)
    delta = study.call(site, "compare", *keys, "--models", "--compact", root=root)["delta"]
    require(delta["comparable"] and not delta["provisional"] and
            [c["condition"] for c in delta["conditions"]] == study.methods(case))
    for c in delta["conditions"]:
        method = "guided" if c["condition"] == "fetch-guided" else "direct"
        shared = set(study.questions(case))
        for model in MODELS:
            shared &= {(r["representation"]+"-" if annual else "") + r["question"] for r in rows
                       if r["method"] == method and r["model"] == model and r["outcome"] in COMPLETED}
        require(c["scheduled"] == len(study.questions(case))
                and c["pairs"] == c["grading"]["supplied"] == len(shared))
    args = ["report", keys[1], "--baseline", keys[0], "--models", "--format", "html"]
    cache = root/f"report-{site}-{case}.json"
    if cache.exists():
        report = study.call(site, *args, root=root)
    else:
        report = study.call(site, *args, "--save", root=root)
        study.save(cache, dict(keys=keys, report=report["report_id"]))
    receipt = json.loads(cache.read_text())
    require(receipt["keys"] == keys)
    content = study.call(site, "saved-report", receipt["report"], "--format", "html", root=root)["content"]
    require(all(key in content for key in keys))
    require(comparable_html(content) == comparable_html(report["content"]))
    return rows, content


def select(rows, **filters):
    return [r for r in rows if all(r[k] == v for k, v in filters.items())]


def score(rows):
    return f'{len(select(rows, outcome="correct"))}/{len(rows)}'


def index(rows):
    direct, guided = (select(rows, method=m) for m in ("direct", "guided"))
    full = select(guided, delivery="all")
    controls = select(guided, question="rows")
    business = [r for r in guided if r["question"] != "rows"]
    values = select(guided, question="value")
    amendments = select(guided, question="amendments")
    def card(title, metric):
        return f"<div><small>{title}</small><strong>{metric}</strong></div>"
    def table(headings, data):
        header = "".join(f"<th scope=col>{h}</th>" for h in headings)
        body = "".join("<tr><th scope=row>"+str(k)+"</th>"+"".join(f"<td>{x}</td>" for x in cells)
                       +"</tr>" for k, *cells in data)
        return f"<table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table>"

    def evidence(group):
        return (len(select(group, first=200)), len(select(group, first=404)),
                len(group)-len(select(group, delivery="unconfirmed")), len(select(group, delivery="all")))

    def outcomes(group):
        c = Counter(r["outcome"] for r in group)
        return (score(group), c["wrong"], c["no-answer"], c["other"])

    def detail():
        for site in ORIGINS:
            for case in CASES:
                for name, label in MODELS.items():
                    group = select(rows, site=site, ledger=case, model=name)
                    yield (f"{site.upper()} · {case.title()}<br><small>{label}</small>",
                           score(select(group, method="direct")), score(select(group, method="guided")),
                           len(select(group, method="guided", delivery="all")))

    links = "".join(f'<a href="{s}-{c}.html">{s.upper()} · {c.title()} ↗</a>' for s in ORIGINS for c in CASES)
    groups = [("Direct", direct), ("Guided", guided)]
    return f"""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1">
<title>Procurement &amp; amendments | PortalScope</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f5ef;color:#122f34;font:16px/1.5 system-ui}}
main,header{{max-width:940px;margin:auto;padding:30px 5%}}header{{padding-bottom:0}}
h1,h2,p{{margin:0 0 12px}}h1{{font-size:clamp(32px,5vw,56px);line-height:1.07;letter-spacing:-.04em}}
aside{{background:#fcf0cf;padding:16px;border-left:4px solid #bc771e;margin:20px 0}}
h2{{font-size:1.45rem;margin-top:32px}}small{{font-weight:500}}p{{max-width:74ch}}
article,nav{{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:20px 0}}
article div,a{{background:#103b40;color:white;border-radius:9px;padding:16px}}
article div:nth-child(2){{background:#006957}}strong{{display:block;font-size:2rem}}
table{{width:100%;border-collapse:collapse;background:white;font-variant-numeric:tabular-nums}}
th,td{{padding:9px 12px;border-bottom:1px solid #d8e1dc;text-align:right}}
th:first-child{{text-align:left}}thead{{color:#3b5557;background:#e1ebe6}}a{{text-align:center}}
a:focus-visible{{outline:4px solid #b75d09}}footer{{margin-top:28px;color:#465a59}}
@media(max-width:680px){{article,nav{{grid-template-columns:1fr 1fr}}th,td{{font-size:13px;padding:7px 4px}}
main,header{{padding:18px 4%}}article div,a{{padding:10px}}}}
@media print{{body{{background:white}}article div,a{{color:black}}tr,h2{{break-inside:avoid}}h2{{break-after:avoid}}}}
</style><header><b>PortalScope</b> &nbsp; / &nbsp; AI Agent Observatory</header><main>
<h1>Procurement &amp; amendments</h1>
<p>Two local portals · Two synthetic ledgers · Two models · {len(rows)} trials</p>
<article>{card("Direct correct",score(direct))}{card("Guided correct",score(guided))}
{card("Guided row counts",score(controls))}{card("Guided ledger tasks",score(business))}</article>
<p>Direct trials let the model choose its API requests. Guided trials add PortalScope’s example
request syntax for the portal API. PortalScope grades both methods with the same private numeric keys.
Each question ran once per model, site, ledger and method.</p>
<aside><b>Amendments and active value</b><br>With guidance, the models got {score(amendments)}
signed amendment totals and {score(values)} year-end contract values right. They received all
physical rows in one reply in {len(select(values, delivery="all"))} of {len(values)} value trials.
The year-end calculation must carry prior awards forward, apply changes and remove cancelled contracts.</aside>
<h2>Did the model reach the data?</h2>
{table(["Method","First 200","First 404","Any rows","All rows"], [(k,*evidence(g)) for k,g in groups])}
<p>Counts are trials out of {len(guided)} per method. First status uses the first model-initiated HTTP request.
Any rows requires measured delivery from the target table. All rows requires a single unclipped page
covering the ledger. Filtered or split responses may still be sufficient.</p>
<h2>Did the answer check out?</h2>
{table(["Method","Right","Wrong","No answer","Other"],[(k,*outcomes(g)) for k,g in groups])}
<p>With all rows visible in a single reply, guided answers were correct in {score(full)} trials.
A correct number alone cannot establish how the model calculated it.</p>
{table(["Question","Direct","Guided","Cedar guided","Maple guided"],
       [(label,score(select(direct,question=q)),score(select(guided,question=q)),
         *(score(select(guided,question=q,ledger=c)) for c in CASES)) for q,label in LABELS.items()])}
<h2>Results by portal and model</h2>
{table(["Ledger and model","Direct","Guided","Guided all rows"],detail())}
<p>Each row covers seven questions per method. Cedar has 19 physical rows.
The held-out Maple ledger has 26, including a copied payment and out-of-order events.
Reporting uses calendar 2025 and USD. The physical count includes every row.</p>
<h2>Workspace comparisons</h2>
<p>Each saved report pairs the models on the same questions within each method.
The comparisons include usage and trial coverage.</p><nav>{links}</nav>
<footer>One run per condition on local fixtures. These scores describe this sample.
They do not rank portals or isolate which part of a calculation went wrong.</footer></main></html>"""


def publish(documents, parent=Path("dist"), *, paired=False, annual=False, verified=False, scopes=False, transfer=False, brief=False, discovery=False, native=False, receipts=False, grouped=False, catalogue=False):
    parent.mkdir(exist_ok=True)
    require(not parent.is_symlink())
    for attempt in range(1000):
        suffix = f"-{attempt}" if attempt else ""
        prefix = ("catalogue-payments" if catalogue else "grouped-payments" if grouped else "procurement-receipts" if receipts else "procurement-native" if native else "procurement-discovery" if discovery else
                  "procurement-brief" if brief else "procurement-transfer" if transfer else "procurement-scopes" if scopes else "procurement-verified" if verified else "procurement-annual" if annual else
                  "procurement-views" if paired else "procurement")
        directory = parent/f"{prefix}-{date.today()}{suffix}"
        archive = directory.with_suffix(".zip")
        if archive.exists() or archive.is_symlink():
            continue
        try:
            directory.mkdir()
        except FileExistsError:
            continue
        with ZipFile(archive, "x", ZIP_DEFLATED) as bundle:
            for name, content in documents.items():
                with (directory/name).open("x", encoding="utf-8") as file:
                    file.write(content)
                bundle.writestr(name, content)
        return directory
    raise FileExistsError("Choose a new export directory.")


def comparable_html(content):
    # The workspace renderer prints today's UTC date, even for older trials.
    return re.sub(r"Generated [0-9]{4}-[0-9]{2}-[0-9]{2} UTC", "Generated", content, count=1)


def main():
    os.umask(0o077)
    rows, documents = [], {}
    for site in ORIGINS:
        for case in CASES:
            batch, documents[f"{site}-{case}.html"] = collect(site, case)
            rows.extend(batch)
    documents["index.html"] = index(rows)
    documents["trials.json"] = json.dumps(rows, indent=2)
    directory = publish(documents)
    print(directory, len(rows), "verified trials")


if __name__ == "__main__":
    main()

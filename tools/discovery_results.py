"""Replay local discovery trials and publish only fixed labels and aggregate counts."""
import argparse
import json
import math
from html import escape

from opendata_agent_check.aggregates import require
from tools.grant_benchmark import CASES
from tools.run_discovery import ARMS, MODELS, ROOT, batch, read

LABELS = {"gemma": "Gemma 4 E2B", "g31": "Gemma 4 31B", "oss": "GPT-OSS 20B",
          "o120": "GPT-OSS 120B", "qwen": "Qwen3.8 27B"}
SCENARIOS = dict(zip(CASES, ("Unique amounts", "One triple", "Three groups", "Missing amounts",
                             "Copied award IDs", "Mixed scope"), strict=True))
METRICS = ("found", "rows", "paged", "filtered", "full", "summary", "evidence", "counts", "calculation",
           "example", "method", "format", "complete", "passed", "first", "retry", "finished", "refused", "gets", "requests", "tool_calls",
           "seconds", "tokens_in", "tokens_out", "estimated", "limit", "error", "timeout", "unfinished_evidence")
STAGES = ("No table", "No records", "Partial rows", "Answer failed", "Passed")


def safe(job, record):
    """No reply, URL, provider text or arbitrary keys cross the reporting boundary."""
    s = record["score"]
    stage = ("Passed" if s["passed"] else "Answer failed" if s["evidence"] else
             "Partial rows" if s["rows"] else "No records" if s["found"] else "No table")
    result = dict(**job, stage=stage, limit=record["outcome"] == "limit",
                  error=record["outcome"] == "provider-error", timeout=record["reason"] == "timeout",
                  unfinished_evidence=s["evidence"] and not record["finished"])
    for k in METRICS:
        if k not in result:
            v = s[k] if k in s else record[k]
            require(type(v) in (int, float, bool) and math.isfinite(v) and 0 <= v <= 10**10)
            result[k] = v
    return result


def collect(root=ROOT, partial=False, continuation=False, serial=None):
    require(not (continuation and serial))
    mode = "continuation" if continuation else "serial-guided" if serial else None
    rows = []
    for model in ([serial] if serial else LABELS):
        require(model in LABELS)
        dest, jobs, _ = batch(model, mode)
        for i, job in jobs:
            path = root / dest.relative_to(ROOT) / f"{i:03}.json"
            if partial and not path.exists():
                continue
            rows.append(safe(job, read(path, job)))
    return rows


def totals(rows, **criteria):
    group = [r for r in rows if all(r[k] == v for k, v in criteria.items())]
    values = {k: round(sum(r[k] for r in group), 3) for k in METRICS}
    return dict(n=len(group), **values, stages={s: sum(r["stage"] == s for r in group) for s in STAGES})


def breakdown(rows):
    """Count trials, including failures, in every slice. Do not average model percentages."""
    return {level: {name: {arm: totals(rows, arm=arm, **criteria) for arm in ARMS}
                    for name, criteria in filters.items()} for level, filters in (
        ("overall", {"all": {}}),
        ("models", {m: dict(model=m) for m in LABELS}),
        ("portals", {s: dict(site=s) for s in ("dkan", "ckan")}),
        ("scenarios", {c: dict(case=c) for c in CASES}),
        ("model_portal", {m+"-"+s: dict(model=m, site=s) for m in LABELS for s in ("dkan", "ckan")}),
    )}


def table(headers, rows):
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
    body = ""
    for name, *values in rows:
        cells = "".join(f"<td>{escape(str(value))}</td>" for value in values)
        body += f'<tr><th scope="row">{escape(name)}</th>{cells}</tr>'
    return ('<div class="table" tabindex="0"><table><thead><tr>'+head+
            '</tr></thead><tbody>'+body+'</tbody></table></div>')


def paired(rows, linked):
    """Match the same model, portal and case, with one observation per treatment."""
    keys = {(m, s, c) for m in LABELS for s in ("dkan", "ckan") for c in CASES}

    def index(group):
        by_id = {(r["model"], r["site"], r["case"]): r for r in group}
        require(len(group) == len(keys) and set(by_id) == keys)
        return by_id

    before = index([r for r in rows if r["arm"] == "guided"])
    require(all(r["arm"] == "continuation" for r in linked))
    after = index(linked)

    def compare(selected):
        def change(metric):
            return dict(gained=sum(not before[k][metric] and after[k][metric] for k in selected),
                        lost=sum(before[k][metric] and not after[k][metric] for k in selected))
        return dict(guided=totals([before[k] for k in sorted(selected)]),
                    linked=totals([after[k] for k in sorted(selected)]),
                    full=change("full"), passed=change("passed"))

    return {"all": compare(keys), **{m: compare([k for k in keys if m in k[:2]])
                                     for m in (*LABELS, "dkan", "ckan")}}


def followup(pairs):
    html = """<main><header><b>PortalScope · AI Agent Observatory</b><span>Grant discovery / 03</span></header>
<h1>Does a next-page link help?</h1>
<p>60 additional trials repeated the guided task with one change. Each page included a relative link
to the next page, or null at the end. PortalScope built the link from the verified response.
Agents still had to request each page. No summary was available.</p>"""
    labels = {"all": "All", **LABELS, "dkan": "DKAN", "ckan": "CKAN"}
    for metric, title in (("full", "All required rows delivered"), ("passed", "Verified answers")):
        html += "<h2>"+title+"</h2>"
        html += table(("Group", "Pairs", "Guided", "Linked", "Gained", "Lost"), [
            (labels[k], v["guided"]["n"], v["guided"][metric], v["linked"][metric],
             v[metric]["gained"], v[metric]["lost"]) for k, v in pairs.items()])
    baseline, extra = pairs["all"]["guided"], pairs["all"]["linked"]
    html += (f'<p>Model timeouts occurred in {baseline["timeout"]} guided and {extra["timeout"]} linked trials. '
             f'Complete evidence arrived without a final answer in {baseline["unfinished_evidence"]} guided '
             f'and {extra["unfinished_evidence"]} linked trials.</p>')
    html += """<footer>Gained and lost count changes within each matched model, dataset and portal.
The original guided trials were reused. Link trials ran later, so random variation and run order
may affect the difference. The link is a client aid, separate from native portal behavior.</footer></main>"""
    return html


def scheduling(rows, serial):
    require(len(serial) == 2*len(CASES))
    model = serial[0]["model"]
    require(model in LABELS and all(r["model"] == model and r["arm"] == "serial-guided" for r in serial))
    guided = [r for r in rows if r["model"] == model and r["arm"] == "guided"]
    for group in (guided, serial):
        require(len(group) == len(serial) and {(r["site"], r["case"]) for r in group} ==
                {(s, c) for s in ("dkan", "ckan") for c in CASES})
    return dict(model=LABELS[model], **{site: dict(guided=totals(guided, **kw), serial=totals(serial, **kw))
                                       for site, kw in (("all", {}), ("dkan", {"site": "dkan"}),
                                                        ("ckan", {"site": "ckan"}))})


def report(rows, linked=None, serial=None):
    require(len(rows) == len(MODELS)*len(CASES)*2*len(ARMS))
    require({tuple(r[k] for k in ("model", "site", "case", "arm")) for r in rows} ==
            {(m, s, c, a) for m in LABELS for s in ("dkan", "ckan") for c in CASES for a in ARMS})
    data = breakdown(rows)
    all_arms = data["overall"]["all"]

    def steps(stats):
        return table(("Access", "Trials", "Table", "All rows", "Summary", "Evidence", "Passed"),
                     [(arm.title(), *(v[k] for k in ("n", "found", "full", "summary", "evidence", "passed")))
                      for arm, v in stats.items()])

    def by(group, names, key):
        return table(("Group", "Native", "Guided", "Optimized"), [
            (label, *(str(data[group][k][arm][key])+" / "+str(data[group][k][arm]["n"]) for arm in ARMS))
            for k, label in names.items()])

    html = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none'">
<title>PortalScope | Independent API discovery</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#edf2f4;color:#143549;font:15px/1.5 system-ui,sans-serif}
main{max-width:970px;background:white;padding:32px 42px;margin:24px auto}
header{display:flex;justify-content:space-between;flex-wrap:wrap;color:#086957;border-bottom:2px solid;padding-bottom:12px}
h1{font:normal 36px/1.1 Georgia,serif;letter-spacing:-.6px;margin:24px 0 10px}
h2{font-size:18px;margin:24px 0 7px}p{margin:8px 0 13px}
section{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:20px 0}
article{padding:15px;background:#edf3f8;border-top:3px solid #43698a}
article:last-child{background:#edf8f5;border-color:#008168}article b{font:30px Georgia,serif;display:block;margin:7px 0}
meter{display:block;width:100%;height:13px}small,footer{color:#425c6c;font-size:13px}
.table{overflow:auto}table{width:100%;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums;font-size:14px}
th,td{border-bottom:1px solid #d4dfe4;padding:7px 10px}th:first-child{text-align:left}
thead{background:#edf3f7}td:last-child{font-weight:650;color:#006852}
details{border-top:1px solid #cad8df;padding:9px 0}summary{cursor:pointer;font-weight:650}
:focus-visible{outline:3px solid #c57010;outline-offset:-3px}footer{margin:22px 0 0;border-top:1px solid;padding-top:10px}
@media(max-width:650px){main{margin:0;padding:16px}section{gap:4px}article{padding:8px;font-size:12px}
article b{font-size:18px}small{font-size:12px}h1{font-size:28px}th,td{font-size:11px;padding:6px 3px}}
@page{size:letter;margin:.4in}@media print{body{background:white;font-size:9pt;line-height:1.3}main{margin:0;padding:0}
main+main{break-before:page}h1{font-size:21pt}h2{font-size:12pt;margin:12px 0 4px}th,td{font-size:9pt;padding:3px}
section{margin:10px 0}article{padding:7px}article b{font-size:18pt}small,footer{font-size:9pt}
details,.inspect{display:none}.table{overflow:visible}*{print-color-adjust:exact}}
</style></head><body><main><header><b>PortalScope · AI Agent Observatory</b><span>Grant discovery / 01</span></header>
<h1>From dataset ID to verified answer</h1>
<p>180 local trials across five models, two portals and six grant tables. Each agent starts with a known dataset.
It must locate the table, obtain complete evidence and answer the same question about FY 2025 awards in USD.</p>
<section>"""
    for arm, v in all_arms.items():
        html += (f'<article>{arm.title()}<b>{v["passed"]} / {v["n"]}</b>verified answers'
                 f'<meter value="{v["passed"]}" max="{v["n"]}"></meter></article>')
    html += """</section><p><b>Native</b> offers bounded API GETs. <b>Guided</b> adds endpoint, field and pagination
instructions. <b>Optimized</b> also offers a verified summary once the agent finds the table.</p>
<h2>Where agents got to</h2>""" + steps(all_arms)
    html += """<small>All rows means full coverage of the requested scope across delivered pages. A summary is an
alternative route to complete evidence. Passing requires that evidence, both counts, a valid example or explicit
absence, and a correct calculation using distinct award IDs.</small><h2>Verified answers by model</h2>"""
    html += by("models", LABELS, "passed")
    html += "<h2>Verified answers by portal</h2>"+by("portals", {"dkan":"DKAN","ckan":"CKAN"}, "passed")
    html += """<footer>One trial per combination. Failure and limit cases remain in the denominator.
This measures use of a constrained API from a known dataset. Free-text explanations are ungraded.</footer>
</main><main><header><b>PortalScope · AI Agent Observatory</b><span>Grant discovery / 02</span></header>
<h1>What got in the way?</h1><h2>Final stage reached</h2>"""
    html += table(("Access", *STAGES), [(arm.title(), *v["stages"].values()) for arm, v in all_arms.items()])
    v = totals(rows)
    html += f"""<small>No table includes unsupported paths. Answer failed includes {v["unfinished_evidence"]} trials
with evidence but no final answer. Across all stages, {v["timeout"]} model requests timed out.
Each model call had a 120-second deadline.</small>
<h2>Verified answers by dataset</h2>""" + by("scenarios", SCENARIOS, "passed")
    html += "<h2>Retrieval and cost indicators</h2>"
    html += table(("Access","Paged","Filtered","GETs","Refused","Model calls","Limits"),
                  [(arm.title(), *(v[k] for k in ("paged","filtered","gets","refused","requests","limit")))
                   for arm,v in all_arms.items()])
    html += """<small>Paged and filtered count trials with multiple nonempty offsets or a scoped filter.
GETs count agent-initiated reads. Refused calls did not reach the portal. Model calls include follow-ups.</small>
<h2>Answer checks across all trials</h2>"""
    html += table(("Access", "Counts", "Citation", "Calculation", "Format", "Passed"), [
        (arm.title(), *(v[k] for k in ("counts", "example", "calculation", "format", "passed")))
        for arm, v in all_arms.items()])
    html += """<small>Each check stands alone. Citation includes a valid declaration that no shared amount exists.
Format is tracked separately. A pass requires the first three checks and complete evidence.</small>
<h2 class="inspect">Inspect each model</h2>"""
    for key, label in LABELS.items():
        html += "<details><summary>"+label+"</summary>"
        for site in ("dkan","ckan"):
            html += "<p>"+site.upper()+"</p>"+steps(data["model_portal"][key+"-"+site])
        html += "</details>"
    html += """<footer>Each table contains 202 synthetic records. The agent can request up to 100 per page.
Results are compact projections verified against the source. A failed structured check permits one extra
submission within the tool budget. A single trial per cell cannot establish general model or platform rankings.</footer>
</main>"""
    if linked is not None:
        html += followup(paired(rows, linked))
    if serial is not None:
        info = scheduling(rows, serial)
        before, after = info["all"]["guided"], info["all"]["serial"]
        html = html.removesuffix("</main>")
        html += (f'<h2>Separate scheduling check · {info["model"]}</h2>'
                 f'<p>We repeated all 12 original guided tasks without links, one at a time. '
                 f'Timeouts changed from {before["timeout"]} to {after["timeout"]}. '
                 f'Verified answers changed from {before["passed"]} to {after["passed"]}. '
                 'The original run allowed four concurrent trials. This later check leaves its scores intact.</p></main>')
    return html + "</body></html>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--progress", action="store_true", help="Count recorded cells while a study runs")
    parser.add_argument("--continuation", action="store_true", help="Include matched page-link follow-up")
    parser.add_argument("--serial-guided", choices=LABELS, help="Add scheduling check for one model")
    args = parser.parse_args()
    if args.serial_guided and not args.continuation:
        parser.error("Include --continuation to append scheduling results to the follow-up page")
    try:
        rows = collect(partial=args.progress)
        data = breakdown(rows)
        linked = collect(partial=args.progress, continuation=True) if args.continuation else None
        serial = collect(partial=args.progress, serial=args.serial_guided) if args.serial_guided else None
        if serial is not None:
            print(len(serial), "of 12 serial trials", "timeouts", totals(serial)["timeout"],
                  "passed", totals(serial)["passed"])
        if not args.progress:
            suffix = "-linked" if args.continuation else ""
            if args.continuation:
                data["continuation"] = paired(rows, linked)
            if serial is not None:
                data["scheduling"] = scheduling(rows, serial)
                suffix += "-serial-" + args.serial_guided
            (ROOT/f"comparison{suffix}.html").write_text(report(rows, linked, serial), encoding="utf-8")
            (ROOT/f"metrics{suffix}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
        if linked is not None:
            v = totals(linked)
            print(len(linked), "of 60 link trials", "table", v["found"], "full", v["full"], "passed", v["passed"])
        print(len(rows), "of 180 trials")
        for arm, v in data["overall"]["all"].items():
            print(arm, "trials", v["n"], "table", v["found"], "evidence", v["evidence"], "passed", v["passed"])
    except Exception:
        raise SystemExit("Missing or inconsistent discovery results. No private details shown.") from None


if __name__ == "__main__":
    main()

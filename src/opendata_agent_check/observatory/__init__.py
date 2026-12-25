"""A private, offline view of saved runs. Only explicitly projected fields reach the browser."""

import base64
import hashlib
import json
import re
from html import escape
from importlib.resources import files
from types import SimpleNamespace

from .. import compare, tracepage
from ..redact import Redactor
from ..requestlog import CONDITIONS
from ..tasks import record
from . import data_visibility, guidance, twin
from ..tasks.trace import marked

MAX_ROWS = 10000
REDACTOR = Redactor()
_QUERY = re.compile(r"\?(?=[^\s?]*=)\S+")


def _mask_query(match):
    raw = match[0]
    tail = raw[len(raw.rstrip('",.}])')):]
    return raw.partition("?")[0] + "?REDACTED" + tail


def clean(value, cap=300):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("expected text")
    if marked(value) != value:
        return "[masked hidden characters]"
    # Quotes inside a query value need not end it. Withhold the entire query before free-text cleaning.
    if '\\' in value:
        return "[masked escaped text]"
    for match in _QUERY.finditer(value):
        query = match[0].rstrip('",.}])')
        if query.endswith("=") or '"' in query or "'" in query:
            return "[masked ambiguous query]"
    value = _QUERY.sub(_mask_query, value)
    return REDACTOR.text(value, limit=cap)


def number(value):
    if type(value) is not int or not 0 <= value <= 10**12:
        raise ValueError("invalid count")
    return value


def words(row, names):
    return {key: clean(row.get(key)) for key in names.split()}


def counts(row, names):
    return {key: number(row[key]) for key in names.split()}


def identity(document):
    run, platform = document["run"], document.get("platform") or {}
    return dict(words(run, "origin started"), platform=clean(platform.get("name")),
                path=clean(platform.get("base_path")), complete=run["complete"] is True,
                version=clean(document["tool"]["version"]), requests=number(run["requests_sent"]),
                budget=number(run["limits"]["max_requests_per_origin"]))


def checks(document):
    if document.get("tasks") is not None:
        raise ValueError("expected portal checks")
    findings = document["findings"]
    if len(findings) + sum(len(f["items"]) for f in findings) > MAX_ROWS:
        raise ValueError("too many findings")
    rows = [dict(words(f, "id status reason summary"), layer=number(f["layer"]),
                 omitted=number(f["items_omitted"]),
                 items=[words(item, "key status reason detail") for item in f["items"]])
            for f in findings]
    sample = document.get("sample")
    coverage = None
    if sample:
        coverage = dict(size=len(sample["datasets"]), enumerated=number(sample["enumerated"]) if sample["enumerated"] is not None else None,
                        found=sum(d["found"] is True for d in sample["datasets"]),
                        truncated=sample["truncated"])
    return dict(identity(document), rows=rows, sample=coverage, waived=compare._waived(document),
                client=clean(document["client"]["vantage"]))


def tasks(document):
    section = document.get("tasks")
    if not section or document["findings"]:
        raise ValueError("expected agent tests")
    if sum(len(section[k]) for k in ("questions", "trials", "skipped")) > MAX_ROWS:
        raise ValueError("too many trials")
    questions = [words(q, "template status reason") for q in section["questions"]]
    for item, question in zip(questions, section["questions"]):
        if "answer_format" in question:
            item.update(answer_format=question["answer_format"], prompt_version=question["prompt_version"])
    ids = {q["id"]: i for i, q in enumerate(section["questions"])}
    if len(ids) != len(questions):
        raise ValueError("duplicate questions")
    # Reuse the recorder's completed denominator, including no-answer but excluding ungraded trials.
    expected = record.counts(SimpleNamespace(
        conditions=section["conditions"], trials=[SimpleNamespace(**t) for t in section["trials"]],
        skipped=[SimpleNamespace(**s) for s in section["skipped"]]))
    if expected != section["counts"]:
        raise ValueError("inconsistent task totals")
    columns = []
    for condition, state in section["conditions"].items():
        if condition not in CONDITIONS or state["available"] not in (None, True, False):
            raise ValueError("invalid condition")
        column = dict(words(state, "reason closed"), name=condition, available=state["available"] is True)
        if column["available"]:
            row = section["counts"][condition]
            column.update(counts(row, "correct completed wrong no_answer skipped ungraded"))
            column["cut"] = sum(number(v) for v in row["cut"].values())
        columns.append(column)
    rows, seen = [], set()
    for group in ("trials", "skipped"):
        for trial in section[group]:
            q, name, attempt = ids[trial["question"]], trial["condition"], number(trial["attempt"])
            key = (q, name, attempt)
            if not 1 <= attempt <= compare.MAX_ATTEMPT or key in seen or name not in expected:
                raise ValueError("invalid trial")
            seen.add(key)
            row = dict(question=q, condition=name, attempt=attempt, reason=clean(trial["reason"]), outcome="skipped")
            if group == "trials":
                if trial["outcome"] not in tracepage.OUTCOMES:
                    raise ValueError("invalid trial outcome")
                row.update(counts(trial, "turns tool_calls"),
                           outcome=clean(trial["outcome"]), estimated=trial["usage_estimated"] is True,
                           judged=trial["judged"] is True)
                for field in ("requests", "tokens_in", "tokens_out", "tokens_estimated"):
                    row[field] = number(trial[field]) + number(trial["judge_" + field])
            if "answer_format" in questions[q]:
                row["answer_format"] = questions[q]["answer_format"]
                checks = trial.get("answer_quality", {})
                row["answer_quality"] = {name: checks.get(name) for name in ("facts", "format")}
            rows.append(row)
    return dict(identity(document), questions=questions, rows=rows, conditions=columns,
                model=words(section["model"], "provider name"), ended=clean(section["ended"]),
                limits=dict(counts(section["limits"], "turns tool_calls run_tokens attempts"),
                            mcp_calls=number(section["bounds"]["mcp_calls"]),
                            reply_tokens=number(section["model"]["max_tokens"])),
                guidance=clean(section.get("guidance")))


def project(check_dir=None, task_dir=None, include_trace=False, grant_source=None):
    if grant_source is not None and not include_trace:
        raise tracepage.TraceError("--grant-source requires --include-trace and --tasks")
    if include_trace and not task_dir:
        raise tracepage.TraceError("--include-trace requires --tasks")
    if not (check_dir or task_dir):
        raise tracepage.TraceError("observe needs --checks or --tasks")
    result = {}
    if check_dir:
        result["checks"] = checks(compare.load(check_dir, "portal checks"))
    if include_trace:
        from .replay import attach
        trace = tracepage.read(task_dir)
        document = trace["results"]
        result["tasks"] = tasks(document)
        attach(result["tasks"], trace)
        if grant_source is not None:
            twin.attach(result["tasks"], trace, grant_source)
    elif task_dir:
        document = compare.load(task_dir, "agent tests")
        result["tasks"] = tasks(document)
    if task_dir:
        from .. import access
        try:
            if document["tasks"].get("manual_prompt"):
                # Only the workspace has the grading labels needed to exclude all manual slots.
                raise ValueError("workspace grading required")
            if summary := access.offline(result["tasks"]):
                result["tasks"]["access"] = summary
        except ValueError:
            # A historical replay can still explain why the underlying evidence is inconsistent.
            result["tasks"]["accessUnavailable"] = True
        guidance.summarize(result["tasks"])
    return result


def _hash(source):
    return base64.b64encode(hashlib.sha256(source.encode()).digest()).decode("ascii")


def render(data):
    """Hash the exact bundled sources. Insert untrusted data once, last, as an inert JSON block."""
    package = files(__package__)
    html, css, script = [package.joinpath(name).read_text(encoding="utf-8")
                         for name in ("page.html", "style.css", "app.js")]
    if "twin" in data.get("tasks", {}):
        css += "\n" + package.joinpath("twin.css").read_text(encoding="utf-8")
        script += "\n" + package.joinpath("twin.js").read_text(encoding="utf-8")
    if "comparison" in data:
        css += "\n" + package.joinpath("comparison.css").read_text(encoding="utf-8")
        script += "\n" + package.joinpath("comparison.js").read_text(encoding="utf-8")
    static = guidance.static(data.get("tasks"))
    if data.get("replays") or data.get("tasks", {}).get("trace") or any(
            run.get("trace") for g in data.get("comparison", {}).get("groups", []) for run in g["runs"]):
        css += "\n" + package.joinpath("visibility.css").read_text(encoding="utf-8")
        script += "\n" + package.joinpath("visibility.js").read_text(encoding="utf-8")
        static += "".join("<p>" + escape(line) + "</p>" for line in data_visibility.lines(data.get("tasks")))
    if "comparison" in data:
        from .comparison import lines
        static = "".join("<p>" + escape(line) + "</p>" for line in lines(data["comparison"]))
    if "twin" in data.get("tasks", {}):
        static += "<h2>Digital Twin · synthetic grant source</h2><p>" + escape(twin.summary(data["tasks"]["twin"])) + "</p>"
    if "operations" in data:
        from ..tasks import paths
        css += "\n" + package.joinpath("operations.css").read_text(encoding="utf-8")
        script += "\n" + package.joinpath("operations.js").read_text(encoding="utf-8")
        static = "<h2>Aggregate operations</h2><pre>" + escape(paths.render(data["operations"])) + "</pre>"
    if "operations" in data or "qualityDemo" in data:
        css += "\n" + package.joinpath("quality.css").read_text(encoding="utf-8")
        script += "\n" + package.joinpath("quality.js").read_text(encoding="utf-8")
    if "qualityDemo" in data:
        from ..tasks import quality
        static = "<h2>Answer quality</h2><pre>" + escape("\n".join(quality.demo_lines(data["qualityDemo"]))) + "</pre>"
    return _assemble(html, css, script, data, static)


def minimum_demo():
    """Fixed DKAN case with reconstructed character positions."""
    from .minimum import AWARDS
    return _grant_story("minimum", {"awards": AWARDS, "limit": 20000, "size": 35213})


def maximum_demo():
    """CKAN used the same ordered grants. Only amounts and paging facts apply."""
    from .minimum import AWARDS
    return _grant_story("maximum", {"amounts": [amount for amount, _ in AWARDS], "pageSize": 10, "calls": 8})


def zero_demo():
    """Reconstruct Gemma's eight DKAN JSON attempts without importing a recording."""
    from .zero import snapshot
    return _grant_story("zero", snapshot())


def _grant_story(case, data):
    """Fixed bundled cases only. No run directory, source file or provider is consulted."""
    package = files(__package__)

    def asset(name):
        return package.joinpath(name).read_text(encoding="utf-8")

    css = asset("style.css") + "\n" + asset("story.css")
    if case in ("maximum", "zero"):
        css += "\n" + asset(case + ".css")
    script = asset("story.js") + "\n" + asset(case + ".js")
    return _assemble(asset(case + ".html"), css, script, data, "")


def _assemble(html, css, script, data, static):
    """Bind the policy to the bundled assets and insert inert JSON last."""
    policy = ("default-src 'none'; base-uri 'none'; form-action 'none'; connect-src 'none'; "
              f"style-src 'sha256-{_hash(css)}'; script-src 'sha256-{_hash(script)}'")
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    shell = html.replace("@POLICY@", policy).replace("@STYLE@", css).replace("@SCRIPT@", script)
    before, after = shell.split("@STATIC@")
    return before + static + after.replace("@DATA@", payload)

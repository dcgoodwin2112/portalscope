"""Headless client of the Observatory workspace. No HTTP server or browser required."""
import argparse
from importlib.resources import files
import json
import os
from contextlib import contextmanager, ExitStack
import re
import secrets
import sys
import time

from .. import __version__
from . import compact, discovery, experiments, grading, imports, management, studies
from .api import Actions
from .engine import ACTIVE, Problem, Workspace, allowed_sites, no_http_response
from .imports import unique, reject_constant
from ..tasks import questions, shown

PROTOCOL = "portalscope/workspace/1"
LAUNCH = {"find-source": "findSource", "scan": "start", "questions": "generate", "trials": "trials", "discover": "discover", "procurement": "procurement"}
REVIEWS = ("metadata-plan", "summary-plan")
COMPACT = (*REVIEWS, *LAUNCH, "evaluations", "evaluate", "rebaseline", "list", "repeat", "run", "watch", "show", "compare")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Problem("Invalid arguments. See portalscope workspace --help or the command's --help.")


def options(argv):
    common = Parser(add_help=False, allow_abbrev=False)
    from . import local_mcp
    local_mcp.options(common)
    common.add_argument("--workspace", default="~/.portalscope/runs")
    for key in ("local", "agent-model", "import-check"):
        common.add_argument("--"+key, action="append", default=[])
    for key in ("ca-file", "import-discovery", "target", "request-id", "approve", "consent", "out"):
        common.add_argument("--"+key)
    for key in ("dry-run", "jsonl", "json", "attach", "detach"):
        common.add_argument("--"+key, action="store_true")
    common.add_argument("--compact", action="store_true", help="Return counts and IDs without full run records.")
    shared, remaining = common.parse_known_args(argv)
    p = Parser(prog="portalscope workspace", parents=[common], allow_abbrev=False,
               description="Operate the private Observatory workspace. Global options work before or after the command.")
    commands = p.add_subparsers(dest="op", required=True)
    def add(name, *args):
        command = commands.add_parser(name, allow_abbrev=False)
        if name in REVIEWS:
            command.add_argument("--brief", action="store_true", help="Export the offline HTML decision with --out.")
            command.epilog = "Use --compact for just the decision. Both options require completed evidence."
        elif name in COMPACT:
            command.epilog = "Use --compact for counts and IDs. Approval previews require full output."
        for arg in args:
            command.add_argument(arg)
        return command
    cmd = add("search-check")
    cmd.description = ("Check two public phrases against a single targeted loopback scan. "
                       "create SCAN FILE, run CHECK --stage STAGE --local ORIGIN --dry-run, "
                       "repeat run with --request-id and --approve, compare CHECK or list. See workspace guide.")
    cmd.add_argument("verb", choices=("create","run","compare","list","remove"))
    cmd.add_argument("id", nargs="?")
    cmd.add_argument("file", nargs="?")
    cmd.add_argument("--stage", choices=("baseline","changed","restored"))
    cmd.add_argument("--confirm", help="For remove, repeat the check ID.")
    cmd.add_argument("--observe-only", action="store_true", help="Continue a planned ungraded comparison after an unstable or incomplete baseline.")
    cmd.add_argument("--brief", action="store_true", help="With compare and --out, export offline HTML.")
    add("guide")
    add("skill")
    from .starter import STAGES
    cmd = add("starter")
    cmd.description = "Run the synthetic DKAN example offline. For input templates use workspace example."
    cmd.add_argument("--stage", choices=STAGES, default="after", help="Inspect the baseline or simulate a change and retest.")
    cmd.add_argument("--format", choices=("json", "html"), default="json", help="The HTML comparison requires after.")
    add("example").add_argument("--kind", choices=("study", "import", "grade"), default="study")
    add("capabilities")
    add("list").add_argument("--kind", choices=("check", "questions", "agent", "source", "discovery",
                                                "procurement", "report"), help="Show one type of work.")
    add("evaluations")
    add("save-evaluation", "baseline", "name")
    cmd = add("rebaseline", "id")
    cmd.description = ("After an upgrade, preview one new trial with --dry-run. Launch with the same purpose, "
                       "--request-id and --approve. Models require --consent. Save a new evaluation separately.")
    cmd.add_argument("--purpose", choices=("future", "restored"), required=True,
                     help="Use current state for future changes, or declare the original state restored and verified.")
    cmd = add("evaluate", "id")
    cmd.add_argument("--slot", type=int, help="Bind to a numbered comparison step. Omit for an extra repeat outside the plan.")
    cmd.add_argument("--skip-earlier", action="store_true", help="Permanently omit earlier pending steps.")
    cmd.description = "Review with --dry-run, then pass --request-id and --approve. Models also require --consent."
    add("retire-evaluation", "id").add_argument("--confirm", required=True)
    from ..publication import FORMATS
    cmd = add("summary-plan", "id")
    cmd.description = ("Check annual counts offline. Supply --dataset HANDLE for a blank template "
                       "or a completed evidence file for private review. See workspace guide.")
    cmd.add_argument("--dataset")
    cmd.add_argument("file", nargs="?")
    cmd = add("metadata-plan", "id", "file")
    cmd.description = ("Review a targeted scan offline. Supply public evidence JSON or - for stdin. "
                       "Compare two terms with optional vocabulary evidence. Add trials for offline observations. See workspace guide for fields. Use --out for a private manual worksheet.")
    cmd = add("suitability", "id")
    cmd.description = "Check selected resources in a finished scan offline. Choose one or more requirements."
    cmd.add_argument("--baseline", help="Earlier scan of the same portal and resource selection.")
    cmd.add_argument("--dataset", help="Limit to a sampled catalogue handle.")
    cmd.add_argument("--profile", help="Saved suitability profile ID. Omit inline requirements.")
    add("profiles").description = "List private suitability profiles and requirements."
    add("delete-profile", "id").add_argument("--confirm", required=True, help="Repeat the exact profile ID.")
    save_profile = add("save-profile", "name")
    save_profile.description = "Save requirements without a dataset, site or scan."
    for target in (cmd, save_profile):
        target.add_argument("--format", choices=sorted(FORMATS), help="Declared file type.")
        target.add_argument("--access", choices=("api", "download", "both"))
        target.add_argument("--max-age", type=int, dest="age", help="Maximum resource age in UTC days at scan time.")
        target.add_argument("--max-interval", type=int, dest="interval", help="Maximum declared days between updates.")
        target.add_argument("--current", action="store_const", const="current", dest="status")
        for name in ("subject", "area", "grain"):
            target.add_argument("--"+name, help="Exact public resource label, ignoring case.")
    cmd.add_argument("--save", action="store_true", help="Save a summary in Reports without private labels.")
    cmd = add("performance", "repeat")
    cmd.description = "Connect a named agent repeat to a matched targeted rescan offline."
    cmd.add_argument("--scan", required=True, help="Later scan that reused the original targeted selection.")
    cmd.add_argument("--profile", required=True, help="Private suitability profile ID.")
    cmd.add_argument("--save", action="store_true", help="Save an aggregate report.")
    from .intervention import CHANGES
    cmd = add("plan-comparison", "id")
    cmd.description = "Fix the sequence and limits until retirement. No portal or model requests."
    cmd.add_argument("--change", choices=CHANGES, required=True)
    cmd.add_argument("--before", type=int, required=True, help="Number of unchanged controls.")
    cmd.add_argument("--restored", type=int, required=True, help="Number of controls after restoration.")
    cmd.add_argument("--min-coverage", type=int, required=True)
    cmd.add_argument("--max-losses", type=int, required=True)
    add("planned-decision", "id").add_argument("--save", action="store_true", help="Use only finished scheduled repeats.")
    for operation in ("intervention", "decision"):
        cmd = add(operation, "edited")
        if operation == "decision":
            cmd.description = "Review an edited repeat against per-method limits with zero to three controls. No gate exit."
            cmd.add_argument("--min-coverage", type=int, required=True, help="Minimum matched percent per method (1–100).")
            cmd.add_argument("--max-losses", type=int, required=True, help="Maximum lost attempts per method (0–45).")
        else:
            cmd.description = "Compare one edited repeat against one to three declared controls, offline."
        cmd.add_argument("--change", choices=CHANGES, required=True)
        cmd.add_argument("--control", action="append", default=[], help="Unchanged repeat before the edit. Repeatable.")
        cmd.add_argument("--restored", action="append", default=[], help="Repeat after restoration. Repeatable.")
        cmd.add_argument("--save", action="store_true", help="Save an aggregate report.")
    cmd = add("variation")
    cmd.description = "Compare a fixed baseline with one to four saved repeats you believe had no portal edits."
    cmd.add_argument("repeats", nargs="+", metavar="REPEAT")
    cmd.add_argument("--save", action="store_true", help="Save an aggregate report in this workspace.")
    cmd = add("regression", "id")
    cmd.description = "Check a finished named repeat offline against its fixed baseline. Use --workspace DIR and, for an attached owner, --attach."
    cmd.add_argument("--min-coverage", type=int, required=True, help="Minimum matched percent per method (1–100).")
    cmd.add_argument("--max-losses", type=int, required=True, help="Maximum lost attempts per method (0–45).")
    cmd.add_argument("--save", action="store_true", help="Save a separate report with the selected limits.")
    cmd.add_argument("--gate", action="store_true", help="Exit 1 on regression, insufficient coverage or incompatibility. Read data.decision.")
    add("worker")
    cmd = add("impact", "file")
    cmd.add_argument("--format", choices=("json","markdown","html"), default="json")
    cmd.add_argument("--save", action="store_true")
    add("stop", "id")
    add("watch", "id").add_argument("--cursor", type=int)
    cmd = add("repeat", "id")
    cmd.add_argument("--cell", type=int, help="one-based Discovery row")
    for name in ("workers", "timeout", "reply-tokens", "trial-seconds"):
        cmd.add_argument("--"+name, type=int)
    cmd = add("find-source", "source")
    cmd.add_argument("--method", choices=("text","structured"),
                     help="Use the original text protocol or staged catalogue and read functions.")
    cmd.add_argument("--rotation", type=int, help="Start the catalogue at this 1-based selection position. Default shuffles.")
    cmd.add_argument("--resource", required=True, help="Private target resource ID from a targeted scan.")
    cmd.add_argument("--question", required=True, help="Public business question about the total row count.")
    cmd.add_argument("--model")
    cmd.add_argument("--budget", type=int)
    cmd.add_argument("--interval", type=int)
    cmd.add_argument("--baseline")
    cmd = add("procurement")
    for key in ("model", "site", "ledger", "catalogue", "timing"):
        cmd.add_argument("--"+key, action="append", dest=key+"s", required=key in ("model", "site"))
    for key in ("workers", "rounds"):
        cmd.add_argument("--"+key, type=int)
    cmd.add_argument("--baseline")
    cmd = add("discover")
    for key in ("model", "site", "case", "arm"):
        cmd.add_argument("--"+key, action="append", dest=key+"s", required=True)
    for key in ("workers", "timeout", "reply-tokens", "trial-seconds"):
        cmd.add_argument("--"+key, type=int)
    cmd.add_argument("--baseline")
    add("show", "id")
    model_help = "Compare two different local models on matched graded trials."
    add("compare", "before", "id").add_argument("--models", action="store_true", help=model_help)
    add("export", "id")
    add("plan", "file")
    add("run", "file")
    for op in ("scan", "questions"):
        cmd = add(op, "url")
        for name in ("sample", "budget", "interval"):
            cmd.add_argument("--"+name, type=int)
        if op == "scan":
            cmd.add_argument("--baseline")
            cmd.add_argument("--reuse", action="store_true")
            cmd.add_argument("--dataset", dest="datasets", action="append", metavar="HANDLE[:ID,ID]",
                             help="Select a listed handle, optionally with resource IDs. Repeat for more datasets.")
        else:
            cmd.add_argument("--sample-seed", type=int, help="Repeatable question sample (0 = default, up to 999999)")
            cmd.add_argument("--per-template", type=int, help="Maximum questions per template (1–20, default 5)")
            cmd.add_argument("--origin-run", dest="originRun")
            cmd.add_argument("--use-selection", action="store_true", help="Use the exact targeted scan selection.")
            cmd.add_argument("--finding")
    cmd = add("trials", "source")
    cmd.description = ("Review --dry-run and pass --approve with data.approval. MCP requires this approval. "
                       "A model also requires --consent with that digest.")
    cmd.add_argument("--select", action="append", dest="selected")
    cmd.add_argument("--first", type=int)
    methods = cmd.add_mutually_exclusive_group()
    methods.add_argument("--condition", action="append", dest="conditions", choices=("fetch", "fetch-guided", "mcp"))
    methods.add_argument("--with-mcp", action="store_const", dest="conditions", const=["fetch", "fetch-guided", "mcp"],
                         help="compare Direct, Guided and registered MCP on the same questions")
    for key in ("model", "guidance", "baseline", "evidence"):
        cmd.add_argument("--"+key)
    for key in ("tokens", "seconds", "attempts", "interval", "budget"):
        cmd.add_argument("--"+key, type=int)
    guides = cmd.add_mutually_exclusive_group()
    guides.add_argument("--brief-scope-guide", dest="scope_guide", action="store_const", const="brief",
                        help="Add concise procurement rules to fetch only.")
    guides.add_argument("--scope-guide", action="store_true",
                      help="Explain registered procurement scopes. Add --aggregates to allow execution.")
    paging = cmd.add_mutually_exclusive_group()
    paging.add_argument("--retain-extrema", dest="page_guidance", action="store_const", const="retain",
                        default=False, help="Suggest the next offset and keeping the running minimum or maximum.")
    paging.add_argument("--fixed-pages", dest="page_guidance", action="store_const", const="fixed",
                        help="Send cumulative numeric pages of 100 rows without tools (101–300 rows)")
    paging.add_argument("--fixed-pages-retain", dest="page_guidance", action="store_const", const="fixed-retain",
                        help="Use fixed pages with a running minimum or maximum reminder")
    paging.add_argument("--minimal-count", dest="count_guidance", action="store_const", const="minimal",
                        default=False, help="Use count descriptions and exclude columns from MCP query_rows.")
    paging.add_argument("--count-guidance", action="store_true",
                        help="Explain how to request a total in MCP row-count trials.")
    paging.add_argument("--page-guidance", action="store_true",
                     help="Suggest the next offset on complete pages in local minimum and maximum trials.")
    for key in ("aggregates", "trace"):
        cmd.add_argument("--"+key, action="store_true")
    cmd = add("report", "id")
    cmd.add_argument("--baseline", default="")
    cmd.add_argument("--models", action="store_true", help=model_help)
    cmd.add_argument("--save", action="store_true")
    cmd.add_argument("--format", choices=("html", "markdown"), default="markdown")
    management.register(add)
    parsed = p.parse_args(remaining)
    if parsed.op in ("suitability","save-profile"):
        fields = ("format", "access", "age", "interval", "status", "subject", "area", "grain")
        parsed.requirements = {k:vars(parsed)[k] for k in fields if vars(parsed)[k] is not None}
        if parsed.op == "suitability" and parsed.profile is not None and parsed.requirements:
            raise Problem("Use --profile without inline requirements.")
    if parsed.op == "capabilities":
        parsed.operations = sorted(commands.choices)
    if parsed.op == "search-check":
        if ((parsed.verb != "list") != (parsed.id is not None)
                or (parsed.verb == "create") != (parsed.file is not None)
                or (parsed.verb == "run") != (parsed.stage is not None)
                or (parsed.verb != "run" and (shared.dry_run or shared.approve))
                or (parsed.brief and (parsed.verb != "compare" or not shared.out))
                or (parsed.verb == "remove") != (parsed.confirm is not None)
                or (parsed.observe_only and parsed.verb != "run")
                or shared.attach or shared.target or shared.consent or shared.import_check or shared.import_discovery):
            raise Problem("Use foreground search-check with the saved target. See search-check --help.")
    if parsed.op in REVIEWS:
        if parsed.brief and (shared.compact or not shared.out):
            raise Problem("Use --brief with --out and without --compact.")
        if (parsed.brief or shared.compact) and parsed.file is None:
            raise Problem("Supply completed evidence for a decision.")
    if shared.compact and (shared.dry_run or parsed.op not in COMPACT):
        raise Problem("Use --compact with list, show, compare, watch, metadata-plan, summary-plan or a launch without --dry-run.")
    if shared.detach and (not shared.attach or parsed.op not in (*LAUNCH, "repeat", "run", "evaluate", "rebaseline")):
        raise Problem("Detach requires one attached job.")
    vars(parsed).update(vars(shared))
    if not parsed.request_id:
        parsed.request_id = secrets.token_hex(16)
    if not re.fullmatch("[a-f0-9]{32}", parsed.request_id):
        raise Problem("Use a 32-character lowercase hex request ID.")
    return parsed


def load(text):
    return json.loads(text, object_pairs_hook=unique, parse_constant=reject_constant)


def read_input(name):
    with (sys.stdin.buffer if name == "-" else open(name, "rb")) as stream:
        data = stream.read(65537)
    if len(data) > 65536:
        raise Problem("Input exceeds 64 KiB.")
    return data.decode("utf-8")


def study(api, a):
    if a.op in ("run", "plan"):
        return load(a.data)
    if a.op == "repeat":
        row = api.w.lookup(a.id)
        plan = studies.export(api.w, a.id)
        step = plan["steps"][0]
        if step["op"] != "questions" and row["state"] == "finished":
            step["baseline"] = a.id
            if step["op"] == "scan" and (row.get("selection") or {}).get("targeted"):
                step.pop("datasets", None)
                step["reuse"] = True
        if a.cell is not None:
            rows = (row["view"] or {}).get("rows", [])
            if step["op"] != "discover" or not 1 <= a.cell <= len(rows):
                raise Problem("Select a recorded Discovery row.")
            for key in ("model", "site", "case", "arm"):
                step[key+"s"] = [rows[a.cell-1][key]]
        for key in ("workers", "timeout", "reply_tokens", "trial_seconds"):
            if getattr(a, key) is not None:
                step[key] = getattr(a, key)
        return plan
    if a.op == "discover" and a.cases == ["all"]:
        a.cases = list(discovery.SCENARIOS)
    args = {k: v for k, v in vars(a).items() if k in studies.DEFAULTS[a.op] and v is not None}
    if a.op == "find-source":
        args["digest"] = api.w.lookup(a.source).get("selectionDigest", "")
    if a.op == "trials":
        if args.get("page_guidance") in ("fixed", "fixed-retain"):
            if a.conditions:
                raise Problem("Fixed pages run without tools. Omit access methods.")
            args["conditions"] = ["alone"]
        if a.first is not None and a.selected:
            raise Problem("Choose IDs or a count.")
        if not a.selected:
            args["selected"] = a.first if a.first is not None else 1
        source = api.w.lookup(a.source)
        if source.get("kind") != "questions":
            raise Problem("Choose a saved question set.")
        args["digest"] = source["digest"]
    return studies.recipe(dict(op=a.op, **args))


def wait_for(api, key, emit, cursor=None):
    while True:
        data = api.read(key, cursor=cursor)
        if "run" in data:
            r = data["run"]
            cursor = r["seq"]
            view = r.get("view") or {}
            emit(dict(id=key, state=r["state"], seq=cursor, elapsed=r.get("elapsed"),
                      recorded=len(view.get("rows", [])), running=view.get("running", []), activity=r.get("activity", "")))
            if r["state"] not in ACTIVE:
                return r
        elif data["state"] not in ACTIVE:
            return api.read(key)["run"]
        time.sleep(.15)


def launch(api, a, emit):
    w = api.w
    plan = study(api, a)
    target = getattr(a, "url", None) or a.target or ""
    if a.op == "repeat":
        target = w.lookup(a.id)["settings"]["url"]
    with w.lock:
        preview = studies.validate(w, plan, target)
    if a.op == "plan" or a.dry_run:
        return preview
    if a.approve != preview["approval"] and any("mcp" in bound for bound in preview["bounds"]):
        raise Problem("Review MCP operations and limits with --dry-run and pass --approve with the current digest.")
    if (a.op == "run" or a.approve is not None) and a.approve != preview["approval"]:
        raise Problem("Review the plan and pass --approve with its current approval digest.")
    if preview["recipients"] and a.consent != preview["approval"]:
        raise Problem("Review --dry-run and pass --consent with the current approval digest.")
    if a.detach and (not a.attach or len(preview["steps"]) != 1):
        raise Problem("Detach one job at a time with --attach.")
    ids, history = {}, []
    for i, step in enumerate(preview["steps"]):
        args = step.copy()
        op = args.pop("op")
        if op == "questions" and args.get("originRun") == "@scan":
            args["originRun"] = ids["scan"]
        if op in ("discover", "procurement", "find-source"):
            args["consent"] = bool(a.consent)
        if op == "trials":
            args.pop("digest")
            if "mcp" in args["conditions"]:
                args["mcp_review"] = next(b["mcp"] for b in preview["bounds"] if b["step"] == i+1)
            if args["source"] == "@questions":
                args["source"] = ids["questions"]
                questions = w.lookup(args["source"])["view"]["questions"]
                args["selected"] = [x["id"] for x in questions[:args["selected"]]]
            args["consent"] = bool(a.consent)
        nonce = a.request_id if not i else studies.digest([a.request_id, i])[:32]
        key = api.actions[LAUNCH[op]](nonce=nonce, **args)["id"]
        ids[op] = key
        emit(dict(id=key, state="submitted", step=i+1))
        if a.detach:
            return dict(id=key, state=api.w.lookup(key)["state"])
        row = wait_for(api, key, emit)
        if row.get("diagnostic"):
            history.append(dict(op=op, id=key, state="blocked"))
            return dict(id=key, state="blocked", diagnostic=row["diagnostic"], steps=history, run=row)
        history.append(dict(op=op, id=key, state=row["state"]))
        if row["state"] != "finished":
            break
    return dict(id=key, state=row["state"], steps=history, run=row)


def execute(api, a, emit):
    if a.op == "search-check":
        from . import search_check
        if a.verb == "create":
            return search_check.create(api.w,a.id,read_input(a.file))
        if a.verb == "run":
            return search_check.run(api.w,a)
        if a.verb == "remove":
            return search_check.remove(api.w,a.id,a.confirm)
        data = search_check.read(api.w,a.id)
        return dict(content=search_check.brief(data)) if a.brief else data
    if a.op in REVIEWS and (a.compact or a.brief):
        diagnosis = dispatch(api, a, emit)["diagnosis"]
        if a.brief:
            return dict(content=diagnosis["html"])
        return dict(diagnosis={k:v for k,v in diagnosis.items() if k not in ("html","reference")})
    if not a.compact:
        return dispatch(api, a, emit)
    def progress(data):
        emit(compact.pick(data, "id", "state", "step", "seq", "elapsed", "recorded"))
    return compact.result(dispatch(api, a, progress))


def evaluate(api, a, emit):
    if a.target or a.dry_run and a.detach:
        raise Problem("Use the saved target and preview before detaching.")
    fresh = a.op == "rebaseline"
    binding = dict(purpose=a.purpose) if fresh else dict(slot=a.slot, skip=a.skip_earlier)
    if a.dry_run:
        action = "baselinePlan" if fresh else "evaluationPlan"
        return api.actions[action](id=a.id, nonce=a.request_id, **binding)
    action = "runBaseline" if fresh else "runEvaluation"
    result = api.actions[action](id=a.id, nonce=a.request_id, approval=a.approve, consent=a.consent, **binding)
    key = result["id"]
    emit(dict(id=key, state="submitted", step=1))
    if a.detach:
        return dict(result, state=api.w.lookup(key)["state"])
    row = wait_for(api, key, emit)
    if fresh:
        return dict(result, state=row["state"], run=row)
    data = api.read(key, result["baseline"])
    return dict(result, state=row["state"], run=row, delta=data["delta"])


def dispatch(api, a, emit):
    if a.op == "evaluations":
        data = api.index()
        return dict(evaluations=data["evaluations"],
                    reports=[r for r in data["reports"] if r.get("check", {}).get("retired") is False])
    if a.op == "plan-comparison":
        return api.actions["saveComparison"](a.id, a.change, a.before, a.restored, a.min_coverage, a.max_losses)
    if a.op == "planned-decision":
        return api.planned(a.id, a.save)
    if a.op == "save-evaluation":
        return api.actions["saveEvaluation"](baseline=a.baseline, name=a.name)
    if a.op == "retire-evaluation":
        return api.actions["retireEvaluation"](id=a.id, confirm=a.confirm)
    if a.op == "profiles":
        return api.actions["profiles"]()
    if a.op == "delete-profile":
        return api.actions["deleteProfile"](id=a.id, confirm=a.confirm)
    if a.op == "save-profile":
        return api.actions["saveProfile"](name=a.name, requirements=a.requirements)
    if a.op == "summary-plan":
        if (a.file is None) == (a.dataset is None) or (a.file is None) != (a.data is None):
            raise Problem("Supply a dataset for a template or a completed evidence file.")
        return api.summary_plan(a.id, dataset=a.dataset, file=a.data)
    if a.op == "metadata-plan":
        evidence = load(a.data)
        return api.metadata_plan(a.id, evidence)
    if a.op == "suitability":
        return api.suitability(a.id, a.requirements or None, a.dataset, a.save, a.baseline, a.profile)
    if a.op == "performance":
        return api.performance(a.repeat, a.scan, a.profile, a.save)
    if a.op == "decision":
        return api.decision(a.edited, a.control, a.restored, a.change, a.min_coverage, a.max_losses, a.save)
    if a.op == "intervention":
        return api.intervention(a.edited, a.control, a.restored, a.change, a.save)
    if a.op == "variation":
        return api.variation(a.repeats, a.save)
    if a.op == "regression":
        return dict(api.regression(a.id, a.min_coverage, a.max_losses, a.save), gate=a.gate)
    if a.op in ("evaluate", "rebaseline"):
        return evaluate(api, a, emit)
    if a.op == "stop":
        with api.w.lock:
            api.w.stop(a.id)
            if api.w.draft and api.w.draft.id == a.id:
                return dict(id=a.id, state="stopping" if api.w.active == a.id else api.w.draft.state["state"])
            return dict(id=a.id, state=api.w.lookup(a.id)["state"])
    if a.op == "watch":
        if a.cursor is not None and not 0 <= a.cursor <= api.w.lookup(a.id)["seq"]:
            raise Problem("Cursor is outside the recorded sequence.")
        row = wait_for(api, a.id, emit, a.cursor)
        if row.get("diagnostic"):
            return dict(state="blocked", diagnostic=row["diagnostic"], id=a.id, run=row)
        return dict(state=row["state"], id=a.id, run=row)
    if a.op in LAUNCH or a.op in ("plan", "run", "repeat"):
        return launch(api, a, emit)
    if a.op == "capabilities":
        from . import annual, annual_observations, diagnosis, metadata, observations, search_check
        data = api.index()
        return dict(version=__version__, models=data["models"], local=data["sites"], discovery=data["discovery"],
                    procurement=data["procurement"], mcp=data["mcp"],
                    metadataReviews=["description-test/1","vocabulary-test/1"], publisherDraft=metadata.DRAFT,
                    nativeObservations=observations.FORMAT, annualSummary=annual.FORMAT,
                    annualObservations=annual_observations.VERSION, publisherDiagnosis=diagnosis.VERSION, searchCheck=search_check.VERSION,
                    sourceMethods=["text","structured"], study=studies.FORMAT, operations=a.operations, defaults=studies.DEFAULTS,
                    specialists=data["specialists"], changes=data["changes"],
                    endpoint=experiments.BASE, evidence=["off", *shown.GRANT_MODES],
                    templates=sorted(questions.CUSTOM), bulk=imports.FORMAT, grading=grading.FORMAT)
    if a.op == "list":
        data = api.index()
        if a.kind:
            result = compact.pick(data, "active", "building")
            if a.kind == "report":
                return dict(result, reports=data["reports"])
            return dict(result, runs=[r for r in data["runs"] if r["kind"] == a.kind])
        return data
    if a.op == "show":
        return api.read(a.id)
    if a.op == "compare":
        if a.before == a.id:
            raise Problem("Select two distinct runs.")
        return api.read(a.id, a.before, models=a.models)
    if a.op == "export":
        return api.study_plan(id=a.id)
    if a.op == "impact":
        result = api.source_impact(a.data, a.save)
        output = {"assessment":result["assessment"]} if a.format=="json" else {"content":result[a.format]}
        if a.save:
            output["report_id"] = result["report_id"]
        return output
    if a.op == "report":
        if a.baseline == a.id:
            raise Problem("Select two distinct runs.")
        result = api.preview(a.id, a.baseline, a.save, models=a.models)
        if a.save:
            result.update(api.report(result["id"]))
        return dict(id=a.id, report_id=result.get("id"), content=result[a.format])
    return management.execute(api, a, emit)


def resource(a):
    if a.op == "starter":
        from .starter import starter
        if a.target is not None:
            raise Problem("The synthetic example has a fixed site. Use workspace scan for an authorized portal.")
        if a.format == "html" and a.stage != "after":
            raise Problem("Use --stage after to export the comparison.")
        result = starter(a.stage)
        report = result.pop("html", None)
        if a.format == "html":
            return dict(synthetic=True, content=report)
        return result
    if a.op == "guide":
        return dict(content=files(__package__).joinpath("guide.md").read_text(encoding="utf-8"))
    if a.op == "skill":
        return dict(content=files(__package__).joinpath("operate-portalscope", "SKILL.md").read_text(encoding="utf-8"))
    if a.kind == "study":
        return dict(plan=studies.recipe(dict(op="scan"), dict(op="questions", originRun="@scan"),
                                        dict(op="trials", selected=2)))
    if a.kind == "import":
        return dict(format=imports.FORMAT, questions=[dict(table="TABLE_ID", operation="row-count",
                                                            question="How many records are listed?")])
    return dict(format=grading.FORMAT, questions=[
        dict(table="TABLE_ID", kind="manual", question="What does each record represent?"),
        dict(table="TABLE_ID", kind="number", question="How many awards are listed?", answer="202",
             author="Example team", source="Example ledger", reviewed="2026-12-18")])


def local(a, emit):
    sites = allowed_sites(a.local, 0)
    from . import local_mcp
    w = Workspace(a.workspace, sites, a.import_check, a.ca_file, models=a.agent_model, discovery_root=a.import_discovery,
                  mcp=local_mcp.register(a, sites))
    try:
        if a.op == "worker":
            from .owner import listen
            with listen(Actions(w)):
                print(json.dumps(dict(protocol=PROTOCOL, event="ready", operation="worker")), flush=True)
                while True:
                    time.sleep(3600)
        return execute(Actions(w), a, emit)
    finally:
        w.close()


@contextmanager
def destination_file(path):
    """Reserve a fresh output before launch. On failure remove only our own file."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    identity = os.fstat(fd)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as stream:
            yield stream
    except BaseException:
        try:
            if os.path.samestat(identity, os.lstat(path)):
                os.unlink(path)
        except OSError:
            pass
        raise


def output_receipt(op, result):
    """Return only public bookkeeping after the private result has been written."""
    if op == "regression":
        return compact.pick(result, "id", "report_id", "decision", "gate")
    receipt = compact.pick(result, "id", "state", "report_id", "synthetic")
    if op == "run" and "state" in result and "steps" in result:
        receipt["steps"] = [compact.pick(step, "op", "id", "state") for step in result["steps"]]
    # Annual observation reviews also carry a diagnostic, including private rows.
    if (op in ("scan", "run", "repeat", "watch") and result.get("state") == "blocked"
            and result.get("diagnostic") == no_http_response()):
        receipt["diagnostic"] = no_http_response()
    return receipt


def main(argv):
    base = dict(protocol=PROTOCOL, operation="workspace")
    started = []

    def write(event, **fields):
        print(json.dumps(dict(base, event=event, **fields), allow_nan=False), flush=True)

    def progress(data):
        if data.get("state") == "submitted":
            started.append(data["id"])
        if a.jsonl:
            if a.out:
                data = compact.pick(data, "id", "state", "step", "seq", "elapsed", "recorded")
            write("progress", data=data)

    def failure(code, message, status=2):
        write("error", ok=False, code=code, error=message, started=started)
        return status

    try:
        a = options(argv)
        base.update(operation=a.op, request_id=a.request_id)
        if a.dry_run and a.op not in (*LAUNCH, "search-check", "repeat", "run", "plan", "evaluate", "rebaseline"):
            raise Problem("Use --dry-run with a launch command, run, repeat or plan.")
        if a.op in ("plan", "run", "grade", "import", "impact", "metadata-plan"):
            a.data = read_input(a.file)
        if a.op == "summary-plan":
            a.data = read_input(a.file) if a.file is not None else None
        with ExitStack() as stack:
            if a.out:
                destination = stack.enter_context(destination_file(a.out))
            if a.op in ("guide", "example", "skill", "starter"):
                result = resource(a)
            elif a.attach:
                from .owner import connect
                result = connect(a, argv, progress)
            else:
                result = local(a, progress)
            if a.out:
                content = result.pop("content", None)
                if content is None:
                    content = json.dumps(result.get("plan", result), indent=2, allow_nan=False)+"\n"
                destination.write(content)
                result = dict(output_receipt(a.op, result), written=True)
        ok = result.get("state") not in ("failed", "interrupted", "stopped", "invalid", "blocked") or (
            a.op == "stop" and result.get("state") == "stopped")
        if a.op == "regression" and a.gate:
            ok = result.get("decision") == "within-limits"
        write("result", ok=ok, data=result)
        return 0 if ok else 1
    except KeyboardInterrupt:
        if base.get("request_id") and a.attach:
            return failure("disconnected", "Client interrupted. Work may continue. Use workspace stop ID --attach on this store.", 130)
        return failure("interrupted", "Interrupted. Inspect the saved run before repeating.", 130)
    except Problem as e:
        if str(e) == "This workspace is in use.":
            return failure("busy", str(e), 3)
        return failure("invalid", str(e))
    except FileExistsError:
        return failure("exists", "Destination already exists.")
    except OSError:
        return failure("io", "Check input, destination and workspace permissions.")
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
        return failure("invalid", "Invalid input or incompatible recording.")
    except Exception:
        return failure("internal", "Workspace operation failed.", 1)

"""Command-line entry point."""

import argparse
import math
import os
import ssl
import sys

from . import __version__
from . import compare as compare_runs
from . import suggest as suggestions
from . import dcatus, jsonio, tracepage
from .checks.access import WAIVABLE
from .fetcher import PACING_FLOOR, Fetcher, Limits
from . import mcpstdio
from .mcpbroker import MAX_PROFILE_BYTES, SHIPPED, Profile, ProfileError, shipped
from .model import valid_key
from .netpolicy import UrlError, portal_url
from .redact import Redactor
from .results import OUTPUT_FILES, Results, load_schema, tally, validate
from .run import Options, Run
from .sample import DEFAULT_SEED, DEFAULT_SIZE, MAX_DISTRIBUTIONS, MAX_SAMPLE
from .tasks import commands as task_commands
from .tasks import questions as task_questions

MAX_RESULTS_BYTES = 20 * 1024 * 1024

USAGE_ERROR = ("portalscope: invalid arguments. Usage: portalscope check URL [options], "
               "portalscope questions URL [options], portalscope tasks URL --questions FILE --provider P --model M [options], portalscope aggregates PLATFORM, portalscope agent-paths [options], portalscope access RUN, portalscope compare RUN_A RUN_B, portalscope suggest RUN, portalscope trace RUN_DIR, or portalscope observe [--checks DIR] [--tasks DIR] --out FILE. Run portalscope check --help for the options.")


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse would echo the offending argument, which may be a URL with a credential.
        print(USAGE_ERROR, file=sys.stderr)
        raise SystemExit(2)


def build_parser():
    parser = _Parser(prog="portalscope", description="PortalScope · AI Agent Observatory. Test how AI agents find and use open data on DKAN and CKAN portals.")
    parser.add_argument("--version", action="version", version=f"PortalScope {__version__}")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("workspace", help="operate the Observatory without a browser")
    serve = commands.add_parser("serve", help="open a private loopback workspace for portal checks and agent tests")
    from .workspace import local_mcp
    local_mcp.options(serve)
    serve.add_argument("--attach-cli", action="store_true", help="enable private local workspace CLI attachment")
    serve.add_argument("--workspace", default="~/.portalscope/runs", help="private directory for checks and reports")
    serve.add_argument("--agent-model", action="append", default=[], metavar="NAME",
                       help="enable this local model at http://127.0.0.1:1234/v1 for explicit agent tests (repeatable)")
    serve.add_argument("--local", action="append", default=[], metavar="ORIGIN[=IP]", help="allow one exact local portal origin")
    serve.add_argument("--import-discovery", metavar="DIR", help="open a saved native grant study read-only")
    serve.add_argument("--import-check", action="append", default=[], metavar="DIR", help="register saved portal checks read-only")
    serve.add_argument("--port", type=int, default=0, help="loopback port (default automatic)")
    serve.add_argument("--ca-file", help="additional PEM authority for registered local sites only")
    repair = commands.add_parser("recover-format", help="reformat a verified grouped reply in local LM Studio without portal access")
    repair.add_argument("run", metavar="RUN", help="original single-question local grant recording with trace")
    repair.add_argument("--platform", required=True, choices=("dkan", "ckan"))
    repair.add_argument("--model", required=True, choices=("gemma", "gpt-oss"))
    repair.add_argument("--attempt", required=True, type=int, help="one-based original attempt")
    recover = commands.add_parser("recover-grants", help="retry one no-call grant attempt using local LM Studio")
    recover.add_argument("run", metavar="RUN", help="original single-question local grant recording with trace")
    recover.add_argument("--platform", required=True, choices=("dkan", "ckan"))
    recover.add_argument("--model", required=True, choices=("gemma", "gpt-oss"))
    recover.add_argument("--attempt", required=True, type=int, help="one-based original attempt")
    recover.add_argument("--ca-file", help="PEM authority for the local fixture")
    paths = commands.add_parser("agent-paths", help="measure aggregate choices in saved local grant trials")
    for setup, description in (("native", "fetch alone"), ("guided", "guided fetch"),
                               ("tools", "guided fetch plus named aggregate operations")):
        paths.add_argument("--" + setup, metavar="RUN", help="recording made with " + description)
    paths.add_argument("--require-evidence", action="store_true",
                       help="Return 1 if any scheduled grouped grant answer is held for review. Requires grouped questions.")
    paths.add_argument("--json", action="store_true", help="include the ordered calls and measurement details")
    paths.add_argument("--out", metavar="FILE", help="write a private Journey and Compare page without trace excerpts")
    inventory = commands.add_parser("aggregates", help="verify six native operations on a local FY 2025 grant fixture")
    inventory.add_argument("platform", choices=("dkan", "ckan"), help="local fixture, loopback only")
    inventory.add_argument("--ca-file", help="PEM authority for the local fixture")
    inventory.add_argument("--json", action="store_true", help="print the machine-readable inventory")
    check = commands.add_parser("check", help="run the checks against one portal")
    check.add_argument("url", help="the portal's home page URL")
    check.add_argument("--out", default="oac-results", help="directory for results.json, requests.jsonl and report.md")
    check.add_argument("--allow-origin", action="append", default=[], metavar="ORIGIN",
                       help="another origin the run may request (scheme://host[:port]); repeatable")
    check.add_argument("--allow-private", action="store_true",
                       help="allow loopback and private addresses and plain http (a local development site)")
    check.add_argument("--max-requests", type=int, default=60, help="request budget per origin (default 60)")
    check.add_argument("--interval", type=float, default=1.0, help="seconds between requests to one origin (default 1)")
    check.add_argument("--vantage", default="unspecified", help="a label for where this run was made from")
    check.add_argument("--platform", choices=("auto", "dkan", "ckan"), default="auto",
                       help="the portal's platform (default: detect it)")
    check.add_argument("--sample", type=int, default=DEFAULT_SIZE, metavar="N",
                       help=f"datasets to look at (default {DEFAULT_SIZE}; 1 to {MAX_SAMPLE})")
    check.add_argument("--seed", default=DEFAULT_SEED, help="text that fixes which datasets are sampled")
    check.add_argument("--same-sample", default=None, metavar="RESULTS_JSON",
                       help="look at the datasets an earlier run sampled (its results.json)")
    check.add_argument("--validate", action="store_true",
                       help="validate the datasets of /data.json against the schema of the DCAT-US version it declares "
                            "(1.1 or 3.0). Needs the validate extra: from a checkout, pip install '.[validate]'")
    check.add_argument("--mcp", default=None, metavar="ENDPOINT",
                       help="an MCP server's Streamable HTTP endpoint: its tools are listed, none is called")
    check.add_argument("--mcp-hide-path", action="store_true",
                       help="keep the MCP endpoint's path out of the results (for an endpoint whose path is a credential)")
    check.add_argument("--mcp-command", default=None, metavar="PROGRAM",
                       help="an MCP server to start and speak to over stdio: a program's name or absolute path. This runs "
                            "local code with your permissions. POSIX only; not with --mcp")
    check.add_argument("--mcp-arg", action="append", default=[], metavar="ARG",
                       help="one argument for --mcp-command, passed as given (repeat; write --mcp-arg=--flag for one that "
                            "starts with a dash). No shell reads it")
    check.add_argument("--mcp-env", action="append", default=[], metavar="NAME",
                       help="the name of one environment variable to pass to --mcp-command (repeat). The program otherwise "
                            "gets PATH, HOME, LANG, LC_ALL, LC_CTYPE, TZ and TMPDIR only")
    check.add_argument("--mcp-generation", default=None, choices=("auto", "handshake", "stateless"),
                       help="which generation of the protocol to speak to the MCP server: auto (default) asks the server "
                            "with one discovery request and falls back to the handshake; handshake (revisions 2025-03-26 "
                            "to 2025-11-25) and stateless (2026-07-28) speak one and never the other")
    check.add_argument("--test-disallowed-api", action="store_true",
                       help="make this run's API requests to the portal though its robots.txt disallows them (the robots.txt CKAN "
                            "ships disallows /api/). For a portal you operate, or with its operator's agreement. The findings about "
                            "robots.txt are unchanged; nothing else it says is waived, and a refusal still ends the run's requests")
    check.add_argument("--profile", default=None, metavar="NAME_OR_FILE",
                       help="a profile paired with the --mcp endpoint or --mcp-command: which of its tools may be called, "
                            "and how. The name of a shipped profile (" + ", ".join(SHIPPED) + "), or a JSON file; a file "
                            "with a shipped profile's name is given as ./NAME")
    check.add_argument("--ca-file", default=None, help="a PEM file of authorities to trust in addition to the system's")
    asked = commands.add_parser("questions", help="write questions about one portal, from its own data")
    asked.add_argument("url", help="the home page URL of the portal to ask about")
    asked.add_argument("--out", default="oac-questions", help="directory for questions.json and requests.jsonl")
    asked.add_argument("--allow-private", action="store_true", help="as for check")
    asked.add_argument("--max-requests", type=int, default=task_commands.QUESTIONS_BUDGET,
                       help=f"request budget (default {task_commands.QUESTIONS_BUDGET}): every table is read whole")
    asked.add_argument("--interval", type=float, default=1.0, help="as for check")
    asked.add_argument("--platform", choices=("auto", "dkan", "ckan"), default="auto", help="as for check")
    asked.add_argument("--sample", type=int, default=DEFAULT_SIZE, metavar="N", help="datasets to draw questions from")
    asked.add_argument("--seed", default=DEFAULT_SEED, help="text that fixes the datasets and the questions chosen")
    asked.add_argument("--per-template", type=int, default=task_questions.PER_TEMPLATE, metavar="N",
                       help=f"questions of each kind (default {task_questions.PER_TEMPLATE}; 1 to 20)")
    asked.add_argument("--ca-file", default=None, help="as for check")
    tasks = commands.add_parser("tasks", help="ask a model a file of questions about one portal, under several conditions")
    tasks.add_argument("url", help="the home page URL of the portal the questions are about")
    tasks.add_argument("--questions", required=True, metavar="FILE", help="a questions.json (from the questions command, or hand-written)")
    tasks.add_argument("--provider", required=True, help="anthropic, openai (any endpoint that speaks its chat API), or scripted")
    tasks.add_argument("--model", required=True, help="the model's name; for --provider scripted, a model script file")
    tasks.add_argument("--base-url", default=None, metavar="URL",
                       help="another address for the provider's API. No key is sent to it unless --model-key-env names one")
    tasks.add_argument("--model-local", action="store_true", help="allow a private or loopback address for the model (a local model)")
    tasks.add_argument("--model-key-env", default=None, metavar="NAME",
                       help="the environment variable that holds the model key (default: the provider's own, for its own address)")
    tasks.add_argument("--judge-model", default=None, metavar="NAME",
                       help="a model, on the same provider, to score answers to hand-written questions of kind text")
    tasks.add_argument("--answer-format", choices=("line", "json"), default="line",
                       help="Grouped counts only. Use an ordered ANSWER: line (default) or a JSON object keyed by category.")
    tasks.add_argument("--conditions", default=None,
                       help="which to run, comma-separated (default: alone, fetch and fetch-guided, and mcp when a server is named)")
    tasks.add_argument("--trials", type=int, default=1, metavar="N", help="attempts at each question in each condition (default 1; 1 to 10)")
    tasks.add_argument("--guidance", choices=("adapter", "portal"), default="adapter",
                       help="what fetch-guided is given: this tool's note on the platform's API, or the portal's own description of it")
    tasks.add_argument("--max-tokens", type=int, default=2_000_000, help="the run's token allowance, in and out together")
    tasks.add_argument("--reply-tokens", type=int, default=4096, metavar="N",
                       help="the most tokens one reply of the model may be (default 4096; 256 to 16384)")
    tasks.add_argument("--max-seconds", type=float, default=3600.0, help="the run's time")
    tasks.add_argument("--max-requests", type=int, default=task_commands.TASKS_BUDGET,
                       help=f"portal request budget (default {task_commands.TASKS_BUDGET})")
    tasks.add_argument("--interval", type=float, default=1.0, help="as for check")
    tasks.add_argument("--price-in", type=float, default=None, metavar="PER_MILLION",
                       help="with --price-out: prices per million tokens, for a spend estimate. This tool ships none")
    tasks.add_argument("--price-out", type=float, default=None, metavar="PER_MILLION", help="see --price-in")
    for flag, options in (("--mcp", {"default": None, "metavar": "ENDPOINT"}), ("--mcp-hide-path", {"action": "store_true"}),
                          ("--mcp-command", {"default": None, "metavar": "PROGRAM"}),
                          ("--mcp-arg", {"action": "append", "default": [], "metavar": "ARG"}),
                          ("--mcp-env", {"action": "append", "default": [], "metavar": "NAME"}),
                          ("--mcp-generation", {"default": None, "choices": ("auto", "handshake", "stateless")}),
                          ("--profile", {"default": None, "metavar": "NAME_OR_FILE"}), ("--allow-private", {"action": "store_true"}),
                          ("--platform", {"choices": ("auto", "dkan", "ckan"), "default": "auto"}),
                          ("--ca-file", {"default": None}), ("--vantage", {"default": "unspecified"})):
        tasks.add_argument(flag, help="as for check", **options)
    tasks.add_argument("--mcp-max-calls", type=int, default=task_commands.MCP_CALLS, metavar="N",
                       help=f"the most MCP tool calls the run may make (default {task_commands.MCP_CALLS}; "
                            f"up to {task_commands.MAX_MCP_CALLS})")
    tasks.add_argument("--mcp-max-requests", type=int, default=task_commands.MCP_REQUESTS, metavar="N",
                       help="the most requests written to the MCP server, calls, setup and teardown together "
                            f"(default {task_commands.MCP_REQUESTS}; up to {task_commands.MAX_MCP_REQUESTS})")
    tasks.add_argument("--track-data", metavar="FILE",
                       help="with --trace, measure rows and optional column values fitting the prepared preview")
    tasks.add_argument("--track-guidance", metavar="FILE",
                       help="with --trace, measure one public phrase or declare a control in a local JSON file")
    tasks.add_argument("--trace", action="store_true",
                       help="also write trace.jsonl: what the model was shown, what it replied and what its tool calls "
                            "returned, redacted and capped. It holds portal data and model text; without this option "
                            "none of that is written (requests.jsonl holds the addresses a model asked for)")
    tasks.add_argument("--out", default="oac-tasks", help="directory for results.json, requests.jsonl and report.md")
    access = commands.add_parser("access", help="compare access methods within one saved task run, offline")
    access.add_argument("run", help="task results.json or its directory")
    access.add_argument("--trace", action="store_true", help="read the matching private trace for delivery and changed-answer evidence")
    access.add_argument("--details", action="store_true",
                        help="include individual changed outcomes and, with --trace, preview counts and page offsets")
    access.add_argument("--json", action="store_true", help="emit the selected access comparison as JSON")
    compare = commands.add_parser("compare", help="compare two runs")
    compare.add_argument("run_a", help="the earlier run: its results.json, or the directory holding it")
    compare.add_argument("run_b", help="the later run")
    compare.add_argument("--common-with", action="append", default=[], metavar="RUN",
                         help="for task runs: count only the question-and-attempt pairs this run completed too (may be repeated, "
                              f"up to {compare_runs.MAX_ALSO} times). It must be comparable with the first run")
    suggest = commands.add_parser("suggest", help="draft robots.txt lines and an llms.txt from a check run, for its operator to edit")
    suggest.add_argument("run", help="a check run: its results.json, or the directory holding it")
    suggest.add_argument("--out", default="oac-suggest", help=f"directory for {suggestions.ROBOTS_DRAFT} and {suggestions.LLMS_DRAFT}")
    suggest.add_argument("--platform", choices=sorted(suggestions.ROUTES),
                         help="the portal's platform, for a run that could not detect it (with --base-path)")
    suggest.add_argument("--base-path", metavar="PATH",
                         help="the path the platform is installed under, / for the root of the host (with --platform)")
    observe = commands.add_parser("observe", allow_abbrev=False, help="present saved checks or agent tests offline")
    observe.add_argument("--checks", metavar="DIR", help="portal check results")
    observe.add_argument("--tasks", metavar="DIR", action="append", help="task results, or a baseline for each model")
    observe.add_argument("--after-tasks", metavar="DIR", action="append", help="changed run for each baseline, in order")
    observe.add_argument("--repeat-tasks", metavar="DIR", action="append", help="restored baseline for each model")
    observe.add_argument("--after-checks", metavar="DIR", help="changed portal checks")
    observe.add_argument("--repeat-checks", metavar="DIR", help="restored baseline checks")
    observe.add_argument("--change", choices=("column-guidance", "dataset-guidance", "llms-txt", "api-link", "other"),
                         help="one intended portal change for a comparison")
    observe.add_argument("--change-path", metavar="/PATH", help="count exact task fetches in included traces")
    observe.add_argument("--include-trace", action="store_true", help="include private task trace text and replay")
    observe.add_argument("--agent-paths", choices=("native", "guided", "tools"), help="grant setup for --tasks")
    observe.add_argument("--after-paths", choices=("native", "guided", "tools"), help="grant setup for --after-tasks")
    observe.add_argument("--grant-source", metavar="FILE", help="match the scripted grant demo to its synthetic snapshot")
    observe.add_argument("--quality-demo", action="store_true", help="synthetic answer quality and keyed counts pilot")
    observe.add_argument("--zero-demo", action="store_true",
                         help="standalone DKAN Digital Twin for Gemma’s zero grant counts")
    observe.add_argument("--minimum-demo", action="store_true",
                         help="standalone DKAN minimum Digital Twin with built-in synthetic data")
    observe.add_argument("--maximum-demo", action="store_true",
                         help="standalone CKAN maximum Digital Twin with built-in synthetic data")
    observe.add_argument("--out", metavar="FILE", required=True, help="new private HTML page")
    trace = commands.add_parser("trace", help="make one HTML page of a task run's trace (tasks --trace)")
    trace.add_argument("run", help="the directory of a task run made with --trace")
    trace.add_argument("--out", metavar="FILE", help="the page to write (default: trace.html in the run's directory)")
    return parser


def _profile(path):
    """The profile the operator paired with the endpoint: one shipped with this
    tool, when the value is exactly its name, else a file. Nothing of it is echoed."""
    if path in SHIPPED:
        try:
            data = shipped(path)
        except OSError:
            raise UrlError(f"--profile: the shipped profile {path} could not be read from this installation") from None
    else:
        try:
            with open(path, "rb") as handle:
                data = handle.read(MAX_PROFILE_BYTES + 1)
        except OSError:
            raise UrlError("--profile: the file could not be read, and the value is not the name of a shipped profile ("
                           + ", ".join(SHIPPED) + ")") from None
    try:
        return Profile.load(data)
    except ProfileError as exc:
        raise UrlError(f"--profile: {exc}") from None


def likely_requests(datasets: int) -> int:
    """About what a run asks of the portal's origin, where each dataset has one distribution: some twenty requests
    whatever the sample, and for each dataset its metadata, its page, a download and a datastore query or so.
    From runs on DKAN and CKAN portals; an estimate for a warning, not a limit."""
    return 20 + 4 * datasets


SAMPLE_SCHEMAS = ("0.2", "0.3", "0.4", "0.5")  # results a sample can be reused from


def _saved_sample(path) -> tuple:
    """The sample of an earlier run, from its results.json, and the path that run's portal was installed under
    ("" for a file written before that was recorded: such a run was of the root of its host)."""
    if os.path.isdir(path):
        path = os.path.join(path, "results.json")  # the directory a run wrote to, as compare takes it
    try:
        # Read as compare reads a results file: a path that is a pipe with no writer is an error, not a wait.
        document = jsonio.loads(compare_runs.read_file(path, MAX_RESULTS_BYTES), limit=MAX_RESULTS_BYTES)
    except OSError:
        raise UrlError("--same-sample: the file could not be read") from None
    return sample_options(document)


def sample_options(document) -> tuple:
    """Validate a frozen CLI or workspace baseline before reusing any key."""
    version = document.get("schema_version") if isinstance(document, dict) else None
    if not isinstance(version, str) or version not in SAMPLE_SCHEMAS or validate(document, load_schema(version)):
        raise UrlError("--same-sample: not a results.json of schema version " + " or ".join(SAMPLE_SCHEMAS))
    if document.get("tasks") is not None:
        raise UrlError("--same-sample: that file is a task run's, which samples nothing")
    sample = document["sample"]
    if not sample or not sample["datasets"]:
        raise UrlError("--same-sample: that run sampled no dataset")
    # A dataset whose distributions were never selected (its metadata was not read) is sampled afresh;
    # one that a replay could not read keeps the selection it was asked for, even an empty one.
    entries = [{"key": d["key"], "found": d["found"],
                "distributions": d["distributions"] if d["distributions_recorded"] else None}
               for d in sample["datasets"]]
    if len(entries) > MAX_SAMPLE or any(len(e["distributions"] or ()) > MAX_DISTRIBUTIONS for e in entries):
        raise UrlError("--same-sample: that file names more than a run samples")
    if not all(valid_key(e["key"]) and all(valid_key(k) for k in e["distributions"] or ()) for e in entries):
        raise UrlError("--same-sample: that run's sample holds an identifier this tool will not request")
    return entries, (document["platform"] or {}).get("base_path", "")


def main(argv=None) -> int:
    redactor = Redactor()

    def say(text, stream=sys.stdout):
        text = redactor.text(text, limit=1000)
        # Arguments can carry bytes that are not valid text; never fail while reporting.
        print(text.encode("utf-8", "replace").decode("utf-8"), file=stream)

    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "workspace":
        from .workspace.terminal import main as workspace_main
        return workspace_main(argv[1:])
    args = build_parser().parse_args(argv)
    if args.command == "serve":
        from .workspace.server import serve
        return serve(args)
    if args.command == "recover-format":
        import json
        from .tasks import format_recovery
        try:
            report = format_recovery.run(args.run, args.platform, args.model, args.attempt)
        except (OSError, ValueError, KeyError, TypeError, IndexError, RecursionError):
            say("portalscope: expected a matching local grant attempt with confirmed correct counts and invalid format", sys.stderr)
            return 2
        print(json.dumps(report, indent=2))
        return 0 if report["recovered"] else 1
    if args.command == "recover-grants":
        import json
        from . import aggregates
        from .tasks import recovery
        try:
            report = recovery.run(args.run, args.platform, args.model, args.attempt, args.ca_file)
        except aggregates.EvidenceError:
            say("portalscope: the local grant source could not be verified", sys.stderr)
            return 2
        except (OSError, ValueError, KeyError, TypeError, IndexError, RecursionError):
            say("portalscope: check the original no-call grant attempt, model, fixture and certificate", sys.stderr)
            return 2
        print(json.dumps(report, indent=2))
        return 0 if report["recovered"] else 1
    if args.command == "agent-paths":
        from .tasks import paths
        try:
            report = paths.analyze({key: getattr(args, key) for key in paths.SETUPS if getattr(args, key) is not None})
            decisions = [r["decision"] for r in report["trials"] if "decision" in r]
            if args.require_evidence and not decisions:
                say("portalscope: --require-evidence needs grouped grant attempts", sys.stderr)
                return 2
            if args.out:
                from . import observatory
                tracepage.write(args.out, observatory.render({"operations": report}))
            print(paths.render(report, args.json))
        except FileExistsError:
            say("portalscope: choose a new --out file", sys.stderr)
            return 2
        except (OSError, ValueError, KeyError, TypeError, IndexError, RecursionError):
            say("portalscope: give matching local grant recordings with --native, --guided or --tools", sys.stderr)
            return 2
        return 1 if args.require_evidence and any(not d["accepted"] for d in decisions) else 0
    if args.command == "aggregates":
        from . import aggregates
        try:
            report = aggregates.run(args.platform, args.ca_file)
        except (OSError, ValueError):
            say("portalscope: could not configure the local fixture or its certificate", sys.stderr)
            return 2
        print(aggregates.render(report, args.json))
        return 0 if all(row["status"] == "verified" for row in report["operations"]) else 1
    if args.command == "access":
        import json
        from . import access, observatory
        try:
            view = observatory.project(task_dir=args.run, include_trace=args.trace)["tasks"]
        except Exception:  # No imported text or paths in diagnostics.
            say("portalscope: invalid task recording or mismatched trace", sys.stderr)
            return 2
        if view.get("accessUnavailable"):
            say("portalscope: check the trial schedule or use workspace show for manual grading", sys.stderr)
            return 2
        if "access" not in view:
            say("portalscope: need at least two requested methods from fetch, fetch-guided and mcp", sys.stderr)
            return 2
        summary = view["access"]
        if args.json:
            print(json.dumps(summary if args.details else access.counts_only(summary), indent=2))
        else:
            lines = access.inspect(summary) if args.details else access.describe(summary)
            print("\n".join(lines))
        return 0
    if args.command == "compare":
        try:
            if len(args.common_with) > compare_runs.MAX_ALSO:
                raise compare_runs.CompareError(f"--common-with may be given at most {compare_runs.MAX_ALSO} times")
            result = compare_runs.compare(compare_runs.load(args.run_a, "the first run"),
                                          compare_runs.load(args.run_b, "the second run"),
                                          also=[compare_runs.load(path, "a run named with --common-with") for path in args.common_with])
        except compare_runs.CompareError as exc:
            say(f"portalscope: {exc}", sys.stderr)
            return 2
        # Statuses and reasons come from fixed lists (the schema); ids and keys are free text.
        for line in compare_runs.render(result, clean=lambda value: redactor.text(value, limit=140)):
            print(line.encode("utf-8", "replace").decode("utf-8"))
        return 0
    if args.command == "suggest":
        try:
            files, notes = suggestions.drafts(suggestions.read(args.run), args.platform, args.base_path)
            if files:
                suggestions.write(args.out, files)
        except suggestions.SuggestError as exc:
            say(f"portalscope: {exc}", sys.stderr)
            return 2
        except FileExistsError as exc:
            say(f"portalscope: {exc}", sys.stderr)
            return 2
        except OSError:
            say("portalscope: the drafts could not be written", sys.stderr)
            return 2
        for note in notes:  # fixed sentences of this tool
            say(note)
        say(f"Wrote {' and '.join(files)} to {args.out}. They are drafts: read and edit them before anything is published."
            if files else "Nothing was drafted.")
        return 0
    if args.command == "observe":
        from . import observatory
        try:
            if args.quality_demo:
                from .tasks import quality
                if any(v is not None and v is not False for k, v in vars(args).items()
                       if k not in {"command", "out", "quality_demo"}):
                    raise tracepage.TraceError("--quality-demo only accepts --out")
                demo = quality.demo()
                tracepage.write(args.out, observatory.render({"qualityDemo": demo}))
                for line in quality.demo_lines(demo):
                    say(line)
                say(f"Wrote {args.out}. Synthetic answer quality demo.")
                return 0
            demo = next((k for k in ("minimum_demo", "maximum_demo", "zero_demo") if getattr(args, k)), None)
            if demo:
                if any(value is not None and value is not False for key, value in vars(args).items()
                       if key not in {"command", "out", demo}):
                    raise tracepage.TraceError(f"--{demo.replace('_', '-')} only accepts --out")
                if args.zero_demo:
                    page, label = observatory.zero_demo(), "DKAN zero awards"
                elif args.minimum_demo:
                    page, label = observatory.minimum_demo(), "DKAN minimum"
                else:
                    page, label = observatory.maximum_demo(), "CKAN maximum"
                tracepage.write(args.out, page)
                say(f"Wrote {args.out}. Built-in synthetic {label} demo.")
                return 0
            if args.include_trace:
                say("Private export. The trace can contain sensitive portal data and model answers.", sys.stderr)
            if args.agent_paths or args.after_paths:
                from .tasks import paths
                if (not args.include_trace or not args.agent_paths or len(args.tasks or []) != 1
                        or len(args.after_tasks or []) != int(bool(args.after_paths))
                        or args.after_paths == args.agent_paths
                        or any(v is not None for v in (args.change, args.change_path, args.grant_source, args.checks,
                                                       args.after_checks, args.repeat_checks, args.repeat_tasks))):
                    raise tracepage.TraceError("give --include-trace, --tasks and --agent-paths with an optional "
                                               "--after-tasks and different --after-paths setup")
                runs = {args.agent_paths: args.tasks[0]}
                if args.after_paths:
                    runs[args.after_paths] = args.after_tasks[0]
                replays = {}
                data = dict(operations=paths.analyze(runs, replays=replays), replays=replays)
            elif (args.change or args.after_tasks or args.repeat_tasks or args.after_checks or args.repeat_checks
                    or args.change_path is not None or len(args.tasks or []) > 1):
                from .observatory import comparison
                data = comparison.build(args)
            else:
                data = observatory.project(args.checks, args.tasks and args.tasks[0], args.include_trace, args.grant_source)
            tracepage.write(args.out, observatory.render(data))
        except (compare_runs.CompareError, tracepage.TraceError) as exc:
            say(f"portalscope: {exc}", sys.stderr)
            return 2
        except FileExistsError:
            say("portalscope: choose a new --out file", sys.stderr)
            return 2
        except OSError:
            say("portalscope: the page could not be written", sys.stderr)
            return 2
        except Exception:  # never echo input data or an exception from an imported file
            say("portalscope: invalid or incompatible Observatory inputs", sys.stderr)
            return 2
        if "operations" in data:
            for line in paths.render(data["operations"]).splitlines():
                say(line)
        if "comparison" in data:
            for line in comparison.lines(data["comparison"]):
                say(line)
        if args.grant_source is not None:
            say(observatory.twin.summary(data["tasks"]["twin"]))
        for total in data.get("tasks", {}).get("totals", []):
            say(observatory.guidance.summary(total))
        for line in observatory.data_visibility.lines(data.get("tasks")):
            say(line)
        say(f"Wrote {args.out}. Treat this file as private.")
        return 0
    if args.command == "trace":
        out = args.out or os.path.join(args.run, tracepage.PAGE)
        try:
            page = tracepage.render(tracepage.read(args.run))
            tracepage.write(out, page)
        except tracepage.TraceError as exc:
            say(f"portalscope: {exc}", sys.stderr)
            return 2
        except FileExistsError:
            say("portalscope: the page's file is already there; choose another --out or remove it", sys.stderr)
            return 2
        except OSError:
            say("portalscope: the page could not be written", sys.stderr)
            return 2
        except Exception:  # files someone handed over: whatever else they hold, no traceback and no page
            say("portalscope: the run's files are not ones a page can be made of", sys.stderr)
            return 2
        say(f"Wrote {out}. It holds portal data and model text: share it as you would the data.")
        return 0
    if args.command not in ("check", "questions", "tasks"):
        print(USAGE_ERROR, file=sys.stderr)
        return 2
    try:
        portal_url(args.url)  # before a file is opened or a variable read: a URL that is refused costs nothing
        if args.command == "questions":
            return task_commands.questions(args, say, redactor)
        if args.command == "tasks":
            return task_commands.tasks(args, say, redactor, _profile)
        if not 1 <= args.max_requests <= 1000:
            raise UrlError("--max-requests must be between 1 and 1000")
        if not math.isfinite(args.interval) or args.interval < 0 or args.interval > 3600:
            raise UrlError("--interval must be a number of seconds between 0 and 3600")
        if not 1 <= args.sample <= MAX_SAMPLE:
            raise UrlError(f"--sample must be between 1 and {MAX_SAMPLE}")
        if not 0 < len(args.seed) <= 100:
            raise UrlError("--seed must be 1 to 100 characters")
        if args.validate:
            try:
                dcatus.library()
            except dcatus.Unavailable as error:
                raise UrlError(str(error)) from None
        if args.mcp_hide_path and args.mcp is None:
            raise UrlError("--mcp-hide-path needs --mcp")
        if args.mcp is not None and args.mcp_command is not None:
            raise UrlError("--mcp and --mcp-command exclude each other: one MCP server is checked in a run")
        if (args.mcp_arg or args.mcp_env) and args.mcp_command is None:
            raise UrlError("--mcp-arg and --mcp-env need --mcp-command")
        if args.profile is not None and args.mcp is None and args.mcp_command is None:
            raise UrlError("--profile needs --mcp or --mcp-command: a profile is paired with one server")
        command = None
        if args.mcp_command is not None:
            try:
                command = mcpstdio.command(args.mcp_command, args.mcp_arg, args.mcp_env)
            except mcpstdio.CommandError as error:
                raise UrlError(str(error)) from None
        profile = _profile(args.profile) if args.profile is not None else None
        saved, saved_base_path = _saved_sample(args.same_sample) if args.same_sample else (None, "")
        if any(os.path.lexists(os.path.join(args.out, name)) for name in OUTPUT_FILES):
            raise UrlError("the output directory already holds results; choose another --out or remove them")
        try:
            fetcher = Fetcher(
                args.url, allow_origins=args.allow_origin, allow_private=args.allow_private,
                limits=Limits(max_requests=args.max_requests, min_interval=args.interval),
                redactor=redactor, ca_file=args.ca_file, mcp_endpoint=args.mcp, mcp_hide_path=args.mcp_hide_path, mcp_profile=profile,
                mcp_command=command, mcp_generation=args.mcp_generation,
                robots_waived=WAIVABLE if args.test_disallowed_api else (),
            )
        except (OSError, ssl.SSLError):
            raise UrlError("the --ca-file could not be read as PEM certificates") from None
        # Find an unusable output directory now, not after the requests have been made.
        try:
            os.makedirs(args.out, exist_ok=True)
        except OSError:
            raise UrlError("--out cannot be created as a directory") from None
        if not os.access(args.out, os.W_OK | os.X_OK):
            raise UrlError("--out is not a writable directory")
        results = Results(fetcher, target=args.url, vantage=args.vantage)
        origins = ", ".join(sorted(str(origin) for origin in fetcher.allowed))
        if args.mcp is not None:
            origins += f", and to the MCP endpoint on {fetcher.mcp_identity()['origin']}"
        if command is not None:
            origins += ", and one local program started as an MCP server"
        pace = f"{args.interval:g} s" if args.interval >= PACING_FLOOR else (
            f"{args.interval:g} s to a loopback address, {PACING_FLOOR:g} s to any other")
        say(f"Up to {fetcher.upper_bound()} requests to {origins}, at most one every {pace} per origin.")
        if args.test_disallowed_api:
            say("robots.txt will not stop this run's API requests to the portal (--test-disallowed-api). Use it on a portal "
                "you operate, or with its operator's agreement.")
        datasets = len(saved) if saved is not None else args.sample
        if likely_requests(datasets) > args.max_requests:
            say(f"A sample of {datasets} datasets usually needs about {likely_requests(datasets)} requests to the portal, and more "
                f"where datasets have several distributions. --max-requests is {args.max_requests}: checks may go untested. "
                + ("Raise --max-requests or lower --sample." if saved is None and likely_requests(1) <= args.max_requests
                   else "Raise --max-requests."))
        sys.stdout.flush()  # what the run will ask is read before it asks, through a pipe too
        Run(fetcher, results, args.url, Options(platform=args.platform, sample_size=args.sample, seed=args.seed,
                                                saved_sample=saved, saved_base_path=saved_base_path,
                                                validate=args.validate)).run()
        document = results.write(args.out)
        # By layer, as report.md has them: access.robots-api is judged last and reads with the other access lines.
        for finding in sorted(document["findings"], key=lambda finding: finding["layer"]):
            reason = f" ({finding['reason']})" if finding["reason"] else ""
            why = "" if finding["status"] == "pass" else f": {finding['summary']}"
            say(f"{finding['id']}: {finding['status']}{reason}{why}")
        say(tally(document))
        for origin, state in document["origins"].items():
            if state["min_interval_seconds"] is not None and state["min_interval_seconds"] > args.interval:
                asked = state.get("crawl_delay_seconds")
                why = ("its robots.txt asks for a crawl delay" if asked is not None and asked >= state["min_interval_seconds"]
                       or asked is not None and state["min_interval_seconds"] > PACING_FLOOR else "its address is not loopback")
                say(f"Requests to {origin} were paced at {state['min_interval_seconds']:g} s, not {args.interval:g} s: {why}.")
        if document["run"]["requests_sent"] == 0:
            say("Nothing was requested: see the access.home line above for the reason.")
        if saved is not None and (args.seed != DEFAULT_SEED or args.sample != DEFAULT_SIZE):
            say("--seed and --sample were ignored: --same-sample fixes the sample.")
        say(f"Wrote results.json, requests.jsonl and report.md to {args.out}")
        return 0
    except UrlError as exc:
        say(f"portalscope: {exc}", sys.stderr)
        return 2
    except KeyboardInterrupt:
        say("portalscope: interrupted", sys.stderr)
        return 130
    except Exception as exc:  # the last line of defence: never print an unredacted traceback
        say(f"portalscope: failed: {redactor.exception(exc)}", sys.stderr)
        return 1

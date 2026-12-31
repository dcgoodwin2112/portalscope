"""Versioned, non-authorizing study recipes shared by the terminal and dashboard."""
import hashlib
import json

from .. import __version__
from .. import netpolicy
from ..tasks import providers, questions, solver
from . import experiments, selection, source_choice
from .engine import Problem, Settings, scan_diagnostic, target_url

FORMAT = "portalscope/study/1"
SCANS = dict(sample=5, budget=60, interval=1, baseline="", reuse=False, datasets=None)
# Keep the historical definition of a named evaluation stable, including
# serialized inactive settings. They are absent from new recipes and capability listings.
INACTIVE = dict(aggregates=False, scope_guide=False, evidence="off")
TRIAL_DEFAULTS = dict(source="@questions", selected=1, model="scripted", conditions=["fetch", "fetch-guided"],
              attempts=1, guidance="adapter", budget=120, interval=1, tokens=100000, seconds=600, trace=False,
              baseline="", digest="")
TRIALS = TRIAL_DEFAULTS | INACTIVE
DEFAULTS = {"find-source": source_choice.DEFAULTS, "scan": SCANS, "questions": dict(sample=5, budget=120, interval=1, originRun="", finding="",
                                          per_template=questions.PER_TEMPLATE, sample_seed=0, use_selection=False),
            "trials": dict(TRIAL_DEFAULTS, page_guidance=False, count_guidance=False)}


def recipe(*steps):
    return {"format": FORMAT, "steps": list(steps)}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def export(w, id):
    row = w.lookup(id)
    kind = row.get("kind", "check")
    op = {"source": "find-source", "check": "scan", "questions": "questions", "agent": "trials"}.get(kind)
    if op is None:
        raise Problem("This saved run is read-only. Use show, compare or report.")
    settings = row["settings"]
    if kind == "agent":
        experiments.require_current_trial(settings)
    if kind == "questions" and "parent" in settings:
        raise Problem("Use the saved question revision as a trial source.")
    step = {k: settings[k] for k in DEFAULTS[op] if k in settings}
    if op == "trials":
        step["digest"] = w.lookup(step["source"])["digest"]
    return recipe(dict(op=op, **step))


def check_operations(plan):
    """Check the whole recipe before opening a workspace or resolving a grant."""
    if (type(plan) is not dict or set(plan) != {"format", "steps"} or plan["format"] != FORMAT
            or type(plan["steps"]) is not list or not 1 <= len(plan["steps"]) <= 8):
        raise Problem("Expected a portalscope/study/1 plan with 1–8 steps.")
    for step in plan["steps"]:
        if type(step) is not dict or type(step.get("op")) is not str or step["op"] not in DEFAULTS:
            raise Problem("Unknown study operation.")
        if step["op"] == "trials":
            experiments.require_current_trial(step)
        allowed = DEFAULTS[step["op"]].keys() | {"op"}
        if step["op"] == "trials":
            allowed.update(INACTIVE)
        if set(step) - allowed:
            raise Problem("Unsupported study field. Grants and consent must be supplied separately.")


def validate(w, plan, target=""):
    """Resolve grants locally. This never starts a job, reveals a key or calls a provider."""
    check_operations(plan)
    steps, recipients, bounds = [], set(), []
    limits = solver.Limits()
    addresses = set()
    seen = set()
    changes = []
    targeted_size = 0
    for step in plan["steps"]:
        op = step["op"]
        if op == "trials":
            step = {k: v for k, v in step.items() if k not in INACTIVE}
        if any(value is None for value in step.values()):
            raise Problem("Omit unused study fields instead of supplying null.")
        s = DEFAULTS[op] | step
        if op in ("scan", "questions"):
            if op in seen:
                raise Problem("Use one scan and one question generation step per study.")
            if op == "scan" and "datasets" in step:
                if "sample" not in step:
                    del s["sample"]
                selection.configure(s, step["datasets"])
                targeted_size = s["sample"]
            s["url"] = Settings(target, s["sample"], s["budget"], s["interval"]).validated(w.sites).url
            if op == "scan":
                Settings(target, s["sample"], s["budget"], s["interval"], s["baseline"], s["reuse"]).validated(w.sites)
            else:
                if not experiments.validate_seed(s["sample_seed"]):
                    del s["sample_seed"]  # keep default plans byte-compatible
                if experiments.template_limit(s["per_template"]) == questions.PER_TEMPLATE:
                    del s["per_template"]  # preserve existing plan digests for the default
                origin = s["originRun"]
                if type(s["use_selection"]) is not bool:
                    raise Problem("Invalid question selection option.")
                if s["use_selection"]:
                    if not origin or s.get("sample_seed"):
                        raise Problem("Use a targeted source scan without a sample seed.")
                    if origin == "@scan":
                        if not targeted_size:
                            raise Problem("Use a targeted scan before generating targeted questions.")
                        s["sample"] = targeted_size
                    else:
                        s["sample"] = len(selection.pin(w.lookup(origin))["items"])
                if origin == "@scan" and "scan" in seen:
                    if s["finding"]:
                        raise Problem("Bind a finding to a finished check.")
                elif origin:
                    prior = w.lookup(origin)
                    if issue := scan_diagnostic(prior):
                        raise Problem(issue["message"])
                    if (prior.get("kind") or prior["state"] != "finished" or prior["settings"]["url"] != s["url"]
                            or s["finding"] and not any(x["id"] == s["finding"] for x in prior["view"]["rows"])):
                        raise Problem("Choose a matching finished source check.")
                elif origin != "" or s["finding"]:
                    raise Problem("A finding requires a source check.")
                if not isinstance(s["finding"], str):
                    raise Problem("Invalid finding.")
            addresses.add(s["url"])
        elif op == "find-source":
            opts = {k: s[k] for k in source_choice.DEFAULTS}
            cfg = source_choice.settings(w, **opts)
            s["protocol"] = cfg["protocol"]
            address = cfg["url"]
            if target and address != target_url(target, w.sites):
                raise Problem("Source scan and requested portal differ.")
            addresses.add(address)
            real = s["model"] != "scripted"
            if real:
                recipients.add(s["model"])
            bounds.append(dict(step=len(steps)+1, trials=1, maximum=False, trace=False, protocol=s["protocol"],
                               max_model_requests=3 if real else 0, max_turns_per_trial=3, reply_tokens=source_choice.TOKENS,
                               max_tool_calls_per_trial=2, call_seconds=60, model_seconds=source_choice.SECONDS, model=s["model"]))
        elif op == "trials":
            generated = s["source"] == "@questions"
            if generated:
                if "questions" not in seen or s["page_guidance"] or s["count_guidance"] or s["digest"]:
                    raise Problem("Generate questions first or use a pinned revision.")
                address = target_url(target, w.sites)
            else:
                row = w.lookup(s["source"])
                if (row.get("kind") != "questions" or row["state"] != "finished"
                        or s["digest"] != row["digest"]):
                    raise Problem("Choose an unchanged question revision and its digest.")
                address = target_url(row["settings"]["url"], w.sites)
                if target and address != target_url(target, w.sites):
                    raise Problem("The question set has a different target.")
                items, portal = experiments.load_set(w, row)
                available = [item.id for item in items]
            selected = s["selected"]
            if type(selected) is int and 1 <= selected <= 15:
                if not generated:
                    s["selected"] = available[:selected]
            elif generated or not isinstance(selected, list) or any(k not in available for k in selected):
                raise Problem("Select 1–15 questions by count or existing ID.")
            count = len(s["selected"]) if isinstance(s["selected"], list) else s["selected"]
            options = {k: s[k] for k in DEFAULTS["trials"] if k not in ("source", "digest")}
            if generated:
                options["selected"] = [str(i) for i in range(count)]
            experiments.validate_options(w, consent=True, **options)
            if not generated:
                chosen = experiments.validate_selection(w, items, portal, address, s["selected"], s["model"],
                                                        s["trace"], s["page_guidance"], s["count_guidance"])
            if generated and "mcp" in s["conditions"]:
                raise Problem("Review a saved question set before selecting MCP.")
            addresses.add(address)
            if s["model"] != "scripted":
                recipients.add(s["model"])
            trials = count*len(s["conditions"])*s["attempts"]
            requests = 0 if s["model"] == "scripted" else trials*limits.turns*(1+providers.RETRIES)
            bounds.append(dict(step=len(steps)+1, trials=trials, maximum=generated, model=s["model"],
                               trace=s["trace"], max_tool_calls_per_trial=limits.tool_calls,
                               max_turns_per_trial=limits.turns, reply_tokens=limits.max_tokens,
                               run_tokens=s["tokens"], run_seconds=s["seconds"], max_model_requests=requests))
            if "mcp" in s["conditions"]:
                bounds[-1]["mcp"] = experiments.local_mcp.review(w, address, portal, chosen, s["attempts"])
            if s["page_guidance"]:
                bounds[-1]["page_guidance"] = experiments.pagination.version(s["page_guidance"])
            if s["count_guidance"]:
                bounds[-1]["count_guidance"] = experiments.pagination.count_version(s["count_guidance"])
        if s.get("baseline"):
            old = w.lookup(s["baseline"])
            if (old["state"] != "finished" or old.get("kind", "check") !=
                    {"find-source": "source", "scan": "check", "trials": "agent"}[op]
                    or old["settings"]["url"] != (s["url"] if op == "scan" else address)):
                raise Problem("Choose a compatible finished baseline.")
            if op == "trials":
                experiments.require_current_trial(old["settings"])
            prior = DEFAULTS[op] | old["settings"]
            if op == "scan" and s["reuse"] and (old.get("selection") or {}).get("targeted"):
                targeted_size = s["sample"] = len(selection.pin(old)["items"])
                # A repeat pins the same resolved selection. Its transport fields
                # differ from an initial list of handles, but its cohort does not.
                prior.update(reuse=True, datasets=None)
            changes.append(dict(step=len(steps)+1, baseline=s["baseline"], fields={
                k: dict(before=prior[k], after=s[k]) for k in DEFAULTS[op]
                if k not in ("baseline", "digest") and prior[k] != s[k]}))
        if op == "trials":
            # The 0.13 approval includes these two constants, unlike the three in the named pin.
            s.update(aggregates=False, evidence="off")
        if op == "trials" and not s["count_guidance"]:
            del s["count_guidance"]
        if op == "trials" and not s["page_guidance"]:
            del s["page_guidance"]
        if op == "scan" and s["datasets"] is None:
            del s["datasets"]
        if op == "questions" and not s["use_selection"]:
            del s["use_selection"]
        steps.append(s)
        seen.add(op)
    grants = {}
    for url in sorted(addresses):
        grants[url] = w.sites.get(netpolicy.portal_url(url)[0], "public HTTPS")
    preview = dict(version=__version__, steps=steps, recipients=sorted(recipients), targets=grants,
                   changes=changes, bounds=bounds, endpoint=experiments.BASE if recipients else None)
    if w.ca_file and any(x != "public HTTPS" for x in grants.values()):
        with open(w.ca_file, "rb") as stream:
            preview["ca_digest"] = hashlib.file_digest(stream, "sha256").hexdigest()
    return dict(preview, approval=digest(preview))

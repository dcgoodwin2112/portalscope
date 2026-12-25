"""Versioned, non-authorizing study recipes shared by the terminal and dashboard."""
import hashlib
import json

from .. import __version__
from .. import netpolicy
from ..tasks import providers, solver
from . import discovery, experiments
from .engine import Problem, Settings, target_url

FORMAT = "portalscope/study/1"
SCANS = dict(sample=5, budget=60, interval=1, baseline="", reuse=False)
TRIALS = dict(source="@questions", selected=1, model="scripted", conditions=["fetch", "fetch-guided"],
              attempts=1, guidance="adapter", budget=120, interval=1, tokens=100000, seconds=600, trace=False,
              baseline="", aggregates=False, evidence="off", digest="")
DEFAULTS = {"scan": SCANS, "questions": dict(sample=5, budget=120, interval=1, originRun="", finding=""),
            "trials": TRIALS, "discover": dict(models=[], sites=[], cases=[], arms=[], workers=1,
                timeout=120, reply_tokens=discovery.study.DEFAULT_REPLY_TOKENS, trial_seconds=360, baseline="")}


def recipe(*steps):
    return {"format": FORMAT, "steps": list(steps)}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def export(w, id):
    row = w.lookup(id)
    kind = row.get("kind", "check")
    op = {"check": "scan", "questions": "questions", "agent": "trials", "discovery": "discover"}[kind]
    settings = row["settings"]
    if op == "discover":
        settings = dict(settings, reply_tokens=discovery.reply_limit(settings))
    if kind == "questions" and "parent" in settings:
        raise Problem("Use the saved question revision as a trial source.")
    step = {k: settings[k] for k in DEFAULTS[op] if k in settings}
    if op == "trials":
        step["digest"] = w.lookup(step["source"])["digest"]
    return recipe(dict(op=op, **step))


def validate(w, plan, target=""):
    """Resolve grants locally. This never starts a job, reveals a key or calls a provider."""
    if (type(plan) is not dict or set(plan) != {"format", "steps"} or plan["format"] != FORMAT
            or type(plan["steps"]) is not list or not 1 <= len(plan["steps"]) <= 8):
        raise Problem("Expected a portalscope/study/1 plan with 1–8 steps.")
    steps, recipients, bounds = [], set(), []
    limits = solver.Limits()
    addresses = set()
    seen = set()
    changes = []
    for step in plan["steps"]:
        if type(step) is not dict or step.get("op") not in DEFAULTS:
            raise Problem("Unknown study operation.")
        op = step["op"]
        if set(step) - {"op", *DEFAULTS[op]}:
            raise Problem("Unsupported study field. Grants and consent must be supplied separately.")
        if any(value is None for value in step.values()):
            raise Problem("Omit unused study fields instead of supplying null.")
        s = DEFAULTS[op] | step
        if op in ("scan", "questions"):
            if op in seen:
                raise Problem("Use one scan and one question generation step per study.")
            s["url"] = Settings(target, s["sample"], s["budget"], s["interval"]).validated(w.sites).url
            if op == "scan":
                Settings(target, s["sample"], s["budget"], s["interval"], s["baseline"], s["reuse"]).validated(w.sites)
            else:
                origin = s["originRun"]
                if origin == "@scan" and "scan" in seen:
                    if s["finding"]:
                        raise Problem("Bind a finding to a finished check.")
                elif origin:
                    prior = w.lookup(origin)
                    if (prior.get("kind") or prior["state"] != "finished" or prior["settings"]["url"] != s["url"]
                            or s["finding"] and not any(x["id"] == s["finding"] for x in prior["view"]["rows"])):
                        raise Problem("Choose a matching finished source check.")
                elif origin != "" or s["finding"]:
                    raise Problem("A finding requires a source check.")
                if not isinstance(s["finding"], str):
                    raise Problem("Invalid finding.")
            addresses.add(s["url"])
        elif op == "discover":
            cfg = discovery.settings(**{k: v for k, v in s.items() if k != "op"},
                                     options=discovery.capabilities(w))
            addresses.update(discovery.ORIGINS[site] for site in cfg["sites"])
            recipients.update(cfg["models"])
            trials = sum(1 for _ in discovery.jobs(cfg))
            bounds.append(dict(step=len(steps)+1, trials=trials, maximum=False, synthetic=True, trace=False,
                               tokens_per_trial=discovery.study.TRIAL_TOKENS, reply_tokens=s["reply_tokens"],
                               trial_seconds=s["trial_seconds"], call_seconds=s["timeout"],
                               max_model_requests=trials*limits.turns, max_tool_calls_per_trial=limits.tool_calls,
                               max_turns_per_trial=limits.turns))
        elif op == "trials":
            generated = s["source"] == "@questions"
            if generated:
                if "questions" not in seen or s["digest"] or s["aggregates"] or s["evidence"] != "off":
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
            options = {k: s[k] for k in TRIALS if k not in ("source", "digest")}
            if generated:
                options["selected"] = [str(i) for i in range(count)]
            experiments.validate_options(w, consent=True, **options)
            if not generated:
                experiments.validate_selection(w, items, portal, address, s["selected"], s["model"],
                                               s["trace"], s["evidence"], s["aggregates"])
            addresses.add(address)
            if s["model"] != "scripted":
                recipients.add(s["model"])
            trials = count*len(s["conditions"])*s["attempts"]
            requests = 0 if s["model"] == "scripted" else trials*limits.turns*(1+providers.RETRIES)
            bounds.append(dict(step=len(steps)+1, trials=trials, maximum=generated, model=s["model"],
                               trace=s["trace"], max_tool_calls_per_trial=limits.tool_calls,
                               max_turns_per_trial=limits.turns, reply_tokens=limits.max_tokens,
                               run_tokens=s["tokens"], run_seconds=s["seconds"], max_model_requests=requests))
        if s.get("baseline"):
            old = w.lookup(s["baseline"])
            if (old["state"] != "finished" or old.get("kind", "check") !=
                    {"scan": "check", "trials": "agent", "discover": "discovery"}[op]
                    or op != "discover" and old["settings"]["url"] != (s["url"] if op == "scan" else address)):
                raise Problem("Choose a compatible finished baseline.")
            prior = DEFAULTS[op] | old["settings"]
            if op == "discover":
                prior["reply_tokens"] = discovery.reply_limit(old["settings"])
            changes.append(dict(step=len(steps)+1, baseline=s["baseline"], fields={
                k: dict(before=prior[k], after=s[k]) for k in DEFAULTS[op]
                if k not in ("baseline", "digest") and prior[k] != s[k]}))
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

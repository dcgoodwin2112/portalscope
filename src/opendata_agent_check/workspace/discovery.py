"""Queue the grant discovery protocol without accepting an origin, executable or path from a client."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
import hashlib
import json
import os
import stat
import time

from .. import netpolicy
from ..aggregates import ORIGINS, require, unique
from ..discovery import run_discovery as study
from ..discovery.grant_benchmark import CASES, generate, summarize
from ..tasks.commands import REPLY_TOKENS
from .engine import Problem, Stopped
from .experiments import model_choices

ARMS = {"native": "Native", "guided": "Guided", "optimized": "Optimized", "continuation": "Next link"}
SCENARIOS = dict(zip(CASES, ("Unique amounts", "One shared amount", "Three groups", "Missing amounts",
                             "Copied award IDs", "Mixed scope"), strict=True))
LABELS = dict(zip(study.MODELS.values(), ("Gemma 4 E2B", "GPT-OSS 20B", "Gemma 4 31B",
                                          "GPT-OSS 120B", "Qwen3.8 27B"), strict=True))
FLAGS = ("found", "full", "summary", "evidence", "counts", "example", "calculation", "format", "passed",
         "first", "retry", "filtered", "paged")
COUNTS = ("gets", "requests", "tool_calls", "tokens_in", "tokens_out", "estimated", "refused")
ERRORS = {"portal": "Portal verification failed. Check the local fixture and its certificate.",
          "provider": "Local model unavailable. Check the registered identifier and LM Studio server.",
          "storage": "Could not save this comparison. Check workspace storage.",
          "interrupted": "Workspace closed during this run. Only settled trials are included.",
          "stopped": "Stopped by operator. Only settled trials are included."}


def capabilities(w):
    sites = [s for s, url in ORIGINS.items() if w.sites.get(netpolicy.parse_origin(url)) == "127.0.0.1"]
    references = {}
    for case in CASES:
        data = summarize(generate(case))
        references[case] = {k: data[k] for k in ("award_count", "distinct_amounts", "rows", "copies", "missing", "excluded")}
    return dict(reply_limits=REPLY_TOKENS, default_reply_tokens=study.DEFAULT_REPLY_TOKENS,
                references=references, sites=sites, models=[name for name in w.models if name != "scripted"],
                cases=SCENARIOS, arms=ARMS, labels=LABELS, question=study.QUESTION)


def selection(values, choices, maximum):
    if (not isinstance(values, list) or not 1 <= len(values) <= maximum
            or any(type(x) is not str or x not in choices for x in values) or len(values) != len(set(values))):
        raise Problem("Select registered models, local grant portals, scenarios and access methods.")
    return values


def settings(models, sites, cases, arms, workers, timeout, baseline="", *, reply_tokens=study.DEFAULT_REPLY_TOKENS,
             trial_seconds=360, options=None):
    if type(trial_seconds) is not int or not 1 <= trial_seconds <= 360:
        raise Problem("Select a trial deadline between 1 and 360 seconds.")
    if type(reply_tokens) is not int or not REPLY_TOKENS[0] <= reply_tokens <= REPLY_TOKENS[1]:
        raise Problem("Choose a whole number from 256 to 16,384 tokens per reply.")
    if (type(workers) is not int or not 1 <= workers <= 4 or type(timeout) is not int
            or timeout not in (60, 120, 240) or not isinstance(baseline, str)):
        raise Problem("Choose 1–4 concurrent trials and a supported request deadline.")
    if options is None:
        options = dict(models=model_choices(models)[1:], sites=ORIGINS)
    return dict(models=selection(models, options["models"], 5), sites=selection(sites, options["sites"], 2),
                cases=selection(cases, CASES, len(CASES)), arms=selection(arms, ARMS, len(ARMS)),
                workers=workers, timeout=timeout, reply_tokens=reply_tokens, baseline=baseline, url="",
                **({"trial_seconds": trial_seconds} if trial_seconds != 360 else {}))


def jobs(s):
    """Rotate the main arms like the CLI. Never overlap trials from different models."""
    for n, model in enumerate(s["models"]):
        order = list(study.MODELS.values()).index(model) if model in LABELS else n
        for case in CASES:
            if case not in s["cases"]:
                continue
            shift = (CASES.index(case) + order) % len(study.ARMS)
            arms = study.ARMS[shift:] + study.ARMS[:shift]
            for site in s["sites"]:
                for arm in (arms if site == "dkan" else arms[::-1]) + ("continuation",):
                    if arm in s["arms"]:
                        yield dict(model=model, site=site, case=case, arm=arm)


def start(w, nonce, models, sites, cases, arms, workers, timeout, consent=False, baseline="",
          reply_tokens=study.DEFAULT_REPLY_TOKENS, trial_seconds=360):
    if consent is not True:
        raise Problem("Confirm this comparison can send synthetic grant data to the selected local models.")
    with w.lock:
        s = settings(models, sites, cases, arms, workers, timeout, baseline, reply_tokens=reply_tokens,
                     trial_seconds=trial_seconds, options=capabilities(w))
        existing = w._existing(nonce, s)
        if existing:
            return existing
        if baseline:
            before = w.lookup(baseline)
            if before.get("kind") != "discovery" or before["state"] != "finished":
                raise Problem("Choose a completed discovery comparison.")
        return w._enqueue(nonce, s, work, (w, s), kind="discovery")


def project(record, job, parallel):
    """Allow only verified fields. Never retain submissions, URLs, provider text or arbitrary event keys."""
    study.validate(record, job, job["model"])
    score = record["score"]
    trail = []
    for event in record["events"]:
        step = dict(kind=event["kind"])
        if step["kind"] == "page":
            step.update(offset=event["offset"], rows=event["rows"], limit=event["limit"],
                        filters=event["filters"])
        trail.append(step)
    return dict(**job, **{k: score[k] for k in FLAGS}, **{k: record[k] for k in COUNTS},
                covered=score["covered"], seconds=record["seconds"], finished=record["finished"],
                reason=record["reason"], path=trail, refusals=record["refusals"], parallel=parallel)


def trial(w, job, limits, parallel, notify):
    def dial(address, port, seconds):
        if w.cancel.is_set():
            raise Stopped
        return (w.wiring.dial if w.wiring else netpolicy.dial)(address, port, seconds)

    if w.cancel.is_set():
        raise Stopped
    connection = dict(ca_file=w.ca_file, dial=dial, timeout=limits["timeout"])
    record = study.run(job, identifier=job["model"], connection=connection,
                       until=time.monotonic() + limits.get("trial_seconds", 360), progress=notify, reply_tokens=limits["reply_tokens"])
    return project(record, job, parallel)


def fingerprint(s, rows):
    return hashlib.sha256(json.dumps([s, rows], sort_keys=True, allow_nan=False).encode()).hexdigest()


def snapshot(s, rows, pending):
    return dict(rows=list(rows), running=list(pending), complete=len(rows) == sum(1 for _ in jobs(s)),
                digest=fingerprint(s, rows))


def work(key, w, s):
    started = time.monotonic()
    rows, pending = [], []
    error = ""
    def update(job, turn, found, covered, evidence, refused):
        # Ephemeral counters only. Immutable snapshots keep a concurrent read coherent.
        with w.lock:
            if w.cancel.is_set():
                raise Stopped
            row = w.records[key]
            view = row["view"]
            running = [dict(j, turn=turn, found=found, covered=covered, evidence=evidence, refused=refused)
                       if identity(j) == identity(job) else j for j in view["running"]]
            w.records[key] = dict(row, view=dict(view, running=running), seq=row["seq"]+1,
                                  elapsed=int(time.monotonic()-started))

    def publish(state):
        with w.lock:
            if state == "running" and w.cancel.is_set():
                state = "stopping"
            previous = (w.records[key].get("view") or {}).get("running", [])
            current = {identity(j): j for j in previous}
            running = [current.get(identity(j), j) for j in pending]
            w._publish(dict(w.records[key], state=state, view=snapshot(s, rows, running),
                            elapsed=int(time.monotonic()-started), error=ERRORS.get(error, "")))

    try:
        with ThreadPoolExecutor(max_workers=s["workers"]) as pool:
            for model in s["models"]:
                queue = [j for j in jobs(s) if j["model"] == model]
                for offset in range(0, len(queue), s["workers"]):
                    if w.cancel.is_set() or error:
                        break
                    pending = queue[offset:offset+s["workers"]]
                    publish("running")
                    batch = {pool.submit(trial, w, j, s, len(pending), partial(update, j)): j for j in pending}
                    for future in as_completed(batch):
                        pending.remove(batch[future])
                        try:
                            cell = future.result()
                            validate_cell(cell, s["workers"])
                            rows.append(cell)
                            if cell["reason"] in ("auth", "network", "overloaded", "rate-limit", "bad-request"):
                                error = "provider"
                        except Stopped:
                            error = "stopped"
                        except Exception:
                            error = "portal"
                        publish("running")
    except Exception:
        error = "storage"
    finally:
        with w.lock:
            pending = []
            if w.cancel.is_set():
                error = "stopped"
            try:
                publish("stopped" if error == "stopped" else "failed" if error else "finished")
            except Exception:
                w.records[key] = dict(w.records[key], state="failed", error=ERRORS["storage"],
                                      seq=w.records[key]["seq"]+1, view=snapshot(s, rows, []))
            w.active = None


def identity(row):
    return tuple(row[k] for k in ("model", "site", "case", "arm"))


def validate_cell(row, workers):
    allowed = {"model", "site", "case", "arm", "reason", "path", "refusals", "parallel", "covered",
               "seconds", "finished", *COUNTS, *FLAGS}
    require(set(row) == allowed and all(type(row[k]) is bool for k in (*FLAGS, "finished")))
    require(all(type(row[k]) is int and 0 <= row[k] <= 12*10**9 for k in (*COUNTS, "parallel", "covered")))
    require(type(row["seconds"]) in (float, int) and 0 <= row["seconds"] < 3600)
    require(1 <= row["parallel"] <= workers and row["requests"] <= 12 and row["tool_calls"] <= 8)
    require(row["reason"] in sum(study.REASONS.values(), ()) and row["finished"] == (row["reason"] == "manual-review"))
    require(isinstance(row["refusals"], list) and len(row["refusals"]) == row["refused"])
    require(all(x in ("arguments", "invalid-url", "other-route", "query-or-id", "summary-id") for x in row["refusals"]))
    require(isinstance(row["path"], list) and len(row["path"])+row["refused"] <= row["tool_calls"])
    for step in row["path"]:
        if step["kind"] == "page":
            require(set(step) == {"kind", "offset", "rows", "limit", "filters"} and type(step["rows"]) is int)
        else:
            require(set(step) == {"kind"})
    coverage = study.coverage(row["case"], row["path"])
    require(all(row[k] == coverage[k] for k in coverage if k in row))
    require(not row["summary"] or row["arm"] == "optimized")
    require(row["passed"] == all(row[k] for k in ("finished", "evidence", "counts", "example", "calculation")))


def restore(record):
    """Fail closed before serving a modified projection, including interrupted runs."""
    try:
        s = record["settings"]
        # Legacy settings are part of the digest. Validate their implicit limit without rewriting it.
        effective = {"reply_tokens": study.DEFAULT_REPLY_TOKENS, **s}
        require(settings(**{k: v for k, v in effective.items() if k != "url"}) == effective)
        view = record["view"]
        if view is None:
            require(record["state"] == "interrupted")
            view = snapshot(s, [], [])
        rows = view["rows"]
        require(view["digest"] == fingerprint(s, rows))
        planned = {identity(job) for job in jobs(s)}
        for row in rows:
            validate_cell(row, s["workers"])
            planned.remove(identity(row))
        require(record["state"] != "finished" or not planned)
        record["view"] = snapshot(s, rows, [])
        record.update(events=[], requests=[], activity="", error=ERRORS["interrupted"] if
                      record["state"] == "interrupted" else record.get("error", ""))
        require(record["error"] in ("", *ERRORS.values()))
    except Exception:
        raise Problem("A saved discovery comparison is invalid. Check the private workspace.") from None


def read_trial(root, parts, job):
    """Open each operator-selected subdirectory relative to its pinned parent."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    parent = os.open(root, flags)
    try:
        for name in parts[:-1]:
            child = os.open(name, flags, dir_fd=parent)
            os.close(parent)
            parent = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, "rb") as stream:
            require(stat.S_ISREG(os.fstat(fd).st_mode))
            data = stream.read(320000)
            require(len(data) < 320000)
            return study.validate(json.loads(data.decode(), object_pairs_hook=unique), job)
    finally:
        os.close(parent)


def archive(w, root):
    """Register a full study read-only. Never mix follow-ups into the primary denominator."""
    loaded = {}
    try:
        for mode in (None, "continuation", "serial-guided"):
            if mode and not (root/mode).exists():
                continue
            aliases = [m for m in study.MODELS if (root/(mode or "")/m).exists()]
            require(aliases)
            arms = list(study.ARMS) if not mode else ["guided" if mode == "serial-guided" else mode]
            s = settings([study.MODELS[m] for m in aliases], list(ORIGINS), list(CASES), arms,
                         1 if mode == "serial-guided" else 4, 120, next(iter(loaded)) if mode else "")
            del s["reply_tokens"]  # Preserve the original v1 archive IDs and saved baseline links.
            rows = []
            for alias in aliases:
                dest, tasks, parallel = study.batch(alias, mode)
                for i, job in tasks:
                    record = read_trial(root, [*dest.relative_to(study.ROOT).parts, f"{i:03}.json"], job)
                    actual = dict(job, model=study.MODELS[alias], arm=arms[0] if mode else job["arm"])
                    cell = project(dict(record, **actual), actual, parallel)
                    validate_cell(cell, parallel)
                    rows.append(cell)
            ident = fingerprint(s, rows)[:16]
            label = {None: "Independent discovery", "continuation": "Next-page links",
                     "serial-guided": "Single-worker check"}[mode]
            require(ident not in w.records)
            loaded[ident] = dict(kind="discovery", id=ident, label=label, state="finished", imported=True,
                                 settings=s, started="", elapsed=None, view=snapshot(s, rows, []),
                                 events=[], requests=[], error="", seq=1)
        w.records.update(loaded)
    except Exception:
        raise Problem("Discovery import failed. Check the fixed study folders and their trial records.") from None


def paired(before, rows, link_baseline=False):
    old = {identity(x): x for x in before}
    if link_baseline:
        old = {identity(dict(x, arm="continuation")): x for x in before if x["arm"] == "guided"}
    pairs = [(old[identity(r)], r) for r in rows if identity(r) in old]
    return dict(count=len(pairs), gained=sum(not a["passed"] and b["passed"] for a,b in pairs),
                lost=sum(a["passed"] and not b["passed"] for a,b in pairs))


def reply_limit(settings):
    return settings.get("reply_tokens", study.DEFAULT_REPLY_TOKENS)


def summary(record, baseline=None, delta=None):
    s = record["settings"]
    rows = (record.get("view") or {}).get("rows", [])
    lines = ["# Independent API discovery", "Six-table grant benchmark · FY 2025 USD",
             f'{len(rows)} of {sum(1 for _ in jobs(s))} trials recorded · {record["state"]}',
             f'Parallel trials allowed · {s["workers"]} · {s["timeout"]} seconds per model call · '
             f'{reply_limit(s):,} tokens per reply · {s.get("trial_seconds", 360)} seconds per trial',
             "Each trial starts with a known dataset. A pass requires complete evidence, the correct counts, "
             "a valid example and a correct distinct-award calculation. Explanations are ungraded."]
    lines += ["## Selected scenarios", ", ".join(SCENARIOS[c] for c in s["cases"]),
              "Only agent-initiated portal reads are counted. Times are summed across trials and can overlap."]
    if any(r["reason"] == "output-tokens" for r in rows):
        lines.append("Length stops are reported by the model provider and can reflect a reply or context limit.")
    if delta is not None:
        method = baseline["settings"]
        lines.append(f'Baseline · parallel trials allowed · {method["workers"]} · '
                     f'{method["timeout"]} seconds per model call · {reply_limit(method):,} tokens per reply · {method.get("trial_seconds", 360)} seconds per trial.')
        if delta.get("linkBaseline"):
            lines.append("The next-link trials are paired with the original guided trials.")
        lines += ["## Matched with baseline", f'{delta["count"]} shared trials · {delta["gained"]} gained passes '
                  f'· {delta["lost"]} lost passes. Unmatched trials excluded from changes.']
    def line(label, group):
        total = lambda field: sum(r[field] for r in group)
        stalls = sum(r["reason"] in ("time", "timeout") for r in group)
        capped = sum(r["reason"] == "output-tokens" for r in group)
        return (f'- {label} · {total("passed")}/{len(group)} passed · {total("found")} tables · '
                f'{total("evidence")} complete evidence · {stalls} timeout{"s" if stalls != 1 else ""} · '
                f'{capped} length stop{"s" if capped != 1 else ""} · {total("requests")} model calls · '
                f'{total("gets")} agent GETs · {total("tokens_in")+total("tokens_out")+total("estimated")} tokens '
                f'including estimates · {sum(r["seconds"] for r in group):.1f} trial seconds')
    for arm in s["arms"]:
        group = [r for r in rows if r["arm"] == arm]
        lines += ["## "+ARMS[arm], line("All trials", group)]
        for i, model in enumerate(s["models"], 1):
            for site in s["sites"]:
                subset = [r for r in group if r["model"] == model and r["site"] == site]
                if subset:
                    lines.append(line(LABELS.get(model, f"Model {i}")+" · "+site.upper(), subset))
    return lines

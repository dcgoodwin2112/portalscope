"""One bounded question or task job on the workspace worker. No browser-supplied paths."""

from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
import re
import time

from .. import __version__, compare, netpolicy
from ..fetcher import Limits, ModelLimits
from ..observatory import clean
from ..redact import MARK, Redactor
from ..results import Results, TRACE_WRITTEN
from ..run import Options, Run
from ..sample import DEFAULT_SEED
from ..tasks import metrics, providers, questions as q, record, runner, shown, solver
from ..tasks.trace import Trace
from .engine import ACTIVE, LiveLog, Problem, Settings, Stopped, read_file, request_view, scan_diagnostic, target_url
from .journey import Journey, Probe
from . import calculation, fixed_pages, grading, local_mcp, operations, pagination, procurement, selection
from ..tasks import commands

BASE = "http://127.0.0.1:1234/v1"
DIRECT, GUIDED = "fetch", "fetch-guided"


def model_choices(names):
    if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./:+-]{0,95}", name)
           or "://" in name or name == "scripted" or clean(name) != name for name in names):
        raise Problem("Use a public local model identifier for --agent-model.")
    return list(dict.fromkeys(["scripted", *names]))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prompts(questions, platform):
    questions = grading.configure(questions, platform)
    return [dict(id=item.id, template=item.template, sentence=item.sentence,
                 fields={name: clean(value, 200) for name, value in item.fields},
                 **({"grading": item.inputs["grading"]} if "grading" in item.inputs else {}),
                 **({"custom": True} if "wording" in item.inputs else {})) for item in questions]


def load_set(w, row):
    try:
        raw = read_file(w.root / row["id"], "questions.json", q.MAX_FILE_BYTES)
        if digest(raw) != row["digest"]:
            raise ValueError
        document = json.loads(raw)
        portal = document["portal"]
        seed = row["settings"].get("sample_seed", 0)
        if document.get("seed") != (str(seed) if validate_seed(seed) else DEFAULT_SEED):
            raise ValueError
        origin = str(netpolicy.portal_url(row["settings"]["url"])[0])
        questions = grading.load(w.root / row["id"], raw, origin, portal["platform"])
        if (portal["platform"] not in ("dkan", "ckan") or MARK in portal.get("base_path", "")
                or any(item.template not in q.GENERATED + metrics.ALL + (q.HAND,) for item in questions)
                or prompts(questions, portal["platform"]) != row["view"]["questions"]):
            raise ValueError
        return questions, portal
    except (OSError, KeyError, ValueError, TypeError):
        raise Problem("This question set changed or is missing. Generate a new set.") from None


def restore(w, row):
    if row["state"] != "finished":
        if (row.get("view") or {}).get("trace") == "pending":
            row["view"]["trace"] = "not-saved"
        return
    folder = w.root / row["id"]
    try:
        if row["kind"] == "questions":
            if row["view"]["questions"]:
                load_set(w, row)
            return
        raw = read_file(folder, "results.json", compare.MAX_BYTES)
        doc = compare.parse(raw)
        guide = doc["tasks"].get("scope_guide")
        pinned = guide is not None or doc["tasks"].get("aggregate_tools") == procurement.VERSION
        if (procurement.guide_version(row["settings"].get("scope_guide", False)) != guide
                or pagination.version(row["settings"].get("page_guidance", False)) != doc["tasks"].get("page_guidance")
                or pagination.count_version(row["settings"].get("count_guidance", False)) != doc["tasks"].get("count_guidance")
                or digest(raw) != row["digest"] or doc["run"]["target"] != row["settings"]["url"]
                or bool(row["settings"].get("aggregates")) != bool(doc["tasks"].get("aggregate_tools"))
                or row["settings"].get("evidence") != shown.grant_mode(doc["tasks"].get("manual_prompt"))
                or project(doc, row["view"]["questions"]) != row["view"]["tasks"]):
            raise ValueError
        # A finished run owns a key-free copy of its prompts. Check public
        # grading labels against that copy even if its source set was deleted.
        if any(qn["template"] == q.HAND for qn in doc["tasks"]["questions"]) or any(
                "grading" in prompt for prompt in row["view"]["questions"]):
            saved = read_file(folder, "questions.json", q.MAX_FILE_BYTES)
            if digest(saved) != doc["tasks"]["questions_file"]["sha256"]:
                raise ValueError
            for prompt, entry in zip(row["view"]["questions"], json.loads(saved)["questions"], strict=True):
                if (prompt["id"] != entry["id"] or prompt["template"] != entry["template"]
                        or prompt.get("grading") != entry["inputs"].get("grading")):
                    raise ValueError
                if pinned:
                    info = entry["inputs"]
                    fields = {k: clean(v, 200) for k, v in q.make("row-count", info).fields}
                    if entry["kind"] != "number" or prompt["fields"] != fields or prompt["sentence"] != info["wording"]:
                        raise ValueError
        if pinned:
            log = read_file(folder, "requests.jsonl", compare.MAX_BYTES)
            if [request_view(r) for r in map(json.loads, log.splitlines()) if r["purpose"] != "model"] != row["requests"]:
                raise ValueError
            proof = grading.read_private(folder, procurement.PROOF)
            if proof != digest(json.dumps(row["view"]["journeys"], sort_keys=True).encode()) or not all(
                    procurement.eligible(row["settings"]["url"], row["view"]["platform"], p) for p in row["view"]["questions"]):
                raise ValueError
        mode = row["settings"].get("evidence")
        if mode in calculation.CHALLENGES:
            trials = zip(row["view"]["journeys"], doc["tasks"]["trials"], strict=True)
            for number, (path, trial) in enumerate(trials, 1):
                if not calculation.matches_trial(mode, path, trial, number):
                    raise ValueError
        w.docs[row["id"]] = doc
        if row["settings"]["trace"]:
            trace = folder / "trace.jsonl"
            if folder.is_symlink() or trace.is_symlink() or not trace.is_file():
                row["view"]["trace"] = "missing"
    except (OSError, KeyError, ValueError, TypeError):
        if row.get("kind") == "agent":
            row["view"] = dict(questions=[], journeys=[], trace="unavailable")
        row.update(state="failed", error="Saved evidence changed or is missing. Rerun to use as a baseline.")


def template_limit(value):
    if type(value) is not int or not 1 <= value <= 20:
        raise Problem("Choose 1–20 questions per template.")
    return value


def validate_seed(value):
    if type(value) is not int or not 0 <= value <= 999999:
        raise Problem("Choose a question sample seed from 0 to 999999.")
    return value


def generate(w, nonce, url, sample=5, budget=120, interval=1, originRun="", finding="",
             per_template=q.PER_TEMPLATE, sample_seed=0, use_selection=False):
    settings = asdict(Settings(url, sample, budget, interval).validated(w.sites))
    with w.lock:
        if originRun:
            old = w.lookup(originRun)
            if issue := scan_diagnostic(old):
                raise Problem(issue["message"])
            if (old.get("kind") or old["state"] != "finished" or old["settings"]["url"] != settings["url"]
                    or finding and not any(r["id"] == finding for r in old["view"]["rows"])):
                raise Problem("Select a finished check and its original target.")
        elif originRun != "" or finding != "":
            raise Problem("Choose an originating check.")
        if not isinstance(finding, str):
            raise Problem("Choose a finding.")
        if type(use_selection) is not bool or use_selection and (not originRun or sample_seed):
            raise Problem("Use a targeted source scan without a sample seed.")
        if use_selection:
            receipt = selection.pin(old)
            settings.update(use_selection=True, sample=len(receipt["items"]), selectionDigest=old["selectionDigest"])
        if validate_seed(sample_seed):
            settings["sample_seed"] = sample_seed
        if template_limit(per_template) != q.PER_TEMPLATE:
            settings["per_template"] = per_template
        settings.update(originRun=originRun, finding=finding)
        return w._existing(nonce, settings) or w._enqueue(nonce, settings, Job(w).work, (), kind="questions")


def validate_options(w, selected, model="scripted", conditions=None, attempts=1, guidance="adapter",
          budget=120, interval=1, tokens=100000, seconds=600, trace=False, baseline="", consent=False, aggregates=False,
          evidence="off", scope_guide=False, page_guidance=False, count_guidance=False):
    if (type(count_guidance) is not bool and count_guidance != "minimal" or count_guidance and (page_guidance or not isinstance(conditions, list) or "mcp" not in conditions
            or trace or aggregates or scope_guide or evidence != "off")):
        raise Problem("Use count guidance with MCP and no other interventions or traces.")
    if type(page_guidance) is not bool and page_guidance not in ("retain", *pagination.FIXED) or page_guidance and (
            trace or aggregates or scope_guide or evidence != "off"):
        raise Problem("Use page guidance without traces, aggregate tools or evidence interventions.")
    if procurement.guide_version(scope_guide) == procurement.BRIEF and aggregates:
        raise Problem("The brief procurement guide requires fetch only.")
    if (page_guidance in pagination.FIXED) != (conditions == ["alone"]):
        raise Problem("Fixed pages require the tool-free method only.")
    if conditions is None:
        conditions = [DIRECT, GUIDED]
    if (not isinstance(selected, list) or not 1 <= len(selected) <= 15
            or not all(isinstance(x, str) for x in selected) or len(set(selected)) != len(selected)
            or conditions not in (["alone"], [DIRECT], [GUIDED], [DIRECT, GUIDED], ["mcp"], [DIRECT, "mcp"],
                                  [GUIDED, "mcp"], [DIRECT, GUIDED, "mcp"])
            or guidance not in ("adapter", "portal") or model not in w.models
            or evidence not in ("off", *shown.GRANT_MODES)
            or type(aggregates) is not bool or type(trace) is not bool or type(consent) is not bool or not isinstance(baseline, str)):
        raise Problem("Review the question selection, model and access methods.")
    if "mcp" in conditions and (aggregates or scope_guide or evidence != "off"):
        raise Problem("Use ordinary generated trials without extra operations for MCP.")
    if evidence in shown.GRANT_NATIVE and guidance != "adapter":
        raise Problem("Use the PortalScope API guide to isolate native metadata delivery.")
    if model != "scripted" and not consent:
        raise Problem("Confirm sending this run to the selected local model.")
    for value, low, high in ((attempts, 1, 3), (tokens, 10000, 2000000), (seconds, 1, 3600),
                             (interval, 0, 30), (budget, 1, 200)):
        if type(value) is not int or not low <= value <= high:
            raise Problem("Review the trial count and budgets.")
    return conditions


def start(w, *args, **kwargs):
    return _start(w, None, None, None, *args, **kwargs)


def _start(w, evaluation, binding, origin, /, nonce, source, selected, model="scripted", conditions=None, attempts=1, guidance="adapter",
          budget=120, interval=1, tokens=100000, seconds=600, trace=False, baseline="", consent=False, aggregates=False,
          evidence="off", scope_guide=False, mcp_review=None, page_guidance=False, count_guidance=False):
    conditions = validate_options(w, selected, model, conditions, attempts, guidance, budget, interval, tokens,
                                  seconds, trace, baseline, consent, aggregates, evidence, scope_guide, page_guidance, count_guidance)
    with w.lock:
        row = w.lookup(source)
        if row.get("kind") != "questions" or row["state"] != "finished":
            raise Problem("Choose a finished question set.")
        url = target_url(row["settings"]["url"], w.sites)
        settings = dict(url=url, source=source, selected=selected, model=model, conditions=conditions,
                        attempts=attempts, guidance=guidance, budget=budget, interval=interval, tokens=tokens,
                        seconds=seconds, trace=trace, baseline=baseline, finding=row["settings"]["finding"])
        if page_guidance:
            settings["page_guidance"] = page_guidance
        if count_guidance:
            settings["count_guidance"] = count_guidance
        if scope_guide:
            settings["scope_guide"] = scope_guide
        if aggregates:
            settings["aggregates"] = True
        if evidence != "off":
            settings["evidence"] = evidence
        if "mcp" in conditions:
            settings["mcp"] = mcp_review
        existing = w._existing(nonce, settings)
        if existing:
            if w.lookup(existing["id"]).get("evaluationRun") != evaluation:
                raise Problem("This launch ID belongs to another evaluation.")
            if w.lookup(existing["id"]).get("baselineOrigin") != origin:
                raise Problem("This launch ID belongs to another baseline setup.")
            if w.lookup(existing["id"]).get("comparisonSlot") != binding:
                raise Problem("This launch ID belongs to another comparison step.")
            return existing
        if baseline:
            old = w.lookup(baseline)
            if old.get("kind") != "agent" or old["state"] != "finished" or old["settings"]["url"] != url:
                raise Problem("Choose a finished agent test on this target.")
        questions, portal = load_set(w, row)
        chosen = validate_selection(w, questions, portal, url, selected, model, trace, evidence, aggregates, scope_guide, page_guidance, count_guidance)
        if "mcp" in conditions:
            current = local_mcp.review(w, url, portal, chosen, attempts)
            if current != mcp_review:
                raise Problem("Review the current MCP profile, tools and limits before launching.")
            settings["mcp"] = current
        if row["settings"].get("sample_seed"):
            portal = dict(portal, sample_seed=str(row["settings"]["sample_seed"]))
        return w._enqueue(nonce, deepcopy(settings), Job(w).work, (chosen, portal), kind="agent",
                          **({"evaluationRun": evaluation} if evaluation else {}),
                          **({"baselineOrigin": origin} if origin else {}),
                          **({"comparisonSlot": binding} if binding else {}))


def validate_selection(w, questions, portal, url, selected, model, trace, evidence, aggregates, scope_guide=False, page_guidance=False, count_guidance=False):
    """Check the same disclosure and tool constraints at preview and launch."""
    chosen = [item for item in questions if item.id in selected]
    if count_guidance and (netpolicy.portal_url(url)[0] not in w.sites or portal["platform"] not in ("ckan", "dkan")
                           or any(item.template != "row-count" for item in chosen)):
        raise Problem("Count guidance requires local DKAN or CKAN row-count questions.")
    if page_guidance and (netpolicy.portal_url(url)[0] not in w.sites or portal["platform"] not in ("ckan", "dkan")
                          or any(item.template not in ("minimum", "maximum") for item in chosen)):
        raise Problem("Page guidance requires minimum or maximum questions on a registered local DKAN or CKAN site.")
    if trace and any(item.template == q.HAND for item in chosen):
        raise Problem("Disable raw traces for private grading and manual review.")
    if model != "scripted" and any(clean(value, 200) != value for item in chosen for _, value in item.fields):
        raise Problem("A selected prompt has masked fields. Choose fully visible questions for a local model.")
    if evidence != "off":
        manual = [p for p in prompts(chosen, portal["platform"]) if p.get("grading", {}).get("mode") == "manual"]
        if (not manual or model == "scripted" or netpolicy.portal_url(url)[0] not in w.sites
                or portal.get("base_path") or not all(operations.manual_eligible(url, portal["platform"], p)
                                                      for p in manual)):
            raise Problem("Evidence tools require a local model and manual questions on the registered grant table.")
        if evidence in calculation.CHALLENGES and (len(chosen) != 1 or aggregates):
            raise Problem("Choose one manual grant question only for a fixed correction exercise.")
    previews = prompts(chosen, portal["platform"]) if aggregates or scope_guide else []
    pinned = [p for p in previews if procurement.eligible(url, portal["platform"], p)]
    if (scope_guide and not pinned) or pinned and (len(pinned) != len(chosen) or evidence != "off"):
        raise Problem("Select only registered numeric procurement questions for procurement operations.")
    if (aggregates or scope_guide) and (model == "scripted" or netpolicy.portal_url(url)[0] not in w.sites
                       or portal.get("base_path") or not (pinned or any(
                           operations.eligible(url, portal["platform"], p) for p in previews))):
        raise Problem("Choose a local model and supported questions on a registered grant or procurement fixture.")
    if len(chosen) != len(selected):
        raise Problem("A selected question is unavailable.")
    return chosen


def project(doc, questions):
    section = doc["tasks"]
    if [item["id"] for item in section["questions"]] != [item["id"] for item in questions]:
        raise Problem("The published questions differ from the selected questions.")
    return {name: section[name] for name in ("conditions", "counts", "pairs", "trials", "skipped", "ended",
                                             "bounds", "used", "guidance")} | {
        **{k: section[k] for k in ("aggregate_tools", "aggregate_questions", "scope_guide", "page_guidance", "count_guidance", "manual_prompt") if k in section},
        "admission": [{k: item[k] for k in ("id", "status", "reason")} for item in section["questions"]]}


def mcp_visibility(record):
    """Local, count-only detail, including calls on unchanged answers and MCP-only runs."""
    try:
        return _pages(record)
    except (AttributeError, KeyError, TypeError, IndexError, ValueError):
        return None  # Incomplete or older evidence cannot establish a measurement.


def _pages(record):
    from ..tasks import mcp_visibility as counters
    view = record["view"] or {}
    if record["state"] != "finished" or "mcp" not in record["settings"]["conditions"]:
        return None
    tasks, paths = view["tasks"], view["journeys"]
    questions = view["questions"]
    if len(tasks["trials"]) != len(paths) or [q["id"] for q in questions] != [q["id"] for q in tasks["admission"]]:
        return None
    # Model requests share the log sequence but stay out of the workspace request list.
    requests = {r["seq"]: r for r in record["requests"]}
    if len(requests) != len(record["requests"]):
        return None
    pages = []
    previous = 0
    for i, (trial, path) in enumerate(zip(tasks["trials"], paths), 1):
        if trial["condition"] != "mcp" or not isinstance(path, dict) or path.get("cut"):
            continue
        q = path["number"]
        if (type(q) is not int or not 1 <= q <= len(questions) or questions[q-1]["id"] != trial["question"]
                or path["trial"] != i or path["condition"] != "mcp" or path["attempt"] != trial["attempt"]
                or path["turns"] != trial["turns"] or len(path["calls"]) != trial["tool_calls"]):
            continue
        for n, call in enumerate(path["calls"], 1):
            for seq in call["requests"]:
                if type(seq) is not int or seq <= previous or seq not in requests:
                    return None
                previous = seq
            page = call.get("mcp_page")
            if not page:
                continue
            header = path.get("coverageHeader")
            if (call["trial"] != i or call["call"] != n or call["state"] != "returned"
                    or call["data"] is not True or call["clipped"] is not False or len(call["requests"]) != 1
                    or type(call["turn"]) is not int or not 1 <= call["turn"] <= trial["turns"]
                    or type(call["shown"]) is not bool or call["chars"] != page["chars"]
                    or not counters.valid(page, header, call["tool"])
                    or header["column"] is not ("column" in questions[q-1]["fields"])):
                continue
            request = requests[previous]
            if request.get("trial") != i or request.get("condition") != "mcp" or not counters.answered(request):
                continue
            pages.append(dict(trial=i, question=q, attempt=trial["attempt"], call=n, tool=page["tool"],
                              confirmed=call["shown"] and call["turn"] < trial["turns"], **counters.preview(page)))
    if pages:
        return dict(pages=pages, confirmed=sum(p["confirmed"] for p in pages),
                    clipped=sum(p["clipped"] for p in pages), partial=sum(p["partial"] for p in pages),
                    tracked=sum("values_kept" in p for p in pages),
                    withValues=sum(p.get("values_kept", 0) > 0 for p in pages))


def access_summary(record):
    """Map the private journey counters to the same slots as an offline task replay."""
    try:
        return _access_summary(record)
    except (AttributeError, KeyError, TypeError, ValueError):
        return None  # Older or inconsistent schedules cannot support a comparison.


def _access_summary(record):
    from .. import access
    view, settings = record["view"] or {}, record["settings"]
    tasks = view.get("tasks")
    if (record["state"] != "finished" or not tasks or len(settings["conditions"]) < 2
            or settings.get("evidence") in calculation.CHALLENGES):
        return None
    questions = view["questions"]
    positions = {q["id"]: i for i, q in enumerate(questions)}
    manual = {i for i, q in enumerate(questions) if (q.get("grading") or {}).get("mode") == "manual"}
    if len(manual) == len(questions):
        return None
    if ([q["id"] for q in tasks["admission"]] != list(positions)
            or len(positions) != len(questions) or set(settings["conditions"]) != set(tasks["conditions"])):
        return None
    rows = []
    paths = view.get("journeys") or []
    pages = {(p["trial"], p["call"]): p for p in (mcp_visibility(record) or {}).get("pages", [])}
    for i, trial in enumerate(tasks["trials"]):
        q = positions[trial["question"]]
        row = dict(trial, question=q)
        row.pop("replay", None)
        rows.append(row)
        if i >= len(paths):
            continue
        path = paths[i]
        if not isinstance(path, dict) or path.get("cut") or not isinstance(path.get("calls"), list):
            continue
        if ((path.get("trial"), path.get("number"), path.get("attempt"), path.get("condition"), path.get("turns"))
                != (i+1, q+1, trial["attempt"], trial["condition"], trial["turns"])
                or len(path["calls"]) != trial["tool_calls"]):
            continue
        calls = []
        for c in path["calls"]:
            if (not isinstance(c, dict) or c.get("trial") != i+1 or c.get("call") != len(calls)+1
                    or c.get("state") not in ("returned", "error", "refused", "stopped")
                    or c["state"] == "returned" and (type(c.get("data")) is not bool
                        or c["data"] and type(c.get("chars")) is not int)
                    or type(c.get("turn")) is not int or not 1 <= c["turn"] <= trial["turns"]):
                break
            calls.append(dict(state="ran", turn=c["turn"], shown=c.get("shown"), data=c.get("data") and c.get("chars", 0) > 0,
                              error=c.get("state") != "returned", name=c.get("tool"), clipped=c.get("clipped")))
            if (i+1, len(calls)) in pages:
                from ..tasks.mcp_visibility import preview
                calls[-1]["measurement"] = preview(pages[i+1, len(calls)])
            facts = c.get("coverage")
            if (isinstance(facts, dict) and c.get("tool") == "fetch" and trial["condition"] != "mcp"
                    and facts.get("kept") == c.get("chars") and type(c.get("clipped")) is bool):
                header = path.get("coverageHeader")
                if isinstance(header, dict) and header.get("column") is ("column" in (questions[q].get("fields") or {})):
                    counts = access.measured(facts, header, c.get("requests"))
                    if counts.get("clipped") is c["clipped"]:
                        calls[-1]["measurement"] = counts
        else:
            row["replay"] = dict(calls=calls)
            if "guidance" in path and path.get("sent") is True:
                row["replay"]["guidance"] = bool(path["guidance"])
    rows.extend(dict(t, question=positions[t["question"]], outcome="skipped") for t in tasks["skipped"])
    return access.summarize(tasks["admission"], settings["attempts"],
                            {m: state["available"] is True for m, state in tasks["conditions"].items()},
                            rows, scripted=settings["model"] == "scripted", manual=manual)


def model_issues(old, current, before, after):
    """Allow only a change in local model identity. Pairing still checks the portal and grading."""
    a, b = before["tasks"], after["tasks"]
    for row, task in ((old, a), (current, b)):
        name, model = row["settings"]["model"], task["model"]
        if (not name or name == "scripted" or model.get("name") != name or model.get("local") is not True
                or model.get("hosted") != "operator" or model.get("provider") != "openai"
                or model.get("id") != record.identity("openai", name, BASE)):
            return ["Choose two identified local models."]
    if a["model"]["id"] == b["model"]["id"]:
        return ["Choose two different local models."]
    def config(t):
        return {k: v for k, v in t["model"].items() if k not in ("name", "id")}
    def menu(t):
        return set(t.get("aggregate_questions", compare._asked(t))) & shared
    shared = set(compare._asked(a)) & set(compare._asked(b))
    issues = []
    if config(a) != config(b):
        issues.append("model settings including reply limit")
    if a["limits"] != b["limits"] or before["run"]["limits"] != after["run"]["limits"]:
        issues.append("trial or run limits")
    for key, label in (("guidance", "delivered guidance"), ("guidance_requested", "requested guidance"),
                       ("manual_prompt", "manual instructions"), ("aggregate_tools", "aggregate tools"),
                       ("page_guidance", "pagination guidance"), ("count_guidance", "count guidance"), ("scope_guide", "procurement scope guidance"), ("tool_version", "PortalScope version")):
        if a.get(key) != b.get(key):
            issues.append(label)
    if menu(a) != menu(b):
        issues.append("aggregate tool availability")
    if set(a["conditions"]) != set(b["conditions"]) or set(a["conditions"]) - {DIRECT, GUIDED, "mcp", "alone"}:
        issues.append("trial methods")
    for key in ("budget", "interval", "evidence", "aggregates"):
        if old["settings"].get(key) != current["settings"].get(key):
            issues.append(key)
    return issues


def comparison(w, old, current, *, models=False):
    partial = current["state"] in ACTIVE
    result = dict(provisional=partial, comparable=False, conditions=[], coverage=[], why=[], matched=[])
    if current["id"] not in w.docs or not partial and current["state"] != "finished":
        result["why"] = ["Waiting for admission." if partial else "Partial run. No change verdict."]
        return result
    before, after = w.docs[old["id"]], w.docs[current["id"]]
    if models:
        result["mode"] = "models"
        result["why"] = model_issues(old, current, before, after)
        if result["why"]:
            return result
    if "mcp" in old["settings"] and "mcp" in current["settings"] and (
            old["settings"]["mcp"]["binding"] != current["settings"]["mcp"]["binding"]):
        result["why"] = ["The registered MCP program or profile changed."]
        return result
    if not compare._same_page(before, after):
        result["why"] = ["Different target URLs."]
        return result
    result.update(compare._tasks(before, after, models=models))
    if models and before["tasks"]["guidance"] == "portal" and after["tasks"]["guidance"] == "portal":
        result["coverage"].append("The guidance source matched. Portal instructions may have changed between runs.")
    if any(item.get("grading") for row in (old, current) for item in row["view"]["questions"]):
        result["coverage"].append("Manual review and different key versions, scoring rules or formats are excluded.")
    # Use exactly the CLI's eligible question/attempt pairs for cell-level transitions.
    left, right = before["tasks"], after["tasks"]
    common = compare._asked(left).items() & compare._asked(right).items()
    ids = {key for key, _ in common}
    made = min(compare.MAX_ATTEMPT, left["limits"]["attempts"], right["limits"]["attempts"])
    # A key refers to a cell already in the private matrix. Never export keys in summaries.
    changes = []
    for row in result["conditions"]:
        name = row["condition"]
        a, b = (compare._done(tasks, name, ids, made) for tasks in (left, right))
        pairs = a.keys() & b.keys()
        movement = dict(gained=0, lost=0, both_correct=0, neither_correct=0)
        for key, n in sorted(pairs):
            result["matched"].append([key, name, n])
            was, now = a[key, n], b[key, n]
            if was == now:
                movement["both_correct" if now else "neither_correct"] += 1
            else:
                direction = "gained" if now else "lost"
                movement[direction] += 1
                changes.append(dict(question=key, condition=name, attempt=n, direction=direction))
        row["movement"] = movement
        if models:
            supplied = {item["id"] for item in left["questions"] if item["template"] == q.HAND}
            keyed = sum(key in supplied for key, _ in pairs)
            row["grading"] = {"portal": len(pairs) - keyed, "supplied": keyed}
        for side, tasks in zip(row["runs"], (left, right), strict=True):
            matched = {(t["question"], t["attempt"]): t for t in tasks["trials"]
                       if t["condition"] == name and (t["question"], t["attempt"]) in pairs
                       and t["outcome"] in record.COMPLETED}
            side["scheduled"] = len(tasks["questions"]) * tasks["limits"]["attempts"]
            side["paired"] = {k: sum(t["outcome"] == k for t in matched.values()) for k in record.COMPLETED}
            side["paired_declined"] = sum(t["outcome"] == "no-answer" and t.get("declined") is True
                                          for t in matched.values())
    if models and result["comparable"] and not result["matched"]:
        result.update(comparable=False, why=["No shared graded completions."])
        for row in result["conditions"]:
            del row["movement"]
    if result["comparable"]:
        result["transitions"] = changes
        if not partial:
            # Include methods unique to either run. The two outside counts can overlap.
            result["outside"] = [len(t["questions"]) * len(t["conditions"]) * t["limits"]["attempts"]
                                 - len(result["matched"]) for t in (left, right)]
    if partial:
        # Unfinished counterparts are pending, never exclusions.
        result["coverage"] = []
    return result


class Job:
    def __init__(self, workspace):
        self.w = workspace
        self.requests, self.events = [], []
        self.view = dict(questions=[], complete=False, platform=None, journeys=[], trace="off")
        self.task = None
        self.ending_session = False

    def check(self):
        if self.w.cancel.is_set() and not self.ending_session:
            raise Stopped

    def publish(self, activity, *, event=True, doc=None, settled=False, **values):
        elapsed = time.monotonic() - self.started
        if event:
            self.events.append(dict(n=len(self.events)+1, at=round(elapsed, 1), text=activity))
        if self.task:
            self.view["tokens"] = self.task.budget.used
        with self.w.lock:
            if doc:
                self.w.docs[self.key] = doc
            self.w._publish(dict(self.w.records[self.key], activity=activity, view=deepcopy(self.view),
                                 requests=self.requests.copy(), events=self.events[-300:], elapsed=int(elapsed), **values))
        # A written provider request must reach the solver's delivery acknowledgement first.
        if not settled:
            self.check()

    def notify(self, kind, entry):
        if entry["purpose"] == "model":
            if entry["sent"] and self.view["journeys"]:
                # A provider may reject a written turn and pause before retrying.
                # Stop during that pause must not erase the first delivery.
                current = self.view["journeys"][-1]
                self.task.trace.written()
                for call in current["calls"]:
                    if call["state"] in ("returned", "error"):
                        call["shown"] = True
            self.view["written"] = self.view.get("written", 0) + int(entry["sent"])
            self.publish("Model request settled", settled=True)
        else:
            request = request_view(entry)
            if (entry["purpose"] == "mcp:tools/call" or
                    entry["purpose"] == "task-fetch" and self.view["journeys"]
                    and (self.view["journeys"][-1] or {}).get("targetTracking")):
                request.update(trial=entry.get("trial"), condition=entry.get("condition"))
            self.requests.append(request)
            channel = "MCP" if entry["purpose"].startswith("mcp:") else "Portal"
            self.publish(f"{channel} request {entry['seq']} · {entry['status'] or entry['outcome']}",
                         settled=channel == "MCP")

    def connect(self, address, port, timeout):
        self.check()
        self.publish("Waiting for local model" if port == 1234 and self.real else "Waiting for portal", event=False)
        return (self.w.wiring.dial if self.w.wiring else netpolicy.dial)(address, port, timeout)

    def wait(self, duration):
        self.publish(f"Pacing · {duration:.1f} s", event=False)
        if self.w.wiring:
            self.w.wiring.sleep(duration)
        elif self.ending_session:
            time.sleep(duration)
        else:
            self.w.cancel.wait(duration)
        self.check()

    def work(self, key, questions=None, portal=None):
        self.key, self.started = key, time.monotonic()
        self.folder = self.w.root / key
        self.settings = self.w.lookup(key)["settings"]
        state, error = "failed", "Unable to finish. Check the portal, model and workspace storage."
        try:
            self.check()
            self.folder.mkdir(mode=0o700)
            self.execute(questions, portal)
            self.check()
            state, error = "finished", ""
        except Stopped:
            state, error = "stopped", "Stopped by operator. Evidence is partial."
        except Problem as exc:
            error = str(exc)
        except Exception:
            pass  # Never expose provider, portal or filesystem exception text.
        finally:
            with self.w.lock:
                if self.view.get("trace") == "pending":
                    self.view["trace"] = "not-saved"
                if self.task:
                    self.view["tokens"] = self.task.budget.used
                final = dict(self.w.records[key], state=state, error=error, activity="", view=deepcopy(self.view),
                             elapsed=int(time.monotonic()-self.started))
                try:
                    self.w._publish(final)
                except OSError:
                    self.w.records[key] = dict(final, state="failed", error="Unable to save the run.", seq=final["seq"]+1)
                self.w.active = None

    def prepare(self, questions=None, *, sample=False, model_cap=None):
        s = self.settings
        origin, _ = netpolicy.portal_url(s["url"])
        local = self.w.sites.get(origin)
        resolver = (lambda host, port: [local] if (host, port) == (origin.host, origin.port) else []) if local else (
            self.w.wiring.resolver if self.w.wiring else None)
        redactor = Redactor()
        log = LiveLog(redactor)
        log.notify = self.notify
        model_limits, target = None, None
        if self.real:
            turns = 3 if s.get("page_guidance") in pagination.FIXED else solver.Limits().turns
            cap = model_cap or len(questions) * len(s["conditions"]) * s["attempts"] * turns * (1 + providers.RETRIES)
            model_limits = ModelLimits(max_requests=cap, max_connects=2*cap)
            target = providers.target("openai", base_url=BASE, local=True)
        f = local_mcp.TrialFetcher(self, s["url"], allow_private=bool(local), resolver=resolver, dial=self.connect, sleep=self.wait,
                    ca_file=self.w.ca_file if local or self.w.wiring else None, redactor=redactor, log=log,
                    limits=Limits(max_requests=s["budget"], min_interval=s["interval"]),
                    model=target, model_limits=model_limits, **local_mcp.transport(self.w, s))
        results = Results(f, target=s["url"])
        options = Options(sample_size=s.get("sample", 5),
                          seed=str(s["sample_seed"]) if sample and s.get("sample_seed") else DEFAULT_SEED)
        run = Run(f, results, s["url"], options)
        if sample and s.get("use_selection"):
            old = self.w.lookup(s["originRun"])
            prior = selection.pin(old)
            if old["selectionDigest"] != s["selectionDigest"]:
                raise Problem("Source selection changed.")
            run = selection.CatalogueRun(f, results, s["url"], options).select(prior=prior, questions=True)
        if not sample:
            f.run_until = f._monotonic() + s.get("seconds", 300)
        run.prepare(sample=sample)
        self.check()
        adapter = run.adapter
        if not adapter or MARK in adapter.written_path:
            raise Problem("Portal detection failed. Check access, limits and platform support.")
        self.view["platform"] = adapter.platform
        return run, results, redactor, log, origin, f, model_limits

    def execute(self, questions, portal):
        s = self.settings
        self.real = bool(questions and s["model"] != "scripted")
        self.view["questions"] = prompts(questions, portal["platform"]) if questions else []
        if questions and s["trace"]:
            self.view["trace"] = "pending"
        self.publish("Rechecking eligibility" if questions else "Preparing question set", state="running")
        run, results, redactor, log, origin, f, model_limits = self.prepare(questions, sample=not questions)
        options, adapter = run.options, run.adapter
        if not questions:
            self.publish("Reading sampled tables")
            questions, skipped = q.generate(q.Source(adapter), run.sampled, redactor,
                                            seed=options.seed, aggregates=True,
                                            metric_order=operations.metric_order(s["url"], adapter.platform),
                                            per_template=s.get("per_template", q.PER_TEMPLATE))
            if s.get("use_selection"):
                represented = {(item.inputs.get("dataset"), item.inputs.get("resource")) for item in questions}
                self.view["coverage"] = [dict(dataset=e.dataset.ref.key, resource=d.ref.key,
                                              represented=(e.dataset.ref.key,d.ref.key) in represented)
                                         for e in run.sampled for d in e.distributions]
            self.view.update(questions=prompts(questions, adapter.platform), skipped=[clean(x["reason"]) for x in skipped],
                             datasets=[clean(x.dataset.ref.key) for x in run.sampled if x.dataset is not None],
                             complete=bool(questions) and not skipped)
        elif adapter.platform != portal["platform"] or adapter.written_path != portal.get("base_path", ""):
            raise Problem("This installation changed. Generate a fresh question set.")
        else:
            skipped = []
        seed = (portal or {}).get("sample_seed", options.seed)
        body = q.dump(questions, skipped, origin=str(origin), platform=adapter.platform, seed=seed,
                      base_path=adapter.written_path, generated=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                      version=__version__).encode()
        with (self.folder / "questions.json").open("xb") as output:
            output.write(body)
        if portal is None:
            with (self.folder / "requests.jsonl").open("x", encoding="utf-8") as output:
                output.write(log.dumps())
            self.publish("Question set ready", digest=digest(body))
            return

        questions = grading.configure(questions, adapter.platform)
        aggregate_ids = [p["id"] for p in self.view["questions"]
                         if s.get("aggregates") and operations.eligible(s["url"], adapter.platform, p)]
        procurement_ids = [p["id"] for p in self.view["questions"]
                           if (s.get("aggregates") or s.get("scope_guide")) and procurement.eligible(s["url"], adapter.platform, p)]
        if (s.get("scope_guide") or procurement_ids) and (len(procurement_ids) != len(questions) or s.get("evidence")):
            raise Problem("Procurement operations require a separate numeric selection.")
        formats = {item.id: item.answer_format for item in questions}
        model = (providers.OpenAICompatible(f.model_channel(), s["model"]) if self.real else
                 Probe(questions, adapter.platform, adapter.written_path))
        identity = (record.identity("openai", s["model"], BASE) if self.real else
                    record.identity("scripted", "scripted", script=Probe.signature))
        trace = Trace(redactor, log, prompt_version=shown.run_version(formats.values())) if s["trace"] else None
        controlled = s.get("page_guidance") in pagination.FIXED
        if controlled:
            journey = fixed_pages.FixedJourney(f, adapter, self.publish, trace, retain=s["page_guidance"] == "fixed-retain")
        else:
            journey = Journey(f, adapter, self.publish, trace)
        journey.manual = {i for i, item in enumerate(questions, 1) if item.kind == "manual"}
        evidence = s.get("evidence", "off")
        if evidence != "off":
            journey.reply_limit = 4000
            journey.check_conclusion = True
            journey.manual_version = shown.GRANT_MODES[evidence]
        self.view.update(journeys=journey.rows, trace="pending" if trace else "off")
        opts = runner.Options(trial=solver.Limits(turns=3, tool_calls=0) if controlled else solver.Limits(),
                              conditions=tuple(s["conditions"]), attempts=s["attempts"], guidance=s["guidance"],
                              max_tokens=s["tokens"], max_seconds=s["seconds"])

        paired = commands.paired_profile(f, redactor)

        def progress(result, final=False):
            section = record.section(result, model=model, options=opts, questions_sha256=digest(body),
                                     redactor=redactor, hosted="operator" if self.real else None,
                                     local=self.real, model_limits=model_limits, model_id=identity,
                                     answer_formats=formats, profile=paired)
            for item, admission in zip(questions, section["questions"]):
                if item.template == q.HAND and admission["status"] == "asked":
                    admission["fingerprint"] = item.fingerprint
            if journey.manual:
                section["manual_prompt"] = shown.GRANT_MODES.get(evidence, shown.MANUAL_VERSION)
            if s.get("page_guidance"):
                section["page_guidance"] = pagination.version(s["page_guidance"])
            if s.get("count_guidance"):
                section["count_guidance"] = pagination.count_version(s["count_guidance"])
            if s.get("scope_guide"):
                section["scope_guide"] = procurement.guide_version(s["scope_guide"])
            if procurement_ids and s.get("aggregates"):
                section.update(aggregate_tools=procurement.VERSION, aggregate_questions=procurement_ids)
            elif aggregate_ids:
                section.update(aggregate_tools=operations.VERSION, aggregate_questions=aggregate_ids)
            results.set_tasks(section)
            doc = results.document()
            self.view["tasks"] = project(doc, self.view["questions"])
            if "mcp" in s and (tools := self.task._tools.get("mcp")):
                self.view["mcpTools"] = [d["name"] for d in tools.definitions()]
            if not final:
                self.publish("Checking trial schedule" if not result.trials else "Trial graded or closed", doc=doc)

        args = dict(until=f.run_until, trace=journey, progress=progress)
        if procurement_ids:
            self.task = procurement.ProcurementRun(run, model, questions, opts, execute=bool(s.get("aggregates")),
                                                     scope_guide=s.get("scope_guide", False), **args)
        elif aggregate_ids or evidence != "off":
            self.task = operations.GrantRun(run, model, questions, opts, aggregate_ids=aggregate_ids,
                                            evidence=evidence, **args)
        else:
            task_type = pagination.PageRun if s.get("page_guidance") else runner.TaskRun
            if controlled:
                task_type = fixed_pages.FixedRun
            elif s.get("page_guidance") == "retain":
                task_type = pagination.RetainRun
            if s.get("count_guidance"):
                task_type = pagination.MinimalCountRun if s["count_guidance"] == "minimal" else pagination.CountRun
            self.task = task_type(run, model, questions, opts, **args)
        try:
            result = self.task.go()
        finally:
            f.mcp_stop()
        self.check()
        commands.record_mcp(results, self.task, paired)
        progress(result, final=True)
        if procurement_ids:
            grading.write_private(self.folder, procurement.PROOF,
                                  digest(json.dumps(journey.rows, sort_keys=True).encode()))
        grading.write_private(self.folder, grading.REPLIES, journey.replies)
        grading.write_private(self.folder, grading.ASSESSMENTS, journey.assessments)
        written = results.write(self.folder, trace=trace)
        raw = read_file(self.folder, "results.json", compare.MAX_BYTES)
        doc = compare.parse(raw)
        if (written != doc or doc["run"]["target"] != s["url"]
                or project(doc, self.view["questions"]) != self.view["tasks"]):
            raise Problem("Published grades differ from the live trials.")
        if trace:
            self.view["trace"] = "saved" if results.trace_note == TRACE_WRITTEN else "missing"
        self.view["complete"] = doc["run"]["complete"]
        self.publish("Results verified", doc=doc, digest=digest(raw))

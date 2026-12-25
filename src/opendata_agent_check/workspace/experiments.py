"""One bounded question or task job on the workspace worker. No browser-supplied paths."""

from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
import re
import time

from .. import __version__, compare, netpolicy
from ..fetcher import Fetcher, Limits, ModelLimits
from ..observatory import clean
from ..redact import MARK, Redactor
from ..results import Results, TRACE_WRITTEN
from ..run import Options, Run
from ..sample import DEFAULT_SEED
from ..tasks import metrics, providers, questions as q, record, runner, shown, solver
from ..tasks.trace import Trace
from .engine import ACTIVE, LiveLog, Problem, Settings, Stopped, read_file, request_view, scan_diagnostic, target_url
from .journey import Journey, Probe
from . import calculation, grading, operations, procurement, selection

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
          evidence="off", scope_guide=False):
    if procurement.guide_version(scope_guide) == procurement.BRIEF and aggregates:
        raise Problem("The brief procurement guide requires fetch only.")
    if conditions is None:
        conditions = [DIRECT, GUIDED]
    if (not isinstance(selected, list) or not 1 <= len(selected) <= 15
            or not all(isinstance(x, str) for x in selected) or len(set(selected)) != len(selected)
            or conditions not in ([DIRECT], [GUIDED], [DIRECT, GUIDED])
            or guidance not in ("adapter", "portal") or model not in w.models
            or evidence not in ("off", *shown.GRANT_MODES)
            or type(aggregates) is not bool or type(trace) is not bool or type(consent) is not bool or not isinstance(baseline, str)):
        raise Problem("Review the question selection, model and access methods.")
    if evidence in shown.GRANT_NATIVE and guidance != "adapter":
        raise Problem("Use the PortalScope API guide to isolate native metadata delivery.")
    if model != "scripted" and not consent:
        raise Problem("Confirm sending this run to the selected local model.")
    for value, low, high in ((attempts, 1, 3), (tokens, 10000, 2000000), (seconds, 1, 3600),
                             (interval, 0, 30), (budget, 1, 200)):
        if type(value) is not int or not low <= value <= high:
            raise Problem("Review the trial count and budgets.")
    return conditions


def start(w, nonce, source, selected, model="scripted", conditions=None, attempts=1, guidance="adapter",
          budget=120, interval=1, tokens=100000, seconds=600, trace=False, baseline="", consent=False, aggregates=False,
          evidence="off", scope_guide=False):
    conditions = validate_options(w, selected, model, conditions, attempts, guidance, budget, interval, tokens,
                                  seconds, trace, baseline, consent, aggregates, evidence, scope_guide)
    with w.lock:
        row = w.lookup(source)
        if row.get("kind") != "questions" or row["state"] != "finished":
            raise Problem("Choose a finished question set.")
        url = target_url(row["settings"]["url"], w.sites)
        settings = dict(url=url, source=source, selected=selected, model=model, conditions=conditions,
                        attempts=attempts, guidance=guidance, budget=budget, interval=interval, tokens=tokens,
                        seconds=seconds, trace=trace, baseline=baseline, finding=row["settings"]["finding"])
        if scope_guide:
            settings["scope_guide"] = scope_guide
        if aggregates:
            settings["aggregates"] = True
        if evidence != "off":
            settings["evidence"] = evidence
        existing = w._existing(nonce, settings)
        if existing:
            return existing
        if baseline:
            old = w.lookup(baseline)
            if old.get("kind") != "agent" or old["state"] != "finished" or old["settings"]["url"] != url:
                raise Problem("Choose a finished agent test on this target.")
        questions, portal = load_set(w, row)
        chosen = validate_selection(w, questions, portal, url, selected, model, trace, evidence, aggregates, scope_guide)
        if row["settings"].get("sample_seed"):
            portal = dict(portal, sample_seed=str(row["settings"]["sample_seed"]))
        return w._enqueue(nonce, deepcopy(settings), Job(w).work, (chosen, portal), kind="agent")


def validate_selection(w, questions, portal, url, selected, model, trace, evidence, aggregates, scope_guide=False):
    """Check the same disclosure and tool constraints at preview and launch."""
    chosen = [item for item in questions if item.id in selected]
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
        **{k: section[k] for k in ("aggregate_tools", "aggregate_questions", "scope_guide", "manual_prompt") if k in section},
        "admission": [{k: item[k] for k in ("id", "status", "reason")} for item in section["questions"]]}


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
                       ("scope_guide", "procurement scope guidance"), ("tool_version", "PortalScope version")):
        if a.get(key) != b.get(key):
            issues.append(label)
    if menu(a) != menu(b):
        issues.append("aggregate tool availability")
    if set(a["conditions"]) != set(b["conditions"]) or set(a["conditions"]) - {DIRECT, GUIDED}:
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
    made = min(left["limits"]["attempts"], right["limits"]["attempts"])
    for row in result["conditions"]:
        name = row["condition"]
        pairs = compare._done(left, name, ids, made).keys() & compare._done(right, name, ids, made).keys()
        result["matched"].extend([key, name, n] for key, n in sorted(pairs))
        if models:
            supplied = {item["id"] for item in left["questions"] if item["template"] == q.HAND}
            keyed = sum(key in supplied for key, _ in pairs)
            row["grading"] = {"portal": len(pairs) - keyed, "supplied": keyed}
            for side, tasks in zip(row["runs"], (left, right)):
                matched = {(t["question"], t["attempt"]): t for t in tasks["trials"]
                           if t["condition"] == name and (t["question"], t["attempt"]) in pairs
                           and t["outcome"] in record.COMPLETED}
                side["scheduled"] = len(tasks["questions"]) * tasks["limits"]["attempts"]
                side["paired"] = {k: sum(t["outcome"] == k for t in matched.values()) for k in record.COMPLETED}
                side["paired_declined"] = sum(t["outcome"] == "no-answer" and t.get("declined") is True
                                              for t in matched.values())
    if models and result["comparable"] and not result["matched"]:
        result.update(comparable=False, why=["No shared graded completions."])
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

    def check(self):
        if self.w.cancel.is_set():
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
            self.requests.append(request_view(entry))
            self.publish(f"Portal request {entry['seq']} · {entry['status'] or entry['outcome']}")

    def connect(self, address, port, timeout):
        self.check()
        self.publish("Waiting for local model" if port == 1234 and self.real else "Waiting for portal", event=False)
        return (self.w.wiring.dial if self.w.wiring else netpolicy.dial)(address, port, timeout)

    def wait(self, duration):
        self.publish(f"Pacing · {duration:.1f} s", event=False)
        if self.w.wiring:
            self.w.wiring.sleep(duration)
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
            cap = model_cap or len(questions) * len(s["conditions"]) * s["attempts"] * solver.Limits().turns * (1 + providers.RETRIES)
            model_limits = ModelLimits(max_requests=cap, max_connects=2*cap)
            target = providers.target("openai", base_url=BASE, local=True)
        f = Fetcher(s["url"], allow_private=bool(local), resolver=resolver, dial=self.connect, sleep=self.wait,
                    ca_file=self.w.ca_file if local or self.w.wiring else None, redactor=redactor, log=log,
                    limits=Limits(max_requests=s["budget"], min_interval=s["interval"]),
                    model=target, model_limits=model_limits)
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
        journey = Journey(f, adapter, self.publish, trace)
        journey.manual = {i for i, item in enumerate(questions, 1) if item.kind == "manual"}
        evidence = s.get("evidence", "off")
        if evidence != "off":
            journey.reply_limit = 4000
            journey.check_conclusion = True
            journey.manual_version = shown.GRANT_MODES[evidence]
        self.view.update(journeys=journey.rows, trace="pending" if trace else "off")
        opts = runner.Options(conditions=tuple(s["conditions"]), attempts=s["attempts"], guidance=s["guidance"],
                              max_tokens=s["tokens"], max_seconds=s["seconds"])

        def progress(result, final=False):
            section = record.section(result, model=model, options=opts, questions_sha256=digest(body),
                                     redactor=redactor, hosted="operator" if self.real else None,
                                     local=self.real, model_limits=model_limits, model_id=identity,
                                     answer_formats=formats)
            for item, admission in zip(questions, section["questions"]):
                if item.template == q.HAND and admission["status"] == "asked":
                    admission["fingerprint"] = item.fingerprint
            if journey.manual:
                section["manual_prompt"] = shown.GRANT_MODES.get(evidence, shown.MANUAL_VERSION)
            if s.get("scope_guide"):
                section["scope_guide"] = procurement.guide_version(s["scope_guide"])
            if procurement_ids and s.get("aggregates"):
                section.update(aggregate_tools=procurement.VERSION, aggregate_questions=procurement_ids)
            elif aggregate_ids:
                section.update(aggregate_tools=operations.VERSION, aggregate_questions=aggregate_ids)
            results.set_tasks(section)
            doc = results.document()
            self.view["tasks"] = project(doc, self.view["questions"])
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
            self.task = runner.TaskRun(run, model, questions, opts, **args)
        result = self.task.go()
        self.check()
        progress(result, final=True)
        if procurement_ids:
            grading.write_private(self.folder, procurement.PROOF,
                                  digest(json.dumps(journey.rows, sort_keys=True).encode()))
        grading.write_private(self.folder, grading.REPLIES, journey.replies)
        grading.write_private(self.folder, grading.ASSESSMENTS, journey.assessments)
        written = results.write(self.folder, trace=trace)
        raw = read_file(self.folder, "results.json", compare.MAX_BYTES)
        doc = compare.parse(raw)
        if written != doc or project(doc, self.view["questions"]) != self.view["tasks"]:
            raise Problem("Published grades differ from the live trials.")
        if trace:
            self.view["trace"] = "saved" if results.trace_note == TRACE_WRITTEN else "missing"
        self.view["complete"] = doc["run"]["complete"]
        self.publish("Results verified", doc=doc, digest=digest(raw))

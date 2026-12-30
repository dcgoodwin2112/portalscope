"""Matched native discovery runs. Only the registered local grant fixtures and local models."""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

from opendata_agent_check.aggregates import EvidenceError, require, unique
from opendata_agent_check.tasks.model import CATEGORIES, Call, ProviderError
from opendata_agent_check.redact import Redactor
from opendata_agent_check.tasks import fetchtool, providers, questions, shown, solver, trace
from opendata_agent_check.tasks.budget import Budget
from . import discovery_api as api, search_delivery, search_trace, written_evidence
from .grant_benchmark import CASES, generate, grade, summarize
from .grant_portals import connect, inspect, table
from .protocol import QUESTION, REVIEW, SYSTEM, Recorder

TRIAL_TOKENS = 100000
DEFAULT_REPLY_TOKENS = 4096  # Also the effective limit for archived v1 studies.
MODELS = {"gemma": "google/gemma-4-e2b", "oss": "openai/gpt-oss-20b", "g31": "gemma-4-31b-it-mlx",
          "o120": "openai/gpt-oss-120b", "qwen": "qwen3.8-27b-mlx"}
ARMS = ("native", "guided", "optimized")
ROOT = Path("private/observatory/native-grants-v1")
DENIED = "Unsupported path or query for this dataset. Use a read-only native API path. Nothing was requested."
PREFIX = ("Use the portal's public API to locate the given dataset's table and verify the answer. "
          "Use only that dataset. Pages contain up to 100 records. Verify the full requested scope. ")
GUIDE = {
    "ckan": 'Find the table at /api/3/action/package_show?id=DATASET_ID in resources[0].id. '
            'Request /api/3/action/datastore_search?resource_id=TABLE_ID&limit=100&offset=0. '
            'Optional filter: &filters={"fiscal_year":2025,"currency":"USD"}.',
    "dkan": "Find the table at /api/1/metastore/schemas/dataset/items/DATASET_ID?show-reference-ids "
            "in distribution[0].identifier. Request /api/1/datastore/query/TABLE_ID?limit=100&offset=0. "
            "Optional filter: &conditions[0][property]=fiscal_year&conditions[0][value]=2025"
            "&conditions[1][property]=currency&conditions[1][value]=USD."
}
FIELDS = (" Replace placeholders with actual IDs. For row queries advance offset by the number of rows "
          "received until the total is covered. record_id identifies a source row, award_id the award, "
          "fiscal_year and currency give scope. amount can be null or shared by different awards.")


def schedule(model):
    for index, case in enumerate(CASES):
        for site in ("dkan", "ckan"):
            shift = (index + list(MODELS).index(model)) % 3
            arms = ARMS[shift:] + ARMS[:shift]
            for arm in (arms if site == "dkan" else reversed(arms)):
                yield dict(case=case, site=site, model=model, arm=arm)


def batch(model, followup=None):
    """Keep the original trial numbers. Each follow-up has its own storage and arm label."""
    require(followup in (None, "continuation", "serial-guided"))
    jobs = list(enumerate(schedule(model), 1))
    if followup:
        jobs = [(i, dict(j, arm=followup)) for i, j in jobs if j["arm"] == "guided"]
    return (ROOT / followup if followup else ROOT) / model, jobs, 1 if followup == "serial-guided" else 4


def next_page(request, data):
    """An optional client-generated link, never a portal URL or an automatic fetch."""
    offset = data["offset"] + len(data["records"])
    if offset >= data["total"] or not data["records"]:
        return None
    return request.path + "?" + urlencode(dict(request.args, offset=offset))


def coverage(case, events):
    """An overlap is counted once. Only projected results in a written model request count."""
    needed = {r["record_id"] for r in api.selection(case, api.SCOPE)}
    seen, offsets = set(), set()
    found = summary = filtered = False
    pages = 0
    for e in events:
        kind = e["kind"]
        if kind == "table":
            found = True
        elif kind == "summary":
            require(found)
            summary = True
        elif kind == "page":
            keys = e["filters"]
            require(isinstance(keys, list) and all(k in api.SCOPE for k in keys))
            start, size = e["offset"], e["limit"]
            require(type(start) is int and 0 <= start <= 202 and type(size) is int and 1 <= size <= api.PAGE)
            selected = api.selection(case, {k: api.SCOPE[k] for k in keys})
            rows = selected[start:start+size]
            require(e["rows"] == len(rows))
            found = True
            if rows:
                seen.update(r["record_id"] for r in rows)
                offsets.add(start)
                pages += 1
                filtered |= bool(keys)
        else:
            require(kind in ("root", "spec", "metadata", "help", "search"))
    full = needed <= seen
    return dict(found=found, rows=bool(seen), pages=pages, paged=len(offsets) > 1, filtered=filtered,
                covered=len(seen & needed), full=full, summary=summary, evidence=full or summary)


class LocalModel(providers.OpenAICompatible):
    def _read(self, body, document, attempts):
        try:
            if isinstance(document, dict):
                # Reject ambiguous identity before trusting a last-key-wins parse.
                json.loads(body.decode("utf-8-sig"), object_pairs_hook=unique)
            reply = super()._read(body, document, attempts)
        except (EvidenceError, ValueError, RecursionError):
            raise ProviderError("malformed", attempts) from None
        if reply.stop == "other" or (reply.stop == "tool" and not reply.calls):
            raise self._finish_error(reply, attempts)
        return reply

    def _finish_error(self, reply, attempts):
        return ProviderError("malformed", attempts)

    def _reply(self, document):
        require(document.get("model") == self.name)
        text, calls, stop = super()._reply(document)
        raw = document["choices"][0]["message"].get("tool_calls") or []
        # The protocol embeds a second JSON document in a string per tool call.
        checked = []
        for call, item in zip(calls, raw, strict=True):
            if call.arguments is not None:
                try:
                    json.loads(item["function"]["arguments"], object_pairs_hook=unique)
                except (ValueError, RecursionError, EvidenceError):
                    call = Call(call.id, call.name, None)
            checked.append(call)
        return text, checked, stop


class Journey(Recorder):
    def __init__(self, redactor, case):
        super().__init__(redactor)
        self.case = case
        self.refusals = []
        self.issued = []
        self.channel = None
        self.cause = None
        self.denial = "arguments"
        self.progress = None
        self.event = None

    def ran(self, turn, number, call, result, since):
        require(self.event is not None)
        event, self.event = self.event, None
        if (self.channel is not None and number == len(self.issued)
                and (self.issued[-1] in search_trace.RESULTS or self.issued[-1] == "table"
                     or self.issued[-1] in written_evidence.DATA)):
            self.channel.expect(turn, number, call, result, self.redactor)
        return event

    def not_run(self, turn, number, state, words, since=None):
        if state == "refused":
            self.issued.append(self.cause or self.denial)
            self.cause = None
            self.refusals.append(self.denial)
            self.denial = "arguments"

    def reply(self, turn, reply):
        if self.channel is not None:
            try:
                self.channel.delivery.history.observe(reply, len(self.issued))
            except Exception:
                self.channel.delivery.followup_failed = True
        super().reply(turn, reply)
        if self.progress:
            state = coverage(self.case, self.calls)
            self.progress(turn, state["found"], state["covered"], state["evidence"], len(self.refusals))
        if self.submitted:
            self.answers[-1].update(events=len(self.calls), delivered=coverage(self.case, self.calls)["evidence"])


class Tools(solver.Tools):
    manual_system = SYSTEM

    def __init__(self, adapter, case, arm, until=None):
        self.adapter, self.case, self.arm = adapter, case, arm
        self.log = Journey(adapter.fetcher.redactor, case)
        # Admission is separate from the agent's evidence.
        _, self.rows = inspect(adapter, case, until=until)
        self.gets = 0

    def definitions(self):
        tools = [dict(name="fetch", description="GET a native API path and query for this dataset. "
                      "Use a relative URL starting with /. Results are compact verified JSON projections.",
                      schema=dict(type="object", properties={"url": {"type": "string"}},
                                  required=["url"], additionalProperties=False))]
        if self.arm == "optimized":
            tools.append(dict(name="duplicate_amounts", description="After discovering the table, get verified "
                              "FY2025 USD award and distinct amount counts, repeated groups and IDs, copies, "
                              "exclusions and missing values across all pages.",
                              schema=dict(type="object", properties={"table_id": {"type": "string"}},
                                          required=["table_id"], additionalProperties=False)))
        return tools

    def run(self, name, arguments, until):
        if name == "duplicate_amounts" and self.arm == "optimized":
            if not coverage(self.case, self.log.calls)["found"] or arguments != {
                    "table_id": table(self.adapter.platform, self.case)}:
                self.log.denial = "summary-id"
                return solver.Result(refusal="Discover the table ID through the portal API first.")
            data = summarize(self.rows)
            event = dict(kind="summary")
            self.log.issued.append("summary")
        elif name == "fetch" and set(arguments) == {"url"}:
            try:
                request = api.route(self.adapter.platform, self.case, arguments["url"])
            except api.Unsupported as exc:
                if isinstance(exc, api.SearchDenied):
                    self.log.cause = exc.args[0]
                self.log.denial = api.rejection(self.adapter.platform, self.case, arguments["url"])
                return solver.Result(refusal=DENIED)
            self.gets += 1
            if request.kind == "search":
                data = self._search(request, until)
            else:
                data = api.fetch(self.adapter, self.case, request, until)
                self.log.issued.append(request.kind)
            event = dict(kind=request.kind)
            if request.kind == "search" and "resources" in data:
                event = dict(kind="table")
            if request.kind == "page":
                if self.log.channel is not None and self.adapter.platform == "dkan":
                    try:
                        if request.path == api.STORE + api.dataset("dkan", self.case) + "/0":
                            self.log.channel.delivery.history.dataset_pages.append(len(self.log.issued))
                    except Exception:
                        self.log.channel.delivery.followup_failed = True
                if self.arm == "continuation":
                    data["next"] = next_page(request, data)
                event.update(offset=data["offset"], limit=data["limit"], rows=len(data["records"]),
                             filters=sorted(request.filters))
        else:
            return solver.Result(refusal=DENIED)
        text = json.dumps(data, separators=(",", ":"))
        require(shown.preview(text, self.log.redactor) == (text, len(text)))
        self.log.event = event
        return solver.Result("Verified portal data.", text)

    def _search(self, request, until):
        entries = getattr(getattr(self.adapter.fetcher, "log", None), "entries", None)
        start = len(entries) if isinstance(entries, list) else None
        self.log.issued.append("uncertain")
        try:
            data = api.fetch(self.adapter, self.case, request, until)
        except Exception:
            # A missing or unusable log must not mask the original cancellation or error.
            try:
                self.log.issued[-1] = search_trace.failure(entries, start)
            except Exception:
                pass  # leave dispatch uncertain
            raise
        hit = "resources" in data if self.adapter.platform == "ckan" else bool(data.get("matches"))
        self.log.issued[-1] = "match" if hit else "unmatched"
        return data

    def correction(self):
        if len(self.log.answers) == 1:
            a = self.log.answers[0]
            if not grade(a["text"], self.rows, a["delivered"])["passed"]:
                return REVIEW


REASONS = {
    "ungraded": ("manual-review",),
    "provider-error": tuple(c for c in CATEGORIES if c != "budget"),
    "limit": ("tool-calls", "turns", "output-tokens", "time", "tokens", "model-requests", "data"),
}


def scores(record):
    case, events, answers = record["case"], record["events"], record["answers"]
    require(isinstance(events, list) and isinstance(answers, list) and len(answers) <= 2)
    for field in ("requests", "turns", "tool_calls", "gets", "refused", "tokens_in", "tokens_out", "estimated"):
        require(type(record[field]) is int and record[field] >= 0)
    require(len(events) + record["refused"] <= record["tool_calls"] <= 8)
    require(len(record["refusals"]) == record["refused"] and all(
        reason in ("arguments", "invalid-url", "query-or-id", "other-route", "summary-id")
        for reason in record["refusals"]))
    require(record["turns"] <= record["requests"] <= 12 and record["turns"] >= len(answers))
    require(sum(e["kind"] != "summary" for e in events) <= record["gets"] <= record["tool_calls"])
    require(not events or record["requests"] >= 2)
    progress = coverage(case, events)
    if record["finished"]:
        require(record["outcome"] == "ungraded" and record["turns"] == record["requests"])
        minimum = int(bool(record["tool_calls"]))
        require(minimum <= record["turns"] - len(answers) <= record["tool_calls"])
        require(record["tool_calls"] == len(events) + record["refused"])
        require(record["gets"] == sum(e["kind"] != "summary" for e in events))
    require(record["reason"] in REASONS.get(record["outcome"], ()))
    require(record["outcome"] != "provider-error" or not record["finished"])
    require(record["arm"] == "optimized" or not progress["summary"])
    rows = generate(case)
    previous = 0
    batches = 0
    first = None
    for a in answers:
        n = a["events"]
        require(type(n) is int and previous <= n <= len(events))
        require(a["delivered"] is coverage(case, events[:n])["evidence"])
        if n > previous:
            batches += 1
            if (any(e["kind"] == "summary" for e in events[previous:n])
                    and not coverage(case, events[:previous])["found"]):
                batches += 1
        if first is None:
            first = grade(a["text"], rows, a["delivered"])["passed"]
        previous = n
    finished = record["finished"]
    require(type(finished) is bool and (not finished or
            (answers and previous == len(events) and record["reason"] == "manual-review")))
    require(not first or (finished and len(answers) == 1))
    if finished:
        require(record["turns"] >= len(answers) + batches)
        require(first or len(answers) == 2 or record["tool_calls"] == 8 or record["turns"] == 12)
    result = grade(answers[-1]["text"] if finished else "", rows, finished and progress["evidence"])
    return dict(**progress, **result, first=bool(first), retry=len(answers) == 2)


def run(job, *, identifier=None, connection=None, until=None, progress=None, reply_tokens=DEFAULT_REPLY_TOKENS, issued=None, delivery=None):
    site, case, arm = job["site"], job["case"], job["arm"]
    start = time.monotonic()
    identifier = identifier or MODELS[job["model"]]
    adapter = connect(site, model=True, until=until, **(connection or {}))
    tools = Tools(adapter, case, arm, until)
    return _solve(job, tools, identifier, start, until, progress, reply_tokens, issued, delivery)


def _solve(job, tools, identifier, start, until=None, progress=None, reply_tokens=DEFAULT_REPLY_TOKENS,
           issued=None, delivery=None):
    site, case, arm = job["site"], job["case"], job["arm"]
    adapter = tools.adapter
    log = tools.log
    log.progress = progress
    if issued is not None:
        log.issued = issued
    delivery = delivery or search_delivery.Delivery()
    log.channel = search_delivery.Channel(adapter.fetcher.model_channel(), delivery)
    model = LocalModel(log.channel, identifier, retries=0)
    question = questions.Question("discovery-v1", "grant-v1", "manual", PREFIX + QUESTION,
                                  (("platform", site.upper()), ("dataset_id", api.dataset(site, case))))
    guide = None if arm == "native" else fetchtool.Guidance("adapter", text=GUIDE[site]+FIELDS)
    try:
        trial = solver.solve(model, question, questions.Key("manual", ""), arm, tools,
                             Budget(TRIAL_TOKENS, until or time.monotonic() + 360),
                             solver.Limits(max_tokens=reply_tokens), log.redactor,
                             guidance=guide, trace=log)
    finally:
        log.channel.pending.clear()
        log.channel = None
    record = dict(**job, identifier=identifier, version=1, events=log.calls, answers=log.answers,
                  reason=trial.reason, outcome=trial.outcome, requests=trial.requests, gets=tools.gets,
                  refused=len(log.refusals), refusals=log.refusals, turns=trial.turns, tool_calls=trial.tool_calls,
                  tokens_in=trial.tokens_in, tokens_out=trial.tokens_out, estimated=trial.tokens_estimated,
                  seconds=round(time.monotonic()-start, 3), finished=trial.reason == "manual-review" and log.submitted)
    record["score"] = scores(record)
    record["searchTrace"] = search_trace.capture(log.issued, site, record, delivery=delivery)
    record["evidenceTrace"] = written_evidence.capture(record, delivery)
    return record


def read(file, job):
    require(file.stat().st_size < 320000)
    return validate(json.loads(file.read_text(), object_pairs_hook=unique), job)


def validate(r, job, identifier=None):
    require(all(r[k] == v for k, v in job.items()) and r["identifier"] == (identifier or MODELS[job["model"]]) and type(r["version"]) is int
            and r["version"] == 1)
    require(type(r["seconds"]) in (int, float) and 0 <= r["seconds"] < 3600)
    redactor = Redactor()
    for a in r["answers"]:
        text = a["text"]
        require(isinstance(text, str) and len(text) <= 12000)
        clean = trace._ADDRESS.sub("REDACTED", trace.visible(text))
        require(redactor.text(clean, limit=12000) == text)
    require(json.dumps(scores(r), sort_keys=True) == json.dumps(r["score"], sort_keys=True))
    if "searchTrace" in r:
        search_trace.check(r["searchTrace"], r["site"], r)
    if "evidenceTrace" in r:
        written_evidence.check(r["evidenceTrace"], r, "events")
    return r


def execute(dest, i, job):
    p = dest / f"{i:03}.json"
    if p.exists():
        read(p, job)
        return
    record = run(job)
    with p.open("x") as out:
        json.dump(record, out)
    print(i, job["site"], job["case"], job["arm"], record["reason"], record["seconds"], flush=True)
    if record["outcome"] == "provider-error" and record["reason"] not in ("malformed", "timeout"):
        raise RuntimeError("Provider unavailable")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--run-local-model", required=True, action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--continuation", action="store_const", dest="followup", const="continuation",
                      help="Separate guided follow-up with an explicit next-page link")
    mode.add_argument("--serial-guided", action="store_const", dest="followup", const="serial-guided",
                      help="Repeat guided trials one at a time, without next-page links")
    parser.add_argument("--resume", action="store_true", help="Check prior trials and run only missing cells")
    args = parser.parse_args()
    dest, jobs, workers = batch(args.model, args.followup)
    dest.mkdir(mode=0o700, parents=True, exist_ok=args.resume)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for start in range(0, len(jobs), workers):
            results = [pool.submit(execute, dest, i, job) for i, job in jobs[start:start+workers]]
            for result in results:
                try:
                    result.result()
                except Exception:
                    raise SystemExit("Stopped. Check the registered portal fixtures, local provider and records.") from None


if __name__ == "__main__":
    main()

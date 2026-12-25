"""One explicitly requested second chance for a no-call local grant attempt.

The recording can establish eligibility. It never supplies a destination,
tool, argument, model name, prompt fragment or answer to the new conversation.
"""

import json
import time

from .. import aggregates, observatory, tracepage
from ..adapters import ADAPTERS
from ..adapters.aggregates import TABLES, operation_url
from ..fetcher import Fetcher, Limits, ModelLimits
from . import evidence, grouped, paths, providers, quality, questions, record, shown, solver
from .budget import Budget
from .fetchtool import Guidance
from .trace import Trace

BASE = "http://127.0.0.1:1234/v1"
MODELS = {"gemma": "google/gemma-4-e2b", "gpt-oss": "openai/gpt-oss-20b"}
OP = "grouped_counts"
FEEDBACK = ("Your previous response was held because no portal query was recorded. "
            "You have one opportunity to call grouped_counts for the table in the question "
            "and field award_type. Use its complete result to answer in the requested format. "
            "If you cannot verify the counts, give NO ANSWER.")


def recording(directory, platform, model, attempt):
    """Bind either recovery to one snapshot of the original local grouped trial."""
    trace = tracepage.read(directory)
    doc = trace["results"]
    view = observatory.tasks(doc)
    tasks = doc["tasks"]
    saved = tasks["model"]
    name = MODELS[model]
    require = paths.require
    require(view["platform"] == platform and not view["path"] and
            view["origin"] == doc["run"]["origin"] == aggregates.ORIGINS[platform])
    require(saved["local"] is True and saved["provider"] == "openai" and saved["name"] == name
            and saved["id"] == record.identity("openai", name, BASE) and saved["max_tokens"] == 4096)
    require(set(tasks["conditions"]) == {"fetch-guided"} and tasks["judge"] is None
            and len(tasks["questions"]) == 1 and 1 <= attempt <= tasks["limits"]["attempts"])
    op, supplied, sentence = paths.targets(platform, tasks["questions"])[0]
    require(op == OP and supplied and trace["requests"] is not None and not trace["cut"])
    require(trace["data_tracking"] and tasks["tool_version"] == trace["tool_version"]
            and tasks["guidance"] == "adapter" and trace["prompt_version"] == tasks["prompt_version"])
    row, trial = view["rows"][attempt - 1], trace["trials"][attempt - 1]
    asked = trial["asked"]
    protocol = row["answer_format"]
    require(protocol in (shown.LINE, shown.KEYED) and tasks["prompt_version"] == shown.version(protocol)
            and asked["answer_format"] == protocol and asked["sentence"] == sentence and not asked["fields"]
            and not asked.get("cut") and row["attempt"] == asked["attempt"] == attempt)
    require(asked.get("guidance") and not asked.get("guidance_data") and row["requests"] >= 1
            and trial["steps"][0]["turn"] == 1 and row["condition"] == "fetch-guided")
    return trace, view, row, trial, protocol


def original(directory, platform, model, attempt):
    """Require the pinned, table-supplied question and a complete, unused tool opportunity."""
    _, _, row, trial, protocol = recording(directory, platform, model, attempt)
    require = paths.require
    require(row["tool_calls"] == 0 and row["turns"] == 1 and row["outcome"] in record.COMPLETED
            and len(trial["steps"]) == 1 and trial["steps"][0]["kind"] == "reply"
            and trial["steps"][0]["stop"] == "end" and trial["steps"][0]["calls"] == 0
            and not trial["steps"][0].get("cut") and not trial["cut"] and not trial["end"].get("cut"))
    diagnostic = quality.from_trial(trial, row["outcome"], paths.GROUPS, shown.version(protocol), protocol=protocol)
    recorded = row["answer_quality"]
    # A masked reply cannot restore any facts. The trace can still establish
    # that no query ran, independently of whether the answer was readable.
    require(diagnostic["shape"] != "inconsistent" and (diagnostic["shape"] == "masked" or
            recorded == {"facts": diagnostic["facts"], "format": diagnostic["format"]}))
    return dict(grade=row["outcome"], facts=recorded["facts"], format=recorded["format"],
                protocol=protocol, accepted=False, evidence="no-call")


class LocalModel(providers.OpenAICompatible):
    def _reply(self, document):
        if document.get("model") not in (self.name, self.name.split("/")[-1]):
            raise ValueError("different model")
        return super()._reply(document)


class GroupQuery(solver.Tools):
    def __init__(self, adapter):
        self.adapter = adapter
        self.queried = self.verified = False

    def definitions(self):
        return [dict(name=OP, description="Return the row count for each different value of a field across the entire table.",
                     schema=dict(type="object", properties=dict(table_id=dict(type="string"), field=dict(type="string")),
                                 required=["table_id", "field"], additionalProperties=False))]

    def run(self, name, arguments, until):
        platform = self.adapter.platform
        if self.queried or name != OP or arguments != dict(table_id=TABLES[platform], field="award_type"):
            return solver.Result(refusal="No query was run.")
        self.queried = True
        try:
            doc = aggregates.read(self.adapter, operation_url(self.adapter, OP), "task-fetch", sql=platform == "ckan", task=True)
            result = aggregates.observed(platform, OP, doc, None)
            aggregates.require(result == paths.GROUPS)
        except aggregates.EvidenceError:
            return solver.Result(stop=("refused", "portal"))
        self.verified = True
        return solver.Result(data=json.dumps({"field": "award_type", OP: {k: result[k] for k in grouped.GRANT_CATEGORIES}}))


def follow_up(adapter, model, protocol, budget):
    """Keep the trial separate. A second reply cannot initiate another query."""
    question = questions._hand(paths.question(adapter.platform, OP, True))
    fmt = "json" if protocol == shown.KEYED else "line"
    question, = grouped.configure([question], adapter.platform, fmt)
    tools = GroupQuery(adapter)
    redactor = adapter.fetcher.redactor
    guide = Guidance("adapter", text=FEEDBACK)
    trace = Trace(redactor, adapter.fetcher.log, prompt_version=shown.version(protocol))
    trace.asked(1, 1, "fetch-guided", 1, question.asked(), guide)
    start = len(adapter.fetcher.log.entries)
    trial = solver.solve(model, question, question.hand, "fetch-guided", tools, budget,
                         solver.Limits(turns=2, tool_calls=1), redactor, guidance=guide, trace=trace)
    trace.end(trial)
    steps = trace.entries[1:-1]
    complete = not (trace.failed or trace.full or any(s.get("cut") for s in trace.entries))
    captured = dict(steps=steps, cut=not complete, asked=dict(answer_format=protocol),
                    end=trace.entries[-1] if trace.entries else None)
    diagnostic = quality.from_trial(captured, trial.outcome, paths.GROUPS, shown.version(protocol), protocol=protocol)
    if trial.answer_quality != {k: diagnostic[k] for k in ("facts", "format")}:
        diagnostic = quality.result("unverified", protocol=protocol)
    sent = [r for r in adapter.fetcher.log.entries[start:] if r["purpose"] == "task-fetch" and r["sent"]]
    events = []
    if tools.queried:
        delivered = (complete and tools.verified and len(sent) == 1 and sent[0]["status"] == 200
                     and len(steps) == 3 and steps[1].get("requests") == [sent[0]["seq"]] and steps[1]["kind"] == "call"
                     and steps[1]["shown"] and steps[2]["kind"] == "reply" and steps[2]["turn"] == 2
                     and paths.tool_value(OP, paths.decode(steps[1].get("data"))) == paths.GROUPS)
        events.append(dict(operation=OP, call=1, turn=1, bound=True, exact=tools.verified,
                           result="returned" if tools.verified else "failed",
                           dispatch="confirmed" if delivered else "unknown"))
    item = dict(path="complete" if complete else "partial", quality=diagnostic, events=events)
    decision = evidence.assess(item, captured, paths.GROUPS, diagnostic)
    return dict(grade=trial.outcome, stop=trial.reason, facts=diagnostic["facts"], format=diagnostic["format"],
                decision=decision, queries=len(sent), attempted=tools.queried,
                tool_calls=trial.tool_calls, replies=trial.turns,
                requests=trial.requests, tokens_in=trial.tokens_in, tokens_out=trial.tokens_out,
                estimated=trial.tokens_estimated)


def run(directory, platform, model, attempt, ca_file):
    before = original(directory, platform, model, attempt)
    target = providers.target("openai", base_url=BASE, local=True)
    fetcher = Fetcher(aggregates.ORIGINS[platform], allow_private=True, ca_file=ca_file,
                      resolver=lambda host, port: ["127.0.0.1"], model=target,
                      model_limits=ModelLimits(max_requests=2, max_connects=4),
                      limits=Limits(max_requests=6, min_interval=0, max_redirects=0, max_bytes=1024 * 1024))
    fetcher.run_until = time.monotonic() + 180
    adapter = ADAPTERS[platform](fetcher)
    expected, _ = aggregates.source(adapter)
    aggregates.require(expected[OP] == paths.GROUPS)
    client = LocalModel(fetcher.model_channel(), MODELS[model], retries=0)
    after = follow_up(adapter, client, before["protocol"], Budget(16000, until=fetcher.run_until))
    return dict(version="portalscope/grant-recovery/1", platform=platform, model=model, attempt=attempt,
                before=before, after=after, recovered=after["decision"]["accepted"])

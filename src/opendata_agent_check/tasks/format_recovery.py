"""One local, tool-free correction of an independently verified grant reply."""

import time
from dataclasses import replace

from .. import aggregates
from ..fetcher import Fetcher, Limits, ModelLimits
from ..observatory import replay
from . import evidence, grouped, paths, providers, quality, questions, recovery, shown, solver
from .budget import Budget
from .trace import Trace

INSTRUCTION = ("Reformat the previous submission below. Preserve every category and its count. "
               "Do not calculate, look up or change any value. Return only the requested output. ")
LINE = ("Write exactly one line starting with ANSWER: followed by four integer counts separated by spaces. "
        "Omit category names. Use this order: " + ", ".join(grouped.GRANT_CATEGORIES) + ".")
JSON = ("Return a single JSON object with integer values and these exact keys: "
        + ", ".join(grouped.GRANT_CATEGORIES) + ". No Markdown, code fences or prefix.")


def original(directory, platform, model, attempt):
    """The evidence and text must come from the same fully checked attempt."""
    trace, view, row, trial, protocol = recovery.recording(directory, platform, model, attempt)
    replay.attach(view, trace)
    target = paths.targets(platform, trace["results"]["tasks"]["questions"])[0]
    item = paths.measure(platform, view["origin"], "tools", row, trial, trace["requests"], target)
    paths.require(row["turns"] == trial["steps"][-1]["turn"] and row["tool_calls"] == len(item["events"])
                  and row["requests"] >= row["turns"] and row["outcome"] in ("wrong", "no-answer"))
    diagnostic = quality.from_trial(trial, row["outcome"], paths.GROUPS, shown.version(protocol), protocol=protocol)
    paths.require(diagnostic["facts"] is True and diagnostic["format"] is False
                  and row["answer_quality"] == {"facts": True, "format": False})
    item["quality"] = diagnostic
    decision = evidence.assess(item, trial, paths.GROUPS, diagnostic)
    paths.require(decision["reason"] == "invalid-format" and decision["evidence"] == "confirmed")
    before = dict(grade=row["outcome"], facts=True, format=False, protocol=protocol, shape=diagnostic["shape"],
                  evidence=decision["evidence"], call=decision["call"], received_turn=decision["received_turn"])
    return before, trial["steps"][-1]["text"]


def correction(platform, model, protocol, text):
    """Input is only the previous answer. The reference is used exclusively for checks."""
    paths.require(protocol in (shown.LINE, shown.KEYED))
    check = quality.grouped_check(text, paths.GROUPS, protocol)
    paths.require(check["facts"] is True and check["format"] is False)
    target = providers.target("openai", base_url=recovery.BASE, local=True)
    fetcher = Fetcher(aggregates.ORIGINS[platform], resolver=lambda host, port: ["127.0.0.1"],
                      model=target, limits=Limits(max_requests=0, max_redirects=0),
                      model_limits=ModelLimits(max_requests=1, max_connects=1))
    client = recovery.LocalModel(fetcher.model_channel(), recovery.MODELS[model], retries=0)
    base = questions._hand(paths.question(platform, recovery.OP, True))
    question = replace(base, sentence=INSTRUCTION + (LINE if protocol == shown.LINE else JSON),
                       categories=grouped.GRANT_CATEGORIES, answer_format=protocol,
                       fields=(("previous submission", text),))
    trace = Trace(fetcher.redactor, prompt_version=shown.version(protocol))
    trace.asked(1, 1, "alone", 1, question.asked())
    trial = solver.solve(client, question, question.hand, "alone", solver.Tools(),
                         Budget(8000, until=time.monotonic() + 120), solver.Limits(turns=1, tool_calls=0),
                         fetcher.redactor, trace=trace)
    trace.end(trial)
    paths.require(all(entry["purpose"] == "model" for entry in fetcher.log.entries))
    complete = (not trace.failed and not trace.full and len(trace.entries) == 3
                and not any(e.get("cut") for e in trace.entries) and trial.requests == trial.turns == 1
                and trial.tool_calls == 0 and trial.outcome in ("correct", "wrong", "no-answer"))
    facts = valid = None
    if complete:
        asked, reply, end = trace.entries
        capture = dict(asked=asked, steps=[reply], cut=False, end=end)
        result = quality.from_trial(capture, trial.outcome, paths.GROUPS, shown.version(protocol), protocol=protocol)
        if trial.answer_quality == {"facts": result["facts"], "format": result["format"]}:
            facts, valid = result["facts"], result["format"]
    if facts is False:
        reason = "counts-changed"
    elif facts is not True:
        reason = "unverified"
    elif valid is not True:
        reason = "invalid-format"
    elif trial.outcome != "correct":
        reason = "grade-mismatch"
    else:
        reason = "verified"
    return dict(grade=trial.outcome, stop=trial.reason, facts=facts, format=valid, reason=reason,
                accepted=reason == "verified", portal_requests=0, tool_calls=trial.tool_calls, requests=trial.requests,
                tokens_in=trial.tokens_in, tokens_out=trial.tokens_out, estimated=trial.tokens_estimated)


def run(directory, platform, model, attempt):
    before, text = original(directory, platform, model, attempt)
    after = correction(platform, model, before["protocol"], text)
    return dict(version="portalscope/format-recovery/1", platform=platform, model=model, attempt=attempt,
                before=before, after=after, recovered=after["accepted"])

"""One follow-up diagnostic with a native catalogue request and native numbered read."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time

from tools import catalogue_qualification as q

VERSION = "catalogue-functions/1"
SYSTEM = q.INTRO + """Call catalogue once with no arguments or prose to request the candidate list.
Then call read once with the integer number of exactly one table. After reading the result
reply {"rows":N} with the integer answer. No other keys, tools or prose. No second choice."""
READ = dict(name="read", description="Read the row count of one numbered table.",
            schema=dict(type="object", properties=dict(number=dict(type="integer",minimum=1,maximum=4)),
                        required=["number"], additionalProperties=False))
METHOD = "functions"


class FunctionModel(q.source.FixedModel):
    """Reject noncanonical or duplicate arguments before the provider's dict loses them."""

    def _reply(self, document):
        text, calls, stop = super()._reply(document)
        if len(calls) == 1 and calls[0].name == "read":
            raw = document["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"]
            try:
                pairs = json.loads(raw, object_pairs_hook=list) if type(raw) is str and len(raw) <= 256 else []
            except (ValueError, RecursionError):
                pairs = []
            if (not isinstance(pairs, list) or len(pairs) != 1 or not isinstance(pairs[0],tuple)
                    or pairs[0][0] != "number" or type(pairs[0][1]) is not int):
                calls = [q.providers.Call(calls[0].id, "read", None)]
        return text, calls, stop


def ordinal(reply):
    if reply.stop != "tool" or reply.text.strip() or len(reply.calls) != 1:
        return None
    call, = reply.calls
    if call.name != "read" or not isinstance(call.arguments,dict) or set(call.arguments) != {"number"}:
        return None
    n = call.arguments["number"]
    return n if type(n) is int and 1 <= n <= 4 else None


def turn(history, name, args, result):
    call = q.providers.Call("call_" + name + "_1",name,args)
    history.append(dict(role="assistant",calls=[call]))
    history.append(q.message("tool",result,id=call.id))


def trial(slot, fixtures, provider):
    payload, records, target = q.prepare(slot,fixtures)
    history = [q.message("user",payload)]
    meter = q.Meter()
    deadline = time.monotonic() + q.source.SECONDS
    status = dict(entry="pending", exposed=False, read=False, phase="access", error=None)
    chosen = None

    def ask(tools):
        return provider.complete(SYSTEM,history,tools,q.source.TOKENS,gate=meter,until=deadline)

    def finish(reason, text=""):
        delivered = status["read"] and not status["error"]
        score = q.source_score.score(records[target-1]["rows"],target,chosen,delivered,text)
        return dict(**slot, **status, **vars(meter), **score, outcome=reason)

    try:
        reply = ask([q.TOOL])
        status["entry"] = q.access(reply,"tool")
        if status["entry"] != "accepted":
            return finish("access-failed",reply.text if reply.stop=="end" and not reply.calls else "")
        cards = [dict(number=i,**r["card"]) for i,r in enumerate(records,1)]
        turn(history,"catalogue",{},dict(catalogue=cards))
        status["phase"] = "selection"
        reply = ask([READ])
        status["exposed"] = True
        chosen = ordinal(reply)
        if chosen is None:
            reason = "length" if reply.stop=="length" else "invalid-call" if reply.calls else "no-call"
            return finish(reason,reply.text if reply.stop=="end" and not reply.calls else "")
        status.update(phase="answer",read=True)
        turn(history,"read",dict(number=chosen),dict(number=chosen,records=records[chosen-1]["rows"]))
        reply = ask([])
        if reply.stop != "end" or reply.calls:
            return finish("length" if reply.stop=="length" else "unexpected-stop")
        return finish("answer" if reply.text.strip() else "empty",reply.text)
    except q.providers.ProviderError as exc:
        status["error"] = exc.category
        return finish("adapter-error")


def local_model(slot):
    target = q.providers.target("openai",base_url=q.BASE,local=True)
    fetcher = q.Fetcher(q.ORIGINS[slot["site"]],allow_private=True,model=target,
                        model_limits=q.ModelLimits(max_requests=3,max_connects=6,call_seconds=60))
    return FunctionModel(fetcher.model_channel(),q.MODELS[slot["model"]],retries=0)


def schedule(fixtures):
    result = []
    for s in q.schedule(fixtures,("tool",)):
        shift = (2*q.study.MODELS.index(s["model"]) + q.study.SITES.index(s["site"])
                 + 2*list(fixtures).index(s["case"]))
        rotation = 1 + (s["rotation"]-1+shift) % 4
        result.append(s | dict(method=METHOD,rotation=rotation))
    return result


def preview(environment):
    fixtures = q.cases()
    slots = schedule(fixtures)
    original = q.plan(fixtures,slots,environment)
    digest = q.selection.digest([original, VERSION, SYSTEM, READ, hashlib.sha256(Path(__file__).read_bytes()).hexdigest()])
    return original | dict(version=VERSION,consent=digest)


def summarize(rows, slots):
    result = q.summary(rows,slots)
    passed = len(result["groups"]) == 4 and all(g["decision"]=="pass" for g in result["groups"])
    result["qualified"] = [METHOD] if passed else []
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consent")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    fixtures = q.cases()
    slots = schedule(fixtures)
    plan = preview(q.installation())
    if args.consent is None and args.out is None:
        print(json.dumps(plan, indent=2))
        return
    if args.consent != plan["consent"] or not args.out:
        parser.error("Preview first and supply the matching --consent and a new --out file.")
    rows = []
    with open(args.out,"x",encoding="utf-8",opener=lambda p,flags: os.open(p,flags,0o600)) as stream:
        def emit(data):
            print(json.dumps(data),file=stream,flush=True)
        emit(dict(plan=plan))
        for slot in slots:
            row = trial(slot,fixtures,local_model(slot))
            rows.append(row)
            emit(row)
            if row["error"]:
                break
        try:
            stable = q.installation() == plan["installation"]
        except (OSError,ValueError,KeyError,q.subprocess.SubprocessError):
            stable = False
        if not stable:
            emit(dict(excluded="installation-unverified"))
            raise SystemExit("Installation unverified. Exclude this run.")
        result = summarize(rows,slots)
        emit(result)
        print(json.dumps(result,indent=2))
        if len(rows) != len(slots) or any(r["error"] for r in rows):
            raise SystemExit("Incomplete schedule. No retries.")


if __name__ == "__main__":
    main()

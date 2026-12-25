"""Fresh local procurement trials with native publication and one evidence-aware continuation."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from itertools import product
import json
import os
from pathlib import Path
import secrets
import time

from opendata_agent_check.aggregates import ORIGINS, require, unique
from opendata_agent_check.discovery.grant_portals import connect
from opendata_agent_check.tasks import grader, questions, shown, solver
from opendata_agent_check.tasks.model import ProviderError
from opendata_agent_check.workspace.engine import read_file
from tools import procurement_browser as api, publish_procurement as pub, run_procurement_discovery as base

ROOT = Path("private/observatory/procurement-native-v1")
ARMS = (*base.ARMS, "native")
LIMITS = base.LIMITS
VERSION = "procurement-native/1"
REMINDERS = {
    "continue": "You saw available calculations but have not read rows or a calculation result. "
                "Continue using a relevant link to verify the answer, then give the requested answer line.",
    "format": "Use only the results already provided. End with ANSWER: followed by the number alone, "
              "or NO ANSWER if the evidence is insufficient. No more tools are available.",
}


def schedule():
    for block in base.schedule():
        first = block[0]
        # Each slot contains one of each arm across the four site/ledger combinations.
        offset = (first["round"]-1 + tuple(base.QUESTIONS).index(first["question"]) +
                  2*(first["model"]=="oss"))
        for slot in range(4):
            yield [dict(first, site=s, ledger=l, arm=ARMS[(slot+offset+i)%4])
                   for i,(s,l) in enumerate(product(ORIGINS,base.raw.TRANSFER))]


def protocol():
    return base.digest([VERSION, base.protocol(), ARMS, REMINDERS, {n:pub.manifest(n) for n in pub.NAMES},
                        "any-menu/no-data-or-missing-line/one-retry", "same-budget/no-tools-on-format/eight-active"])


def policy(arm, events, outcome, declined, calls, turns):
    """No question, ledger, expected value or success signal enters the choice."""
    if outcome not in base.GRADED or calls >= LIMITS["tool_calls"] or turns >= LIMITS["turns"]:
        return None
    visible = [e for e in events if e["delivered"]]
    menu = any(e["kind"]=="directory" or (e["kind"]=="dataset" and
               (arm in ("inline","native") and e["source"] in pub.NAMES)) for e in visible)
    if menu and not any(e["kind"] in ("rows","calculation") for e in visible):
        return "continue"
    if outcome=="no-answer" and not declined and any(e["kind"]=="calculation" for e in visible):
        return "format"
    return None


class Model(base.Observed):
    recovery = None

    def complete(self, system, messages, tools, max_tokens, gate=None, until=None):
        # Keep the exact first-answer counters from the solver's existing request budget.
        self.counters = gate.trial
        fixed = self.recovery == "format"
        if fixed:
            gate.estimate = solver._size(messages,[],system)//3 + max_tokens
        reply = super().complete(system, messages, [] if fixed else tools, max_tokens, gate=gate, until=until)
        if fixed and reply.calls:
            raise ProviderError("malformed", reply.attempts)
        return reply


class Browser(api.Browser):
    # The manual solver loop allows a follow-up without changing the numeric prompt or sending grading feedback.
    manual_system = shown.SYSTEM
    fingerprint = staticmethod(protocol)
    progress = staticmethod(base.metrics)
    expected = staticmethod(base.expected)

    def __init__(self, adapter, job, model, start):
        self.native = job["arm"] == "native"
        super().__init__(adapter, "rows" if job["arm"] in ("inline","native") else job["arm"])
        self.job, self.model, self.start = job, model, start
        self.identifier = secrets.token_hex(16)
        self.first = self.last = None
        self.reads = []

    def run(self, name, arguments, until):
        result = super().run(name,arguments,until)
        if not isinstance(result,api.Page) or result.event["kind"]!="dataset":
            return result
        source = result.event["source"]
        if self.arm == "linked":
            if source in pub.NAMES:
                return result
            # Keep the eight non-study distractors equally available without operations.
            data = json.loads(result.data)
            path = data.pop("PortalScope calculations")
            return replace(result, data=json.dumps(data,separators=(",",":")),
                           links={k:v for k,v in result.links.items() if k!=path})
        if source not in pub.NAMES or self.job["arm"]=="rows":
            return result
        published = pub.current(self.adapter,source,until) if self.native else pub.manifest(source)
        require(published is not None)
        data = json.loads(result.data)
        # Same presentation as the client control. Links and definitions must come from live metadata.
        data["PortalScope calculations"] = {k:published[k] for k in ("definitions","links")}
        links = dict(result.links)
        for address, pair in zip(published["links"],api.choices(source),strict=True):
            require(address == f"/calculate/{source}/{pair[0]}/{pair[1]}")
            links[address] = ("calculation",source,*pair)
        text = json.dumps(data,separators=(",",":"))
        require(shown.preview(text,self.adapter.fetcher.redactor)==(text,len(text)))
        if self.native:
            self.reads.append(dict(event=len(self.events),source=source,digest=base.digest(published)))
        return replace(result,data=text,links=links)

    def snapshot(self, t, outcome, reason=None, declined=False, answer=None):
        gap = self.first["turns"] if self.model.recovery else 0
        return dict(job=self.job,id=self.identifier,protocol=self.fingerprint(),first_request=self.model.first,
                    turns=t.turns,requests=t.requests,calls=t.tool_calls,refused=self.refused,
                    tokens=t.tokens_in+t.tokens_out,estimated=t.tokens_estimated,
                    milliseconds=round((time.monotonic()-self.start)*1000),events=list(self.events),
                    answer=answer,outcome=outcome,reason=reason,declined=declined,
                    progress=self.progress(self.job,self.events,published=pub.NAMES,gap=gap))

    def reply(self, turn, reply):
        if reply.calls or reply.stop!="end":
            return
        kind, value = grader.read(reply.text)
        self.numeric = None
        outcome = "no-answer"
        if kind=="answer":
            self.answer(value)
            key = questions.Key("number",str(self.expected(self.job)),tolerance="0")
            outcome = grader.grade(key,value)
        self.last = self.snapshot(self.model.counters,outcome,declined=kind=="declined",answer=self.numeric)
        if self.first is None:
            self.first = self.last

    def correction(self):
        if self.model.recovery:
            return None
        self.model.recovery = trigger(self.first)
        return REMINDERS.get(self.model.recovery)


def trigger(first):
    return policy(first["job"]["arm"],first["events"],first["outcome"],first["declined"],
                  first["calls"],first["turns"])


def validate(record,job):
    require(job["arm"] in ARMS and set(record)=={"initial","followup","recovery","publication"})
    initial, follow = record["initial"],record["followup"]
    base.validate(initial,job,published=pub.NAMES,fingerprint=protocol())
    return validate_history(record,job,trigger(initial),lambda row,gap: base.validate(
        row,job,published=pub.NAMES,gap=gap,fingerprint=protocol()))


def validate_history(record,job,action,check_followup):
    initial, follow = record["initial"],record["followup"]
    require(record["recovery"] == action and (follow is None)==(action is None))
    if action:
        gap = initial["turns"]
        check_followup(follow,gap)
        require(follow["id"]==initial["id"] and follow["turns"]>=gap)
        require(all(follow[k]>=initial[k] for k in ("requests","calls","refused","tokens","estimated","milliseconds")))
        count = len(initial["events"])
        require(base.same(follow["events"][:count],initial["events"]))
        require(all(e["turn"]>gap for e in follow["events"][count:]))
        if follow["requests"] == initial["requests"]:
            require(follow["tokens"]==initial["tokens"] and follow["estimated"]==initial["estimated"])
            require(follow["reason"]!="malformed")
        if follow["turns"] == gap+1 and (follow["outcome"] in base.GRADED or follow["reason"]=="output-tokens"):
            require(follow["calls"]==initial["calls"] and follow["refused"]==initial["refused"])
        if follow["turns"] == gap:
            require(follow["calls"]==initial["calls"] and follow["refused"]==initial["refused"])
            require(follow["outcome"]=="provider-error" or
                    (follow["outcome"]=="limit" and follow["reason"] in ("time","tokens","model-requests")))
        if follow["reason"] in ("tokens","model-requests"):
            # The gate can only stop a request after a tool turn or immediately after the reminder.
            required = set(range(gap+1,follow["turns"]+1))
            available = {e["turn"] for e in follow["events"][count:]}
            require(len(required - available) <= follow["refused"]-initial["refused"])
        if action=="format":
            if follow["turns"] > gap:
                require(follow["outcome"] in base.GRADED or follow["reason"]=="output-tokens")
            require(follow["calls"]==initial["calls"] and follow["requests"]<=initial["requests"]+1)
    last = follow or initial
    receipts = [dict(event=i,source=e["source"],digest=base.digest(pub.manifest(e["source"])))
                for i,e in enumerate(last["events"]) if job["arm"]=="native" and e["kind"]=="dataset"
                and e["source"] in pub.NAMES]
    require(base.same(record["publication"],receipts))
    return record


def run(job):
    record, _ = play(job, Browser, base.question(job))
    return validate(record,job)


def play(job, browser_type, question, model_type=Model):
    start = time.monotonic()
    until = start+LIMITS["seconds"]
    a = connect(job["site"],model=True,until=until,timeout=LIMITS["call_seconds"])
    model = model_type(a.fetcher.model_channel(),base.MODELS[job["model"]],retries=0)
    browser = browser_type(a,job,model,start)
    trial = solver.solve(model,question,questions.Key("manual",""),"discovery",browser,
                         base.Budget(LIMITS["tokens"],until),
                         solver.Limits(max_tokens=LIMITS["reply_tokens"],turns=LIMITS["turns"],
                                       tool_calls=LIMITS["tool_calls"]),a.fetcher.redactor,trace=browser)
    if trial.outcome=="ungraded":
        last = browser.last
        require(last and last["turns"]==trial.turns)
    else:
        last = browser.snapshot(trial,trial.outcome,trial.reason)
    return dict(initial=browser.first or last,followup=last if model.recovery else None,
                recovery=model.recovery,publication=browser.reads), browser


def load(root,job):
    require(root.absolute()==root.resolve())
    content=read_file(root,base.filename(job),131072)
    require(len(content)<=131072)
    return validate(json.loads(content,object_pairs_hook=unique),job)


def resume(job):
    path = ROOT/base.filename(job)
    if not path.exists():
        record = run(job)
        with path.open("x") as stream:
            json.dump(record,stream)
        final = record["followup"] or record["initial"]
        if final["outcome"]=="provider-error" and final["reason"] not in ("malformed","timeout"):
            raise RuntimeError("Local provider unavailable. Check LM Studio before resuming.")
    return load(ROOT,job)


def preview():
    base.preview()
    for site in ORIGINS:
        require(all(pub.inventory(site).values()))
        print(site, "all eight native manifests verified", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--run-local-models",action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    require(ROOT.absolute()==ROOT.resolve())
    preview()
    print("672 conversations · 3 rounds ·",", ".join(base.MODELS.values()),"·",", ".join(ARMS),flush=True)
    if args.run_local_models:
        ROOT.mkdir(parents=True,exist_ok=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for batch in schedule():
                for record in pool.map(resume,batch):
                    first = record["initial"]
                    final = record["followup"] or first
                    print(base.filename(first["job"]), first["outcome"],record["recovery"],final["outcome"],flush=True)


if __name__=="__main__":
    main()

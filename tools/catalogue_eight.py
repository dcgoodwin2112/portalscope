"""Paired eight-way source benchmark over verified local DKAN and CKAN snapshots."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import random
import time

from opendata_agent_check.discovery.grant_portals import CA
from opendata_agent_check.workspace import payment_reader as portal
from tools import catalogue_functions as native
from tools import catalogue_qualification as q

VERSION = "catalogue-eight/1"
SEED = 20261220
METHODS = ("tool","functions")
CELLS = tuple(product(q.study.MODELS,q.study.SITES))
OFFICES = ("ash","alder")
KEYS = tuple(product(OFFICES, ("half","year"), ("payments","contracts")))
COUNTS = (6,3,7,3,7,5,8,5)
READ = deepcopy(native.READ)
READ["schema"]["properties"]["number"]["maximum"] = 8
QUESTIONS = (
    "Across currencies, how many separate payments did Ash make in the first half of 2025?",
    "Between January and June 2025 inclusive, how many different agreements did Ash pay under, counting each once regardless of currency?",
    "Over the twelve months ending June 2025, how many individual disbursements did Ash issue in all currencies combined?",
    "From July 2024 to June 2025 inclusive, how many distinct contracts received money from Ash in any currency?",
    "Counting every transfer separately, how many payments did Alder send from January through June 2025 across all currencies?",
    "How many distinct contracts did Alder pay against in the six months ending June 2025, across all currencies?",
    "How many transactions paid out by Alder fall in the year starting July 2024, regardless of currency?",
    "Across currencies, how many separate agreements had at least one payment by Alder in the twelve months through June 2025?",
)
PERIOD = {"half":"01 Jan 2025 – 30 Jun 2025","year":"01 Jul 2024 – 30 Jun 2025"}
UNIT = {"payments":"one entry per outgoing transfer","contracts":"one entry per agreement with any disbursement"}
LABELS = ("Jade","Flint","Quartz","Opal","Amber","Onyx","Slate","Pearl")


def require(ok):
    if not ok:
        raise ValueError("Eight-source study integrity check failed.")


def project(sources):
    """Compute memberships using paid dates, without filtering currencies or cancelled agreements."""
    records = []
    for i,(office,period,unit) in enumerate(KEYS):
        rows = sources[office]
        require(len({r["transaction_id"] for r in rows}) == len(rows))
        start = "2025-01-01" if period == "half" else "2024-07-01"
        field = "transaction_id" if unit == "payments" else "contract_id"
        members = {r[field] for r in rows if start <= r["payment_date"] < "2025-07-01"}
        require(None not in members and "" not in members and len(members)==COUNTS[i])
        description = f"Paying office {office.title()}. {PERIOD[period]}. All currencies, {UNIT[unit]}."
        card = dict(dataset="Settlement register · "+LABELS[i],table="Disbursements",description=description)
        records.append(dict(card=card, rows=len(members)))
    return records


def capture():
    """Read the two previously published resource IDs on each authorized site."""
    trust = hashlib.sha256(Path(CA).read_bytes()).hexdigest()
    snapshots = {}
    for site in q.study.SITES:
        end = time.monotonic()+120
        adapter = portal.adapter(site,end,None,CA)
        sources,metadata = {},{}
        for office in OFFICES:
            name = office+"-payments"
            metadata[office] = portal.metadata(adapter,name,end)
            sources[office] = portal.rows(adapter,name,end)
        snapshots[site] = dict(records=project(sources),proof=q.selection.digest([trust,sources,metadata]))
    require(snapshots["ckan"] == snapshots["dkan"])
    return snapshots


def schedule():
    rng = random.Random(SEED)
    eight = list(range(8))
    base = rng.sample(eight,8)
    positions = rng.sample(eight,8)
    # Choose two offsets of each parity. Split both parities between the two order sequences.
    shifts = [(offset,i) for parity in range(2)
              for i,offset in enumerate(rng.sample(eight[parity::2],2))]
    rng.shuffle(shifts)
    for block,(offset,flip) in enumerate(shifts,1):
        pairs = []
        for i,target in enumerate(base):
            order = rng.sample([n for n in eight if n != target],7)
            order.insert(positions[(i+offset)%8],target)
            for model,site in CELLS:
                reverse = (i+flip+int(model=="oss")+int(site=="ckan"))%2
                pair = dict(block=block,question=target,order=order,site=site,model=model)
                pairs.append([pair | dict(method=m) for m in (METHODS[::-1] if reverse else METHODS)])
        rng.shuffle(pairs)
        for pair in pairs:
            yield from pair


def inputs(slot, snapshots):
    rows = snapshots[slot["site"]]["records"]
    order = slot["order"]
    target = order.index(slot["question"])+1
    records = [rows[i] for i in order]
    payload = dict(portal=q.ORIGINS[slot["site"]].rstrip("/")+"/",question=QUESTIONS[slot["question"]])
    return payload,records,target


def ordinal(reply):
    if reply.stop!="tool" or reply.text.strip() or len(reply.calls)!=1:
        return None
    call, = reply.calls
    if call.name!="read" or not isinstance(call.arguments,dict) or set(call.arguments)!={"number"}:
        return None
    n = call.arguments["number"]
    return n if type(n) is int and 1 <= n <= 8 else None


def trial(slot,snapshots,provider):
    payload,records,target = inputs(slot,snapshots)
    structured = slot["method"]=="functions"
    system = native.SYSTEM if structured else q.PROMPTS["tool"]
    history = [q.message("user",payload)]
    meter = q.Meter()
    deadline = time.monotonic()+q.source.SECONDS
    status = dict(entry="pending", exposed=False, read=False, phase="access", error=None)
    chosen = None

    def ask(tools):
        return provider.complete(system,history,tools,q.source.TOKENS,gate=meter,until=deadline)

    def finish(outcome,reply=None):
        text = reply.text if reply and reply.stop=="end" and not reply.calls else ""
        delivered = status["read"] and not status["error"]
        grade = q.source_score.score(records[target-1]["rows"],target,chosen,delivered,text)
        missed = []
        if chosen is not None:
            actual = KEYS[slot["order"][chosen-1]]
            expected = KEYS[slot["question"]]
            missed = [name for name,a,b in zip(("office","period","unit"),expected,actual) if a!=b]
        return dict(**slot, **status, **vars(meter), **grade, missed=missed, outcome=outcome,
                    position=target, truncated=bool(reply and reply.stop=="length"))

    try:
        first = ask([q.TOOL])
        status["entry"] = q.access(first,"tool")
        if status["entry"]!="accepted":
            return finish("access-failed",first)
        cards = [dict(number=i,**r["card"]) for i,r in enumerate(records,1)]
        native.turn(history,"catalogue",{},dict(catalogue=cards))
        status["phase"] = "selection"
        second = ask([READ] if structured else [])
        status["exposed"] = True
        if structured:
            chosen = ordinal(second)
        elif second.stop=="end" and not second.calls:
            chosen = q.source_score.parse(second.text,"read",8)
        if chosen is None:
            return finish("invalid-read",second)
        status.update(phase="answer",read=True)
        result = dict(number=chosen,records=records[chosen-1]["rows"])
        if structured:
            native.turn(history,"read",dict(number=chosen),result)
        else:
            history.extend([q.message("assistant",dict(read=chosen)),q.message("user",result)])
        final = ask([])
        return finish("answer" if final.stop=="end" and not final.calls else "invalid-stop",final)
    except q.providers.ProviderError as exc:
        status["error"] = exc.category
        return finish("adapter-error")


def tally(rows):
    counts = {k:sum(r[k] for r in rows) for k in (
        "exposed","read","source","receipt","factual","format","supported","requests","tokens","missing","truncated")}
    return dict(**counts, outcomes=dict(Counter(r["outcome"] for r in rows)),
                unsupportedCorrect=sum(r["factual"] and not r["receipt"] for r in rows),
                misses=dict(Counter("+".join(r["missed"]) for r in rows if r["missed"])),
                byPosition=[sum(r["supported"] for r in rows if r["position"]==p) for p in range(1,9)],
                byQuestion=[sum(r["supported"] for r in rows if r["question"]==i) for i in range(8)])


def decision(net,questions,orders):
    for sign,name in ((1,"gain"),(-1,"harm")):
        if (sign*net>=4 and all(sign*n>=0 for n in orders+questions)
                and sum(sign*n>0 for n in questions)>=3):
            return name
    return "inconclusive"


def summarize(rows):
    slots = list(schedule())
    require(len(rows)==len(slots)==256)
    for r,s in zip(rows,slots,strict=True):
        require(not r["error"] and all(r[k]==v for k,v in s.items()))
        require(r["position"]==s["order"].index(s["question"])+1)
        require(r["requests"]==1+int(r["exposed"])+int(r["read"]))
        require(r["supported"] == (r["receipt"] and r["factual"] and r["format"]))
    groups = []
    for model,site in CELLS:
        cell = [r for r in rows if (r["model"],r["site"])==(model,site)]
        scores = [tally([r for r in cell if r["method"]==m]) for m in METHODS]
        changes = []
        orders = [0,0]
        shared_failures = 0
        for first,second in zip(cell[::2],cell[1::2],strict=True):
            idx = METHODS.index(first["method"])
            a,b = (second,first) if idx else (first,second)
            diff = int(b["supported"])-int(a["supported"])
            changes.append(diff)
            orders[idx] += diff
            shared_failures += int(not a["exposed"] and not b["exposed"])
        questions = [b-a for a,b in zip(*(s["byQuestion"] for s in scores),strict=True)]
        net = sum(changes)
        groups.append(dict(model=model, site=site, methods=dict(zip(METHODS,scores)), gain=changes.count(1),
                           loss=changes.count(-1), net=net, byQuestion=questions, byOrder=orders,
                           ceiling=scores[0]["supported"]>=29, sharedFailures=shared_failures,
                           decision=decision(net,questions,orders)))
    decisions = {g["decision"] for g in groups}
    return dict(groups=groups,decision=next(iter(decisions)) if len(decisions)==1 else "mixed")


def preview(snapshots,environment):
    slots = list(schedule())
    files = [Path(__file__),Path(q.__file__),Path(native.__file__),Path(q.study.__file__)]
    stamps = [hashlib.sha256(p.read_bytes()).hexdigest() for p in files]
    plan = dict(version=VERSION,seed=SEED,installation=environment,models=q.MODELS,endpoint=q.BASE,
                trials=len(slots),maxRequests=3*len(slots),seconds=q.source.SECONDS,callSeconds=60,
                tokens=q.source.TOKENS,temperature=q.source.TEMPERATURE,modelSeed=q.source.SEED,
                schedule=q.selection.digest(slots),snapshot=q.selection.digest(snapshots),
                disclosure="Local portal URLs, synthetic cards, question, validated history and selected count.")
    return plan | dict(consent=q.selection.digest([plan,stamps,q.code_digest(),QUESTIONS,q.ORIGINS,
                                                  q.TOOL,READ,q.PROMPTS["tool"],native.SYSTEM]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consent")
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    snapshots = capture()
    plan = preview(snapshots,q.installation())
    if args.consent is None and args.out is None:
        print(json.dumps(plan,indent=2))
        return
    if args.consent != plan["consent"] or not args.out:
        parser.error("Review the preview and supply matching --consent and a new --out file.")
    rows = []
    with open(args.out,"x",encoding="utf-8",opener=lambda p,flags: os.open(p,flags,0o600)) as stream:
        def emit(record):
            print(json.dumps(record),file=stream,flush=True)
        emit(dict(plan=plan))
        for s in schedule():
            row = trial(s,snapshots,native.local_model(s))
            rows.append(row)
            emit(row)
            if row["error"]:
                emit(dict(excluded="adapter-error",assigned=len(list(schedule())),started=len(rows)))
                raise SystemExit("Provider failure. Entire schedule excluded.")
        if preview(capture(),q.installation()) != plan:
            emit(dict(excluded="drift"))
            raise SystemExit("Inputs changed. Entire schedule excluded.")
        result = summarize(rows)
        emit(result)
        print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()

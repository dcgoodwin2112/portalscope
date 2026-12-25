"""Local diagnostic and title-only experiment on the fixed eight payment views."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import random
import time

from opendata_agent_check.workspace import source_tools as staged
from tools import catalogue_eight as old

q = old.q
SEEDS = {"diagnostic":20261221, "titles":20261222}
ARMS = {"diagnostic":("typed","schema"), "titles":("neutral","explicit")}
SCHEMA = dict(type="json_schema",json_schema=dict(name="selection",strict=True,
              schema=dict(type="object",properties=dict(read=dict(type="integer",minimum=1,maximum=8)),
                          required=["read"],additionalProperties=False)))


def schedule(study):
    rng = random.Random(SEEDS[study])
    arms = ARMS[study]
    eight = list(range(8))
    base,positions = rng.sample(eight,8),rng.sample(eight,8)
    shifts = rng.sample(eight,8) if study=="titles" else [0]
    swaps = set(rng.sample(eight[::2],2)+rng.sample(eight[1::2],2))
    repeats = {}
    for block,offset in enumerate(shifts,1):
        batches = repeats.pop(block,[])
        for i,target in enumerate(base):
            order = rng.sample([n for n in eight if n!=target],7)
            order.insert(positions[(i+offset)%8],target)
            for model,site in old.CELLS:
                reverse = (i+(offset in swaps)+(model=="oss")+(site=="ckan"))%2
                common = dict(block=block,question=target,order=order,site=site,model=model)
                batches.append([common | dict(arm=arm,repeat=False) for arm in arms[::(-1 if reverse else 1)]])
                if study=="titles" and block in (1,2):
                    repeats.setdefault(block+5,[]).append([common | dict(arm=arms[block-1],repeat=True)])
        rng.shuffle(batches)
        for batch in batches:
            yield from batch


def explicit(snapshots):
    result = deepcopy(snapshots)
    for pool in result.values():
        for row,(office,period,unit) in zip(pool["records"],old.KEYS,strict=True):
            label = "Individual payment transactions" if unit=="payments" else "Distinct contracts paid"
            row["card"]["dataset"] = f"{office.title()} · {label} · {old.PERIOD[period]}"
    return result


def classify(reply):
    if reply.stop=="length":
        return "length"
    if reply.calls or reply.stop!="end":
        return "unexpected-action"
    text = reply.text.strip()
    if not text:
        return "empty"
    if q.source_score.parse(reply.text,"read",8) is not None:
        return "accepted"
    if "```" in text:
        return "fenced"
    try:
        value = json.loads(text)
    except (ValueError,RecursionError):
        return "malformed" if text[0] in "[{" else "non-json"
    if not isinstance(value,dict) or set(value)!={"read"}:
        return "shape"
    if type(value["read"]) is not int:
        return "noninteger"
    return "out-of-range" if not 1<=value["read"]<=8 else "encoding"


class Diagnostic(q.source.FixedModel):
    category = "absent"

    def _request(self, system, messages, tools, max_tokens):
        body = super()._request(system,messages,tools,max_tokens)
        if self.constrain and len(messages)==3:
            body["response_format"] = SCHEMA
        return body

    def complete(self, system, messages, *args, **kwargs):
        reply = super().complete(system,messages,*args,**kwargs)
        if len(messages)==3:
            self.category = classify(reply)
        return reply


def local(slot):
    target = q.providers.target("openai",base_url=q.BASE,local=True)
    fetcher = q.Fetcher(q.ORIGINS[slot["site"]],allow_private=True,model=target,
                        model_limits=q.ModelLimits(max_requests=3,max_connects=6,call_seconds=60))
    model = Diagnostic if slot["arm"] in ARMS["diagnostic"] else staged.Model
    return model(fetcher.model_channel(),q.MODELS[slot["model"]],retries=0)


def run(slot, snapshots, provider, *, question=None):
    if slot["arm"] in ARMS["diagnostic"]:
        provider.constrain = slot["arm"]=="schema"
        result = old.trial(slot | dict(method="tool"),snapshots,provider)
        return result | dict(category=provider.category)
    payload, records, target = old.inputs(slot,snapshots)
    if question is not None:
        payload["question"] = question
    meter = q.Meter()
    deadline = time.monotonic()+q.source.SECONDS

    def ask(history,tools):
        return provider.complete(staged.SYSTEM,history,tools,q.source.TOKENS,gate=meter,until=deadline)

    try:
        view = staged.challenge(payload["portal"],payload["question"],records,target,ask)
    except q.providers.ProviderError as exc:
        return dict(**slot,**vars(meter),error=exc.category)
    missed = []
    if view["chosen"] is not None:
        chosen = old.KEYS[slot["order"][view["chosen"]-1]]
        missed = [k for k,x,y in zip(("office","period","unit"),old.KEYS[slot["question"]],chosen) if x!=y]
    return dict(**slot,**vars(meter),**view["score"],error=None,position=target,missed=missed,
                exposed=view["stage"]!="start",read=view["delivered"],outcome=view["outcome"],
                truncated=view["outcome"]=="length")


def gate(delta, questions, orders, controls):
    noise = 8*max(abs(c["net"]) for c in controls.values())
    for sign,label in ((1,"gain"),(-1,"harm")):
        if (sign*delta>=8 and sign*delta>noise and min(sign*n for n in orders)>=0
                and sum(sign*n>0 for n in questions)>=4 and min(sign*n for n in questions)>=-1):
            return label
    return "inconclusive"


def flips(diffs):
    return dict(net=sum(diffs),gained=diffs.count(1),lost=diffs.count(-1))


def assess(study,rows):
    slots = list(schedule(study))
    old.require(len(rows)==len(slots))
    for r,s in zip(rows,slots,strict=True):
        old.require(not r["error"] and all(r[k]==v for k,v in s.items()))
        if study=="diagnostic":
            old.require(r["read"]==(r["category"]=="accepted"))
        old.require(r["position"]==s["order"].index(s["question"])+1)
        old.require(r["requests"]==1+int(r["exposed"])+int(r["read"]))
        old.require(r["supported"]==(r["receipt"] and r["factual"] and r["format"]))
    groups = []
    left,right = ARMS[study]
    for model,site in old.CELLS:
        cell = [r for r in rows if (r["model"],r["site"])==(model,site)]
        primary = [r for r in cell if not r["repeat"]]
        arms = {}
        for arm in (left,right):
            selected = [r for r in primary if r["arm"]==arm]
            arms[arm] = old.tally(selected)
            if study=="diagnostic":
                arms[arm]["categories"] = dict(Counter(r["category"] for r in selected))
        orders,questions,diffs = [0,0],[0]*8,[]
        for first,second in zip(primary[::2],primary[1::2],strict=True):
            reverse = first["arm"]==right
            a,b = (second,first) if reverse else (first,second)
            d = int(b["supported"])-int(a["supported"])
            orders[int(reverse)] += d
            questions[a["question"]] += d
            diffs.append(d)
        controls = {}
        if study=="titles":
            original = {(r["arm"],r["block"],r["question"]):r["supported"] for r in primary}
            for arm in (left,right):
                changes = [int(r["supported"])-int(original[arm,r["block"],r["question"]])
                           for r in cell if r["repeat"] and r["arm"]==arm]
                old.require(len(changes)==8)
                controls[arm] = flips(changes)
            verdict = gate(sum(diffs),questions,orders,controls)
            if verdict=="inconclusive" and arms["neutral"]["supported"]>56:
                verdict = "insufficient-room"
        else:
            for arm in arms.values():
                arm["qualified"] = arm["categories"].get("accepted",0)>=7
            verdict = "qualified" if arms["schema"]["qualified"] else "below"
        groups.append(dict(model=model,site=site,arms=arms,controls=controls,decision=verdict,
                           byQuestion=questions,byOrder=orders,**flips(diffs)))
    outcomes = {g["decision"] for g in groups}
    return dict(groups=groups,decision=next(iter(outcomes)) if len(outcomes)==1 else "mixed",
                totals={k:sum(r[k] for r in rows) for k in ("requests","tokens","missing","truncated")})


def preview(study,snapshots,environment):
    slots = list(schedule(study))
    prior = old.preview(snapshots,environment)
    cards = explicit(snapshots) if study=="titles" else snapshots
    settings = [prior,study,slots,cards,SCHEMA,staged.SYSTEM,staged.CATALOGUE,staged.read_tool(8),
                hashlib.sha256(Path(__file__).read_bytes()).hexdigest()]
    return prior | dict(version="catalogue-scope/1",study=study,seed=SEEDS[study],
                        schedule=q.selection.digest(slots),cards=q.selection.digest(cards),
                        trials=len(slots),maxRequests=len(slots)*3,consent=q.selection.digest(settings))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study",choices=list(SEEDS))
    parser.add_argument("--consent")
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    snapshots = old.capture()
    plan = preview(args.study,snapshots,q.installation())
    if args.consent is None and args.out is None:
        print(json.dumps(plan,indent=2))
        return
    if args.consent!=plan["consent"] or not args.out:
        parser.error("Review the preview and supply matching --consent and a new --out file.")
    edited = explicit(snapshots)
    rows = []
    with open(args.out,"x",encoding="utf-8",opener=lambda p,flags: os.open(p,flags,0o600)) as stream:
        def emit(data):
            print(json.dumps(data),file=stream,flush=True)
        emit(dict(plan=plan))
        for slot in schedule(args.study):
            row = run(slot,edited if slot["arm"]=="explicit" else snapshots,local(slot))
            emit(row)
            rows.append(row)
            if row["error"]:
                emit(dict(excluded="adapter-error",started=len(rows)))
                raise SystemExit("Provider error. Entire schedule excluded.")
        if preview(args.study,old.capture(),q.installation())!=plan:
            emit(dict(excluded="drift"))
            raise SystemExit("Study inputs changed.")
        result = assess(args.study,rows)
        emit(result)
        print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()

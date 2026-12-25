"""Period wording and first-turn catalogue diagnostics on pinned local synthetic data."""
import argparse
from collections import Counter
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import random
import time

from tools import catalogue_cues as cues

scope, old, q, require = cues.scope, cues.old, cues.q, cues.require
staged = scope.staged
SEEDS = {"access": 20261224, "period": 20261225}
ARMS = ("neutral", "iso", "duration")
STYLES = ("prior", "calendar")
CONTRASTS = {"durationVsISO": ("iso","duration"), "durationVsNeutral": ("neutral","duration"),
             "isoVsNeutral": ("neutral","iso")}
VARIANTS = ("original", "unit", "time", "both")


def prompt(slot):
    i = slot["question"]
    if slot["study"] == "access":
        text = cues.question(i,"direct")
        if slot["arm"] in ("unit","both"):
            text = text.replace("distinct paid contracts","different agreements that received payments")
        if slot["arm"] in ("time","both"):
            text = text.replace(cues.DATES["half"],"the first half of 2025")
        require(("agreements" in text)==(slot["arm"] in ("unit","both")))
        require(("first half" in text)==(slot["arm"] in ("time","both")))
        return text
    text = cues.question(i,"paraphrase")
    if slot["style"] == "calendar":
        period = old.KEYS[i][1]
        start = "January 2025" if period=="half" else "July 2024"
        text = text.replace("in "+cues.PERIODS[period],f"from {start} through June 2025 inclusive")
    return text


def cards(snapshots, arm):
    require(arm in ARMS)
    pool = cues.cards(snapshots,"both" if arm=="iso" else "unit")
    if arm=="duration":
        for site in pool.values():
            for row,key in zip(site["records"],old.KEYS,strict=True):
                months = "06" if key[1]=="half" else "12"
                card = row["card"]
                card["dataset"] = card["dataset"].replace("Financial series archive",months+" months to 30 Jun 2025")
    for site in pool.values():
        require(all(len(r["card"]["dataset"].split(" · ")[2])==24 for r in site["records"]))
    return pool


def schedule(study):
    require(set(ARMS+VARIANTS).isdisjoint(scope.ARMS["diagnostic"]))
    rng = random.Random(SEEDS[study])
    if study=="access":
        for block in range(8):
            batch = [dict(study=study,model=m,site=s,question=i,arm=a,block=block,repeat=block>0)
                     for (m,s),i,a in product(old.CELLS,(1,5),VARIANTS)]
            rng.shuffle(batch)
            yield from batch
        return
    batches = []
    for i,j in product(range(8),range(4)):
        others = rng.sample([k for k in range(8) if k!=i],7)
        style = STYLES[(i+j)%2]
        # One early and one late no-edit control per target and title.
        repeat = j == ((0,2,1,3,3,1,2,0)[i])
        for late in (0,1):
            order = others.copy()
            order.insert(j+4*late,i)
            for n,(m,s) in enumerate(old.CELLS):
                k = (i%4+j+n)%3
                arms = ARMS[k:]+ARMS[:k]
                if (i//4) ^ late:
                    arms = arms[::-1]
                group = [dict(study=study,model=m,site=s,question=i,arm=a,style=style,
                              repeat=False,order=order) for a in arms]
                at = rng.random()
                batches.append((at,group))
                if repeat:
                    batches.append((at+0.3+rng.random()*0.1,[x | dict(repeat=True) for x in group]))
    for _,group in sorted(batches,key=lambda b:b[0]):
        yield from group


def category(reply):
    if staged.action(reply,"catalogue")=={}:
        return "accepted"
    if reply.stop=="length":
        return "length"
    if reply.stop!="tool" and reply.calls:
        return "unexpected-stop"
    if not reply.calls:
        return "plain" if reply.text.strip() else "empty"
    if len(reply.calls)!=1:
        return "multiple"
    if reply.text.strip():
        return "mixed"
    call, = reply.calls
    if call.name!="catalogue":
        return "wrong-action"
    return "invalid-arguments" if call.arguments is None else "extra-arguments"


def local(slot):
    if slot["study"]=="period":
        return scope.local(slot)
    target = q.providers.target("openai",base_url=q.BASE,local=True)
    fetcher = q.Fetcher(q.ORIGINS[slot["site"]],allow_private=True,model=target,
                        model_limits=q.ModelLimits(max_requests=1,max_connects=6,call_seconds=60))
    return staged.Model(fetcher.model_channel(),q.MODELS[slot["model"]],retries=0)


def probe(slot, provider):
    url = q.ORIGINS[slot["site"]].rstrip("/")+"/"
    history = [staged.message("user",dict(portal=url,question=prompt(slot)))]
    meter = q.Meter()
    try:
        answer = provider.complete(staged.SYSTEM,history,[staged.CATALOGUE],q.source.TOKENS,
                                   gate=meter,until=time.monotonic()+q.source.SECONDS)
    except q.providers.ProviderError as exc:
        return dict(**slot,**vars(meter),error=exc.category)
    kind = category(answer)
    return dict(**slot,**vars(meter),error=None,category=kind,access=kind=="accepted",truncated=kind=="length")


def access_change(before, after):
    diff = scope.flips([int(y)-int(x) for x,y in zip(before,after,strict=True)])
    if sum(before)<=2 and sum(after)>=6 and not diff["lost"]:
        verdict = "gain"
    elif sum(before)>=6 and sum(after)<=2 and not diff["gained"]:
        verdict = "harm"
    else:
        verdict = "inconclusive"
    return diff | dict(decision=verdict)


def access_results(cell):
    variants = {}
    originals = []
    for i in (1,5):
        office = old.KEYS[i][0]
        original = None
        for arm in VARIANTS:
            rows = [r for r in cell if r["question"]==i and r["arm"]==arm]
            flags = [r["access"] for r in rows]
            if arm=="original":
                original = flags
                originals.append(flags)
            variants[office+"-"+arm] = dict(valid=sum(flags),first=flags[0],repeats=sum(flags[1:]),
                band="stable-access" if sum(flags)>=6 else "stable-difficulty" if sum(flags)<=2 else "mixed",
                outcomes=dict(Counter(r["category"] for r in rows)),vsOriginal=access_change(original,flags))
    return dict(variants=variants,ashToAlder=access_change(*originals))


def compare(groups, controls, left, right):
    order, questions, styles, diffs = [0,0], [0]*8, dict.fromkeys(STYLES,0), []
    for group in groups:
        a,b = group[left],group[right]
        d = int(b["supported"])-int(a["supported"])
        order[int(list(group).index(left)>list(group).index(right))] += d
        questions[a["question"]] += d
        styles[a["style"]] += d
        diffs.append(d)
    floor = 4*max(abs(controls[k]["net"]) for k in (left,right))
    verdict = "inconclusive"
    for sign,label in ((1,"gain"),(-1,"harm")):
        if (sign*sum(diffs)>=8 and sign*sum(diffs)>floor and min(sign*v for v in order+list(styles.values()))>=0
                and sum(sign*v>0 for v in questions)>=4 and min(sign*v for v in questions)>=-1):
            verdict = label
    return dict(**scope.flips(diffs),floor=floor,byOrder=order,byTarget=questions,byStyle=styles,decision=verdict)


def stages(rows):
    return dict(n=len(rows),**{k:sum(r[k] for r in rows) for k in
                ("exposed","read","source","factual","format","supported")},
                tiedTarget=sum(old.COUNTS.count(old.COUNTS[r["question"]])>1 for r in rows),
                wrongPeriod=sum("period" in r["missed"] for r in rows),
                wrongUnit=sum("unit" in r["missed"] for r in rows),
                unsupportedCorrect=sum(r["factual"] and not r["receipt"] for r in rows))


def period_results(cell):
    primary = [r for r in cell if not r["repeat"]]
    groups = [{r["arm"]:r for r in primary[k:k+3]} for k in range(0,len(primary),3)]
    require(len(groups)==64 and all(len(group)==3 for group in groups))
    arms,controls = {},{}
    for arm in ARMS:
        rows = [g[arm] for g in groups]
        paired = {(r["question"],r["position"]):r for r in rows}
        repeats = [r for r in cell if r["repeat"] and r["arm"]==arm]
        controls[arm] = scope.flips([int(r["supported"])-int(paired[r["question"],r["position"]]["supported"])
                                     for r in repeats])
        flips = {}
        for metric in ("exposed","source","supported"):
            flips[metric] = scope.flips([int(paired[i,j+4][metric])-int(paired[i,j][metric])
                                         for i,j in product(range(8),range(1,5))])
        arms[arm] = dict(**stages(rows),lateChange=flips,
                         early=stages([r for r in rows if r["position"]<=4]),
                         late=stages([r for r in rows if r["position"]>4]),
                         **{style:stages([r for r in rows if r["style"]==style]) for style in STYLES})
    changes = {k:compare(groups,controls,*v) for k,v in CONTRASTS.items()}
    return dict(arms=arms,controls=controls,changes=changes)


def assess(study, rows):
    for s,r in zip(schedule(study),rows,strict=True):
        require(not r["error"] and all(r[k]==v for k,v in s.items()))
        if study=="access":
            require(r["requests"]==1 and r["access"]==(r["category"]=="accepted"))
        else:
            require(r["position"]==s["order"].index(s["question"])+1)
            require(r["requests"]==1+int(r["exposed"])+int(r["read"]))
            require(not r["read"] or r["exposed"])
            require(r["source"]==r["receipt"]==(r["read"] and not r["missed"]))
            require(r["supported"]==(r["receipt"] and r["factual"] and r["format"]))
    results = []
    analyze = access_results if study=="access" else period_results
    for m,s in old.CELLS:
        cell = [r for r in rows if r["model"]==m and r["site"]==s]
        results.append(dict(model=m,site=s,**analyze(cell)))
    totals = {k:sum(r[k] for r in rows) for k in ("requests","tokens","missing","truncated")}
    result = dict(study=study,groups=results,totals=totals)
    if study=="period":
        def wins(arm):
            for name,(a,b) in CONTRASTS.items():
                if arm in (a,b):
                    expected = "gain" if arm==b else "harm"
                    if not all(g["changes"][name]["decision"]==expected for g in results):
                        return False
            return True
        result["winner"] = next((a for a in ARMS if wins(a)), "unresolved")
    return result


def preview(study, snapshots, environment):
    prior = old.preview(snapshots,environment)
    slots = list(schedule(study))
    pools = {a:cards(snapshots,a) for a in ARMS} if study=="period" else {}
    prompts = sorted({prompt(s) for s in slots})
    stamps = [hashlib.sha256(Path(module).read_bytes()).hexdigest() for module in
              (__file__,cues.__file__,scope.__file__)]
    plan = dict(prior,version="catalogue-period/1",study=study,seed=SEEDS[study],trials=len(slots),
                maxRequests=len(slots)*(1 if study=="access" else 3),questions=prompts,
                schedule=q.selection.digest(slots),cards=q.selection.digest(pools),protocol=staged.VERSION)
    if study=="access":
        plan["disclosure"] = "Synthetic local portal URL and question only. First catalogue request only."
    plan["consent"] = q.selection.digest([plan, stamps, staged.SYSTEM, staged.CATALOGUE,staged.read_tool(8)])
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study",choices=list(SEEDS))
    parser.add_argument("--consent")
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    study = args.study
    snapshots = cues.capture()
    plan = preview(study,snapshots,q.installation())
    if args.consent is None and args.out is None:
        print(json.dumps(plan,indent=2))
        return
    if args.consent!=plan["consent"] or not args.out:
        parser.error("Review the preview and supply matching --consent and a new --out file.")
    pools = {arm:cards(snapshots,arm) for arm in ARMS} if study=="period" else {}
    rows = []
    with open(args.out,"x",encoding="utf-8",opener=lambda p,flags:os.open(p,flags,0o600)) as stream:
        def emit(value):
            print(json.dumps(value),file=stream,flush=True)
        emit(dict(plan=plan))
        reason = "harness-error"
        try:
            for s in schedule(study):
                provider = local(s)
                row = (probe(s,provider) if study=="access" else
                       scope.run(s,pools[s["arm"]],provider,question=prompt(s)))
                emit(row)
                rows.append(row)
                if row["error"]:
                    reason = "adapter-error"
                    raise SystemExit("Provider error. Entire schedule excluded.")
            reason = "drift"
            if preview(study,cues.capture(),q.installation())!=plan:
                raise SystemExit("Study inputs changed.")
            reason = "integrity"
            result = assess(study,rows)
        except BaseException as exc:
            if isinstance(exc,KeyboardInterrupt):
                reason = "interrupted"
            emit(dict(excluded=reason,recorded=len(rows)))
            raise
        emit(result)
        print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()

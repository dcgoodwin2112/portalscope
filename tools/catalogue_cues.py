"""Matched unit and date title experiment over verified local synthetic payment views."""
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import random

from tools import catalogue_scope as scope

old, q = scope.old, scope.q
require = old.require
SEED = 20261223
SNAPSHOT = "bcd37b38a7789351c3bd5ba76944b3afa9148e30511107d8320224f0dfd32a04"
TRUST = "fcedc4b6440e956648b1d803b55b8d68a52266da8111600354e0a1377dced111"
ARMS = ("generic", "unit", "dates", "both")
SEQUENCE = (0, 1, 3, 2)
UNITS = {"payments":"Individual payment rows", "contracts":"Distinct paid contracts"}
DATES = {"half":"2025-01-01 to 2025-06-30", "year":"2024-07-01 to 2025-06-30"}
PERIODS = {"half":"the first six months of 2025", "year":"the full year ending in June 2025"}
PARAPHRASE = {
    "payments":"separate transfers were sent by {office}",
    "contracts":"different agreements received money from {office}, counting each agreement once",
}
COMPARISONS = {
    "unitOnly": ("generic","unit"), "datesOnly": ("generic","dates"),
    "combined": ("generic","both"), "unitVsDates": ("dates","unit"),
    "addUnit": ("dates","both"), "addDates": ("unit","both"),
}


def question(i, style):
    office,period,unit = old.KEYS[i]
    if style == "direct":
        return (f"For {office.title()}, how many {UNITS[unit].lower()} are recorded "
                f"for {DATES[period]} across all currencies?")
    return (f"Across all currencies in {PERIODS[period]}, how many "
            + PARAPHRASE[unit].format(office=office.title()) + "?")


def cards(snapshots, arm):
    require(arm in ARMS)
    result = deepcopy(snapshots)
    for pool in result.values():
        for i,(office,period,unit) in enumerate(old.KEYS):
            what = UNITS[unit] if arm in ("unit","both") else "Official ledger records"
            when = DATES[period] if arm in ("dates","both") else "Financial series archive"
            require(len(what)==23 and len(when)==24)
            pool["records"][i]["card"]["dataset"] = f"{office.title()} · {what} · {when} · {old.LABELS[i]}"
    return result


def schedule():
    """One matched quartet per question and position. Delay controls beyond their originals."""
    require(set(ARMS).isdisjoint(scope.ARMS["diagnostic"]))
    rng = random.Random(SEED)
    batches = []
    for i in range(8):
        for p in range(8):
            order = rng.sample([n for n in range(8) if n != i],7)
            order.insert(p,i)
            # Independent bits split each row and column equally over style and Williams sequence.
            style = "direct" if ((i^p)>>2) ^ (i&1) ^ ((p>>1)&1) else "paraphrase"
            for j,(model,site) in enumerate(old.CELLS):
                start = ((i^p)+j)%4
                common = dict(question=i, style=style, model=model, site=site, order=order)
                group = [dict(**common, arm=ARMS[(start+k)%4], repeat=False) for k in SEQUENCE]
                at = rng.random()
                batches.append((at,group))
                # A rotated three-bit index permutes positions once per arm.
                control = p ^ ((i>>2) | ((i&3)<<1))
                if control < 4:
                    original = next(s for s in group if s["arm"]==ARMS[control])
                    batches.append((at+0.25+rng.random()*0.15,[original | dict(repeat=True)]))
    for _,batch in sorted(batches,key=lambda x:x[0]):
        yield from batch


def contrast(pairs, controls, left, right):
    by_order, by_target, diffs = [0,0], [0]*8, []
    for pair in pairs:
        a,b = pair[left],pair[right]
        change = int(b["supported"]) - int(a["supported"])
        by_order[int(list(pair).index(left)>list(pair).index(right))] += change
        by_target[a["question"]] += change
        diffs.append(change)
    rates = {k:controls[k] for k in (left,right)}
    verdict = scope.gate(sum(diffs),by_target,by_order,rates)
    return dict(**scope.flips(diffs), byOrder=by_order, byTarget=by_target, decision=verdict,
                floor=8*max(abs(c["net"]) for c in rates.values()),
                ceiling={arm:sum(p[arm]["supported"] for p in pairs)>56 for arm in (left,right)},
                paraphraseNet=sum(d for d,p in zip(diffs,pairs) if p[left]["style"]=="paraphrase"))


def effects(arms, metric):
    g,u,d,b = (arms[k][metric] for k in ARMS)
    return dict(unit=((u-g)+(b-d))/2, dates=((d-g)+(b-u))/2, interaction=b-u-d+g)


def assess(rows):
    slots = list(schedule())
    require(len(rows)==len(slots))
    for s,r in zip(slots,rows,strict=True):
        require(not r["error"] and all(r[k]==v for k,v in s.items()))
        require(r["position"]==s["order"].index(s["question"])+1)
        require(r["requests"]==1+int(r["exposed"])+int(r["read"]))
        require(not r["read"] or r["exposed"])
        require(r["receipt"]==r["source"]==(r["read"] and not r["missed"]))
        require(r["supported"]==(r["receipt"] and r["format"] and r["factual"]))
    groups = []
    for model,site in old.CELLS:
        cell = [r for r in rows if (r["model"],r["site"])==(model,site)]
        primary = [r for r in cell if not r["repeat"]]
        pairs = [{r["arm"]:r for r in primary[i:i+4]} for i in range(0,len(primary),4)]
        require(len(pairs)==64 and all(len(p)==4 for p in pairs))
        arms,controls = {},{}
        for arm in ARMS:
            base = [p[arm] for p in pairs]
            stats = old.tally(base)
            for name in ("direct","paraphrase","early","late"):
                part = [r for r in base if name in (r["style"],"early" if r["position"]<=4 else "late")]
                require(len(part)==32)
                stats[name] = {k:sum(r[k] for r in part) for k in ("source","factual","supported")}
            arms[arm] = stats
            original = {(r["question"],tuple(r["order"])):r for r in base}
            repeats = [r for r in cell if r["repeat"] and r["arm"]==arm]
            require(len(repeats)==8)
            controls[arm] = scope.flips([int(r["supported"])-int(original[r["question"],tuple(r["order"])]["supported"])
                                         for r in repeats])
        comparisons = {k:contrast(pairs,controls,*v) for k,v in COMPARISONS.items()}
        measures = {k:effects(arms,k) for k in ("source","factual","supported")}
        groups.append(dict(model=model,site=site,arms=arms,controls=controls,comparisons=comparisons,effects=measures))
    def passes(name, decision="gain"):
        return all(g["comparisons"][name]["decision"]==decision for g in groups)
    def wins(arm, sign):
        return (passes(arm+"Only") and passes("unitVsDates","gain" if sign==1 else "harm")
                and all(g["comparisons"][arm+"Only"]["paraphraseNet"]>=0
                        and sign*g["comparisons"]["unitVsDates"]["paraphraseNet"]>=0 for g in groups))
    winner = "unit" if wins("unit",1) else "dates" if wins("dates",-1) else "unresolved"
    totals = {k:sum(r[k] for r in rows) for k in ("requests","tokens","missing","truncated")}
    return dict(groups=groups,winner=winner,combinedGain=passes("combined"),totals=totals)


def capture():
    require(hashlib.sha256(Path(old.CA).read_bytes()).hexdigest()==TRUST)
    snapshots = old.capture()
    require(q.selection.digest(snapshots)==SNAPSHOT)
    return snapshots


def preview(snapshots, environment):
    prior = old.preview(snapshots,environment)
    slots = list(schedule())
    titles = {arm:cards(snapshots,arm) for arm in ARMS}
    prompts = [question(i,style) for i in range(8) for style in ("direct","paraphrase")]
    stamps = [hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in (__file__,scope.__file__)]
    plan = dict(prior,version="catalogue-cues/1",seed=SEED,trials=len(slots),maxRequests=3*len(slots),
                schedule=q.selection.digest(slots),arms=list(ARMS),questions=prompts,
                cards=q.selection.digest(titles),protocol=scope.staged.VERSION)
    plan["consent"] = q.selection.digest([plan, stamps, scope.staged.SYSTEM,
                                          scope.staged.CATALOGUE,scope.staged.read_tool(8)])
    return plan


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
    if args.consent!=plan["consent"] or not args.out:
        parser.error("Review the preview and supply matching --consent and a new --out file.")
    pools = {arm:cards(snapshots,arm) for arm in ARMS}
    rows = []
    with open(args.out,"x",encoding="utf-8",opener=lambda p,flags: os.open(p,flags,0o600)) as stream:
        def emit(data):
            print(json.dumps(data),file=stream,flush=True)
        emit(dict(plan=plan))
        # The exclusive file and flushed plan record this attempt before any inference.
        reason = "interrupted"
        try:
            for slot in schedule():
                prompt = question(slot["question"],slot["style"])
                row = scope.run(slot,pools[slot["arm"]],scope.local(slot),question=prompt)
                emit(row)
                rows.append(row)
                if row["error"]:
                    reason = "adapter-error"
                    raise SystemExit("Provider error. Entire schedule excluded.")
            reason = "drift"
            if preview(capture(),q.installation())!=plan:
                raise SystemExit("Study inputs changed.")
            reason = "integrity"
            result = assess(rows)
        except BaseException:
            emit(dict(excluded=reason,recorded=len(rows)))
            raise
        emit(result)
        print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()

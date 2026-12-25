"""Local matched rank and competing-table experiments with immutable public cards."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import re

from tools import catalogue_shortlist as lab

period, q, old, require = lab.period, lab.q, lab.old, lab.require
SEED = 20261227
ARMS = {"rank": ("original","words","fields"), "competition": ("near","far")}
MODES = ("words","unit","period","fields")


def query_fields(text):
    """Controlled study grammar. Abstain on negation or ambiguous language."""
    text = text.lower()
    if re.search(r"\b(not|except|excluding|without|instead|or)\b", text):
        return {}
    def one(options):
        matches = [key for key,pattern in options.items() if re.search(pattern,text)]
        return matches[0] if len(matches)==1 else None
    unit = one({"payments":r"\btransfers?\b", "contracts":r"\bagreements?\b"})
    span = one({"half":r"\b(first six months of 2025|january 2025 through june 2025)\b",
                "year":r"\b(full year ending in june 2025|july 2024 through june 2025)\b"})
    return {k:v for k,v in (("unit",unit),("period",span)) if v}


def index_fields(card):
    """The index sees exactly the visible words. No private IDs or grading dimensions."""
    result = {}
    for key,labels,text in (("unit",period.cues.UNITS,card["dataset"]),
                            ("period",old.PERIOD,card["description"])):
        hits = [k for k,label in labels.items() if label in text]
        if len(hits)==1:
            result[key] = hits[0]
    return result


def ranked(text, cards, mode, rotation):
    require(mode in MODES and len(cards)==8)
    def words(s):
        return set(re.findall("[a-z0-9]+",s.lower()))
    query = query_fields(text)
    terms = words(text)
    buckets = {}
    for n,card in enumerate(cards):
        fields = index_fields(card)
        matches = sum(fields.get(k)==v for k,v in query.items() if mode in ("fields",k))
        visible = [card[k] for k in ("dataset","table","description")]
        score = (len(terms & words(" ".join(visible))),matches)
        key = q.selection.digest([SEED,text,visible])
        buckets.setdefault(score,[]).append((key,n))
    order, ties = [], []
    for score in sorted(buckets,reverse=True):
        group = [n for _,n in sorted(buckets[score])]
        shift = rotation % len(group)
        order.extend(group[shift:]+group[:shift])
        ties.extend([len(group)]*len(group))
    return order,ties


def competitors(i, pos, distance, permutation):
    # Only this diagnostic uses target identity. Each record is also a distractor.
    others = [n for n,key in enumerate(old.KEYS) if sum(a!=b for a,b in zip(key,old.KEYS[i]))==distance]
    order = [others[j] for j in permutation]
    order.insert(pos,i)
    return order


def schedule(study,pool):
    arms = ARMS[study]
    require(set(arms).isdisjoint(period.scope.ARMS["diagnostic"]))
    rng = random.Random(SEED)
    batches = []
    for n,(m,site) in enumerate(old.CELLS):
        cards = [r["card"] for r in pool[site]["records"]]
        for i in range(8):
            for p in range(8 if study=="rank" else 4):
                style = period.STYLES[(i+p)%2]
                slot = dict(study=study, model=m, site=site, question=i, style=style,
                            original=p+1, retained=True, repeat=False)
                text = period.prompt(slot)
                shuffle = random.Random(SEED+8*i+p)
                orders, retrieval = {}, {}
                if study=="rank":
                    base = shuffle.sample([k for k in range(8) if k!=i],7)
                    base.insert(p,i)
                    orders["original"] = base
                    cycles = random.Random(q.selection.digest([SEED,text])).sample(range(4),4)
                    for mode in MODES:
                        order,ties = ranked(text,cards,mode,cycles[p//2])
                        rank = order.index(i)
                        retrieval[mode] = dict(position=rank+1,tied=ties[rank],top=ties[0])
                        if mode in arms:
                            orders[mode] = order
                    j = (i%4+p+n)%3
                    sequence = arms[j:]+arms[:j]
                    repeat = min(p,7-p)==(0,2,1,3,3,1,2,0)[i]
                else:
                    perm = shuffle.sample(range(3),3)
                    for distance,arm in enumerate(arms,1):
                        orders[arm] = competitors(i,p,distance,perm)
                    sequence = arms
                    repeat = p==(0,2,1,3,3,1,2,0)[i]
                if (i//4) ^ ((p//2)%2) ^ (n%2):
                    sequence = sequence[::-1]
                group = [slot | dict(arm=a,order=orders[a],retrieval=retrieval) for a in sequence]
                when = rng.random()
                batches.append((when,group))
                if repeat:
                    batches.append((when+0.3+rng.random()*0.1,[s|dict(repeat=True) for s in group]))
    for _,group in sorted(batches,key=lambda b:b[0]):
        yield from group


def pairs(study):
    arms = ARMS[study]
    return [(a,b) for j,a in enumerate(arms) for b in arms[j+1:]]


def grouped(study,cell):
    length = len(ARMS[study])
    primary = [r for r in cell if not r["repeat"]]
    groups = [{r["arm"]:r for r in primary[k:k+length]} for k in range(0,len(primary),length)]
    require(len(groups)==(64 if study=="rank" else 32) and all(len(g)==length for g in groups))
    return groups


def gate(deltas,noise,strata):
    for sign,label in ((1,"gain"),(-1,"harm")):
        oriented = [sign*x for x in deltas]
        if (sum(oriented)>=len(deltas)//8 and sum(oriented)>4*noise
                and min(sum(oriented[j] for j,d in enumerate(deltas) if strata[j][k]==v)
                        for k in (0,1) for v in (0,1))>=0):
            targets = [sum(x for x,s in zip(oriented,strata) if s[2]==i) for i in range(8)]
            if sum(x>0 for x in targets)>=4 and min(targets)>=-1:
                return label
    return "inconclusive"


def contrast(groups,controls,left,right):
    strata, delta = [], []
    same = same_flips = 0
    for g in groups:
        a,b = g[left],g[right]
        strata.append((int(list(g).index(left)>list(g).index(right)),period.STYLES.index(a["style"]),
                       a["question"],int(a["original"]>len(a["order"])//2)))
        delta.append(int(b["supported"])-int(a["supported"]))
        if a["order"]==b["order"]:
            same += 1
            same_flips += abs(delta[-1])
    noise = max(controls[k]["gained"]+controls[k]["lost"] for k in (left,right))
    def split(k,size=2):
        return [sum(d for d,s in zip(delta,strata) if s[k]==i) for i in range(size)]
    return dict(**period.scope.flips(delta), byOrder=split(0), byStyle=split(1), byTarget=split(2,8),
                byHalf=split(3), identical=same, identicalFlips=same_flips, floor=4*noise,
                headroom=sum(not g[left]["supported"] for g in groups),
                harmHeadroom=sum(g[left]["supported"] for g in groups),decision=gate(delta,noise,strata))


def analyze(study,cell):
    groups = grouped(study,cell)
    controls,arms = {},{}
    for arm in ARMS[study]:
        rows = [g[arm] for g in groups]
        lookup = {(r["question"],r["original"]):r for r in rows}
        repeats = [r for r in cell if r["repeat"] and r["arm"]==arm]
        controls[arm] = period.scope.flips([int(r["supported"])-int(lookup[r["question"],r["original"]]["supported"])
                                             for r in repeats])
        half = len(rows[0]["order"])//2
        arms[arm] = dict(**period.stages(rows), first=sum(r["position"]==1 for r in rows),
                         uniform=len(rows)//(2*half),early=period.stages([r for r in rows if r["original"]<=half]),
                         late=period.stages([r for r in rows if r["original"]>half]),
                         supportedFirst=sum(r["supported"] and r["position"]==1 for r in rows),
                         requests=sum(r["requests"] for r in rows), tokens=sum(r["tokens"] for r in rows))
    return dict(arms=arms,controls=controls,changes={b+"Vs"+a:contrast(groups,controls,a,b) for a,b in pairs(study)})


def validate_row(r,s):
    safe = {"position","error","requests","tokens","missing","read","exposed","source","receipt","factual",
            "format","supported","missed","outcome","truncated"}
    require(set(r)==set(s)|safe and r["missing"]==0)
    require(r["error"] is None and all(r[k]==v for k,v in s.items()))
    require(r["position"]==s["order"].index(s["question"])+1)
    require(all(type(r[k]) is bool for k in ("read","source","receipt","factual","format","supported","exposed","truncated")))
    require(all(type(r[k]) is int and r[k]>=0 for k in ("requests","tokens","missing")))
    require(r["requests"]==1+int(r["exposed"])+int(r["read"]) and r["missing"]<=r["requests"])
    require(not r["read"] or r["exposed"])
    require(r["missed"] in [[],["office"],["unit"],["period"],["office","unit"],["office","period"],
                            ["period","unit"],["office","period","unit"]])
    require(r["read"] or not r["missed"])
    require(r["source"]==r["receipt"]==(r["read"] and not r["missed"]))
    require(r["supported"]==(r["receipt"] and r["factual"] and r["format"]))
    require(r["outcome"] in ("length","access-failed","invalid-read","answer","invalid-answer"))
    require(not r["supported"] or r["outcome"]=="answer")
    require(r["truncated"]==(r["outcome"]=="length"))


def assess(study,pool,rows):
    for r,s in zip(rows,schedule(study,pool),strict=True):
        validate_row(r,s)
    groups = [dict(model=m,site=site,**analyze(study,[r for r in rows if (r["model"],r["site"])==(m,site)]))
              for m,site in old.CELLS]
    totals = {k:sum(r[k] for r in rows) for k in ("requests","tokens","missing","truncated")}
    return dict(study=study,groups=groups,totals=totals)


def preflight(study,slots):
    count = 64 if study=="rank" else 32
    profile = {}
    for m,site in old.CELLS:
        cell = [s for s in slots if (s["model"],s["site"])==(m,site)]
        groups = grouped(study,cell)
        for a,b in pairs(study):
            require(sum(list(g).index(a)<list(g).index(b) for g in groups)==count//2)
        for arm in ARMS[study]:
            rows = [g[arm] for g in groups]
            repeats = [r for r in cell if r["arm"]==arm and r["repeat"]]
            require(len(repeats)==count//4)
            require(all(r|dict(repeat=False) in cell[:cell.index(r)] for r in repeats))
            require(Counter(r["style"] for r in rows)==dict.fromkeys(period.STYLES,count//2))
            if study=="competition":
                require(Counter(x for r in rows for x in r["order"])==dict.fromkeys(range(8),16))
                require(all(r["order"].index(r["question"])+1==r["original"] for r in rows))
            else:
                require(all(sorted(r["order"])==list(range(8)) for r in rows))
                for row in rows:
                    expected = row["original"] if arm=="original" else row["retrieval"][arm]["position"]
                    require(row["order"].index(row["question"])+1==expected)
                require(Counter(r["style"] for r in repeats)==dict.fromkeys(period.STYLES,8))
            for early in (True,False):
                require(Counter(r["style"] for r in rows if (r["original"]<=len(r["order"])//2)==early)
                        ==dict.fromkeys(period.STYLES,count//4))
        if study=="rank":
            for mode in MODES:
                ranks = [g["original"]["retrieval"][mode] for g in groups]
                require(all(x["top"] in (1,2,4) for x in ranks))
                for i in range(8):
                    for style in period.STYLES:
                        sample = [g["original"]["retrieval"][mode] for g in groups if g["original"]["question"]==i
                                  and g["original"]["style"]==style]
                        width = sample[0]["top"]
                        require(Counter(x["position"] for x in sample)==dict.fromkeys(range(1,width+1),4//width))
                stats = dict(uniqueFirst=sum(x["position"]==x["top"]==1 for x in ranks)//4,
                             first=sum(x["position"]==1 for x in ranks),
                             positions=[sum(x["position"]==j for x in ranks) for j in range(1,9)])
                require(profile.setdefault(mode,stats)==stats)
    return profile


def prepare(study):
    snapshots = period.cues.capture()
    pool = period.cards(snapshots,"neutral")
    slots = list(schedule(study,pool))
    plan = old.preview(snapshots,q.installation())
    stamps = [hashlib.sha256(Path(f).read_bytes()).hexdigest()
              for f in (__file__,lab.__file__,period.__file__,period.cues.__file__,period.scope.__file__)]
    require(plan["modelSeed"]==41 and plan["temperature"]==0)
    plan.pop("seed")
    plan.update(version="catalogue-ranking/1",study=study,scheduleSeed=SEED,trials=len(slots),
                schedule=q.selection.digest(slots),cards=q.selection.digest(pool),
                questions=sorted({period.prompt(s) for s in slots}),retrieval=preflight(study,slots),
                protocol=period.staged.VERSION,maxRequests=3*len(slots))
    plan["consent"] = q.selection.digest([plan,stamps,period.staged.SYSTEM,period.staged.CATALOGUE,
                                         period.staged.read_tool(8 if study=="rank" else 4)])
    return pool,plan

def verify(path,study,pool,plan):
    header,*rows,footer = map(json.loads,path.read_text(encoding="utf-8").splitlines())
    require(header==dict(plan=plan) and footer==assess(study,pool,rows))
    return footer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study",choices=tuple(ARMS))
    parser.add_argument("--consent")
    parser.add_argument("--out",type=Path)
    parser.add_argument("--verify",type=Path)
    args = parser.parse_args()
    study = args.study
    pool,plan = prepare(study)
    if args.consent is None and args.out is None:
        print(json.dumps(verify(args.verify,study,pool,plan) if args.verify else plan,indent=2))
        return
    if args.verify or args.consent!=plan["consent"] or not args.out:
        parser.error("Use the matching --consent and a fresh --out file after preview.")
    rows = []
    with open(args.out,"x",encoding="utf-8",opener=lambda p,flags:os.open(p,flags,0o600)) as stream:
        def emit(value):
            print(json.dumps(value),file=stream,flush=True)
        # Guard the approved local output directory across process restarts and renamed logs.
        marker = args.out.with_name("."+plan["consent"]+".attempt")
        with open(marker,"x",opener=lambda p,flags:os.open(p,flags,0o600)):
            pass
        emit(dict(plan=plan))
        reason = "harness-error"
        try:
            for slot in schedule(study,pool):
                row = lab.trial(slot,pool)
                if row["error"]:
                    reason = "adapter-error"
                    raise SystemExit("Provider error. Entire study excluded.")
                validate_row(row,slot)
                emit(row)
                rows.append(row)
            reason = "drift"
            require(prepare(study)[1]==plan)
            reason = "integrity"
            result = assess(study,pool,rows)
        except BaseException as exc:
            emit(dict(excluded="interrupted" if isinstance(exc,KeyboardInterrupt) else reason,recorded=len(rows)))
            raise
        emit(result)
    print(json.dumps(verify(args.out,study,pool,plan),indent=2))


if __name__ == "__main__":
    main()

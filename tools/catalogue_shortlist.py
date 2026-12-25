"""Compare four candidate policies over the frozen eight-card synthetic catalogue."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import re

from tools import catalogue_period as period

q, old, require = period.q, period.old, period.require
SEED = 20261226
ARMS = ("full", "controlled", "lexical4", "lexical2")


def select(question, cards, limit):
    """Return offsets in display order using public text only."""
    def words(text):
        return set(re.findall("[a-z0-9]+", text.lower()))

    query = words(question)
    ranks = []
    for offset, card in enumerate(cards):
        fields = [card[k] for k in ("dataset", "table", "description")]
        overlap = len(query & words(" ".join(fields)))
        ranks.append((-overlap, q.selection.digest([SEED, fields]), offset))
    require(len({x[1] for x in ranks}) == len(cards))
    return sorted(x[2] for x in sorted(ranks)[:limit])


def controlled(full, target):
    """Preserve the same three distractors when the target moves four places."""
    j = full.index(target) % 4
    rest = [n for n in full if n != target]
    rng = random.Random(SEED + 4*target + j)
    keep = [target, *rng.sample(rest[:j], j//2), *rng.sample(rest[j:j+4], 2),
            *rng.sample(rest[j+4:], 1-j//2)]
    return [n for n in full if n in keep]


def schedule(pool):
    require(set(ARMS).isdisjoint(period.scope.ARMS["diagnostic"]))
    # Keep the previous study's exact question, card order and delayed repeat allocation.
    for s in period.schedule("period"):
        if s["arm"] != "neutral":
            continue
        i, full = s["question"], s["order"]
        p = full.index(i)
        start = (i ^ p ^ old.CELLS.index((s["model"],s["site"]))) % 4
        cards = [pool[s["site"]]["records"][n]["card"] for n in full]
        for k in period.cues.SEQUENCE:
            arm = ARMS[(start+k)%4]
            order = full
            if arm == "controlled":
                order = controlled(full,i)
            elif arm.startswith("lexical"):
                order = [full[n] for n in select(period.prompt(s),cards,int(arm[-1]))]
            yield s | dict(study="shortlist", arm=arm, original=p+1, order=order, retained=i in order)


def trial(slot, pool):
    if not slot["retained"]:
        return dict(**slot, requests=0, tokens=0, missing=0, truncated=False,
                    error=None, outcome="filtered", supported=False, position=None)
    return period.scope.run(slot,pool,period.scope.local(slot),question=period.prompt(slot))


def stages(rows):
    called = [r for r in rows if r["retained"]]
    return dict(assigned=len(rows), filtered=len(rows)-len(called),
                truncated=sum(r["truncated"] for r in called), **period.stages(called))


def analyze(cell):
    primary = [r for r in cell if not r["repeat"]]
    groups = [{r["arm"]:r for r in primary[k:k+4]} for k in range(0,len(primary),4)]
    require(len(groups)==64 and all(set(g)==set(ARMS) for g in groups))
    arms, controls, changes = {}, {}, {}
    for arm in ARMS:
        rows = [g[arm] for g in groups]
        pairs = {(r["question"],r["original"]):r for r in rows}
        repeats = [r for r in cell if r["repeat"] and r["arm"]==arm and r["retained"]]
        flips = period.scope.flips([int(r["supported"])-int(pairs[r["question"],r["original"]]["supported"])
                                    for r in repeats])
        controls[arm] = dict(**flips, called=len(repeats), filtered=16-len(repeats),
                             floor=64*(flips["gained"]+flips["lost"])//len(repeats) if repeats else 64)
        arms[arm] = dict(**stages(rows), firstCard=sum(r["position"]==1 for r in rows),
                         uniform=sum(1/len(r["order"]) for r in rows if r["retained"]),
                         early=stages([r for r in rows if r["original"]<=4]),
                         late=stages([r for r in rows if r["original"]>4]),
                         displayed34=stages([r for r in rows if r["position"] in (3,4)]),
                         byPosition=[stages([r for r in rows if r["original"]==j]) for j in range(1,9)])
    for arm in ARMS[1:]:
        result = period.compare(groups, controls, "full", arm)
        floor = max(controls[k]["floor"] for k in ("full",arm))
        half = [arms[arm][h]["supported"]-arms["full"][h]["supported"] for h in ("early","late")]
        verdict = result["decision"]
        sign = 1 if verdict=="gain" else -1
        if abs(result["net"])<=floor or sign*half[0]<0 or sign*half[1]<=0:
            verdict = "inconclusive"
        changes[arm] = result | dict(floor=floor, decision=verdict, byHalf=half,
                                      headroom=64-arms["full"]["supported"],
                                      lateHeadroom=32-arms["full"]["late"]["supported"])
    return dict(arms=arms, controls=controls, changes=changes)


def assess(pool, rows):
    for s,r in zip(schedule(pool),rows,strict=True):
        require(not r["error"] and all(r[k]==v for k,v in s.items()))
        if not s["retained"]:
            require(r==trial(s,pool))
            continue
        require(r["position"]==s["order"].index(s["question"])+1)
        require(r["requests"]==1+int(r["exposed"])+int(r["read"]))
        require(not r["read"] or r["exposed"])
        require(r["source"]==r["receipt"]==(r["read"] and not r["missed"]))
        require(r["supported"]==(r["receipt"] and r["factual"] and r["format"]))
        require(r["truncated"]==(r["outcome"]=="length"))
    groups = [dict(model=m, site=s, **analyze([r for r in rows if r["model"]==m and r["site"]==s]))
              for m,s in old.CELLS]
    eligible = [a for a in ("lexical4","lexical2") if all(
        g["changes"][a]["decision"]=="gain" and not g["arms"][a]["filtered"] for g in groups)]
    totals = {k:sum(r[k] for r in rows) for k in ("requests","tokens","missing","truncated","retained")}
    return dict(groups=groups, totals=totals, eligible=eligible)


def prepare():
    snapshots = period.cues.capture()
    pool = period.cards(snapshots,"neutral")
    require(period.cues.SEQUENCE==(0,1,3,2))
    slots = list(schedule(pool))
    for m,site in old.CELLS:
        base = [s for s in slots if (s["model"],s["site"])==(m,site) and not s["repeat"]]
        orders = [[r["arm"] for r in base[j:j+4]] for j in range(0,len(base),4)]
        for arm in ARMS[1:]:
            require(sum(o.index("full")<o.index(arm) for o in orders)==32)
        short = {(s["question"],s["original"]):s["order"] for s in base if s["arm"]=="controlled"}
        for i in range(8):
            for j in range(1,5):
                early,late = short[i,j],short[i,j+4]
                require(early.index(i)==(j-1)//2 and late.index(i)==(j-1)//2+2)
                require([x for x in early if x!=i]==[x for x in late if x!=i])
    plan = old.preview(snapshots,q.installation())
    retention = {}
    for s in slots:
        prompt = period.prompt(s)
        kept = retention.setdefault(prompt,{}).setdefault(s["arm"],s["retained"])
        require(kept==s["retained"])
    require(len(slots)==1280 and len(retention)==16)
    stamps = [hashlib.sha256(Path(f).read_bytes()).hexdigest()
              for f in (__file__,period.__file__,period.cues.__file__,period.scope.__file__)]
    plan.update(version="catalogue-shortlist/1", seed=SEED, trials=len(slots), retention=retention,
                schedule=q.selection.digest(slots), cards=q.selection.digest(pool),
                protocol=period.staged.VERSION, maxRequests=3*sum(s["retained"] for s in slots))
    plan["consent"] = q.selection.digest([plan,stamps,period.staged.SYSTEM,period.staged.CATALOGUE,
                                         [period.staged.read_tool(n) for n in (2,4,8)]])
    return pool, plan


def verify(path, pool, plan):
    header, *rows, footer = map(json.loads,path.read_text(encoding="utf-8").splitlines())
    require(header==dict(plan=plan) and footer==assess(pool,rows))
    return footer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consent")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    pool, plan = prepare()
    if args.consent is None and args.out is None:
        print(json.dumps(verify(args.verify,pool,plan) if args.verify else plan,indent=2))
        return
    if args.verify or args.consent!=plan["consent"] or not args.out:
        parser.error("Use the matching --consent and a fresh --out file after preview.")
    rows = []
    with open(args.out,"x",encoding="utf-8",opener=lambda p,flags:os.open(p,flags,0o600)) as stream:
        def emit(value):
            print(json.dumps(value),file=stream,flush=True)
        emit(dict(plan=plan))
        reason = "harness-error"
        try:
            for slot in schedule(pool):
                row = trial(slot,pool)
                emit(row)
                rows.append(row)
                if row["error"]:
                    reason = "adapter-error"
                    raise SystemExit("Provider error. Entire study excluded.")
            reason = "drift"
            require(prepare()[1]==plan)
            reason = "integrity"
            result = assess(pool,rows)
        except BaseException as exc:
            emit(dict(excluded="interrupted" if isinstance(exc,KeyboardInterrupt) else reason, recorded=len(rows)))
            raise
        emit(result)
    print(json.dumps(verify(args.out,pool,plan),indent=2))


if __name__ == "__main__":
    main()

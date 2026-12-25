"""Native vocabulary and simulated empty-result recovery on fixed local fixtures only."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import time

from tools import catalogue_native as native

require, digest = native.require, native.digest
TERMS = ("payment","payments","transaction","transactions","transfer","transfers",
         "payment transaction","payment transactions","payments transaction","payments transactions")
BACKOFF = (7,5)
CONTRASTS = ((0,1),(2,3),(4,5),(6,7),(8,9),(6,8),(7,9))
SENTINEL = "zzfixtureemptyqueryzz"


def schedule():
    """Indices 0–9 are bare terms, then eight blocks of eleven, then the sentinel."""
    slots = [(None,i) for i in range(len(TERMS))]
    for n in range(len(native.OFFICES)):
        modes = [None,*range(len(TERMS))]
        slots.extend((n,k) for k in modes[n:]+modes[:n])
    slots.append((None,None))
    require(len(set(slots))==len(slots)==99)
    return slots


def text(office,mode):
    if office is None:
        return SENTINEL if mode is None else TERMS[mode]
    name = native.OFFICES[office].title()
    return name if mode is None else name+" "+TERMS[mode]


def overlap():
    def words(s):
        return set(re.findall("[a-z0-9]+",s.lower()))
    public = [native.portal.profile_fields(k+"-payments","published") for k in native.OFFICES]
    return [{key:sum(words(term)<=words(x[key]) for x in public) for key in ("title","description")}
            for term in TERMS]


def prepare(site):
    pinned = native.prepare(site)
    require(native.WINDOW==8 and all(re.fullmatch("[a-z]+",s) and s not in ("and","or","not") for s in native.OFFICES))
    require(all(re.fullmatch("[a-zA-Z]+(?: [a-z]+)*",text(*s)) for s in schedule()))
    require(all(re.fullmatch("[a-f0-9]{64}",pinned[k]) for k in ("inventory","snapshot")))
    plan = dict(version="catalogue-vocabulary/1",site=site,inventory=pinned["inventory"],
                snapshot=pinned["snapshot"],catalogue=pinned["catalogue"],terms=list(TERMS),
                searches=2*len(schedule()),overlap=overlap(),disclosure=pinned["disclosure"])
    stamps = [sha256(Path(f).read_bytes()).hexdigest() for f in (__file__,native.__file__,native.cues.__file__)]
    return plan | dict(consent=digest([plan,pinned,stamps,[text(*s) for s in schedule()]]))


def collect(site):
    slots = schedule()
    rows = []
    for repeat in (False,True):
        for n,(office,mode) in enumerate(slots[::-1] if repeat else slots):
            if n%16==0:
                end = time.monotonic()+120
                ca = native.cues.old.CA
                require(sha256(Path(ca).read_bytes()).hexdigest()==native.cues.TRUST)
                a = native.portal.adapter(site,end,None,ca,model=False)
            query = text(office,mode)
            if site=="ckan":
                url = a.url("/api/3/action/package_search",dict(q=query,rows=8,start=0))
            else:
                require(site=="dkan")
                url = a.url("/api/1/search",{"fulltext":query,"page-size":8,"page":1,"facets":"false"})
            doc = native.aggregates.read(a,url,"task-fetch",task=True,until=end)
            total,ids = native.parse(site,doc)
            position = None
            if office is not None:
                target = native.target(site,native.OFFICES[office])
                if target in ids:
                    position = ids.index(target)+1
            elif mode is None:
                require(total==0)
            rows.append(dict(office=office,mode=mode,repeat=repeat,total=total,position=position))
    return rows


def profile(group):
    return native.tally(group) | dict(results=sum(r["total"] for r in group))


def moves(a,b):
    return {f"top{k}":native.difference([r if (r["position"] or 9)<=k else {"position":None} for r in a],
                                        [r if (r["position"] or 9)<=k else {"position":None} for r in b])
            for k in (1,8)}


def summarize(lookup):
    offices = range(len(native.OFFICES))
    groups = {term:[lookup[i,j] for i in offices] for j,term in enumerate(TERMS)}
    groups["office"] = [lookup[i,None] for i in offices]
    changes = {TERMS[y]+" vs "+TERMS[x]:moves(groups[TERMS[x]],groups[TERMS[y]]) for x,y in CONTRASTS}
    assisted = {}
    for j in BACKOFF:
        original = groups[TERMS[j]]
        recovered = [fallback if row["total"]==0 else row for row,fallback in zip(original,groups["office"],strict=True)]
        extra = sum(r["total"]==0 for r in original)
        assisted[TERMS[j]] = dict(**profile(recovered),extra=extra,changes=moves(original,recovered))
    return dict(standalone={term:lookup[None,j]["total"] for j,term in enumerate(TERMS)},
                original={k:profile(v) for k,v in groups.items()},changes=changes,assisted=assisted)


def assess(rows):
    slots = schedule()
    require(len(rows)==2*len(slots))
    tables = []
    for repeat,batch in enumerate((rows[:99],rows[99:][::-1])):
        lookup = {}
        for (i,j),r in zip(slots,batch,strict=True):
            require(set(r)=={"office","mode","repeat","total","position"})
            require(r["repeat"] is bool(repeat) and type(r["office"]) is type(i) and type(r["mode"]) is type(j))
            require((r["office"],r["mode"])==(i,j))
            require(type(r["total"]) is int and 0<=r["total"]<=10**10)
            require((i,j)!=(None,None) or r["total"]==0)
            p = r["position"]
            require(p is None or i is not None and type(p) is int and 1<=p<=min(8,r["total"]))
            lookup[i,j]=r
        tables.append(lookup)
    a,b = tables
    passes = [summarize(t) for t in tables]
    flags = {TERMS[j]:{key:all(p["assisted"][TERMS[j]]["changes"][key]["gained"]>=2 for p in passes)
                       for key in ("top1","top8")} for j in BACKOFF}
    return dict(first=passes[0],repeat=passes[1],promising=flags,
                shifted=sum(a[s]["position"]!=b[s]["position"] for s in slots),
                changed=sum(a[s]["total"]!=b[s]["total"] for s in slots))


def verify(path,plan):
    doc = json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=native.aggregates.unique)
    require(set(doc)=={"plan","rows","summary"} and doc["plan"]==plan)
    result = assess(doc["rows"])
    require(doc["summary"]==result)
    return result


def run(site,plan,path):
    native.ATTEMPTS.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(site in native.SITES)
    marker = native.ATTEMPTS/("vocabulary-v1-"+site+".attempt")
    with open(path,"x",encoding="utf-8",opener=lambda p,f:os.open(p,f,0o600)) as stream:
        with open(marker,"x",opener=lambda p,f:os.open(p,f,0o600)):
            pass
        try:
            rows = collect(site)
            result = assess(rows)
            require(prepare(site)==plan)
        except BaseException:
            print(json.dumps(dict(excluded=True)),file=stream)
            raise
        print(json.dumps(dict(plan=plan,rows=rows,summary=result)),file=stream)
    return verify(path,plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site",choices=native.SITES)
    parser.add_argument("--consent")
    parser.add_argument("--out",type=Path)
    parser.add_argument("--verify",type=Path)
    args = parser.parse_args()
    try:
        plan = prepare(args.site)
        if args.out is None and args.consent is None:
            value = verify(args.verify,plan) if args.verify else plan
        elif args.out and args.consent==plan["consent"] and not args.verify:
            value = run(args.site,plan,args.out)
        else:
            parser.error("Use the matching consent and a new private log.")
    except Exception:
        raise SystemExit("Vocabulary check failed. Check the pinned inputs and private log.") from None
    print(json.dumps(value,indent=2))


if __name__=="__main__":
    main()

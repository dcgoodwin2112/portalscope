"""Measure native search for the eight pinned local payment datasets. Read-only, no model."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import time

from opendata_agent_check import aggregates
from opendata_agent_check.model import valid_key
from opendata_agent_check.workspace import payment_reader as portal
from opendata_agent_check.workspace.selection import digest
from tools import catalogue_cues as cues

require = aggregates.require
OFFICES = ("alder","ash","birch","elm","linden","oak","spruce","willow")
QUERIES = {"office":"","payments":" payments","transactions":" payment transactions","transfers":" transfers"}
SITES = ("dkan","ckan")
WINDOW = 8
ATTEMPTS = Path(__file__).resolve().parents[1]/"private"/"observatory"/"native-search-attempts"


def schedule():
    slots = []
    modes = list(QUERIES)
    for i,office in enumerate(OFFICES):
        for mode in modes[i%4:]+modes[:i%4]:
            slots.append(dict(office=office,mode=mode))
    return [s | dict(repeat=repeat) for repeat in (False,True) for s in (slots[::-1] if repeat else slots)]


def target(site,office):
    require(site in SITES and office in OFFICES)
    return portal.all_tables()[office+"-payments"]["pins"][site]["dataset"]


def parse(site,doc,offset=0):
    require(type(doc) is dict and site in SITES)
    if site=="ckan":
        require(doc.get("success") is True and type(doc.get("result")) is dict)
        body = doc["result"]
        total = body.get("count")
        require(type(body.get("results")) is list)
    else:
        body = doc
        total = body.get("total")
        if type(total) is str:
            require(re.fullmatch("[0-9]{1,10}",total))
            total = int(total)
    rows = body.get("results")
    require(type(total) is int and 0<=total<=10**10 and type(rows) in (list,dict))
    require(len(rows)==min(total-offset,WINDOW))
    ids = []
    for key,row in (rows.items() if type(rows) is dict else enumerate(rows)):
        require(type(row) is dict)
        if site=="ckan":
            require(row.get("private") is False and row.get("state")=="active")
            identifier = row.get("id")
        else:
            identifier = row.get("identifier")
            if type(key) is str:
                require(key=="dkan_dataset/"+str(identifier))
        require(valid_key(identifier) and identifier not in ids)
        ids.append(identifier)
    return total,ids


def search(adapter,end,slot=None,page=1):
    require(1<=page<=10 and (slot is None or page==1))
    offset = (page-1)*WINDOW
    site = adapter.platform
    if site=="ckan":
        path,params,param = "/api/3/action/package_search",dict(rows=WINDOW,start=offset),"q"
    else:
        require(site=="dkan")
        path,params,param = "/api/1/search",{"page-size":WINDOW,"page":page,"facets":"false"},"fulltext"
    if slot is not None:
        office,mode = slot["office"],slot["mode"]
        require(office in OFFICES and mode in QUERIES)
        params[param] = office.title()+QUERIES[mode]
    doc = aggregates.read(adapter,adapter.url(path,params),"task-fetch",task=True,until=end)
    return parse(site,doc,offset)


def inventory(adapter,end):
    total,ids = search(adapter,end)
    require(len(OFFICES)<=total<=10*WINDOW)
    for page in range(2,(total+WINDOW-1)//WINDOW+1):
        count,more = search(adapter,end,page=page)
        require(total==count)
        ids.extend(more)
    require(len(set(ids))==total)
    require(all(target(adapter.platform,k) in ids for k in OFFICES))
    return total,digest(sorted(ids))


def title_overlap(snapshot):
    def words(text):
        return set(re.findall("[a-z0-9]+",text.lower()))
    return {mode:sum(words(k+suffix)<=words(v[1]["title"]) for k,v in snapshot.items())
            for mode,suffix in QUERIES.items()}


def prepare(site):
    require(site in SITES and sorted(portal.KEYS)==list(OFFICES))
    ca = cues.old.CA
    require(sha256(Path(ca).read_bytes()).hexdigest()==cues.TRUST)
    end = time.monotonic()+120
    adapter = portal.adapter(site,end,None,ca,model=False)
    total,members = inventory(adapter,end)
    snapshot = {}
    for office in OFFICES:
        name = office+"-payments"
        snapshot[office] = [target(site,office),portal.metadata(adapter,name,end),portal.rows(adapter,name,end)]
    require(len({item[0] for item in snapshot.values()})==len(OFFICES))
    plan = dict(version="catalogue-native/1",site=site,catalogue=total,inventory=members,titleOverlap=title_overlap(snapshot),window=WINDOW,offices=list(OFFICES),
                searches=len(schedule()),queries=QUERIES,snapshot=digest(snapshot),trust=cues.TRUST,
                disclosure="Fixed synthetic search terms to the selected local portal only. No model or writes.")
    return plan|dict(consent=digest([plan,sha256(Path(__file__).read_bytes()).hexdigest(),cues.q.code_digest(),
                                     schedule(),aggregates.ORIGINS[site]]))


def collect(site):
    for i,s in enumerate(schedule()):
        if i%16==0:
            end = time.monotonic()+120
            require(sha256(Path(cues.old.CA).read_bytes()).hexdigest()==cues.TRUST)
            a = portal.adapter(site,end,None,cues.old.CA,model=False)
        total,ids = search(a,end,s)
        wanted = target(site,s["office"])
        yield s|dict(total=total,returned=len(ids),position=ids.index(wanted)+1 if wanted in ids else None,
                     fingerprint=digest(ids))


def tally(rows):
    return {f"top{k}":sum(r["position"] is not None and r["position"]<=k for r in rows)
            for k in (1,4,8)} | dict(empty=sum(r["total"]==0 for r in rows))


def difference(before,after):
    pairs = [(x["position"] is not None,y["position"] is not None) for x,y in zip(before,after,strict=True)]
    return dict(gained=pairs.count((False,True)),lost=pairs.count((True,False)))


def assess(rows):
    lookup = {}
    for slot,row in zip(schedule(),rows,strict=True):
        require(set(row)==set(slot)|{"total","returned","position","fingerprint"})
        require(all(row[k]==v for k,v in slot.items()) and type(row["repeat"]) is bool)
        require(type(row["total"]) is int and 0<=row["total"]<=10**10)
        require(type(row["returned"]) is int and row["returned"]==min(row["total"],WINDOW))
        p = row["position"]
        require(p is None or type(p) is int and 1<=p<=row["returned"])
        require(type(row["fingerprint"]) is str and re.fullmatch("[a-f0-9]{64}",row["fingerprint"]))
        lookup[row["mode"],row["repeat"],row["office"]] = row
    result = {}
    for mode in QUERIES:
        a,b = [[lookup[mode,repeat,k] for k in OFFICES] for repeat in (False,True)]
        if mode=="office":
            reference = (a,b)
        changes = [difference(x,y) for x,y in zip(reference,(a,b))]
        verdict = "inconclusive"
        for yes,no,label in (("gained","lost","gain"),("lost","gained","decline")):
            if all(d[yes]>=2 and d[no]==0 for d in changes):
                verdict = label
        result[mode] = dict(gainRoom=[sum(r["position"] is None for r in x) for x in reference],
                            declineRoom=[sum(r["position"] is not None for r in x) for x in reference],
                            first=tally(a),repeat=tally(b),changes=changes,decision=verdict,
                            shifted=sum(x["position"]!=y["position"] for x,y in zip(a,b)),
                            reordered=sum(x["fingerprint"]!=y["fingerprint"] for x,y in zip(a,b)),
                            totalsChanged=sum(x["total"]!=y["total"] for x,y in zip(a,b)))
    return result


def verify(path,plan):
    header,*rows,footer = map(json.loads,path.read_text(encoding="utf-8").splitlines())
    require(header==dict(plan=plan) and footer==assess(rows))
    return footer


def run(site,plan,path):
    rows = []
    with open(path,"x",encoding="utf-8",opener=lambda p,f:os.open(p,f,0o600)) as stream:
        def emit(value):
            print(json.dumps(value),file=stream,flush=True)
        ATTEMPTS.mkdir(mode=0o700,parents=True,exist_ok=True)
        marker = ATTEMPTS/(plan["consent"]+".attempt")
        with open(marker,"x",opener=lambda p,f:os.open(p,f,0o600)):
            pass
        emit(dict(plan=plan))
        reason = "search-failed"
        try:
            for row in collect(site):
                rows.append(row)
                emit(row)
            reason = "closing-check"
            closed = prepare(site)
            reason = "drift"
            require(closed==plan)
            reason = "integrity"
            result = assess(rows)
        except BaseException:
            emit(dict(excluded=reason,recorded=len(rows)))
            raise
        emit(result)
    return verify(path,plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site",choices=SITES)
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
            parser.error("Review the preview and supply matching --consent and a fresh --out file.")
    except Exception:
        raise SystemExit("Native search check failed. Verify local fixtures, response shape and log integrity.") from None
    print(json.dumps(value,indent=2))


if __name__ == "__main__":
    main()

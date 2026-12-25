"""Matched terminal-query diagnostic on a separate, cold local replica."""
import argparse
import json
from pathlib import Path
from tools import cms_relevance_clone as c, cms_relevance_score as scoring

s,b,require = c.s,c.b,c.require
ROOT = c.ROOT


def save(name,value):
    with (ROOT/(name+".json")).open("xb") as f:
        f.write(b.snap.encode(value))


def get(name):
    return json.loads(b.snap.read_file(ROOT,name+".json",1_500_000),object_pairs_hook=b.snap.unique)


def plan():
    require(s.initial()==s.get("started"))
    return dict(queries=s.get("started"),base=s.freeze(),
                blocks=[s.get(f"end-{i}") for i in range(4)],
                code=[b.snap.digest(Path(f).read_bytes()) for f in (__file__,c.__file__)],
                clone=s.e.prior.digest(get("clone")))


def amended(create=False):
    doc,files = b.snap.read(c.lab.ROOT/"source",c.lab.APPROVED)
    entries = s.policy.descriptions({x["id"]:x for x in doc["entries"]},files)
    content = b.snap.encode(doc | dict(entries=list(entries.values())))
    folder = ROOT/"amended"
    if create:
        folder.mkdir(mode=0o700)
        for name,data in [("source.json",content),*((k+".csv",t[0]) for k,t in files.items())]:
            with (folder/name).open("xb") as f:
                f.write(data)
    digest = b.snap.digest(content)
    b.snap.read(folder,digest)
    return folder,digest


def verify(site,edited):
    root,pin = amended() if edited else (c.lab.ROOT/"source",c.lab.APPROVED)
    receipt = b.check.verify(site,root,pin)
    baseline = json.loads((c.lab.ROOT/(site+"-verified.json")).read_text())
    require(receipt==baseline | dict(approved=pin))
    c.target(site)


def queries(i,entries):
    paths = s.closed(i,entries)
    return {name:s.previous.old.terminal(row) for name,row in paths.items() if name.endswith("-slots")}


def measure(i,edited):
    site,j = b.BLOCKS[i]
    entries,files,_ = s.verified()
    index = s.cap.native.Index(site,s.policy.descriptions(entries,files) if edited else entries,files)
    paths = s.closed(i,entries)
    rows = {name:index.search(term) for name,term in queries(i,entries).items()}
    require(len(index.cache)<=24)
    index.confirm()
    if not edited:
        require(all(ids==paths[name]["final"] for name,ids in rows.items()))
    print("verified",site,j,"amended" if edited else "control",flush=True)
    return dict(distinct=len(index.cache),results=rows)


def capture(site):
    require(site in b.BASE and plan()==get("plan"))
    c.parked()
    save("start-"+site,plan())
    try:
        c.start(site)
        verify(site,False)
        blocks = [i for i,(platform,_) in enumerate(b.BLOCKS) if platform==site]
        for edited in (False,True):
            c.update(site,edited)
            verify(site,edited)
            for i in blocks:
                save(("edited-" if edited else "control-")+str(i),measure(i,edited))
            verify(site,edited)
        require(plan()==get("plan"))
        save("done-"+site,s.e.prior.digest(receipts(site)))
    finally:
        c.stop()


def receipts(site):
    entries,_,_ = s.verified()
    values = {}
    for i,(platform,j) in enumerate(b.BLOCKS):
        if site!=platform:
            continue
        paths = s.closed(i,entries)
        for stage in ("control-","edited-"):
            data = get(stage+str(i))
            terms = queries(i,entries)
            require(set(data["results"])==set(terms))
            index = {}
            for name,term in terms.items():
                ids = data["results"][name]
                require(type(ids) is list and len(set(ids))==len(ids)<=8 and set(ids)<=entries.keys())
                if term:
                    require(index.setdefault(term,ids)==ids)
                else:
                    require(not ids)
                if stage=="control-":
                    require(ids==paths[name]["final"])
            require(len(index)==data["distinct"])
            values[stage+str(i)] = data
    return values


def jobs(entries,files):
    """Use one namespace for identical original and amended selection inputs."""
    seen = {}
    for label,origin,_,j,m,k,a,row,options in scoring.jobs(entries,files):
        if a!="subject":
            signature = (j,m,k,s.previous.old.terminal(row),tuple(row["final"]),s.e.prior.digest(options))
            seen.setdefault(signature,origin)
    updated = s.policy.descriptions(entries,files)
    for i,(site,j) in enumerate(b.BLOCKS):
        terms = queries(i,entries)
        edited = get("edited-"+str(i))["results"]
        for m,k,a in s.schedule(j):
            if a!="slots":
                continue
            name = f"{m}-{k}-slots"
            term,ids = terms[name],edited[name]
            options = scoring.cards(ids,updated,files)
            label = f"native-{i}-{m}-{k}"
            signature = (j,m,k,term,tuple(ids),s.e.prior.digest(options))
            row = dict(first=dict(query=term),ids=ids,retry=None,final=ids,method="fixed")
            yield label,seen.setdefault(signature,label),site,j,m,k,"slots",row,options


def baseline(entries,files,scores):
    seen = {}
    cache = {}
    for job in scoring.jobs(entries,files):
        if job[0]==job[1]:
            scoring.check_reuse(job,scores[job[0]],seen)
    for (j,m,k,stage,key),(label,values) in seen.items():
        cache[stage,j,m,k,key] = label,values[0] if stage=="verification" else dict(zip(scoring.FIELDS,values))
    return seen,cache


def run(live=False):
    require(plan()==get("plan"))
    for site in b.BASE:
        require(get("done-"+site)==s.e.prior.digest(receipts(site)))
    original,scores = scoring.collect()
    frozen = dict(plan=plan(),base=s.get("closed"),blocks=[get("done-"+x) for x in b.BASE])
    entries,files,keys = s.verified(live)
    seen,cache = baseline(entries,files,scores)
    if live:
        save("scoring",frozen)
    require(get("scoring")==frozen)
    rows,added = [],{}
    for job in jobs(entries,files):
        label,origin = job[:2]
        if label==origin:
            if live:
                save(label,scoring.run(job,entries,files,keys[job[5]],cache))
            added[label]=scores[label]=get(label)
            scoring.check_reuse(job,scores[label],seen)
        for row in scoring.expand(job,scores[origin]):
            name = "indexed" if row["arm"]=="slots" else "indexed_verified"
            rows.append(row | dict(arm=name))
    require(len(rows)==192 and plan()==get("plan"))
    closed = dict(frozen=frozen,extra=s.e.prior.digest(added))
    if live:
        s.verified(True)
        save("closed",closed)
    require(closed==get("closed"))
    return original+rows,added


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("create","dkan","ckan","score","report","stop"))
    step = parser.parse_args().step
    if step=="create":
        c.create()
        amended(True)
        save("plan",plan())
    elif step=="stop":
        c.stop()
    elif step in b.BASE:
        capture(step)
    else:
        rows,added = run(step=="score")
        from tools.cms_relevance_report import totals
        result = {a:totals([x for x in rows if x["arm"]==a and x["kind"]!=b.ABSENT])
                  for a in ("slots","described","indexed","verified","both","indexed_verified")}
        result["additionalCalls"] = sum(len(x["costs"]) for x in added.values())
        result["additionalTokens"] = sum(sum(x["costs"].values()) for x in added.values())
        print(json.dumps(result,indent=2))

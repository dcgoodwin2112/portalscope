"""Two matched unchanged saves followed by indexed descriptions on one fresh private copy."""
import argparse
from contextlib import contextmanager
from pathlib import Path

from tools import cms_confirm as t, cms_relevance_native as n

s,b,c,require = t.old,t.b,n.c,t.require
ROOT = c.lab.ROOT/"confirm-copy"
STAGES = ("first","control","edited")
digest = t.e.prior.digest


@contextmanager
def replica():
    old = c.NAME,c.ROOT,c.LAB,n.ROOT
    require(old[0]=="portalscope-measures-b" and old[1]==old[3])
    try:
        c.NAME,c.ROOT,c.LAB,n.ROOT = "portalscope-confirm",ROOT,ROOT/"lab",ROOT
        yield
    finally:
        c.NAME,c.ROOT,c.LAB,n.ROOT = old


def frozen():
    require(t.seal()==t.get("initial"))
    code = [Path(__file__),Path(n.__file__),Path(c.__file__)]
    code.extend(Path(__file__).with_name(f"cms_confirm_{k}.py") for k in ("policy","score"))
    return dict(proposals=t.get("initial"),plan=t.plan(),code=[b.snap.digest(x.read_bytes()) for x in code],
                copy=b.snap.digest(b.snap.read_file(ROOT,"clone.json",8192)))


def create():
    require(t.seal()==t.get("initial"))
    with replica():
        c.create()
        n.amended(True)
        t.save("capture",frozen())


def tag(site,stage,j):
    require(site in b.BASE and stage in STAGES and j in (1,2))
    return f"{site}-{stage}-{j}"


def block(site,stage,j,entries):
    data = t.get(tag(site,stage,j))
    require(data["seal"]==digest(t.get("capture")))
    paths = data["paths"]
    require(set(paths)=={f"{m}-{k}" for m,k in t.schedule(j)})
    reference = t.get(tag(site,"first",j))["paths"] if stage!="first" else paths
    index = {}
    for m,k in t.schedule(j):
        key = f"{m}-{k}"
        path,ref = paths[key],reference[key]
        s.previous.checked("slots",ref,entries)
        require(ref["first"]["query"]==t.proposal(j,m,k)["query"])
        if ref["method"]=="model":
            correction = t.e.base.check_proposal(t.get(f"retry-{j}-{key}"))
            require(ref["cost"]==correction["tokens"] and ref["retry"]["query"]==correction["query"])
        else:
            require(ref["cost"]==0)
        require(path==ref | dict(ids=path["ids"],final=path["final"]))
        if stage!="edited":
            require(path==ref)
        for term,ids in ((path["first"]["query"],path["ids"]),(s.previous.old.terminal(path),path["final"])):
            require(type(ids) is list and len(set(ids))==len(ids)<=8 and set(ids)<=entries.keys())
            if term:
                require(index.setdefault(term,ids)==ids)
            else:
                require(not ids)
    require(len(index)==data["distinct"]<=128)
    return data


def collect(site,stage,j,entries,files):
    idx = s.cap.native.Index(site,entries,files)
    saved = t.get(tag(site,"first",j))["paths"] if stage!="first" else {}
    paths = {}
    for m,k in t.schedule(j):
        key = f"{m}-{k}"
        if saved:
            ref = saved[key]
            ids = idx.search(ref["first"]["query"])
            final = idx.search(s.previous.old.terminal(ref))
            paths[key] = ref | dict(ids=ids,final=final)
            continue
        term = t.proposal(j,m,k)["query"]
        cost = 0

        def fix():
            nonlocal cost
            name = f"retry-{j}-{key}"
            if site=="ckan" and t.get(tag("dkan","first",j))["paths"][key]["method"]=="model":
                retry = t.get(name)
            else:
                retry = t.e.generate(m,t.TASKS[k],"slots",dict(query=term))
                t.save(name,retry)
            cost = retry["tokens"]
            return t.e.base.check_proposal(retry)

        path = s.cap.path("slots",term,idx.search,fix)
        paths[key] = path | dict(cost=cost)
    idx.confirm()
    t.save(tag(site,stage,j),dict(paths=paths,distinct=len(idx.cache),seal=digest(t.get("capture"))))
    block(site,stage,j,entries)
    print(site,stage,j,"sealed",flush=True)


def receipt(site,entries):
    return digest([block(site,a,j,entries) for a in STAGES for j in (1,2)])


def capture(site):
    require(site in b.BASE and frozen()==t.get("capture"))
    entries,files,_ = t.verified(True)
    if site=="ckan":
        require(receipt("dkan",entries)==t.get("closed-dkan"))
    t.save("start-"+site,t.get("capture"))
    with replica():
        try:
            c.start(site)
            n.verify(site,False)
            for stage in STAGES:
                edit = stage=="edited"
                c.update(site,edit)
                n.verify(site,edit)
                cards = s.policy.descriptions(entries,files) if edit else entries
                for j in (1,2):
                    collect(site,stage,j,cards,files)
                n.verify(site,edit)
            t.verified(True)
            require(t.get("capture")==frozen())
            t.save("closed-"+site,receipt(site,entries))
        finally:
            c.stop()


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("create","dkan","ckan","stop"))
    step = parser.parse_args().step
    if step=="create":
        create()
    elif step=="stop":
        with replica():
            c.stop()
    else:
        capture(step)

"""Single additional CKAN replica. Require two stable same-save controls before edits."""
import argparse
from contextlib import contextmanager
from pathlib import Path
from tools import cms_relevance_native as n

c,s,b,require = n.c,n.s,n.b,n.require
ROOT = c.lab.ROOT/"measures-c"
STAGES = ("before","first","second","edited")


@contextmanager
def replica():
    # Dedicated single-operator command, no concurrent users of the clone module.
    old = c.NAME,c.ROOT,c.LAB,n.ROOT
    require(old[0]=="portalscope-measures-b" and old[1]==old[3])
    try:
        c.NAME,c.ROOT,c.LAB,n.ROOT = "portalscope-measures-c",ROOT,ROOT/"lab",ROOT
        yield
    finally:
        c.NAME,c.ROOT,c.LAB,n.ROOT = old


def pin():
    return dict(plan=n.plan(),control=b.snap.digest(Path(__file__).read_bytes()))


def check(stage,i):
    require(stage in STAGES and i in (1,2))
    entries,_,_ = s.verified()
    item = n.get(f"{stage}-{i}")
    terms = n.queries(i,entries)
    require(item.keys()=={"results","distinct"} and terms.keys()==item["results"].keys())
    index = {}
    for key,q in terms.items():
        ids = item["results"][key]
        require(type(ids) is list and len(set(ids))==len(ids)<=8 and set(ids)<=entries.keys())
        if q:
            require(index.setdefault(q,ids)==ids)
        else:
            require(not ids)
    require(item["distinct"]==len(index))
    if stage=="second":
        require(item==n.get(f"first-{i}"))
    return item


def receipt():
    require(pin()==n.get("plan"))
    return dict(plan=pin(),data=s.e.prior.digest([check(a,i) for a in STAGES for i in (1,2)]))


def capture():
    with replica():
        c.create()
        n.amended(True)
        n.save("plan",pin())
        try:
            c.start("ckan")
            n.verify("ckan",False)
            entries,files,_ = s.verified()
            for stage in STAGES:
                edited = stage=="edited"
                if stage!="before":
                    c.update("ckan",edited)
                n.verify("ckan",edited)
                for i in (1,2):
                    cards = s.policy.descriptions(entries,files) if edited else entries
                    index = s.cap.native.Index("ckan",cards,files)
                    results = {k:index.search(q) for k,q in n.queries(i,entries).items()}
                    index.confirm()
                    n.save(f"{stage}-{i}",dict(results=results,distinct=len(index.cache)))
                    check(stage,i)
                    print("verified",stage,i,flush=True)
                n.verify("ckan",edited)
            n.save("done",receipt())
        finally:
            c.stop()


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("capture","stop"))
    if parser.parse_args().step=="stop":
        with replica():
            c.stop()
    else:
        capture()

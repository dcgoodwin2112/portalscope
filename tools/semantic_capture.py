"""Read-only native search on the two parked coverage copies."""
import argparse
from pathlib import Path
from tools import semantic_queries as q

lab, b, require = q.lab, q.b, q.require
ROOT = q.BASE/"rankings"


def pin():
    return dict(queries=q.get(q.ROOT,"closed"), clone=q.digest(q.get(lab.ROOT,"clone")),
                previous=q.get(lab.RANKS,"closed"), code=[b.snap.digest(Path(f).read_bytes())
                for f in (__file__, b.native.__file__)])


def batch(c, site, entries, files, terms):
    require(0 < len(terms)==len(set(terms))<=140)
    orders = {}
    for start in range(0,len(terms),40):
        orders.update(c.capture(site,entries,files,terms[start:start+40]))
    require(orders.keys()==set(terms))
    return orders


def run(site):
    require(site in b.BASE and ROOT.resolve()==ROOT)
    lab.verify()
    work,_ = q.generate()
    tasks, entries, files, _, _ = q.collection()
    for (_,_,i),(first,usual) in work.items():
        term = q.policy.fallback(tasks[i].question,first,usual)
        q.old.capture.validate(term,"slots",True)
        require(not first or not term or first.lower()!=term.lower())
    frozen = pin()
    ROOT.mkdir(mode=0o700,exist_ok=True)
    with lab.separate(), lab.configured() as c, lab.lab.isolated() as clone:
        require(clone.NAME == lab.NAME and clone.LAB == lab.LAB)
        q.save(ROOT, "started-"+site, frozen)
        rankings = {}
        try:
            clone.start(site)
            c.check(site,entries,files)
            for j in (1,2):
                terms = q.words(work,tasks,j)
                orders = batch(c,site,entries,files,terms)
                require(orders==batch(c,site,entries,files,terms[::-1]))
                rankings[str(j)] = orders
                print(site,j,len(orders),"stable searches",flush=True)
            c.check(site,entries,files)
            clone.target(site)
        finally:
            clone.stop()
        clone.parked()
    require(pin()==frozen)
    q.save(ROOT,site,rankings)


def verify(close=False):
    lab.verify()
    work,_ = q.generate()
    tasks, entries, _, _, _ = q.collection()
    frozen = pin()
    rankings = {}
    for site in b.BASE:
        require(q.get(ROOT,"started-"+site)==frozen)
        data = q.get(ROOT,site)
        require(set(data)=={"1","2"})
        for j in (1,2):
            orders = data[str(j)]
            require(set(orders)==set(q.words(work,tasks,j)))
            for ids in orders.values():
                require(type(ids) is list and len(ids)==len(set(ids))<=8 and set(ids)<=entries.keys())
            rankings[site,j] = orders
    require(set(rankings)==set(b.BLOCKS))
    end = q.digest([frozen,[rankings[k] for k in b.BLOCKS]])
    if close:
        q.save(ROOT,"closed",end)
    require(q.get(ROOT,"closed")==end)
    require({p.name for p in ROOT.iterdir()}=={"started-"+s+".json" for s in b.BASE}
            | {s+".json" for s in b.BASE} | {"closed.json"})
    return rankings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=(*b.BASE,"seal","verify"))
    step = parser.parse_args().step
    if step in b.BASE:
        run(step)
    else:
        verify(step=="seal")
        print("Verified all native search blocks")

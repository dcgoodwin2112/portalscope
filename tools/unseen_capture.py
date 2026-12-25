"""Publish only in dedicated local copies and verify both search orders."""
from pathlib import Path
from tools import unseen_queries as q

lab, b, require = q.lab, q.b, q.require
ROOT = lab.RANKS


def pin():
    return dict(queries=q.get(q.ROOT,"closed"), clone=q.digest(q.get(lab.ROOT,"clone")),
                code=[b.snap.digest(Path(f).read_bytes()) for f in (__file__,b.native.__file__)])


def prepare():
    q.generate()
    with lab.isolated() as clone, lab.configured() as c:
        require(clone.ROOT==lab.ROOT and c.ROOT==ROOT)
        for group in b.lab.GROUPS.values():
            for service in group:
                require(clone.identity(service,False)==q.get(lab.ROOT,"clone")[service])
        c.prepare()
        q.save(ROOT,"protocol",pin())


def batch(c,site,entries,files,terms):
    require(0<len(terms)==len(set(terms))<=168)
    orders = {}
    for start in range(0,len(terms),40):
        orders.update(c.capture(site,entries,files,terms[start:start+40]))
    require(orders.keys()==set(terms))
    return orders


def run(site):
    require(site in b.BASE and ROOT.resolve()==ROOT)
    work,_ = q.generate()
    tasks,entries,files,_,_ = q.collection()
    frozen = pin()
    with lab.isolated() as clone, lab.configured() as c:
        require(clone.ROOT==lab.ROOT and c.ROOT==ROOT)
        require(q.get(ROOT,"protocol")==frozen and q.get(ROOT,"plan")==c.pin())
        q.save(ROOT,"started-"+site,frozen)
        rankings = {}
        try:
            clone.start(site)
            c.publish(clone,site)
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
        for service in b.lab.GROUPS[site]:
            require(clone.identity(service,False)==q.get(lab.ROOT,"clone")[service])
        require(q.get(ROOT,"plan")==c.pin())
    require(pin()==frozen)
    q.save(ROOT,site,rankings)


def verify(close=False):
    frozen = pin()
    require(q.get(ROOT,"protocol")==frozen)
    for site in b.BASE:
        require(q.get(ROOT,"started-"+site)==frozen)
    with lab.configured() as c:
        rankings = c.verify(close)
    require(set(rankings)==set(b.BLOCKS))
    receipt = q.digest([q.pin(),frozen,q.get(ROOT,"closed")])
    if close:
        q.save(ROOT,"receipt",receipt)
    require(q.get(ROOT,"receipt")==receipt)
    require({p.name for p in ROOT.iterdir()}=={"started-"+s+".json" for s in b.BASE}
            | {s+".json" for s in b.BASE} | {"closed.json","receipt.json","protocol.json","plan.json"})
    return rankings

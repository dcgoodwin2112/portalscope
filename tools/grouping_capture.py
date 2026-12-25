"""Fresh local queries and read-only recapture in the existing verified lab copies."""
import argparse
from pathlib import Path

from tools import unseen_score as previous, grouping_policy as policy

q, b, require = previous.q, previous.b, previous.require
ROOT = q.BASE.parent / "grouping"
QUERIES = ROOT / "queries"
RANKS = ROOT / "rankings"


def pin():
    require(ROOT.resolve() == ROOT)
    return dict(inputs=q.pin(), previous=q.get(previous.capture.ROOT, "receipt"),
                code=[b.snap.digest(Path(m.__file__).read_bytes()) for m in
                      (policy, policy.procedure, policy.semantic, policy.semantic.old.baseline.first, previous, previous.capture,
                       previous.prev, previous.prev.prior, previous.prev.prior.previous, q.lab.capture)],
                capture=b.snap.digest(Path(__file__).read_bytes()),
                score=b.snap.digest(Path(__file__).with_name("grouping_score.py").read_bytes()))


def queries(live=False):
    frozen = pin()
    if live:
        previous.capture.verify()
        ROOT.mkdir(mode=0o700, exist_ok=True)
        q.save(ROOT, "protocol", frozen)
    require(q.get(ROOT, "protocol") == frozen and QUERIES.resolve() == QUERIES)
    with q.lab.prior.settings(q, ROOT=QUERIES):
        result = q.generate(live)
    require(pin() == frozen)
    return result


def words(work, j):
    return list(dict.fromkeys(w for m, i in q.schedule(j) for w in work[j, m, i] if w))


def validate(ranks, terms, entries, old):
    require(set(ranks) == set(terms) and 0 < len(terms) <= 112)
    for word, ids in ranks.items():
        require(type(ids) is list and len(ids) == len(set(ids)) <= 8 and set(ids) <= entries.keys())
        require(word not in old or old[word] == ids)


def capture(site):
    require(site in b.BASE and RANKS.resolve() == RANKS)
    work, _ = queries()
    original = previous.capture.verify()
    _, entries, files, _, _ = q.collection()
    RANKS.mkdir(mode=0o700, exist_ok=True)
    with q.lab.isolated() as clone, q.lab.configured() as adapter:
        require(clone.ROOT == q.lab.ROOT)
        identities = q.get(q.lab.ROOT, "clone")
        for service in b.lab.GROUPS[site]:
            require(clone.identity(service, False) == identities[service])
        q.save(RANKS, "started-" + site, q.get(QUERIES, "closed"))
        data = {}
        try:
            clone.start(site)
            adapter.check(site, entries, files)
            for j in (1, 2):
                terms = words(work, j)
                ranks = previous.capture.batch(adapter, site, entries, files, terms)
                for prior in (1, 2):
                    validate(ranks, terms, entries, original[site, prior])
                require(ranks == previous.capture.batch(adapter, site, entries, files, terms[::-1]))
                data[str(j)] = ranks
                print(site, j, len(terms), "stable searches", flush=True)
            adapter.check(site, entries, files)
            clone.target(site)
        finally:
            clone.stop()
        clone.parked()
        for service in b.lab.GROUPS[site]:
            require(clone.identity(service, False) == identities[service])
    require(queries()[0] == work)
    q.save(RANKS, site, data)


def verified(close=False):
    require(RANKS.resolve() == RANKS)
    work, _ = queries()
    entries = q.collection()[1]
    old = previous.capture.verify()
    orders = {}
    for site in b.BASE:
        require(q.get(RANKS, "started-" + site) == q.get(QUERIES, "closed"))
        blocks = q.get(RANKS, site)
        require(set(blocks) == {"1", "2"})
        for j in (1, 2):
            orders[site, j] = blocks[str(j)]
            for prior in (1, 2):
                validate(blocks[str(j)], words(work, j), entries, old[site, prior])
    for site in b.BASE:
        validate(orders[site, 1], words(work, 1), entries, orders[site, 2])
    receipt = q.digest([pin(), q.get(QUERIES, "closed"), [orders[k] for k in b.BLOCKS]])
    if close:
        q.save(RANKS, "closed", receipt)
    require(q.get(RANKS, "closed") == receipt)
    require({p.name for p in RANKS.iterdir()} == {"started-" + s + ".json" for s in b.BASE}
            | {s + ".json" for s in b.BASE} | {"closed.json"})
    return orders


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("generate", "dkan", "ckan", "seal", "verify"))
    step = parser.parse_args().step
    if step == "generate":
        print("Query tokens", queries(True)[1])
    elif step in b.BASE:
        capture(step)
    else:
        verified(step == "seal")
        print("Verified local rankings")

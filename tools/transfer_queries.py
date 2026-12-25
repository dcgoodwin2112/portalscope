"""Local subject proposals, native publication, search capture and offline replay."""
import argparse
from pathlib import Path
import random

from tools import transfer_lab as lab, grouping_capture as old

q, b, require = old.q, old.b, old.require
ROOT, RANKS = lab.ROOT, lab.RANKS
QUERIES = ROOT/"queries"


def collection(live=False):
    t, e, f, cited = lab.cases.cases()
    extra, tables, _ = q.old.generator.pins() if live else q.old.generator.verified()
    require(len(extra) == 21 and not extra.keys() & e.keys())
    return t, e | extra, f | tables, cited


def schedule(j):
    require(j in (1, 2))
    jobs = [(m,i) for m in b.MODELS for i in range(20)]
    random.Random(716223).shuffle(jobs)
    return jobs if j == 1 else jobs[::-1]


def pin():
    require(ROOT.resolve() == ROOT and RANKS.resolve() == RANKS)
    return dict(clone=q.digest(q.get(ROOT, "clone")), inputs=q.pin(),
                lab=[b.snap.digest(Path(m.__file__).read_bytes()) for m in
                     (old, old.previous, old.previous.prev, old.previous.prev.prior,
                      old.policy, old.policy.procedure, old.policy.semantic, b, q.lab.capture)],
                code={k:b.snap.digest(Path(__file__).with_name("transfer_"+k+".py").read_bytes())
                      for k in ("queries", "cases", "lab", "reader", "score")})


def queries(live=False):
    frozen = pin()
    require(QUERIES.resolve() == QUERIES)
    require(q.get(RANKS, "prepared") == {k:b.snap.digest(v[0]) for k,v in lab.cases.cases()[2].items()})
    if live:
        QUERIES.mkdir(mode=0o700)
        q.save(QUERIES, "protocol", frozen)
    require(q.get(QUERIES, "protocol") == frozen)
    # Run only the original two slots. Do not generate extractor-specific controls.
    work, cost = {}, 0
    data = {}
    tasks = collection(live)[0]
    for j in (1, 2):
        for model, i in schedule(j):
            prior = None
            terms = []
            for slot in (1, 2):
                name = f"{j}-{model}-{i}-{slot}"
                if live:
                    value = q.old.generator.generate(model, b.Task(tasks[i].question, "", ""), "slots", prior)
                    q.save(QUERIES, name, value)
                obj = q.get(QUERIES, name)
                require(set(obj) == {"query","tokens"} and type(obj["tokens"]) is int and obj["tokens"] > 0)
                term = q.old.capture.validate(obj["query"], "slots", slot == 2)
                require(not prior or not term or term.lower() != (prior["query"] or "").lower())
                terms.append(term)
                data[name] = prior = obj
                cost += obj["tokens"]
            work[j,model,i] = terms
        if live:
            print("Pass", j, len(data), "query calls", flush=True)
    require(len(data) == 160 and pin() == frozen and tasks == collection(live)[0])
    end = q.digest([frozen, data])
    if live:
        q.save(QUERIES, "closed", end)
    require(q.get(QUERIES, "closed") == end)
    require({p.name for p in QUERIES.iterdir()} == {k+".json" for k in data} | {"protocol.json","closed.json"})
    return work, cost


def words(work, j):
    return list(dict.fromkeys(w for m,i in schedule(j) for w in work[j,m,i] if w))


def capture(site):
    require(site in b.BASE)
    work, _ = queries()
    entries, files = collection()[1:3]
    with lab.isolated() as clone, lab.configured() as adapter:
        q.save(RANKS, "started-"+site, q.get(QUERIES, "closed"))
        blocks = {}
        try:
            clone.start(site)
            adapter.publish(clone, site)
            adapter.check(site, entries, files)
            for j in (1, 2):
                terms = words(work, j)
                ranks = old.previous.capture.batch(adapter, site, entries, files, terms)
                old.validate(ranks, terms, entries, blocks.get("1", {}))
                require(ranks == old.previous.capture.batch(adapter, site, entries, files, terms[::-1]))
                blocks[str(j)] = ranks
                print(site, j, len(terms), "stable searches", flush=True)
            adapter.check(site, entries, files)
            clone.target(site)
        finally:
            clone.stop()
        clone.parked()
        for service in b.lab.GROUPS[site]:
            require(clone.identity(service, False) == q.get(ROOT, "clone")[service])
    require(work == queries()[0])
    q.save(RANKS, site, blocks)


def verify(close=False):
    work, tokens = queries()
    entries = collection()[1]
    orders = {}
    for site in b.BASE:
        require(q.get(RANKS, "started-"+site) == q.get(QUERIES, "closed"))
        blocks = q.get(RANKS, site)
        require(set(blocks) == {"1", "2"})
        for j in (1, 2):
            old.validate(blocks[str(j)], words(work, j), entries, orders.get((site, 1), {}))
            orders[site, j] = blocks[str(j)]
    result = q.digest([pin(), q.get(QUERIES, "closed"), [orders[k] for k in b.BLOCKS]])
    if close:
        q.save(RANKS, "closed", result)
    require(q.get(RANKS, "closed") == result)
    require({p.name for p in RANKS.iterdir()} == {"started-"+s+".json" for s in b.BASE}
            | {s+".json" for s in b.BASE} | {"closed.json","prepared.json"})
    return work, orders, tokens


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("generate", "dkan", "ckan", "seal", "verify"))
    step = parser.parse_args().step
    if step == "generate":
        print("Query tokens", queries(True)[1])
    elif step in b.BASE:
        capture(step)
    else:
        verify(step == "seal")
        print("Verified rankings")

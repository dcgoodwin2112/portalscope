"""Capture initial and conditional fallback searches on both indexed local replicas."""
import argparse
from pathlib import Path

from tools import cms_outcomes as q

b, require, digest = q.b, q.require, q.digest
cap = q.prior.capture.cap


def frozen():
    require(q.terms() == q.get("terms"))
    files = [Path(__file__), Path(cap.n.__file__), Path(cap.c.__file__)]
    files.extend(Path(__file__).with_name(f"cms_outcome_{s}.py") for s in ("score","panel","policy"))
    return dict(terms=q.get("terms"), proposals=q.pins(),
                code=[b.snap.digest(f.read_bytes()) for f in files],
                clone=b.snap.digest(b.snap.read_file(cap.ROOT, "clone.json", 8192)))


def queries(j):
    return list(dict.fromkeys(term for m, k in q.schedule(j) for term in q.pair(j, m, k)[:2] if term))


def validate(orders, terms, entries):
    require(set(orders) == set(terms) and len(terms) <= 128)
    for ids in orders.values():
        require(type(ids) is list and len(set(ids)) == len(ids) <= 8 and set(ids) <= entries.keys())


def seal(entries):
    require(frozen() == q.get("capture"))
    blocks = {}
    for site, j in b.BLOCKS:
        key = f"{site}-{j}"
        orders = q.get(key)
        validate(orders, queries(j), entries)
        blocks[key] = digest(orders)
    return digest([q.get("capture"), blocks])


def collect(index, terms, cards):
    orders = {term: index.search(term) for term in terms}
    index.confirm()
    validate(orders, terms, cards)
    return orders


def capture():
    entries, files, _ = q.verified(True)
    cards = q.t.old.policy.descriptions(entries, files)
    plan = frozen()
    q.save("capture", plan)
    with cap.replica():
        c = cap.c
        c.parked()
        require(not c.docker("ps", "-q", "--filter", "label=com.docker.compose.project="+c.NAME).strip())
        for site in b.BASE:
            try:
                c.start(site)
                cap.n.verify(site, True)
                results = {}
                for j in (1, 2):
                    index = q.t.old.cap.native.Index(site, cards, files)
                    results[j] = collect(index, queries(j), cards)
                cap.n.verify(site, True)
                for j, ranks in results.items():
                    q.save(f"{site}-{j}", ranks)
                print(site, "verified", flush=True)
            finally:
                c.stop()
    q.verified(True)
    q.save("captured", seal(entries))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("capture","stop","verify"))
    step = parser.parse_args().step
    if step == "capture":
        capture()
    elif step == "stop":
        with cap.replica():
            cap.c.stop()
    else:
        require(seal(q.verified()[0]) == q.get("captured"))
        print("Verified local capture")

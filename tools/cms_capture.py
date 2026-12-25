"""Capture paired native CMS searches and one eligible reformulation per path."""
import argparse
import json
from pathlib import Path

from tools import cms_queries as q

b = q.b
require = q.require


def prefixes(text):
    if not text:
        return []
    require(b.st.checked(dict(query=text)) == text)
    words = text.split(" ")
    if len(words) < 3:
        return []
    return [" ".join(words[:n]) for n in (1, 2, 3)]


class Index:
    """One anonymous fixed-parameter search cache per portal/pass, then a fresh cross-check."""
    def __init__(self, site, entries, files):
        self.inputs = site, entries, files
        self.cache = {}
        self.requests = 0

    def fetch(self, term):
        require(term is not None and b.st.checked(dict(query=term)) == term)
        if self.requests % 50 == 0 or self.portal is None:
            self.portal = b.Portal(*self.inputs)
        self.requests += 1
        require(self.requests <= 440)
        return self.portal.search(term)

    def search(self, term):
        if term is None:
            return []
        if term not in self.cache:
            self.cache[term] = self.fetch(term)
        return self.cache[term]

    def confirm(self):
        self.portal = None
        mismatches = sum(self.fetch(k) != ids for k, ids in reversed(self.cache.items()))
        print("native queries", len(self.cache), "unstable", mismatches, flush=True)
        require(not mismatches)


def seal():
    require(q.get("initial.json") == q.initial())
    return dict(inputs=q.get("initial.json"), plan=q.identity(),
                capture=b.snap.digest(Path(__file__).read_bytes()),
                lab=[b.snap.digest(Path(x.__file__).read_bytes()) for x in (b.lab, b.snap)])


def check(site):
    snapshot = b.check.verify(site, b.lab.ROOT/"source", b.lab.APPROVED)
    require(snapshot == json.loads((b.lab.ROOT/(site+"-verified.json")).read_text()))


def paired(i, m, k, arm, first, lookup, previous):
    _, j = b.BLOCKS[i]
    term = first["query"]
    ids = lookup(term)
    sweep = []
    if arm == "plain":
        sweep = [lookup(p) for p in prefixes(term)]
    retry = None
    if not ids:
        name = f"retry-{j}-{m}-{k}-{arm}.json"
        if previous and previous["retry"] is not None:
            retry = q.base.check_proposal(q.get(name))
            require(retry == previous["retry"])
        else:
            retry = q.base.check_proposal(q.proposal(m, b.TASKS[k], arm, first))
            q.save(name, retry)
        require(not retry["query"] or retry["query"].lower() != (term or "").lower())
    final = ids if ids else lookup(retry["query"])
    return dict(first=first, ids=ids, sweep=sweep, retry=retry, final=final)


def closed(i):
    rows = q.get(f"block-{i}.json")
    require(q.get(f"close-{i}.json") == q.digest(rows))
    require(rows["site"] == b.BLOCKS[i][0] and rows["run"] == b.BLOCKS[i][1])
    require(len(rows["paths"]) == 72 and len(rows["paths"]) ==
            sum(f"{m}-{k}-{a}" in rows["paths"] for m,k,a in q.schedule(rows["run"])))
    return rows


def capture(i):
    require(type(i) is int and 0 <= i < 4)
    frozen = seal()
    if not i:
        q.save("capture.json", frozen)
    require(q.get("capture.json") == frozen)
    for n in range(i):
        closed(n)
    site, j = b.BLOCKS[i]
    require(b.BLOCKS[i ^ 1][1] == j and b.BLOCKS[i ^ 1][0] != site)
    for m,k,a in q.schedule(j):
        if a == "plain":
            original = q.base.check_proposal(q.get(f"q-{j}-{m}-{k}-{a}.json"))
            for prefix in prefixes(original["query"]):
                require(b.st.checked(dict(query=prefix)) == prefix)
    prev = closed(i-1)["paths"] if i % 2 else {}
    entries, files, _ = q.base.pins()
    check(site)
    q.save(f"began-{i}.json", frozen)
    index = Index(site, entries, files)
    require(not index.search(b.TASKS["absent"].probe))
    paths = {}
    for n, (m, k, arm) in enumerate(q.schedule(j), 1):
        tag = f"{m}-{k}-{arm}"
        first = q.base.check_proposal(q.get(f"q-{j}-{tag}.json"))
        row = paired(i, m, k, arm, first, index.search, prev.get(tag))
        if prev:
            require(prev[tag]["first"] == first)
        paths[tag] = row
        if n % 18 == 0:
            print(site, j, "paths", n, flush=True)
    index.confirm()
    check(site)
    q.base.pins()
    require(seal() == frozen)
    rows = dict(site=site, run=j, paths=paths, distinct=len(index.cache))
    q.save(f"block-{i}.json", rows)
    q.save(f"close-{i}.json", q.digest(rows))
    print(site, j, "closed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=int, choices=range(4))
    capture(parser.parse_args().index)

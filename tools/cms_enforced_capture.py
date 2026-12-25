"""Search only pinned local sites and capture both attempts for each enforced path."""
import argparse
from pathlib import Path

from tools import cms_capture as native, cms_enforced as e

b = e.b
require = b.require


def validate(term, arm, retry=False):
    require(arm in e.ARMS)
    if term is not None:
        require(b.st.checked(dict(query=term)) == term)
        if arm in e.HARD:
            require(len(term.split(" ")) <= (1 if retry else 2))
            if arm == "slots":
                require(all(e.keyword(word) for word in term.split(" ")))
    return term


def original(j, model, key, arm):
    source = "subject" if arm == "clip" else arm
    proposal = e.base.check_proposal(e.get(f"q-{j}-{model}-{key}-{source}.json"))
    term = proposal["query"]
    if arm == "clip":
        term = e.limit(term,2)
    return validate(term,arm)


def path(arm, term, lookup, repair):
    first = validate(term,arm)
    ids = lookup(first) if first else []
    final, query, method = ids, first, "none"
    if not ids:
        if arm in e.HARD and first and " " in first:
            method = "head"
            query = e.limit(first,1)
        else:
            method = "model"
            query = repair()["query"]
        validate(query,arm,True)
        require(not query or query.lower() != (first or "").lower())
        final = lookup(query) if query else []
    return dict(first=dict(query=first), ids=ids, final=final, method=method,
                retry=None if method == "none" else dict(query=query))


def seal():
    require(e.initial() == e.get("initial.json"))
    return dict(plan=e.plan(), inputs=e.get("initial.json"),
                code=b.snap.digest(Path(__file__).read_bytes()),
                helpers=[b.snap.digest(Path(x.__file__).read_bytes()) for x in (native,b.snap,b.lab)])


# No primary search or scoring rule changed. The archived preflight expected
# no matches at all, but the absent transit probe matched "transition" on CKAN.
OLD = "8381ed911c65f2d6762b991f2a6becc7d974d5c564a22c46a0afc7e7e70c8b86"
FIRST = "28eb878ce43d9250fa37ea27a8904e63df2fe9e705379dbd5ff2d0fcba0bfe58"


def probe(site):
    return {"dkan":[], "ckan":["dc76-gh7x","s5xg-sys6"]}[site]


def check_seal(frozen):
    saved = e.get("capture.json")
    if saved == frozen:
        return
    require(saved == frozen | {"code":OLD})
    require(e.get("started-1.json") == saved and e.get("started-0.json") == saved)
    require(e.get("close-0.json") == FIRST)
    require(e.get("amendment.json") == frozen)


def closed(i):
    block = e.get(f"block-{i}.json")
    site, j = b.BLOCKS[i]
    require(e.get(f"close-{i}.json") == e.prior.digest(block))
    require((block["site"],block["run"]) == (site,j))
    require(set(block["paths"]) == {"-".join(parts) for parts in e.schedule(j)})
    for parts in e.schedule(j):
        m,k,a = parts
        name = "-".join(parts)
        row = block["paths"][name]
        token = original(j,m,k,a)
        require(row["first"]["query"] == token)
        if row["method"] == "model":
            given = e.base.check_proposal(e.get(f"retry-{j}-{name}.json"))
            require(row["retry"]["query"] == given["query"] and row["cost"] == given["tokens"])
        else:
            require(row["cost"] == 0)
    return block


def capture(i):
    require(type(i) is int and i in range(4))
    site,j = b.BLOCKS[i]
    require(b.BLOCKS[i ^ 1][1] == j and b.BLOCKS[i ^ 1][0] != site)
    frozen = seal()
    if i == 0:
        e.save("capture.json",frozen)
    if i == 1 and e.get("capture.json") != frozen:
        e.save("amendment.json", frozen)
    check_seal(frozen)
    if i:
        closed(i-1)
    previous = closed(i-1)["paths"] if i % 2 else {}
    entries, files, _ = e.pins()
    native.check(site)
    marker = "recheck-1" if i == 1 and (e.ROOT/"amendment.json").exists() else f"started-{i}"
    e.save(marker+".json",frozen)
    idx = native.Index(site, entries, files)
    require(idx.search(e.TASKS["absent"].probe) == probe(site))
    paths = {}
    for n,(model,key,arm) in enumerate(e.schedule(j),1):
        tag = f"{model}-{key}-{arm}"
        first = original(j,model,key,arm)
        cost = 0

        def repair():
            nonlocal cost
            name = f"retry-{j}-{tag}.json"
            if previous and previous[tag]["method"] == "model":
                data = e.base.check_proposal(e.get(name))
                require(previous[tag]["first"]["query"] == first and
                        previous[tag]["retry"]["query"] == data["query"])
            else:
                data = e.base.check_proposal(e.generate(model,e.TASKS[key],arm,dict(query=first)))
                e.save(name,data)
            cost = data["tokens"]
            return data

        result = path(arm,first,idx.search,repair)
        paths[tag] = result | dict(cost=cost)
        if n % 24 == 0:
            print(site,j,"captured",n,flush=True)
    require(len(idx.cache) <= 193)
    idx.confirm()
    native.check(site)
    e.pins()
    require(frozen == seal())
    block = dict(site=site,run=j,paths=paths,distinct=len(idx.cache))
    e.save(f"block-{i}.json",block)
    e.save(f"close-{i}.json",e.prior.digest(block))
    closed(i)
    print("sealed",site,j,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index",type=int,choices=range(4))
    capture(parser.parse_args().index)

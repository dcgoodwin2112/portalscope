"""Check the captured transitions, then grade blind continuations on verified local data."""
from pathlib import Path
from tools import cms_enforced_capture as cap, cms_subject as old

e, b, require = cap.e, cap.b, cap.require


def inputs():
    frozen = cap.seal()
    cap.check_seal(frozen)
    if (e.ROOT/"amendment.json").exists():
        require(e.prior.digest(frozen) == "e703524528cc4a1d437e8be3d28e6dff89546d3338eb9abcd0311e24c7e3348a")
    return dict(capture=frozen,blocks=[e.prior.digest(cap.closed(i)) for i in range(4)],
                reader=[b.snap.digest(Path(x).read_bytes())
                        for x in (__file__,old.__file__,old.replay.__file__)])


def checked(arm, path, entries):
    for ids in (path["ids"],path["final"]):
        require(type(ids) is list and len(ids) == len(set(ids)) <= 8 and set(ids) <= entries.keys())
    seen = {}
    def fetch(term):
        ids = path["ids"] if term == path["first"]["query"] else path["final"]
        require(term not in seen)
        seen[term] = ids
        return ids
    expected = cap.path(arm,path["first"]["query"],fetch,lambda:path["retry"])
    require(expected | dict(cost=path["cost"]) == path)
    require((path["method"] == "model") == (path["cost"] > 0))


def jobs(entries):
    origins = {}
    pairs = {}
    for i,(site,j) in enumerate(b.BLOCKS):
        paths = cap.closed(i)["paths"]
        index = {e.TASKS["absent"].probe: cap.probe(site)}
        for model,k,arm in e.schedule(j):
            tag = f"{model}-{k}-{arm}"
            path = paths[tag]
            checked(arm,path,entries)
            for attempt, ids in ((path["first"],path["ids"]),(path["retry"],path["final"])):
                if attempt and attempt["query"]:
                    require(index.setdefault(attempt["query"], ids) == ids)
            # The same approved retry must be used if both sites request one.
            if path["method"] == "model":
                require(pairs.setdefault((j,tag),path["retry"]) == path["retry"])
            label = f"{i}-{tag}"
            signature = (j,model,k,old.terminal(path),tuple(path["final"]))
            yield label, origins.setdefault(signature,label), site, j, model, k, arm, path


def score(model, key, row, entries, files, cited):
    task = e.TASKS[key]
    view = old.View(entries,files,row)
    result = b.evaluate(view,model,task,cited,row["first"],lambda:row["retry"],[])
    require(result["first"] == row["ids"] and result["final"] == row["final"])
    return {k:result[k] for k in ("choice","selected","right","wrong","contract",
                                   "factual","cited","supported","tokens","calls")}


def main():
    frozen = inputs()
    entries, files, keys = e.pins()
    schedule = list(jobs(entries))
    require(len(schedule) == 384)
    e.save("scoring.json",frozen)
    scores = {}
    for label, origin, _, _, model, key, _, row in schedule:
        if label != origin:
            continue
        result = score(model,key,row,entries,files,keys[key])
        e.save(f"answer-{label}.json",result)
        scores[label] = result
        if len(scores) % 16 == 0:
            print("graded",len(scores),"of",len({v[1] for v in schedule}),flush=True)
    e.pins()
    require(frozen == inputs())
    e.save("closed.json",dict(inputs=frozen,scores=e.prior.digest(scores)))
    print("closed",len(scores),"distinct continuations",flush=True)


if __name__ == "__main__":
    main()

"""Separate paired control replay on the sealed 0.11g native lists and verified files."""
from tools import run_cms_baseline as run

b = run.b
require = b.require


def receipts():
    require(run.get("seal.json") == run.seal())
    require(not list(run.ROOT.glob("aborted-*.json")))
    blocks = [run.summary(i) for i in range(4)]
    for i, digest in enumerate(blocks):
        require(run.get(f"done-{i}.json") == digest)
    return blocks


class Replay:
    def __init__(self, entries, files, keyword, ids):
        require(bool(ids) and len(ids) <= 8 and len(set(ids)) == len(ids))
        require(all(i in entries for i in ids))
        self.entries, self.files = entries, files
        self.keyword, self.ids = keyword, ids

    def search(self, q):
        require(q == self.keyword)
        return self.ids

    def read(self, key, state):
        require(key in self.ids)
        if key not in self.files:
            require(self.entries[key]["file"] is None)
            return dict(file=False, rows=[])
        table = self.files[key]
        return dict(file=True, fields=table[1], rows=b.rows_for(table, state))


def jobs():
    seen = {}
    for i, (site, j) in enumerate(b.BLOCKS):
        controls = run.get(f"controls-{i}.json")
        for model, key in b.order(j):
            t = b.TASKS[key]
            if not t.key:
                continue
            ids = controls[t.probe]
            signature = (j, model, key, tuple(ids))
            label = f"{i}-{model}-{key}"
            origin = seen.setdefault(signature, label)
            yield label, origin, model, key, ids


def fingerprint():
    return dict(blocks=receipts(), replay=b.snap.digest(run.Path(__file__).read_bytes()))


def summary():
    data = []
    for label, origin, model, key, ids in jobs():
        score = run.get(f"control-{origin}.json")
        require(score["first"] == score["final"] == ids and not score["repaired"])
        data.append((label, origin, score))
    require(len(data) == 88)
    return dict(inputs=fingerprint(), outcomes=b.snap.digest(b.snap.encode(data)))


def main():
    entries, files, keys = run.pins()
    frozen = fingerprint()
    run.save("control-plan.json", frozen)
    schedule = list(jobs())
    require(len(schedule) == 88)
    for _, _, _, key, ids in schedule:
        task = b.TASKS[key]
        view = Replay(entries, files, task.probe, ids)
        for candidate in ids:
            view.read(candidate, task.state)
    count = 0
    for label, origin, model, key, ids in schedule:
        if label != origin:
            continue
        task = b.TASKS[key]
        portal = Replay(entries, files, task.probe, ids)
        row = b.evaluate(portal, model, task, keys[key], dict(query=task.probe), None, ids)
        run.save(f"control-{label}.json", row)
        count += 1
        if count % 11 == 0:
            print(count, "distinct continuations", flush=True)
    run.pins()
    require(fingerprint() == frozen)
    run.save("control-done.json", summary())
    print("control replay closed", count)


if __name__ == "__main__":
    require(not list(run.ROOT.glob("control-*.json")))
    try:
        main()
    except BaseException:
        run.save("control-aborted.json", dict(completed=len(list(run.ROOT.glob("control-[0-3]-*.json")))))
        raise

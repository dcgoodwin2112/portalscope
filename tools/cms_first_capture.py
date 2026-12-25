"""Recheck the sealed searches on the indexed local copy. No portal edits."""
import argparse
import json
from pathlib import Path

from tools import cms_confirm_score as previous

cap, t, b = previous.cap, previous.t, previous.b
require, digest = b.require, previous.digest
ROOT = b.lab.ROOT / "first-search"
terminal = previous.s.previous.old.terminal


def save(name, value):
    with (ROOT / (name + ".json")).open("xb") as stream:
        stream.write(b.snap.encode(value))


def get(name):
    data = b.snap.read_file(ROOT, name + ".json", 1_500_000)
    return json.loads(data, object_pairs_hook=b.snap.unique)


def pins(entries):
    return dict(source=previous.inputs(entries), code=b.snap.digest(Path(__file__).read_bytes()))


def terms(site, j, entries):
    block = cap.block(site, "edited", j, entries)
    expected = {}
    for path in block["paths"].values():
        for term, ids in ((path["first"]["query"], path["ids"]), (terminal(path), path["final"])):
            if term:
                require(expected.setdefault(term, ids) == ids)
            else:
                require(not ids)
    require(len(expected) == block["distinct"] <= 128)
    return expected


def check(index, expected):
    observed = {q: index.search(q) for q in expected}
    index.confirm()
    require(observed == expected)
    return dict(queries=len(observed), ranks=digest(observed))


def seal(entries):
    plan = pins(entries)
    require(plan == get("plan"))
    records = {}
    for site, j in b.BLOCKS:
        expected = terms(site, j, entries)
        key = f"{site}-{j}"
        records[key] = get(key)
        require(records[key] == dict(queries=len(expected), ranks=digest(expected)))
    return digest([plan, records])


def capture():
    entries, files, _ = t.verified(True)
    cards = previous.s.policy.descriptions(entries, files)
    plan = pins(entries)
    require(ROOT.resolve() == ROOT)
    ROOT.mkdir(mode=0o700)
    save("plan", plan)
    with cap.replica():
        c = cap.c
        c.parked()
        require(not c.docker("ps", "-q", "--filter", "label=com.docker.compose.project="+c.NAME).strip())
        for site in b.BASE:
            try:
                c.start(site)
                cap.n.verify(site, True)
                for j in (1, 2):
                    expected = terms(site, j, entries)
                    index = previous.s.cap.native.Index(site, cards, files)
                    save(f"{site}-{j}", check(index, expected))
                cap.n.verify(site, True)
                print(site, "matched", flush=True)
            finally:
                c.stop()
    t.verified(True)
    save("captured", seal(entries))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("capture", "stop", "verify"))
    step = parser.parse_args().step
    if step == "stop":
        with cap.replica():
            cap.c.stop()
    elif step == "capture":
        capture()
    else:
        require(get("captured") == seal(t.verified()[0]))
        print("Verified both local captures")

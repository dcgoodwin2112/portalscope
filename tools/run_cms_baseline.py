"""Run the fixed paired CMS baseline locally. No site edits or model management."""
import argparse
from pathlib import Path
import json

from tools import cms_baseline as b

ROOT = b.lab.ROOT / "baseline"
ANCHOR = ROOT.parent.parent / "query-correction" / "anchors.json"
require = b.require


def pins():
    require(b.runtime.installation() == json.loads(ANCHOR.read_text()))
    doc, files = b.snap.read(b.lab.ROOT / "source", b.lab.APPROVED)
    entries = {v["id"]:v for v in doc["entries"]}
    keys = {k:b.evidence(t, files, entries) for k,t in b.TASKS.items()}
    return entries, files, keys


def save(name, data):
    with (ROOT / name).open("x") as f:
        json.dump(data, f, sort_keys=True)


def plan():
    import inspect
    generator = Path(b.__file__).read_bytes().partition(b"# Portal adapter")[0]
    code = Path(__file__).read_bytes().partition(b"# Portal blocks")[0]
    return b.snap.digest(generator + code + inspect.getsource(b.st.checked).encode()
                         + b.snap.encode(b.st.SEARCH) + Path(b.api.__file__).read_bytes())


def start():
    ROOT.mkdir(mode=0o700, exist_ok=True)
    pins()
    save("freeze.json", dict(plan=plan(), source=b.lab.APPROVED,
                            runtime=b.snap.digest(ANCHOR.read_bytes())))
    for run in (1, 2):
        for model, key in b.order(run):
            # Repair only after native search eligibility is known in a site block.
            data = b.proposal(model, b.TASKS[key])
            save(f"{run}-{model}-{key}.json", data)
        print("paired searches generated for pass", run, flush=True)
    pins()
    print("paired search plan complete", flush=True)
# Portal blocks
def get(name):
    data = b.snap.read_file(ROOT, name, 65_536)
    return json.loads(data, object_pairs_hook=b.snap.unique)


def check_proposal(data):
    q = data["query"]
    require(q is None or b.st.checked({"query":q}) == q)
    require(type(data["tokens"]) is int and data["tokens"] > 0)
    return data


def generator_pin():
    # The original plan's delimiter also occurred in a string literal.
    # Independently bind both entire generator sections to commit f1d99f3.
    for path, marker, digest in (
        (b.__file__, b"\n# Portal adapter\n", "2d0503d5e70eb19ecd8a44e7405d543d710d30b715bebb43390cef92731859c5"),
        (__file__, b"\n# Portal blocks\n", "2005aa8a9980b51aa39123281e4bfcf50736bf64188124b8a6fd881067305d9d")):
        data, sep, _ = Path(path).read_bytes().partition(marker)
        require(sep and b.snap.digest(data+b"\n") == digest)


def frozen():
    generator_pin()
    require(get("freeze.json") == dict(plan=plan(), source=b.lab.APPROVED,
                                      runtime=b.snap.digest(ANCHOR.read_bytes())))
    return b.snap.digest(b.snap.encode([
        check_proposal(get(f"{j}-{m}-{k}.json")) for j in (1, 2) for m,k in b.order(j)]))


def seal():
    return dict(queries=frozen(), runner=b.snap.digest(Path(__file__).read_bytes()),
                protocol=b.snap.digest(Path(b.__file__).read_bytes()))


def block(i):
    require(i in range(4))
    require(not list(ROOT.glob("aborted-*.json")))
    site, run = b.BLOCKS[i]
    if i == 0:
        save("seal.json", seal())
    require(get("seal.json") == seal())
    if i:
        require(get(f"done-{i-1}.json") == summary(i-1))
    entries, files, keys = pins()
    before = b.check.verify(site, b.lab.ROOT/"source", b.lab.APPROVED)
    require(before == json.loads((b.lab.ROOT/(site+"-verified.json")).read_text()))
    portal = b.Portal(site, entries, files)
    fixed = {q:portal.search(q) for q in sorted({t.probe for t in b.TASKS.values()})}
    require(not fixed[b.TASKS["absent"].probe])
    save(f"controls-{i}.json", fixed)
    for n,(model,key) in enumerate(b.order(run),1):
        task = b.TASKS[key]
        name = f"{run}-{model}-{key}.json"
        first = check_proposal(get(name))

        def repair():
            retry = "retry-"+name
            if not (ROOT/retry).exists():
                save(retry, b.proposal(model, task, first))
            else:
                require(i in (1,3) and get(f"result-{i-1}-{model}-{key}.json")["repaired"])
            return check_proposal(get(retry))

        record = b.evaluate(portal, model, task, keys[key], first, repair, fixed[task.probe])
        save(f"result-{i}-{model}-{key}.json", record)
        if n % 6 == 0:
            print(site, run, n, flush=True)
    require(before == b.check.verify(site, b.lab.ROOT/"source", b.lab.APPROVED))
    pins()
    require(get("seal.json") == seal())
    save(f"done-{i}.json", summary(i))
    print("verified", site, run, flush=True)


def summary(i):
    site, run = b.BLOCKS[i]
    results = [get(f"controls-{i}.json")]
    for model, key in b.order(run):
        row = get(f"result-{i}-{model}-{key}.json")
        results.append(row)
        if row["repaired"]:
            results.append(check_proposal(get(f"retry-{run}-{model}-{key}.json")))
    return dict(site=site, run=run, digest=b.snap.digest(b.snap.encode(results)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["start","0","1","2","3","verify"])
    stage = parser.parse_args().stage
    if stage == "start":
        start()
    elif stage == "verify":
        require(get("seal.json") == seal())
        for i in range(4):
            require(get(f"done-{i}.json") == summary(i))
        print("Four complete blocks verified")
    else:
        try:
            block(int(stage))
        except BaseException:
            name = f"aborted-{stage}.json"
            if not (ROOT/name).exists():
                save(name, dict(stage=stage, completed=len(list(ROOT.glob(f"result-{stage}-*.json")))))
            raise

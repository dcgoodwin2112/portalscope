"""Paired CMS search proposals. Reuse the unmodified 0.11g local model client."""
import json
from pathlib import Path

from tools import run_cms_baseline as base

b = base.b
require = b.require
ROOT = b.lab.ROOT / "search"
ARMS = ("plain", "short", "subject")
SHORT = " Use just one to three words."
TOPIC = (" Search first for the broad dataset subject. Leave the location, period, "
         "specific measure, comparison and units for filtering after you open the table.")


def schedule(j):
    require(j in (1, 2))
    rows = []
    for i, (m, key) in enumerate(b.order(1)):
        offset = i % len(ARMS)
        for arm in ARMS[offset:] + ARMS[:offset]:
            rows.append((m, key, arm))
    return rows if j == 1 else rows[::-1]


def proposal(model, task, arm, prior=None):
    require(arm in ARMS)
    if arm == "plain":
        return b.proposal(model, task, prior)
    instruction = "Call search with a short plain keyword phrase to find the dataset in the local portal."
    instruction += SHORT + (TOPIC if arm == "subject" else "")
    extra = {}
    if prior is not None:
        instruction += " The previous attempt was invalid or empty. Try a different, simpler phrase."
        if prior["query"]:
            extra["previous"] = prior["query"]
    args, tokens = b.ask(model, task, instruction, b.st.SEARCH, **extra)
    q = b.st.checked(args)
    if prior and q and q.lower() == (prior["query"] or "").lower():
        q = None
    return dict(query=q, tokens=tokens)


def digest(value):
    return b.snap.digest(b.snap.encode(value))


def save(name, value):
    with (ROOT/name).open("xb") as f:
        f.write(b.snap.encode(value))


def get(name):
    return json.loads(b.snap.read_file(ROOT, name, 1_500_000), object_pairs_hook=b.snap.unique)


def identity():
    return dict(generator=b.snap.digest(Path(__file__).read_bytes()), snapshot=b.lab.APPROVED, runtime=b.snap.digest(base.ANCHOR.read_bytes()),
                code=[b.snap.digest(Path(mod.__file__).read_bytes()) for mod in
                      (b, base, b.api, b.st, b.native, b.check)])


def start():
    base.pins()
    ROOT.mkdir(mode=0o700)
    save("plan.json", identity())
    for j in (1, 2):
        for i, (model, key, arm) in enumerate(schedule(j), 1):
            data = proposal(model, b.TASKS[key], arm)
            save(f"q-{j}-{model}-{key}-{arm}.json", base.check_proposal(data))
            if i % 12 == 0:
                print("pass", j, "queries", i, flush=True)
    base.pins()
    save("initial.json", initial())


def initial():
    require(identity() == get("plan.json"))
    return digest([base.check_proposal(get(f"q-{j}-{m}-{k}-{a}.json"))
                   for j in (1, 2) for m,k,a in schedule(j)])


if __name__ == "__main__":
    start()

"""Flat-first scoring for a fresh transfer catalogue, without a nested reader run."""
import argparse
import json
from pathlib import Path

from tools import transfer_flat as flat

s, lab, q, require = flat.study, flat.lab, flat.q, flat.require
ROOT = lab.ROOT/"direct"


def plan():
    require(ROOT.resolve() == ROOT)
    if (lab.ROOT/"started.json").exists():
        require((ROOT/"trials"/"plan.json").is_file()
                and q.get(lab.ROOT, "started") == q.get(ROOT/"trials", "plan"))
    return dict(protocol=lab.pin(), ranks=q.get(lab.RANKS, "closed"),
                code=[s.b.snap.digest(Path(m).read_bytes()) for m in (__file__,flat.__file__)],
                reader=q.digest([flat.PROMPT, flat.TOOL]))


def collect(live=False):
    frozen = plan()
    if live:
        lab.verify()
        ROOT.mkdir(mode=0o700)
        q.save(ROOT, "protocol", frozen)
    require(q.get(ROOT, "protocol") == frozen)
    with lab.lab.settings(s, ROOT=ROOT/"trials"), lab.lab.settings(
            s.reader, TOOL=flat.TOOL, PROMPT=flat.PROMPT, normalize=flat.normalize):
        rows, calls, tokens = s.collect(live)
    require(plan() == frozen)
    receipt = q.digest([frozen, q.get(ROOT/"trials", "closed"), rows])
    if live:
        q.save(ROOT, "closed", receipt)
    require(q.get(ROOT, "closed") == receipt)
    return rows, calls, tokens


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("score","verify","report"))
    parser.add_argument("--paths", action="store_true", help="Include private per-trial paths")
    args = parser.parse_args()
    rows, calls, tokens = collect(args.step == "score")
    data = s.report(rows, calls, tokens)
    if args.step == "report":
        if args.paths:
            data["paths"] = rows
        print(json.dumps(data, indent=2))
    else:
        print(len(rows), "starts", len(calls), "scoring calls", tokens, "query tokens")

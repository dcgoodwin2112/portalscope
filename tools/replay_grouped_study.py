"""Replay the original private format/1 corpus without trusting legacy JSON grades.

Run with PYTHONPATH=src python -m tools.replay_grouped_study. The fixed digest binds the order,
source recordings and boundary measurements. A different study needs its own
review. No prompt, answer, portal field or free-text identifier is exported.
"""

import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from opendata_agent_check import compare, observatory, tracepage
from opendata_agent_check.observatory import replay
from opendata_agent_check.tasks import grouped, quality, shown
from tools import grant_evidence as evidence, grant_paths as paths
from opendata_agent_check.tasks.fetchtool import FetchTools

DESIGN = "438a93a580836e0ba7ed4639d546cdf01240580f26135ccd6d68bb010d60da31"
CORPUS = "9a035f2073bc5f53c89ad584c2235ab6b93f2ce104365a05c9b06382aeae9182"


def require(ok):
    if not ok:
        raise ValueError("unmatched study evidence")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def check_prompt(design, arm, platform, state, origin):
    system, suffix, protocol = design[arm]
    require(protocol == (shown.KEYED if arm == "json" else shown.LINE) and system == shown.system(protocol))
    question = grouped.grant_text(platform, True)
    if arm == "json":
        question = grouped.grant_json(question)
    require(question.endswith(suffix))
    guide = design["baseline"]["portals"][platform]["guide"]
    user = dict(role="user", text=question + "\n\n" + shown.GUIDE + "\n" + guide)
    tools = FetchTools.definitions(SimpleNamespace(_fetcher=SimpleNamespace(origin=origin)))
    tools += design["baseline"]["tools"]
    require(state["input"] == digest([system, user]) and state["prompt"] == digest([system, user, tools]))
    return protocol


def block(design, arm, platform, model, number, trace, states):
    doc = trace["results"]
    tasks = doc["tasks"]
    view = observatory.tasks(doc)
    require(view["platform"] == platform and view["origin"] == paths.inventory.ORIGINS[platform])
    require(tasks["model"]["local"] and tasks["model"]["name"] == design["models"][model])
    require(len(states) == len(trace["trials"]) == len(view["rows"]) == 2 and not trace["cut"])
    require(trace["requests"] is not None and tasks["limits"]["attempts"] == 2)
    replay.attach(view, trace)
    target = paths.targets(platform, tasks["questions"])[0]
    require(target[:2] == ("grouped_counts", True))
    for i, (state, trial, row) in enumerate(zip(states, trace["trials"], view["rows"], strict=True), 1):
        require(state["attempt"] == row["attempt"] == i and row["condition"] == "fetch-guided")
        protocol = check_prompt(design, arm, platform, state, view["origin"])
        item = paths.measure(platform, view["origin"], "tools", row, trial, trace["requests"], target)
        last = trial["steps"][-1]
        require(item["path"] == "complete" and last["kind"] == "reply" and last["stop"] == "end"
                and not last.get("cut") and not last["calls"] and not row["estimated"])
        item["quality"] = quality.grouped_check(last["text"], paths.GROUPS, protocol)
        decision = evidence.decide(item, last["turn"])
        if decision["accepted"]:
            require(any(e["target"] and e["turn"] + 1 == decision["received_turn"] == e["reply"]
                        and e["seq"] in next(s["requests"] for s in trial["steps"]
                                             if s.get("call") == decision["call"]) for e in state["events"]))
        yield dict(portal=platform, model=model, arm=arm, round=number, attempt=i, grade=item["grade"],
                   quality=item["quality"], decision=decision, calls=item["calls"],
                   tokens_in=item["tokens_in"], tokens_out=item["tokens_out"])


def analyze(root):
    data = compare.read_file(root / "design.json", 128 * 1024)
    require(hashlib.sha256(data).hexdigest() == DESIGN)
    design = json.loads(data)
    corpus = hashlib.sha256()
    rows = []
    for arm in ("json", "line"):
        for model in ("gemma", "gpt"):
            for platform in ("ckan", "dkan"):
                for n in range(1, 5):
                    name = f"{arm}/{model}-{platform}-both{n}"
                    directory = root / name
                    trace = tracepage.read(directory)
                    boundary = compare.read_file(directory / "boundary.json", 65536)
                    for token in (name, trace["trace_sha256"], hashlib.sha256(boundary).hexdigest()):
                        corpus.update(token.encode())
                    rows.extend(block(design, arm, platform, model, n, trace, json.loads(boundary)))
    require(corpus.hexdigest() == CORPUS and len(rows) == 64)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    try:
        result = analyze(parser.parse_args().study)
    except (ValueError, OSError, RecursionError, TypeError, KeyError, IndexError, compare.CompareError, tracepage.TraceError):
        parser.error("expected the complete, unchanged format/1 study")
    print(json.dumps(result, indent=2))

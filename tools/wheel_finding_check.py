"""Exercise the installed one-page finding on two disposable, synthetic portals.

Run with a virtual environment's bin directory. The fixed scripted probe only
looks at ten rows. These controls test the workflow, never model performance.
"""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
from unittest.mock import patch

from wheel_publisher_check import LIMITS, PRIVATE, Portal, client, files, fixtures, repeat


def exercise(binary, folder, platform, move):
    portal = Portal(tls=False)
    url = f"http://127.0.0.1:{portal.port}"
    store = folder/"store"
    call = client(binary, folder, store, portal)
    try:
        # Start with one 12-row table, either station readings or budget lines.
        dataset = fixtures.DATASETS[0 if platform == "dkan" else 1]
        resource = dataset["resources"][0]
        table = fixtures._table(resource["table"]["fields"], 12)
        supplied = dict(dataset, resources=[dict(resource, table=table)])
        portal.routes = getattr(fixtures, platform + "_routes")(url, datasets=[supplied])
        questions = call("questions", url, "--local", url, "--interval", "0")
        lookup, = [q for q in questions["run"]["view"]["questions"] if q["template"] == "keyed-value"]
        fields = lookup["fields"]
        assert fields["table_id"] == resource["id"]

        # Order the response *after* CKAN assigns _id. Nothing is re-keyed.
        original = fixtures._quirk
        pages = []
        front = False

        def target(row):
            return row[fields["key_column"]] == fields["key_value"]

        def order(item, rows, offset, limit):
            if item["id"] != resource["id"] or len(rows) != 12 or fields["key_column"] not in rows[0]:
                return original(item, rows, offset, limit)
            ordered = sorted(rows, key=target, reverse=front)
            page, total = original(item, ordered, offset, limit)
            if offset == 0 and limit == 10:
                pages.append((ordered, page, total))
            return page, total

        with patch.object(fixtures, "_quirk", order):
            trial = ("trials", questions["id"], "--local", url, "--interval", "0",
                     "--select", lookup["id"], "--model", "scripted", "--attempts", "1", "--condition", "fetch")
            preview = call(*trial, "--dry-run")
            assert not preview["recipients"]
            baseline = call(*trial, "--approve", preview["approval"])["id"]
            named = call("save-evaluation", baseline, PRIVATE)["id"]
            plan = call("plan-comparison", named, "--change", "row-order" if move else "unchanged",
                        "--before", "1", "--restored", "1", *LIMITS)
            if not move:
                assert len({s["instruction"] for s in plan["slots"]}) == 1
            assert plan["prior"] == 0
            control = repeat(call, named, url, "--slot", "1")
            front = move
            edit = repeat(call, named, url, "--slot", "2")
            pending = call("planned-decision", named)
            assert not pending["comparison"]["complete"]
            assert pending["gate"]["decision"] == "within-limits"
            partial = call("planned-decision", named, "--finding", "json")
            assert partial["verdict"] == "inconclusive" and partial["runs"][-1]["state"] == "pending"
            front = False
            restored = repeat(call, named, url, "--slot", "3")
        assert len(pages) == 4 and pages[0] == pages[1] == pages[3]
        assert pages[2][0] == ([pages[0][0][-1]] + pages[0][0][:-1] if move else pages[0][0])
        for (_, page, total), present in zip(pages, [False, False, move, False], strict=True):
            assert total == 12 and len(page) == 10 and sum(map(target, page)) == int(present)
    finally:
        portal.close()

    # -1 makes even a loopback connect in the installed client fail the audit.
    call = client(binary, folder, store, SimpleNamespace(port=-1))
    before = files(store)
    ids = [baseline, control, edit, restored]
    for key, answered in zip(ids, [False, False, move, False], strict=True):
        run = call("show", key)["run"]
        trial, = run["view"]["tasks"]["trials"]
        assert trial["question"] == lookup["id"] and trial["outcome"] == ("correct" if answered else "no-answer")
        path, = run["view"]["journeys"]
        step, = path["calls"]
        seq, = step["requests"]
        request, = [r for r in run["requests"] if r["seq"] == seq]
        assert step["state"] == "returned" and request["sent"] and request["status"] == 200
        coverage = step["coverage"]
        assert coverage["state"] == "measured" and coverage["total"] == 12
        assert coverage["rows"] == coverage["rows_kept"] == 10
        assert path["condition"] == trial["condition"] == "fetch" and path["attempt"] == trial["attempt"] == 1
    decision = call("planned-decision", named)
    assert decision["comparison"]["complete"] and decision["gate"]["decision"] == "within-limits"
    method, = decision["methods"]
    assert method["common"] == method["planned"] == 1
    assert [r["correct"] for r in method["runs"]] == [0, 0, int(move), 0]
    report = ("planned-decision", named, "--finding")
    finding = call(*report, "json")
    assert finding["format"] == "portalscope/finding/1" and finding["gate"] == "within-limits"
    assert finding["verdict"] == ("more-correct" if move else "unchanged")
    assert len(finding["runs"]) == 4
    assert all(r["state"] == "finished" and r["portalRequests"] > 0 for r in finding["runs"])
    assert [r["withPage"] for r in finding["runs"]] == [0, 0, int(move), 0]
    assert all("tokens" not in r and "modelWrites" not in r for r in finding["runs"])
    measured, = finding["methods"]
    assert measured["matched"] == measured["planned"] == 1
    assert measured["before"] == measured["lost"] == 0
    assert measured["after"] == measured["gained"] == int(move)
    for fmt in ("json", "html"):
        name = "finding." + fmt
        call(*report, fmt, "--out", name)
        output = (folder/name).read_text()
        assert (folder/name).stat().st_mode & 0o077 == 0
        if fmt == "json":
            assert json.loads(output) == finding
        else:
            assert "<html" in output and finding["headline"] in output
        for private in [PRIVATE, str(folder), url, named, *ids, lookup["id"], fields["key_value"],
                        fields["dataset"], fields["table"], fields["dataset_id"], resource["id"]]:
            assert private not in output
        call(*report, fmt, "--out", name, code=2)
    assert files(store) == before
    print(platform, "target first" if move else "unchanged", "incomplete then", finding["verdict"], "offline")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bin", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimization so acceptance assertions are active.")
    for platform in ("dkan", "ckan"):
        for move in (True, False):
            with tempfile.TemporaryDirectory() as folder:
                exercise(args.bin.absolute(), Path(folder), platform, move)


if __name__ == "__main__":
    main()

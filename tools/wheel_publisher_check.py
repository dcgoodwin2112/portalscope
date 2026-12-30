"""Check an installed publisher workflow against disposable loopback portals.

Run with a wheel's bin directory. Optionally give --previous-bin to seed
the baseline, first repeat and saved regression check from an older wheel.
Never use an operator's workspace. No models or external services.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

# Only the fixture server runs in the checkout. The CLI processes below use
# isolated mode and the wheel in the supplied virtual environment.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests import fixtures  # noqa: E402
from tests.support import Portal  # noqa: E402

LIMITS = ("--min-coverage", "100", "--max-losses", "0")
PRIVATE = "Private fixture evaluation"
CLIENT = """
import os, pathlib, runpy, sys
port = int(sys.argv.pop(1))
def local_only(event, args):
    if event == 'socket.connect' and args[1] != ('127.0.0.1', port):
        os._exit(91)
    if event == 'socket.getaddrinfo' and args[0] != '127.0.0.1':
        os._exit(92)
sys.addaudithook(local_only)
import opendata_agent_check
assert 'site-packages' in pathlib.Path(opendata_agent_check.__file__).parts
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name='__main__')
"""


def files(folder):
    return {p.relative_to(folder): hashlib.sha256(p.read_bytes()).digest()
            for p in folder.rglob("*") if p.is_file()}


def client(binary, folder, store, portal):
    command = [binary/"python", "-I", "-c", CLIENT, str(portal.port), binary/"portalscope",
               "workspace", "--workspace", store]

    def call(*args, code=0):
        result = subprocess.run([*command, *args], cwd=folder, capture_output=True, timeout=90, text=True)
        if result.returncode != code:
            raise AssertionError(f"{args[0]} returned {result.returncode}, expected {code}")
        data = json.loads(result.stdout.splitlines()[-1])
        assert data["operation"] == args[0] and data["ok"] == (code == 0)
        return data if code else data["data"]
    return call


def repeat(call, named, url, *options):
    time.sleep(1.05)  # The workspace records whole seconds.
    preview = call("evaluate", named, *options, "--local", url, "--dry-run")
    assert not preview["recipients"]
    row = call("evaluate", named, *options, "--local", url, "--request-id", preview["request_id"],
               "--approve", preview["approval"], "--compact")
    assert row["state"] == "finished" and row["run"]["evaluationRun"] == named
    return row["id"]


def check_link(call, scan, expected):
    rows = call("show", scan)["run"]["view"]["rows"]
    finding, = [r for r in rows if r["id"] == "access.api-link"]
    assert finding["status"] == expected
    return rows


def exercise(current, previous, folder, portal, platform):
    url = f"http://127.0.0.1:{portal.port}"
    portal.routes = getattr(fixtures, platform + "_routes")(url)
    # Publish a local document throughout. Only the homepage link changes.
    portal.routes["/description.json"] = (200, {"Content-Type": "application/json"}, b'{"openapi":"3.0.0"}')
    home = (200, {"Content-Type": "text/html"}, fixtures._page("Fixture portal", "<h1>Grants</h1>"))
    portal.routes["/"] = home
    store = folder/"store"
    call = client(current, folder, store, portal)
    assert "workspace decision" in call("guide")["content"]
    assert "workspace decision" in call("skill")["content"]
    starter = call("starter")
    assert starter["before"]["status"] == "fail" and starter["after"]["status"] == "pass"
    assert starter["before"]["count"] == starter["after"]["count"] == 3
    output = ("--format", "html", "--out", "starter.html")
    call("starter", *output)
    call("starter", *output, code=2)
    assert (folder/"starter.html").read_bytes() == call("starter", "--format", "html")["content"].encode()
    assert not store.exists() and not portal.hits

    seed = folder/"prior" if previous else store
    start = client(previous or current, folder, seed, portal)
    start("example", "--out", "study.json")
    path = folder/"study.json"
    plan = json.loads(path.read_text())
    for step in plan["steps"]:
        step["interval"] = 0  # This disposable fixture only.
    path.write_text(json.dumps(plan))
    binding = ("study.json", "--target", url, "--local", url)
    preview = start("plan", *binding)
    assert not preview["recipients"] and not portal.hits
    study = start("run", *binding, "--approve", preview["approval"], "--request-id", secrets.token_hex(16))
    assert study["state"] == "finished" and portal.hits
    first, questions, baseline = [s["id"] for s in study["steps"]]
    check_link(start, first, "fail")
    named = start("save-evaluation", baseline, PRIVATE)["id"]
    control = repeat(start, named, url)
    original = start("regression", control, *LIMITS, "--save")
    saved = original["report_id"]
    old_html = start("saved-report", saved, "--format", "html")["content"]
    assert PRIVATE not in old_html and url not in old_html
    if previous:
        outstanding = start("evaluate", named, "--local", url, "--dry-run")
        untouched = files(seed)
        shutil.copytree(seed, store)
    before = files(store)
    assert call("starter") == starter and files(store) == before
    assert call("saved-report", saved, "--format", "html")["content"] == old_html
    assert call("evaluations")["evaluations"][0]["runs"] == [control]
    assert call("variation", control)["title"] == "Repeat difference"

    if previous:
        # The new version must read intact old pairs, but a cross-version
        # launch could never satisfy the regression protocol.
        old_named = named
        hits = len(portal.hits)
        old_gate = call("regression", control, *LIMITS)
        assert dict(old_gate, report_id=saved) == original
        entry, = call("evaluations", "--compact")["evaluations"]
        assert entry["needsNewBaseline"] and entry["source"] == questions
        before = call("list", "--compact")["runs"]
        for args in (("evaluate", named, "--local", url, "--dry-run"),
                     ("evaluate", named, "--local", url, "--request-id", outstanding["request_id"],
                      "--approve", outstanding["approval"]),
                     ("save-evaluation", control, "Stale")):
            error = call(*args, code=2)
            assert not error["started"] and "new baseline" in error["error"]
        assert call("list", "--compact")["runs"] == before and len(portal.hits) == hits
        cmd = ("rebaseline", named, "--purpose", "future", "--local", url)
        fresh = call(*cmd, "--dry-run")
        assert not fresh["recipients"] and len(portal.hits) == hits
        assert fresh["steps"][0]["selected"] == outstanding["steps"][0]["selected"]
        assert not fresh["steps"][0]["baseline"] and not fresh["steps"][0]["trace"]
        identity = ("--request-id", fresh["request_id"], "--approve", fresh["approval"])
        candidate = call(*cmd, *identity)
        assert "delta" not in candidate and "evaluationRun" not in candidate["run"]
        baseline = candidate["id"]
        assert candidate["run"]["baselineOrigin"] == dict(evaluation=old_named, purpose="future")
        hits = len(portal.hits)
        assert call(*cmd, *identity, "--compact")["id"] == baseline and len(portal.hits) == hits
        assert all(files(store).get(k) == v for k, v in untouched.items())
        assert old_named not in call("report", baseline, "--format", "html")["content"]
        named = call("save-evaluation", baseline, PRIVATE + " current")["id"]
        control = repeat(call, named, url)
        rejected = call("decision", control, "--change", "api-link", "--control", entry["runs"][0],
                        *LIMITS, "--save", code=2)
        assert "same evaluation" in rejected["error"]

    plan = call("plan-comparison", named, "--change", "api-link", "--before", "0",
                "--restored", "1", *LIMITS)
    assert plan["prior"] == 1 and not plan["complete"]
    # Reuse the actual selection, server and data at every step.
    def check_and_repeat(state):
        scan = call("scan", url, "--local", url, "--baseline", first, "--reuse", "--interval", "0")
        rows = check_link(call, scan["id"], state)
        if platform == "ckan":
            description, = [r for r in rows if r["id"] == "api.description"]
            assert description["status"] == "fail" and description["requests"] == []
            assert "did not verify" in description["summary"]
            assert "did not request" in description["items"][0]["detail"]
        report = call("report", scan["id"], "--baseline", first, "--format", "html")["content"]
        assert ("CKAN API description check" in report) == (platform == "ckan")
        assert ("does not verify its destination" in report) == (state == "pass")
        advice = call("show", scan["id"], "--compact")["run"]["publisher"]["checks"]
        assert [x for x in advice if x["check"]=="access.api-link"] == (
            [dict(check="access.api-link",status="fail",scope="check",failed=0,tested=0)] if state=="fail" else [])
        return repeat(call, named, url, "--slot", "1" if state == "pass" else "2")

    link = b'<link rel="service-desc" href="/description.json">'
    portal.routes["/"] = (*home[:2], home[2].replace(b"</head>", link + b"</head>"))
    edited = check_and_repeat("pass")
    pending = call("planned-decision", named)
    assert pending["comparison"]["lines"][0] == "Comparison incomplete · 1 of 2 steps finished"
    assert "Review the unfinished steps" in pending["comparison"]["lines"][1]
    assert "No planned control range" in pending["evidence"]
    portal.routes["/"] = home
    restored = check_and_repeat("fail")
    hits = len(portal.hits)
    roles = ("--control", control, "--restored", restored)
    change = (edited, "--change", "api-link")
    gate = call("regression", edited, *LIMITS, "--gate")
    assert gate.pop("gate") and gate["decision"] == "within-limits"
    planned = call("planned-decision", named)
    assert planned["comparison"]["complete"] and planned["comparison"]["matches"]
    assert planned["comparison"]["lines"][0] == "All planned runs finished"
    assert pending["gate"] == gate
    assert planned["repeats"] == [edited, restored] and planned["gate"] == gate
    variation = call("variation", control, restored, "--save")
    comparison = call("intervention", *change, *roles, "--save")
    for extra, state in (((), "unassessed"), (roles[:2], "single")):
        partial = call("decision", *change, *extra, *LIMITS)
        assert partial["gate"] == gate
        assert [m["evidence"] for m in partial["methods"]] == [state, state]
    result = call("decision", *change, *roles, *LIMITS, "--save")
    assert result["gate"] == gate and not result["comparison"]["matches"]
    assert result["roles"] == comparison["roles"] == ["Baseline", "Control 1", "Edited", "Restored 1"]
    assert result["platform"] == platform.upper() and result["runner"] == "Scripted check"
    assert [m["method"] for m in result["methods"]] == ["Direct", "Guided"]
    for m, v, c in zip(result["methods"], variation["methods"], comparison["methods"], strict=True):
        assert m["evidence"] == "observed" and m["contrast"] == c["contrast"]
        assert (m["contrast"]["gap"], m["contrast"]["larger"]) == (0, False)
        assert m["common"] == v["common"] == m["planned"] == 2
        assert m["switched"] == v["switched"] == 0 and all(r["shared_correct"] == 2 for r in m["runs"])
    call("decision", *change, "--control", restored, *LIMITS, "--save", code=2)
    report = result["report_id"]
    entries = {r["id"]: r for r in call("list", "--kind", "report", "--compact")["reports"]}
    assert len(entries) == 4 and entries[report]["title"] == "Decision report"
    assert entries[report]["sources"] == [baseline, control, edited, restored]
    exports = {}
    for record in (variation, comparison, result):
        for fmt in ("html", "markdown"):
            key = record["report_id"], fmt
            text = call("saved-report", key[0], "--format", fmt)["content"]
            assert record["title"] in text
            if record is result:
                assert "Separate selection" in text and "Baseline vs edited only" in text
                assert "Regression check · Within limits" not in text
            for private in (PRIVATE, url, named, first, questions, baseline, control, edited, restored,
                            record["fingerprint"][:16], gate["fingerprint"][:16], str(folder)):
                assert private not in text
            exports[key] = text
    call("retire-evaluation", named, "--confirm", named)
    call("decision", *change, *roles, *LIMITS, "--save", code=2)
    for (key, fmt), text in exports.items():
        assert call("saved-report", key, "--format", fmt)["content"] == text
    assert len(portal.hits) == hits
    if previous:
        call("retire-evaluation", old_named, "--confirm", old_named)
        assert call("saved-report", saved, "--format", "html")["content"] == old_html
        assert files(seed) == untouched
    # The frozen 0.13 observer exercise predates the metadata action.
    if "metadata-plan" in call("capabilities")["operations"]:
        item = fixtures.DATASETS[0]
        handle = item["id" if platform == "dkan" else "name"]
        targeted = call("scan", url, "--local", url, "--dataset", handle, "--interval", "0")
        hits = len(portal.hits)
        observed = call("show", targeted["id"])["run"]["started"][:10]
        evidence = dict(dataset=handle, description=item["description"], measure="Ozone",
                        query="Hourly ozone", observed=observed, outcome="miss", depth=4, confirmed=True)
        (folder/"evidence.json").write_text(json.dumps(evidence))
        review = call("metadata-plan", targeted["id"], "evidence.json")
        assert review["status"] == "candidate" and len(review["worksheet"]["steps"]) == 4
        assert item["description"] not in json.dumps(review) and len(portal.hits) == hits
        if "vocabulary-test/1" in call("capabilities").get("metadataReviews",[]):
            evidence.update(query="Hourly trioxygen",depth=0,outcome="empty",
                            vocabulary=dict(query="Hourly ozone",alias="Trioxygen",equivalent=True,
                                            outcome="found",depth=4,observed=observed))
            (folder/"evidence.json").write_text(json.dumps(evidence))
            review = call("metadata-plan",targeted["id"],"evidence.json")
            assert review["finding"]=="possible_wording_gap" and len(portal.hits)==hits
            if call("capabilities").get("publisherDraft") == "publisher-draft/1":
                if call("capabilities").get("publisherDiagnosis") == "publisher-diagnosis/1":
                    command = ("metadata-plan", targeted["id"], "evidence.json")
                    check = call(*command, "--compact")["diagnosis"]
                    assert check["check"] == "controls" and not check["eligible"]
                    assert "reference" not in check and "html" not in check
                    call(*command, "--brief", "--out", "decision.html")
                    page = (folder/"decision.html").read_text()
                    assert page == review["diagnosis"]["html"] and "trioxygen" not in page.lower()
                    assert len(portal.hits) == hits
                draft = review["proposal"]
                assert draft["deployment"] == "publisher_only" and draft["freshness"] == "unverified"
                assert draft["target"]["field"] == ("notes" if platform == "ckan" else "description")
                assert draft["addition"] == review["worksheet"]["change"]
                evidence.update(outcome="miss", depth=1)
                (folder/"evidence.json").write_text(json.dumps(evidence))
                held = call("metadata-plan",targeted["id"],"evidence.json")
                assert held["advice"]["priority"] == "match_depth"
                assert "worksheet" not in held and "proposal" not in held and len(portal.hits) == hits
                print(platform,"publisher draft and shallow search verified offline")
            print(platform,"paired terminology verified offline")
        print(platform, "metadata worksheet verified offline")
        if call("capabilities").get("annualSummary") == "annual-count/1":
            # Synthetic operator assertions only. The scan supplies identity, never counts.
            action = ("summary-plan", targeted["id"])
            call(*action, "--dataset", handle, "--out", "months.json")
            path = folder/"months.json"
            draft = json.loads(path.read_text())
            draft.update(source="Monthly register", measure="Completed observations", unit="Events",
                         revision=observed, confirmedOn=observed,
                         confirmations=dict.fromkeys(draft["confirmations"], True))
            for n, month in enumerate(draft["rows"]):
                month.update(revision=observed, count=n)
            path.write_text(json.dumps(draft))
            call(*action, path, "--out", "annual-review.json")
            checked = json.loads((folder/"annual-review.json").read_text())
            assert checked["proposal"]["row"]["total"] == 66
            assert checked["decision"] == "gather_evidence"
            if call("capabilities").get("publisherDiagnosis") == "publisher-diagnosis/1":
                call(*action, path, "--brief", "--out", "counts.html")
                assert (folder/"counts.html").read_text() == checked["diagnosis"]["html"]
                assert not call(*action, path, "--compact")["diagnosis"]["eligible"]
            observations = dict(model="Demo", question="Check", method="Local", protocol="A", create="blank")
            path.write_text(json.dumps(dict(draft, observations=observations)))
            assert call(*action, path, "--out", "observations.json") == {"written":True}
            assert json.loads((folder/"observations.json").read_text())["diagnostic"]["missing"] == 9
            draft["rows"][0]["count"] = None
            path.write_text(json.dumps(draft))
            held = call(*action, path)
            assert held["missing"] == [1] and "proposal" not in held
            saved = call("report", targeted["id"], "--save", "--format", "html", "--out", "targeted.html")
            call("saved-report", saved["report_id"], "--format", "html", "--out", "reopened.html")
            assert (folder/"targeted.html").read_bytes() == (folder/"reopened.html").read_bytes()
            assert len(portal.hits) == hits
            print(platform, "annual candidate, missing month, saved copy and offline checks passed")
    print(platform, "upgrade copy" if previous else "fresh", "link fail/pass/fail, stable answers, reports retained")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bin", type=Path)
    parser.add_argument("--previous-bin", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimization so acceptance assertions are active.")
    for platform in ("dkan", "ckan"):
        with tempfile.TemporaryDirectory() as directory:
            portal = Portal(tls=False)
            try:
                exercise(args.bin.absolute(), args.previous_bin and args.previous_bin.absolute(),
                         Path(directory), portal, platform)
            finally:
                portal.close()
    print("Automated only. Independent publisher and offline fallback timings pending.")


if __name__ == "__main__":
    main()

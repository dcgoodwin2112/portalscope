"""Exercise an installed PortalScope from an empty directory with no model or browser."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time


def exercise(binary, platform, *, upgrade=None):
    fixture = Path(__file__).with_name("fixture_portal.py").resolve()
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
        command = [binary, "workspace", "--workspace", str(folder/"store")]

        def call(*args, command=command):
            result = subprocess.run([*command, *args], cwd=folder, env=env, capture_output=True,
                                    text=True, check=True, timeout=90)
            *progress, data = map(json.loads, result.stdout.splitlines())
            assert data["protocol"] == "portalscope/workspace/1" and data["ok"]
            assert all(x["event"] == "progress" for x in progress)
            return data["data"]

        assert "workspace capabilities" in call("guide")["content"]
        before = call("starter", "--stage", "before")
        starter = call("starter")
        assert starter["synthetic"] and starter["before"] == before["before"]
        assert starter["before"]["status"] == "fail" and starter["after"]["status"] == "pass"
        assert starter["before"]["count"] == starter["after"]["count"] == 3
        example = folder / "synthetic.html"
        assert call("starter", "--format", "html", "--out", str(example))["written"]
        assert "No AI model ran" in example.read_text(encoding="utf-8")
        assert not (folder / "store").exists()
        payments = call("payments", "--site", platform, "--ledger", "alder", "--model", "oss")
        assert payments["planned"] == 4 and len(payments["trials"]) == 16
        origin = {"dkan":"https://oac-dkan.ddev.site", "ckan":"https://localhost:8443"}[platform]
        pay = call("procurement", "--dry-run", "--site", platform, "--model", "gemma",
                   "--agent-model", "google/gemma-4-e2b", "--local", origin+"=127.0.0.1")
        assert pay["bounds"][0]["trials"] == 32
        fresh = call("procurement","--site",platform,"--model","gemma","--ledger","elm","--timing","late",
                     "--timing","continue","--agent-model","google/gemma-4-e2b","--local",origin+"=127.0.0.1","--dry-run")
        assert fresh["bounds"][0]["trials"] == 8
        assert fresh["bounds"][0]["protocol"] == "payment-discovery/9"
        for mode,ledger in (("descriptive","2024"),("beside","ash"),("optimized","elm"),("named","ash")):
            arm = call("procurement","--site",platform,"--model","gemma","--ledger",ledger,"--timing","combined",
                       "--catalogue",mode,"--agent-model","google/gemma-4-e2b",
                       "--local",origin+"=127.0.0.1","--dry-run")
            assert arm["bounds"][0]["trials"] == 1
        profile = call("procurement","--site",platform,"--model","gemma","--ledger","elm","--timing","combined",
                       "--catalogue","coverage","--agent-model","google/gemma-4-e2b",
                       "--local",origin+"=127.0.0.1","--dry-run")
        assert profile["bounds"][0]["trials"] == 1 and profile["approval"] != fresh["approval"]
        recovery = call("procurement","--site",platform,"--model","gemma","--ledger","elm","--timing","late",
                        "--timing","recover","--agent-model","google/gemma-4-e2b","--local",origin+"=127.0.0.1","--dry-run")
        assert recovery["bounds"] == fresh["bounds"] and recovery["approval"] != fresh["approval"]
        combined = call("procurement","--site",platform,"--model","gemma","--ledger","elm","--timing","continue",
                        "--timing","combined","--agent-model","google/gemma-4-e2b","--local",origin+"=127.0.0.1","--dry-run")
        assert combined["bounds"] == fresh["bounds"] and combined["approval"] not in (fresh["approval"],recovery["approval"])
        subprocess.run([str(Path(binary).with_name("python")), "-c",
                        "from opendata_agent_check.workspace.payment_reader import tables; assert len(tables()) == len(tables(True)) == 20 and 'elm' in tables(True)"],
                       cwd=folder, env=env, check=True)
        call("skill", "--out", "SKILL.md")
        assert "workspace guide" in (folder/"SKILL.md").read_text()
        call("example", "--out", "study.json")
        path = folder/"study.json"
        plan = json.loads(path.read_text())
        for step in plan["steps"]:
            step["interval"] = 0  # Only on these disposable loopback fixtures.
        path.write_text(json.dumps(plan))
        portal = subprocess.Popen([sys.executable, fixture, platform, "0"], stdout=subprocess.PIPE,
                                  cwd=directory, env=env, text=True)
        try:
            url = portal.stdout.readline().split(" at ")[1].split()[0].rstrip("/")
            binding = ["study.json", "--target", url, "--local", url]
            preview = call("plan", *binding)
            assert not preview["recipients"]
            launch = ["run", *binding, "--approve", preview["approval"], "--jsonl", "--request-id", secrets.token_hex(16)]
            result = call(*launch)
            assert result["state"] == "finished" and len(result["steps"]) == 3
            assert len(result["run"]["view"]["tasks"]["trials"]) == 4
            assert call(*launch)["steps"] == result["steps"]
            first = result["steps"][0]["id"]
            assert call("show", first)["run"]["view"]["platform"] == platform
            compact = call("show", first, "--compact")["run"]
            assert compact["publisher"]["kind"] == "scan"
            assert compact["failedChecks"] == compact["checks"]["fail"]
            baseline = result["steps"][-1]["id"]
            named = call("save-evaluation", baseline, "Fixture evaluation")["id"]
            time.sleep(1.05)  # Ensure disjoint starts and finishes at second precision.
            plan = call("evaluate", named, "--local", url, "--dry-run")
            result_named = call("evaluate", named, "--request-id", plan["request_id"],
                                "--approve", plan["approval"], "--local", url, "--compact")
            repeated = result_named["id"]
            assert result_named["baseline"] == baseline and result_named["run"]["evaluationRun"] == named
            assert call("evaluations")["evaluations"][0]["runs"] == [repeated]
            decision = call("regression", repeated, "--min-coverage", "100", "--max-losses", "0", "--gate", "--save")
            assert decision["decision"] == "within-limits" and decision["platform"] == platform.upper()
            assert [m["matched"] for m in decision["methods"]] == [2, 2]
            questions, = call("list", "--kind", "questions", "--compact")["runs"]
            assert questions["id"] == result["steps"][1]["id"]
            checks = call("evaluations", "--compact")["reports"]
            assert checks == call("list", "--kind", "report", "--compact")["reports"]
            assert checks[0]["check"]["repeat"] == repeated and checks[0]["check"]["platform"] == platform.upper()
            difference = call("variation", repeated, "--save")
            assert difference["platform"] == platform.upper() and difference["finished"] == 1
            assert [(m["planned"], m["common"], m["switched"]) for m in difference["methods"]] == [(2, 2, 0)] * 2
            summary = call("saved-report", difference["report_id"], "--format", "html")["content"]
            assert "Repeat difference" in summary and baseline not in summary and repeated not in summary
            time.sleep(1.05)
            again = call("evaluate", named, "--local", url, "--dry-run")
            edited = call("evaluate", named, "--request-id", again["request_id"],
                          "--approve", again["approval"], "--local", url, "--compact")["id"]
            controlled = call("intervention", edited, "--control", repeated, "--change", "other", "--save")
            assert controlled["roles"] == ["Baseline", "Control 1", "Edited"]
            assert all(m["contrast"]["larger"] is None for m in controlled["methods"])
            assert "Controlled comparison" in call("saved-report", controlled["report_id"])["content"]
            decision = call("decision", edited, "--control", repeated, "--change", "other",
                            "--min-coverage", "100", "--max-losses", "0", "--save")
            assert decision["gate"]["decision"] == "within-limits"
            assert [m["evidence"] for m in decision["methods"]] == ["single", "single"]
            exported = call("saved-report", decision["report_id"], "--format", "html")["content"]
            assert "Decision report" in exported and "One control" in exported and edited not in exported
            preset = call("save-profile", "Portable CSV", "--format", "csv", "--access", "api")
            fit = call("suitability", first, "--format", "csv", "--access", "api", "--save")
            assert fit["checked"] and fit["report_id"] and sum(fit["counts"].values()) == fit["checked"]
            assert "Dataset suitability" in call("saved-report", fit["report_id"])["content"]
            assert "claims" in call("capabilities")["specialists"]["evidence"]
            call("retire-evaluation", named, "--confirm", named)
            assert "Maximum losses 0" in call("saved-report", decision["report_id"])["content"]
            assert not call("evaluations")["evaluations"]
            change = call("compare", baseline, repeated, "--compact")["delta"]
            assert change["outside"] == [0, 0]
            assert all(x["movement"]["lost"] == x["movement"]["gained"] == 0 for x in change["conditions"])
            snapshot = call("report", repeated, "--baseline", baseline, "--save")
            assert "0 gained · 0 lost" in snapshot["content"]
            assert any(r["id"] == snapshot["report_id"] and r["title"] == "Agent test comparison"
                       for r in call("list", "--compact")["reports"])
            assert "Publisher optimization" in call("report",first)["content"]
            assert compact["platform"] == platform and compact["requests"] and url not in str(compact)
            worker = subprocess.Popen([*command, "worker", "--local", url], cwd=directory, env=env,
                                      text=True, stdout=subprocess.PIPE)
            try:
                assert json.loads(worker.stdout.readline())["event"] == "ready"
                listing = call("show", first, "--attach")["run"]["selection"]
                name = next(item["handle"] for item in listing["items"] if item["selected"])
                chosen = call("scan", url, "--dataset", name, "--interval", "0", "--attach")
                assert chosen["run"]["selection"]["targeted"]
                prepared = call("questions", url, "--origin-run", chosen["id"], "--use-selection",
                                "--interval", "0", "--attach")
                assert prepared["run"]["view"]["coverage"]
                def uid(n):
                    return f"{n:08x}-0000-4000-8000-{n:012x}"
                air, transit = ("air-quality","transit") if platform=="ckan" else (uid(1),uid(5))
                pool = call("scan", url, "--dataset", air+":"+uid(101), "--dataset", transit+":"+uid(504),
                            "--attach", "--interval", "0")
                trial = call("find-source", pool["id"], "--question", "How many ridership records for 2026?",
                             "--resource", uid(504), "--rotation", "1", "--attach", "--interval", "0", "--compact")
                assert trial["run"]["control"] and trial["run"]["score"]["factual"]
                assert "Supported answer" in call("report",trial["id"],"--attach")["content"]
                staged = ("find-source", pool["id"], "--question", "How many ridership records for 2026?",
                          "--resource", uid(504), "--rotation", "2", "--method", "structured", "--attach", "--interval", "0")
                assert call(*staged,"--dry-run")["bounds"][0]["protocol"] == "source-choice/3"
                sid = call(*staged, "--compact")["id"]
                again = call("repeat",sid,"--attach","--compact")
                assert again["run"]["method"] == "structured" and again["run"]["score"]["supported"]
                assert not call("compare",trial["id"],sid,"--attach","--compact")["delta"]["comparable"]
                assert "Structured catalogue" in call("report",sid,"--attach","--format","html")["content"]
                assert call("optimize",sid,"--attach")["publisher"]["stage"] == "control"
                group = {arm: [[""]*4 for _ in range(2)] for arm in ("edit", "control")}
                (folder/"impact.json").write_text(json.dumps(dict(
                    format="portalscope/impact/1", titles=[["Original", "Edited"]], groups=[group])))
                assert call("impact", "impact.json", "--attach")["assessment"]["decision"] == "incomparable"
                assert call("optimize",first,"--attach")["publisher"]["kind"] == "scan"
                attached = call("suitability", first, "--format", "csv", "--access", "api", "--attach")
                assert attached["resources"] == fit["resources"]
                assert call("payments", "--site", platform, "--ledger", "alder", "--model", "oss",
                            "--attach") == payments
                other = call("scan", url, "--baseline", first, "--reuse", "--interval", "0", "--attach", "--detach")
                assert call("watch", other["id"], "--attach", "--jsonl")["state"] == "finished"
                assert call("compare", first, other["id"], "--attach")["delta"]["paired"]
                # The general sample can include an intentionally unreadable dataset.
                questions = call("questions", url, "--origin-run", pool["id"], "--use-selection",
                                 "--interval", "0", "--attach")
                time.sleep(1.05)
                base = call("trials", questions["id"], "--first", "1", "--condition", "fetch-guided",
                            "--interval", "0", "--attach")
                named = call("save-evaluation", base["id"], "Sample performance", "--attach")
                time.sleep(1.05)
                repeat_pool = call("scan", url, "--baseline", pool["id"], "--reuse", "--interval", "0", "--attach")
                retest = call("suitability", repeat_pool["id"], "--baseline", pool["id"], "--format", "csv",
                              "--access", "api", "--attach", "--save")
                assert retest["comparison"]["changes"] == {"unchanged":2}
                assert call("profiles","--attach")["profiles"] == [preset]
                check = call("suitability", repeat_pool["id"], "--baseline", pool["id"],
                             "--profile", preset["id"], "--attach")
                assert check == {k:v for k,v in retest.items() if k != "report_id"}
                time.sleep(1.05)
                preview = call("evaluate", named["id"], "--dry-run", "--attach")
                measured = call("evaluate", named["id"], "--request-id", preview["request_id"],
                                "--approve", preview["approval"], "--attach")
                performance = call("performance", measured["id"], "--scan", repeat_pool["id"],
                              "--profile", preset["id"], "--save", "--attach")
                assert performance["complete"] and performance["tested"] == 1 and performance["fit"]["checked"] == 2
                assert performance["methods"][0]["matched"] == 1
                assert "Guided" in call("saved-report",performance["report_id"],"--attach")["content"]
                call("delete-profile", preset["id"], "--confirm", preset["id"], "--attach")
                assert not call("profiles","--attach")["profiles"]
                assert "Suitability comparison" in call("saved-report", retest["report_id"], "--attach")["content"]
                assert call("compare", first, other["id"], "--attach", "--compact")["delta"]["paired"]
            finally:
                worker.send_signal(signal.SIGINT)
                worker.wait(15)
        finally:
            portal.terminate()
            portal.wait(10)
        # No portal or workspace owner is available for the report checks.
        for fmt in ("html", "markdown"):
            saved = call("report", result["id"], "--format", fmt, "--save", "--out", fmt)
            reopened = call("saved-report", saved["report_id"], "--format", fmt)
            assert reopened["content"] == (folder/fmt).read_text()
            assert url not in reopened["content"]
        if upgrade:
            # First exercise the old installed writer. Reopen only a disposable
            # copy with the candidate, after the fixture and worker have stopped.
            old = folder / "store"
            copy = folder / "upgrade"

            def inventory(root):
                return {f.relative_to(root): hashlib.sha256(f.read_bytes()).digest()
                        for f in root.rglob("*") if f.is_file()}

            queries = [("show", first), ("show", result["steps"][1]["id"]), ("show", baseline),
                       ("compare", baseline, repeated), ("evaluations",),
                       ("saved-report", difference["report_id"], "--format", "html"),
                       ("saved-report", saved["report_id"], "--format", "markdown")]
            expected = [call(*query) for query in queries]
            frozen = inventory(old)
            shutil.copytree(old, copy)
            assert frozen and portal.poll() is not None and worker.poll() is not None
            upgraded = [upgrade, "workspace", "--workspace", str(copy)]
            for query, prior in zip(queries, expected):
                assert call(*query, command=upgraded) == prior, (platform, query[0], "0.13.0 evidence changed")
            assert inventory(copy) == frozen == inventory(old), "offline read changed saved file contents"
            print(platform, "offline upgrade preserved evidence and files", flush=True)
        print(platform, "study, retry, detached repeat and both report formats passed", flush=True)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without optimization so verification assertions are active.")
    if len(sys.argv) not in (2, 3):
        sys.exit("usage: wheel_workspace_check.py CANDIDATE_BIN [BASELINE_013_BIN]")
    candidate = Path(sys.argv[1]).resolve() / "portalscope"
    previous = Path(sys.argv[2]).resolve() / "portalscope" if len(sys.argv) == 3 else None
    if previous:
        assert subprocess.check_output([previous, "--version"], text=True).strip() == "PortalScope 0.13.0"
        assert previous != candidate
        # A development wheel may have the same version as the released build.
        # Check the installed Python sources against the candidate checkout.
        locate = "import opendata_agent_check as p; print(p.__file__)"
        package = Path(subprocess.check_output(
            [candidate.with_name("python"), "-I", "-c", locate], text=True).strip()).parent
        assert "site-packages" in package.parts
        source = Path(__file__).resolve().parents[1] / "src" / package.name
        def sources(root):
            return {p.relative_to(root): hashlib.sha256(p.read_bytes()).digest() for p in root.rglob("*.py")}
        expected = sources(source)
        assert expected and sources(package) == expected, "candidate wheel differs from checkout"
    for name in ("dkan", "ckan"):
        exercise(previous or candidate, name, upgrade=candidate if previous else None)

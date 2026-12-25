"""Exercise an installed PortalScope from an empty directory with no model or browser."""
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import tempfile


def exercise(binary, platform):
    fixture = Path(__file__).with_name("fixture_portal.py").resolve()
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
        command = [binary, "workspace", "--workspace", str(folder/"store")]

        def call(*args):
            result = subprocess.run([*command, *args], cwd=folder, env=env, capture_output=True,
                                    text=True, check=True, timeout=90)
            *progress, data = map(json.loads, result.stdout.splitlines())
            assert data["protocol"] == "portalscope/workspace/1" and data["ok"]
            assert all(x["event"] == "progress" for x in progress)
            return data["data"]

        assert "workspace capabilities" in call("guide")["content"]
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
            worker = subprocess.Popen([*command, "worker", "--local", url], cwd=directory, env=env,
                                      text=True, stdout=subprocess.PIPE)
            try:
                assert json.loads(worker.stdout.readline())["event"] == "ready"
                other = call("scan", url, "--baseline", first, "--reuse", "--interval", "0", "--attach", "--detach")
                assert call("watch", other["id"], "--attach", "--jsonl")["state"] == "finished"
                assert call("compare", first, other["id"], "--attach")["delta"]["paired"]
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
        print(platform, "study, retry, detached repeat and both report formats passed", flush=True)


if __name__ == "__main__":
    for name in ("dkan", "ckan"):
        exercise(Path(sys.argv[1]).resolve()/"portalscope", name)

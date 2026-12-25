"""Offline stakeholder rehearsal. A deterministic test double reacts to the synthetic note."""

import argparse
import json
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from opendata_agent_check.tasks.scripted import Scripted
from . import ckan_guidance as pilot
from .support import Portal
from .test_cli import run


def arguments(out):
    return ["observe", "--tasks", str(out / "before"), "--after-tasks", str(out / "after"),
            "--repeat-tasks", str(out / "repeat"), "--checks", str(out / "before-checks"),
            "--after-checks", str(out / "after-checks"), "--repeat-checks", str(out / "repeat-checks"),
            "--change", "column-guidance", "--change-path", pilot.STORE, "--include-trace"]


def demo(out):
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    complete = Scripted.complete

    def respond(self, system, messages, *args, **kwargs):
        # Use the same rule on every arm. Only a visible example triggers the distinct query.
        if messages[-1]["role"] == "tool" and len(self._left) == 2 and pilot.NOTE not in messages[-1]["text"]:
            self._left = [{"answer": "202"}]
        return complete(self, system, messages, *args, **kwargs)

    with closing(Portal(tls=False)) as portal, patch.object(Scripted, "complete", respond):
        base = f"http://127.0.0.1:{portal.port}"
        pilot.inputs(out, base)
        direct = json.loads((out / "direct.json").read_text())
        large = json.loads((out / "large-page.json").read_text())
        for key, trials in direct["trials"].items():
            for script in (trials["fetch-guided"], large["trials"][key]["fetch-guided"]):
                script[-1] = dict(answer="200" if len(script) == 3 else "202")
            trials["fetch"] = large["trials"][key]["fetch-guided"]
        direct["notes"] = "Test double in tests.comparison_demo. Without a visible note stop after the page and say 202."
        (out / "script.json").write_text(json.dumps(direct))
        (out / "note.json").write_text(json.dumps(dict(source="table", phrase=pilot.NOTE)))
        for role, arm in zip(("before", "after", "repeat"), ("baseline", "dictionary", "restored")):
            portal.routes = pilot.routes(base, arm, *pilot.sample())
            options = [base, "--allow-private", "--interval", "0", "--platform", "ckan", "--max-requests", "80"]
            code, _, err = run(["check", *options, "--out", str(out / (role + "-checks"))])
            pilot.require(code in (0, 1), err)
            code, _, err = run(["tasks", *options, "--conditions", "fetch,fetch-guided", "--guidance", "adapter",
                                "--questions", str(out / "questions.json"), "--provider", "scripted",
                                "--model", str(out / "script.json"), "--trace", "--track-guidance",
                                str(out / "note.json"), "--out", str(out / role)])
            pilot.require(code == 0, err)
    page = out / "comparison.html"
    code, summary, err = run([*arguments(out), "--out", str(page)])
    pilot.require(code == 0, err)
    return page, summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new local directory")
    page, summary = demo(parser.parse_args().out)
    print(summary)

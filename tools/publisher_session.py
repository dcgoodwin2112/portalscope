"""Observer-only disposable fixtures for the 0.13 publisher exercise."""
import argparse
import json
from pathlib import Path
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
from contextlib import closing

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.wheel_publisher_check import LIMITS, Portal, check_link, client, files, fixtures, repeat


def setup(binary, folder, store, portal, platform):
    url = f"http://127.0.0.1:{portal.port}"
    portal.routes = getattr(fixtures, platform+"_routes")(url)
    portal.routes["/description.json"] = (200, {"Content-Type":"application/json"}, b'{"openapi":"3.0.0"}')
    original = (200, {"Content-Type":"text/html"}, fixtures._page("Fixture portal", "<h1>Community data</h1>"))
    link = b'<link rel="service-desc" href="/description.json">'
    edited = (*original[:2], original[2].replace(b"</head>", link+b"</head>"))
    portal.routes["/"] = original
    call = client(binary, folder, store, portal)
    plan = call("example")["plan"]
    for step in plan["steps"]:
        step["interval"] = 0
    (folder/"setup.json").write_text(json.dumps(plan))
    args = ("setup.json", "--target", url, "--local", url)
    preview = call("plan", *args)
    assert not preview["recipients"]
    study = call("run", *args, "--approve", preview["approval"], "--request-id", secrets.token_hex(16))
    scan, questions, trial = [s["id"] for s in study["steps"]]
    check_link(call, scan, "fail")

    def publish(enabled):
        portal.routes["/"] = edited if enabled else original
        new = call("scan", url, "--local", url, "--baseline", scan, "--reuse", "--interval", "0")
        check_link(call, new["id"], "pass" if enabled else "fail")

    return url, call, questions, trial, publish


def handoff(binary, folder, source, url):
    target = folder/"exercise"
    shutil.copytree(source, target)
    assert files(source) == files(target)
    print("Use one client in a separate terminal. Keep this observer console private.")
    for command in ("serve", "workspace"):
        print(shlex.join(map(str, (binary/"portalscope", command, "--local", url, "--workspace", target))))
    print("For workspace, append the chosen CLI command. Save exported reports outside the temporary workspace.")


def session(current, previous, platform, pause=input):
    # Use separate observer stores. Rechecks never compete for the participant's lease.
    with tempfile.TemporaryDirectory() as work, closing(Portal(tls=False)) as portal:
        folder = Path(work)
        source = folder/"seed"
        url, _, questions, trial, publish = setup(current, folder, source, portal, platform)
        print("Tasks 1–2 ·", platform.upper(), "· Questions", questions, "· Scripted baseline trial", trial)
        handoff(current, folder, source, url)
        pause("After the named baseline and unchanged control, press Return to publish the link. ")
        publish(True)
        pause("Link verified. Pause after the edit for the explanation. Press Return to restore. ")
        publish(False)
        pause("Restoration verified. Complete task 2, stop the app and close this workspace before continuing. ")

    with tempfile.TemporaryDirectory() as work, closing(Portal(tls=False)) as portal:
        folder = Path(work)
        source = folder/"history"
        url, call, _, trial, publish = setup(previous, folder, source, portal, platform)
        named = call("save-evaluation", trial, "Before upgrade")["id"]
        control = repeat(call, named, url)
        report = call("regression", control, *LIMITS, "--save")["report_id"]
        publish(True)
        # Validate a third copy so the participant gets the first 0.13 open.
        verify = folder/"verify"
        shutil.copytree(source, verify)
        upgraded = client(current, folder, verify, portal)
        assert upgraded("saved-report", report)["content"] == call("saved-report", report)["content"]
        entry, = upgraded("evaluations", "--compact")["evaluations"]
        assert entry["id"] == named and entry["needsNewBaseline"]
        print("Task 3 · Previous series", named, "· Saved report", report)
        handoff(current, folder, source, url)
        pause("When task 3 is complete, stop the app and press Return to discard both fixture and copy. ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=("dkan","ckan"))
    parser.add_argument("current", type=Path, help="Published 0.13.0 virtual environment bin directory")
    parser.add_argument("previous", type=Path, help="Published 0.12.0 virtual environment bin directory")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Use ordinary Python with assertions enabled.")
    for binary, version in ((args.current,"0.13.0"),(args.previous,"0.12.0")):
        if subprocess.check_output([binary/"portalscope","--version"], text=True).strip() != "PortalScope "+version:
            parser.error("Check the installed release versions.")
    session(args.current.absolute(), args.previous.absolute(), args.platform)

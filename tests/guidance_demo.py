"""Build a private, scripted walkthrough. These deliberately different scripts measure no effect."""

import argparse
import hashlib
import json
from contextlib import closing
from pathlib import Path

from opendata_agent_check.observatory import twin
from opendata_agent_check.redact import Redactor

from . import ckan_guidance as pilot
from .support import Portal
from .test_cli import run


def snapshot(out, base, hits, rows):
    # Match the actual fixture traffic, including setup and grading, before selecting task fetches.
    run_dir = out / "run"
    log = [json.loads(line) for line in (run_dir / "requests.jsonl").read_text().splitlines()]
    sent = [r for r in log if r["sent"]]
    redactor = Redactor()
    queries = {path: key for key, path in twin.QUERIES.items()}
    requests = []
    for request, (method, path, _) in zip(sent, hits, strict=True):
        pilot.require(request["method"] == method and request["url"].split("?")[0] == (base + path).split("?")[0],
                      "Fixture traffic out of sequence")
        if request["purpose"] == "task-fetch":
            pilot.require(path in queries and request["url"] == redactor.url(base + path), "Unsupported grant request")
            requests.append(dict(seq=request["seq"], query=queries[path]))
    digest = hashlib.sha256((run_dir / "trace.jsonl").read_bytes()).hexdigest()
    source = dict(format=twin.FORMAT, resource=pilot.RESOURCE, order=twin.ORDER, rows=rows,
                  trace_sha256=digest, requests=requests)
    (out / "grant-source.json").write_text(json.dumps(source))


def demo(out):
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    with closing(Portal(tls=False)) as portal:
        base = f"http://127.0.0.1:{portal.port}"
        rows, fields = pilot.sample()
        portal.routes = pilot.routes(base, "dictionary", rows, fields)
        pilot.inputs(out, base)
        direct = json.loads((out / "direct.json").read_text())
        large = json.loads((out / "large-page.json").read_text())
        for key, trials in direct["trials"].items():
            unique = key == "q186ac8272b6e9604"
            large_steps = large["trials"][key]["fetch-guided"]
            trials["fetch"] = large_steps[:-1] + [dict(answer="202")]
            trials["fetch-guided"][-1] = dict(answer="200" if unique else "202")
        (out / "walkthrough.json").write_text(json.dumps(direct))
        (out / "note.json").write_text(json.dumps(dict(source="table", phrase=pilot.NOTE)))
        code, _, err = run(["tasks", base, "--allow-private", "--interval", "0", "--platform", "ckan",
                            "--conditions", "fetch,fetch-guided", "--guidance", "adapter", "--max-requests", "80",
                            "--questions", str(out / "questions.json"), "--provider", "scripted",
                            "--model", str(out / "walkthrough.json"), "--trace", "--track-guidance",
                            str(out / "note.json"), "--out", str(out / "run")])
        pilot.require(code == 0, err)
    snapshot(out, base, portal.hits, rows)
    page = out / "guidance.html"
    code, _, err = run(["observe", "--tasks", str(out / "run"), "--include-trace", "--out", str(page)])
    pilot.require(code == 0, err)
    code, output, err = run(["observe", "--tasks", str(out / "run"), "--include-trace",
                             "--grant-source", str(out / "grant-source.json"), "--out", str(out / "twin.html")])
    pilot.require(code == 0 and "202 awards · 200 distinct amounts" in output, err + output)
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new local directory")
    page = demo(parser.parse_args().out)
    print(page, page.with_name("twin.html"), sep="\n")

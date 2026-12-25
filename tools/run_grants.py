"""Run the fixed, paired comparison against local synthetic portals and LM Studio only."""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from opendata_agent_check.tasks import fetchtool, providers, questions, shown, solver, trace
from opendata_agent_check.tasks.budget import Budget
from opendata_agent_check.discovery.protocol import QUESTION, SYSTEM, REVIEW, Recorder
from tools.grant_benchmark import CASES, grade
from tools.grant_portals import GrantTools, connect

MODELS = {"gemma": "google/gemma-4-e2b", "oss": "openai/gpt-oss-20b"}


def schedule():
    for repeat in range(3):
        for index, case in enumerate(CASES):
            for site, model, mode in product(("dkan", "ckan"), MODELS, ("fetch", "fetch-guided")):
                first = (index + repeat + (site == "ckan") + (model == "oss") + (mode == "fetch")) % 2
                for auto in (bool(first), not first):
                    yield dict(case=case, site=site, model=model, mode=mode, auto=auto, attempt=repeat + 1)


class Comparison(GrantTools):
    manual_system = SYSTEM

    def correction(self):
        if len(self.log.answers) == 1:
            answer = self.log.answers[0]
            if not grade(answer["text"], self.rows, answer["delivered"])["passed"]:
                return REVIEW


def run(job):
    adapter = connect(job["site"], model=True)
    tools = Comparison(adapter, job["case"], job["auto"])
    f = adapter.fetcher
    tools.log = log = Recorder(f.redactor)
    model = providers.OpenAICompatible(f.model_channel(), MODELS[job["model"]], retries=0)
    question = questions.Question("grant-v1", "grant-v1", "manual", QUESTION, (("table_id", tools.rid),))
    guide = fetchtool.guidance(adapter, "adapter", f.redactor) if job["mode"] == "fetch-guided" else None
    trial = solver.solve(model, question, questions.Key("manual", ""), job["mode"], tools,
                         Budget(100000, time.monotonic() + 360), solver.Limits(), f.redactor,
                         attempt=job["attempt"], guidance=guide, trace=log)
    finished = trial.reason == "manual-review" and log.submitted
    score = grade(log.answers[-1]["text"] if finished else "", tools.rows,
                  finished and log.answers[-1]["delivered"])
    return dict(**job, calls=log.calls, answers=log.answers, requests=trial.requests, turns=trial.turns,
                outcome=trial.outcome, reason=trial.reason, finished=finished, score=score)


def pair(dest, jobs):
    for i, job in jobs:
        result = run(job)
        with (dest / f"{i:03}.json").open("x") as f:
            json.dump(result, f)
        print(i, job["case"], job["site"], job["model"], job["mode"], job["auto"], result["reason"], flush=True)
        if result["outcome"] == "provider-error" and result["reason"] != "malformed":
            raise RuntimeError("Local model unavailable")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=["six-grants-v1"])
    parser.add_argument("--run-local-models", action="store_true", required=True)
    args = parser.parse_args()
    dest = Path("private/observatory") / args.name
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    jobs = list(enumerate(schedule(), 1))
    # Four independent contexts per batch. Within each matched pair run the arms sequentially.
    with ThreadPoolExecutor(max_workers=4) as pool:
        for start in range(0, len(jobs), 8):
            futures = [pool.submit(pair, dest, jobs[i:i+2]) for i in range(start, start + 8, 2)]
            for future in futures:
                try:
                    future.result()
                except Exception:
                    raise SystemExit("Stopped. Check local fixture integrity and model availability.") from None


if __name__ == "__main__":
    main()

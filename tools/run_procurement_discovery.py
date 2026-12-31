"""URL-only discovery on the two fixed local portals. Preview unless explicitly authorized."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import secrets
import time

from opendata_agent_check.aggregates import ORIGINS, require, unique
from opendata_agent_check.discovery.grant_portals import connect
from opendata_agent_check.discovery.run_discovery import LocalModel, REASONS
from opendata_agent_check.redact import Redactor
from opendata_agent_check.tasks import questions, shown, solver
from opendata_agent_check.tasks.budget import Budget
from opendata_agent_check.workspace.engine import read_file
from tools import procurement as raw, procurement_browser as api
from tools.procurement_study import MODELS
from tools.verified_procurement_results import TARGET, oracle

ROOT = Path("private/observatory/procurement-discovery-v2")
VERSION = "procurement-discovery/2"
ARMS = api.ARMS
QUESTIONS = {
    "awards": "How many new USD contracts were awarded in 2025, including any later cancelled?",
    "active": "How many USD contracts were active at the end of 2025, including those awarded earlier?",
    "value": "What was the combined amended value in USD of all USD contracts active at the end of 2025?",
    "amendments": "What was the net change in USD from 2025 amendments to USD contracts, including those later cancelled?",
    "payments": "How many separate USD payments were made in 2025, including payments before cancellation?",
    "paid": "How much cash was paid in USD during 2025, including payments before cancellation?",
    "rows": "How many physical rows are in the original transaction ledger, including copies, all dates and currencies?",
}
FIELDS = ("round", "model", "site", "ledger", "question", "arm")
GRADED = ("correct", "wrong", "no-answer")
LIMITS = dict(reply_tokens=4096, seconds=360, call_seconds=120, tokens=100000, turns=12, tool_calls=8)


def schedule():
    # Four independent conversations in a block. Each arm occupies every slot per task over three rounds.
    for r in (1, 2, 3):
        for j in range(len(QUESTIONS)):
            q = tuple(QUESTIONS)[(j + 2*(r-1)) % len(QUESTIONS)]
            for model in tuple(MODELS)[::1 if (r+j)%2 else -1]:
                jobs = []
                for slot in range(3):
                    for site, ledger in product(ORIGINS, raw.TRANSFER):
                        offset = (r-1 + tuple(QUESTIONS).index(q) + (model == "oss")
                                  + (site == "ckan") + (ledger == "willow"))
                        arm = ARMS[(slot + offset) % 3]
                        jobs.append(dict(round=r, model=model, site=site, ledger=ledger, question=q, arm=arm))
                yield jobs


def question(job):
    task = QUESTIONS[job["question"]]
    text = f"For {job['ledger'].title()} procurement, " + task[0].lower() + task[1:]
    return questions.Question("procurement-discovery", "business", "number", text,
                              (("portal URL", ORIGINS[job["site"]]+"/"),))


def expected(job):
    return raw.EXPECTED[job["ledger"]][tuple(raw.QUESTIONS).index(job["question"])]


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def initial(job):
    model = LocalModel(None, MODELS[job["model"]], retries=0)
    text, _ = shown.question(question(job).asked(), Redactor())
    return digest(model._request(shown.SYSTEM, [{"role": "user", "text": text}],
                                 api.Browser.definitions(), LIMITS["reply_tokens"]))


class Observed(LocalModel):
    first = None

    def _reply(self, document):
        if isinstance(document, dict) and document.get("model") != self.name:
            raise RuntimeError("Unexpected local model identity. Check LM Studio before resuming.")
        return super()._reply(document)

    def _request(self, *args):
        req = super()._request(*args)
        if self.first is None:
            self.first = digest(req)
        return req


def protocol():
    return digest([VERSION, MODELS, LIMITS, QUESTIONS, ORIGINS, api.calc.SOURCES, api.calc.TABLES,
                   ARMS, shown.FIELD_MAX, shown.TRIAL_MAX, Path(api.__file__).read_text(),
                   {n:api.choices(n) for n in api.tables()}, api.Browser.definitions(), shown.SYSTEM,
                   {k: api.calc.glossary(k) for k in api.calc.SCOPES},
                   {k: [t.slug,t.title,t.description,list(t.notes)] for k,t in api.tables().items()}])


def same(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def metrics(job, events, *, published=(), gap=0, extension=None, additional=()):
    """Replay delivery order. A guessed answer or the right value from the wrong ledger is not evidence."""
    scope, op = TARGET[job["question"]] if extension is None else extension.target(job)
    opened, menus = {}, {}
    root = last = 0
    found = listed = rows = False
    calls = []
    for event in events:
        action, turn, sent = event["kind"], event["turn"], event["delivered"]
        require(type(turn) is int and 1 <= turn <= 8 + bool(gap) and turn >= last and turn != gap and type(sent) is bool)
        last = turn
        keys = {"kind", "turn", "delivered"}
        if action == "catalogue":
            if sent and not root:
                root = turn
        else:
            keys.update(("source","absolute"))
            require(type(event["absolute"]) is bool)
            source = event["source"]
            require(0 < root < turn and (source in api.tables() or source in additional))
            ledger = source.split("-")[0]
            choices = api.choices(source) if extension is None else extension.choices(source)
            eligible = ledger == job["ledger"] and (scope, op) in choices
            if action == "dataset":
                if sent:
                    opened.setdefault(source, turn)
                    found |= eligible
                    if ((job["arm"] == "inline" and not published) or
                            (job["arm"] in ("inline", "native") and source in published)):
                        menus.setdefault(source, turn)
                        listed |= eligible
            else:
                require(source in opened and opened[source] < turn)
                if action == "directory":
                    require(job["arm"] == "linked" and (not published or source in published))
                    if sent:
                        menus.setdefault(source, turn)
                        listed |= eligible
                elif action == "rows":
                    rows |= sent and eligible
                else:
                    require(action == "calculation" and source in menus and menus[source] < turn)
                    keys.add("receipt")
                    c = event["receipt"]
                    pair = (c["scope"], c["operation"])
                    if source in additional:
                        require(same(c,extension.verify(job,source,pair)))
                    elif extension is not None and pair in extension.EXTRA:
                        require(extension.enabled(job) and pair in choices and same(c,extension.oracle(ledger,pair)))
                    else:
                        require(pair in api.choices(source) and same(c, oracle(ledger, api.kind(source), *pair)))
                    if sent:
                        calls.append(eligible and pair == (scope, op))
        require(set(event) == keys)
    return dict(catalogue=bool(root), found=found, listed=listed, rows=rows, executed=bool(calls),
                first=bool(calls and calls[0]), intended=any(calls), evidence=rows or any(calls))


def validate(record, job, *, published=(), gap=0, fingerprint=None):
    require(same(record["job"], job) and record["protocol"] == (fingerprint or protocol()))
    require(record["first_request"] == initial(job))
    check_trial(record,gap,expected(job))
    require(same(record["progress"], metrics(job, events=record["events"], published=published, gap=gap)))
    return record


def check_trial(record, gap, reference):
    require(isinstance(record["id"], str) and len(record["id"]) == 32 and
            all(c in "0123456789abcdef" for c in record["id"]))
    for k in ("turns", "requests", "calls", "refused", "tokens", "estimated", "milliseconds"):
        require(type(record[k]) is int and record[k] >= 0)
    turns, requests, events = record["turns"], record["requests"], record["events"]
    require(turns <= requests <= min(turns+1, 12) and isinstance(events, list))
    require(len(events) + record["refused"] == record["calls"] <= 8)
    require(all(e["turn"] <= turns and e["delivered"] is (e["turn"] < requests) for e in events))
    outcome, reason, answer = record["outcome"], record["reason"], record["answer"]
    if isinstance(reference,dict):
        require(answer is None or (isinstance(answer,dict) and answer.keys()==reference.keys()
                and all(type(v) is int and 0 <= v < 10**12 for v in answer.values())))
        require((answer is not None) == (outcome in ("correct","wrong")))
    else:
        require(answer is None or (type(answer) is int and abs(answer) < 10**10))
    require(type(record["declined"]) is bool and (not record["declined"] or outcome == "no-answer"))
    if outcome in GRADED:
        require(reason is None and 1 <= turns == requests and turns <= record["calls"]+1+bool(gap))
        require(all(e["delivered"] for e in events))
        require((answer == reference) == (outcome == "correct"))
    else:
        require(outcome in ("limit","provider-error") and reason in REASONS[outcome])
    # Every request after the first needed a tool reply or a refusal on the preceding turn.
    needed = turns if outcome == "provider-error" else requests-1
    require(len(set(range(1, needed+1)) - {gap} - {e["turn"] for e in events}) <= record["refused"])
    require(reason != "turns")
    if outcome in GRADED or reason == "output-tokens":
        # No tool can run on the final answer or a truncated reply.
        require(turns >= 1 and (turns > 1 or record["calls"] == 0))
        require(all(e["turn"] < turns for e in events))
    if reason == "data":
        # The fixed question is shorter than the budget. Only a last read can overflow it.
        require(events and events[-1]["turn"] == turns and not events[-1]["delivered"])
    require(answer is None or outcome in ("correct", "wrong"))
    require(requests == turns or outcome == "provider-error" or (outcome == "limit" and reason == "time"))
    if outcome == "limit" and reason == "tool-calls":
        require(record["calls"] == 8)
    require(set(record) == {"job","id","protocol","first_request","turns","requests","calls","refused",
                            "tokens","estimated","milliseconds","events","outcome","reason","declined","answer","progress"})
    return record


def run(job):
    start = time.monotonic()
    until = start + LIMITS["seconds"]
    adapter = connect(job["site"], model=True, until=until, timeout=LIMITS["call_seconds"])
    browser = api.Browser(adapter, job["arm"])
    model = Observed(adapter.fetcher.model_channel(), MODELS[job["model"]], retries=0)
    key = questions.Key("number", str(expected(job)), tolerance="0")
    trial = solver.solve(model, question(job), key, "discovery", browser,
                         Budget(LIMITS["tokens"], until), solver.Limits(max_tokens=LIMITS["reply_tokens"],
                         turns=LIMITS["turns"], tool_calls=LIMITS["tool_calls"]), adapter.fetcher.redactor, trace=browser)
    return validate(dict(job=job, id=secrets.token_hex(16), protocol=protocol(), first_request=model.first,
                         turns=trial.turns, requests=trial.requests, calls=trial.tool_calls, refused=browser.refused,
                         tokens=trial.tokens_in+trial.tokens_out, estimated=trial.tokens_estimated,
                         milliseconds=round((time.monotonic()-start)*1000), events=browser.events, answer=browser.numeric,
                         outcome=trial.outcome, reason=trial.reason, declined=trial.declined,
                         progress=metrics(job, browser.events)), job)


def filename(job):
    return "-".join(str(job[k]) for k in FIELDS)+".json"


def load(root, job):
    require(root.absolute() == root.resolve())
    content = read_file(root, filename(job), 65536)
    require(len(content) <= 65536)
    return validate(json.loads(content, object_pairs_hook=unique), job)


def resume(job):
    if not (ROOT/filename(job)).exists():
        result = run(job)
        with (ROOT/filename(job)).open("x") as stream:
            json.dump(result, stream)
        if result["outcome"] == "provider-error" and result["reason"] not in ("malformed","timeout"):
            raise RuntimeError("Local model unavailable. Check LM Studio before resuming.")
    return load(ROOT, job)


def preview():
    for site in ORIGINS:
        # Bound metadata and datastore checks separately. Neither session has a model channel.
        a = connect(site)
        api.check_adapter(a)
        api.admit(a, None)
        a = connect(site)
        api.check_adapter(a)
        for name in api.tables():
            records = api.verified(a, name, None)
            for pair in api.choices(name):
                api.receipt(name, records, *pair)
        print(site, "16 catalogue entries, metadata, rows and calculations checked", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--run-local-models", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    require(ROOT.absolute() == ROOT.resolve())
    preview()
    print("504 trials · 3 rounds · 2 ledgers ·", ", ".join(MODELS.values()), "·", ", ".join(ARMS), flush=True)
    if args.run_local_models:
        ROOT.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for batch in schedule():
                for slot in range(0, len(batch), 4):
                    for record in pool.map(resume, batch[slot:slot+4]):
                        print(filename(record["job"]), record["outcome"], record["reason"], flush=True)


if __name__ == "__main__":
    main()

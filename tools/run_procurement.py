"""A controlled local study using the ordinary workspace CLI, stores and reports."""
import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
from pathlib import Path
import subprocess
import sys

from opendata_agent_check.aggregates import ORIGINS, read, require
from opendata_agent_check.discovery.grant_portals import CA, connect
from opendata_agent_check.model import valid_key
from opendata_agent_check.workspace import compact, grading
from opendata_agent_check.workspace.engine import read_file
from tools import procurement_views as views, procurement_rounds as rounds
from tools.procurement import CASES, TRANSFER, QUESTIONS, check, grading_file

SCOPE_ROOTS = {arm: Path("private/observatory/procurement-scope-v2") / arm
               for arm in ("fetch", "guide", "original", "clear")}
TRANSFER_ROOTS = {arm: Path("private/observatory/procurement-transfer-v1") / arm for arm in SCOPE_ROOTS}
LENGTH_ROOTS = {arm: Path("private/observatory/procurement-brief-v1") / arm for arm in ("full", "brief")}
TRANSFER_STORES = (*TRANSFER_ROOTS.values(), *LENGTH_ROOTS.values())
VERIFIED_ROOT = Path("private/observatory/procurement-verified-v1")
CONTROL_ROOT = Path("private/observatory/procurement-control-v1")
ANNUAL_ROOT = Path("private/observatory/procurement-annual-v1")
VIEW_ROOT = Path("private/observatory/procurement-views-v1")
ROOT = Path("private/observatory/procurement-v1")
MODELS = {"gemma": "google/gemma-4-e2b", "oss": "openai/gpt-oss-20b"}
CONDITIONS = ["fetch", "fetch-guided"]


def validate(site, case, rid, doc):
    """Reject partial pages, mismatched resources, drift and unexpected wire types."""
    if case.partition("-")[0] in TRANSFER:
        table = views.transfer_tables()[case]
    else:
        table = (views.annual_tables() if case in views.ANNUAL_SLUGS else views.tables(case not in CASES))[case]
    return validate_table(site,case,rid,doc,table)


def validate_table(site,case,rid,doc,table):
    columns = list(table.notes)
    if site == "dkan":
        q = doc["query"]
        require(q["resources"] == [{"id": rid, "alias": "t"}] and q["count"] is True)
        require(set(doc["schema"]) == {rid} and set(doc["schema"][rid]["fields"]) == set(columns))
        require(q["properties"] == list(columns) and not any(q.get(k) for k in ("conditions", "joins", "groupings")))
        records, total = doc["results"], doc["count"]
    else:
        q = doc["result"]
        require(site == "ckan" and doc["success"] is True and q["resource_id"] == rid)
        require(q["total_was_estimated"] is False and q["include_total"] is True)
        require(not any(q.get(k) for k in ("filters", "q", "distinct", "records_truncated")))
        require([f["id"] for f in q["fields"]] == ["_id", *columns])
        records, total = q["records"], q["total"]
    require(type(q["offset"]) is int and q["offset"] == 0 and type(q["limit"]) is int and q["limit"] == 100)
    require(type(total) is int and isinstance(records, list) and total == len(records))
    normalized = []
    for record in records:
        require(isinstance(record, dict))
        r = dict(record)
        if site == "ckan":
            require(type(r.pop("_id")) is int)
        require(set(r) == set(columns))
        for field in columns:
            value = r[field]
            if table.numeric(field):
                if site == "dkan":
                    require(isinstance(value, str) and re.fullmatch(r"(?:0|-?[1-9][0-9]{0,9})", value))
                    r[field] = int(value)
                else:
                    require(type(value) is int)
            else:
                require(type(value) is str)
        normalized.append(r)
    if case in CASES or case in TRANSFER:
        return check(case, normalized)
    require(sorted(normalized, key=lambda r: r[columns[0]]) == table.records)
    return normalized


def inspect(site, *, paired=False, annual=False, transfer=False):
    adapter = connect(site)
    result = {}
    targets = CASES | views.SLUGS if paired or annual else CASES
    if annual:
        targets = targets | views.ANNUAL_SLUGS
    if transfer:
        require(annual)
        targets = TRANSFER | views.TRANSFER_VIEWS | views.TRANSFER_ANNUAL
    for case, slug in targets.items():
        handle = ("dataset-" if site == "dkan" else "") + slug
        got = adapter.metadata(handle)
        require(got.ok and not got.value.skipped_distributions and len(got.value.distributions) == 1)
        require((got.value.ref.key if site == "dkan" else got.value.ref.name) == handle)
        rid = got.value.distributions[0].ref.key
        require(valid_key(rid))
        if site == "dkan":
            url = adapter.url("/api/1/datastore/query/"+rid, dict(limit=100, offset=0))
        else:
            url = adapter.url("/api/3/action/datastore_search", dict(resource_id=rid, limit=100, offset=0, include_total="true"))
        validate(site, case, rid, read(adapter, url, "procurement-source", task=True))
        result[case] = rid
    require(len(set(result.values())) == len(targets))
    return result


def call(site, *args, body=None, root=None):
    root = root or ROOT
    cmd = [sys.executable, "-m", "opendata_agent_check", "workspace", "--workspace", root/site,
           "--local", ORIGINS[site]+"=127.0.0.1", "--ca-file", CA, *args]
    p = subprocess.run(cmd, input=body, text=True, capture_output=True, timeout=1300)
    if p.returncode:
        try:
            msg = json.loads(p.stdout)
            reason = msg.get("code") or msg.get("data", {}).get("state")
        except ValueError:
            reason = "unexpected output"
        raise RuntimeError(f"{site} {args[0]} failed ({p.returncode}, {reason})")
    envelope = json.loads(p.stdout)
    require(envelope["ok"] is True)
    return envelope["data"]


def save(path, obj):
    with path.open("x") as f:
        json.dump(obj, f, indent=2)


def methods(case):
    return ["fetch-guided"] if case in rounds.ALL_RUNS else CONDITIONS


def questions(case):
    if case in rounds.ALL_RUNS:
        return rounds.order(case)
    # Skipping the leading row control flips which method runs first. Swap adjacent
    # questions so each business question retains its original starting method.
    if case in CASES:
        return tuple(QUESTIONS)
    require(case.endswith("-views") and case.removesuffix("-views") in CASES)
    return ("active", "awards", "value", "amendments", "paid", "payments")


def resource(case, key):
    if case in rounds.ALL_RUNS:
        return rounds.resource(case, key)
    if case in CASES:
        return case
    kind = "payments" if key in ("paid", "payments") else "contracts"
    return case.removesuffix("-views")+"-"+kind


def bindings(tables):
    if set(tables).intersection(views.ANNUAL_SLUGS | views.TRANSFER_ANNUAL):
        return rounds.bindings(tables)
    result = {case: tables[case] for case in CASES}
    if len(tables) > len(CASES):
        require(set(tables) == set(CASES) | set(views.SLUGS))
        for ledger in CASES:
            case = ledger+"-views"
            result[case] = {k: tables[resource(case, k)] for k in questions(case)}
    return result


def entries(case, rid):
    if case in rounds.ALL_RUNS:
        return rounds.entries(case, rid)
    base = case.removesuffix("-views")
    original = grading_file(base, rid)
    if case in CASES:
        return original
    lookup = dict(zip(QUESTIONS, original["questions"], strict=True))
    original["questions"] = [dict(lookup[key], table=rid[key]) for key in questions(case)]
    return original


def study_root(paired, annual):
    return ANNUAL_ROOT if annual else VIEW_ROOT if paired else ROOT


def prepare(site, *, paired=False, annual=False, root=None):
    root = root or study_root(paired, annual)
    tables = inspect(site, paired=paired, annual=annual, transfer=root in TRANSFER_STORES)
    cached = root / f"q-{site}.json"
    fresh = not cached.exists()
    if fresh:
        sample = ["--sample", "18", "--per-template", "20"] if annual else ["--sample", "15" if paired else "10"]
        if root in TRANSFER_STORES:
            sample.extend(["--sample-seed", "1"])
        generated = call(site, "questions", ORIGINS[site], *sample, "--interval", "0", "--budget", "200",
                         "--compact", root=root)
    else:
        generated = json.loads(cached.read_text())["data"]
    source = generated["id"]
    row = call(site, "show", source, root=root)["run"]
    require(row["platform"] == site and row["state"] == "finished" and row["settings"]["url"] == ORIGINS[site]+"/")
    if root in TRANSFER_STORES:
        require(row["settings"].get("sample_seed") == 1 and row["settings"]["sample"] == 18
                and row["settings"]["per_template"] == 20)
    if not set(tables.values()) <= {q["fields"]["table_id"] for q in row["view"]["questions"]}:
        raise RuntimeError("Missing benchmark tables. Check the portal sample and any cached question source.")
    if fresh:
        save(cached, {"data": generated})
    for case, rid in bindings(tables).items():
        path = root / f"{site}-{case}.json"
        if not path.exists():
            content = json.dumps(entries(case, rid))
            draft = call(site, "grade", source, "-", body=content, root=root)
            require(draft["state"] == "verified" and len(draft["rows"]) == len(questions(case)))
            ids = [q["question"]["id"] for q in draft["rows"]]
            saved = call(site, "grade", source, "-", "--save", "--approve", draft["approval"], body=content, root=root)
            save(path, dict(source=saved["id"], ids=ids, table=rid))
        print(site, case, "verified and prepared", flush=True)
    return tables


def verify_keys(site, case, selection, *, root=None):
    root = root or ROOT
    # show/preview validates the saved revision. Also check the private values, which
    # are deliberately absent from public prompts and can change without changing IDs.
    keys = grading.read_private(root/site/selection["source"], grading.KEYS)
    expected = entries(case, selection["table"])["questions"]
    require(set(keys) == set(selection["ids"]))
    require(all(keys[k][1] == q["answer"] for k, q in zip(selection["ids"], expected, strict=True)))


def verify_journeys(view, ids):
    trials, paths = view["tasks"]["trials"], view["journeys"]
    require(len(trials) == len(paths) == len(ids))
    for i, (trial, path, key) in enumerate(zip(trials, paths, ids, strict=True), 1):
        require(trial["question"] == key and path["trial"] == path["number"] == i
                and path["attempt"] == trial["attempt"] == 1 and path["guidance"] == "adapter"
                and path["condition"] == trial["condition"] == "fetch-guided"
                and isinstance(path["calls"], list))


def evidence_digest(row):
    payload = [row["view"]["journeys"], row["requests"]]
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def expected_guide(guide):
    if guide == "brief":
        return "procurement-scopes-brief-v1"
    return "procurement-scopes-v2" if guide else None


def treatment(root):
    if root in LENGTH_ROOTS.values():
        return False, "brief" if root == LENGTH_ROOTS["brief"] else True
    family = TRANSFER_ROOTS if root in TRANSFER_ROOTS.values() else SCOPE_ROOTS
    execute = root in (VERIFIED_ROOT, family["original"], family["clear"])
    guide = root in (family["guide"], family["clear"])
    return execute, guide


def verify_run(site, case, name, approval, marker, *, root=None):
    root = root or ROOT
    if root in LENGTH_ROOTS.values():
        require(marker.get("study") == "procurement-brief-v1/"+root.name)
    require(marker["approval"] == approval)
    result = marker["result"]
    key = result["id"]
    require(re.fullmatch("[0-9a-f]{16}", key) and result["state"] == "finished")
    row = call(site, "show", key, root=root)["run"]
    require(row["id"] == key and row["kind"] == "agent" and row["platform"] == site
            and row["state"] == "finished" and row["complete"] is True)
    saved = json.loads(read_file(root/site, key+".json", 32_000_000))
    require(saved["nonce"] == approval[:32] and saved["id"] == key)
    selection = json.loads((root/f"{site}-{case}.json").read_text())
    ids = selection["ids"]
    expected = dict(source=selection["source"], selected=ids, model=MODELS[name], url=ORIGINS[site]+"/",
                    conditions=methods(case), attempts=1, guidance="adapter", budget=200, interval=0,
                    tokens=350000, seconds=1200, trace=False, baseline="", finding="")
    if root in (VERIFIED_ROOT, CONTROL_ROOT, *SCOPE_ROOTS.values(), *TRANSFER_STORES):
        require(marker["evidence"] == evidence_digest(row))
    execute, guide = treatment(root)
    require(row["view"]["tasks"].get("scope_guide") == expected_guide(guide))
    if guide:
        expected["scope_guide"] = guide
    if execute:
        expected["aggregates"] = True
        require(row["view"]["tasks"]["aggregate_tools"] == "procurement-v1"
                and row["view"]["tasks"]["aggregate_questions"] == ids)
    else:
        require("aggregate_tools" not in row["view"]["tasks"])
    require(row["settings"] == expected and result["run"]["id"] == key)
    require([q["id"] for q in row["view"]["questions"]] == ids and len(set(ids)) == len(questions(case)))
    trials = row["view"]["tasks"]["trials"]
    require(len(trials) == len(methods(case))*len(questions(case)) and
            {(t["question"], t["condition"], t["attempt"]) for t in trials} ==
            {(q, c, 1) for q in ids for c in methods(case)})
    if case in rounds.ALL_RUNS:
        verify_journeys(row["view"], ids)
    require(compact.summary(row)["methods"] == result["run"]["methods"])
    return row


def verify_revision(settings, parent):
    require(settings.get("parent") == parent and settings.get("sample") == 18
            and type(settings.get("sample_seed")) is int and settings["sample_seed"] == 1
            and settings.get("per_template") == 20)


def plan(site, case, name, rid, *, root=None):
    root = root or ROOT
    selection = json.loads((root/f"{site}-{case}.json").read_text())
    require(selection["table"] == rid)
    source = selection["source"]
    saved = call(site, "show", source, root=root)["run"]
    selected = [q for q in saved["view"]["questions"] if q["id"] in selection["ids"]]
    require([q["id"] for q in selected] == selection["ids"] and len(selected) == len(questions(case)))
    require((case in rounds.TRANSFER_RUNS) == (root in TRANSFER_STORES))
    fixtures = views.tables(case not in CASES)
    if case in rounds.TRANSFER_RUNS:
        original = json.loads((root/f"q-{site}.json").read_text())["data"]["id"]
        verify_revision(saved["settings"], original)
        fixtures = views.transfer_tables()
    elif case in rounds.ALL_RUNS:
        fixtures.update(views.tables())
        fixtures.update(views.annual_tables())
    for q, key, item in zip(selected, questions(case), entries(case, rid)["questions"], strict=True):
        table = fixtures[resource(case, key)]
        fields = q["fields"]
        require(fields["table_id"] == item["table"] and fields["table"] == fields["dataset"] == table.title
                and q["sentence"] == item["question"] and q["grading"]["mode"] == "supplied"
                and q["grading"]["rule"] == "number" and q["grading"]["source"] == item["source"])
    verify_keys(site, case, selection, root=root)
    model = MODELS[name]
    args = ["trials", source, "--agent-model", model, "--model", model]
    for method in methods(case):
        args.extend(["--condition", method])
    args.extend(["--guidance", "adapter", "--attempts", "1", "--budget", "200",
                 "--interval", "0", "--tokens", "350000", "--seconds", "1200"])
    for key in selection["ids"]:
        args.extend(["--select", key])
    execute, guide = treatment(root)
    if execute or guide:
        require(case in rounds.ALL_RUNS and set(selection["ids"]) <= set(saved["procurementIds"]))
    if guide:
        args.append("--brief-scope-guide" if guide == "brief" else "--scope-guide")
    if execute:
        args.append("--aggregates")
    preview = call(site, *args, "--dry-run", root=root)
    require(preview["targets"] == {ORIGINS[site]+"/": "127.0.0.1"} and preview["recipients"] == [model])
    require(preview["endpoint"] == "http://127.0.0.1:1234/v1" and len(preview["steps"]) == 1)
    step, bound = preview["steps"][0], preview["bounds"][0]
    require(step["conditions"] == methods(case) and step["aggregates"] is execute and step["evidence"] == "off")
    mode = step.get("scope_guide", False)
    require(type(mode) is type(guide) and mode == guide)
    require(bound.get("scope_guide") == expected_guide(guide))
    require(bound.get("aggregate_tools") == ("procurement-v1" if execute else None))
    require(not bound["trace"] and bound["trials"] == len(methods(case))*len(questions(case)) and bound["reply_tokens"] == 4096)
    return args, preview["approval"]


def preflight(site, tables, root):
    """Check every saved annual batch before starting missing ones."""
    for case, rid in bindings(tables).items():
        for name in MODELS:
            preview = plan(site, case, name, rid, root=root)
            if case in rounds.ALL_RUNS:
                check_batch(site, case, name, preview[1], root)


def check_batch(site, case, name, approval, root):
    path = root/f"{site}-{case}-{name}.json"
    if path.exists():
        verify_run(site, case, name, approval, json.loads(path.read_text()), root=root)
        return True
    if case in rounds.ALL_RUNS:
        # A worker alone cannot prove that its post-run source check succeeded.
        # Include workers launched before the local launch receipt was introduced.
        def orphan(file):
            worker = json.loads(read_file(root/site, file.name, 32_000_000))
            if worker.get("nonce") == approval[:32]:
                return True
            if worker.get("kind") != "agent":
                return False
            # A different CA or CLI version can change the approval of the same batch.
            selection = json.loads((root/f"{site}-{case}.json").read_text())
            settings = worker["settings"]
            return settings["source"] == selection["source"] and settings["model"] == MODELS[name]

        if path.with_suffix(".started").exists() or any(
                orphan(f) for f in (root/site).glob("*.json") if re.fullmatch("[0-9a-f]{16}", f.stem)):
            raise RuntimeError("Unverified prior batch. Preserve the study and use a fresh workspace.")
    return False


def run(site, case, name, tables, root=None):
    paired = len(tables) > len(CASES)
    annual = case in rounds.ALL_RUNS
    root = root or study_root(paired, annual)
    path = root/f"{site}-{case}-{name}.json"
    args, approval = plan(site, case, name, bindings(tables)[case], root=root)
    if check_batch(site, case, name, approval, root):
        return
    require(inspect(site, paired=paired, annual=annual, transfer=root in TRANSFER_STORES) == tables)
    if annual:
        save(path.with_suffix(".started"), dict(approval=approval))
    print(site, case, name, "starting", flush=True)
    result = call(site, *args, "--consent", approval, "--request-id", approval[:32], "--compact", root=root)
    require(inspect(site, paired=paired, annual=annual, transfer=root in TRANSFER_STORES) == tables)
    marker = dict(approval=approval, result=result)
    if root in LENGTH_ROOTS.values():
        marker["study"] = "procurement-brief-v1/"+root.name
    if root in (CONTROL_ROOT, VERIFIED_ROOT, *SCOPE_ROOTS.values(), *TRANSFER_STORES):
        marker["evidence"] = evidence_digest(call(site, "show", result["id"], root=root)["run"])
    verify_run(site, case, name, approval, marker, root=root)
    save(path, marker)
    print(site, case, name, result["state"], result["run"]["methods"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-local-models", action="store_true", help="Authorize both fixed local models after preview")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--annual", action="store_true", help="Three guided rounds including annual amendments")
    mode.add_argument("--compare-views", action="store_true", help="Fresh raw controls and paired derived views")
    opts = parser.parse_args()
    os.umask(0o077)
    root = study_root(opts.compare_views, opts.annual)
    root.mkdir(parents=True, exist_ok=True)
    tables = {site: prepare(site, paired=opts.compare_views, annual=opts.annual) for site in ORIGINS}
    for site in tables:
        preflight(site, tables[site], root)
    count = sum(len(methods(case))*len(questions(case)) for case in bindings(tables["dkan"]))
    print("Previewed", count*len(MODELS)*len(ORIGINS), "trials · 2 local portals · Gemma 4 E2B and GPT-OSS 20B",
          "· three guided rounds" if opts.annual else "· direct and guided", flush=True)
    if not opts.run_local_models:
        return
    with ThreadPoolExecutor(max_workers=2) as pool:
        if opts.annual:
            for case, (ledger, n) in rounds.RUNS.items():
                models = list(MODELS)
                if (ledger == "maple") == (n % 2 == 1):
                    models.reverse()
                for name in models:
                    jobs = [pool.submit(run, site, case, name, mapping) for site, mapping in tables.items()]
                    for job in jobs:
                        job.result()
            return
        for ledger, order in (("cedar", ("gemma", "oss")), ("maple", ("oss", "gemma"))):
            batches = [(ledger, model) for model in order]
            if opts.compare_views:
                # Reverse the representation order within each model on the second ledger.
                batches = [(ledger+suffix, model) for model in order for suffix in
                           (("", "-views") if model == order[0] else ("-views", ""))]
            for case, name in batches:
                jobs = [pool.submit(run, site, case, name, mapping) for site, mapping in tables.items()]
                for job in jobs:
                    job.result()


if __name__ == "__main__":
    main()

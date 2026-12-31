"""Procurement fixture validation and evidence checks for completed studies."""
import hashlib
import json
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


def call(site, *args, root=None):
    root = root or ROOT
    cmd = [sys.executable, "-m", "opendata_agent_check", "workspace", "--workspace", root/site,
           "--local", ORIGINS[site]+"=127.0.0.1", "--ca-file", CA, *args]
    p = subprocess.run(cmd, text=True, capture_output=True, timeout=1300)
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


def verify_keys(site, case, selection, *, root=None):
    root = root or ROOT
    # The report preview validates the saved revision. Also check the private values, which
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


def review_approval(site, case, name, rid, *, root):
    """Recompute the fetch-only approval for comparison with a saved marker."""
    require(root in (ROOT, VIEW_ROOT, ANNUAL_ROOT) and case not in rounds.TRANSFER_RUNS)
    selection = json.loads((root/f"{site}-{case}.json").read_text())
    require(selection["table"] == rid)
    source = selection["source"]
    saved = call(site, "show", source, root=root)["run"]
    selected = [q for q in saved["view"]["questions"] if q["id"] in selection["ids"]]
    require([q["id"] for q in selected] == selection["ids"] and len(selected) == len(questions(case)))
    fixtures = views.tables(case not in CASES)
    if case in rounds.ALL_RUNS:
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
    preview = call(site, *args, "--dry-run", root=root)
    require(preview["targets"] == {ORIGINS[site]+"/": "127.0.0.1"} and preview["recipients"] == [model])
    require(preview["endpoint"] == "http://127.0.0.1:1234/v1" and len(preview["steps"]) == 1)
    step, bound = preview["steps"][0], preview["bounds"][0]
    require(step["conditions"] == methods(case) and step["aggregates"] is False and step["evidence"] == "off")
    require(step.get("scope_guide", False) is False and bound.get("scope_guide") is None and bound.get("aggregate_tools") is None)
    require(not bound["trace"] and bound["trials"] == len(methods(case))*len(questions(case)) and bound["reply_tokens"] == 4096)
    return preview["approval"]

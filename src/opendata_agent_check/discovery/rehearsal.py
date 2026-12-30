"""Create a new, offline Discovery workspace with scripted positive and negative controls."""
import argparse
import hashlib
import json
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from ..aggregates import ORIGINS
from ..fetcher import ModelHop
from ..redact import Redactor
from ..workspace import discovery, engine
from . import discovery_api as api, run_discovery as study

MODEL = "offline-grant-rehearsal"


class Fixture:
    """In-memory native responses. Nothing here can resolve an address or send a request."""

    def __init__(self, site, case, channel):
        self.platform, self.case, self.base = site, case, ORIGINS[site]
        self.fetcher = SimpleNamespace(redactor=Redactor(), allow_private=True, model_channel=lambda: channel)

    def url(self, path, args):
        return path, args

    def get(self, url, **kwargs):
        path, args = url
        body = json.dumps(self.document(path, args)).encode()
        response = SimpleNamespace(status=200, truncated=False, undecoded=False, body=body)
        return SimpleNamespace(outcome="fetched", response=response)

    def document(self, path, args):
        site, case = self.platform, self.case
        key, rid = api.dataset(site, case), study.table(site, case)
        if path == "/api/1/search":
            return dict(results={"dkan_dataset/"+key: {"identifier": key}})
        if path == api.DK+key:
            return dict(identifier=key, distribution=[dict(identifier=rid, format="CSV")])
        if path in (api.CK+"package_search", api.CK+"package_show"):
            item = dict(name=key, resources=[dict(id=rid, datastore_active=True)])
            return dict(success=True, result=dict(results=[item]) if path.endswith("search") else item)
        offset, limit = args["offset"], args["limit"]
        filters = {}
        if "filters" in args:
            filters = json.loads(args["filters"])
        conditions = []
        for i in range(2):
            prefix = f"conditions[{i}]"
            if prefix+"[property]" in args:
                k = args[prefix+"[property]"]
                value = args[prefix+"[value]"]
                filters[k] = int(value) if k == "fiscal_year" else value
                conditions.append(dict(property=k, operator="=", value=value))
        all_rows = [row for row in study.generate(case) if all(row[k] == v for k,v in filters.items())]
        rows = all_rows[offset:offset+limit]
        if site == "ckan":
            return dict(success=True, result=dict(resource_id=rid, total_was_estimated=False, filters=filters,
                        fields=[dict(id=k) for k in ["_id", *api.FIELDS]], records=rows,
                        total=len(all_rows), limit=limit, offset=offset))
        query = dict(resources=[dict(id=rid, alias="t")], count=True, conditions=conditions, properties=list(api.FIELDS),
                     limit=limit, offset=offset)
        values = [{k: "" if v is None else str(v) for k,v in r.items()} for r in rows]
        return dict(query=query, schema={rid: {}}, results=values, count=len(all_rows))


class Script:
    def __init__(self, turns):
        self.turns = iter(turns)

    def holds_key(self, value):
        return False

    def post(self, body, until=None):
        turn = next(self.turns)
        if isinstance(turn, str):
            message = dict(content=turn)
        else:
            message = dict(content=None, tool_calls=[
                dict(id=f"script{i}", type="function", function=dict(name=name, arguments=json.dumps(args)))
                for i, (name, args) in enumerate(turn)])
        doc = dict(model=MODEL, choices=[dict(message=message,
                   finish_reason="stop" if message["content"] else "tool_calls")],
                   usage=dict(prompt_tokens=10, completion_tokens=5))
        return ModelHop("answered", status=200, body=json.dumps(doc).encode(), sent=True)


def script(site, case, scenario):
    ck = site == "ckan"
    key, rid = api.dataset(site, case), study.table(site, case)
    search = (api.CK+"package_search?q=" if ck else "/api/1/search?fulltext=")+key
    table = api.CK+"package_show?id="+key if ck else api.DK+key+"?show-reference-ids=1"
    page = api.CK+"datastore_search?resource_id="+rid+"&" if ck else api.STORE+rid+"?"
    def fetch(url):
        return "fetch", dict(url=url)
    def pages(*offsets):
        return [fetch(page+f"limit=100&offset={n}") for n in offsets]
    target = study.summarize(study.generate(case))
    group = (target["duplicate_amounts"] or [dict(amount=None, award_ids=[])])[0]
    count = target["award_count"]
    evidence = dict(award_count=count, distinct_amounts=target["distinct_amounts"], **group)
    calc = dict(operation="count_distinct", field="award_id", predicted=count)
    good = json.dumps(dict(evidence=evidence, calculation=calc))
    bad = json.dumps(dict(evidence=evidence, calculation=dict(calc, field="amount")))
    start = [[fetch(search)], [fetch(table)]]
    scope = ('&filters={"currency":"USD","fiscal_year":2025}' if ck else
             '&conditions[0][property]=currency&conditions[0][value]=USD'
             '&conditions[1][property]=fiscal_year&conditions[1][value]=2025')
    options = {
        "filtered": [[fetch(page+f"limit=100&offset={n}"+scope)] for n in (0, 100)],
        "invalid": [[fetch(page+"limit=100"+scope.replace("USD", "CAD"))]],
        "cut": [pages(202) for _ in range(5)] + [pages(0, 100)],
        "none": [], "overlap": [pages(0, 50)], "empty": [pages(202)],
        "complete": [pages(0), pages(100), pages(200)],
        "cost": [pages(0), pages(0), pages(100), pages(200)],
        "repair": [pages(0), good, pages(100, 200)],
        "wrong": [pages(0, 100), pages(200), bad, bad],
        "summary": [[("duplicate_amounts", dict(table_id=rid))]],
    }
    return start + options[scenario] + [good, good]


class OfflineTools(study.Tools):
    def __init__(self, adapter, case, arm):
        self.adapter, self.case, self.arm = adapter, case, arm
        self.log = study.Journey(adapter.fetcher.redactor, case)
        self.rows, self.gets = study.generate(case), 0


def cell(job, scenario):
    site, case = job["site"], job["case"]
    adapter = Fixture(site, case, Script(script(site, case, scenario)))
    tools = OfflineTools(adapter, case, job["arm"])
    raw = study._solve(job, tools, MODEL, time.monotonic())
    raw["seconds"] = 0
    return discovery.project(raw, job, 1)


def scenario_for(name, job):
    if name == "suite":
        arm = job["arm"]
        if arm == "native":
            return "none"
        if arm == "optimized":
            return "summary"
        if arm == "continuation":
            return "wrong" if job["case"] == "unique" else "complete"
        return dict(triple="overlap", groups="empty", missing="repair", copies="wrong").get(job["case"], "complete")
    return "cost" if name == "extra" else "complete"


def record(name, sites):
    arms = list(discovery.ARMS) if name == "suite" else ["guided"]
    settings = discovery.settings([MODEL], sites, list(study.CASES), arms, 1, 60 if name == "limits" else 120)
    jobs = list(discovery.jobs(settings))
    if name == "partial":
        jobs = [job for job in jobs if job["case"] != "mixed"]
    rows = [cell(job, scenario_for(name, job)) for job in jobs]
    code = hashlib.sha256(json.dumps([name, sites]).encode()).hexdigest()
    r = dict(kind="discovery", id=code[:16], nonce=code[:32], seq=1, imported=True,
             label="Scripted grants · "+name, started="", elapsed=0, settings=settings,
             state="interrupted" if name == "partial" else "finished", view=discovery.snapshot(settings, rows, []))
    discovery.restore(r)
    return r


def build(directory):
    directory.mkdir(mode=0o700)
    index = {}
    for site in ("dkan", "ckan"):
        index[site] = {}
        for name in ("suite", "control", "repeat", "extra", "limits", "partial"):
            r = record(name, [site])
            engine.save(directory/(r["id"]+".json"), r)
            index[site][name] = r["id"]
    return index


def verify(directory, index):
    """Compare a fresh independent build and check the predeclared decision controls."""
    from ..workspace import api as actions, grant_review
    from ..workspace.grant_comparison import comparisons

    def check(condition):
        if not condition:
            raise ValueError("Scripted evidence regression. Inspect the new workspace privately.")

    with TemporaryDirectory() as tmp:
        repeat = Path(tmp)/"repeat"
        check(build(repeat) == index)
        for site, ids in index.items():
            runs = {}
            for name, key in ids.items():
                filename = key+".json"
                raw = (directory/filename).read_bytes()
                check(raw == (repeat/filename).read_bytes())
                r = json.loads(raw)
                discovery.restore(r)
                runs[name] = actions.public(r)
            suite = runs["suite"]["evidenceReview"]
            check(suite["counts"]["measured"] == 24 and suite["counts"]["summary"] == 6)
            check([(g["gained"], g["lost"], g["decision"]) for g in suite["contrasts"]] ==
                  [(3,0,"gain"), (3,1,"loss"), (3,0,"gain")])
            job = dict(model=MODEL, site=site, case="mixed", arm="guided")
            scoped = cell(job, "filtered")
            coverage = grant_review.trial(scoped, "")["coverage"]
            check(scoped["passed"] and scoped["filtered"] and coverage["covered"] == 198 and not coverage["outside"])
            denied = cell(job, "invalid")
            check(denied["refused"] == 1 and denied["gets"] == 2 and not denied["passed"])
            check(suite["counts"]["diagnoses"] == dict(no_data=6, supported=13, calculation=2,
                                                        recovered=1, empty=1, overlap=1))
            for name, decision, eligible in (("repeat","retain",6), ("extra","cost",6),
                                             ("limits","hold",0), ("partial","hold",5)):
                current = runs[name]
                group, = comparisons(current, current["evidenceReview"], runs["control"])
                check((group["site"], group["decision"], group["measured"]) == (site, decision, eligible))
                check(group["bounds"] == {"partial": [-1,0], "limits": [-6,6]}.get(name, [0,0]))
            excluded = comparisons(runs["limits"], runs["limits"]["evidenceReview"], runs["suite"])
            # Reverse the direction to expose a known pass lost under different limits.
            lost = comparisons(runs["suite"], suite, runs["limits"])
            guided, = [g for g in lost if g["left"] == "guided"]
            check(guided["excludedLosses"] == 3 and guided["decision"] == "loss" and not guided["measured"])
            check(all(g["decision"] == "hold" for g in excluded))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true", help="Verify a second build and all decision controls.")
    args = parser.parse_args()
    try:
        ids = build(args.directory)
        if args.check:
            verify(args.directory, ids)
        print(json.dumps(ids, indent=2))
    except FileExistsError:
        parser.error("Choose a new directory. Existing workspaces are never replaced.")
    except (OSError, ValueError):
        parser.error("Cannot create or verify rehearsal. Check the parent directory and use a fresh destination.")

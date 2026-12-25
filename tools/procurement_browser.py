"""A read-only, link-following view of the two registered local procurement portals.

Links are capabilities within one trial. No model string becomes a network target.
The catalogue, descriptions and rows come from the sites. PortalScope adds operations.
"""
from dataclasses import dataclass
from functools import lru_cache
import json

from opendata_agent_check.aggregates import ORIGINS, read, require
from opendata_agent_check.tasks import grader, shown, solver
from opendata_agent_check.workspace import procurement as calc
from tools import procurement_views as views
from tools.verified_procurement_results import oracle

ARMS = ("rows", "linked", "inline")


@lru_cache
def tables():
    return views.tables() | views.tables(True) | views.annual_tables() | views.transfer_tables()


def identity(site, name):
    rid, = [r for r, (label, _) in calc.TABLES[site].items() if label == name]
    slug = tables()[name].slug
    handle = "dataset-"+slug if site == "dkan" else slug
    return handle, calc.TABLES[site][rid][1], rid


def catalogue(adapter):
    got = adapter.enumerate()
    require(got.ok and not got.value.truncated and not got.value.skipped)
    names = {identity(adapter.platform, n)[0]: n for n in tables()}
    require(len(names) == len(tables()) == 16 and names.keys() <= set(got.value.handles))
    return {h: names[h] for h in sorted(names)}


def metadata(adapter, name, until):
    site = adapter.platform
    handle, key, rid = identity(site, name)
    table = tables()[name]
    dkan = site == "dkan"
    url = (adapter.url("/api/1/metastore/schemas/dataset/items/"+handle, {"show-reference-ids": ""})
           if dkan else adapter.url("/api/3/action/package_show", {"id": handle}))
    doc = read(adapter, url, "procurement-source", task=True, until=until)
    if dkan:
        require(doc["identifier"] == key == handle and doc["accessLevel"] == "public")
        resource, = doc["distribution"]
        require(resource["identifier"] == rid)
        description = doc["description"]
    else:
        require(doc["success"] is True)
        doc = doc["result"]
        require(doc["id"] == key and doc["name"] == handle and doc["private"] is False and doc["state"] == "active")
        resource, = doc["resources"]
        require(resource["id"] == rid and resource["datastore_active"] is True)
        description = doc["notes"]
    require(doc["title"] == table.title and description == table.description)
    return dict(title=table.title, description=table.description)


def kind(name):
    return name.partition("-")[2] or "raw"


def choices(name):
    return [(s, op) for s in calc.SCOPES[kind(name)] for op in ("count", "sum") if calc.allowed(kind(name), s, op)]


def verified(adapter, name, until):
    rid = identity(adapter.platform, name)[2]
    rows = calc.read(adapter, rid, until, "task-fetch")
    # Every projection uses the same ordering even if a datastore changes its query plan.
    require(calc.source_hash(rows) == calc.source_hash(tables()[name].records))
    return sorted(rows, key=lambda row: row[next(iter(tables()[name].notes))])


def receipt(name, rows, scope, operation):
    result = calc.calculate(kind(name), rows, scope, operation)
    require(result == oracle(name.split("-")[0], kind(name), scope, operation))
    return result


def admit(adapter, until):
    for name in catalogue(adapter).values():
        metadata(adapter, name, until)


def check_adapter(adapter):
    require(adapter.base == ORIGINS[adapter.platform] and adapter.fetcher.allow_private
            and adapter.fetcher.limits.max_redirects == 0 and not adapter.fetcher.portal_api_disallowed)
    require(any(e["purpose"] == "home" and e["status"] == 200 for e in adapter.fetcher.log.entries))


@dataclass(frozen=True)
class Page(solver.Result):
    event: dict = None
    links: dict = None


class Browser(solver.Tools):
    """One generic tool, with the same initial contract in every condition."""

    def __init__(self, adapter, arm):
        check_adapter(adapter)
        require(arm in ARMS)
        self.adapter, self.arm = adapter, arm
        self.links = {adapter.base: ("catalogue",), adapter.base+"/": ("catalogue",)}
        self.events = []
        self.refused = 0
        self.numeric = None

    @staticmethod
    def definitions():
        return [dict(name="read", description="Read the portal URL or follow an exact link from an earlier "
                     "result. Returns a compact read-only catalogue view. Use only returned links.",
                     schema=dict(type="object", properties={"url": {"type": "string"}},
                                 required=["url"], additionalProperties=False))]

    def run(self, name, arguments, until):
        address = arguments.get("url")
        if (name != "read" or set(arguments) != {"url"} or not isinstance(address, str)
                or address not in self.links):
            return solver.Result(refusal="Use the portal URL or copy an exact link from a previous result.")
        check_adapter(self.adapter)
        route = self.links[address]
        links = {}
        event = dict(kind=route[0])

        def link(url, *target):
            links[url] = target
            return url

        if route[0] == "catalogue":
            data = dict(datasets=[link("/dataset/"+h, "dataset", n) for h, n in catalogue(self.adapter).items()])
        else:
            action, source, *args = route
            event["source"] = source
            event["absolute"] = address.startswith(self.adapter.base+"/")
            if action == "dataset":
                data = metadata(self.adapter, source, until)
                data["rows"] = link("/rows/"+source, "rows", source)
                if self.arm == "linked":
                    data["PortalScope calculations"] = link("/operations/"+source, "directory", source)
            elif action == "directory":
                data = {}
            else:
                rows = verified(self.adapter, source, until)
                if action == "rows":
                    columns = list(tables()[source].notes)
                    data = dict(columns=columns, records=[[r[c] for c in columns] for r in rows])
                else:
                    require(action == "calculation")
                    event["receipt"] = receipt(source, rows, *args)
                    data = dict(computed_by="PortalScope", **{k:event["receipt"][k] for k in
                                                             ("scope", "operation", "result")})
            if action == "directory" or (action == "dataset" and self.arm == "inline"):
                data["PortalScope calculations"] = dict(
                    definitions=calc.glossary(kind(source)),
                    links=[link(f"/calculate/{source}/{scope}/{op}", "calculation", source, scope, op)
                           for scope, op in choices(source)])
        text = json.dumps(data, separators=(",", ":"))
        require(shown.preview(text, self.adapter.fetcher.redactor) == (text, len(text)))
        return Page(data=text, event=event, links=links)

    # Solver trace. A successful read is not delivery until the next provider request was written.
    def mark(self):
        return None

    def ran(self, turn, number, call, result, since):
        event = dict(result.event, turn=turn, delivered=False)
        self.events.append(event)
        return event, result.links

    def shown(self, pending):
        for event, links in pending:
            event["delivered"] = True
            self.links.update(links)
            # Exact absolute form of a delivered path only. Never parse or fetch a model URL.
            self.links.update({self.adapter.base+path: target for path,target in links.items()})

    def not_run(self, turn, number, state, *args):
        self.refused += state == "refused"

    def reply(self, turn, reply):
        pass

    def answer(self, answer):
        # Keep only a bounded, normalized integer for offline regrading. Never retain prose.
        clean = self.adapter.fetcher.redactor.text(answer, limit=1000)
        number = grader._exact(grader._digits(clean)) if clean == answer else None
        if number is not None and number.denominator == 1 and abs(number) < 10**10:
            self.numeric = int(number)

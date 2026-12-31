"""Create matched grant path recordings on two loopback test doubles. No provider."""

import argparse
import json
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

from opendata_agent_check import aggregates, netpolicy
from opendata_agent_check.adapters import ADAPTERS
from opendata_agent_check.adapters.aggregates import TABLES, operation_url, source_url
from opendata_agent_check.tasks import grouped, questions, runner, scripted
from tools import grant_paths as paths
from opendata_agent_check.tasks.fetchtool import FetchTools
from opendata_agent_check.tasks.solver import Result
from opendata_agent_check.redact import Redactor

from . import fixtures
from .ckan_guidance import sample
from .support import Portal
from .test_cli import run

NOTE = "Use the whole table for an aggregate operation."


def environment(platform, portal, base):
    table = TABLES[platform]
    adapter = ADAPTERS[platform](SimpleNamespace(origin=base, redactor=Redactor()))
    rows = sample()[0]
    reference = aggregates.reference([(r["award_id"], r["amount_usd"], r["award_type"]) for r in rows])
    if reference != paths.ANSWERS:
        raise ValueError("Changed synthetic grant answers")
    ckan = platform == "ckan"
    portal.routes.update((fixtures.ckan_routes if ckan else fixtures.dkan_routes)(base))
    urls = {op: operation_url(adapter, op) for op in paths.ANSWERS}
    urls["page"] = source_url(adapter, 0)
    urls["metadata"] = (base + "/api/3/action/package_show?id=grant-awards-2025" if ckan else
                        base + "/api/1/metastore/schemas/dataset/items/grant-awards-2025")
    responses = {}
    for op, url in urls.items():
        if op == "metadata":
            doc = ({"success": True, "result": {"resources": [{"id": table}]}} if ckan else
                   {"distribution": [{"identifier": table}]})
        else:
            if op == "page":
                records, total = rows[:100], 202
            elif op == "distinct_count":
                records, total = [{"amount_usd": rows[0]["amount_usd"]}], 200
            elif op == "grouped_counts":
                records = [{"award_type": key, "metric": n} for key, n in reference[op].items()]
                total = 4
            else:
                records, total = [{"metric": reference[op]}], 202
            if ckan:
                result = dict(records=records)
                if op in ("page", "distinct_count"):
                    result.update(resource_id=table, total=total, total_was_estimated=False, distinct=op != "page")
                else:
                    result["sql"] = paths.sql_text(op)
                doc = dict(success=True, result=result)
            else:
                query = {}
                if op == "distinct_count":
                    query = {"groupings": ["amount_usd"], "properties": ["amount_usd"]}
                elif op != "page":
                    grouping = ["award_type"] if op == "grouped_counts" else []
                    expression = dict(operator=paths.OPERATORS[op], operands=["award_id" if grouping else "amount_usd"])
                    query = dict(groupings=grouping, properties=grouping + [dict(alias="metric", expression=expression)])
                doc = dict(results=records, count=total, schema={table: {}}, query=query)
            if op == "page":
                doc = dict(guidance=NOTE, **doc)
        responses[url[len(base):]] = json.dumps(doc).encode()

    def serve(handler):
        data = responses.get(handler.path)
        fixtures.send(handler, 200 if data else 400, data or b"{}", "application/json")

    for url in urls.values():
        portal.routes[urlsplit(url).path] = serve
    return urls


class Offered(FetchTools):
    """Only the scripted experiment has these six fixture tools."""

    def definitions(self):
        return super().definitions() + [dict(name=name, description=op, schema={"type": "object"})
                                        for name, op in paths.NAMES.items()]

    def run(self, name, arguments, until):
        if name == "fetch":
            return super().run(name, arguments, until)
        op = paths.NAMES[name]
        adapter = self._adapter
        field = "award_type" if op == "grouped_counts" else "amount_usd"
        if arguments != dict(field=field, table_id=TABLES[adapter.platform]):
            return Result(refusal="Wrong field or table.")
        result = super().run("fetch", {"url": operation_url(adapter, op)}, until)
        if result.error or result.stop or result.refusal:
            return result
        value = aggregates.observed(adapter.platform, op, json.loads(result.data), paths.AMOUNTS)
        if op == "average":
            value = float(value)
        return Result(data=json.dumps({"field": field, name: value}))


def policy(platform, urls, answer_format="line"):
    def fetch(key):
        return {"calls": [{"name": "fetch", "arguments": {"url": urls[key]}}]}

    def tool(op):
        name = next(k for k, v in paths.NAMES.items() if v == op)
        field = "award_type" if op == "grouped_counts" else "amount_usd"
        return {"calls": [{"name": name, "arguments": {"table_id": TABLES[platform], "field": field}}]}

    entries, branches = [], {}
    for op, supplied in [(name, True) for name in paths.ANSWERS] + [("maximum", False)]:
        entry = paths.question(platform, op, supplied)
        entries.append(entry)
        key = questions._hand(entry).ask_id
        answer = {"answer": str(entry["answer"])}
        if op == "grouped_counts" and answer_format == "json":
            key = grouped.configure([questions._hand(entry)], platform, answer_format)[0].ask_id
            answer = {"text": json.dumps(paths.GROUPS)}
        start = [] if supplied else [fetch("metadata")]
        branches[key] = dict(native=start + [fetch(op), answer], guided=start + [fetch("page"), fetch(op), answer],
                             tools=start + ([tool("sum")] if op == "average" else []) + [tool(op), answer])
        if op == "minimum":
            branches[key]["tools"][-1] = {"error": "network"}  # sent but no reply
    return entries, branches


def record(root, platform, answer_format="line"):
    root.mkdir()
    with closing(Portal(tls=False)) as portal:
        base = f"http://127.0.0.1:{portal.port}"
        urls = environment(platform, portal, base)
        entries, branches = policy(platform, urls, answer_format)
        files = {"questions": dict(format=questions.FORMAT, portal=dict(origin=base, platform=platform), questions=entries),
                 "script": dict(format=scripted.FORMAT, notes=branches), "tracking": dict(source="table", phrase=NOTE),
                 "data": dict(table_id=TABLES[platform])}
        for name, doc in files.items():
            (root / name).write_text(json.dumps(doc), encoding="utf-8")
        original = scripted.Scripted.complete

        def begin(self, key, condition, attempt):
            self.branch = branches[key], condition

        def complete(self, system, messages, tools, *args, **kwargs):
            if len(messages) == 1:
                options, condition = self.branch
                setup = "tools" if len(tools) > 1 else "guided" if condition == "fetch-guided" else "native"
                self._left = list(options[setup])
            return original(self, system, messages, tools, *args, **kwargs)

        runs = {}
        for setup in paths.SETUPS:
            runs[setup] = root / setup
            args = ["tasks", base, "--allow-private", "--platform", platform, "--interval", "0",
                    "--conditions", "fetch" if setup == "native" else "fetch-guided", "--provider", "scripted",
                    "--questions", str(root / "questions"), "--model", str(root / "script"), "--trace",
                    "--track-data", str(root / "data"), "--out", str(runs[setup])]
            args.extend(["--answer-format", answer_format])
            if setup != "native":
                args.extend(["--track-guidance", str(root / "tracking")])
            with patch.object(netpolicy, "system_resolver", lambda host, port: ["127.0.0.1"]), \
                    patch.object(scripted.Scripted, "trial", begin), patch.object(scripted.Scripted, "complete", complete), \
                    patch.object(runner, "FetchTools", Offered if setup == "tools" else FetchTools):
                code, _, err = run(args)
            if code == 2 or err:
                raise ValueError("Could not record the scripted grant fixture")
    return runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    root = parser.parse_args().out
    root.mkdir(mode=0o700)
    for platform in TABLES:
        runs = record(root / platform, platform)
        report = paths.analyze(runs)
        print(paths.render(report))
        (root / f"{platform}.json").write_text(paths.render(report, True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

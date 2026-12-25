"""One offline publisher exercise. No workspace IDs, request grants or model calls."""

from html import escape

from .. import __version__
from ..adapters.dkan import DkanAdapter
from ..checks.access import api_link
from ..fetcher import Fetcher, FetchResult, Response
from ..model import Query, ResourceRef
from ..results import Results
from ..run import Run
from .engine import Problem

HOME = "https://grants.invalid/"
LINK = '<link rel="service-desc" href="/api/1">'
RESOURCE = ResourceRef("community-grants", "grants", 0)
STAGES = ("before", "after")
# The published count is deliberately independent of the reference rows.
TABLE = b'{"count":3,"results":[{"award":"A01"},{"award":"A02"},{"award":"A03"}]}'
QUERY = HOME + "api/1/datastore/query/community-grants?limit=5&offset=0&count=true&results=true&schema=true&keys=true"


class _Portal(Fetcher):
    """Fixed responses in memory. Never delegate a miss to the network."""

    def __init__(self, link):
        super().__init__(HOME)
        self.homepage = f"<!doctype html><title>Community grants</title>{link}"

    def fetch(self, url, *, purpose, **kwargs):
        if (purpose, url) == ("home", HOME):
            mime, body = "text/html", self.homepage.encode()
        elif (purpose, url) == ("datastore-query", QUERY):
            mime, body = "application/json", TABLE
        else:
            raise Problem("Unexpected example request.")
        return FetchResult("fetched", Response(url, 200, {"content-type": mime}, body, False))


def _check(link):
    site = _Portal(link)
    results = Results(site, target=HOME)
    api_link(Run(site, results, HOME), site.fetch(HOME, purpose="home"))
    findings = results.document()["findings"]
    if len(findings) != 1 or findings[0]["id"] != "access.api-link":
        raise Problem("The example must check one API link finding.")
    finding = findings[0]
    evidence = finding["evidence"]
    expected = ("pass", 1, "service-desc", "/api/1") if link else ("fail", 0, None, None)
    observed = (finding["status"], evidence.get("links"), evidence.get("first_relation"), evidence.get("first_target"))
    if observed != expected or type(evidence.get("links")) is not int:
        raise Problem("The example link evidence does not match the simulated homepage.")
    answer = DkanAdapter(site).query(Query(RESOURCE))
    if not answer.ok or answer.value.total is None:
        raise Problem("The example table could not be read.")
    rows = answer.value.rows
    if tuple(row.get("award") for row in rows) != ("A01", "A02", "A03"):
        raise Problem("The example selection changed.")
    # The script starts at the known table. It never uses the discovery link.
    return dict(status=finding["status"], evidence=finding["evidence"], summary=finding["summary"],
                count=answer.value.total, expected=len(rows), correct=answer.value.total == len(rows))


def starter(stage="after"):
    if stage not in STAGES:
        raise Problem("Choose before or after for the synthetic example.")
    data = dict(version=__version__, synthetic=True, stage=stage, platform="DKAN", resource=RESOURCE.key,
                check="access.api-link", change=LINK, before=_check(""),
                question="How many grants are in this table?",
                caution="The link destination was not tested. The script already knows the table address. No AI model ran. "
                        "This check cannot establish whether agent accuracy improved.")
    if stage == "after":
        data["after"] = _check(LINK)
        if not (data["before"]["correct"] and data["after"]["correct"]
                and data["before"]["count"] == data["after"]["count"] and data["after"]["status"] == "pass"):
            raise Problem("The simulated change did not produce the expected comparison.")
        data["html"] = _report(data)
    return data


def _report(data):
    first, last = data["before"], data["after"]

    def count(row):
        return f'{escape(str(row["count"]))} ({"correct" if row["correct"] else "incorrect"})'

    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>PortalScope · Synthetic example · API discovery</title>
<style>
body{{margin:5vh auto;padding:0 5%;max-width:46rem;font:1rem/1.55 system-ui;color:#15283c}}
header{{border-top:5px solid #15736a;padding-top:1rem;color:#11675e;font-weight:700}}
h1{{font:2.2rem/1.15 Georgia,serif}}h2{{font-size:1.15rem;margin-top:1.6rem}}
code{{overflow-wrap:anywhere}}table{{width:100%;border-collapse:collapse;text-align:left}}
th,td{{padding:.6rem .3rem;border-bottom:1px solid #bac9d3}}aside{{border-left:4px solid #15736a;padding-left:1rem}}
@media(max-width:480px){{table{{font-size:.83rem}}}}@media print{{body{{margin:0;font-size:11pt}}}}
</style>
<header>PortalScope {escape(data["version"])} · Synthetic example · DKAN</header>
<h1>Does the homepage link to the API description?</h1>
<p>Simulated homepage change for Community grants. One readiness check and one scripted question.
No live site was contacted or edited.</p>
<code>{escape(data["change"])}</code>
<h2>Before and after · <code>{escape(data["check"])}</code></h2>
<table><thead><tr><th>Evidence</th><th>Before</th><th>After</th></tr></thead>
<tbody><tr><th scope="row">API discovery link</th><td>{escape(first["status"])}</td><td>{escape(last["status"])}</td></tr>
<tr><th scope="row">Links found</th><td>{first["evidence"]["links"]}</td><td>{last["evidence"]["links"]}</td></tr>
<tr><th scope="row">Scripted grant count</th><td>{count(first)}</td><td>{count(last)}</td></tr></tbody></table>
<p>{escape(data["question"])} The reference is {first["expected"]} listed awards
in <code>{escape(data["resource"])}</code>.</p>
<h2>What changed?</h2><p>{escape(last["summary"])}</p>
<aside>{escape(data["caution"])}</aside>
<h2>On your portal</h2><p>Inspect the API discovery link finding. Verify the destination before making any
change in your CMS. Repeat the check with the same selection and test agent answers separately.</p></html>
"""

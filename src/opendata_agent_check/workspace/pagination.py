"""Optional next-page instructions derived from the current returned page only."""
from dataclasses import replace

from ..tasks import mcp_visibility, mcptool, runner, solver
from ..tasks.model import Call

FIXED = ("fixed", "fixed-retain")
VERSION = "next-offset-v1"
RETAIN = "running-extreme-v1"
COUNT = "mcp-count-v1"
MINIMAL = "mcp-count-minimal-v1"


def count_version(mode):
    if mode == "minimal":
        return MINIMAL
    if mode is True:
        return COUNT
    if mode is False:
        return None
    raise ValueError("Unknown count guidance")


def version(mode):
    if mode in FIXED:
        return "fixed-pages-v1" if mode == "fixed" else "fixed-pages-retain-v1"
    if mode is True:
        return VERSION
    if mode == "retain":
        return RETAIN
    if mode is False:
        return None
    raise ValueError("Unknown page guidance")


class CountTools(solver.Tools):
    """Only replace the local descriptions of already granted row tools."""
    def __init__(self, tools):
        self.tools = tools

    def definitions(self):
        menu = self.tools.definitions()
        out = []
        for tool in menu:
            if tool["name"] == "query_rows":
                fields = tool["schema"]["properties"]
                tip = " Use limit=1." if "limit" in fields else ""
                if "columns" in fields:
                    tip += " Omit columns."
                tool = dict(tool, description="For a table count, use query_rows with the table resource ID."
                            + tip + " Use the reported total if present. Page length is not a total.")
            elif tool["name"] == "sample_rows":
                tool = dict(tool, description="Preview a few example rows. A sample cannot establish a table count.")
            out.append(tool)
        return out

    def run(self, name, arguments, until):
        return self.tools.run(name, arguments, until)


class MinimalCountTools(CountTools):
    """Narrow the schema after writing the original descriptions, and enforce it locally."""
    def definitions(self):
        menu = super().definitions()
        for tool in menu:
            if tool["name"] == "query_rows":
                shape = tool["schema"]
                fields = {k: v for k, v in shape["properties"].items() if k != "columns"}
                tool["schema"] = dict(shape, properties=fields)
        return menu

    def run(self, name, arguments, until):
        if name == "query_rows" and "columns" in arguments:
            return solver.Result(refusal=mcptool.BAD)
        return super().run(name, arguments, until)


class CountRun(runner.TaskRun):
    wrapper = CountTools

    def _trial_tools(self, question, condition):
        base = super()._trial_tools(question, condition)
        return self.wrapper(base) if condition == "mcp" and question.template == "row-count" else base


class MinimalCountRun(CountRun):
    wrapper = MinimalCountTools


def next_page(name, facts):
    """Advance by intact returned rows. These local profiles default to offset zero."""
    if name not in ("fetch", "query_rows") or not facts:
        return "unmeasured", None
    if name == "fetch":
        if facts.get("state") != "measured" or facts.get("scope") != "page":
            return "unmeasured", None
        if facts.get("total_status") != "reported" or not facts.get("total_kept"):
            return "no-total", None
        if facts.get("length") != facts.get("kept"):
            return "partial", None
    elif facts.get("partial") is not False:
        return "partial", None
    total, rows, start = facts.get("total"), facts.get("rows"), facts.get("offset", 0)
    if type(total) is not int or not 0 < total <= 10**12:
        return "no-total", None
    if (type(rows) is not int or rows <= 0 or rows != facts.get("rows_kept")
            or type(start) is not int or start < 0 or start + rows > min(total, 1_000_000)):
        return "partial", None
    if start + rows == total:
        return "last", None
    return "next", start + rows


def instruction(name, offset, retain=False):
    if retain:
        action = "query_rows" if name == "query_rows" else "fetch"
        return (f" PortalScope pagination: Keep the running minimum or maximum across all pages."
                f" Next: {action} the same table with offset={offset}.")
    action = (f"Call query_rows again with the same resource and columns and offset={offset}."
              if name == "query_rows" else
              f"Fetch the same table again with offset={offset} in the URL. Replace any previous offset.")
    return f" PortalScope pagination: More rows are available. {action} Check all pages before answering."


class PageTools(solver.Tools):
    def __init__(self, tools, journey, retain=False):
        self.tools, self.journey, self.retain = tools, journey, retain

    def definitions(self):
        return self.tools.definitions()

    def run(self, name, arguments, until):
        j = self.journey
        since = j.mark()
        result = self.tools.run(name, arguments, until)
        if name not in ("fetch", "query_rows") or result.error or result.data is None:
            return result
        original = result
        reason, offset = "unmeasured", None
        try:
            requests = j.fetcher.log.entries[since:]
            entry = dict(trial=j.row["trial"], requests=[r["seq"] for r in requests])
            call = Call("", name, arguments)
            redactor = j.fetcher.redactor
            if name == "query_rows" and (arguments.get("resource") != j.tracker.table
                                         or set(arguments) - {"resource", "columns", "limit", "offset"}):
                facts = None
            elif name == "fetch":
                facts = j.tracker.observe(entry, call, result, requests, j.row["condition"], redactor)
            else:
                facts = mcp_visibility.observe(j.tracker, entry, call, result, requests, redactor, j.clean_session)
            reason, offset = next_page(name, facts)
            if offset is not None:
                note = result.note + instruction(name, offset, self.retain)
                if (redactor.secrets(str(offset)) != str(offset) or redactor.secrets(note) != note
                        or j.clean_session(note) != note or j.clean_session(str(offset)) != str(offset)):
                    reason, offset = "masked", None
                else:
                    result = replace(result, note=note)
        except (AttributeError, ValueError, KeyError, TypeError, RecursionError):
            reason, offset = "unmeasured", None
        # The solver passes this exact immutable result to Journey.ran before the next call.
        j.pending_page = (result, reason, offset, original)
        return result


class PageRun(runner.TaskRun):
    retain = False

    def _trial_tools(self, question, condition):
        return PageTools(super()._trial_tools(question, condition), self.trace, self.retain)


class RetainRun(PageRun):
    retain = True


def summary(record):
    """Count prepared hints, later replies and matching subsequent page requests."""
    if record["state"] != "finished" or not record["settings"].get("page_guidance"):
        return None
    try:
        view = record["view"]
        expected = version(record["settings"]["page_guidance"])
        if record["settings"]["page_guidance"] in FIXED or view["tasks"].get("page_guidance") != expected:
            return None
        prepared = delivered = followed = 0
        for j in view["journeys"]:
            if not j or j.get("cut"):
                continue
            pending = {}
            for c in j["calls"]:
                if c["state"] != "returned" or not c.get("data") or c["tool"] not in ("fetch", "query_rows"):
                    continue
                facts = c.get("coverage") if c["tool"] == "fetch" else c.get("mcp_page")
                if not facts or (c["tool"] == "fetch" and
                                 (facts.get("scope") != "page" or facts.get("state") != "measured")):
                    continue
                if c["tool"] == "query_rows" and c.get("resourceMatch") is not True:
                    continue
                start = facts.get("offset", 0)
                key = (c["tool"], start)
                if type(start) is int and key in pending and pending[key] < c["turn"] and facts.get("rows_kept", 0) > 0:
                    followed += 1
                    del pending[key]
                offset = next_page(c["tool"], facts)[1]
                if (offset is not None and type(c.get("nextOffset")) is int
                        and c["nextOffset"] == offset and c.get("pageStatus") == "next"):
                    prepared += 1
                    if c["shown"] is True and c["turn"] < j["turns"]:
                        delivered += 1
                        pending.setdefault((c["tool"], offset), c["turn"])
        return dict(version=expected, prepared=prepared, delivered=delivered, followed=followed)
    except (AttributeError, KeyError, TypeError, ValueError):
        return None

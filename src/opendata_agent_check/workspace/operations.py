"""Read-only grant operations for operator-registered local fixtures."""

import json

from .. import aggregates as native
from ..tasks import fetchtool, metrics, runner, shown, solver
from . import calculation
from .engine import Problem

VERSION = "grants-v1"
DUPLICATES = "duplicate_amounts"
OPERATIONS = {{"minimum": "min", "maximum": "max"}.get(op, op): op for op in native.OPERATIONS}
NAMES = ("row_count", *OPERATIONS)
FAILURE = "Could not verify the grant table. Check portal access, fixture data and request limits."


def metric_order(url, platform):
    """Only the registered local study requests specific aggregate fields."""
    if platform in native.TABLES and platform in native.ORIGINS and url == native.ORIGINS[platform] + "/":
        return {native.TABLES[platform]: ("amount_usd", "award_type")}
    return {}


def eligible(url, platform, question):
    fields = question["fields"]
    return (platform in native.TABLES and url == native.ORIGINS[platform] + "/"
            and fields.get("table_id") == native.TABLES[platform]
            and (question["template"] == "row-count" or
                 question["template"] in ("distinct-values", *metrics.NUMERIC) and fields.get("column") == "amount_usd"
                 or question["template"] == metrics.GROUPED and fields.get("column") == "award_type"))


def arguments(platform, name):
    values = {"table_id": native.TABLES[platform]}
    if name != "row_count":
        values["field"] = "award_type" if name == "grouped_counts" else "amount_usd"
    return values


def lookup_guide(platform):
    args = json.dumps(arguments(platform, DUPLICATES))
    return shown.GRANT_LOOKUP_GUIDE.format(arguments=args)


def portal_document(platform):
    """The complete, versioned fixture. Only this operation and these arguments are supported."""
    return ("# PortalScope synthetic grants · duplicate_amounts v1\n\n" + lookup_guide(platform) + "\n").encode()


def published_guide(adapter, until):
    url = adapter.base + "/llms.txt"
    result = adapter.get(url, purpose="llms-txt", task=True, until=until, max_bytes=2048, accept="text/plain")
    r = result.response
    if (result.outcome != "fetched" or not r or r.status != 200 or r.url != url or r.redirects
            or r.truncated or r.undecoded or r.body != portal_document(adapter.platform)):
        raise Problem("Could not verify the grant guide at /llms.txt. Check the fixture and portal access.")
    # Never interpolate response text, even when it appears to be a valid guide.
    return lookup_guide(adapter.platform)


FIELD_NOTE = "The obligated amount, in whole dollars."
DICTIONARY = "/api/1/metastore/schemas/data-dictionary/items/grant-awards-2025"
QUERY_PATH = "/api/1/datastore/query/{distributionId}"
API_SUMMARY = {"ckan": "Search a DataStore resource.", "dkan": "Query a single datastore resource with get"}


def native_note(platform):
    return FIELD_NOTE + " " + lookup_guide(platform)


def metadata_url(adapter, reference=False):
    if adapter.platform == "dkan":
        return adapter.url("/api/1" if reference else DICTIONARY)
    if reference:
        return adapter.url("/api/3/action/help_show", {"name": "datastore_search"})
    return adapter.url("/api/3/action/datastore_info", {"id": native.TABLES["ckan"]})


def native_field(doc, platform, search=False):
    """Resolve a single field only in a response for the registered table."""
    if platform == "dkan":
        native.require(doc.get("identifier") == "grant-awards-2025")
        fields = doc["data"]["fields"]
        key = "name"
    else:
        data = doc["result"]
        native.require(doc.get("success") is True)
        identifier = data["resource_id"] if search else data["meta"]["id"]
        native.require(identifier == native.TABLES["ckan"])
        fields, key = data["fields"], "id"
    native.require(isinstance(fields, list) and all(isinstance(v, dict) for v in fields))
    field, = [v for v in fields if v.get(key) == "amount_usd"]
    return field["description"] if platform == "dkan" else field["info"]["notes"]


def metadata_setup(adapter, until, source):
    """Recorded as setup, never as a model fetch. Do not promote arbitrary text to a tool."""
    platform = adapter.platform

    def read(reference=False):
        url = metadata_url(adapter, reference)
        result = adapter.get(url, purpose="grant-api" if reference else "grant-field",
                             task=True, until=until, marked=True, max_bytes=256 * 1024)
        r = result.response
        native.require(result.outcome == "fetched" and r and r.status == 200 and not r.redirects
                       and r.url == url and not r.truncated and not r.undecoded)
        return json.loads(r.body.decode("utf-8-sig"), object_pairs_hook=native.unique, parse_constant=native.number)

    try:
        note = native_field(read(), platform)
        enhanced = note == native_note(platform)
        native.require(enhanced or note == FIELD_NOTE)
        native.require(enhanced or source not in ("fieldnote", "operation"))
        if source == "reference":
            doc = read(True)
            if platform == "dkan":
                native.require(doc["openapi"].startswith("3."))
                summary = doc["paths"][QUERY_PATH]["get"]["summary"]
            else:
                native.require(doc.get("success") is True)
                summary = doc["result"].splitlines()[0]
            native.require(summary == API_SUMMARY[platform])
        return enhanced
    except (native.EvidenceError, KeyError, IndexError, ValueError, TypeError, AttributeError, RecursionError):
        raise Problem("Could not verify the native grant metadata. Check the field note, API and request limits.") from None


def field_preview(platform, url, clean, kept):
    """Only a complete, correctly placed note counts, even in a clipped preview."""
    origin = native.ORIGINS[platform]
    paths = ([DICTIONARY] if platform == "dkan" else
             ["/api/3/action/datastore_info", "/api/3/action/datastore_search"])
    path = url.split("?")[0]
    if path not in {origin + p for p in paths}:
        return None
    try:
        doc = json.loads(clean, object_pairs_hook=native.unique, parse_constant=native.number)
        note = native_field(doc, platform, path.endswith("/datastore_search"))
    except (native.EvidenceError, ValueError, TypeError, KeyError, AttributeError, IndexError, RecursionError):
        return "requested"
    if note != native_note(platform):
        return "ordinary" if note == FIELD_NOTE else "requested"
    literal = json.dumps(note, ensure_ascii=False)
    if clean.count(literal) != 1 or clean.count(FIELD_NOTE) != 1:
        return "requested"
    return "visible" if literal in clean[:kept] else "clipped"


def duplicate_summary(records):
    by_amount = {}
    for key, amount, *_ in sorted(records):
        by_amount.setdefault(amount, []).append(key)
    pairs = [{"amount_usd": v, "award_ids": ids} for v, ids in by_amount.items() if len(ids) > 1]
    return dict(rows=len(records), distinct_amounts=len(by_amount), duplicate_amounts=pairs)


class GrantTools(solver.Tools):
    """A fixed menu for eligible questions. Verification is separate from grading."""

    def __init__(self, adapter, fetch, datasets, until):
        self.adapter, self.fetch = adapter, fetch
        self.platform = adapter.platform
        self.identifiers = {native.TABLES[self.platform], *datasets}
        if adapter.base != native.ORIGINS[self.platform] or not adapter.fetcher.allow_private or self.blocked():
            raise Problem(FAILURE)
        try:
            records = native.verified_rows(adapter, task=True, until=until)
            self.expected = native.reference(records)
            self.records = tuple((key, amount) for key, amount, _ in records)
            self.amounts = {amount for _, amount in self.records}
        except native.EvidenceError:
            raise Problem(FAILURE) from None

    def blocked(self):
        return (self.adapter.fetcher.portal_api_disallowed
                or any(self.fetch.refused.holds(key) for key in self.identifiers))

    def definitions(self):
        return self.definitions_for(NAMES)

    def definitions_for(self, names):
        tools = self.fetch.definitions()
        for name in names:
            values = arguments(self.platform, name)
            properties = {k: {"type": "string", "enum": [v]} for k, v in values.items()}
            description = {DUPLICATES: "Find repeated amounts with matching award IDs, total rows and distinct amount count",
                           "row_count": "Count all rows, including repeated values",
                           "distinct_count": "Count different non-null values of the field",
                           "grouped_counts": "Count rows per category of the field"}.get(
                               name, "Calculate the " + name + " of the field")
            tools.append(dict(name=name, description=description + " across the entire grant table on the portal.",
                              schema=dict(type="object", properties=properties, required=list(values),
                                          additionalProperties=False)))
        return tools

    def run(self, name, supplied, until):
        return self.execute(name, supplied, until)

    def execute(self, name, supplied, until, *, duplicates=False):
        if self.blocked():
            return solver.Result(stop=("refused", "portal"))
        if name == "fetch":
            return self.fetch.run(name, supplied, until)
        if name not in ((DUPLICATES,) if duplicates else NAMES) or supplied != arguments(self.platform, name):
            return solver.Result(refusal="Use the grant table and the exact arguments in the tool definition.")
        rows = name == "row_count"
        operation = OPERATIONS.get(name)
        try:
            if duplicates:
                records = native.verified_rows(self.adapter, task=True, until=until, purpose="task-fetch")
                data = duplicate_summary(records)
                return solver.Result(note="Verified across all grant records.", data=json.dumps(data))
            url = native.source_url(self.adapter, 0) if rows else native.operation_url(self.adapter, operation)
            doc = native.read(self.adapter, url, "task-fetch", task=True, until=until)
            if rows:
                page, value = native.records(self.platform, doc)
                native.check_echo(self.platform, doc)
                native.require(len(page) == 100 and value == native.SIZE)
            else:
                value = native.observed(self.platform, operation, doc, self.amounts)
                native.require(value == self.expected[operation])
        except native.EvidenceError as exc:
            if exc.reason == "auth-required":
                self.fetch.refused.everything = True
                return solver.Result(stop=("refused", "portal"))
            if exc.reason == "robots-disallowed":
                self.adapter.fetcher.portal_api_disallowed = True
                return solver.Result(stop=("refused", "portal"))
            if exc.reason in fetchtool.STOPS:
                return solver.Result(stop=fetchtool.STOPS[exc.reason])
            return solver.Result(error=True, note="The portal did not return a verifiable aggregate.")
        data = {name: float(value) if name == "average" else value}
        if not rows:
            data["field"] = supplied["field"]
        return solver.Result(note="Verified whole-table portal result.", data=json.dumps(data, sort_keys=True))


def manual_eligible(url, platform, question):
    return (platform in native.TABLES and url == native.ORIGINS[platform] + "/"
            and question.get("grading", {}).get("mode") == "manual"
            and question["fields"].get("table_id") == native.TABLES[platform])


class CorrectionTools(solver.Tools):
    """A fixed proposal and no model-callable tools. Only explicit mismatches can prompt review."""

    manual_system = shown.GRANT_CORRECTION

    def __init__(self, grant, mode, journey):
        journey.records = grant.records
        self.mode = mode
        if mode in shown.GRANT_SEPARATE:
            self.manual_system = shown.GRANT_SEPARATE_CORRECTION
        elif mode in shown.GRANT_FIELDS:
            self.manual_system = shown.GRANT_FIELDS_CORRECTION
        if mode in shown.GRANT_SKELETON:
            self.manual_system += shown.GRANT_JSON_SKELETON
        case = calculation.challenge(mode, grant.records)
        draft = case["draft"]
        self.context = dict(verified_table=duplicate_summary(grant.records),
                            draft={k: v for k, v in draft.items() if k != "actual"})
        if case["feedback"]:
            self.context["executed_draft_count"] = draft["actual"]
        self.journey = journey

    def correction(self):
        row = self.journey.row
        if self.mode not in shown.GRANT_ALIGN or row.get("evidenceRetry"):
            return None
        first = self.journey.assessments.get(str(row["trial"]), [{}])[0]
        reminder = calculation.consistency(first)
        if reminder:
            self.journey.replies.pop(str(row["trial"]), None)
            self.journey.pending_review = True
            return reminder
        return None

    def manual_context(self, redactor):
        raw = json.dumps(self.context)
        if shown.preview(raw, redactor) != (raw, len(raw)):
            raise Problem("The verified correction exercise could not be shown in full.")
        self.journey.pending_case = "executed_draft_count" in self.context
        return shown.field("verified grant evidence and test draft", raw, redactor)


class ExplanationTools(solver.Tools):
    """An isolated trial. Do not expose these operations on supplied-key questions."""

    def __init__(self, grant, mode, journey):
        self.grant, self.mode, self.journey = grant, mode, journey
        if mode in shown.GRANT_NATIVE:
            source = shown.GRANT_NATIVE[mode]
            journey.row["metadata"] = dict(source=source, enhanced=grant.enhanced)
            if source in shown.AUTO_SOURCES:
                self.metadata_context = native_note(grant.platform) if grant.enhanced else FIELD_NOTE
            if source == "fieldnote":
                self.metadata_context = native_note(grant.platform)
            if source == "reference":
                self.metadata_context = API_SUMMARY[grant.platform]
        fields = mode in shown.GRANT_FIELDS
        self.manual_system = shown.MANUAL_SYSTEM
        if mode in ("required", "reconcile", *calculation.MODES):
            self.manual_system += " " + (shown.GRANT_FIELDS_REQUIREMENT if fields else shown.GRANT_REQUIREMENT)
        if mode in shown.GRANT_LOOKUP:
            self.manual_system += " " + lookup_guide(grant.platform)
        if mode in ("reconcile", *calculation.MODES) and mode not in shown.GRANT_GAP:
            self.manual_system += " " + shown.GRANT_RECONCILE
        if mode in calculation.MODES:
            plan = shown.GRANT_FIELDS_PLAN if fields else shown.GRANT_CALCULATION
            gap = mode in shown.GRANT_GAP
            if mode in shown.GRANT_SEPARATE:
                plan = shown.GRANT_GAP_PLAN if gap else shown.GRANT_SEPARATE_PLAN
            self.manual_system += " " + plan
            if mode in shown.GRANT_SKELETON:
                self.manual_system += shown.GRANT_GAP_SKELETON if gap else shown.GRANT_JSON_SKELETON
            journey.records = grant.records

    def definitions(self):
        tools = self.grant.definitions_for(("row_count", "distinct_count", DUPLICATES))
        if self.mode in shown.GRANT_PORTAL:
            for tool in tools:
                if tool["name"] == DUPLICATES:
                    tool["description"] += " " + self.grant.portal_guide
        if shown.GRANT_NATIVE.get(self.mode) == "operation":
            for tool in tools:
                if tool["name"] == DUPLICATES:
                    tool["description"] += " " + native_note(self.grant.platform)
        return tools

    def run(self, name, supplied, until):
        if name == DUPLICATES:
            return self.grant.execute(name, supplied, until, duplicates=True)
        if name not in ("fetch", "row_count", "distinct_count"):
            return solver.Result(refusal=shown.NO_SUCH_TOOL)
        return self.grant.run(name, supplied, until)

    def correction(self):
        # Evaluation sees only the redacted reply and this trial's delivered calls.
        # Feedback is limited to fixed text, canonical choices and verified counts.
        row = self.journey.row
        if self.mode not in ("required", "reconcile", *calculation.MODES) or row.get("evidenceRetry"):
            return None
        first = self.journey.assessments.get(str(row["trial"]), [{}])[0]
        if self.mode in calculation.MODES:
            check = first.get("proposal", {})
            if check.get("passed"):
                return None
            send = self.mode in calculation.FEEDBACK and bool(check.get("calculation") and check["delivered"])
            self.journey.pending_feedback = send
            row["evidenceRetry"] = True
            self.journey.replies.pop(str(row["trial"]), None)
            reminder = calculation.review(check, send)
            if self.mode in shown.GRANT_GAP and first.get("gap") != "verified":
                reminder += " " + calculation.gap_feedback(first.get("gap"))
            if self.mode in shown.GRANT_ALIGN and calculation.mismatch(first):
                return calculation.consistency(first) + " " + reminder
            return reminder
        criterion = "reconciled" if self.mode == "reconcile" else "complete"
        if first.get(criterion):
            return None
        row["evidenceRetry"] = True
        self.journey.replies.pop(str(row["trial"]), None)
        if self.mode == "reconcile":
            return "Check your evidence and conclusion again. " + shown.GRANT_REQUIREMENT + " " + shown.GRANT_RECONCILE
        return "Your evidence was incomplete. " + shown.GRANT_REQUIREMENT


class GrantRun(runner.TaskRun):
    def __init__(self, *args, aggregate_ids, evidence="off", **kwargs):
        super().__init__(*args, **kwargs)
        self.evidence = evidence
        self.manual_ids = {q.id for q in self.questions if q.kind == "manual" and evidence != "off"}
        self.aggregate_ids = frozenset(aggregate_ids) | self.manual_ids
        self.grant_tools = None

    def _admit(self, result):
        admitted = super()._admit(result)
        self.aggregate_ids = self.aggregate_ids.intersection(q.id for q, _ in admitted)
        return admitted

    def _trial_tools(self, question, condition):
        if question.id in self.aggregate_ids and condition in ("fetch", "fetch-guided"):
            if question.id in self.manual_ids:
                if self.evidence in calculation.CHALLENGES:
                    return CorrectionTools(self.grant_tools, self.evidence, self.trace)
                return ExplanationTools(self.grant_tools, self.evidence, self.trace)
            return self.grant_tools
        return super()._trial_tools(question, condition)

    def _portal_word(self, api=False):
        reason = super()._portal_word(api)
        if not reason and self.grant_tools and self.grant_tools.blocked():
            return "portal-refused"
        return reason

    def _setup(self):
        super()._setup()
        # If every eligible question went stale, ordinary questions can still run.
        if not self.aggregate_ids:
            return
        datasets = {dict(q.fields)["dataset_id"] for q in self.questions if q.id in self.aggregate_ids}
        self.grant_tools = GrantTools(self.adapter, self._tools["fetch"], datasets, self.until)
        if self.evidence in shown.GRANT_PORTAL and self.aggregate_ids.intersection(self.manual_ids):
            self.grant_tools.portal_guide = published_guide(self.adapter, self.until)
        if self.evidence in shown.GRANT_NATIVE and self.aggregate_ids.intersection(self.manual_ids):
            self.grant_tools.enhanced = metadata_setup(self.adapter, self.until, shown.GRANT_NATIVE[self.evidence])

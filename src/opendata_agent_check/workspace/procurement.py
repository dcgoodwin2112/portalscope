"""Verified local calculations over pinned, public synthetic procurement tables."""
from dataclasses import dataclass
import hashlib
import json
import re

from ..aggregates import EvidenceError, ORIGINS, require, unique
from ..tasks import fetchtool, runner, shown, solver
from .engine import Problem
from .procurement_sources import SOURCES, TABLES

VERSION = "procurement-v1"
PROOF = "procurement-proof.json"
NAME = "procurement_aggregate"
FAILURE = "Could not verify the complete procurement table. Check the local fixture and request limits."
SCOPES = {
    "raw": ("physical_rows", "awards_2025", "active_year_end", "amendments_2025", "payments_2025"),
    "contracts": ("awards_2025", "active_year_end", "amendments_2025"),
    "payments": ("payments_2025",),
    "annual": ("amendments_2025",),
}
NUMERIC = {"amount", "signed_change", "original_award", "net_amendments_2025",
           "net_amendments_to_date", "amended_value", "source_rows"}


GUIDE = "procurement-scopes-v2"


BRIEF = "procurement-scopes-brief-v1"


def guide_version(mode):
    if mode is False:
        return None
    if mode is True:
        return GUIDE
    if mode == "brief":
        return BRIEF
    raise Problem("Choose the full, brief or disabled procurement guide.")


def brief_glossary(kind):
    """Same scope labels and order as the full glossary, with fewer words."""
    rules = {
        "physical_rows": "Count all rows, copies, dates and currencies.",
        "awards_2025": "New 2025 contracts or original amounts, even if later cancelled.",
        "active_year_end": ("Active contracts on Dec 31, 2025, including prior awards. Exclude cancellations "
                            "through then. Value includes original plus all signed changes to date, no payments."),
        "amendments_2025": "2025 signed changes, including before cancellation.",
        "payments_2025": "2025 cash payments, including before cancellation. Keep separate equal payments.",
    }
    if kind == "contracts":
        rules["amendments_2025"] += " Sum net_amendments_2025 only."
    key = "contract_id" if kind == "contracts" else "transaction_id"
    prefix = "Except physical rows, " if kind == "raw" else ""
    return prefix + f"USD, once per {key}. " + " ".join(f"{s} — {rules[s]}" for s in SCOPES[kind])


def glossary(kind):
    """Business rules shared verbatim across the two scope-guide conditions."""
    rules = {
        "physical_rows": "Count every source row including copies, all dates and currencies. Count only.",
        "awards_2025": ("New awards only. Count contracts first awarded in 2025 or sum their original awards, "
                        "even if later cancelled. Excludes earlier awards."),
        "active_year_end": ("Contracts still active on December 31, 2025, including earlier awards. Count active "
                            "contracts or sum their amended values (original award plus all signed amendments "
                            "through that date, including earlier years). Exclude contracts cancelled by that date. "
                            "Ignore payments and future events."),
        "amendments_2025": "Sum signed changes dated in 2025, including changes before cancellation.",
        "payments_2025": ("Count payment transactions or sum cash paid during 2025, including payments before "
                          "cancellation. Keep equal payments with different transaction IDs separate."),
    }
    if kind == "contracts":
        rules["amendments_2025"] += " Sum net_amendments_2025 across contracts. Sum only."
    else:
        rules["amendments_2025"] += " For counts, count amendment transactions."
    unit = "contract_id" if kind == "contracts" else "transaction_id"
    return f"Business scopes use USD and count each {unit} once unless specified. " + " ".join(
        f"{scope} — {rules[scope]}" for scope in SCOPES[kind])


def eligible(url, platform, prompt):
    fields = prompt["fields"]
    grade = prompt.get("grading", {})
    pin = TABLES.get(platform, {}).get(fields.get("table_id"))
    return bool(pin and url == ORIGINS[platform] + "/" and fields.get("dataset_id") == pin[1]
                and prompt["template"] == "hand" and grade.get("mode") == "supplied" and grade.get("rule") == "number")


def source_hash(rows):
    ordered = sorted(rows, key=lambda r: json.dumps(r, sort_keys=True))
    return hashlib.sha256(json.dumps(ordered, sort_keys=True).encode()).hexdigest()


def source_url(adapter, rid):
    if adapter.platform == "dkan":
        return adapter.url("/api/1/datastore/query/"+rid, dict(limit=100, offset=0))
    return adapter.url("/api/3/action/datastore_search",
                       dict(resource_id=rid, limit=100, offset=0, include_total="true"))


def validate_page(platform, rid, doc):
    """Normalize signed wire integers only, then verify every record including copies."""
    name, _ = TABLES[platform][rid]
    return verify_rows(platform, rid, doc, SOURCES[name])


def verify_rows(platform, rid, doc, digest):
    if platform == "dkan":
        q = doc["query"]
        require(q["resources"] == [{"id": rid, "alias": "t"}] and q["count"] is True)
        columns = q["properties"]
        require(set(doc["schema"]) == {rid} and set(doc["schema"][rid]["fields"]) == set(columns))
        require(not any(q.get(k) for k in ("conditions", "joins", "groupings")))
        records, total = doc["results"], doc["count"]
    else:
        q = doc["result"]
        require(doc["success"] is True and q["resource_id"] == rid)
        require(q["total_was_estimated"] is False and q["include_total"] is True)
        require(not any(q.get(k) for k in ("filters", "q", "distinct", "records_truncated")))
        fields = [f["id"] for f in q["fields"]]
        require(fields[0] == "_id")
        columns = fields[1:]
        records, total = q["records"], q["total"]
    require(isinstance(columns, list) and len(set(columns)) == len(columns))
    require(type(q["offset"]) is int and q["offset"] == 0 and type(q["limit"]) is int and q["limit"] == 100)
    require(type(total) is int and isinstance(records, list) and 0 < total == len(records) <= 100)
    result = []
    for record in records:
        require(isinstance(record, dict))
        row = dict(record)
        if platform == "ckan":
            require(type(row.pop("_id")) is int)
        require(set(row) == set(columns))
        for field, value in row.items():
            if field in NUMERIC:
                if platform == "dkan":
                    require(isinstance(value, str) and re.fullmatch(r"(?:0|-?[1-9][0-9]{0,9})", value))
                    row[field] = int(value)
                else:
                    require(type(value) is int)
            else:
                require(type(value) is str)
        result.append(row)
    require(source_hash(result) == digest)
    return result


def read(adapter, rid, until, purpose):
    url = source_url(adapter, rid)
    got = adapter.get(url, purpose=purpose, task=True, marked=True, until=until, max_bytes=fetchtool.MAX_BODY)
    if got.outcome != "fetched":
        raise EvidenceError(reason=got.outcome)
    r = got.response
    require(r and r.status == 200 and r.url == url and not r.redirects and not r.truncated and not r.undecoded)
    try:
        doc = json.loads(r.body.decode("utf-8-sig"), object_pairs_hook=unique)
        return validate_page(adapter.platform, rid, doc)
    except (ValueError, TypeError, AttributeError, KeyError, IndexError, RecursionError):
        raise EvidenceError() from None


def select(kind, rows, scope):
    """Return identity -> signed contribution. The model never supplies identifiers or amounts."""
    if scope == "physical_rows":
        return {r["row_id"]: 1 for r in rows}
    usd = [r for r in rows if r["currency"] == "USD"]
    if kind == "contracts":
        if scope == "amendments_2025":
            return {r["contract_id"]: r["net_amendments_2025"] for r in usd}
        if scope == "active_year_end":
            return {r["contract_id"]: r["amended_value"] for r in usd if r["status_at_year_end"] == "active"}
        return {r["contract_id"]: r["original_award"] for r in usd if r["award_date"].startswith("2025-")}
    if kind == "annual":
        return {r["transaction_id"]: r["signed_change"] for r in usd if r["amendment_date"].startswith("2025-")}
    if kind == "payments":
        return {r["transaction_id"]: r["amount"] for r in usd if r["payment_date"].startswith("2025-")}
    # Copies are known identical from the pinned source. A cancellation after the cutoff has no effect.
    events = {r["transaction_id"]: r for r in usd if r["event_date"] <= "2025-12-31"}
    if scope == "active_year_end":
        closed = {r["contract_id"] for r in events.values() if r["event_type"] == "cancellation"}
        values = {}
        for r in events.values():
            cid = r["contract_id"]
            if cid not in closed and r["event_type"] in ("award", "amendment"):
                values[cid] = values.get(cid, 0) + r["amount"]
        return values
    event = {"awards_2025": "award", "amendments_2025": "amendment", "payments_2025": "payment"}[scope]
    key = "contract_id" if event == "award" else "transaction_id"
    return {r[key]: r["amount"] for r in events.values()
            if r["event_type"] == event and r["event_date"].startswith("2025-")}


def allowed(kind, scope, operation):
    return (scope in SCOPES[kind] and operation in ("count", "sum")
            and not (scope == "physical_rows" and operation == "sum")
            and not (kind == "contracts" and scope == "amendments_2025" and operation == "count"))


def calculate(kind, rows, scope, operation):
    require(allowed(kind, scope, operation))
    selected = select(kind, rows, scope)
    value = len(selected) if operation == "count" else sum(selected.values())
    return dict(scope=scope, operation=operation, selected=sorted(selected), result=value)


@dataclass(frozen=True)
class Verified(solver.Result):
    receipt: dict = None


class Tools(solver.Tools):
    def __init__(self, adapter, fetch, fields, until, *, execute=True, scope_guide=False):
        self.execute, self.scope_guide = execute, scope_guide
        if scope_guide == "brief" and execute:
            raise Problem("The brief procurement guide requires fetch only.")
        self.adapter, self.fetch = adapter, fetch
        self.rid = fields["table_id"]
        name, self.dataset = TABLES[adapter.platform][self.rid]
        self.kind = name.partition("-")[2] or "raw"
        if adapter.platform == "ckan":
            # Both sites publish the same slugs. DKAN prefixes these with "dataset-".
            slug = next(key.removeprefix("dataset-") for k, key in TABLES["dkan"].values() if k == name)
            fetch.refused.know(self.dataset, slug)
        if (adapter.base != ORIGINS[adapter.platform] or not adapter.fetcher.allow_private
                or fields["dataset_id"] != self.dataset or self.blocked()):
            raise Problem(FAILURE)
        try:
            read(adapter, self.rid, until, "procurement-source")
        except EvidenceError:
            raise Problem(FAILURE) from None

    def blocked(self):
        return (self.adapter.fetcher.portal_api_disallowed or self.fetch.refused.holds(self.rid)
                or self.fetch.refused.holds(self.dataset))

    def definitions(self):
        if not self.execute:
            definition, = self.fetch.definitions()
            rules = brief_glossary(self.kind) if self.scope_guide == "brief" else glossary(self.kind)
            return [dict(definition, description=definition["description"] + " " + rules)]
        help_text = ("PortalScope computes a verified count or signed sum on this question's table. "
                     "Scopes use USD, calendar 2025, one record per transaction even with copies. "
                     "Awards and active contracts count contracts. Active means at Dec 31 including earlier "
                     "awards and all amendments to date, excluding cancelled contracts. Annual events include "
                     "changes and payments before cancellation. Equal payments stay separate. ")
        if self.kind == "raw":
            help_text += "physical_rows counts all rows including copies, all currencies and dates. Count only."
        if self.kind == "contracts":
            help_text += "amendments_2025 sums net annual changes per contract. Sum only for that scope."
        if self.scope_guide:
            help_text = "PortalScope computes a verified count or signed sum on this question's table. " + glossary(self.kind)
        props = dict(scope=dict(type="string", enum=list(SCOPES[self.kind])),
                     operation=dict(type="string", enum=["count", "sum"]))
        return self.fetch.definitions() + [dict(name=NAME, description=help_text, schema=dict(
            type="object", properties=props, required=list(props), additionalProperties=False))]

    def run(self, name, supplied, until):
        if self.blocked():
            return solver.Result(stop=("refused", "portal"))
        if name == "fetch":
            return self.fetch.run(name, supplied, until)
        if (not self.execute or name != NAME or not isinstance(supplied, dict) or set(supplied) != {"scope", "operation"}
                or not allowed(self.kind, **supplied)):
            return solver.Result(refusal="Use the listed scope and a supported operation for this table.")
        try:
            rows = read(self.adapter, self.rid, until, "task-fetch")
            receipt = calculate(self.kind, rows, **supplied)
            data = json.dumps(receipt, sort_keys=True)
            require(shown.preview(data, self.adapter.fetcher.redactor) == (data, len(data)))
        except EvidenceError as exc:
            if exc.reason in ("auth-required", "robots-disallowed"):
                self.fetch.refused.everything = True
                return solver.Result(stop=("refused", "portal"))
            if exc.reason in fetchtool.STOPS:
                return solver.Result(stop=fetchtool.STOPS[exc.reason])
            return solver.Result(error=True, note=FAILURE)
        return Verified(note="PortalScope calculated this result on verified portal rows.", data=data, receipt=receipt)


class ProcurementRun(runner.TaskRun):
    def __init__(self, *args, execute, scope_guide, **kwargs):
        super().__init__(*args, **kwargs)
        self.execute, self.scope_guide = execute, scope_guide

    def _setup(self):
        super()._setup()
        self.menus = {}
        for question in self.questions:
            fields = dict(question.fields)
            rid = fields["table_id"]
            if rid not in self.menus:
                self.menus[rid] = Tools(self.adapter, self._tools["fetch"], fields, self.until,
                                       execute=self.execute, scope_guide=self.scope_guide)

    def _trial_tools(self, question, condition):
        if condition in ("fetch", "fetch-guided"):
            return self.menus[dict(question.fields)["table_id"]]
        return super()._trial_tools(question, condition)

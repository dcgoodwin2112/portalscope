"""Read only the six versioned synthetic resources on the two local portals."""
import json

from opendata_agent_check import aggregates as native
from opendata_agent_check.aggregates import require
from opendata_agent_check.fetcher import ModelLimits
from opendata_agent_check.tasks import providers, shown, solver
from .grant_benchmark import CASES, FIELDS, NOTE, generate, slug, summarize

CA = "private/observatory/live-sites/local-ca.pem"
TABLES = {'ckan': ['7e49f711-4680-4df2-b259-491efb74853a',
          '82e300d3-e172-4734-bb58-e22d93bb76de',
          'b70abfa3-1523-4c95-b9c1-afff77126f03',
          'e0444cef-a087-4e80-9768-cc09c7f407ac',
          '5eb1558b-576c-4541-91ad-dafc2db06a11',
          '1acec3f5-f2ff-4f93-99c8-fe7077c34723'],
 'dkan': ['cbce3ee4-dcb6-52b8-99ba-61256d8ba29d',
          '824b377d-3b7a-5da0-a88f-ed72a42a2653',
          '3edb8b8c-f870-5003-9b30-cc53cada89a4',
          '5a6fed4f-2b3b-5d3d-adaa-302968fbd95f',
          'b7502c94-edd5-53b2-89e2-2c71e9958bf7',
          '13cd2a4f-3f1f-58af-9229-24f415fcc8c1']}


def table(platform, case):
    return TABLES[platform][CASES.index(case)]


def connect(platform, model=False, *, ca_file=CA, dial=None, until=None, timeout=120):
    base = native.ORIGINS[platform]
    target = providers.target("openai", base_url="http://127.0.0.1:1234/v1", local=True) if model else None
    fetcher = native.Fetcher(base, allow_private=True, ca_file=ca_file, dial=dial, resolver=lambda h, p: ["127.0.0.1"],
                             limits=native.Limits(max_requests=32, max_redirects=0, min_interval=0), model=target,
                             model_limits=ModelLimits(call_seconds=timeout))
    fetcher.run_until = until
    fetcher.fetch(base + "/", purpose="home")
    return native.ADAPTERS[platform](fetcher)


def field_note(doc, platform, case):
    if platform == "dkan":
        require(doc["identifier"] == slug(case))
        fields, key = doc["data"]["fields"], "name"
    else:
        result = doc["result"]
        require(doc["success"] is True and result["meta"]["id"] == table(platform, case))
        fields, key = result["fields"], "id"
    require(isinstance(fields, list))
    field, = [item for item in fields if item[key] == "amount"]
    note = field["description"] if platform == "dkan" else field["info"]["notes"]
    require(note == NOTE)
    return NOTE


def verify(doc, platform, case):
    """Require exact wire types, full scope and every cell, including blank vs zero."""
    rid = table(platform, case)
    if platform == "dkan":
        q = doc["query"]
        require(isinstance(doc["schema"], dict) and set(doc["schema"]) == {rid})
        require(q["resources"] == [{"id": rid, "alias": "t"}] and type(q["limit"]) is int)
        require(q.get("properties", list(FIELDS)) == list(FIELDS))
        require(q["count"] is True and q.get("groupings", []) == [] and type(q["offset"]) is int)
        require(q["offset"] == 0 and q["limit"] == 202 and not q.get("conditions") and not q.get("joins"))
        rows, total = doc["results"], doc["count"]
    else:
        r = doc["result"]
        require(doc["success"] is True and r["resource_id"] == rid and r["total_was_estimated"] is False)
        require(type(r["limit"]) is int)
        if "fields" in r:
            require(isinstance(r["fields"], list) and [f["id"] for f in r["fields"]] == ["_id", *FIELDS])
        require(r.get("include_total", True) is True and r.get("distinct", False) is False)
        require(not r.get("filters") and not r.get("q") and type(r["offset"]) is int)
        require(r.get("records_truncated", False) is False and r["offset"] == 0 and r["limit"] == 202)
        rows, total = r["records"], r["total"]
    require(type(total) is int and total == 202 and isinstance(rows, list) and len(rows) == total)
    expected = {row["record_id"]: row for row in generate(case)}
    checked = []
    for row in rows:
        require(isinstance(row, dict) and set(FIELDS) <= row.keys())
        key = row["record_id"]
        require(isinstance(key, str) and key in expected)
        item = expected.pop(key)
        for key in FIELDS:
            wanted = item[key]
            if platform == "dkan":
                wanted = "" if wanted is None else str(wanted)
            require(type(row[key]) is type(wanted) and row[key] == wanted)
        checked.append(item)
    require(not expected)
    return checked


def inspect(adapter, case, until=None):
    platform = adapter.platform
    rid = table(platform, case)
    require(adapter.base == native.ORIGINS[platform] and adapter.fetcher.allow_private)
    if platform == "dkan":
        url = adapter.url("/api/1/metastore/schemas/dataset/items/dataset-" + slug(case), {"show-reference-ids": ""})
        dataset = native.read(adapter, url, "grant-api", task=True, until=until)
        dist, = dataset["distribution"]
        note_url = adapter.url("/api/1/metastore/schemas/data-dictionary/items/" + slug(case))
        require(dist["identifier"] == rid and dist["data"]["describedBy"] == note_url)
        data_url = adapter.url("/api/1/datastore/query/" + rid, dict(limit=202, offset=0))
    else:
        note_url = adapter.url("/api/3/action/datastore_info", dict(id=rid))
        data_url = adapter.url("/api/3/action/datastore_search",
                               dict(resource_id=rid, limit=202, offset=0, include_total="true"))
    note = field_note(native.read(adapter, note_url, "grant-field", task=True, until=until), platform, case)
    rows = verify(native.read(adapter, data_url, "grant-source", task=True, until=until), platform, case)
    return note, rows


class GrantTools(solver.Tools):
    """Read from one verified snapshot per trial. No model-controlled network requests."""

    def __init__(self, adapter, case, auto):
        self.rid = table(adapter.platform, case)
        note, self.rows = inspect(adapter, case)
        self.metadata_context = note if auto else None
        self.summary = summarize(self.rows)
        self.arguments = {"row_count": {"table_id": self.rid},
                          "distinct_count": {"table_id": self.rid, "field": "amount"},
                          "duplicate_amounts": {"table_id": self.rid, "field": "amount"},
                          "fetch": {"table_id": self.rid, "view": "metadata"}}

    def definitions(self):
        descriptions = {
            "fetch": "Read the selected portal table's published amount metadata.",
            "row_count": "Count source rows in FY2025 USD, including repeated records.",
            "distinct_count": "Count different non-null amounts for FY2025 USD.",
            "duplicate_amounts": "Find repeated amounts with award IDs, award and distinct counts, "
                                 "missing values, record copies and exclusions for FY2025 USD."}
        tools = []
        for name, description in descriptions.items():
            args = self.arguments[name]
            properties = {k: {"type": "string", "enum": [v]} for k, v in args.items()}
            tools.append(dict(name=name, description=description, schema=dict(
                type="object", properties=properties, required=list(args), additionalProperties=False)))
        return tools

    def run(self, name, arguments, until):
        if name not in self.arguments or arguments != self.arguments[name]:
            return solver.Result(refusal=shown.BAD_ARGUMENTS)
        data = {"row_count": {"rows": self.summary["rows"]},
                "distinct_count": {"distinct_amounts": self.summary["distinct_amounts"]},
                "duplicate_amounts": self.summary, "fetch": {"amount": NOTE}}[name]
        return solver.Result("Verified portal snapshot.", json.dumps(data))

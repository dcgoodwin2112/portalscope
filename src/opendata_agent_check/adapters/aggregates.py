"""Fixed GET templates for the two local FY 2025 grant fixtures."""

from ..jsonio import as_dict, as_list

OPERATORS = {"sum": "sum", "average": "avg", "minimum": "min", "maximum": "max", "grouped_counts": "count"}
OPERATIONS = ("distinct_count", *OPERATORS)
CKAN_SEARCH = "/api/3/action/datastore_search"
CKAN_SQL = CKAN_SEARCH + "_sql"
DKAN_STORE = "/api/1/datastore/query/"
# Only the fixture identifiers below can enter a path or a SQL expression.
TABLES = {"dkan": "4da477e4-3498-5c0a-bc7c-1de6b62b3521", "ckan": "81c04378-5c73-44b9-ab24-c78559b3e8e4"}


def route(platform, operation):
    if platform == "ckan":
        return "datastore_search" if operation == "distinct_count" else "datastore_search_sql"
    return "grouping" if operation == "distinct_count" else "expression"


def source_url(adapter, offset):
    table = TABLES[adapter.platform]
    params = {"limit": 100, "offset": offset}
    if adapter.platform == "ckan":
        return adapter.url(CKAN_SEARCH, dict(params, resource_id=table, include_total="true"))
    return adapter.url(DKAN_STORE + table, params)


def operation_url(adapter, operation):
    table = TABLES[adapter.platform]
    if operation == "distinct_count":
        if adapter.platform == "ckan":
            return adapter.url(CKAN_SEARCH, {"resource_id": table, "fields": "amount_usd", "distinct": "true",
                                             "include_total": "true", "limit": 1})
        return adapter.url(DKAN_STORE + table, {"properties[0]": "amount_usd", "groupings[0]": "amount_usd", "limit": 1})
    if adapter.platform == "ckan":
        return adapter.url(CKAN_SQL, {"sql": sql_text(operation)})
    operator = OPERATORS[operation]
    grouped = operation == "grouped_counts"
    field = "award_id" if grouped else "amount_usd"
    # Ask for one more result than expected, so an extra group/row is detectable.
    limit = 5 if grouped else 2
    params = {"properties[0]": "award_type", "groupings[0]": "award_type"} if grouped else {}
    prefix = "properties[1]" if grouped else "properties[0]"
    params.update({prefix + "[alias]": "metric", prefix + "[expression][operator]": operator,
                   prefix + "[expression][operands][0]": field, "limit": limit})
    return adapter.url(DKAN_STORE + table, params)


def sql_text(operation):
    table = TABLES["ckan"]
    operator = OPERATORS[operation]
    grouped = operation == "grouped_counts"
    field = "award_id" if grouped else "amount_usd"
    limit = 5 if grouped else 2
    columns = "award_type, " if grouped else ""
    group = " GROUP BY award_type" if grouped else ""
    return f'SELECT {columns}{operator.upper()}({field}) AS metric FROM "{table}"{group} LIMIT {limit}'


def descriptions(adapter):
    if adapter.platform == "ckan":
        for action in ("datastore_search", "datastore_search_sql"):
            yield action, adapter.url("/api/3/action/help_show", {"name": action})
    else:
        yield "schema", adapter.url(DKAN_STORE + "schema")


def advertised(platform, operation, documents):
    """Positive hints only. Never compile or execute a portal-supplied pattern."""
    if platform == "ckan":
        action = route(platform, operation)
        doc = as_dict(documents.get(action))
        help_text = doc.get("result")
        if doc.get("success") is True and isinstance(help_text, str):
            if action == "datastore_search" and ":param distinct:" in help_text:
                return "operation"
            if action == "datastore_search_sql" and "The datastore_search_sql action allows" in help_text:
                return "route"
        return "unknown"
    schema = as_dict(documents.get("schema"))
    grouping = as_dict(as_dict(schema.get("properties")).get("groupings")).get("type") == "array"
    if operation == "distinct_count":
        return "route" if grouping else "unknown"
    expression = as_dict(as_dict(schema.get("definitions")).get("expression"))
    operator = as_dict(as_dict(expression.get("properties")).get("operator"))
    if operation != "grouped_counts" or grouping:
        for choice in [operator, *as_list(operator.get("oneOf"))[:20]]:
            spec = as_dict(choice)
            if (OPERATORS[operation] in as_list(spec.get("enum")) or
                    spec.get("pattern") == "^([sS][uU][mM]|[cC][oO][uU][nN][tT]|[aA][vV][gG]|[mM][aA][xX]|[mM][iI][nN])$"):
                return "operation"
    return "unknown"

"""Bounded metadata for publisher review. Never infer resource facts from prose."""
import re
import unicodedata
from datetime import date, datetime, timezone

from .redact import Redactor

FORMATS = {
    "csv": "text/csv", "json": "application/json", "geojson": "application/geo+json",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xml": "application/xml", "pdf": "application/pdf", "zip": "application/zip",
    "parquet": "application/vnd.apache.parquet", "kml": "application/vnd.google-earth.kml+xml",
}
ALIASES = {v: k for k, v in FORMATS.items()} | {k: k for k in FORMATS} | {
    "application/geojson": "geojson", "text/xml": "xml", "application/x-zip-compressed": "zip",
}
REDACTOR = Redactor()


def term(value):
    if type(value) is not str or not 1 <= len(value) <= 80:
        return None
    value = unicodedata.normalize("NFC", value.strip())
    if (not value or not value[0].isalnum() or not re.fullmatch(r"[\w &'()-]+", value)
            or REDACTOR.text(value, 100) != value):
        return None
    return value


def _format(value):
    if value is None or value == "":
        return None
    if not isinstance(value, str) or len(value) > 120:
        return "unrecognized"
    return ALIASES.get(value.split(";", 1)[0].strip().lower(), "unrecognized")


def _cadence(value):
    if not isinstance(value, str) or len(value) > 32:
        return None
    value = value.strip().lower()
    days = {"daily": 1, "weekly": 7, "r/p1w": 7, "p1w": 7}
    m = re.fullmatch(r"(?:r/)?p([1-9][0-9]{0,3})d", value)
    return int(m[1]) if m else days.get(value)


def _modified(value, ckan):
    if not isinstance(value, str) or len(value) > 40:
        return None
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return date.fromisoformat(value).isoformat()
        if re.fullmatch(r"[0-9T:.+Z-]+", value) and "T" in value:
            stamp = datetime.fromisoformat(value)
            if ckan and stamp.tzinfo is None:
                return stamp.isoformat()
            if stamp.tzinfo:
                return stamp.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError):
        pass
    return None


def _status(resource, parent):
    flags = set()
    for node in (resource, parent):
        for name in ("is_retired", "state", "status"):
            raw = node.get(name)
            if raw is None:
                continue
            if name == "is_retired" and type(raw) is bool:
                flags.add("retired" if raw else "current")
            elif isinstance(raw, str) and len(raw) <= 20:
                value = raw.strip().lower()
                if name == "state" and value == "active":
                    continue  # The ordinary CKAN lifecycle value does not assert currency.
                names = ({"true": "retired", "false": "current"} if name == "is_retired" else
                         {"active": "current", "current": "current", "retired": "retired",
                          "deleted": "retired", "archived": "retired", "inactive": "retired",
                          "superseded": "retired", "deprecated": "retired", "withdrawn": "retired"})
                flags.add(names.get(value, "ambiguous"))
            else:
                flags.add("ambiguous")
    if "retired" in flags:
        return "retired"
    if "ambiguous" in flags:
        return "ambiguous"
    return "current" if flags == {"current"} else None


def publication(resource, parent, platform):
    ckan = platform == "ckan"
    medium = "mimetype" if ckan else "mediaType"
    first, second = _format(resource.get("format")), _format(resource.get(medium))
    return dict(format=first, media=second, status=_status(resource, parent),
                modified=_modified(resource.get("last_modified" if ckan else "modified"), ckan),
                interval=_cadence(resource.get("accrualPeriodicity")),
                subject=term(resource.get("subject")), area=term(resource.get("spatial")),
                grain=term(resource.get("row_grain")))

"""Locked, non-authorizing references to finished workspace trials."""
import re
import secrets
import unicodedata

from .. import compare, netpolicy
from ..observatory import clean
from ..tasks import record
from . import experiments, studies
from .engine import Problem, read_file


def needs_new_baseline(w, key):
    """Use the same version the trial writer records and the regression check pairs."""
    tasks = w.docs.get(key, {}).get("tasks")
    return not isinstance(tasks, dict) or tasks.get("tool_version") != record.__version__


def _require_current(w, row):
    if needs_new_baseline(w, row["id"]):
        raise Problem("This test does not match the current PortalScope version. "
                      "To test an edit already made, first restore and verify the original state. "
                      "Review the saved questions, run a new baseline and save it under a new name. "
                      "Existing results and reports remain available.")


def entries(w):
    for row in w.records.values():
        if row.get("evaluation"):
            yield row, row["evaluation"]


def listing(w):
    from .planning import status
    history = {}
    for run in w.records.values():
        if key := run.get("evaluationRun"):
            history.setdefault(key, []).append(run["id"])
    result = []
    for row, e in entries(w):
        entry = dict(id=e["id"], name=e["name"], baseline=row["id"], source=e["source"],
                     runs=history.get(e["id"], []))
        if experiments.retired_trial(row["settings"]):
            entry["readOnlyStudy"] = True
        try:
            if info := status(w, e):
                entry["comparison"] = info
        except Problem:
            entry["comparisonUnavailable"] = True
        result.append(entry)
    return result


def find(w, key):
    for row, item in entries(w):
        if item["id"] == key:
            return row, item
    raise Problem("Evaluation unavailable. Check the saved evaluation ID.")


def definition(w, row):
    """Only current settings can start a new evaluation or series."""
    if row.get("kind") == "agent":
        experiments.require_current_trial(row["settings"])
    return recorded_definition(w, row)


def recorded_step(w, row):
    """Reconstruct the original pin for offline assessment, without exporting a runnable recipe."""
    settings = row["settings"]
    fields = studies.DEFAULTS["trials"].keys() | studies.INACTIVE.keys()
    step = studies.TRIALS | {k: settings[k] for k in fields if k in settings}
    return dict(step, op="trials", digest=w.lookup(settings["source"])["digest"])


def recorded_definition(w, row):
    """Only dependencies and resolved settings are pinned. Never store an approval."""
    if row.get("kind") != "agent" or row["state"] != "finished" or row["id"] not in w.docs:
        raise Problem("Choose a finished agent test with an intact baseline.")
    source = w.lookup(row["settings"]["source"])
    if source.get("kind") != "questions" or source["state"] != "finished":
        raise Problem("The saved question set is unavailable.")
    try:
        raw = read_file(w.root / row["id"], "results.json", compare.MAX_BYTES)
    except OSError:
        raise Problem("The baseline results are missing.") from None
    if experiments.digest(raw) != row["digest"]:
        raise Problem("The baseline results changed.")
    step = recorded_step(w, row)
    step.update(baseline=row["id"], trace=False)
    plan = studies.recipe(step)
    pin = studies.digest([row["digest"], row["settings"]["url"], plan])
    return plan, pin


def save(w, baseline, name):
    with w.lock:
        if not isinstance(name, str) or len(name) > 72:
            raise Problem("Use a short evaluation name.")
        name = unicodedata.normalize("NFKC", name).strip()
        if not name or not name.isprintable() or clean(name, 72) != name or "://" in name:
            raise Problem("Use a short private name without links or hidden characters.")
        row = w.lookup(baseline)
        if row.get("evaluation"):
            raise Problem("This baseline already has an evaluation. Retire it before replacing it.")
        if any(e["name"].casefold() == name.casefold() for _, e in entries(w)):
            raise Problem("That evaluation name is in use.")
        _, pin = definition(w, row)
        _require_current(w, row)
        source = row["settings"]["source"]
        experiments.load_set(w, w.lookup(source))
        item = dict(id=secrets.token_hex(8), name=name, source=source, pin=pin)
        w._publish(dict(row, evaluation=item))
        return dict(id=item["id"], baseline=baseline)


def retire(w, id, confirm):
    with w.lock:
        row, _ = find(w, id)
        if confirm != id:
            raise Problem("Confirm the exact evaluation ID to retire it.")
        if w.records.get(w.active, {}).get("evaluationRun") == id:
            raise Problem("Wait for the active evaluation to finish or stop it.")
        w._publish(dict(row, evaluation=None))
        return dict(id=id)


def identity_notice(w, row):
    """An owner binding cannot replace missing portable MCP identity."""
    if "mcp" not in row["settings"]["conditions"]:
        return {}
    doc = w.docs[row["id"]]
    profile = (doc.get("tasks") or {}).get("profile")
    if (not doc.get("mcp") or compare._mcp_difference(doc, doc)
            or (profile and not profile.get("sha256"))):
        return dict(identityNotice="The saved results cannot confirm the same MCP server or profile. "
                    "Private launch details stay local. Review MCP coverage separately before relying on a comparison.")
    return {}


def review(w, id, nonce, *, new_series=False):
    """Under the owner lock, recheck the pin, grants and current trial options."""
    if not isinstance(nonce, str) or not re.fullmatch("[a-f0-9]{32}", nonce):
        raise Problem("Use a 32-character lowercase hex request ID.")
    row, item = find(w, id)
    plan, pin = definition(w, row)
    if pin != item["pin"]:
        raise Problem("Evaluation settings or question revision changed. Set up a separate test with No baseline.")
    if new_series:
        if not needs_new_baseline(w, row["id"]):
            raise Problem("This baseline is current. Use a named repeat or set up a separate test.")
    else:
        _require_current(w, row)
    url = row["settings"]["url"]
    local = netpolicy.portal_url(url)[0] in w.sites
    if local != w.docs[row["id"]]["run"]["allow_private"]:
        raise Problem("Restore the original local or public access mode before running.")
    data = studies.validate(w, plan, url)
    if data["bounds"][0].get("mcp") != row["settings"].get("mcp"):
        raise Problem("The registered MCP configuration changed. Review the tools and set up a separate test with No baseline.")
    if set(data["changes"][0]["fields"]) - {"trace"}:
        raise Problem("The saved trial settings no longer match the baseline.")
    return row, item, data


def preview(w, id, nonce, slot=None, skip=False):
    from .planning import binding
    with w.lock:
        row, item, data = review(w, id, nonce)
        data.update(identity_notice(w, row))
        pin = item["pin"]
        data["approval"] = studies.digest(["evaluation/1", id, nonce, pin, data["approval"]])
        bound = binding(w, item, slot, skip, nonce)
        if "comparison" in item:
            data["approval"] = studies.digest(["comparison/1", data["approval"], item["comparisonDigest"], bound])
            data["binding"] = bound
            if not bound:
                data["warning"] = "Extra repeat. This run will be excluded from the planned decision."
        return dict(data, evaluation=id, request_id=nonce)


def launch(w, id, nonce, approval, consent=None, slot=None, skip=False):
    with w.lock:
        data = preview(w, id, nonce, slot, skip)
        if approval != data["approval"]:
            raise Problem("Review the current evaluation preview and approve it with the same request ID.")
        if data["recipients"] and consent != approval:
            raise Problem("Confirm model disclosure with the current evaluation approval.")
        if slot is not None:
            from .planning import check_start
            check_start(w, id, nonce)
        step = data["steps"][0]
        args = {k: v for k, v in step.items() if k not in ("op", "digest")}
        result = experiments._start(w, id, data.get("binding"), None, nonce, **args, consent=bool(data["recipients"]),
                                    mcp_review=data["bounds"][0].get("mcp"))
        return dict(result, baseline=step["baseline"], evaluation=id)

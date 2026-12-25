"""Workspace-only grading. Prompt files contain no private reference values."""

from dataclasses import dataclass, field
from datetime import date
import hashlib
import hmac
import json
import os
import re
import secrets
import time

from .. import jsonio
from ..observatory import clean
from ..redact import Redactor
from ..tasks import grouped, questions as q, shown
from ..tasks.text import normal
from .engine import Problem, read_file

FORMAT = "portalscope/grading/1"
MAX_PRIVATE = 2 * 1024 * 1024
KEYS = "grading.json"
REPLIES = "review.json"
ASSESSMENTS = "conclusions.json"


@dataclass(frozen=True)
class PrivateQuestion(q.Question):
    salt: str = field(default="", repr=False)


def configure(items, platform):
    result = []
    for item in items:
        choice = item.inputs.get("grading", {}).get("format", "line")
        result.extend(grouped.configure([item], platform, choice))
    return result


def write_private(folder, filename, values):
    if not values:
        return
    body = json.dumps(values, ensure_ascii=False).encode()
    if len(body) > MAX_PRIVATE:
        raise Problem("Private grading data exceeds the size limit.")
    path = folder / filename
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(body)
    except Exception:
        path.unlink(missing_ok=True)
        raise


def read_private(folder, name):
    raw = read_file(folder, name, MAX_PRIVATE)
    if len(raw) > MAX_PRIVATE:
        raise ValueError
    return json.loads(raw)


def write_keys(folder, questions):
    write_private(folder, KEYS, {item.id: [item.salt, item.hand.canonical] for item in questions
                                 if isinstance(item, PrivateQuestion) and item.salt})


def key_for(rule, answer, categories):
    if rule == "manual":
        if answer is not None:
            raise Problem("Manual review takes no answer.")
        return q.Key("manual", "")
    if rule == "number":
        if isinstance(answer, jsonio.Written):
            answer = answer.text
        elif type(answer) is int:
            answer = str(answer)
        if (not isinstance(answer, str) or len(answer) > 100
                or not re.fullmatch(r"-?[0-9]{1,41}(?:\.[0-9]{1,40})?", answer)):
            raise Problem("Use a plain decimal number without separators or currency.")
        cell = q.canonical(jsonio.Written(answer))
        if not cell:
            raise Problem("Number outside the supported range.")
        return q.Key("number", cell[1], tolerance="0")
    if rule == "text":
        if not (isinstance(answer, str) and 1 <= len(answer) <= 300 and normal(answer)
                and q.valid_wording(answer, Redactor()) and clean(answer) == answer):
            raise Problem("Use a single plain text answer without credentials.")
        return q.Key("string", answer)
    if rule == "grouped-counts":
        try:
            grouped.counts(answer, categories)
        except q.QuestionsError:
            raise Problem("Supply one space-separated nonnegative count per label.") from None
        return q.Key("string", answer)
    raise Problem("Choose number, text, grouped counts or manual review.")


def create(base, entry, salt=None):
    from .imports import safe
    redactor = Redactor()
    if not isinstance(entry, dict):
        raise Problem("Use one question object per row.")
    rule = entry.get("kind")
    manual = rule == "manual"
    group = rule == "grouped-counts"
    permitted = {"table", "dataset", "column", "question", "kind"}
    if not manual:
        permitted.update(("answer", "author", "source", "reviewed"))
    if group:
        permitted.update(("categories", "format"))
    if set(entry) - permitted:
        raise Problem("Unsupported fields for this grading rule.")
    wording = entry.get("question")
    column = entry.get("column", "")
    if not safe(wording, redactor, 300):
        raise Problem("Enter one plain question without links, expressions or credentials.")
    if column != "" and not (safe(column, redactor, q.SLOT) and q.plain_pair(column, "x", redactor)):
        raise Problem("Enter a plain field name.")
    grading = dict(mode="manual" if manual else "supplied", rule=rule)
    if not manual:
        for name in ("author", "source"):
            value = entry.get(name)
            if not safe(value, redactor, 80) or not re.fullmatch(r"[\w .,'()/&-]+", value):
                raise Problem("Enter a public author and source label of up to 80 characters each.")
            grading[name] = value
        try:
            reviewed = date.fromisoformat(entry.get("reviewed"))
            if reviewed.isoformat() != entry["reviewed"]:
                raise ValueError
        except (TypeError, ValueError):
            raise Problem("Supply the review date as YYYY-MM-DD.") from None
        grading["reviewed"] = reviewed.isoformat()
    categories = entry.get("categories", [])
    if group:
        fmt = entry.get("format", "line")
        if (not column or fmt not in ("line", "json") or not isinstance(categories, list)
                or not 2 <= len(categories) <= 12 or not all(
                    safe(c, redactor, q.SLOT) and normal(c) and q.plain_pair(column, c, redactor) for c in categories)
                or len(set(map(normal, categories))) != len(categories)):
            raise Problem("Use a field, 2–12 distinct labels and line or JSON format.")
        grading["format"] = fmt
    key = key_for(rule, entry.get("answer"), categories)
    if not manual:
        pattern = r"(?<!\w)" + re.escape(normal(key.canonical)) + r"(?!\w)"
        public = (wording, grading["author"], grading["source"], column, *categories,
                  base["dataset_title"], base["resource_title"])
        if any(re.search(pattern, normal(value)) for value in public):
            raise Problem("Remove the reference answer from the question and public labels.")
        if normal(key.canonical) in (normal(base["dataset"]), normal(base["resource"])):
            raise Problem("The answer is already shown in the dataset or table identifier.")
    inputs = dict(base, wording=wording, grading=grading)
    if column:
        inputs["column"] = column
    if categories:
        inputs["categories"] = categories
    fields = q.make("row-count", inputs).fields
    fields += tuple((f"category {i}", c) for i, c in enumerate(categories, 1))
    identity = q.question_id(q.HAND, inputs)
    # An unkeyed digest of a small answer is easy to guess. Only the owning
    # revision retains the random secret. Copies preserve the same key version.
    salt = "" if manual else (secrets.token_hex(32) if salt is None else salt)
    mark = None
    if not manual:
        if not isinstance(salt, str) or not re.fullmatch("[a-f0-9]{64}", salt):
            raise ValueError
        mark = hmac.new(bytes.fromhex(salt), q.fingerprint(identity, key).encode(), hashlib.sha256).hexdigest()
    return PrivateQuestion(identity, q.HAND, rule, wording, fields, inputs, mark, key,
                           categories=tuple(categories), salt=salt)


def load(folder, raw, origin, platform):
    """Reconstruct operator questions only from this revision's own private material."""
    doc = json.loads(raw)
    entries = doc["questions"]
    ordinary = [x for x in entries if x["template"] != q.HAND]
    if not ordinary or len(entries) > q.MAX_QUESTIONS:
        raise ValueError
    public = raw if len(ordinary) == len(entries) else json.dumps(dict(doc, questions=ordinary), ensure_ascii=False).encode()
    questions = q.load(public, origin=origin, platform=platform, redactor=Redactor())
    if len(ordinary) == len(entries):
        return questions
    from .imports import tables
    known = list(tables(questions, Redactor()).values())
    private = [x for x in entries if x["template"] == q.HAND]
    required = {x["id"] for x in private if x["kind"] != "manual"}
    keys = read_private(folder, KEYS) if required else {}
    if not isinstance(keys, dict) or set(keys) != required or len({x["id"] for x in entries}) != len(entries):
        raise ValueError
    items = iter(questions)
    result = []
    for entry in entries:
        if entry["template"] != q.HAND:
            result.append(next(items))
            continue
        inputs = entry["inputs"]
        base = {name: inputs[name] for name in q._TABLE}
        if base not in known:
            raise ValueError
        meta = inputs["grading"]
        values = dict(kind=meta["rule"], question=inputs["wording"])
        for name in ("column", "categories"):
            if name in inputs:
                values[name] = inputs[name]
        salt = None
        if entry["id"] in keys:
            salt, values["answer"] = keys[entry["id"]]
            values.update({k: meta[k] for k in ("author", "source", "reviewed", "format") if k in meta})
        item = create(base, values, salt)
        if (entry["id"] != item.id or inputs != item.inputs or entry["kind"] != item.kind
                or entry["text"] != item.text or entry["fingerprint"] != item.fingerprint):
            raise ValueError
        result.append(item)
    return result

def preview(w, nonce, source, file):
    """Stage supplied references locally. Return prompts and provenance only."""
    from . import builder, imports
    from .experiments import prompts

    class KeyDraft(imports.Batch):
        def reference(self, question):
            raise Problem("Supplied keys cannot be retrieved from the workspace.")

        def selection(self, selected):
            items, revision = super().selection(selected)
            revision["gradingVersion"] = self.id
            if len(items) == 1:
                revision.pop("addedIds")
            return items, revision

    entries = imports.parse(file, grading=True)
    with w.lock:
        w._existing(nonce, {})
        row, items, portal = imports.source_set(w, source)
        redactor = Redactor()
        bindings = imports.tables(items, redactor)
        draft = KeyDraft(w, nonce, row, portal, bindings, None, items)
        rows = []
        for number, entry in enumerate(entries, 1):
            try:
                if not isinstance(entry, dict):
                    raise Problem("Use a question object.")
                table, dataset = entry.get("table"), entry.get("dataset", "")
                if not imports.safe(table, redactor) or dataset != "" and not imports.safe(dataset, redactor):
                    raise Problem("Use a saved table ID or title.")
                matches = [base for base in bindings.values()
                           if table in (base["resource"], base["resource_title"])
                           and (not dataset or dataset in (base["dataset"], base["dataset_title"]))]
                if len(matches) != 1:
                    raise Problem("No unique match. Use the saved dataset and table IDs.")
                item = create(matches[0], entry)
                if item.id in draft.existing or item.id in draft.verified:
                    raise Problem("This question already exists. Use the original set to revise its key.")
                draft.verified[item.id] = (item, None)
                rendered = configure([item], portal["platform"])[0]
                rows.append(dict(number=number, question=prompts([item], portal["platform"])[0],
                                 prompt=shown.question(rendered.asked(), redactor)[0]))
            except Problem as exc:
                rows.append(dict(number=number, error=str(exc)))
        draft.elapsed, draft.log = 0, ""
        draft.state = dict(state="verified" if draft.verified else "invalid", rows=rows,
                           capacity=q.MAX_QUESTIONS - len(items))
        draft.expires = time.monotonic() + 600
        w.draft = draft
        return dict(id=draft.id, **builder.status(w, draft.id))


def review(w, id, trial, decision=None):
    """Read a private response or record a dashboard review."""
    return _review(w, id, trial, decision, "reviews")


def assess(w, id, trial, decision):
    """Terminal assessments never overwrite human reviews or automatic grades."""
    if decision is None:
        raise Problem("Choose a CLI decision.")
    return _review(w, id, trial, decision, "cliReviews")


def _review(w, id, trial, decision, channel):
    with w.lock:
        row = w.lookup(id)
        if row.get("kind") != "agent" or row["state"] != "finished" or type(trial) is not int:
            raise Problem("Select a finished manual trial.")
        view = row["view"]
        trials = view["tasks"]["trials"]
        if not 1 <= trial <= len(trials) or trials[trial-1]["reason"] != "manual-review":
            raise Problem("Select a manual trial.")
        key = str(trial)
        if decision is None:
            try:
                reply = read_private(w.root / id, REPLIES)[key]
                return {"reply": clean(reply, 4000 if row["settings"].get("evidence") else 1000)}
            except (ValueError, TypeError, KeyError, OSError):
                raise Problem("The private response is unavailable.") from None
        if decision not in ("accepted", "needs-work", "pending"):
            raise Problem("Choose a review decision.")
        reviews = dict(view.get(channel, {}))
        reviews[key] = decision if channel == "reviews" else dict(
            actor="cli", decision=decision, recorded=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        w._publish(dict(row, view={**view, channel: reviews}))
        return {}

"""Local, untrusted JSON preview and a separate, bounded portal verification."""

import json
import re
import unicodedata

from .. import jsonio
from ..redact import Redactor
from ..tasks import questions as q
from . import builder
from .engine import Problem, Settings
from .experiments import load_set, prompts

MAX_ROWS = 15
MAX_BYTES = 32 * 1024
FORMAT = "portalscope/questions/1"
UNSAFE = re.compile(
    r"^[=+@-]|[<>{}\x60;\\]|\$\s*\(|//|(?:^|\s)/|\.\./|\b[a-z][a-z0-9+.-]*:\S|\b\w+\("
    r"|(?:https?|ftp|file|data|javascript|vbscript|mailto):|\b(?:[\w-]+\.)+[\w-]+(?::\d+)?/"
    r"|(?:\w+://|www\.|[\w.+-]+@[\w.-]+)|\b(?:password|passwd|secret|authorization|api[_ -]?key|"
    r"(?:access|api|auth)[_ -]?token|client[_ -]?secret|private[_ -]?key|bearer|token)\b\s*[:= ]"
    r"|\b(?:eval|exec|import|require|fetch|system|sum|avg|count|min|max)\s*\("
    r"|\b(?:select|delete|insert|update|drop)\b.+\b(?:from|into|table|set)\b", re.I)


def unique(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise Problem("Duplicate JSON key. Use each property only once.")
    return result


def reject_constant(_):
    raise ValueError


def parse(file, *, grading=False):
    from .grading import FORMAT as KEY_FORMAT
    expected = KEY_FORMAT if grading else FORMAT
    try:
        if not isinstance(file, str) or len(file.encode("utf-8")) > MAX_BYTES:
            raise Problem("Choose a UTF-8 JSON file up to 32 KiB.")
        data = json.loads(file.removeprefix("\ufeff"), object_pairs_hook=unique, parse_constant=reject_constant,
                          parse_float=jsonio.Written if grading else float)
    except Problem:
        raise
    except (ValueError, RecursionError):
        raise Problem("Invalid JSON. Check the file against the template.") from None
    if (not isinstance(data, dict) or set(data) != {"format", "questions"} or data["format"] != expected
            or not isinstance(data["questions"], list) or not 1 <= len(data["questions"]) <= MAX_ROWS):
        raise Problem(f"Use the {expected} template with 1 to {MAX_ROWS} questions.")
    return data["questions"]


def safe(value, redactor, limit=100):
    return (isinstance(value, str) and len(value) <= limit and q.valid_wording(value, redactor)
            and builder.visible(value, redactor) and not UNSAFE.search(unicodedata.normalize("NFKC", value)))


def tables(items, redactor):
    result = {}
    for item in items:
        base = {key: item.inputs[key] for key in q._TABLE}
        if all(builder.visible(v, redactor) for v in base.values()):
            result.setdefault((base["dataset"], base["resource"]), (item.id, base))
    return dict(result.values())


def validate(operation, column, question, redactor):
    if operation not in q.CUSTOM:
        return "Choose a supported calculation."
    if operation == "row-count":
        if column != "":
            return "Remove the field for a row count."
    elif not (safe(column, redactor, q.SLOT) and q.plain_pair(column, "x", redactor)):
        return "Enter a plain field name."
    if not safe(question, redactor, 300):
        return "Enter one plain question without links, expressions or credentials."
    return ""


def preview_row(entry, bindings, redactor):
    row = dict(anchor="", operation="", column="", question="", table="", issue="")
    if not isinstance(entry, dict) or set(entry) - {"table", "dataset", "operation", "column", "question"}:
        return dict(row, issue="Unsupported row or property. Re-enter the question or correct the file.")
    table, dataset = entry.get("table"), entry.get("dataset", "")
    if not safe(table, redactor) or dataset != "" and not safe(dataset, redactor):
        return dict(row, issue="Missing or unsafe table reference. Choose a saved table and re-enter the question.")
    matches = [anchor for anchor, base in bindings.items()
               if table in (base["resource"], base["resource_title"])
               and (not dataset or dataset in (base["dataset"], base["dataset_title"]))]
    row["table"] = table
    if len(matches) == 1:
        row["anchor"] = matches[0]
    op, col, text = entry.get("operation"), entry.get("column", ""), entry.get("question")
    if op in q.CUSTOM:
        row["operation"] = op
    if safe(col, redactor, q.SLOT) and q.plain_pair(col, "x", redactor):
        row["column"] = col
    if safe(text, redactor, 300):
        row["question"] = text
    row["issue"] = validate(op, col, text, redactor)
    if op == "row-count" and col != "" and not row["column"]:
        row.update(operation="", issue="Rejected field. Choose Row count again to omit it.")
    if not row["anchor"]:
        row["issue"] = "Multiple matches. Choose a table." if matches else "No match. Choose a table."
    return row


def source_set(w, source):
    row = w.lookup(source)
    if row.get("kind") != "questions" or row["state"] != "finished":
        raise Problem("Choose a finished question set.")
    items, portal = load_set(w, row)
    return row, items, portal


def preview(w, source, file):
    """Only the saved question set is read. No job, portal, provider or disk writes."""
    entries = parse(file)
    with w.lock:
        _, items, _ = source_set(w, source)
    redactor = Redactor()
    bindings = tables(items, redactor)
    rows = [preview_row(entry, bindings, redactor) for entry in entries]
    return dict(rows=rows, tables=bindings, capacity=q.MAX_QUESTIONS - len(items))


class Batch(builder.Draft):
    def __init__(self, w, nonce, row, portal, bindings, spec, items):
        super().__init__(w, nonce, row, portal, bindings, spec)
        self.existing = {item.id for item in items}
        self.verified = {}

    def inspect(self):
        adapter, redactor, log = self.connect_portal()
        sources, cache, rows = {}, {}, []
        for number, anchor, op, column, wording in self.spec:
            self.publish(f"Checking question {len(rows)+1} of {len(self.spec)}")
            base = self.base[anchor]
            dataset = base["dataset"]
            if dataset not in sources:
                sources[dataset] = q.Source(adapter)
            source = sources[dataset]
            try:
                if anchor not in cache:
                    cache[anchor] = self.fields(source, base, redactor)
                item, answer, prompt = self.compute(source, base, cache[anchor], redactor, op, column, wording)
                if item.id in self.existing or item.id in self.verified:
                    raise Problem("Duplicate question in this set or batch. Change the wording or calculation.")
                self.verified[item.id] = (item, answer)
                rows.append(dict(number=number, question=prompts([item], adapter.platform)[0], prompt=prompt))
            except Problem as exc:
                rows.append(dict(number=number, error=str(exc)))
        self.log = log.dumps()
        return dict(state="verified" if self.verified else "invalid", rows=rows, requests=len(self.requests))

    def reference(self, question):
        if not isinstance(question, str) or question not in self.verified:
            raise Problem("Choose a verified question from this batch.")
        return self.verified[question][1]

    def selection(self, selected):
        if (not isinstance(selected, list) or not 1 <= len(selected) <= MAX_ROWS
                or not all(isinstance(k, str) and k in self.verified for k in selected)
                or len(set(selected)) != len(selected)):
            raise Problem("Select verified questions from this batch.")
        items = [item for key, (item, _) in self.verified.items() if key in selected]
        return items, dict(added=items[0].id, addedIds=[item.id for item in items])


def check(w, nonce, source, rows):
    """Validate the edited selection again. Only saved anchors supply portal identifiers."""
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
        raise Problem("Select 1 to 15 questions to check.")
    redactor = Redactor()
    spec, numbers = [], set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"number", "anchor", "operation", "column", "question"}:
            raise Problem("Use the supported question fields only.")
        n, anchor = row["number"], row["anchor"]
        if type(n) is not int or not 1 <= n <= MAX_ROWS or n in numbers or not isinstance(anchor, str):
            raise Problem("Choose unique rows and saved tables.")
        numbers.add(n)
        reason = validate(row["operation"], row["column"], row["question"], redactor)
        if reason:
            raise Problem(f"Row {n}. {reason}")
        spec.append((n, anchor, row["operation"], row["column"], row["question"]))
    with w.lock:
        if w.draft and w.draft.nonce == nonce:
            if source != w.draft.source or spec != w.draft.spec:
                raise Problem("This check ID was already used.")
            return {"id": builder.current(w, w.draft.id).id}
        w._existing(nonce, {})
        row, items, portal = source_set(w, source)
        s = row["settings"]
        Settings(s["url"], s["sample"], s["budget"], s["interval"]).validated(w.sites)
        bindings = tables(items, redactor)
        if any(entry[1] not in bindings for entry in spec) or len(items) >= q.MAX_QUESTIONS:
            raise Problem("Choose saved tables in a set with room for another question.")
        return builder.launch(w, Batch(w, nonce, row, portal, bindings, spec, items))

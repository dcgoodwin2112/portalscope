"""Headless question revisions, private evidence and workspace management."""
import hmac
import secrets
import time
import threading

from . import grading, studies
from .engine import Problem, read_file

AUTHOR = ("build", "import", "grade")


def register(add):
    for op in AUTHOR:
        cmd = add(op, "source", "anchor" if op == "build" else "file")
        cmd.add_argument("--save", action="store_true", help="recheck and save with --approve RECEIPT")
        if op == "build":
            for key in ("template", "column", "wording"):
                cmd.add_argument("--"+key, default="")
        else:
            cmd.add_argument("--row", type=int, action="append", help="one-based input row, repeatable")
        if op == "import":
            cmd.add_argument("--verify", action="store_true", help="read the portal to verify selected rows")
        if op != "grade":
            cmd.add_argument("--private", action="store_true", help="include verified portal references")
    for op in ("review", "claims"):
        cmd = add(op, "id")
        cmd.add_argument("trial", type=int)
        cmd.add_argument("--private", action="store_true", required=True)
        if op == "review":
            cmd.add_argument("--decision", choices=("accepted", "needs-work", "pending"),
                             help="record a CLI assessment separately from human reviews")
        else:
            cmd.add_argument("--kind", choices=("rows", "distinct", "maximum", "minimum", "duplicate"))
            cmd.add_argument("--value", type=int)
    add("guidance", "id").add_argument("--private", action="store_true", required=True)
    add("grant-case")
    cmd = add("optimize", "id")
    cmd.add_argument("--candidate", help="Export a proposed retest as a study plan.")
    cmd = add("payments")
    cmd.add_argument("--id")
    for key in ("model", "site", "ledger"):
        cmd.add_argument("--"+key, default="")
    cmd.add_argument("--matched", action="store_true", help="Require all selected conditions per case")
    add("compare-three", "baseline", "repeat", "id")
    add("configure", "id", "name")
    cmd = add("edit", "id")
    cmd.add_argument("--label")
    group = cmd.add_mutually_exclusive_group()
    group.add_argument("--pin", action="store_true")
    group.add_argument("--unpin", action="store_true")
    for op in ("remove", "delete-report"):
        add(op, "id").add_argument("--confirm", required=True, help="repeat the ID to confirm removal")
    add("saved-report", "id").add_argument("--format", choices=("html", "markdown"), default="markdown")


def receipt(w, a, answers=None):
    """Bind exact bytes without publishing an offline guessable digest of supplied answers."""
    with w.lock:
        row = w.lookup(a.source)
        if row.get("kind") != "questions" or row["state"] != "finished":
            raise Problem("Choose a finished question set.")
        if a.op == "grade":
            binding = None
        else:
            s = row["settings"]
            recipe = studies.recipe(dict(op="questions", **{k: s[k] for k in ("sample", "interval", "budget")}))
            binding = studies.validate(w, recipe, s["url"])["approval"]
        spec = [getattr(a, k, None) for k in ("anchor", "template", "column", "wording", "data", "row")]
        message = studies.digest([a.op, a.source, row["digest"], binding, spec, answers])
        name = ".authoring-key"
        if not (w.root / name).exists():
            grading.write_private(w.root, name, secrets.token_hex(32))
        key = read_file(w.root, name, 128)
        if len(key) != 66:
            raise Problem("Authoring key unavailable.")
        return hmac.digest(key, message.encode(), "sha256").hex()


def selected(rows, indices):
    if indices is None:
        return list(enumerate(rows, 1))
    if len(set(indices)) != len(indices) or not all(1 <= n <= len(rows) for n in indices):
        raise Problem("Select unique one-based input rows.")
    return [(n, row) for n, row in enumerate(rows, 1) if n in indices]


def author(api, a, emit):
    actions = api.actions
    signature = receipt(api.w, a)
    if a.save or a.approve:
        if not a.approve or not hmac.compare_digest(a.approve.partition(".")[0], signature):
            raise Problem("Verify the same source, input and selection first. Pass --approve with the current receipt.")
    args = dict(nonce=a.request_id, source=a.source)
    if a.op == "grade":
        draft = actions["stageGrading"](**args, file=a.data)
        rows = selected(draft["rows"], a.row)
        draft["rows"] = [item for _, item in rows]
        key = draft.pop("id")
    else:
        if a.op == "build":
            if not a.template and (a.save or a.private):
                raise Problem("Select a calculation to verify first.")
            key = actions["build"](**args, anchor=a.anchor, template=a.template,
                                   column=a.column, wording=a.wording)["id"]
        else:
            preview = actions["previewImport"](source=a.source, file=a.data)
            rows = selected(preview["rows"], a.row)
            if not a.verify and not a.save:
                if a.private:
                    raise Problem("Verify the portal references first.")
                return dict(preview, selection=[n for n, _ in rows])
            if any(row["issue"] for _, row in rows):
                raise Problem("Resolve import issues or select valid rows before verification.")
            fields = ("anchor", "operation", "column", "question")
            specs = [dict(number=n, **{k: row[k] for k in fields}) for n, row in rows]
            key = actions["checkImport"](**args, rows=specs)["id"]
        emit(dict(id=key, state="verifying"))
        deadline = time.monotonic() + 330
        while True:
            if time.monotonic() >= deadline:
                api.w.stop(key)
                raise Problem("Portal verification exceeded its deadline.")
            draft = actions["draft"](id=key)
            if draft["state"] != "running":
                break
            time.sleep(.1)
    draft.pop("remainingMs", None)
    if any("error" in row for row in draft.get("rows", [])):
        draft["state"] = "invalid"
    if draft["state"] != "verified":
        if a.save and draft["state"] not in ("invalid", "failed", "stopped"):
            raise Problem("A verified draft is required to save a revision.")
        return draft
    ids = [row["question"]["id"] for row in draft["rows"]] if "rows" in draft else None
    answers = [] if a.op == "grade" else [actions["reveal"](id=key, question=q)["answer"] for q in ids or [None]]
    if getattr(a, "private", False):
        draft["references"] = answers
    identities = ids or [draft["question"]["id"]]
    draft["approval"] = signature + "." + receipt(api.w, a, [identities, answers])
    if a.save:
        if not hmac.compare_digest(a.approve, draft["approval"]):
            raise Problem("The verified questions or answers changed. Check the new preview before saving.")
        nonce = studies.digest(["save", a.request_id])[:32]
        draft.update(actions["saveQuestion"](id=key, nonce=nonce, selected=ids))
    return draft


def execute(api, a, emit):
    actions = api.actions
    if a.op in AUTHOR:
        w = api.w
        with w.lock:
            if w.author or (w.draft and not w.draft.saved and
                            (not w.draft.expires or time.monotonic() < w.draft.expires)):
                raise Problem("A live draft already exists. Finish it or wait for expiry.")
            w.author = threading.get_ident()
        try:
            return author(api, a, emit)
        finally:
            with w.lock:
                w.author = None
                if w.draft and w.draft.nonce == a.request_id and w.active != w.draft.id:
                    w.draft = None
    if a.op == "review":
        if a.decision is None:
            return actions["review"](id=a.id, trial=a.trial)
        actions["assess"](a.id, a.trial, a.decision)
        return dict(id=a.id, trial=a.trial, actor="cli", decision=a.decision)
    if a.op == "claims":
        if (a.kind is None) != (a.value is None):
            raise Problem("Provide both a claim kind and value.")
        return actions["checkClaims"](id=a.id, trial=a.trial, kind=a.kind, value=a.value)
    if a.op == "guidance":
        return actions["guidanceReview"](id=a.id)
    if a.op == "optimize":
        advice = api.read(a.id)["run"].get("publisher")
        if not advice:
            raise Problem("Choose a finished portal check, source test or supported native discovery study.")
        if a.candidate is None:
            return dict(id=a.id,publisher=advice)
        for p in advice.get("proposals",[]):
            if p["profile"]==a.candidate:
                return dict(id=a.id,plan=studies.recipe(p["step"]))
        raise Problem("Choose a proposed profile from this baseline.")
    if a.op == "payments":
        return actions["paymentStudy"](id=a.id, model=a.model, site=a.site, ledger=a.ledger, matched=a.matched)
    if a.op == "grant-case":
        return actions["grantCase"]()
    if a.op == "compare-three":
        return actions["repeatComparison"](id=a.id, baseline=a.baseline, repeat=a.repeat)
    if a.op == "saved-report":
        return dict(report_id=a.id, content=api.report(a.id)[a.format])
    if a.op == "configure":
        api.configuration(a.id, a.name)
    elif a.op == "edit":
        with api.w.lock:
            row = api.w.lookup(a.id)
            api.edit(a.id, row["label"] if a.label is None else a.label,
                     a.pin or (not a.unpin and row.get("pinned", False)))
    elif a.op in ("remove", "delete-report"):
        if a.confirm != a.id:
            raise Problem("Repeat the exact ID with --confirm.")
        (api.remove if a.op == "remove" else api.delete_report)(a.id)
    else:
        raise Problem("Unknown operation.")
    return dict(id=a.id)

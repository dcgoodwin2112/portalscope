"""One ephemeral portal check. Save verified questions as a new set."""

from copy import deepcopy
from dataclasses import replace
import json
import secrets
import threading
import time

from .. import __version__
from ..observatory import clean
from ..redact import MARK, Redactor
from ..tasks import metrics, questions as q, shown, grouped
from .engine import Problem, Settings, Stopped, read_file
from . import grading
from .experiments import Job, digest, load_set, prompts

EXPIRED = "This draft expired or was replaced. Check the answer again."


def visible(value, redactor):
    return MARK not in value and clean(value) == value and redactor.secrets(value) == value


def choices(whole, redactor):
    """Derive eligibility from the complete table, including unsampled measures."""
    result = {}
    for name in whole.fields:
        if not (q.slot(name, redactor) and visible(name, redactor) and q.plain_pair(name, "x", redactor)):
            continue
        if not whole.rows or any(q.canonical(row.get(name)) is None for row in whole.rows):
            continue
        allowed = {"distinct-values": {}}
        for template, inputs in metrics.candidates({}, whole, [name], redactor):
            if all(visible(v, redactor) for v in inputs.get("categories", [])):
                allowed[template] = inputs
        result[name] = allowed
        if len(result) == 200:
            break
    return result


class Draft(Job):
    real = False

    def __init__(self, w, nonce, row, portal, base, spec):
        super().__init__(w)
        self.id, self.nonce, self.spec = secrets.token_hex(16), nonce, spec
        self.source, self.digest = row["id"], row["digest"]
        self.settings, self.portal, self.base = row["settings"], portal, base
        self.state = dict(state="running", activity="Connecting to portal")
        self.started = time.monotonic()
        self.expires = None
        self.item = self.answer = self.saved = None

    def publish(self, activity, **kwargs):
        with self.w.lock:
            self.state.update(activity=activity, requests=len(self.requests))
        self.check()

    def work(self):
        state = dict(state="failed", error="Unable to verify the table. Check access and request limits.")
        try:
            state = self.inspect()
        except Stopped:
            pass
        except Problem as exc:
            state["error"] = str(exc)
        except Exception:
            pass  # No portal, connection or filesystem exception text in the browser.
        finally:
            with self.w.lock:
                if self.w.cancel.is_set():
                    state = dict(state="stopped", error="Stopped. Check the table again to continue.")
                self.state = state
                self.elapsed = int(time.monotonic() - self.started)
                self.expires = time.monotonic() + 600
                self.w.active = None

    def connect_portal(self):
        run, _, redactor, log, _, _, _ = self.prepare()
        adapter = run.adapter
        if adapter.platform != self.portal["platform"] or adapter.written_path != self.portal.get("base_path", ""):
            raise Problem("This installation changed. Generate a fresh question set.")
        return adapter, redactor, log

    @staticmethod
    def fields(source, base, redactor):
        count = q.establish(q.make("row-count", base), source)
        if isinstance(count, q.Ungradable):
            raise Problem("Could not verify the complete table in this dataset. Refresh the set or check limits.")
        return choices(source.whole(base["resource"], base["dataset"]), redactor)

    def inspect(self):
        _, template, column, wording = self.spec
        adapter, redactor, log = self.connect_portal()
        self.publish("Reading the complete table")
        source = q.Source(adapter)
        fields = self.fields(source, self.base, redactor)
        state = dict(state="ready", fields={k: list(v) for k, v in fields.items()},
                     requests=len(self.requests))
        if not template:
            return state
        self.item, self.answer, prompt = self.compute(source, self.base, fields, redactor, template, column, wording)
        self.log = log.dumps()
        state.update(state="verified", prompt=prompt, question=prompts([self.item], adapter.platform)[0])
        return state

    @staticmethod
    def compute(source, base, fields, redactor, template, column, wording):
        inputs = dict(base, wording=wording)
        if template != "row-count":
            if template not in fields.get(column, {}):
                raise Problem("Field missing or unsuitable for this calculation. Reload fields.")
            inputs.update(column=column)
            inputs.update(fields[column][template])
        item = q.make(template, inputs)
        if not all(visible(value, redactor) for _, value in item.fields) or not visible(wording, redactor):
            raise Problem("The prompt contains masked text. Choose another table, field or wording.")
        key = q.establish(item, source)
        if isinstance(key, q.Ungradable):
            raise Problem("The portal could not establish an answer for this calculation.")
        item = replace(item, fingerprint=q.fingerprint(item.id, key))
        configured = grouped.configure([item], source.adapter.platform, "line")[0]
        return item, key.canonical, shown.question(configured, redactor)[0]

    def selection(self, selected):
        if selected is not None:
            raise Problem("Choose the verified question.")
        return [self.item], {"added": self.item.id}

    def reference(self, question):
        if question is not None:
            raise Problem("Choose the verified question.")
        return self.answer


def start(w, nonce, source, anchor, template="", column="", wording=""):
    spec = (anchor, template, column, wording)
    with w.lock:
        if not all(isinstance(x, str) for x in spec) or (
                template and (template not in q.CUSTOM or not q.valid_wording(wording, Redactor())
                              or not visible(wording, Redactor()) or (template == "row-count") != (column == ""))
                or not template and (column or wording)):
            raise Problem("Choose a calculation and use one plain line of up to 300 characters without links or secrets.")
        if w.draft and w.draft.nonce == nonce:
            if spec != w.draft.spec or source != w.draft.source:
                raise Problem("This check ID was already used.")
            return {"id": current(w, w.draft.id).id}
        w._existing(nonce, {})
        row = w.lookup(source)
        if row.get("kind") != "questions" or row["state"] != "finished":
            raise Problem("Choose a finished question set.")
        s = row["settings"]
        Settings(s["url"], s["sample"], s["budget"], s["interval"]).validated(w.sites)
        items, portal = load_set(w, row)
        item = next((i for i in items if i.id == anchor), None)
        if not item or len(items) >= q.MAX_QUESTIONS:
            raise Problem("Select a table in a set with room for another question.")
        base = {k: item.inputs[k] for k in q._TABLE}
        if not all(visible(v, Redactor()) for v in base.values()):
            raise Problem("Choose a table with fully visible fields.")
        return launch(w, Draft(w, nonce, row, portal, base, spec))


def launch(w, draft):
    """Call under the workspace lock after checking the nonce and worker."""
    w.cancel.clear()
    w.active, w.draft = draft.id, draft
    w.worker = threading.Thread(target=draft.work, daemon=True)
    w.worker.start()
    return {"id": draft.id}


def current(w, id, *, verified=False):
    draft = w.draft
    if draft and draft.expires and time.monotonic() >= draft.expires:
        w.draft = draft = None
    if not draft or draft.id != id:
        raise Problem(EXPIRED)
    if verified and draft.state["state"] != "verified":
        raise Problem("Check the answer from the portal first.")
    return draft


def status(w, id):
    with w.lock:
        draft = current(w, id)
        result = deepcopy(draft.state)
        if result["state"] == "verified":
            result["remainingMs"] = max(0, int((draft.expires - time.monotonic()) * 1000))
        return result


def reveal(w, id, question=None):
    with w.lock:
        return {"answer": current(w, id, verified=True).reference(question)}


def save(w, id, nonce, selected=None):
    with w.lock:
        draft = current(w, id, verified=True)
        row = w.lookup(draft.source)
        additions, revision = draft.selection(selected)
        inherited = {k: v for k, v in row["settings"].items() if k not in ("added", "addedIds", "gradingVersion")}
        settings = dict(inherited, parent=row["id"], **revision)
        existing = w._existing(nonce, settings)
        if existing:
            return existing
        if draft.saved:
            saved = w.lookup(draft.saved)
            if saved["settings"] != settings:
                raise Problem("This draft has already been saved with a different selection.")
            return {"id": draft.saved}
        items, portal = load_set(w, row)
        if len(items) + len(additions) > q.MAX_QUESTIONS:
            raise Problem("This set is full. Choose fewer questions.")
        if row["digest"] != draft.digest or any(qn.id == item.id for qn in items for item in additions):
            raise Problem("This question already exists or the source changed. Review the set.")
        raw = read_file(w.root / row["id"], "questions.json", q.MAX_FILE_BYTES)
        if digest(raw) != draft.digest:
            raise Problem("The source changed. Review the set.")
        original = json.loads(raw)
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        body = q.dump([*items, *additions], original["skipped"], seed=original["seed"], **portal,
                      generated=now, version=__version__).encode()
        if len(body) > q.MAX_FILE_BYTES:
            raise Problem("This set is full. Start with a smaller sample.")
        view = deepcopy(row["view"])
        view["questions"].extend(prompts(additions, portal["platform"]))
        key = secrets.token_hex(8)
        folder = w.root / key
        folder.mkdir(mode=0o700)
        with (folder / "questions.json").open("xb") as file:
            file.write(body)
        with (folder / "requests.jsonl").open("x", encoding="utf-8") as file:
            file.write(draft.log)
        try:
            grading.write_keys(folder, [*items, *additions])
            w._publish(dict(id=key, kind="questions", state="finished", imported=False, nonce=nonce,
                            settings=settings, label="", started=now, elapsed=draft.elapsed,
                            requests=draft.requests, events=[], view=view, digest=digest(body), activity="", error=""))
        except Exception:
            (folder / grading.KEYS).unlink(missing_ok=True)
            raise
        w.keys[nonce] = draft.saved = key
        return {"id": key}

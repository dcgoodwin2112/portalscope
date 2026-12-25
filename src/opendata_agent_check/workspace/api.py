"""Workspace operations take opaque identifiers. Paths and providers are never client options."""

from functools import partial
import secrets
import time

from ..observatory import clean
from . import builder, claims, discovery, experiments, grading, imports, operations, reports
from .engine import ACTIVE, Problem, comparison, save


def header(record):
    view = record["view"] or {}
    return {k: record[k] for k in ("id", "seq", "state", "label", "started", "settings", "imported", "elapsed")} | {
        "configuration": record.get("configuration", ""),
        "manualPrompt": (view.get("tasks") or {}).get("manual_prompt"),
        "nativeNote": next((j["metadata"].get("enhanced") for j in view.get("journeys", [])
                            if j.get("metadata")), None),
        "manualCount": sum(t["reason"] == "manual-review" for t in (view.get("tasks") or {}).get("trials", [])),
        "kind": record.get("kind", "check"), "questionCount": len(view.get("questions", [])),
        "platform": view.get("platform"), "complete": view.get("complete"), "sample": view.get("sample"),
        "pinned": record.get("pinned", False),
    }


def public(record):
    data = header(record) | {k: record.get(k) for k in ("error", "view", "events", "requests", "activity")}
    if record.get("kind") == "agent":
        data["reviewEvidence"] = reports.review_evidence(record)
        mode = record["settings"].get("evidence")
        if mode and not mode.startswith("fix-"):
            data["guideRequests"] = reports.guide_requests(record)
            if tracking := reports.visibility(record):
                data["visibility"] = tracking
    return data


class Actions:
    def __init__(self, workspace):
        self.w = workspace
        self.actions = dict(assess=partial(grading.assess, workspace), studyPlan=self.study_plan, discover=partial(discovery.start, workspace),
                            guidanceReview=self.guidance_review, checkClaims=partial(claims.inspect, workspace), grantCase=claims.maximum_case,
                            repeatComparison=partial(claims.repeat, workspace), configuration=self.configuration,
                            start=workspace.start, stop=workspace.stop, index=self.index, read=self.read,
                            edit=self.edit, remove=self.remove, preview=self.preview, report=self.report,
                            deleteReport=self.delete_report, generate=partial(experiments.generate, workspace),
                            trials=partial(experiments.start, workspace),
                            previewImport=partial(imports.preview, workspace), checkImport=partial(imports.check, workspace),
                            stageGrading=partial(grading.preview, workspace), review=partial(grading.review, workspace),
                            build=partial(builder.start, workspace), draft=partial(builder.status, workspace),
                            reveal=partial(builder.reveal, workspace), saveQuestion=partial(builder.save, workspace))

    def study_plan(self, id=None, file=None, step=None, target=""):
        from . import studies
        from .terminal import load
        if sum(x is not None for x in (id, file, step)) != 1:
            raise Problem("Provide one study plan.")
        with self.w.lock:
            if id is not None:
                return dict(plan=studies.export(self.w, id))
            if file is not None:
                if not isinstance(file, str) or len(file.encode()) > 65536:
                    raise Problem("Choose a study file up to 64 KiB.")
                plan = load(file)
            else:
                if step["op"] == "trials":
                    step = dict(step, digest=self.w.lookup(step["source"])["digest"])
                plan = studies.recipe(step)
            return dict(plan=plan, preview=studies.validate(self.w, plan, target))

    def guidance_review(self, id):
        """Explicit private review returns fixed diagnostic flags, never replies or IDs from the source."""
        with self.w.lock:
            row = self.w.lookup(id)
            if row.get("kind") != "agent" or row["state"] != "finished" or not reports.visibility(row):
                raise Problem("Choose a finished native metadata run.")
            numbers = [i for i, trial in enumerate(row["view"]["tasks"]["trials"], 1)
                       if trial.get("reason") == "manual-review"]
        results = {}
        for n in numbers:
            try:
                proof = claims.inspect(self.w, id, n)
            except Problem:
                continue
            if not proof.get("submissions") or proof.get("masked") or proof.get("calculationMasked"):
                continue
            plan = proof["proposal"]["calculation"]
            results[str(n)] = dict(complete=proof["evidenceComplete"],
                                   correct=bool(plan and plan["field"] == "award_id"
                                                and plan["predicted"] == plan["actual"] == proof["total"]),
                                   consistent=proof["conclusion"]["status"] == "consistent",
                                   passed=proof["proposal"]["passed"],
                                   **({"losses": proof["gap"] in ("verified", "wording"),
                                       "gap": proof["gap"] == "verified"} if "gap" in proof else {}))
        return {"checks": results}

    def index(self):
        with self.w.lock:
            draft = self.w.draft
            building = dict(id=draft.id, source=draft.source) if draft and draft.id == self.w.active else None
            return dict(attachCLI=getattr(self, "attach_cli", False), discovery=discovery.capabilities(self.w), models=self.w.models, sites=list(map(str, self.w.sites)),
                        active=None if building else self.w.active, building=building,
                        runs=[header(row) for row in self.w.records.values()],
                        reports=[{k: r[k] for k in ("id", "created", "sources")} for r in self.w.reports.values()])

    def read(self, id, baseline="", cursor=None):
        with self.w.lock:
            row = self.w.lookup(id)
            if cursor == row["seq"]:
                return {"seq": cursor, "state": row["state"]}
            result = {"run": public(row)}
            if row.get("kind") == "questions" and row["state"] == "finished":
                view, url = row["view"], row["settings"]["url"]
                result["run"]["aggregateIds"] = [
                    q["id"] for q in view["questions"] if operations.eligible(url, view["platform"], q)
                ] if any(url == str(origin) + "/" for origin in self.w.sites) else []
                result["run"]["evidenceIds"] = [
                    q["id"] for q in view["questions"] if operations.manual_eligible(url, view["platform"], q)
                ] if any(url == str(origin) + "/" for origin in self.w.sites) else []
            if baseline and baseline != id:
                old = self.w.lookup(baseline)
                if old["state"] != "finished":
                    raise Problem("Choose a finished baseline.")
                if row.get("kind") != old.get("kind") or row.get("kind") == "questions":
                    raise Problem("Compare two agent tests or two portal checks.")
                result["before"] = public(old)
                if row.get("kind") == "discovery":
                    linked = (row["settings"]["arms"] == ["continuation"] and "guided" in old["settings"]["arms"]
                              and "continuation" not in old["settings"]["arms"])
                    result["delta"] = discovery.paired(old["view"]["rows"], (row["view"] or {}).get("rows", []), linked)
                    if linked:
                        result["delta"]["linkBaseline"] = True
                    return result
                if row.get("kind") == "agent":
                    result["delta"] = experiments.comparison(self.w, old, row)
                    return result
                if row["state"] not in ACTIVE and row["state"] != "finished":
                    result["delta"] = dict(notes=["Partial record. No change verdict."], paired=False,
                                           changes={}, unchanged=0, provisional=False)
                elif id in self.w.docs:
                    result["delta"] = comparison(self.w.docs[baseline], self.w.docs[id], row["state"] != "finished")
            return result

    def edit(self, id, label, pinned):
        with self.w.lock:
            row = self.w.lookup(id)
            if row["imported"] or type(pinned) is not bool or not isinstance(label, str) or len(label) > 72:
                raise Problem("Only local runs can be renamed or pinned.")
            self.w._publish(dict(row, label=clean(label, 72), pinned=pinned))
            return {}

    def configuration(self, id, name):
        """Save a shortcut to the immutable settings, never model consent or a trace."""
        with self.w.lock:
            row = self.w.lookup(id)
            if (row.get("kind") != "agent" or row["state"] != "finished" or not isinstance(name, str)
                    or len(name) > 72 or clean(name, 72) != name or name and not name.strip()):
                raise Problem("Choose a finished test and a short configuration name.")
            if name and self.w.lookup(row["settings"]["source"])["state"] != "finished":
                raise Problem("The saved questions are unavailable.")
            self.w._publish(dict(row, configuration=name.strip()))
            return {}

    def remove(self, id):
        with self.w.lock:
            record = self.w.lookup(id)
            if record["imported"] or id == self.w.active:
                raise Problem("Only inactive workspace runs can be removed.")
            if self.w.draft and self.w.draft.source == id and self.w.active == self.w.draft.id:
                raise Problem("This question set is in use.")
            active = self.w.records.get(self.w.active)
            if active and active["settings"]["baseline"] == id:
                raise Problem("This baseline is in use.")
            if active and active["settings"].get("source") == id:
                raise Problem("This question set is in use.")
            folder = self.w.root / id
            if folder.is_symlink():
                raise Problem("Invalid run directory.")
            if folder.exists():
                names = ("report.md", "results.json", "requests.jsonl")
                if record.get("kind") in ("agent", "questions"):
                    names += ("questions.json",)
                if record.get("kind") == "questions":
                    names += (grading.KEYS,)
                if record.get("kind") == "agent":
                    names += ("trace.jsonl", grading.REPLIES, grading.ASSESSMENTS)
                if any(path.name not in names or path.is_symlink() or not path.is_file() for path in folder.iterdir()):
                    raise Problem("Run directory contains other files. No files were removed.")
                for name in names:
                    (folder / name).unlink(missing_ok=True)
                folder.rmdir()
            (self.w.root / (id + ".json")).unlink()
            if self.w.draft and id in (self.w.draft.source, self.w.draft.saved):
                self.w.draft = None
            del self.w.records[id]
            self.w.docs.pop(id, None)
            return {}

    def preview(self, id, baseline="", persist=False):
        with self.w.lock:
            data = self.read(id, baseline)
            if data["run"]["state"] in ACTIVE:
                raise Problem("Wait for the run to finish.")
            if data["run"]["state"] != "finished" and baseline:
                raise Problem("Partial runs can only generate a single-run report.")
            if data["run"]["kind"] == "questions":
                raise Problem("Run an agent test to produce a report.")
            summarize = reports.agent_summary if data["run"]["kind"] == "agent" else reports.summary
            if data["run"]["kind"] == "discovery":
                summarize = discovery.summary
            lines = summarize(data["run"], data.get("before"), data.get("delta"))
            if not persist:
                return reports.render(lines)
            key = secrets.token_hex(8)
            record = dict(id=key, report=True, created=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
                          sources=[baseline, id] if baseline else [id], lines=lines)
            save(self.w.root / (key + ".json"), record)
            self.w.reports[key] = record
            return {"id": key}

    def report(self, id):
        with self.w.lock:
            if id not in self.w.reports:
                raise Problem("Report unavailable.")
            return reports.render(self.w.reports[id]["lines"])

    def delete_report(self, id):
        with self.w.lock:
            if id not in self.w.reports:
                raise Problem("Report unavailable.")
            (self.w.root / (id + ".json")).unlink()
            del self.w.reports[id]
            return {}

"""Workspace operations take opaque identifiers. Paths and providers are never client options."""

from functools import partial
import secrets
import time

from ..observatory import clean
from . import impact, source_choice, builder, claims, discovery, experiments, grading, imports, operations, payment_live, payments, procurement, publisher, reports
from . import selection, source_tools
from .engine import ACTIVE, Problem, comparison, save, scan_diagnostic


def header(record):
    view = record["view"] or {}
    return {k: record[k] for k in ("id", "seq", "state", "label", "started", "settings", "imported", "elapsed")} | {
        "diagnostic": scan_diagnostic(record),
        "targeted": bool((record.get("selection") or {}).get("targeted")),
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
    if record.get("kind") == "source":
        if issue := source_tools.catalogue_issue(record):
            data["catalogueIssue"] = issue
    if advice := publisher.recommendation(data):
        data["publisher"] = advice
    if record.get("kind") == "agent":
        if checks := payments.grouped(record):
            data["grouped"] = checks
        data["reviewEvidence"] = reports.review_evidence(record)
        mode = record["settings"].get("evidence")
        if mode and not mode.startswith("fix-"):
            data["guideRequests"] = reports.guide_requests(record)
            if tracking := reports.visibility(record):
                data["visibility"] = tracking
    if "selection" in record and record["state"] == "finished":
        data["selection"] = record["selection"]
    return data


class Actions:
    def __init__(self, workspace):
        self.w = workspace
        self.actions = dict(sourceImpact=self.source_impact, findSource=partial(source_choice.start, workspace),
                            paymentStudy=partial(payment_live.study, workspace),
                            procurement=partial(payment_live.start, workspace), assess=partial(grading.assess, workspace), studyPlan=self.study_plan, discover=partial(discovery.start, workspace),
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

    def source_impact(self, file, persist=False):
        from .terminal import load
        if type(persist) is not bool or not isinstance(file,str) or len(file.encode()) > 65536:
            raise Problem("Use a private impact manifest up to 64 KiB.")
        try:
            plan = load(file)
        except (ValueError, RecursionError):
            raise Problem("Choose a valid impact JSON manifest.") from None
        with self.w.lock:
            result = impact.assess(self.w,plan)
            lines = impact.lines(result)
            response = dict(assessment=result, **reports.render(lines))
            if persist:
                key = secrets.token_hex(8)
                sources = [rid for g in plan["groups"] for matrix in g.values()
                           for rotation in matrix for rid in rotation if rid in self.w.records]
                record = dict(id=key, report=True, created=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
                              sources=sources, lines=lines)
                save(self.w.root / (key + ".json"), record)
                self.w.reports[key] = record
                response["report_id"] = key
            return response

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
                if step["op"] == "find-source":
                    step = dict(step, digest=self.w.lookup(step["source"]).get("selectionDigest", ""))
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
            return dict(attachCLI=getattr(self, "attach_cli", False), procurement=payment_live.capabilities(self.w),
                        discovery=discovery.capabilities(self.w), models=self.w.models, sites=list(map(str, self.w.sites)),
                        active=None if building else self.w.active, building=building,
                        runs=[header(row) for row in self.w.records.values()],
                        reports=[{k: r[k] for k in ("id", "created", "sources")} for r in self.w.reports.values()])

    def read(self, id, baseline="", cursor=None, models=False):
        with self.w.lock:
            row = self.w.lookup(id)
            if type(models) is not bool or models and (not baseline or baseline == id or
                    row.get("kind") != "agent" or row["state"] != "finished"):
                raise Problem("Model comparison requires two distinct finished agent tests.")
            if cursor == row["seq"]:
                return {"seq": cursor, "state": row["state"]}
            result = {"run": public(row)}
            if row.get("kind") == "questions" and row["state"] == "finished":
                view, url = row["view"], row["settings"]["url"]
                result["run"]["aggregateIds"] = [
                    q["id"] for q in view["questions"] if operations.eligible(url, view["platform"], q)
                ] if any(url == str(origin) + "/" for origin in self.w.sites) else []
                procurement_ids = [
                    q["id"] for q in view["questions"] if procurement.eligible(url, view["platform"], q)
                ] if any(url == str(origin) + "/" for origin in self.w.sites) else []
                if procurement_ids:
                    result["run"]["procurementIds"] = procurement_ids
                    result["run"]["aggregateIds"].extend(procurement_ids)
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
                if row.get("kind") == "source":
                    result["delta"] = source_choice.compare(old, row)
                    return result
                if row.get("kind") == "procurement":
                    result["delta"] = payment_live.paired(old["view"]["rows"], (row["view"] or {}).get("rows", []))
                    if impact := publisher.impact(old,row,result["delta"]):
                        result["delta"]["publisher"] = impact
                    return result
                if row.get("kind") == "discovery":
                    linked = (row["settings"]["arms"] == ["continuation"] and "guided" in old["settings"]["arms"]
                              and "continuation" not in old["settings"]["arms"])
                    result["delta"] = discovery.paired(old["view"]["rows"], (row["view"] or {}).get("rows", []), linked)
                    if linked:
                        result["delta"]["linkBaseline"] = True
                    return result
                if row.get("kind") == "agent":
                    result["delta"] = experiments.comparison(self.w, old, row, models=models)
                    if models and result["delta"]["comparable"]:
                        result["delta"]["models"] = [discovery.LABELS.get(r["settings"]["model"], alias)
                                                     for r, alias in ((old, "Model A"), (row, "Model B"))]
                    return result
                if row["state"] not in ACTIVE and row["state"] != "finished":
                    result["delta"] = dict(notes=["Partial record. No change verdict."], paired=False,
                                           changes={}, unchanged=0, provisional=False)
                elif id in self.w.docs:
                    result["delta"] = comparison(self.w.docs[baseline], self.w.docs[id], row["state"] != "finished")
                    if metadata := selection.changes(old, row):
                        result["delta"]["metadata"] = metadata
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
                    names += ("trace.jsonl", grading.REPLIES, grading.ASSESSMENTS, procurement.PROOF)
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

    def preview(self, id, baseline="", persist=False, models=False):
        with self.w.lock:
            data = self.read(id, baseline, models=models)
            if models and not data["delta"]["comparable"]:
                raise Problem("No paired model report. " + ", ".join(data["delta"]["why"]))
            if data["run"]["state"] in ACTIVE:
                raise Problem("Wait for the run to finish.")
            if data["run"]["state"] != "finished" and baseline:
                raise Problem("Partial runs can only generate a single-run report.")
            if data["run"]["kind"] == "questions":
                raise Problem("Run an agent test to produce a report.")
            summarize = reports.agent_summary if data["run"]["kind"] == "agent" else reports.summary
            if data["run"]["kind"] == "discovery":
                summarize = discovery.summary
            if data["run"]["kind"] == "source":
                summarize = source_choice.summary
            if data["run"]["kind"] == "procurement":
                summarize = payment_live.summary
            lines = summarize(data["run"], data.get("before"), data.get("delta"))
            lines.extend(publisher.lines(data["run"],data.get("delta")))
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

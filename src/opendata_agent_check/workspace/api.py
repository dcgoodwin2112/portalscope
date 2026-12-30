"""Workspace operations take opaque identifiers. Paths and providers are never client options."""

from functools import partial
import secrets
import time

from ..observatory import clean
from . import grant_review, impact, source_choice, builder, claims, discovery, experiments, grading, imports, operations, payment_live, payments, procurement, publisher, reports
from . import continuity, evaluations, planning, profiles, regression, selection, source_tools
from .starter import starter
from .engine import ACTIVE, Problem, comparison, save, scan_diagnostic


SPECIALISTS = {
    "discovery": ["discover"],
    "procurement": ["procurement", "payments"],
    "source": ["find-source", "optimize"],
    "impact": ["impact"],
    "guidance": ["guidance"],
    "evidence": ["review", "claims", "grant-case", "compare-three"],
    "plans": ["export", "plan", "run"],
}


def header(record):
    view = record["view"] or {}
    return {k: record[k] for k in ("id", "seq", "state", "label", "started", "settings", "imported", "elapsed")} | {
        "diagnostic": scan_diagnostic(record),
        **({"failedChecks": sum(x["status"] == "fail" for x in view["rows"])}
           if not record.get("kind") and view.get("rows") else {}),
        **({"sourceResult": source_choice.result_label(record)}
           if record.get("kind") == "source" and record["state"] == "finished" else {}),
        "targeted": bool((record.get("selection") or {}).get("targeted")),
        "hasSuitability": bool((record.get("selection") or {}).get("suitability")),
        "configuration": record.get("configuration", ""),
        **({"evaluationRun": record["evaluationRun"]} if record.get("evaluationRun") else {}),
        **({"baselineOrigin": record["baselineOrigin"]} if record.get("baselineOrigin") else {}),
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
    if record.get("kind") == "discovery":
        data["searchReview"] = discovery.search_review(record)
        data["evidenceReview"] = grant_review.review(record, data["searchReview"])
    if record.get("kind") == "source":
        if issue := source_tools.catalogue_issue(record):
            data["catalogueIssue"] = issue
    if advice := publisher.recommendation(data):
        if data["kind"] == "check" and data["hasSuitability"] and not data["imported"]:
            advice["suitability"] = dict(command="suitability", scan=data["id"],
                                         help="Choose requirements. Add --baseline EARLIER to verify a change.")
        data["publisher"] = advice
    if record.get("kind") == "agent":
        # Include setup in sent totals. Task usage separately records budget charges.
        sent = [r for r in data["requests"] or [] if r["sent"]]
        protocol = sum((r.get("purpose") or "").startswith("mcp:") for r in sent)
        data["requestsSent"] = dict(portal=len(sent) - protocol, mcp=protocol)
        from . import pagination, targets
        if hints := pagination.summary(record):
            data["pagination"] = hints
        if tracked := targets.summary(record):
            data["targetVisibility"] = tracked
        if visibility := experiments.mcp_visibility(record):
            data["mcpVisibility"] = visibility
        if summary := experiments.access_summary(record):
            data["access"] = summary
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
        from . import search_check
        self.w = workspace
        self.actions = dict(searchCheck=partial(search_check.read,workspace), starter=starter, sourceImpact=self.source_impact, findSource=partial(source_choice.start, workspace),
                            paymentStudy=partial(payment_live.study, workspace),
                            procurement=partial(payment_live.start, workspace), assess=partial(grading.assess, workspace), studyPlan=self.study_plan, discover=partial(discovery.start, workspace),
                            guidanceReview=self.guidance_review, checkClaims=partial(claims.inspect, workspace), grantCase=claims.maximum_case,
                            repeatComparison=partial(claims.repeat, workspace), configuration=self.configuration,
                            regression=self.regression, variation=self.variation, intervention=self._web_intervention,
                            decision=self._web_decision, suitability=self.suitability,
                            metadataPlan=self.metadata_plan, summaryPlan=self.summary_plan,
                            performance=self.performance,
                            profiles=partial(profiles.listing, workspace),
                            saveProfile=partial(profiles.create, workspace),
                            deleteProfile=partial(profiles.delete, workspace),
                            saveEvaluation=partial(evaluations.save, workspace),
                            saveComparison=partial(planning.create, workspace), plannedDecision=self._web_planned,
                            retireEvaluation=partial(evaluations.retire, workspace),
                            evaluationPlan=partial(evaluations.preview, workspace),
                            runEvaluation=partial(evaluations.launch, workspace),
                            baselinePlan=partial(continuity.preview, workspace),
                            runBaseline=partial(continuity.launch, workspace),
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
        from .intervention import CHANGES
        with self.w.lock:
            draft = self.w.draft
            building = dict(id=draft.id, source=draft.source) if draft and draft.id == self.w.active else None
            named = evaluations.listing(self.w)
            runs = [header(row) for row in self.w.records.values()]
            # Never echo version strings from saved artifacts. The server repeats
            # this compatibility check on save, preview and launch.
            older = {r["id"] for r in runs if r["kind"] == "agent" and r["state"] == "finished"
                     and evaluations.needs_new_baseline(self.w, r["id"])}
            for r in runs:
                if r["id"] in older:
                    r["needsNewBaseline"] = True
            for e in named:
                if e["baseline"] in older:
                    e["needsNewBaseline"] = True
            active = {e["id"]: e["baseline"] for e in named}
            library = []
            for record in self.w.reports.values():
                entry = reports.list_entry(record)
                regression.describe(record, entry, active)
                entry["missingSources"] = [key for key in entry["sources"] if key not in self.w.records]
                library.append(entry)
            return dict(attachCLI=getattr(self, "attach_cli", False), procurement=payment_live.capabilities(self.w),
                        discovery=discovery.capabilities(self.w), models=self.w.models, sites=list(map(str, self.w.sites)),
                        mcp=[grant.describe() for grant in self.w.mcp.values()],
                        active=None if building else self.w.active, building=building,
                        evaluations=named, specialists=SPECIALISTS, changes=CHANGES,
                        runs=runs,
                        reports=library)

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
            if row.get("kind") == "discovery":
                result["evidenceDecision"] = grant_review.headline(result["run"]["evidenceReview"]["contrasts"])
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
                    from .grant_comparison import comparisons
                    linked = (row["settings"]["arms"] == ["continuation"] and "guided" in old["settings"]["arms"]
                              and "continuation" not in old["settings"]["arms"])
                    result["delta"] = discovery.paired(old["view"]["rows"], (row["view"] or {}).get("rows", []), linked)
                    review = result["run"]["evidenceReview"]
                    review["baseline"] = comparisons(row, review, result["before"], linked)
                    result["evidenceDecision"] = grant_review.headline(review["baseline"])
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
            receipt = record.get("selection")
            # Reloading a damaged scan drops its selection but retains the digest.
            if receipt or record.get("selectionDigest"):
                from . import search_check
                history = search_check.read(self.w)
                possible_source = not receipt or (receipt.get("targeted") and len(receipt.get("items", ())) <= 1)
                if history["unavailable"] and possible_source:
                    raise Problem("Cannot verify search links. Recover the search checks before removing a possible source scan.")
                if any(row["scan"] == id for row in history["checks"]):
                    raise Problem("First remove the linked search checks with search-check remove CHECK --confirm CHECK.")
            if any(id in (r["id"], e["source"]) for r, e in evaluations.entries(self.w)):
                raise Problem("Retire the named evaluation before removing its baseline or questions.")
            if any(record.get("evaluationRun") == e["id"] and "comparison" in e
                   for _, e in evaluations.entries(self.w)):
                raise Problem("Retire the evaluation before removing its comparison history.")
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
            if baseline == id:
                raise Problem("Select two distinct runs.")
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
            return {"id": self._snapshot(lines, [baseline, id] if baseline else [id])}

    def _snapshot(self, lines, sources, *, check=None):
        key = secrets.token_hex(8)
        record = dict(id=key, report=True, created=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
                      sources=sources, lines=lines)
        if check is not None:
            record["check"] = check
        save(self.w.root / (key + ".json"), record)
        self.w.reports[key] = record
        return key

    def summary_plan(self, id, dataset=None, file=None):
        from .annual import assess
        from .diagnosis import attach
        with self.w.lock:
            record = self.w.lookup(id)
            if scan_diagnostic(record):
                raise Problem("Choose a scan that received portal responses.")
            result = assess(record, dataset=dataset, file=file)
            return attach(result) if file is not None else result

    def metadata_plan(self, id, evidence):
        from .metadata import assess
        from .diagnosis import attach
        from . import observations
        with self.w.lock:
            record = self.w.lookup(id)
            if scan_diagnostic(record):
                raise Problem("Choose a scan that received portal responses.")
            if isinstance(evidence, dict) and "trials" in evidence:
                inputs = evidence.copy()
                trials = inputs.pop("trials")
                result = assess(record, inputs)
                summary = observations.assess(result, trials)
                summary["markdown"] = observations.markdown(summary)
                return attach(dict(result, trialReview=summary))
            return attach(assess(record, evidence))

    def suitability(self, id, requirements=None, dataset=None, persist=False, baseline=None, profile=None):
        from . import suitability
        if type(persist) is not bool:
            raise Problem("Choose whether to save a report.")
        with self.w.lock:
            if profile is not None:
                if requirements is not None:
                    raise Problem("Choose a saved profile or inline requirements, not both.")
                requirements = profiles.resolve(self.w, profile)
            if baseline is None:
                result = suitability.assess(self.w.lookup(id), requirements, dataset)
                render, sources = suitability.lines, [id]
            else:
                result = suitability.compare(self.w.lookup(baseline), self.w.lookup(id), requirements, dataset)
                render, sources = suitability.comparison_lines, [baseline, id]
            if persist:
                result["report_id"] = self._snapshot(render(result), sources)
            return result

    def performance(self, repeat, scan, profile, persist=False):
        from . import performance
        if type(persist) is not bool:
            raise Problem("Choose whether to save the comparison.")
        with self.w.lock:
            result = performance.assess(self.w, repeat, scan, profile)
            if persist:
                sources = [result[k] for k in ("origin","source","baseline","scan","repeat")]
                result["report_id"] = self._snapshot(performance.lines(result), sources)
            return result

    def _web_planned(self, id, persist=False, expected=None):
        with self.w.lock:
            return self._web_decision(*planning.planned(self.w, id), persist=persist, expected=expected)

    def planned(self, id, persist=False):
        with self.w.lock:
            return self.decision(*planning.planned(self.w, id), persist=persist)

    def _web_decision(self, edited, controls, restored, change, min_coverage, max_losses, persist=False, expected=None):
        if expected is None and persist:
            raise Problem("Preview the decision report before saving.")
        return self.decision(edited, controls, restored, change, min_coverage, max_losses, persist, expected)

    def decision(self, edited, controls, restored, change, min_coverage, max_losses, persist=False, expected=None):
        from . import decision
        if type(persist) is not bool:
            raise Problem("Choose whether to save the decision report.")
        with self.w.lock:
            result = decision.assess(self.w, edited, controls, restored, change, min_coverage, max_losses)
            self._comparison_note(result, edited, controls, restored, change, (min_coverage, max_losses))
            if expected is not None and result["fingerprint"] != expected:
                raise Problem("Limits, history or evidence changed. Preview the report again.")
            if persist:
                sources = [result["baseline"], *result["repeats"]]
                result["report_id"] = self._snapshot(decision.lines(result), sources)
            return result

    def _comparison_note(self, result, edited, controls, restored, change, limits=None):
        from . import studies
        note = planning.describe(self.w, edited, controls, restored, change, limits)
        if note:
            result["comparison"] = note
            if note["matches"] and not note["complete"]:
                planning.withhold_range(result)
            result["fingerprint"] = studies.digest(["planned/1", result["fingerprint"], note])

    def _web_intervention(self, edited, controls, restored, change, persist=False, expected=None):
        if persist and expected is None:
            raise Problem("Preview the controlled comparison before saving.")
        return self.intervention(edited, controls, restored, change, persist, expected)

    def intervention(self, edited, controls, restored, change, persist=False, expected=None):
        from . import intervention
        if type(persist) is not bool:
            raise Problem("Choose whether to save the comparison.")
        with self.w.lock:
            result = intervention.assess(self.w, edited, controls, restored, change)
            self._comparison_note(result, edited, controls, restored, change)
            if expected is not None and result["fingerprint"] != expected:
                raise Problem("Repeat history or evidence changed. Compare the saved runs again.")
            if persist:
                sources = [result["baseline"], *result["repeats"]]
                result["report_id"] = self._snapshot(intervention.lines(result), sources)
            return result

    def variation(self, repeats, persist=False, expected=None):
        from . import variation
        if type(persist) is not bool:
            raise Problem("Choose whether to save the repeat comparison.")
        with self.w.lock:
            result = variation.assess(self.w, repeats)
            if expected is not None and expected != result["fingerprint"]:
                raise Problem("Repeat history or evidence changed. Compare the saved runs again.")
            if persist:
                result["report_id"] = self._snapshot(variation.lines(result), [result["baseline"], *repeats])
            return result

    def regression(self, id, min_coverage, max_losses, persist=False):
        if type(persist) is not bool:
            raise Problem("Choose whether to save a report.")
        with self.w.lock:
            result = regression.assess(self.w, id, min_coverage, max_losses)
            if persist:
                check = regression.snapshot(result, self.w.lookup(id)["evaluationRun"])
                result["report_id"] = self._snapshot(regression.lines(result), [result["baseline"], id], check=check)
            return result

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

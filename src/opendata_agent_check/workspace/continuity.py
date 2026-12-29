"""Reviewed upgrade handoff. The new trial has no paired baseline or inherited authority."""
from . import evaluations, experiments, studies
from .engine import Problem

PURPOSES = {
    "future": "Use the current portal state for future changes only.",
    "restored": "I restored the original portal state and verified it before this test.",
}
NOTICE = ("One new test using the selected questions. No portal contact during preview. "
          "Old and new results are separate. No controls, limits from a comparison plan or approvals carry over. "
          "Inspect the finished test before saving it under a new evaluation name.")


def preview(w, id, nonce, purpose):
    with w.lock:
        if not isinstance(purpose, str) or purpose not in PURPOSES:
            raise Problem("Choose future changes or confirm a verified restoration.")
        row, item, previous = evaluations.review(w, id, nonce, new_series=True)
        step = dict(previous["steps"][0], baseline="", trace=False)
        data = studies.validate(w, studies.recipe(step), row["settings"]["url"])
        if data["steps"] != [step] or data["bounds"] != previous["bounds"]:
            raise Problem("Review the changed settings in a new test.")
        origin = dict(evaluation=id, purpose=purpose)
        info = w.root.stat()
        approval = studies.digest(["baseline/1", info.st_dev, info.st_ino, nonce, item["pin"],
                                   origin, evaluations.record.__version__, data["approval"]])
        return dict(data, request_id=nonce, approval=approval, baselineOrigin=origin,
                    declaration=PURPOSES[purpose], notice=NOTICE,
                    **evaluations.identity_notice(w, row))


def launch(w, id, nonce, purpose, approval, consent=None):
    with w.lock:
        data = preview(w, id, nonce, purpose)
        if approval != data["approval"]:
            raise Problem("Preview the new baseline again and use the same request ID and purpose.")
        if data["recipients"] and consent != approval:
            raise Problem("Confirm model disclosure with the new baseline approval.")
        step = data["steps"][0]
        args = {k: v for k, v in step.items() if k not in ("op", "digest")}
        result = experiments._start(w, None, None, data["baselineOrigin"], nonce, **args,
                                    consent=bool(data["recipients"]), mcp_review=data["bounds"][0].get("mcp"))
        return dict(result, baselineOrigin=data["baselineOrigin"])

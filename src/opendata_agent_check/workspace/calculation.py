"""Verify delivery and trial identity in historical grant studies."""

from ..tasks import shown

CHALLENGES = tuple(name for name in shown.GRANT_MODES if name.startswith("fix-"))


def fixed_complete(mode, journey, trial):
    """Only a confirmed, tool-free follow-up can add a second completed turn."""
    if not delivered(mode, journey):
        return False
    turns = 2 if journey.get("evidenceRetry") else 1
    return (trial.get("turns") == journey.get("turns") == turns
            and trial.get("requests", 0) >= turns and not trial.get("tool_calls"))


def verified_delivery(call):
    """A verified operation only counts as evidence once its complete data was shown."""
    return bool(call.get("state") == "returned" and call.get("shown") and call.get("data")
                and call.get("verified") and call.get("clipped") is False
                and call.get("chars", 0) > 0 and call.get("requests"))


def delivered(mode, journey):
    """Only a written, tool-free request can carry this mode's summary and optional count."""
    return (mode in CHALLENGES and isinstance(journey, dict) and journey.get("sent") is True
            and journey.get("fixedEvidence") is True
            and journey.get("draftResult") is mode.endswith("-result") and journey.get("calls") == []
            and (not journey.get("evidenceRetry") or (
                mode in shown.GRANT_ALIGN and journey.get("evidenceRetry") is True)))


def matches_trial(mode, path, trial, number):
    """Bind fixed delivery to the canonical trial, including unsent and interrupted attempts."""
    if (not isinstance(path, dict) or path.get("trial") != number or path.get("number") != 1
            or path.get("condition") != trial["condition"] or path.get("attempt") != trial["attempt"]
            or path.get("turns") != trial["turns"] or trial["tool_calls"] or path.get("calls") != []):
        return False
    if trial.get("reason") == "manual-review":
        return fixed_complete(mode, path, trial)
    if trial["requests"]:
        return (delivered(mode, path) and trial["turns"] <= 1 + int(bool(path.get("evidenceRetry")))
                and (not path.get("evidenceRetry") or trial["turns"] >= 1 and trial["requests"] >= 2))
    if path.get("evidenceRetry"):
        return False
    return path.get("sent") is False and "fixedEvidence" not in path and "draftResult" not in path

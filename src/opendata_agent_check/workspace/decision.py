"""Read-only decision support. The existing pairwise check is the sole gate."""

from . import effort, intervention, regression, studies
from .engine import Problem


def _evidence(method, controls, identical):
    """Classify support for a control range, independently of the loss limit."""
    if not method["planned"]:
        return "excluded", "No automatically graded attempts. Include a verifiable reference before retesting."
    if any(r["correct"] is None for r in method["runs"]):
        return "excluded", "Method excluded from the shared comparison. Check compatibility before rerunning."
    if method["coverage"] != "complete":
        return "incomplete", "Incomplete shared evidence. Review the missing or unverified grades before retesting."
    if identical:
        return "duplicate", "Identical results. Check that each record represents a separate run."
    if not controls:
        return "unassessed", "Variation unassessed. Add unchanged or verified restored controls."
    if controls == 1:
        return "single", "One control is descriptive only. Add another control to see the observed range."
    return "observed", "Observed range only. Repeat the comparison before generalizing."


def _pair_lines(pair):
    matched, planned = pair["matched"], pair["planned"]
    if not planned:
        return ["No automatically graded attempts. Coverage unavailable."]
    unit = "attempt" if planned == 1 else "attempts"
    lines = [f"{matched} of {planned} {unit} matched · {planned-matched} unmatched"]
    if matched:
        lines += [f"Correct on matched attempts · Baseline {pair['before']} · Edited {pair['after']}",
                  f"{pair['gained']} gained · {pair['lost']} lost"]
    else:
        lines.append("No matched score. Gains and losses unavailable.")
    lines.append(f"Previously correct without a match · {pair['unmatched_correct']}")
    if not pair["covered"]:
        lines.append("Below required coverage.")
    if pair["exceeded"]:
        lines.append("Loss limit exceeded.")
    return lines + pair["reasons"]


def assess(w, edited, controls, restored, change, min_coverage, max_losses):
    data = intervention.assess(w, edited, controls, restored, change, allow_uncontrolled=True)
    gate = regression.assess(w, edited, min_coverage, max_losses)
    if (gate["decision"] == "incompatible" or gate["baseline"] != data["baseline"]
            or len(gate["methods"]) != len(data["methods"])):
        raise Problem("The edited run and baseline are incompatible.")
    for method, pair in zip(data["methods"], gate["methods"], strict=True):
        if pair["method"] != method["method"] or pair["planned"] != method["planned"]:
            raise Problem("The methods or planned attempts differ between assessments.")
        state, advice = _evidence(method, data["controls"], data["identical"])
        method.update(evidence=state, advice=advice, pair_lines=_pair_lines(pair))
    available = sum(m["evidence"] == "observed" for m in data["methods"])
    total = len(data["methods"])
    unit = "method" if total == 1 else "methods"
    evidence = (f"Observed control range available for {available} of {total} {unit}."
                if available else "Insufficient evidence for a control range.")
    if not data["controls"]:
        evidence = "Variation unassessed. No unchanged or restored controls were selected."
    limits = f"Per method · Minimum coverage {min_coverage}% · Maximum losses {max_losses}"
    caution = ("Some files are identical. Verify that the selected runs are independent before relying on this check."
               if data["identical"] else "")
    data.update(title="Decision report", gate=gate, limits=limits, evidence=evidence, caution=caution,
                verdict=regression.TITLES[gate["decision"]])
    # The complete gate payload includes the two exact limits, even if the verdict stays the same.
    data["effort"] = effort.summary(w, data, gate)
    data["fingerprint"] = studies.digest(["decision/2", data["fingerprint"], gate, data["effort"]])
    return data


def lines(result):
    # Never copy regression.lines(), which includes private run IDs and a digest.
    gate = result["gate"]
    out = ["# Decision report", f"{result['platform']} · {result['runner']} · {result['change']}"]
    if result.get("comparison"):
        headline, *details = result["comparison"]["lines"]
        out += ["## Comparison plan · " + headline, *details,
                "## Regression check · Baseline vs edited only",
                result["verdict"] + " · " + gate["reason"]]
    else:
        out += ["## Regression check · " + result["verdict"], gate["reason"]]
    if result["caution"]:
        out.append(result["caution"])
    out += [result["limits"], "## Control evidence · All selected runs", result["evidence"], result["notice"],
            "Run order · " + " → ".join(result["roles"]),
            f"Selected {result['selected']} of {result['finished']} finished {'repeat' if result['finished'] == 1 else 'repeats'} in history.",
            f"Manual questions excluded · {result['manual']}"]
    for method in result["methods"]:
        name = method["method"]
        unit = "attempt" if method["planned"] == 1 else "attempts"
        out += [f"## {name} · Baseline vs edited", *method["pair_lines"],
                f"## {name} · All selected runs", method["advice"],
                f"{method['common']} of {method['planned']} planned {unit} shared · {method['excluded']} excluded"]
        if method["reason"]:
            out.append(method["reason"])
        if method["switched"] is not None:
            out.append(f"Changed correctness at least once · {method['switched']} of {method['common']} shared")
        if method["contrast"]["edited_net"] is not None:
            out.append(method["contrast"]["summary"])
        out.extend(intervention.run_lines(result["roles"], method))
    if "effort" in result:
        out.extend(effort.lines(result["roles"], result["effort"]))
    return out + ["## How to read the evidence",
                  "Only the baseline and edited run determine the regression check. Gains never cancel losses. "
                  "Unmatched attempts affect coverage. A completed no-answer counts as unsuccessful.",
                  "The shared counts require the same graded question, reference and attempt number across every run. "
                  "Net is gains minus losses from baseline. An observed range is descriptive and cannot establish "
                  "statistical significance or justify rollout by itself."]

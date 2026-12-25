"""Retrospective, per-method decisions on fixed named evaluations."""

from .. import compare
from . import evaluations, experiments, studies
from .engine import IDENTIFIER, Problem, read_file

TITLES = {"within-limits": "Within limits", "regression": "Regression",
          "insufficient": "Insufficient coverage", "incompatible": "Incompatible results"}
METHODS = {experiments.DIRECT: "Direct", experiments.GUIDED: "Guided", "mcp": "MCP"}


def method(name, questions, attempts, left, right, row, minimum, maximum):
    """Keep all planned graded slots, even those absent from both runs."""
    planned = len(questions) * attempts
    asked, repeated = compare._asked(left), compare._asked(right)
    original = compare._done(left, name, questions & asked.keys(), attempts)
    pairs = row["pairs"] if row else 0
    gained = row["movement"]["gained"] if row else 0
    lost = row["movement"]["lost"] if row else 0
    before = row["before"] if row else 0
    reasons = []
    if not planned:
        reasons.append("No automatically graded questions.")
    elif not row:
        reasons.append("Method unavailable for comparison.")
    else:
        admitted = questions & asked.keys() & repeated.keys()
        changed = sum(asked[q] != repeated[q] for q in admitted)
        missing = (len(questions) - len(admitted)) * attempts
        incomplete = planned - missing - changed * attempts - pairs
        if missing:
            reasons.append(f"Question unavailable or unverified in at least one run · {missing}")
        if changed:
            reasons.append(f"Different question or answer fingerprint · {changed * attempts}")
        if incomplete:
            reasons.append(f"Missing graded completion in at least one run · {incomplete}")
    if len(original) * 100 < planned * minimum:
        reasons.append("The baseline alone falls short of the required coverage.")
    return dict(method=METHODS[name], planned=planned, matched=pairs, before=before,
                after=row["after"] if row else 0, gained=gained, lost=lost,
                unmatched_correct=sum(original.values()) - before, reasons=reasons,
                covered=pairs > 0 and pairs * 100 >= planned * minimum, exceeded=lost > maximum)


def assess(w, id, min_coverage, max_losses):
    if (type(min_coverage) is not int or not 1 <= min_coverage <= 100
            or type(max_losses) is not int or not 0 <= max_losses <= 45):
        raise Problem("Use whole numbers for coverage (1–100%) and losses (0–45) per method.")
    current = w.lookup(id)
    if current.get("kind") != "agent" or not current.get("evaluationRun") or current["state"] != "finished":
        raise Problem("Choose a finished repeat of an active named evaluation.")
    old, item = evaluations.find(w, current["evaluationRun"])
    plan, pin = evaluations.definition(w, old)
    if pin != item["pin"]:
        raise Problem("The fixed baseline or its dependencies changed.")
    try:
        raw = read_file(w.root / id, "results.json", compare.MAX_BYTES)
    except OSError:
        raise Problem("The repeat results are missing.") from None
    if id not in w.docs or experiments.digest(raw) != current["digest"]:
        raise Problem("The repeat results changed.")
    platform = {"dkan": "DKAN", "ckan": "CKAN"}.get(old["view"]["platform"], "Portal")
    runner = "Scripted check" if old["settings"]["model"] == "scripted" else "Local model"
    stamp = studies.digest(["regression/1", pin, current["digest"], min_coverage, max_losses])
    result = dict(id=id, baseline=old["id"], platform=platform, runner=runner, fingerprint=stamp,
                  min_coverage=min_coverage, max_losses=max_losses,
                  decision="incompatible", methods=[], reason="The repeat differs from the fixed trial settings.")
    step = plan["steps"][0]
    if (studies.TRIALS | studies.export(w, id)["steps"][0] != step
            or current["settings"]["url"] != old["settings"]["url"]):
        return result
    delta = experiments.comparison(w, old, current)
    if not delta["comparable"]:
        return dict(result, reason="Target, platform, model or grading settings differ.")
    left, right = (w.docs[r["id"]]["tasks"] for r in (old, current))
    if any(left.get(k) != right.get(k) for k in ("guidance_requested", "aggregate_tools", "scope_guide", "page_guidance", "count_guidance",
                                                  "manual_prompt", "tool_version")):
        return dict(result, reason="Guidance, tools or evaluation versions differ.")
    selected = set(step["selected"])
    names, attempts = step["conditions"], step["attempts"]
    if (not names or set(names) - METHODS.keys() or not 1 <= attempts <= compare.MAX_ATTEMPT
            or any(t["limits"]["attempts"] != attempts or {q["id"] for q in t["questions"]} != selected
                   for t in (left, right))):
        return result
    manual = {q["id"] for q in old["view"]["questions"]
              if q["id"] in selected and (q.get("grading") or {}).get("mode") == "manual"}
    if any(question in manual for question, _, _ in delta["matched"]):
        return dict(result, reason="Manual review and automatic grading disagree.")
    rows = {r["condition"]: r for r in delta["conditions"]}
    methods = [method(name, selected - manual, attempts, left, right, rows.get(name), min_coverage, max_losses)
               for name in names]
    result.update(methods=methods, manual=len(manual))
    if not all(m["covered"] for m in methods):
        reason = "Every method needs enough matched attempts."
        over = [m["method"] for m in methods if m["exceeded"]]
        if over:
            reason += " Loss limit exceeded by " + " and ".join(over) + "."
        return dict(result, decision="insufficient", reason=reason)
    if any(m["exceeded"] for m in methods):
        return dict(result, decision="regression", reason="A method lost more correct answers than allowed.")
    reason = "All methods meet both limits."
    if any(m["unmatched_correct"] for m in methods):
        reason += " Some previously correct attempts have no match and are excluded from losses."
    return dict(result, decision="within-limits", reason=reason)


def snapshot(result, evaluation):
    """Small, name-free description independent of future evaluation changes."""
    return dict(evaluation=evaluation, baseline=result["baseline"], repeat=result["id"],
                decision=result["decision"], min_coverage=result["min_coverage"],
                max_losses=result["max_losses"], platform=result["platform"], runner=result["runner"])


def describe(record, entry, active):
    """Refuse partial, malformed or unrelated metadata. Never reconstruct a verdict."""
    check = record.get("check")
    if (entry["title"] != "Regression check" or type(check) is not dict
            or set(check) != {"evaluation", "baseline", "repeat", "decision", "min_coverage",
                              "max_losses", "platform", "runner"}
            or any(not isinstance(check[k], str) or not IDENTIFIER.fullmatch(check[k])
                   for k in ("evaluation", "baseline", "repeat"))
            or [check["baseline"], check["repeat"]] != entry["sources"]
            or check["baseline"] == check["repeat"]
            or check["platform"] not in ("DKAN", "CKAN", "Portal")
            or check["runner"] not in ("Scripted check", "Local model")
            or not isinstance(check["decision"], str) or check["decision"] not in TITLES
            or type(check["min_coverage"]) is not int or not 1 <= check["min_coverage"] <= 100
            or type(check["max_losses"]) is not int or not 0 <= check["max_losses"] <= 45):
        return
    entry["check"] = dict(check, retired=active.get(check["evaluation"]) != check["baseline"])


def lines(result):
    out = ["# Regression check", "## " + TITLES[result["decision"]], result["reason"],
           f"{result['platform']} · {result['runner']}",
           f"Baseline {result['baseline']} · Repeat {result['id']}",
           f"Evidence and limits · {result['fingerprint'][:16]}",
           f"Per method · Minimum coverage {result['min_coverage']}% · Maximum losses {result['max_losses']}"]
    for m in result["methods"]:
        out += [f"## {m['method']} · {m['matched']} of {m['planned']} matched",
                f"Correct on matched attempts · Baseline {m['before']} · Repeat {m['after']}",
                f"{m['gained']} gained · {m['lost']} lost · {m['unmatched_correct']} previously correct without a match"]
        if not m["covered"]:
            out.append("Below required coverage.")
        if m["exceeded"]:
            out.append("Loss limit exceeded.")
        out.extend("- " + text for text in m["reasons"])
    if result.get("manual"):
        out.append(f"Manual questions excluded from coverage · {result['manual']}")
    out += ["## Reading this check",
            "Each graded question and attempt counts separately. A correct answer followed by a wrong answer "
            "or a completed no-answer is a loss. Gains never cancel losses. Incomplete attempts affect coverage only.",
            "This check describes one repeat under the selected limits. It cannot establish what caused a change."]
    return out

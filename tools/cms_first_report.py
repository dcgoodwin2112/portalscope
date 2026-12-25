"""Report matched source checks and adaptive routes from closed private receipts."""
import argparse
from collections import Counter
import json

from tools import cms_first_score as study, cms_confirm_report as previous

b, t, require = study.b, study.t, study.require
ARMS = study.ARMS
PAIRS = (("fixed", "specific"), ("fixed", "first"), ("specific", "both"), ("fixed", "both"))


def check_verdict(check, strict):
    require(check["fixed"] == check["raw"] or check["raw"] == "invalid")
    require(check["fixed"] == check["verdict"] or (
        strict and check["fixed"] == "accepted" and check["verdict"] in ("mismatch", "uncertain")))


def audit_route(row, fixed):
    first, last = fixed["initial"], fixed["query"]
    require(row["initial"] == first and row["distinct"] == (first != last))
    require(row["finalRank"] == fixed["rank"] and row["firstRank"] == fixed["firstRank"])
    adaptive = row["arm"] in ("first", "both")
    expected = [("final", last)]
    if first == last or (adaptive and first):
        expected = [("first", first)]
        if first != last and last and row["history"][0]["verdict"] != "accepted":
            expected.append(("final", last))
    require([(h["step"], h["term"]) for h in row["history"]] == expected)
    if first == last or expected[-1][0] == "final":
        require(row["proposed"] == fixed["proposed"] and row["ids"] == fixed["ids"])


def audit(row):
    history = row["history"]
    require(1 <= len(history) <= 2)
    end = history[-1]
    require(row["repairs"] == sum(x["raw"] == "invalid" for x in history))
    require(row["fallback"] == (len(history) == 2))
    adaptive = row["arm"] in ("first", "both")
    if row["fallback"]:
        require(adaptive and row["distinct"] and history[0]["step"] == "first")
        require(history[0]["verdict"] != "accepted" and end["step"] == "final")
        require(history[0]["term"] and end["term"] and history[0]["term"] != end["term"])
    require(row["early"] == (row["distinct"] and end["step"] == "first" and end["verdict"] == "accepted"))
    require(not row["early"] or adaptive)
    require(end["term"] == row["query"] and end["proposed"] == row["proposed"])
    require(end["verdict"] == row["verdict"] and end["raw"] == row["raw"])
    require(row["selected"] == (row["proposed"] if end["verdict"] == "accepted" else None))
    require(row["right"] == bool(row["selected"] and row["selected"] == t.TASKS[row["key"]].key))
    require(row["wrong"] == bool(row["selected"] and not row["right"]))
    require(not row["supported"] or row["right"])
    for check in history:
        check_verdict(check, row["arm"] in ("specific", "both"))


def totals(rows):
    stats = previous.counts(rows)
    first_only = [r for r in rows if r["firstRank"] and not r["finalRank"]]
    steps = [x for r in rows for x in r["history"]]
    stats.update(distinct=sum(r["distinct"] for r in rows),
                 firstRejectedRight=sum(r["fallback"] and r["history"][0]["proposed"] == t.TASKS[r["key"]].key
                                        for r in rows),
                 firstOnly=len(first_only), retained=sum(r["right"] for r in first_only),
                 recovered=sum(bool(r["supported"]) for r in first_only),
                 early=sum(r["early"] for r in rows), earlyWrong=sum(r["early"] and r["wrong"] for r in rows),
                 earlySupported=sum(r["early"] and bool(r["supported"]) for r in rows),
                 fallback=sum(r["fallback"] for r in rows),
                 allChecks=sum(bool(x["proposed"]) for x in steps),
                 allRepairs=sum(r["repairs"] for r in rows),
                 vetoes=sum(x["fixed"] != x["verdict"] for x in steps))
    return stats


def paired(left, right, same_proposals):
    fields = ["supported", "wrong"]
    if same_proposals:
        fields += ["verifiedCorrect", "blockedRight"]
    result = {f: previous.paired(left, right, f) for f in fields}
    before = {(x["key"], x["repeat"]): x for x in left}
    result["lostRight"] = sum(not x["right"] and before[x["key"], x["repeat"]]["right"] for x in right)
    result["newRight"] = sum(x["right"] and not before[x["key"], x["repeat"]]["right"] for x in right)
    return result


def opportunities(group, reference):
    first_only = [r for r in group if r["firstRank"] and not r["finalRank"]]
    result = {}
    for label, valid in (("replaced", True), ("invalidTerminal", False)):
        cases = [r for r in first_only if bool(reference[r["key"], r["repeat"]]["query"]) == valid]
        result[label] = dict(paths=len(cases), right=sum(r["right"] for r in cases),
                             supported=sum(bool(r["supported"]) for r in cases))
    result["validFinalSkipped"] = sum(r["early"] and bool(reference[r["key"], r["repeat"]]["query"])
                                      for r in group)
    return result


def model(rows):
    groups = {a: [r for r in rows if r["arm"] == a and r["kind"] != b.ABSENT] for a in ARMS}
    require(all(len(g) == 60 for g in groups.values()))
    reference = {(r["key"], r["repeat"]):r for r in groups["fixed"]}
    return dict(arms={a: totals(g) | opportunities(g, reference) for a, g in groups.items()},
                passes={a: [totals([r for r in g if r["repeat"] == j]) for j in (1, 2)]
                        for a, g in groups.items()},
                effects={a+"-"+z: paired(groups[a], groups[z], z == "specific") for a,z in PAIRS})


def diagnostic(tests):
    result = {}
    for model in b.MODELS:
        result[model] = {}
        for strict in (False, True):
            cells = {}
            for case in ("right", "topic", "level"):
                group = [x for x in tests if (x["model"], x["strict"], x["case"]) == (model, strict, case)]
                require(len(group) == len({(x["key"], x["repeat"]) for x in group}) == 16)
                for r in group:
                    check_verdict(r, strict)
                expected = "accepted" if case == "right" else "mismatch"
                require(all(x["correct"] == (x["verdict"] == expected) for x in group))
                cells[case] = dict(paths=len(group), correct=sum(x["correct"] for x in group),
                                   accepted=sum(x["verdict"] == "accepted" for x in group),
                                   blocked=sum(x["verdict"] != "accepted" for x in group),
                                   repairedAttempts=sum(x["raw"] == "invalid" for x in group),
                                   vetoes=sum(x["verdict"] != x["fixed"] for x in group),
                                   decisions=dict(Counter(x["verdict"] for x in group)))
            result[model]["specific" if strict else "scope"] = cells
    return result


def report(rows, tests, data):
    require(len(rows) == len({(x["site"], x["model"], x["repeat"], x["arm"], x["key"]) for x in rows}) == 1024)
    require(len(tests) == 192)
    fixed = {(r["site"], r["model"], r["repeat"], r["key"]):r for r in rows if r["arm"] == "fixed"}
    for r in rows:
        audit(r)
        audit_route(r, fixed[r["site"], r["model"], r["repeat"], r["key"]])
    result = dict(panel=diagnostic(tests), usage={})
    for stage in ("select", "verify", "fix", "answer"):
        tokens = [x["tokens"] for k, x in data.items() if k.startswith(stage+"-")]
        result["usage"][stage] = dict(calls=len(tokens), tokens=sum(tokens))
    require(sum(x["calls"] for x in result["usage"].values()) == len(data))
    for site in b.BASE:
        group = [r for r in rows if r["site"] == site]
        site_counts = {m: model([r for r in group if r["model"] == m]) for m in b.MODELS}
        for label, condition in (("all", lambda r:r["kind"] != b.ABSENT),
                                 ("absent", lambda r:r["kind"] == b.ABSENT),
                                 ("zero", lambda r:t.TASKS[r["key"]].expected == "0"),
                                 ("no_file", lambda r:r["kind"] == b.NOFILE),
                                 ("missing", lambda r:r["kind"] == b.MISSING)):
            site_counts[label] = {a: totals([r for r in group if r["arm"] == a and condition(r)]) for a in ARMS}
        result[site] = site_counts
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths", action="store_true", help="Include private search and diagnostic paths")
    rows, tests, data = study.collect()
    output = report(rows, tests, data)
    if parser.parse_args().paths:
        output.update(paths=rows, probes=tests)
    print(json.dumps(output, indent=2))

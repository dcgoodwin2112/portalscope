"""Compare private recordings once in Python. Only display fields leave this module."""

from collections import Counter

from .. import compare, tracepage
from . import checks, clean, data_visibility, guidance, replay, tasks, words

CHANGES = {"column-guidance": "Column guidance", "dataset-guidance": "Dataset guidance",
           "llms-txt": "llms.txt", "api-link": "API link", "other": "Other portal change"}
SOURCES = {"column-guidance": "table", "dataset-guidance": "dataset"}
ROLES = ("Before", "After", "Repeat")
DELIVERY = {"in-time": "in time", "unknown": "unknown", "late": "late", "cut": "cut from input",
            "unsent": "never sent", "absent": "absent", "control": "control"}


def load_run(directory, portal, trace, path):
    if portal:
        doc = compare.load(directory, "portal checks")
        view = checks(doc)
        findings = doc["findings"]
        if (len({f["id"] for f in findings}) != len(findings)
                or any(len({item["key"] for item in f["items"]}) != len(f["items"]) for f in findings)):
            raise tracepage.TraceError("a portal check or item has an ambiguous duplicate identifier")
    elif trace:
        recording = tracepage.read(directory, exposure_path=path)
        doc = recording["results"]
        view = tasks(doc)
        replay.attach(view, recording)
        if path:
            view["exposure"] = recording["exposure"]
    else:
        doc = compare.load(directory, "agent tests")
        view = tasks(doc)
    if not portal:
        guidance.summarize(view)
        if not 1 <= view["limits"]["attempts"] <= compare.MAX_ATTEMPT or any(
                row["attempt"] > view["limits"]["attempts"] for row in view["rows"]):
            raise ValueError("invalid schedule")
    return doc, view


def build(args):
    error = tracepage.TraceError
    if not args.change or args.grant_source is not None:
        raise error("a comparison needs one --change and cannot include --grant-source")
    before, after, repeat = args.tasks or [], args.after_tasks or [], args.repeat_tasks or []
    if (any(not d for d in (args.checks, args.after_checks, args.repeat_checks) if d is not None)
            or len(before) != len(after) or len(before) > 4 or (repeat and len(repeat) != len(before))
            or bool(args.checks) != bool(args.after_checks) or (args.repeat_checks and not args.checks)
            or not (before or args.checks)):
        raise error("pair --tasks with --after-tasks (up to four models) or --checks with --after-checks. "
                    "Supply one optional repeat per baseline of that kind")
    path = args.change_path
    if path is not None and (not path.startswith("/") or path.startswith("//") or len(path) > 1024
                             or not path.isprintable() or any(c in path for c in "?#")):
        raise error("--change-path needs one absolute path without a query or fragment")
    if path and not args.include_trace:
        raise error("--change-path requires --include-trace")
    if args.include_trace and not before:
        raise error("--include-trace requires --tasks")
    if args.change == "llms-txt" and args.include_trace and not path:
        path = "/llms.txt"
    groups = []
    for i, (a, b) in enumerate(zip(before, after)):
        groups.append(group([a, b] + ([repeat[i]] if repeat else []), False, args.include_trace, path, args.change))
    if args.checks:
        groups.append(group([args.checks, args.after_checks] + ([args.repeat_checks] if args.repeat_checks else []),
                            True, False, None, args.change))
    return {"comparison": dict(change=CHANGES[args.change], groups=groups)}


def group(directories, portal, trace, path, change):
    loaded = [load_run(d, portal, trace, path) for d in directories]
    docs, runs = zip(*loaded)
    pairs = []
    for i in range(1, len(runs)):
        other = [j for j in range(1, len(runs)) if j != i]
        ordered = [0, i, *other]
        pairs.append(pair([docs[j] for j in ordered], [runs[j] for j in ordered], portal, change,
                          [ROLES[j] for j in ordered]))
    return dict(portal=portal, runs=runs, pairs=pairs)


def exclusions(docs, roles):
    maps = [{q["id"]: q for q in d["tasks"]["questions"]} for d in docs]
    excluded = Counter()
    for key in set().union(*maps):
        questions = [m.get(key) for m in maps]
        states = [q["status"] if q else "missing" for q in questions]
        if any(s != "asked" for s in states):
            excluded[" / ".join(f"{role} {state}" for role, state in zip(roles, states))] += 1
        elif not key or not all(q["fingerprint"] for q in questions):
            excluded["missing question or answer identity"] += 1
        elif len({q["fingerprint"] for q in questions}) != 1:
            excluded["changed answer fingerprint"] += 1
    return [f"{n} excluded · {reason}" for reason, n in sorted(excluded.items())]


def side(run, indices, shared, condition, attempts, source):
    rows = [r for r in run["rows"] if r["condition"] == condition and r["attempt"] <= attempts
            and indices[r["question"]] in shared]
    tracked = run.get("tracking")
    delivery = Counter()
    for r in rows:
        status = r.get("stages", {}).get("delivery", {}).get("status", "unknown")
        if not source or not tracked or tracked["source"] != source:
            status = "unknown"
        delivery[status] += 1
    missing = len(shared) * attempts - len(rows)
    delivery["unknown"] += missing
    completed = sum(r["outcome"] in compare._COMPLETED for r in rows)
    counts = Counter(r["outcome"] for r in rows if r["outcome"] not in compare._COMPLETED)
    if missing:
        counts["missing"] = missing
    return dict(completed=completed, timely=delivery["in-time"], unknown=delivery["unknown"],
                delivery=", ".join(f"{delivery[k]} {v}" for k, v in DELIVERY.items() if delivery[k]),
                incomplete=", ".join(f"{n} {k}" for k, n in sorted(counts.items())),
                exposure=(run.get("exposure") or {}).get(condition), requested="exposure" in run)


def pair(docs, runs, portal, change, roles):
    a, b, *also = docs
    result = compare.compare(a, b)
    # compare formats version text for its terminal report. Never re-use that cleaned
    # free text as the original input to the stricter Observatory display filter.
    notes = [clean(note.partition(" (")[0] if note.startswith("the runs were made by different tool versions")
                   else note) for note in result["notes"]]
    if portal:
        view = dict(notes=notes, unchanged=result["unchanged"])
        for kind in ("changed", "coverage"):
            view[kind] = [dict(words(f, "id before after why"), items=len(f.get("items", []))) for f in result[kind]]
        return view
    problems = list(result["tasks"]["why"])
    if also:
        problems.extend(roles[2] + " differs in " + why for why in compare._settings_apart(a, also[0]))
    view = dict(notes=notes, problems=problems, conditions=[])
    if problems:
        return view
    data = compare.compare(a, b, also)["tasks"] if also else result["tasks"]
    for note in data["coverage"]:
        if also:
            note = note.replace("a run named with --common-with", roles[2])
        notes.append(clean(note))
    notes.extend(exclusions(docs, roles))
    indices = [[q["id"] for q in d["tasks"]["questions"]] for d in docs]
    asked = [compare._asked(d["tasks"]) for d in docs]
    shared = {k for k, v in asked[0].items() if asked[1].get(k) == v}
    common = {k for k in shared if all(m.get(k) == asked[0][k] for m in asked[2:])}
    attempts = min(r["limits"]["attempts"] for r in runs[:2])
    for row in data["conditions"]:
        name = row["condition"]
        done = [compare._done(d["tasks"], name, common, attempts) for d in docs]
        matched = set.intersection(*(set(d) for d in done))
        outcomes = [{(t["question"], t["attempt"]): t["outcome"] for t in d["tasks"]["trials"]
                     if t["condition"] == name} for d in docs[:2]]
        trials = [dict(questions=[idx.index(k) for idx in indices], attempt=n,
                       outcomes=[lookup[k, n] for lookup in outcomes]) for k, n in sorted(matched)]
        trials.sort(key=lambda m: (m["outcomes"][0] == m["outcomes"][1], m["questions"][0], m["attempt"]))
        sides = [side(r, idx, shared, name, attempts, SOURCES.get(change)) for r, idx in zip(runs[:2], indices)]
        block = {key: row[key] for key in ("condition", "pairs", "before", "after", "scheduled", "before_all", "after_all", "moved")}
        view["conditions"].append(dict(block, sides=sides, trials=trials, delta=row["after"] - row["before"]))
    if not view["conditions"]:
        problems.append("no shared access method")
    return view


def requests_text(s):
    e = s["exposure"]
    if e is None:
        return "Path requests unknown"
    return (f"Whole condition · {e['asked']}/{e['trials']} trials requested the path · {e['requests']} sent · "
            f"{e['ok']} HTTP 200 · {e['unsent']} unsent")


def lines(data):
    # Imported display labels may contain newlines. One observation remains one terminal line.
    for line in _lines(data):
        yield " ".join(line.split())


def _lines(data):
    yield "Intended change · " + data["change"] + " · Observed differences cannot establish cause."
    for i, g in enumerate(data["groups"]):
        yield "Portal checks" if g["portal"] else f"Agent set {i + 1}"
        for role, run in zip(ROLES, g["runs"]):
            if not g["portal"]:
                model = run["model"]
                yield role + " · " + ("Scripted demonstration" if model["provider"] == "scripted" else
                                      " ".join(filter(None, (model["provider"], model["name"]))))
                for row in run["rows"]:
                    if "answer_format" in row:
                        yield role + " · " + guidance.grouped_line(row)
                for line in data_visibility.lines(run):
                    yield role + " · " + line
        for role, p in zip(ROLES[1:], g["pairs"]):
            yield "Before vs " + role
            yield from p["notes"]
            if g["portal"]:
                yield f"{p['unchanged']} unchanged"
                for kind in ("changed", "coverage"):
                    for f in p[kind]:
                        yield f"{kind} · {f['id']} · {f['before']} → {f['after']} · {f['why'] or ''}"
                continue
            for why in p["problems"]:
                yield "No comparison · " + why
            for c in p["conditions"]:
                yield f"{c['condition']} · {c['pairs']} common completed pairs · {c['scheduled']} scheduled per side"
                for j, label in enumerate(("before", "after")):
                    s = c["sides"][j]
                    yield (f"{('Before', role)[j]} · {c[label]}/{c['pairs']} correct on common pairs · "
                           f"{c[label+'_all']}/{s['completed']} correct of completed · "
                           f"{c[label+'_all']}/{c['scheduled']} correct of scheduled · {s['delivery']} {s['incomplete']}".strip())
                    if s["requested"]:
                        yield requests_text(s)

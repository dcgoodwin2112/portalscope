"""Offline matched source-test blocks. Never send a report or open a portal."""
from copy import deepcopy
from opendata_agent_check.workspace import source_choice as source
from opendata_agent_check.workspace.engine import IDENTIFIER, Problem

FORMAT = "portalscope/impact/1"
BLOCKS = ("A1", "B1", "B2", "A2")
PAIRS = ((0,1),(3,2))
METRICS = ("catalogue", "read", *source.METRICS, "unsupportedCorrect")
MODELS = {"google/gemma-4-e2b":"Gemma 4 E2B", "openai/gpt-oss-20b":"GPT-OSS 20B",
          "scripted":"Scripted control"}


def validate(plan):
    if (not isinstance(plan, dict) or set(plan) != {"format", "titles", "groups"}
            or plan["format"] != FORMAT or not isinstance(plan["groups"], list)
            or not 1 <= len(plan["groups"]) <= 16 or not isinstance(plan["titles"], list)
            or not 1 <= len(plan["titles"]) <= 8):
        raise Problem("Expected a portalscope/impact/1 manifest with title edits and 1–16 groups.")
    seen, replacements = set(), set()
    for pair in plan["titles"]:
        if (not isinstance(pair, list) or len(pair) != 2
                or not all(isinstance(t, str) and t.strip() and len(t) <= 200 and t.isprintable() for t in pair)
                or pair[0] == pair[1] or pair[0] in seen or pair[1] in replacements):
            raise Problem("Specify distinct original titles with their exact replacements.")
        seen.add(pair[0])
        replacements.add(pair[1])
    ids = set()
    for g in plan["groups"]:
        if (not isinstance(g, dict) or set(g) != {"edit","control"}
                or not all(isinstance(x,list) for x in g.values())
                or not 2 <= len(g["edit"]) == len(g["control"]) <= 8):
            raise Problem("Balance both pools over 2–8 rotations.")
        for matrix in g.values():
            for seq in matrix:
                if not isinstance(seq,list) or len(seq) != 4:
                    raise Problem("Each rotation requires A1, B1, B2 and A2 in that order.")
                for rid in seq:
                    if not isinstance(rid,str) or rid and (not IDENTIFIER.fullmatch(rid) or rid in ids):
                        raise Problem("Run IDs must be distinct. Use an empty string for a missing slot.")
                    if rid:
                        ids.add(rid)


def canonical(v, order):
    rows = v["records"]
    offset = 1-order
    return rows[offset:] + rows[:offset]


def projected(records, titles):
    edited = deepcopy(records)
    for original, replacement in titles:
        matches = [r["card"] for r, old in zip(edited, records) if old["card"]["dataset"] == original]
        if len(matches) != 1:
            raise Problem("Each requested edit must identify exactly one original card.")
        card, = matches
        card["dataset"] = replacement
    if len({r["card"]["dataset"] for r in edited}) != len({r["card"]["dataset"] for r in records}):
        raise Problem("A replacement collides with a dataset title.")
    return edited


def outcome(view, metric):
    if not view:
        return 0
    if metric == "catalogue":
        return int(view.get("stage") in ("catalogue", "answer"))
    if metric == "read":
        return int(view.get("delivered") is True)
    score = view["score"]
    if metric == "unsupportedCorrect":
        return int(score["factual"] and not score["receipt"])
    return int(score[metric])


def tally(grid, metric):
    bits = [[outcome(v, metric) for v in row] for row in grid]
    totals = [sum(column) for column in zip(*bits)]
    changes = []
    for left, right in PAIRS:
        changes.append(dict(gained=[i+1 for i,x in enumerate(bits) if x[left] < x[right]],
                            lost=[i+1 for i,x in enumerate(bits) if x[left] > x[right]],
                            net=totals[right]-totals[left]))
    return dict(totals=totals, pairs=changes)


def verdict(edit, control):
    a, b, c, d = edit["totals"]
    e, f, g, h = control["totals"]
    threshold = max(1, abs(a-d), abs(b-c), abs(e-h), abs(f-g), *(abs(p["net"]) for p in control["pairs"]))
    nets = [p["net"] for p in edit["pairs"]]
    return ("benefit" if min(nets) > threshold else "harm" if max(nets) < -threshold else "inconclusive"), threshold


def placement(grid, target):
    """Require complete displayed positions. Rotation numbers are not target positions."""
    if not target:
        return False
    for row in grid:
        if not all(source.reviewable(v,target[:2]) for v in row):
            return False
        if len({v["target"] for v in row}) != 1:
            return False
    return {row[0]["target"] for row in grid} == set(range(1,len(grid)+1))


def diagnostic(grid, target):
    if not placement(grid,target):
        return None
    size = len(grid)
    views = [v for row in grid for v in row]
    def band(position):
        d = 2*position - size - 1
        return "early" if d<0 else "late" if d>0 else "middle"

    def counts(rows):
        shown = sum(outcome(v,"catalogue") for v in rows)
        read = sum(outcome(v,"read") for v in rows)
        chosen = sum(outcome(v,"source") for v in rows)
        supported = sum(outcome(v,"supported") for v in rows)
        return dict(assigned=len(rows), shown=shown, beforeEntry=len(rows)-shown, noRead=shown-read,
                    wrongTable=read-chosen, chosen=chosen, answerMiss=chosen-supported, supported=supported)

    positions = {name:counts([v for v in views if band(v["target"])==name])
                 for name in ("early","middle","late")}
    for name,columns in (("reference",(0,3)),("comparison",(1,2))):
        for place,group in positions.items():
            subset = counts([r[j] for r in grid for j in columns if band(r[j]["target"])==place])
            group[name] = dict(chosen=subset["chosen"],shown=subset["shown"])
    # Compare each repeat with its own reference. The control follows the same block order.
    pairs = []
    for a,b in PAIRS:
        matched = [(r[a],r[b]) for r in grid if outcome(r[a],"catalogue") and outcome(r[b],"catalogue")]
        pairs.append(dict(assigned=size, shownBoth=len(matched),
                          gained=sum(outcome(x,"supported")<outcome(y,"supported") for x,y in matched),
                          lost=sum(outcome(x,"supported")>outcome(y,"supported") for x,y in matched)))
    total = counts(views)
    early, late = positions["early"], positions["late"]
    coverage = sum(p["shownBoth"] for p in pairs)
    if not coverage:
        advice = "No pair saw both catalogues. Check entry before evaluating titles."
    elif coverage < 2*size:
        advice = "Some pairs missed a catalogue. Review entry failures before interpreting changes."
    elif any(early[k]["chosen"] != late[k]["chosen"] for k in ("reference","comparison")):
        advice = "Early and late counts differ. Repeat with a different ordering of the other cards."
    elif total["noRead"]:
        advice = "Check rejected reads and the interaction method."
    elif total["wrongTable"]:
        advice = "Review how the titles distinguish competing tables."
    elif total["answerMiss"]:
        advice = "Inspect count accuracy and answer format after the correct read."
    else:
        advice = "All answers were supported. This sample has no room for improvement."
    return dict(**total, positions=positions, pairs=pairs, guidance=advice)


def diagnostic_lines(d):
    if d is None:
        return ["Discovery details unavailable. Check matching, receipt stages and target positions."]
    lines = [f"Discovery · {d['beforeEntry']} of {d['assigned']} stopped before seeing titles, "
             f"{d['noRead']} saw titles without a valid read, {d['wrongTable']} read a different table, "
             f"{d['answerMiss']} read the target without supporting the answer, {d['supported']} supported."]
    def rate(x):
        return f"{x['chosen']}/{x['shown']}" if x["shown"] else "not shown"
    for name,group in d["positions"].items():
        if group["assigned"]:
            if not group["shown"]:
                lines.append(f"- {name.title()} · target never shown ({group['assigned']} assigned)")
                continue
            lines.append(f"- {name.title()} · target chosen {group['chosen']} of {group['shown']} shown "
                         f"({group['assigned']} assigned) · A {rate(group['reference'])} · B {rate(group['comparison'])}")
    for n,p in enumerate(d["pairs"],1):
        lines.append(f"- Same position, B{n} vs A{n} · both catalogues shown in {p['shownBoth']} of "
                     f"{p['assigned']} pairs · {p['gained']} gained support, {p['lost']} lost support")
    return [*lines,d["guidance"]]


def evaluate(w, group, titles):
    common, pools, problems, summary = None, [], set(), {}
    size = len(group["edit"])
    model = platform = None
    times = [[], [], [], []]
    for arm, matrix in group.items():
        grid, originals, edited = [], [], []
        identity = None
        started = graded = requests = tokens = missing_usage = uncertain = 0
        for rotation, ids in enumerate(matrix,1):
            row = []
            for i, key in enumerate(ids):
                record = w.records.get(key)
                row.append(None)
                if not record:
                    uncertain += 1
                    problems.add("Missing slot")
                    continue
                if record.get("kind") != "source":
                    raise Problem("Select source tests only.")
                s, v = record["settings"], record.get("view") or {}
                if (any(type(v.get(k,0)) is not int or v.get(k,0)<0 for k in ("written","tokens"))
                        or (record["state"] == "finished" and
                            (not v.get("complete") or v.get("proof") != source.seal(key,s,v)))):
                    problems.add("Invalid receipt")
                    uncertain += 1
                    continue
                started += int(v.get("started") is True)
                requests += v.get("written",0)
                tokens += v.get("tokens",0)
                missing_usage += int(bool(v.get("usageMissing")))
                if record["state"] != "finished":
                    uncertain += 1
                    problems.add("Incomplete run")
                    continue
                times[i].append(record["started"])
                if s.get("protocol") not in (source.ROTATED, source.STRUCTURED) or s.get("rotation") != rotation or v["size"] != size:
                    problems.add("Wrong protocol, position or pool size")
                model, platform = s["model"], v["platform"]
                shared = (s.get("protocol"),model,platform,s["url"],s["budget"],s["interval"])
                fixed = (s["dataset"],s["resource"],s["question"])
                if common is None:
                    common = shared
                if identity is None:
                    identity = fixed
                if common != shared or fixed != identity:
                    problems.add("Portal, model, target, question or settings changed")
                records = canonical(v, rotation)
                if any("context" not in r for r in records):
                    problems.add("Missing metadata fingerprint")
                (originals if i in (0,3) else edited).append(records)
                row[-1] = v
                graded += 1
            grid.append(row)
        if originals:
            base = originals[0]
            pools.append({item["key"] for item in base})
            try:
                target = projected(base,titles) if arm == "edit" else base
            except Problem:
                problems.add("Missing, ambiguous or colliding dataset titles")
                target = base
            if any(x != base for x in originals) or any(x != target for x in edited):
                problems.add("Data, identity, order or metadata outside allowed changes")
        summary[arm] = dict(assigned=size*4, started=started, graded=graded, requests=requests,
                            tokens=tokens, missingUsage=missing_usage, uncertain=uncertain,
                            metrics={k:tally(grid,k) for k in METRICS}, discovery=diagnostic(grid,identity))
    if any(a and b and max(a)>min(b) for a,b in zip(times,times[1:])):
        problems.add("Interleaved or reversed publication blocks")
    if len(pools)==2 and pools[0].intersection(pools[1]):
        problems.add("Control shares datasets with edit pool")
    if problems or any(pool["discovery"] is None for pool in summary.values()):
        for pool in summary.values():
            pool["discovery"] = None
    elif model=="scripted":
        for pool in summary.values():
            pool["discovery"]["guidance"] = "Scripted first-card control. No model behavior measured."
    decision, floor = verdict(*(summary[k]["metrics"]["supported"] for k in ("edit","control")))
    return dict(model=MODELS.get(model,"Other local model"),
                method=("unknown" if common is None else "structured" if common[0]==source.STRUCTURED else "text"),
                platform=platform if platform in ("dkan","ckan") else "unknown", size=size,
                decision="incomparable" if problems else "control" if model=="scripted" else decision,
                threshold=None if problems else floor, issues=sorted(problems), **summary)


def assess(w, plan):
    validate(plan)
    try:
        results = [evaluate(w,g,plan["titles"]) for g in plan["groups"]]
    except (TypeError, KeyError, AttributeError, ValueError, IndexError):
        raise Problem("Incompatible source test records. Review the selected runs.") from None
    if len({r["method"] for r in results} - {"unknown"})>1:
        raise Problem("Compare one source method per impact report.")
    decisions = {r["decision"] for r in results}
    if len(decisions)>1:
        decisions.discard("control")
    overall = ("incomparable" if "incomparable" in decisions else "harm" if "harm" in decisions
               else "benefit" if decisions == {"benefit"} else "control" if decisions == {"control"}
               else "inconclusive")
    return dict(decision=overall, groups=results, blocks=list(BLOCKS),
                titleCount=len(plan["titles"]), scope="operator-selected")

DECISIONS = {"incomparable": "Check the comparison before making a decision",
             "harm": "Review a potential regression before publishing",
             "benefit": "Positive pattern in the selected groups",
             "inconclusive": "No consistent benefit demonstrated",
             "control": "Scripted control only"}


def lines(result):
    out = ["# Publisher decision · source choice", "## " + DECISIONS[result["decision"]],
           f"Tested change · {result['titleCount']} dataset title replacements. Each run allowed one choice and one answer.",
           "The operator supplied the groups and title pairs. This comparison cannot prove that all planned trials were included, "
           "that model weights were fixed or that the title edit caused a difference.",
           "A1 and A2 use original titles. B1 and B2 use edited titles. The separate control kept its original titles.",
           "Counts below follow A1 / B1 / B2 / A2. All scheduled slots in the supplied groups count, including failures. Only graded trials contribute to stage and answer totals."]
    for n,g in enumerate(result["groups"],1):
        out += [f"## {n} · {g['platform'].upper()} · {g['model']} · {g['method']}", DECISIONS[g["decision"]]]
        if g["issues"]:
            out.append("Comparison excluded · " + ". ".join(g["issues"]))
        for arm, name in (("edit","Title test"),("control","Unchanged control")):
            t = g[arm]
            out.append(f"### {name} · {g['size']} assigned per block")
            out.extend(diagnostic_lines(t["discovery"]))
            for metric, label in (("catalogue","Valid catalogue request"),("read","Table read"),*source.METRICS.items(),
                                  ("unsupportedCorrect","Correct number without target evidence")):
                counts = " / ".join(map(str,t["metrics"][metric]["totals"]))
                out.append(f"- {label} · {counts}")
            if not g["issues"]:
                for i,p in enumerate(t["metrics"]["supported"]["pairs"],1):
                    out.append(f"- All assigned, B{i} vs A{i} · {len(p['gained'])} gained, {len(p['lost'])} lost")
            out.append(f"{t['started']} started, {t['graded']} graded of {t['assigned']} assigned. "
                       f"Recorded usage · {t['requests']} requests, {t['tokens']} reported tokens. "
                       f"Missing token usage flags · {t['missingUsage']}. "
                       f"Slots with incomplete or unverified accounting · {t['uncertain']}.")
        if not g["issues"]:
            out.append(f"Decision threshold · at least {g['threshold']+1} net changes per pair in the same direction.")
    out += ["## How to use this result",
            "Discovery counts use actual target positions across all four blocks. Early and late split the list evenly, "
            "with the middle shown separately for odd sizes. Rotation also changes the order of other cards. "
            "Pairs shown both catalogues are a selected subset. Use all assigned slots for the overall decision.",
            "A supported answer requires the target, its verified count, the correct number and the required JSON format. "
            "Without a valid catalogue request, the model could not see the titles.",
            "Both paired differences must exceed one position, repeat variation in both pools and either control gap. "
            "Small groups, order effects and ceiling or floor effects limit interpretation. A neutral result does not establish equivalence.",
            "Check failed or incomplete runs before changing a portal. These trials measure a curated catalogue with a bounded reader."]
    return out

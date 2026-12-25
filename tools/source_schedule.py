"""Logical roles for the local Elm / Cedar experiment. No network or credentials."""
from opendata_agent_check.workspace import payment_reader as payment, selection, source_choice

BLOCKS = ("A1", "B1", "B2", "A2")
SITES = ("dkan", "ckan")
MODELS = ("gemma", "oss")
POOLS = {"edit": ("alder", "elm-payments", "alder-payments", "elm"),
         "control": ("maple", "cedar-payments", "maple-payments", "cedar")}
COUNTS = {"edit": (20, 11, 11, 18), "control": (26, 7, 7, 19)}
TITLES = [["Distinct payments Elm", "Elm procurement payments by transaction"],
          ["Procurement ledger Elm", "Elm procurement ledger including payments"]]


def schedule():
    tasks = []
    for n, block in enumerate(BLOCKS):
        for site in (SITES if n % 2 == 0 else SITES[::-1]):
            for model in (MODELS if n % 2 == 0 else MODELS[::-1]):
                for order in (range(1, 5) if n < 2 else range(4, 0, -1)):
                    for arm in (("edit", "control") if (order+n) % 2 else ("control", "edit")):
                        names = POOLS[arm]
                        subject = names[1].partition("-")[0].title()
                        question = f"How many individual payment transactions are recorded for {subject} across all currencies?"
                        tasks.append(dict(block=block, site=site, model=model, arm=arm, rotation=order,
                                          question=question, target=names[1]))
    return tasks


def contract():
    return selection.digest([schedule(), POOLS, COUNTS, TITLES, payment.MODELS,
                             source_choice.ROTATED, source_choice.TEMPERATURE, source_choice.SEED,
                             120, 0, source_choice.SECONDS, source_choice.TOKENS])


def manifest(ids):
    groups = []
    for site in SITES:
        for model in MODELS:
            groups.append({arm:[[ids.get((b, site, model, arm, order), "") for b in BLOCKS]
                                 for order in range(1, 5)] for arm in POOLS})
    return dict(format="portalscope/impact/1", titles=[pair.copy() for pair in TITLES], groups=groups)


def audit(workspace, plan, block_digests):
    """Check the complete named local experiment independently of operator-selected summaries."""
    from opendata_agent_check.aggregates import ORIGINS
    from opendata_agent_check.workspace import impact

    def require(condition):
        if not condition:
            raise ValueError("The saved evidence does not match the frozen local schedule.")

    require(contract() == "0a46e1f26fdebda101ed55e6dc2f00a5a0fc98c469a98af85fbdad430198c351")
    result = impact.assess(workspace, plan)
    require(len(result["groups"]) == 4 and plan["titles"] == TITLES)
    require(result["decision"] != "incomparable")
    scans, starts, used = {}, [], set()
    for slot in schedule():
        b, site, model, arm, order = [slot[k] for k in ("block","site","model","arm","rotation")]
        group = plan["groups"][2*SITES.index(site)+MODELS.index(model)]
        rid = group[arm][order-1][BLOCKS.index(b)]
        row = workspace.lookup(rid)
        used.add(rid)
        starts.append(row["started"])
        s, v = row["settings"], row["view"]
        require(s["model"] == payment.MODELS[model] and v["platform"] == site)
        require(s["url"].rstrip("/") == ORIGINS[site].rstrip("/") and s["question"] == slot["question"])
        require(s["budget"] == 120 and s["interval"] == 0 and s["rotation"] == order)
        require(v["target"] == 1+(2-order)%4 and v["collision"])
        first = workspace.lookup(s["source"])
        require(first["started"] <= row["started"])
        require(first["state"] == "finished" and first["selectionDigest"] == s["selectionDigest"] == s["digest"])
        selections = scans.setdefault(b, {})
        require(selections.setdefault((site,arm),first["selection"]) == first["selection"])
        expected = payment.all_tables()[slot["target"]]["pins"][site]
        require((s["dataset"],s["resource"]) == (expected["dataset"],expected["resource"]))
        for j, record in enumerate(impact.canonical(v,order)):
            item = payment.all_tables()[POOLS[arm][j]]
            pin = item["pins"][site]
            title = item["title"]
            if b.startswith("B"):
                title = dict(TITLES).get(title,title)
            require((record["key"],record["resource"]) == (pin["dataset"],pin["resource"]))
            require(record["card"]["dataset"] == title and record["rows"] == COUNTS[arm][j])
    require(starts == sorted(starts))
    require(used == {r["id"] for r in workspace.records.values() if r.get("kind") == "source"})
    require(block_digests == {b:selection.digest(sorted((k[0],k[1],v) for k,v in items.items()))
                              for b,items in scans.items()})
    return result

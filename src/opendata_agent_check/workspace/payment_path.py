"""Bounded observations for the synthetic payment reader. No model-supplied strings."""
from collections import Counter

from ..aggregates import require
from . import inspections
from .payment_reader import LIMITS, PLACEMENTS, PROFILES

LABELS = {
    "catalogue": "Catalogue", "refused": "Refused call",
    "menu": "Target link", "dataset": "Target dataset without link",
    "other-menu": "Other ledger link", "other-dataset": "Other dataset",
    "halves": "Half-year counts", "other-halves": "Other ledger counts",
    "rows": "Source rows", "other-rows": "Other rows",
    "count": "Count", "sum": "Sum", "distinct": "Distinct contracts",
}
DATASETS = {"menu","dataset","other-menu","other-dataset"}
CALCULATIONS = {"halves","other-halves","count","sum","distinct"}


def validate(row):
    """Replay prerequisite turns. A link is usable only in a subsequent provider turn."""
    limits = LIMITS
    steps = row["steps"]
    require(type(steps) is list and len(steps)==row["calls"])
    require(type(row["offered"]) is bool and type(row["selected"]) is bool)
    sent = {}
    prior = 0
    gaps = {event["turn"] for event in (row.get("recovery"),row.get("stop")) if event and event["sent"]}
    for step in steps:
        mode = row["condition"].split("-")[0]
        require(type(step) is dict)
        marked = mode in PLACEMENTS and step.get("sent") is True
        require(step.keys()=={"turn","action","sent"} | ({"placement"} if marked else set()))
        turn,action = step["turn"],step["action"]
        while prior+1 in gaps and turn>prior+1:
            prior += 1
        require(type(turn) is int and 1<=turn<=row["requests"]-row["sent"] and prior<=turn<=prior+1)
        require(type(action) is str and action in LABELS)
        require(step["sent"] is (action!="refused" and turn<row["requests"]))
        if marked:
            expected = "none"
            if action=="catalogue":
                if mode in ("listing","twice"):
                    expected = "catalogue"
                elif mode=="length":
                    expected = "neutral"
            elif action in ("menu","other-menu"):
                if mode in ("detail","twice"):
                    expected = "dataset"
                elif mode=="beside":
                    expected = "operation"
            require(step["placement"]==expected)
        def earlier(names):
            return any(sent.get(name,turn)<turn for name in names)
        if mode in PLACEMENTS or mode in PROFILES:
            # Payment targets always offer the extra menu. Non-payment views
            # can offer count and sum but never the distinct operation.
            require(action!="dataset" or not step["sent"])
            if action=="distinct":
                require(earlier(("menu","other-menu")))
        if row["ledger"] in inspections.KEYS:
            # Only the three inspection years offer rows or calculations.
            # A failed metadata read can leave an unsent dataset step.
            require(action!="distinct" and not (action=="dataset" and step["sent"]))
            if action=="other-rows":
                require(earlier({"other-menu"}))
            if action in ("count","sum"):
                require(earlier({"menu","other-menu"}))
        if action in DATASETS:
            require(earlier({"catalogue"}))
        if action=="halves":
            require(earlier({"menu"}))
        if action=="other-halves":
            require(earlier({"other-menu"}))
        if action=="rows":
            require(earlier({"menu","dataset"}))
        if action=="other-rows":
            require(earlier({"other-menu","other-dataset"}))
        if action in ("count","sum","distinct"):
            require(earlier(DATASETS))
        if step["sent"]:
            sent.setdefault(action,turn)
        prior = turn
    while prior+1 in gaps:
        prior += 1
    require(row["requests"]-row["sent"]-prior in (0,1))
    require(row["first"]["incomplete"] or prior+1==row["requests"]-row["sent"])
    reason = row["first"]["reason"]
    if reason=="tool-calls":
        require(row["calls"]==limits.tool_calls)
    if reason in ("turns","output-tokens"):
        require(prior+1==row["requests"])
    if reason=="turns":
        require(row["requests"]==limits.turns)
    if reason in ("portal","data"):
        require(steps and prior==row["requests"] and steps[-1]["action"]!="refused")
    require(row["catalogue"]==("catalogue" in sent))
    require(row["found"]==bool({"menu","dataset"} & sent.keys()))
    require(row["offered"]==("menu" in sent))
    dispatched = any(s["action"]=="halves" for s in steps)
    require(not dispatched or row["selected"])
    if row["selected"] and not dispatched:
        require(row["offered"] and sent["menu"]<row["requests"] and row["first"]["incomplete"])
        require(row["first"]["reason"] in ("portal","data","tool-calls","time","turns","output-tokens"))
    require(row["delivered"]==("halves" in sent))
    require(row["grouped"]==bool({"halves","other-halves"} & sent.keys()))
    require(row["evidence"]==bool({"halves","rows"} & sent.keys()))


def summarize(rows):
    first = Counter()
    gaps = Counter()
    for r in rows:
        first[next((s["action"] for s in r["steps"] if s["action"] in CALCULATIONS),"none")] += 1
        if not r["delivered"]:
            dispatched = any(s["action"]=="halves" for s in r["steps"])
            gap = ("unsent" if dispatched else "notDispatched" if r["selected"] else "unselected" if r["offered"] else
                   "unavailable" if r["found"] else "noDataset")
            gaps[gap] += 1
    return dict(offered=sum(r["offered"] for r in rows),selected=sum(r["selected"] for r in rows),
                dispatched=sum(any(s["action"]=="halves" for s in r["steps"]) for r in rows),
                evidence=sum(r["evidence"] for r in rows),firstChoice=dict(first),gaps=dict(gaps))

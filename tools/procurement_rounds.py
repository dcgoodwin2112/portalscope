"""Study design for repeated comparisons of raw events, existing views and annual amendments."""
from tools.procurement import CASES, TRANSFER, QUESTIONS, grading_file
from tools.procurement_views import ANNUAL_SLUGS, SLUGS, TRANSFER_ANNUAL, TRANSFER_VIEWS
from opendata_agent_check.aggregates import require

ROUNDS = (1, 2, 3)
RUNS = {f"{ledger}-round-{n}": (ledger, n) for n in ROUNDS for ledger in CASES}
TRANSFER_RUNS = {f"{ledger}-round-{n}": (ledger, n) for n in ROUNDS for ledger in TRANSFER}
ALL_RUNS = RUNS | TRANSFER_RUNS
ARMS = ("raw", "view", "annual")


def order(case):
    """Within each ledger each amendment representation goes first, second and third once."""
    ledger, n = ALL_RUNS[case]
    base = list(QUESTIONS)[1:]
    # Rotate question blocks. Reverse the two-arm order across ledgers and rounds.
    shift = (n-1)*2
    keys = base[shift:]+base[:shift]
    labels = ["raw-rows"]
    for i, key in enumerate(keys):
        if key == "amendments":
            arms = ARMS[n-1:]+ARMS[:n-1]
            if ledger in ("maple", "willow"):
                arms = arms[::-1]
        else:
            arms = ("raw", "view")
            if (n + i + (ledger in ("maple", "willow"))) % 2:
                arms = arms[::-1]
        labels.extend(arm+"-"+key for arm in arms)
    return tuple(labels)


def resource(case, label):
    ledger, _ = ALL_RUNS[case]
    arm, key = label.split("-")
    if arm == "raw":
        return ledger
    if arm == "annual":
        require(key == "amendments")
        return ledger+"-annual"
    require(arm == "view" and key in QUESTIONS and key != "rows")
    return ledger+("-payments" if key in ("payments", "paid") else "-contracts")


def bindings(tables):
    if set(tables) == set(TRANSFER) | set(TRANSFER_VIEWS) | set(TRANSFER_ANNUAL):
        runs = TRANSFER_RUNS
    else:
        require(set(tables) == set(CASES) | set(SLUGS) | set(ANNUAL_SLUGS))
        runs = RUNS
    require(len(set(tables.values())) == len(tables))
    return {case: {label: tables[resource(case, label)] for label in order(case)} for case in runs}


def entries(case, ids):
    ledger, _ = ALL_RUNS[case]
    source = grading_file(ledger, ids["raw-rows"])
    lookup = dict(zip(QUESTIONS, source["questions"], strict=True))
    source["questions"] = [dict(lookup[label.split("-")[1]], table=ids[label]) for label in order(case)]
    return source

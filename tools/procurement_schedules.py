"""Frozen assignments and store separation checks for the procurement studies."""
from opendata_agent_check.aggregates import ORIGINS, require
from tools import procurement_study as study

ARMS = tuple(study.SCOPE_ROOTS)
ROOTS = study.SCOPE_ROOTS
PAIRED_ROOTS = (study.CONTROL_ROOT, study.VERIFIED_ROOT)


def paired_schedule():
    for case, (ledger, n) in study.rounds.RUNS.items():
        models = list(study.MODELS)
        if (ledger == "maple") == (n % 2 == 1):
            models.reverse()
        for name in models:
            for root in (PAIRED_ROOTS if (name == "gemma") ^ (ledger == "maple") ^ (n == 2) else PAIRED_ROOTS[::-1]):
                yield case, name, root


def schedule():
    # Across the 12 ledger/model blocks every pairing occurs four times.
    # Each arm goes first six times. Both sites see the same question order.
    for i, (case, (ledger, n)) in enumerate(study.rounds.RUNS.items()):
        models = list(study.MODELS)
        if (ledger == "maple") == (n % 2 == 1):
            models.reverse()
        for j, model in enumerate(models):
            pair = (ARMS[0], ARMS[1 + (i + j) % 3])
            other = tuple(a for a in ARMS if a not in pair)
            for arms in ((pair, other) if (i + j) % 2 else (other, pair)):
                yield case, model, arms


def transfer_schedule():
    """Each pairing twice per model, once first and once second."""
    for i, case in enumerate(study.rounds.TRANSFER_RUNS):
        models = tuple(study.MODELS)
        if i % 2:
            models = models[::-1]
        for model in models:
            first = (ARMS[0], ARMS[1 + i % 3])
            second = tuple(a for a in ARMS if a not in first)
            if (i >= 3) ^ (model == "oss"):
                first, second = second, first
            yield case, model, first
            yield case, model, second


def glossary_schedule():
    # Both arms run together at both sites, alternating which gets submitted first.
    for i, case in enumerate(study.rounds.TRANSFER_RUNS):
        models = tuple(study.MODELS)
        arms = tuple(study.LENGTH_ROOTS)
        reverse = (i + i//2) % 2
        for model in (models if reverse else models[::-1]):
            yield case, model, arms if reverse ^ (model == "oss") else arms[::-1]


def check_stores(roots):
    for arm, root in roots.items():
        require(root.name == arm and root.absolute() == root.resolve())
        require(all(not (root/site).is_symlink() for site in ORIGINS))
    require(len({root.resolve() for root in roots.values()}) == len(roots))

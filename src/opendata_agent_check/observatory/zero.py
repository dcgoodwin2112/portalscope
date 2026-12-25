"""Synthetic FY 2025 grant types and reconstructed DKAN JSON trial measurements."""

from collections import Counter

from ..tasks.paths import GROUPS

# One category index per award, in ascending award ID order.
TYPES = (
    "3202112010302133203110321320101321033002233121001002332012122031331321121020031203112303123303323011"
    "023100311132230123111300123110302103321120200233111122233032303130120333301003011332212233211301232331"
)

# Round, attempt, grouped calls, confirmed delivery, submitted counts in GROUPS order.
# Each recorded object had all four keys with integer values. No transcript is bundled.
TRIALS = (
    (1, 1, 1, True, (45, 54, 45, 58)),
    (1, 2, 1, True, (45, 54, 45, 58)),
    (2, 1, 1, True, (45, 54, 45, 58)),
    (2, 2, 0, False, (15, 20, 5, 10)),
    (3, 1, 0, False, (1, 0, 0, 1)),
    (3, 2, 0, False, (0, 0, 0, 0)),
    (4, 1, 1, True, (45, 54, 45, 58)),
    (4, 2, 1, True, (45, 54, 45, 58)),
)


def snapshot():
    labels = list(GROUPS)
    counts = Counter(labels[int(i)] for i in TYPES)
    expected = [counts[label] for label in labels]
    trials = []
    for block, attempt, calls, received, answer in TRIALS:
        matches = list(answer) == expected
        trials.append(dict(round=block, attempt=attempt, calls=calls, received=received,
                           answer=answer, matches=matches, supported=received and matches))
    return dict(labels=labels, types=TYPES, counts=expected, trials=trials,
                featured=5, comparison=6)

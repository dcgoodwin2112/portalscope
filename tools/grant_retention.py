"""Fixed launch sequences for the 0.14h grant study."""
from itertools import permutations

from tools.grant_boundary import SITES
from tools.grant_pagination import schedule as previous


def schedule():
    # Each model/site sees reverse order on its second copy. Use all six orders.
    modes = list(permutations(("off", "on", "keep")))
    pages = []
    for i, pair in enumerate(SITES):
        a = modes[(0, 4, 5, 3)[i]]
        blocks = (("BA", a), ("BZ", a[::-1]))
        for arm, order in (blocks if i < 2 else blocks[::-1]):
            pages.extend(f"{pair}-{mode}-{arm}" for mode in order)
    counts = []
    for name in previous()[1]:
        model, site, wave, arm = name.split("-")
        # Each resource crosses over between waves. Balance within each portal.
        guided_first = (arm in ("swapped", "left")) ^ (wave == "D") ^ (model == "oss")
        guided = {"C": "X", "D": "Y"}[wave]
        for label in ((guided, wave) if guided_first else (wave, guided)):
            counts.append(f"{model}-{site}-{label}-{arm}")
    return pages, counts

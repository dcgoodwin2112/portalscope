"""Fresh local copies for the fictional series. No source volume writes."""
from contextlib import contextmanager
from tools import cms_relevance_clone as clone

ROOT = clone.lab.ROOT / "unfamiliar"
LAB = ROOT / "lab"
NAME = "portalscope-unfamiliar"
require = clone.require


@contextmanager
def isolated():
    """Single-process lab CLI only. Never redirect a running portal."""
    saved = clone.NAME, clone.ROOT, clone.LAB
    require(saved[0] == "portalscope-measures-b" and NAME != clone.SOURCE)
    clone.parked()
    require(not clone.docker("ps", "-q", "--filter", "label=com.docker.compose.project="+saved[0]).strip())
    clone.NAME, clone.ROOT, clone.LAB = NAME, ROOT, LAB
    try:
        yield clone
    finally:
        clone.NAME, clone.ROOT, clone.LAB = saved


if __name__ == "__main__":
    with isolated() as c:
        c.create()
        c.parked()
        print("Isolated local copies created and parked")

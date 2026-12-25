"""Single-process adapter to the existing isolated-copy loader. Preserve earlier runs."""
import argparse
from contextlib import contextmanager
from types import SimpleNamespace

from tools import unfamiliar_lab as lab, unfamiliar_capture as capture

require = lab.require
NAME = "portalscope-coverage"
ROOT = lab.clone.lab.ROOT / "coverage"
LAB = ROOT / "lab"
RANKS = ROOT / "rankings"


@contextmanager
def settings(module, **values):
    old = {name:getattr(module, name) for name in values}
    try:
        for name, value in values.items():
            setattr(module, name, value)
        yield
    finally:
        for name, value in old.items():
            setattr(module, name, value)


@contextmanager
def separate():
    require(lab.NAME == "portalscope-unfamiliar" and ROOT.resolve() == ROOT)
    lab.clone.parked()
    require(not lab.clone.docker("ps","-q","--filter","label=com.docker.compose.project="+lab.NAME).strip())
    with settings(lab, NAME=NAME, ROOT=ROOT, LAB=LAB):
        yield


@contextmanager
def configured():
    from tools import coverage_queries as q
    original = capture.capture

    def batches(site, entries, files, terms):
        require(len(terms) <= 70)
        orders = {}
        for i in range(0, len(terms), 40):
            orders.update(original(site, entries, files, terms[i:i+40]))
        return orders

    adapter = SimpleNamespace(cases=q.cases, generate=q.generate, collection=q.collection,
                              get=q.get, save=q.save, ROOT=q.ROOT, digest=q.digest, policy=q.old.policy)
    with settings(lab, NAME=NAME, ROOT=ROOT, LAB=LAB), settings(
            capture, ROOT=RANKS, q=adapter, capture=batches):
        yield capture


def verify(close=False):
    with configured() as c:
        orders = c.verify(close)
        attempts = list(RANKS.glob("attempt-*.json"))
        require(len(attempts) == 2)
        for site in c.b.BASE:
            attempt, = [x for x in attempts if x.name.startswith("attempt-"+site+"-")]
            require(c.q.get(RANKS, attempt.stem) == dict(plan=c.pin(), install=True))
        return orders


def main(step):
    if step == "verify":
        verify()
        print("Verified paired coverage searches")
        return
    with separate():
        if step == "create":
            with lab.isolated() as c:
                c.create()
                c.parked()
        elif step == "stop":
            with lab.isolated() as c:
                c.stop()
        else:
            with configured() as c:
                if step == "prepare":
                    c.q.generate()
                    with lab.isolated() as clone:
                        for services in c.b.lab.GROUPS.values():
                            for service in services:
                                require(clone.identity(service,False) == c.q.get(ROOT,"clone")[service])
                        c.prepare()
                elif step in c.b.BASE:
                    c.run(step, True)
                else:
                    require(step == "seal")
                    verify(True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("create","prepare","dkan","ckan","seal","verify","stop"))
    main(parser.parse_args().step)

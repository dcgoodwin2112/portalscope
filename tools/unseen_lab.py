"""Provision an isolated local catalogue for the unfamiliar transfer study."""
import argparse
from contextlib import contextmanager
from tools import coverage_lab as prior

lab, capture, require = prior.lab, prior.capture, prior.require
NAME = "portalscope-unseen"
ROOT = prior.ROOT.parent/"unseen"
LAB = ROOT/"lab"
RANKS = ROOT/"rankings"


@contextmanager
def isolated():
    require(ROOT.resolve()==ROOT and NAME!=prior.NAME)
    lab.clone.parked()
    require(not lab.clone.docker("ps","-q","--filter","label=com.docker.compose.project="+prior.NAME).strip())
    with prior.settings(prior,NAME=NAME,ROOT=ROOT,LAB=LAB), prior.separate(), lab.isolated() as clone:
        require(clone.NAME==NAME and clone.LAB==LAB)
        yield clone


@contextmanager
def configured():
    from tools import unseen_queries as q
    with prior.settings(lab,NAME=NAME,ROOT=ROOT,LAB=LAB), prior.settings(
            capture,ROOT=RANKS,q=q,terms=q.words):
        yield capture


def main(step):
    if step in ("create","stop"):
        with isolated() as c:
            if step=="create":
                c.create()
                c.parked()
            else:
                c.stop()
        return
    from tools import unseen_capture as native
    if step=="prepare":
        native.prepare()
    elif step in ("dkan","ckan"):
        native.run(step)
    else:
        require(step in ("seal","verify"))
        native.verify(step=="seal")
        print("Verified unfamiliar rankings")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("create","prepare","dkan","ckan","seal","verify","stop"))
    main(parser.parse_args().step)

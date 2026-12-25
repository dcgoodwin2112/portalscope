"""Use the frozen publication protocol on separate isolated study copies."""
import argparse
from contextlib import contextmanager
import ipaddress
import json

from tools import column_lab as old, reference_cases as cases

base, q, b, require = old.base, old.q, old.b, old.require
NAME = "portalscope-reference-recovery"
ROOT = old.ROOT.parent/"reference-recovery"
LAB, INPUT = ROOT/"lab", ROOT/"evidence"


@contextmanager
def configured():
    with base.settings(old,NAME=NAME,ROOT=ROOT,LAB=LAB,INPUT=INPUT,cases=cases):
        yield


def check_parked():
    clone = base.prior.lab.clone
    clone.parked()
    require(not clone.docker("ps","-q","--filter","label=com.docker.compose.project=portalscope-row-evidence").strip())
    require(not clone.docker("ps","-q","--filter","label=com.docker.compose.project="+old.NAME).strip())


def create():
    """The local Docker host requires project-specific unused subnets."""
    nets = {"default":"10.254.211.192/28", "front":"10.254.211.208/28"}
    check_parked()
    with configured(), old.isolated() as c:
        def create_only(*args):
            require(args == ("create","--pull","never","--no-build"))
            require(LAB.resolve() == LAB and not (LAB/".env").exists())
            require((LAB/"compose.yaml").read_bytes() == (c.lab.HERE/"real_lab.yml").read_bytes())
            ids = c.docker("network","ls","-q").decode().split()
            used = [ipaddress.ip_network(x["Subnet"]) for n in json.loads(c.docker("network","inspect",*ids))
                    for x in n["IPAM"]["Config"] or [] if "Subnet" in x]
            require(all(not ipaddress.ip_network(v).overlaps(old) for v in nets.values() for old in used))
            override = ROOT/"network.json"
            with override.open("x") as stream:
                json.dump(dict(networks={k:dict(ipam=dict(config=[dict(subnet=v)]))
                                         for k,v in nets.items()}),stream)
            c.docker("compose","-p",NAME,"-f",str(LAB/"compose.yaml"),"-f",str(override),*args)
            for k,v in nets.items():
                net, = json.loads(c.docker("network","inspect",NAME+"_"+k))
                require(net["Internal"] == (k == "default") and net["IPAM"]["Config"][0]["Subnet"] == v)
        with base.settings(c, compose=create_only):
            c.create()
        c.parked()
    with base.settings(base, NAME=NAME, ROOT=ROOT, LAB=LAB, RANKS=INPUT, cases=cases):
        base.prepare()


def publish(site):
    check_parked()
    with configured():
        old.publish(site)


def verify():
    with configured():
        return old.verify()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("create","dkan","ckan","verify"))
    step = parser.parse_args().step
    if step == "create":
        create()
    elif step in b.BASE:
        publish(step)
    else:
        verify()
        print("Verified both evidence receipts")

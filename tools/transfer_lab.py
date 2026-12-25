"""Provision fresh, local-only copies. Never touch a previous research volume."""
import ipaddress
import json
from contextlib import contextmanager
from types import SimpleNamespace

from tools import unseen_lab as prior, transfer_cases as cases

b, require = cases.b, cases.require
settings = prior.prior.settings
NAME = "portalscope-group-transfer"
ROOT = prior.ROOT.parent / "group-transfer"
LAB = ROOT / "lab"
RANKS = ROOT / "rankings"


@contextmanager
def isolated():
    clone = prior.lab.clone
    clone.parked()
    require(ROOT.resolve() == ROOT and not clone.docker(
        "ps", "-q", "--filter", "label=com.docker.compose.project="+prior.NAME).strip())
    with settings(prior, NAME=NAME, ROOT=ROOT, LAB=LAB), prior.isolated() as c:
        require(c.NAME == NAME and c.LAB == LAB and c.ROOT == ROOT)
        yield c


@contextmanager
def configured():
    with settings(prior.lab, NAME=NAME, ROOT=ROOT, LAB=LAB), settings(
            prior.capture, q=SimpleNamespace(cases=cases), ROOT=RANKS):
        yield prior.capture


def create():
    # Docker Desktop has no unused automatic pools on the study host.
    nets = {"default": "10.254.211.32/28", "front": "10.254.211.48/28"}
    with isolated() as c:
        def provision(*args):
            require(args == ("create", "--pull", "never", "--no-build"))
            require(LAB.resolve() == LAB and not (LAB/".env").exists())
            require((LAB/"compose.yaml").read_bytes() == (c.lab.HERE/"real_lab.yml").read_bytes())
            ids = c.docker("network", "ls", "-q").decode().split()
            existing = [ipaddress.ip_network(x["Subnet"]) for n in json.loads(c.docker("network", "inspect", *ids))
                        for x in n["IPAM"]["Config"] or [] if "Subnet" in x]
            require(all(not ipaddress.ip_network(v).overlaps(e) for e in existing for v in nets.values()))
            override = ROOT/"network.json"
            with override.open("x") as stream:
                json.dump(dict(networks={k: dict(ipam=dict(config=[dict(subnet=v)]))
                                         for k,v in nets.items()}), stream)
            c.docker("compose", "-p", NAME, "-f", str(LAB/"compose.yaml"), "-f", str(override), *args)
            for k, v in nets.items():
                net, = json.loads(c.docker("network", "inspect", NAME+"_"+k))
                require(net["Internal"] == (k == "default") and net["IPAM"]["Config"][0]["Subnet"] == v)

        require(c.SOURCE != NAME and c.NAME == NAME and c.LAB == LAB)
        with settings(c, compose=provision):
            c.create()
        c.parked()


def prepare():
    from tools import unseen_queries as q
    with isolated() as c, configured() as adapter:
        for group in b.lab.GROUPS.values():
            for service in group:
                require(c.identity(service, False) == q.get(ROOT, "clone")[service])
        require(RANKS.resolve() == RANKS)
        RANKS.mkdir(mode=0o700)
        files = cases.cases()[2]
        for folder in ("site/docroot/sites/default/files", "published"):
            for k, data in files.items():
                adapter.write(LAB/folder/"snapshot"/(k+".csv"), data[0])
        adapter.write(LAB/"site"/"fiction.json", b.snap.encode(adapter.catalogue("dkan")))
        q.save(RANKS, "prepared", {k:b.snap.digest(v[0]) for k,v in files.items()})


if __name__ == "__main__":
    create()
    prepare()
    print("Prepared new local copies and verified parked identities")

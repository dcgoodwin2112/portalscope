"""Local-only publication and checked evidence for the matched column study."""
import argparse
from contextlib import contextmanager
import ipaddress
import json
from pathlib import Path

from tools import transfer_lab as base, column_cases as cases, unseen_queries as q

b, require = cases.b, cases.require
NAME = "portalscope-column-study"
ROOT = base.ROOT.parent / "column-study"
LAB, INPUT = ROOT/"lab", ROOT/"evidence"


@contextmanager
def isolated():
    c = base.prior.lab.clone
    c.parked()
    require(ROOT.resolve() == ROOT and not c.docker(
        "ps","-q","--filter","label=com.docker.compose.project="+base.NAME).strip())
    require(not c.docker("ps","-q","--filter",
                         "label=com.docker.compose.project=portalscope-citation-pairs").strip())
    with base.settings(base, NAME=NAME, ROOT=ROOT, LAB=LAB, RANKS=INPUT, cases=cases):
        with base.isolated() as clone:
            require(clone.NAME == NAME and clone.ROOT == ROOT and clone.LAB == LAB)
            yield clone


def create():
    """The local Docker host requires project-specific unused subnets."""
    nets = {"default":"10.254.211.128/28", "front":"10.254.211.144/28"}
    with isolated() as c:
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


def manifest():
    require(ROOT.resolve() == ROOT and INPUT.resolve() == INPUT)
    tasks, entries, files, truth = cases.cases()
    digests = {k:b.snap.digest(v[0]) for k,v in files.items()}
    require(q.get(INPUT,"prepared") == digests)
    extra, tables, _ = q.old.generator.verified()
    require(len(extra) == 21 and not extra.keys() & entries.keys())
    return dict(inputs=q.pin(), extra=q.digest([extra, {k:b.snap.digest(v[0]) for k,v in tables.items()}]),
                networks=q.digest(q.get(ROOT, "network")),
                compose=b.snap.digest(b.snap.read_file(LAB, "compose.yaml", 16000)),
                files=digests, clone=q.digest(q.get(ROOT,"clone")), cards=q.digest(entries),
                questions=q.digest([vars(t) for t in tasks.values()]), answers=q.digest(truth),
                code=[b.snap.digest(Path(f).read_bytes()) for f in
                      (__file__, cases.__file__, cases.prior.__file__, base.__file__,
                       base.prior.capture.__file__, base.prior.lab.clone.__file__)])


def publish(site):
    require(site in b.BASE)
    frozen = manifest()
    _, cards, tables, _ = cases.cases()
    others, files, _ = q.old.generator.verified()
    require(len(others) == 21 and not others.keys() & cards.keys())
    with isolated() as clone, base.configured() as portal:
        q.save(INPUT, "started-"+site, frozen)
        try:
            clone.start(site)
            portal.publish(clone,site)
            for _ in range(2):
                portal.check(site,cards | others,tables | files)
            clone.target(site)
        finally:
            clone.stop()
        clone.parked()
        for service in b.lab.GROUPS[site]:
            require(clone.identity(service, False) == q.get(ROOT,"clone")[service])
    require(manifest() == frozen)
    q.save(INPUT,site,frozen)
    print(site, "16 verified files, parked")


def verify():
    frozen = manifest()
    for site in b.BASE:
        require(q.get(INPUT,"started-"+site) == q.get(INPUT,site) == frozen)
    require({x.name for x in INPUT.iterdir()} == {"prepared.json","started-dkan.json","started-ckan.json",
                                                  "dkan.json","ckan.json"})
    return frozen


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

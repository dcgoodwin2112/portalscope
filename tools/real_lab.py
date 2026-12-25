"""Start one previously provisioned PortalScope lab and verify it, or park both."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

from tools import check_real_lab as check, real_snapshot as snap, seed_procurement

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "private"/"observatory"/"real-lab"
LAB = ROOT / "lab"
GROUPS = {"dkan":("gateway","dkan","dkdb"), "ckan":("ckfront","ckan","db","solr","redis")}
APPROVED = "d0c2c4f10b5dfbdf7eb9acac8858360e0b884bd70348e780f293a9c07fb8fb19"


def verify_files():
    snap.require(ROOT.resolve() == ROOT and LAB.resolve() == LAB)
    for config, checked in (("compose.yaml","real_lab.yml"),("gateway.conf","lab_gateway.conf"),
                            ("ckfront.conf","ck_front.conf")):
        snap.require(snap.read_file(LAB,config,32_768)==(HERE/checked).read_bytes())
    snap.require(not (LAB/".env").exists())

def verify_inputs():
    for name in ("ck.env","pg.env","mysql.env"):
        p = LAB/name
        snap.require(not p.is_symlink() and p.is_file() and not p.stat().st_mode & 0o077)
    doc,files = snap.read(ROOT/"source",APPROVED)
    for folder in (LAB/"published", LAB/"site/docroot/sites/default/files"):
        target = folder/"snapshot"
        snap.require(target.resolve() == target)
        snap.require({p.name for p in target.iterdir()} == {k+".csv" for k in files})
        for key,(body,_,_) in files.items():
            snap.require(snap.read_file(target,key+".csv",1_500_000)==body)
    for folder,name,base in ((LAB/"published","data.json",snap.CKAN),(LAB/"site","snapshot.json",snap.DKAN)):
        expected = snap.encode(snap.catalogue(doc,files,base))
        snap.require(snap.read_file(folder,name,256_000)==expected)



def compose(*args):
    subprocess.run(["docker","compose","-p","portalscope-real","-f",str(LAB/"compose.yaml"),*args],
                   env={k:os.environ[k] for k in ("HOME","PATH","DOCKER_HOST")},
                   check=True,timeout=240)


def switch(platform):
    snap.require(platform in (*GROUPS,"stop"))
    seed_procurement.local_admin()
    verify_files()
    if platform!="stop":
        verify_inputs()
    for k,services in GROUPS.items():
        if k!=platform:
            compose("stop","-t","45",*services)
    if platform=="stop":
        return
    front = GROUPS[platform][0]
    compose("up","-d","--pull","never","--no-build",front)
    # Probe only the selected loopback endpoint until the application is ready.
    url = snap.DKAN if platform=="dkan" else snap.CKAN
    for _ in range(24):
        client = check.Fetcher(url,allow_private=True,limits=check.Limits(max_requests=2,
                               min_interval=.1,max_redirects=0,hop_timeout=6))
        r = client.fetch(url+("/api/1/search" if platform=="dkan" else "/api/3/action/status_show"),
                         purpose="lab-start")
        if r.response and r.response.status==200:
            break
        time.sleep(3)
    else:
        raise RuntimeError("Local lab did not become ready")
    report = check.verify(platform,ROOT/"source",APPROVED)
    tables = report["tables"]
    print(json.dumps(dict(platform=platform,url=url,entries=report["entries"],
                          files=len(tables),rows=sum(t["rows"] for t in tables.values()))))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform",choices=(*GROUPS,"stop"))
    switch(parser.parse_args().platform)

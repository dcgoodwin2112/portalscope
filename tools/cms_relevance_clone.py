"""Fixed local shadow catalogue. Never write a service in the source project."""
import base64
import json
import os
from pathlib import Path
import shutil
import secrets
import subprocess
import time

from tools import cms_relevance_search as s

b, require = s.b, s.require
lab = b.lab
NAME = "portalscope-measures-b"
SOURCE = "portalscope-real"
ROOT = lab.ROOT/"measures-b"
LAB = ROOT/"lab"
VOLUMES = ("mysql","pg_real","solrdata","ckdata")
STORES = {"dkdb":"mysql","db":"pg_real","solr":"solrdata","ckan":"ckdata"}


def docker(*args, data=None):
    result = subprocess.run(["docker",*args],input=data,capture_output=True,timeout=300,
                            env={k:os.environ[k] for k in ("HOME","PATH","DOCKER_HOST")})
    if result.returncode:
        err = b.snap.digest(result.stderr)
        raise RuntimeError("Replica operation failed: "+args[0]+" ("+str(result.returncode)+") "+err)
    return result.stdout


def compose(*args):
    require(LAB.resolve()==LAB and not (LAB/".env").exists())
    require((LAB/"compose.yaml").read_bytes()==(lab.HERE/"real_lab.yml").read_bytes())
    return docker("compose","-p",NAME,"-f",str(LAB/"compose.yaml"),*args)


def parked():
    lab.seed_procurement.local_admin()
    lab.verify_files()
    lab.verify_inputs()
    require(not docker("ps","-q","--filter","label=com.docker.compose.project="+SOURCE).strip())


def volume(project,key):
    require(project in (SOURCE,NAME) and key in VOLUMES)
    name = project+"_"+key
    info, = json.loads(docker("volume","inspect",name))
    require(info["Name"]==name and info["Driver"]=="local" and not info["Options"])
    require(info["Labels"]["com.docker.compose.project"]==project and
            info["Labels"]["com.docker.compose.volume"]==key)
    require(not docker("ps","-q","--filter","volume="+name).strip())
    return name


def create():
    parked()
    require(ROOT.resolve()==ROOT and not ROOT.exists())
    for kind in ("container","volume","network"):
        require(not docker(kind,"ls","-aq" if kind=="container" else "-q",
                           "--filter","label=com.docker.compose.project="+NAME).strip())
    require(not set(docker("volume","ls","-q").decode().split()).intersection(NAME+"_"+v for v in VOLUMES))
    ROOT.mkdir(mode=0o700)
    LAB.mkdir(mode=0o700)
    for name in ("compose.yaml","gateway.conf","ckfront.conf","ck.env","pg.env","mysql.env"):
        shutil.copy2(lab.LAB/name,LAB/name)
    for name in ("site","published"):
        shutil.copytree(lab.LAB/name,LAB/name,symlinks=True)
    for v in VOLUMES:
        source = volume(SOURCE,v)
        docker("volume","create","--label","com.docker.compose.project="+NAME,
               "--label","com.docker.compose.volume="+v,NAME+"_"+v)
        target = volume(NAME,v)
        docker("run","--pull","never","--rm","--network","none","--read-only",
               "--mount","type=volume,src="+source+",dst=/original,readonly,volume-nocopy",
               "--mount","type=volume,src="+target+",dst=/copy,volume-nocopy",
               "alpine:3","sh","-ec",'test -z "$(ls -A /copy)"; cp -a /original/. /copy/')
    compose("create","--pull","never","--no-build")
    ids = {x:identity(x,False) for group in lab.GROUPS.values() for x in group}
    with (ROOT/"clone.json").open("xb") as stream:
        stream.write(b.snap.encode(ids))


def identity(service,running):
    require(service in {x for group in lab.GROUPS.values() for x in group})
    info, = json.loads(docker("inspect",NAME+"-"+service+"-1"))
    labels = info["Config"]["Labels"]
    require(labels.get("com.docker.compose.project")==NAME and labels.get("com.docker.compose.service")==service)
    require(info["State"]["Running"] is running)
    for mount in info["Mounts"]:
        if mount["Type"]=="bind":
            require(Path(mount["Source"].removeprefix("/host_mnt")).resolve().is_relative_to(LAB))
        else:
            require(mount["Type"]=="volume" and not mount["Name"].startswith(SOURCE+"_"))
    if service in STORES:
        require(any(m.get("Name")==NAME+"_"+STORES[service] for m in info["Mounts"]))
    if running and service not in ("gateway","ckfront"):
        net, = json.loads(docker("network","inspect",NAME+"_default"))
        networks = info["NetworkSettings"]["Networks"]
        require(net["Internal"] is True and set(networks)=={NAME+"_default"} and
                networks[NAME+"_default"]["NetworkID"]==net["Id"])
    if service in ("gateway","ckfront"):
        port = "18580" if service=="gateway" else "18581"
        require(info["HostConfig"]["PortBindings"]=={port+"/tcp":[dict(HostIp="127.0.0.1",HostPort=port)]})
    return info["Id"]


def target(site):
    parked()
    ids = json.loads(b.snap.read_file(ROOT,"clone.json",8192))
    for service in lab.GROUPS[site]:
        require(identity(service,True)==ids[service])
    return ids[site]


def start(site):
    parked()
    require(site in lab.GROUPS)
    ids = json.loads(b.snap.read_file(ROOT,"clone.json",8192))
    for service in lab.GROUPS[site]:
        require(identity(service,False)==ids[service])
    compose("start",*lab.GROUPS[site])
    for _ in range(40):
        # The robots request and the application probe each consume a request.
        client = b.check.Fetcher(b.BASE[site],allow_private=True,
                                 limits=b.check.Limits(max_requests=2,min_interval=.12,max_redirects=0,hop_timeout=5))
        response = client.fetch(b.BASE[site]+("/api/1/search" if site=="dkan" else "/api/3/action/status_show"),
                                purpose="replica-start").response
        if response and response.status==200:
            target(site)
            return
        time.sleep(3)
    raise RuntimeError("Local copy unavailable")


def stop():
    lab.seed_procurement.local_admin()
    compose("stop","-t","45")


DKAN = r"""$items=json_decode(base64_decode("DATA"),TRUE,64,JSON_THROW_ON_ERROR);
$s=\Drupal::service("dkan.metastore.service");
foreach ($items as [$id,$before,$after]) {
  $old=json_decode((string)$s->get("dataset",$id),TRUE);
  if ($old["description"]!==$before || $old["identifier"]!==$id) throw new Exception("unexpected dataset");
  $s->patch("dataset",$id,json_encode(["description"=>$after]));
  $s->publish("dataset",$id);
}
print "MEASURES-"."NONCE";"""

CKAN = """import json,base64
from ckan.plugins import toolkit
assert toolkit.config['ckan.site_url']=='http://127.0.0.1:18581'
assert 'datapusher' not in toolkit.config['ckan.plugins']
for name,old,new in json.loads(base64.b64decode('DATA')):
    obj=toolkit.get_action('package_show')({'user':'lab_admin'},{'id':name})
    if obj['notes']!=old or obj['name']!=name: raise ValueError('unexpected dataset')
    toolkit.get_action('package_patch')({'user':'lab_admin'},{'id':obj['id'],'notes':new})
print('MEASURES-'+marker,flush=True)
"""


def update(site,amend):
    entries,files,_ = s.verified()
    after = s.policy.descriptions(entries,files) if amend else entries
    items = [["cms-"+k,entries[k]["description"],after[k]["description"]] for k in sorted(files)]
    code = (DKAN if site=="dkan" else CKAN).replace("DATA",base64.b64encode(b.snap.encode(items)).decode())
    container = target(site)
    if site=="dkan":
        cli = ["exec","-w","/var/www/html",container,"vendor/bin/drush","--uri="+b.BASE[site],"-y"]
        nonce = secrets.token_hex(12)
        output = docker(*cli,"php:eval",code.replace('"NONCE"',json.dumps(nonce)))
        require(output.find(("MEASURES-"+nonce).encode())>=0)
        for action in ("cr","search-api:reset-tracker","search-api:index"):
            docker(*cli,action)
    else:
        nonce = secrets.token_hex(12)
        guarded = ("import os\nmarker="+ascii(nonce)+"\ntry:\n    exec("+ascii(code)+")"
                   "\nexcept BaseException:\n    os._exit(1)")
        output = docker("exec","-i",container,"ckan","shell",data=("exec("+ascii(guarded)+")\nexit()\n").encode())
        require(("MEASURES-"+nonce).encode() in output)
        docker("exec",container,"ckan","search-index","rebuild")
    require(target(site)==container)

"""One-shot CKAN fixture import. Only for the separate local Compose project."""
import argparse
import json
from pathlib import Path
import subprocess

from tools import real_snapshot as snap, seed_procurement

NAME = "portalscope-real-ckan-1"
LOAD = """
from ckan.plugins import toolkit
from ckan import model
import json
with open('/tmp/portalscope-reviewed.json','rb') as stream:
    fixtures=json.load(stream)

def action(op,**kw):
    return toolkit.get_action(op)({'user':'lab_admin'},kw)

if toolkit.config['ckan.site_url']!='http://127.0.0.1:18581' or 'datapusher' in toolkit.config['ckan.plugins']:
    raise ValueError('Wrong configuration')
if model.Session.query(model.Package).count() or action('organization_list'):
    raise ValueError('Expected an empty lab')
org=action('organization_create',name='cms-snapshot',title='CMS public data - local snapshot')['id']
for item,fields,rows in fixtures:
    name=item['identifier']
    extras=[dict(key=k,value=item[k]) for k in ('identifier','modified','issued')]
    extras.append(dict(key='keyword',value=json.dumps(item['keyword'])))
    pkg=action('package_create',name=name,title=item['title'],notes=item['description'],
               author=item['publisher']['name'],extras=extras,owner_org=org,private=False)
    if fields:
        link=item['distribution'][0]['downloadURL']
        if not link.startswith('http://127.0.0.1:18581/snapshot/'):
            raise ValueError('Unexpected distribution')
        resource=action('resource_create',package_id=pkg['id'],name=item['title'],url=link,
                        format='CSV',mimetype='text/csv')
        action('datastore_create',resource_id=resource['id'],force=True,
               fields=[dict(id=k,type='text') for k in fields],
               records=[dict(zip(fields,r)) for r in rows])
print('PORTALSCOPE-LOADED',len(fixtures))
"""


def load(root, approved):
    doc, files = snap.read(root,approved)
    fixtures = []
    for item in snap.catalogue(doc,files,snap.CKAN)["dataset"]:
        key = item["identifier"][4:]
        _,fields,rows = files.get(key,(None,[],[]))
        fixtures.append([item,fields,rows])
    seed_procurement.local_admin()
    info, = json.loads(subprocess.check_output(["docker","inspect",NAME]))
    labels = info["Config"]["Labels"]
    snap.require(labels.get("com.docker.compose.project")=="portalscope-real"
                 and labels.get("com.docker.compose.service")=="ckan")
    networks = info["NetworkSettings"]["Networks"]
    snap.require(set(networks)=={"portalscope-real_default"})
    network, = json.loads(subprocess.check_output(["docker","network","inspect","portalscope-real_default"]))
    snap.require(network["Internal"] is True and
                 network["Id"]==networks["portalscope-real_default"]["NetworkID"])
    cmd = ["docker","exec","-i",info["Id"]]
    subprocess.run(cmd+["sh","-c","umask 077; set -C; cat > /tmp/portalscope-reviewed.json"],
                   input=snap.encode(fixtures),check=True,timeout=30)
    result = subprocess.run(cmd+["ckan","shell"],input="exec("+ascii(LOAD)+")\nexit()\n",
                            capture_output=True,text=True,timeout=180)
    snap.require(result.returncode==0 and "PORTALSCOPE-LOADED "+str(len(fixtures)) in result.stdout)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("approved_sha256")
    args=parser.parse_args()
    load(args.source,args.approved_sha256)

"""Add the procurement fixtures to the disposable local development sites. Never upsert."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from tools.procurement_views import annual_tables, tables
from opendata_agent_check.discovery.grant_portals import connect
from opendata_agent_check.aggregates import ORIGINS, require

RAW = "portalscope-procurement-v1"
VIEWS = "portalscope-procurement-views-v1"
ANNUAL = "portalscope-procurement-annual-v1"
SITE = Path(__file__).resolve().parents[2] / "oac-dkan"


def run(command, *, cwd=None, text=None):
    result = subprocess.run(command, cwd=cwd, input=text, capture_output=True, text=True, timeout=180)
    if result.returncode:
        raise RuntimeError("Local fixture administration failed. Inspect the development site before retrying.")
    return result.stdout


def local_admin():
    # Pin both clients to the current local socket even if the context later changes.
    host = os.environ.get("DOCKER_HOST") or run(
        ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"]).strip()
    require(host.startswith("unix:///") and Path(host[7:]).is_socket())
    os.environ.pop("DOCKER_CONTEXT", None)
    os.environ["DOCKER_HOST"] = host


def collection(views):
    if views in ("grant-twins-dkan", "grant-twins-ckan"):
        from tools.grant_pagination import COLLECTION, twins
        return COLLECTION, twins(views.rsplit("-", 1)[1])
    if views in ("grant-boundary-dkan", "grant-boundary-ckan"):
        from tools.grant_boundary import COLLECTION, tables as boundary
        return COLLECTION, boundary(views.rsplit("-", 1)[1])
    if views in ("grant-order-dkan", "grant-order-ckan"):
        from tools.grant_order import COLLECTION, tables as grants
        return COLLECTION, grants(views.rsplit("-", 1)[1])
    if views == "continuation":
        from tools.continuation_ledgers import COLLECTION, tables as fresh
        return COLLECTION, fresh()
    if views == "grouped":
        from tools.grouped_ledgers import COLLECTION, tables as grouped
        return COLLECTION, grouped()
    if views == "transfer":
        from tools.procurement_views import transfer_tables
        return "portalscope-procurement-transfer-v1", transfer_tables()
    if views == "annual":
        return ANNUAL, annual_tables()
    require(type(views) is bool)
    return (VIEWS if views else RAW), tables(views)


def available(drush, *, views=False, dictionaries=True):
    # Public catalogue enumeration misses unpublished nodes and existing harvest plans.
    name, fixtures = collection(views)
    keys = [t.slug for t in fixtures.values()]
    ids = ["dataset-" + key for key in keys]
    if dictionaries:
        ids.extend(keys)
    code = r'''$repo=\Drupal::service("dkan.harvest.harvest_plan_repository");
    $free=$repo->getPlanJson("PLAN_NAME")===NULL;
    $store=\Drupal::entityTypeManager()->getStorage("node");
    foreach (NODE_IDS as $id) {
      if ($store->loadByProperties(["uuid"=>$id])) $free=FALSE;
    }
    print $free ? "free" : "taken";'''
    require(drush("php:eval", code.replace("PLAN_NAME", name).replace("NODE_IDS", json.dumps(ids))).strip() == "free")


def check_project(site):
    require(site in ("ckan","dkan"))
    project,service,folder = (("oac-ckan","ckan",SITE.parent/"oac-ckan") if site=="ckan"
                              else ("ddev-oac-dkan","web",SITE/".ddev"))
    container = "oac-ckan-ckan-1" if site=="ckan" else "ddev-oac-dkan-web"
    labels = json.loads(run(["docker","inspect","--format","{{json .Config.Labels}}",container]))
    require(all(labels.get("com.docker.compose."+k)==v for k,v in
                (("project",project),("service",service),("project.working_dir",str(folder)))))


def preflight_fresh(site):
    """Inspect the named local compose project, public handles and hidden collisions before writing."""
    from tools.continuation_ledgers import COLLECTION, SLUGS, check_samples
    from opendata_agent_check.workspace.payment_reader import admit
    from opendata_agent_check.discovery.grant_portals import CA
    check_project(site)
    container = "oac-ckan-ckan-1"
    admit(site,None,CA)
    found = connect(site).enumerate()
    require(found.ok and not found.value.skipped and not found.value.truncated)
    check_samples(site,found.value.handles)
    prefix = "dataset-" if site=="dkan" else ""
    require(not set(found.value.handles).intersection(prefix+s for s in SLUGS.values()))
    if site=="dkan":
        require(not SITE.is_symlink() and 'name: oac-dkan' in (SITE/'.ddev/config.yaml').read_text().splitlines())
        for path in (SITE/COLLECTION,SITE/"docroot/sites/default/files"/COLLECTION):
            require(not path.exists() and not path.is_symlink() and path.parent.resolve().is_relative_to(SITE.resolve()))
        available(lambda *args:run(["ddev","drush",*args],cwd=SITE),views="continuation")
    else:
        code = ("from ckan import model\n"
                f"if any(model.Package.get(k) is not None for k in {list(SLUGS.values())!r}): raise ValueError('collision')\n"
                "print('FREE-PROCUREMENT-OK')")
        output = run(["docker","exec","-i",container,"ckan","shell"],text="exec("+repr(code)+")\nexit()\n")
        require(any(line.endswith("FREE-PROCUREMENT-OK") for line in output.splitlines()))


def dkan(views):
    name, fixtures = collection(views)
    require(not SITE.is_symlink() and 'name: oac-dkan' in (SITE/'.ddev/config.yaml').read_text().splitlines())
    def drush(*args):
        return run(["ddev", "drush", *args], cwd=SITE)

    queues = ("localize_import", "datastore_import", "post_import")
    def pending():
        status = json.loads(drush("queue:list", "--format=json"))
        return [q for q in queues if int(status[q]["items"])]

    require(not pending())
    folder = SITE / name
    public = SITE / "docroot/sites/default/files" / name
    require(not folder.exists() and not public.exists() and public.parent.resolve().is_relative_to(SITE.resolve()))
    available(drush, views=views)
    catalog = {"@context": "https://project-open-data.cio.gov/v1.1/schema/catalog.jsonld",
               "@type": "dcat:Catalog", "conformsTo": "https://project-open-data.cio.gov/v1.1/schema",
               "describedBy": "https://project-open-data.cio.gov/v1.1/schema/catalog.json", "dataset": []}
    notes = []
    base = ORIGINS["dkan"]
    for path in (folder, public):
        path.mkdir()
        path.chmod(0o755)
    def create(path, text):
        with path.open("x") as f:
            f.write(text)
        path.chmod(0o644)

    for table in fixtures.values():
        key = table.slug
        create(public / (key+".csv"), table.export())
        fields = [dict(name=f, title=f, type="integer" if table.numeric(f) else "string", description=note)
                  for f, note in table.notes.items()]
        notes.append(dict(identifier=key, data=dict(title=table.title, fields=fields)))
        catalog["dataset"].append({
            "@type": "dcat:Dataset", "identifier": "dataset-"+key, "title": table.title, "description": table.description,
            "keyword": ["synthetic", "grants" if views in ("grant-order-dkan", "grant-boundary-dkan", "grant-twins-dkan") else "procurement"], "modified": "2026-12-19" if views in ("grouped","continuation") else "2026-12-18",
            "publisher": {"@type": "org:Organization", "name": "PortalScope"},
            "contactPoint": {"@type": "vcard:Contact", "fn": "Test", "hasEmail": "mailto:example@agency.example"},
            "accessLevel": "public", "bureauCode": ["999:20"], "programCode": ["999:002"],
            "distribution": [{"@type": "dcat:Distribution", "title": table.title, "format": "CSV",
                              "mediaType": "text/csv", "downloadURL": f"{base}/sites/default/files/{name}/{key}.csv",
                              "describedBy": f"{base}/api/1/metastore/schemas/data-dictionary/items/{key}",
                              "describedByType": "application/vnd.tableschema+json"}]})
    create(folder / "data.json", json.dumps(catalog))
    create(folder / "notes.json", json.dumps(notes))
    code = r'''$s=\Drupal::service("dkan.metastore.service");
    $t="data-dictionary";
    $list=json_decode(file_get_contents("/var/www/html/FIXTURE_NAME/notes.json"),TRUE);
    foreach ($list as $v) {
      if (\Drupal::entityTypeManager()->getStorage("node")->loadByProperties(["uuid"=>$v["identifier"]]))
        throw new Exception("collision");
    }
    foreach ($list as $v) {
      $s->post($t,$s->getValidMetadataFactory()->get(json_encode($v),$t));
      $s->publish($t,$v["identifier"]); print "created-ok";
    }'''
    require(drush("php:eval", code.replace("FIXTURE_NAME", name)).count("created-ok") == len(fixtures))
    available(drush, views=views, dictionaries=False)
    drush("dkan:harvest:register", "--identifier="+name, "--extract-uri=file:///var/www/html/"+name+"/data.json")
    drush("dkan:harvest:run", name)
    for _ in range(5):
        jobs = pending()
        if not jobs:
            return
        for q in jobs:
            drush("queue:run", q)
    require(not pending())


def ckan(views):
    data = []
    for table in collection(views)[1].values():
        fields = [dict(id=f, type="int4" if table.numeric(f) else "text", info={"notes": note})
                  for f, note in table.notes.items()]
        data.append((table.slug, table.title, table.records, fields, table.description))
    code = """def action(op, **params):
    return toolkit.get_action(op)({'ignore_auth':True},params)
org=action('organization_show',id='doe')['id']
from ckan import model
if any(model.Package.get(k) is not None for k,*_ in fixtures): raise ValueError('collision')
for slug,title,records,fields,description in fixtures:
    pkg=action('package_create',name=slug,title=title,notes=description,owner_org=org,private=False,license_id='cc-zero')
    res=action('resource_create',package_id=pkg['id'],name=title,url='https://localhost:8443/dataset/'+slug,format='CSV')
    rid=res['id']
    action('resource_patch',id=rid,url='https://localhost:8443/datastore/dump/'+rid)
    action('datastore_create',resource_id=rid,force=True,fields=fields,records=records)
print('CREATED-PROCUREMENT-OK')"""
    payload = f"fixtures={data!r}\n" + code
    output = run(["docker", "exec", "-i", "oac-ckan-ckan-1", "ckan", "shell"],
                 text="exec("+repr(payload)+")\nexit()\n")
    require(any(line.endswith("CREATED-PROCUREMENT-OK") for line in output.splitlines()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--create-local", choices=("dkan", "ckan"), required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--views", action="store_true", help="Create only contract and payment snapshots")
    group.add_argument("--transfer", action="store_true", help="Create Birch and Willow with all six views")
    group.add_argument("--annual", action="store_true", help="Create only the annual amendment tables")
    group.add_argument("--grouped", action="store_true", help="Create only Alder and Linden and their payment views")
    group.add_argument("--continuation", action="store_true", help="Create only four unfamiliar ledgers and payment views")
    options = parser.parse_args()
    site = options.create_local
    views = "grouped" if options.grouped else "transfer" if options.transfer else "annual" if options.annual else options.views
    if options.continuation:
        views = "continuation"
    _, fixtures = collection(views)
    if options.continuation:
        local_admin()
        preflight_fresh(site)
    elif options.grouped:
        from tools.run_native_procurement import preview
        preview()
    elif views:
        from tools.procurement_study import inspect
        inspect(site, paired=options.annual, annual=options.transfer)  # reject source drift before administration
    found = connect(site).enumerate()
    targets = {("dataset-" if site == "dkan" else "") + table.slug for table in fixtures.values()}
    require(found.ok and not found.value.truncated and not targets.intersection(found.value.handles))
    if options.grouped or options.continuation:
        if options.continuation:
            from tools.continuation_ledgers import check_samples
        else:
            from tools.grouped_ledgers import check_samples
        require(not found.value.skipped)
        check_samples(site,found.value.handles)
    if options.transfer:
        from opendata_agent_check.sample import choose
        handles = set(found.value.handles)
        require(choose(handles | targets, 20) == choose(handles, 20))
        require(targets <= set(choose(handles | targets, 18, "1")))
    local_admin()
    (dkan if site == "dkan" else ckan)(views)
    require(all(connect(site).metadata(key).ok for key in targets))
    print(site, "created", len(fixtures), "procurement tables")

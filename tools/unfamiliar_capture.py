"""Publish fictional records only in the new isolated copies. Capture native rankings."""
import argparse
import base64
import json
from pathlib import Path
import secrets
from urllib.parse import urlencode

from tools import unfamiliar_queries as q

lab, b, require = q.lab, q.b, q.require
ROOT = lab.ROOT / "rankings"


def index_key(key):
    return ("lab-" if key.startswith("ps26-") else "cms-") + key


def catalogue(site):
    _, entries, files, _ = q.cases.cases()
    items = b.snap.catalogue(dict(entries=[entries[k] for k in sorted(entries)]), files, b.BASE[site])
    for item in items["dataset"]:
        item["identifier"] = index_key(item["identifier"][4:])
    return items


def write(path, data):
    require(path.resolve() == path and path.is_relative_to(lab.LAB))
    with path.open("xb") as f:
        f.write(data)
    path.chmod(0o644)


def prepare():
    require(ROOT.resolve() == ROOT)
    ROOT.mkdir(mode=0o700)
    files = q.cases.cases()[2]
    for site, folder in (("dkan","site/docroot/sites/default/files"), ("ckan","published")):
        for key, (body, _, _) in files.items():
            write(lab.LAB/folder/"snapshot"/(key+".csv"), body)
    write(lab.LAB/"site"/"fiction.json", b.snap.encode(catalogue("dkan")))
    q.save(ROOT, "plan", pin())


CKAN = """from ckan.plugins import toolkit
from ckan import model
import base64,json
if toolkit.config['ckan.site_url']!='http://127.0.0.1:18581' or 'datapusher' in toolkit.config['ckan.plugins']:
    raise ValueError('wrong environment')
def action(operation,**args):
    return toolkit.get_action(operation)({'user':'lab_admin'},args)
items=json.loads(base64.b64decode("PAYLOAD"))
if len(items)!=16 or any(model.Package.get(item['identifier']) is not None for item in items):
    raise ValueError('unexpected collision')
org=action('organization_create',name='fictional-series',title='Fictional research series')['id']
for item in items:
    pkg=action('package_create',name=item['identifier'],title=item['title'],notes=item['description'],
               author=item['publisher']['name'],owner_org=org,private=False)
    link=item['distribution'][0]['downloadURL']
    if not link.startswith('http://127.0.0.1:18581/snapshot/ps26-'):
        raise ValueError('unexpected URL')
    action('resource_create',package_id=pkg['id'],name=item['title'],url=link,
           format='CSV',mimetype='text/csv')
print('SERIES-'+marker,flush=True)
"""


def publish(c, site):
    require(c.NAME == lab.NAME and c.LAB == lab.LAB)
    container = c.target(site)
    if site == "dkan":
        expected = b.snap.encode(catalogue(site))
        require(b.snap.read_file(lab.LAB/"site", "fiction.json", 80000) == expected)
        cli = ["exec","-w","/var/www/html",container,"vendor/bin/drush","--uri="+b.BASE[site],"-y"]
        c.docker(*cli, "dkan:harvest:register", "--identifier=fictional",
                 "--extract-uri=file:///var/www/html/fiction.json")
        c.docker(*cli, "dkan:harvest:run", "fictional")
        for op in ("cr", "search-api:reset-tracker", "search-api:index"):
            c.docker(*cli, op)
    else:
        payload = base64.b64encode(b.snap.encode(catalogue(site)["dataset"])).decode()
        code = CKAN.replace("PAYLOAD", payload)
        nonce = secrets.token_hex(12)
        guarded = ("import os\nmarker="+ascii(nonce)+"\ntry:\n    exec("+ascii(code)+")"
                   "\nexcept BaseException:\n    os._exit(1)")
        out = c.docker("exec","-i",container,"ckan","shell",
                       data=("exec("+ascii(guarded)+")\nexit()\n").encode())
        require(("SERIES-"+nonce).encode() in out)
        c.docker("exec",container,"ckan","search-index","rebuild")
    require(c.target(site) == container)


def inventory(site, doc, entries):
    if site == "dkan":
        raw = doc["results"]
        rows = raw.values() if isinstance(raw, dict) else raw
        names = [r["identifier"] for r in rows]
        total = int(doc["total"])
    else:
        require(doc["success"] is True)
        names = [r["name"] for r in doc["result"]["results"]]
        total = doc["result"]["count"]
    require(total == len(names) == len(entries))
    require(set(names) == {index_key(k) for k in entries})


def check(site, entries, files):
    portal = b.Portal(site, entries, files)
    path = '/api/1/search?page-size=50&facets=false' if site == 'dkan' else '/api/3/action/package_search?rows=50'
    inventory(site, json.loads(portal.fetch(path), object_pairs_hook=b.snap.unique), entries)
    for item in catalogue(site)["dataset"]:
        name = item["identifier"]
        path = ("/api/1/metastore/schemas/dataset/items/"+name+"?show-reference-ids=" if site == "dkan"
                else "/api/3/action/package_show?id="+name)
        doc = json.loads(portal.fetch(path), object_pairs_hook=b.snap.unique)
        if site == "dkan":
            require(doc["identifier"] == name and doc["accessLevel"] == "public")
            resource, = doc["distribution"]
            link = resource["data"]["downloadURL"]
            desc = doc["description"]
        else:
            require(doc["success"] is True)
            doc = doc["result"]
            require(doc["name"] == name and doc["private"] is False)
            resource, = doc["resources"]
            link = resource["url"]
            desc = doc["notes"]
        require(link == item["distribution"][0]["downloadURL"])
        require(doc["title"] == item["title"] and desc == item["description"])
        require(portal.fetch(link[len(b.BASE[site]):]) == files[name[4:]][0])


def parse(site, doc, entries):
    total, _ = b.native.parse(site, doc)
    require(total <= len(entries))
    raw = doc["result"]["results"] if site == "ckan" else doc["results"]
    ids = []
    for row in raw.values() if isinstance(raw, dict) else raw:
        name = row["name" if site == "ckan" else "identifier"]
        key = name[4:]
        require(key in entries and name == index_key(key) and key not in ids)
        require(row["title"] == entries[key]["title"])
        require(row["notes" if site == "ckan" else "description"] == entries[key]["description"])
        ids.append(key)
    return ids


def capture(site, entries, files, terms):
    portal = b.Portal(site, entries, files)
    result = {}
    require(len(terms) <= 45)
    for term in terms:
        require(term and b.st.checked(dict(query=term)) == term)
        path = ("/api/3/action/package_search?"+urlencode(dict(q=term, rows=8)) if site == "ckan"
                else "/api/1/search?"+urlencode({"fulltext":term,"page-size":8,"facets":"false"}))
        result[term] = parse(site, json.loads(portal.fetch(path), object_pairs_hook=b.snap.unique), entries)
    return result


def terms(work, tasks, j):
    words = [word for m,i in q.cases.schedule(j) for word in work[j,m,i]]
    words.extend(q.policy.keyword(t.question, []) for t in tasks.values())
    return list(dict.fromkeys(word for word in words if word))


def pin():
    return dict(questions=q.get(q.ROOT, "closed"), clone=q.digest(q.get(lab.ROOT, "clone")),
                code=[b.snap.digest(Path(f).read_bytes()) for f in
                      (__file__,lab.__file__,lab.clone.__file__,b.native.__file__)])


def verify(close=False):
    work, _ = q.generate()
    tasks, entries, _, _, _ = q.collection()
    require(q.get(ROOT,"plan") == pin())
    result = {}
    for site in b.BASE:
        blocks = q.get(ROOT, site)
        require(set(blocks) == {"1","2"})
        for j in (1,2):
            orders = blocks[str(j)]
            require(set(orders) == set(terms(work,tasks,j)))
            for ids in orders.values():
                require(type(ids) is list and len(set(ids)) == len(ids) <= 8 and set(ids) <= entries.keys())
            result[site,j] = orders
    expected = q.digest([pin(), [result[k] for k in b.BLOCKS]])
    if close:
        q.save(ROOT, "closed", expected)
    require(q.get(ROOT,"closed") == expected)
    return result


def run(site, install):
    work, _ = q.generate()
    tasks, entries, files, _, _ = q.collection()
    require(site in b.BASE and q.get(ROOT,"plan") == pin() and not (ROOT/(site+".json")).exists())
    with lab.isolated() as c:
        attempt = "attempt-" + site + "-" + secrets.token_hex(6)
        q.save(ROOT, attempt, dict(plan=pin(), install=install))
        try:
            c.start(site)
            if install:
                q.save(ROOT, "start-"+site, pin())
                publish(c, site)
            check(site, entries, files)
            ranks = {}
            for j in (1,2):
                words = terms(work, tasks, j)
                a = capture(site, entries, files, words)
                require(a == capture(site, entries, files, list(reversed(words))))
                ranks[str(j)] = a
                print(site, j, len(a), "stable native queries", flush=True)
            check(site, entries, files)
            c.target(site)
            q.save(ROOT, site, ranks)
        finally:
            c.stop()
        c.parked()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("prepare","dkan","ckan","seal","verify","stop"))
    parser.add_argument("--read-only", action="store_true")
    args = parser.parse_args()
    if args.step == "prepare":
        q.generate()
        with lab.isolated() as c:
            for services in b.lab.GROUPS.values():
                for service in services:
                    require(c.identity(service,False) == q.get(lab.ROOT, "clone")[service])
            prepare()
    elif args.step in b.BASE:
        run(args.step, not args.read_only)
    elif args.step == "stop":
        with lab.isolated() as c:
            c.stop()
    else:
        verify(args.step == "seal")
        print("Verified native lists")

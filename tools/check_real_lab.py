"""Verify snapshot files, catalogue metadata and every local datastore page."""
import argparse
import json
from pathlib import Path
import re

from opendata_agent_check.fetcher import Fetcher, Limits
from tools import real_snapshot as snap

require = snap.require


def mapped(columns):
    fields = [name.lower().replace("-", "").replace(" ", "_") for name in columns]
    require(len(set(fields)) == len(fields))
    return fields


def verify(platform, root, approved):
    base = {"dkan":snap.DKAN,"ckan":snap.CKAN}[platform]
    doc,files = snap.read(root,approved)
    client = Fetcher(base, allow_private=True,
                     limits=Limits(max_requests=170,min_interval=.12,max_redirects=0))

    def fetch(path, *, raw=False):
        require(path.startswith("/") and "//" not in path)
        result = client.fetch(base+path,purpose="local-snapshot",max_bytes=1_500_000)
        r = result.response
        require(result.outcome=="fetched" and r and r.status==200 and r.url==base+path
                and not r.redirects and not r.truncated and not r.undecoded)
        if raw:
            return r.body
        return json.loads(r.body, object_pairs_hook=snap.unique)

    dkan = platform=="dkan"
    if dkan:
        search = fetch("/api/1/search?page-size=50&facets=false")
        results = search["results"]
        ids = [x["identifier"] for x in (results.values() if isinstance(results,dict) else results)]
        total = int(search["total"])
    else:
        search = fetch("/api/3/action/package_search?rows=50")
        require(search["success"] is True)
        ids = [x["name"] for x in search["result"]["results"]]
        total = search["result"]["count"]
    datasets = snap.catalogue(doc,files,base)["dataset"]
    require(total == len(ids) == len(datasets) and set(ids) == {x["identifier"] for x in datasets})
    report = dict(platform=platform,approved=approved,entries=total,tables={})
    for item in datasets:
        name = item["identifier"]
        key = name[4:]
        if dkan:
            data = fetch("/api/1/metastore/schemas/dataset/items/"+name+"?show-reference-ids=")
            require(data["identifier"] == name and data["accessLevel"]=="public")
            resources = data.get("distribution",[])
            description = data["description"]
        else:
            reply = fetch("/api/3/action/package_show?id="+name)
            data = reply["result"]
            require(reply["success"] is True and data["name"] == name and data["private"] is False)
            resources = data["resources"]
            description = data["notes"]
        require(data["title"]==item["title"] and description==item["description"])
        if key not in files:
            require(not resources)
            continue
        resource, = resources
        rid = resource["identifier" if dkan else "id"]
        require(re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",rid))
        url = item["distribution"][0]["downloadURL"]
        require(url == (resource["data"]["downloadURL"] if dkan else resource["url"]))
        body,columns,original = files[key]
        require(fetch(url[len(base):],raw=True)==body)
        fields = mapped(columns) if dkan else columns
        observed = []
        for offset in range(0,len(original),100):
            tail = f"limit=100&offset={offset}"
            if dkan:
                page = fetch("/api/1/datastore/query/"+rid+"?"+tail)
                require(page["query"]["resources"]==[{"id":rid,"alias":"t"}])
                n,rows = page["count"],page["results"]
            else:
                reply = fetch("/api/3/action/datastore_search?resource_id="+rid+"&include_total=true&"+tail)
                page = reply["result"]
                require(reply["success"] is True and page["resource_id"]==rid and page["total_was_estimated"] is False)
                n,rows = page["total"],page["records"]
            require(type(n) is int and n == len(original) and len(rows)==min(100,n-offset))
            for row in rows:
                if not dkan:
                    require(type(row.pop("_id")) is int)
                require(set(row) == set(fields) and all(type(v) is str for v in row.values()))
                observed.append([row[k] for k in fields])
        require(snap.fingerprint(original)==snap.fingerprint(observed))
        report["tables"][key] = dict(resource=rid, rows=len(observed), fields=fields,
                                    content=snap.fingerprint(observed), sha256=snap.digest(body))
    require(report["tables"].keys()==files.keys())
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform",choices=("dkan","ckan"))
    parser.add_argument("source",type=Path)
    parser.add_argument("approved_sha256")
    args = parser.parse_args()
    print(json.dumps(verify(args.platform,args.source,args.approved_sha256),indent=2))

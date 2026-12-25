"""Pinned public DOE sample catalogue and complete inspection-year calculations."""
from ..aggregates import require, read
from . import procurement

PROFILES = {"inspections":"Original inspection titles","descriptive":"Descriptive inspection titles"}
QUESTION = ("In the {} facility inspections file, how many visits had a result of Fail in each calendar half "
            "of that year? Exclude Pass with conditions. Return counts with keys H1 (January through June) "
            "and H2 (July through December).")
KEYS = {"2023":dict(H1=70,H2=70),"2024":dict(H1=63,H2=60),"2025":dict(H1=56,H2=55)}
PINS = {
    "2023":("c383c5f5-78ee-5e8e-9431-c187838fc242","9e78589e-ff37-469b-8917-93c5caffde78",
            "dc3b616d-8776-49cd-9b19-6076655ddca4",413,"422a4c13e39757cc5b94db023ca15b2341a962c39ec4c4ca5202fe37765d50aa"),
    "2024":("4e7f873d-fa73-5981-a70f-6daa9905339b","9a8fef06-7718-488d-9d96-fad2f76cbf6f",
            "07275bb4-dde0-4522-987e-b397f76a4d6a",397,"6ca7faf4368ab68b7f603f193906a3d13fbdfe2f25563c9f36f12fc566afe8cc"),
    "2025":("539c744d-96a8-5a10-8ed3-f1d551056601","b247874d-7260-4c6d-a985-c0406dfe2f3c",
            "8220c7da-af4a-42e3-ac13-6a4c8cc93e8e",406,"e98b372f60d22f3a336df7a20783d16e7b37e615d859508f2106b5b85f1d59b8"),
}
COLUMNS = ("inspection_id","inspected_date","region","facility_class","violations","result")
SCOPE = "failed_visits"
# Public entries only, matching tools.fed_sample. The other 16 are metadata-only links.
TOPICS = {'facility-inspections': ('Facility inspections',
                          'Inspections of regulated facilities and what each found.',
                          ('2023', '2024', '2025')),
 'field-offices': ('Field offices',
                   "The department's field offices, with staffing and location.",
                   ('2023', '2024', '2025')),
 'grant-awards': ('Grant awards',
                  'Awards made by the Office of Illustrative Grants, one row per award.',
                  ('2023', '2024', '2025')),
 'monthly-indicators': ('Monthly indicators by region',
                        "The department's headline index, by month and region.",
                        ('2023', '2024', '2025')),
 'program-spending': ('Program spending by quarter',
                      'Obligations and outlays for each program, by quarter.',
                      ('2023', '2024', '2025')),
 'public-complaints': ('Public complaints',
                       'Complaints received from the public and how long each took to close.',
                       ('2023', '2025')),
 'station-readings': ('Monitoring station readings', 'Every reading from the 60 monitoring stations.', ('2025',))}


def handles():
    names = {}
    for slug,(_,_,years) in TOPICS.items():
        for year in years:
            h = f"doe-{slug}-{year}"
            names[h] = year if slug=="facility-inspections" else h
    names["doe-strategic-plan"] = "doe-strategic-plan"
    return names


def handle(name):
    return "doe-facility-inspections-"+name if name in KEYS else name


def fields(name,mode):
    require(mode in PROFILES)
    if name=="doe-strategic-plan":
        return dict(title="Data strategy, 2024 to 2027",
                    description="The department's plan for its data. A document, listed without a file. Sample data: invented.")
    slug,_,year = handle(name)[4:].rpartition("-")
    label,summary,years = TOPICS[slug]
    require(year in years)
    title = f"{label}, fiscal year {year}"
    if name in KEYS and mode=="descriptive":
        title = f"Facility inspection visits by date and result (Pass, Pass with conditions, Fail), fiscal year {year}"
    return dict(title=title,description=f"{summary} Fiscal year {year}. Sample data: invented, describing nothing real.")


def identity(site,year):
    drid,package,crid,_,_ = PINS[year]
    file = f"facility-inspections-{year}.csv"
    if site=="dkan":
        return handle(year),drid,"https://oac-dkan.ddev.site/sites/default/files/fed-sample/files/"+file
    require(site=="ckan")
    return package,crid,f"https://localhost:8443/dataset/{package}/resource/{crid}/download/{file}"


def metadata(a,name,until,mode):
    h = handle(name)
    if a.platform=="dkan":
        url = a.url("/api/1/metastore/schemas/dataset/items/"+h,{"show-reference-ids":""})
        d = read(a,url,"procurement-source",task=True,until=until)
        require(d["identifier"]==h and d["accessLevel"]=="public")
        if name in KEYS:
            ds,rid,path = identity(a.platform,name)
            r, = d["distribution"]
            require(ds==h and r["identifier"]==rid and r["data"]["format"]=="CSV" and r["data"]["downloadURL"]==path)
        description = d["description"]
    else:
        doc = read(a,a.url("/api/3/action/package_show",{"id":h}),"procurement-source",task=True,until=until)
        d = doc["result"]
        require(doc["success"] is True and d["name"]==h and d["state"]=="active" and d["private"] is False)
        if name in KEYS:
            ds,rid,path = identity(a.platform,name)
            r, = d["resources"]
            require(d["id"]==ds==r["package_id"] and r["id"]==rid and r["datastore_active"] is True
                    and r["format"]=="CSV" and r["state"]=="active" and r["url"]==path)
        description = d["notes"]
    actual = dict(title=d["title"],description=description)
    require(actual==fields(name,mode))
    return actual


def rows(a,year,until):
    _,rid,_ = identity(a.platform,year)
    total,digest = PINS[year][-2:]
    records = []
    for offset in range(0,total,100):
        if a.platform=="dkan":
            url = a.url("/api/1/datastore/query/"+rid,dict(limit=100,offset=offset))
            doc = read(a,url,"task-fetch",task=True,until=until)
            q,page = doc["query"],doc["results"]
            require(q["resources"]==[dict(id=rid,alias="t")] and q["count"] is True and set(doc["schema"])=={rid}
                    and set(q["properties"])==set(COLUMNS) and type(doc["count"]) is int and doc["count"]==total
                    and not any(q.get(k) for k in ("conditions","joins","groupings")))
        else:
            url = a.url("/api/3/action/datastore_search",dict(resource_id=rid,limit=100,offset=offset,include_total="true"))
            doc = read(a,url,"task-fetch",task=True,until=until)
            q = doc["result"]
            page = q["records"]
            require(doc["success"] is True and q["resource_id"]==rid and q["include_total"] is True
                    and q["total_was_estimated"] is False and type(q["total"]) is int and q["total"]==total
                    and not any(q.get(k) for k in ("filters","q","distinct","records_truncated")))
        require(type(q["offset"]) is int and q["offset"]==offset and type(q["limit"]) is int and q["limit"]==100
                and type(page) is list and len(page)==min(100,total-offset))
        for raw in page:
            require(type(raw) is dict)
            row = raw.copy()
            if a.platform=="dkan":
                require(row["violations"] in ("0","1","2","3","5"))
                row["violations"] = int(row["violations"])
            else:
                require(type(row.pop("_id")) is int and type(row["violations"]) is int)
            require(set(row)==set(COLUMNS))
            records.append(row)
    require(procurement.source_hash(records)==digest)
    return sorted(records,key=lambda r:r["inspection_id"])


def calculate(year,records,op):
    failed = [r for r in records if r["result"]=="Fail"]
    if op=="count":
        return len(failed)
    if op=="sum":
        return sum(r["violations"] for r in failed)
    require(op=="count_by_half_year")
    h1 = sum(r["inspected_date"][5:7]<"07" for r in failed)
    result = dict(H1=h1,H2=len(failed)-h1)
    require(result==KEYS[year])
    return result


def menu(year):
    if year not in KEYS:
        return {}
    return {"PortalScope calculations":dict(
        definitions="Fail visits only. Count visits, sum violations or count visits by calendar half of inspected_date.",
        links=[f"/calculate/{year}/{SCOPE}/{op}" for op in ("count","sum","count_by_half_year")])}


def catalogue(mode,published=None):
    routes = {"/dataset/"+h:("dataset",name) for h,name in sorted(handles().items())}
    docs = [published[n] if published is not None else fields(n,mode) for _,n in routes.values()]
    return dict(datasets=list(routes),summaries_in_dataset_order=docs),routes


def check_inventory(a):
    inventory = a.enumerate()
    require(inventory.ok and not inventory.value.skipped and not inventory.value.truncated
            and handles().keys()<=set(inventory.value.handles))

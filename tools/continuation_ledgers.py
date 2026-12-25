"""Four independent local payment fixtures. Dates, duplicates and currency are intentional."""
from functools import lru_cache

from opendata_agent_check.aggregates import require
from opendata_agent_check.adapters.base import ENUMERATION_LIMIT
from opendata_agent_check.sample import choose
from tools import grouped_ledgers, procurement as raw, procurement_views as views

COLLECTION = "portalscope-continuation-v1"
SLUGS = {
    "ash": "portalscope-ash-procurement-v1-8", "ash-payments": "portalscope-ash-payments-v1-1",
    "elm": "portalscope-elm-procurement-v1-11", "elm-payments": "portalscope-elm-payments-v1-16",
    "oak": "portalscope-oak-procurement-v1-9", "oak-payments": "portalscope-oak-payments-v1-37",
    "spruce": "portalscope-spruce-procurement-v1-13", "spruce-payments": "portalscope-spruce-payments-v1-37",
}
# Each entry is a separate payment, including equal amounts on the same day.
PAYMENTS = {
    "ash": "0101 0204 0318 0318 0630 0701 1218",
    "elm": "0609 0630 0701 0718 0917 1012 1207 1231",
    "oak": "0126 0513 0630 0701 0910 1208",
    "spruce": "0119 0228 0322 0630 0701 0804 0917 1103 1231",
}


def source(name):
    prefix = name[0].upper()
    rows = []

    def add(day, kind, cid, amount, cur="USD"):
        rows.append([f"{prefix}{len(rows)+1:02}",prefix+str(cid),day,kind,cur,amount])

    add("2024-04-01","award",1,8800)
    add("2024-06-01","award",2,7300)
    add("2024-08-01","award",3,5200,"CAD")
    add("2024-12-31","payment",1,715)
    add("2025-02-01","amendment",1,-100)
    add("2025-05-01","payment",3,715,"CAD")
    for day in PAYMENTS[name].split():
        add(f"2025-{day[:2]}-{day[2:]}","payment",2 if day in ("0630","0701") else 1,
            715 if day < "0901" else 315)
    add("2025-07-02","cancellation",2,0)
    add("2026-01-01","payment",1,315)
    rows.extend([r for r in rows if r[2] in ("2025-06-30","2025-07-01")])
    return [dict(zip(raw.FIELDS,[f"R{i:03}",*r],strict=True)) for i,r in enumerate(rows,1)]


@lru_cache
def tables():
    from opendata_agent_check.workspace.payment_reader import FRESH, KEYS
    fixtures = {}
    require(set(PAYMENTS)==set(FRESH))
    for name in PAYMENTS:
        records = source(name)
        payments = views.project(records)["payments"]
        ids,values = grouped_ledgers.sql(records)
        require(values["halves"]==KEYS[name] and values["distinct"]==2)
        require(ids==sorted(p["transaction_id"] for p in payments
                            if p["currency"]=="USD" and p["payment_date"].startswith("2025-")))
        title = "Procurement ledger "+name.title()
        fixtures[name] = views.Table(SLUGS[name],title,
            "Invented procurement transactions for PortalScope local testing. Amounts are in whole currency units.",
            dict(zip(raw.FIELDS,raw.NOTES,strict=True)),records)
        key = name+"-payments"
        fixtures[key] = views.Table(SLUGS[key],"Distinct payments "+name.title(),
            f"Synthetic snapshot derived from {title}. One payment per transaction. All currencies. "
            "Amounts are in whole currency units.",views.PAYMENTS,payments)
    return fixtures


def check_samples(site,handles):
    additions = {("dataset-" if site=="dkan" else "")+slug for slug in SLUGS.values()}
    before = set(handles)-additions
    require(len(before|additions)<ENUMERATION_LIMIT)
    for size,seed in ((20,()),(18,("1",))):
        require(choose(before,size,*seed)==choose(before|additions,size,*seed))


# Public identifiers from the two named disposable sites.
PINS = {
    "dkan": {
        "ash": [
            "dataset-portalscope-ash-procurement-v1-8",
            "3967a3b3-f552-551e-86f8-91907e2a3c49"
        ],
        "ash-payments": [
            "dataset-portalscope-ash-payments-v1-1",
            "54b2ab35-a418-5d9f-8bef-fe12dfe4de51"
        ],
        "elm": [
            "dataset-portalscope-elm-procurement-v1-11",
            "223cfa3c-8ba8-5ee7-99a6-171a8ae8f230"
        ],
        "elm-payments": [
            "dataset-portalscope-elm-payments-v1-16",
            "69706d3f-b265-5073-878f-150c093a8c37"
        ],
        "oak": [
            "dataset-portalscope-oak-procurement-v1-9",
            "b39c99ba-33ae-5070-bcf4-bf9557e9f138"
        ],
        "oak-payments": [
            "dataset-portalscope-oak-payments-v1-37",
            "5df97557-e748-5ae9-adf5-63da12912e61"
        ],
        "spruce": [
            "dataset-portalscope-spruce-procurement-v1-13",
            "3b279921-8ded-567b-acdb-0e683dcc4b54"
        ],
        "spruce-payments": [
            "dataset-portalscope-spruce-payments-v1-37",
            "0b5c4c14-e924-5ff1-9eba-cbb01fad8063"
        ]
    },
    "ckan": {
        "ash": [
            "faa93973-8c6f-46f4-ae1d-a4a8ce4748d4",
            "43e792ec-e336-4227-950b-7f601f110411"
        ],
        "ash-payments": [
            "be7fe3c4-54d9-483e-9e29-f8b2cebdc3b7",
            "98243c9a-a811-4e47-a98c-ad6c8a9dd3b4"
        ],
        "elm": [
            "08a5fafa-ac3a-4f53-8ef4-70132ab16576",
            "03af0d9f-3ca6-4728-8ec9-cb405db2ad36"
        ],
        "elm-payments": [
            "356d23e8-8d80-4cc9-a031-935851e3fd5f",
            "9a2a9449-79ca-4944-89e4-0eafbee02c47"
        ],
        "oak": [
            "9986cff4-f877-4406-af0e-95750ac6d57d",
            "e97c97bb-3669-4e33-9b8f-4dcd3b8e2f98"
        ],
        "oak-payments": [
            "0f22c2ae-1e38-4aa1-a0de-9855f8c8bc92",
            "cd4b3b8d-e42e-4c8f-9498-b513cc84462b"
        ],
        "spruce": [
            "1c9d2a03-5a71-4c24-8a3a-e8eed7db91ec",
            "4ce2c10c-9a29-4c4f-ab39-035e7f50c60a"
        ],
        "spruce-payments": [
            "108adc0e-518c-4380-8f74-24063c2777e8",
            "e11bbb9a-65b4-4902-8314-919eadb5ddf3"
        ]
    }
}

"""Additional local grouped-payment fixtures. Independent of the older frozen catalogues."""
from functools import lru_cache
import sqlite3

from opendata_agent_check.aggregates import require
from opendata_agent_check.adapters.base import ENUMERATION_LIMIT
from opendata_agent_check.sample import choose
from tools import procurement as raw, procurement_views as views

COLLECTION = "portalscope-grouped-payments-v1"
SLUGS = {
    "alder":"portalscope-alder-procurement-v1-22",
    "alder-payments":"portalscope-alder-payments-v1-28",
    "linden":"portalscope-linden-procurement-v1-9",
    "linden-payments":"portalscope-linden-payments-v1-18",
}

LEDGERS = {
    "alder": """A01 A1 2024-01-01 award USD 9000
A02 A2 2024-02-02 award USD 7000
A03 A3 2024-05-06 award USD 10000
A04 A4 2024-06-07 award USD 12000
A05 A5 2024-07-08 award CAD 4000
A06 A1 2024-12-31 payment USD 600
A07 A1 2025-01-01 payment USD 600
A08 A2 2025-01-20 payment USD 1200
A09 A2 2025-02-20 payment USD 1200
A10 A2 2025-03-15 cancellation USD 0
A11 A3 2025-04-14 payment USD 800
A12 A5 2025-05-19 payment CAD 220
A13 A4 2025-05-21 payment USD 950
A14 A1 2025-06-30 payment USD 800
A15 A3 2025-07-01 payment USD 430
A16 A3 2025-07-29 amendment USD -250
A17 A4 2025-12-31 payment USD 500
A18 A1 2026-01-01 payment USD 250
A14 A1 2025-06-30 payment USD 800
A15 A3 2025-07-01 payment USD 430""",
    "linden": """L01 L1 2024-04-02 award USD 12000
L02 L2 2024-07-01 award USD 15000
L03 L3 2025-02-01 award USD 6000
L04 L4 2024-01-01 award EUR 7500
L05 L2 2024-12-31 payment USD 500
L06 L1 2025-06-30 payment USD 950
L07 L1 2025-07-01 payment USD 950
L08 L1 2025-08-03 cancellation USD 0
L09 L3 2025-10-02 payment USD 340
L10 L2 2025-11-17 payment USD 600
L11 L2 2025-09-14 payment USD 980
L12 L3 2025-12-31 payment USD 1450
L13 L4 2025-05-06 payment EUR 305
L14 L2 2026-01-01 payment USD 1450
L15 L3 2025-09-01 amendment USD 100
L06 L1 2025-06-30 payment USD 950
L10 L2 2025-11-17 payment USD 600""",
}
KEYS = {"alder":dict(distinct=4,halves=dict(H1=6,H2=2)),
        "linden":dict(distinct=3,halves=dict(H1=1,H2=5))}


def rows(ledger):
    result=[]
    for i,line in enumerate(LEDGERS[ledger].splitlines(),1):
        *parts,amount=line.split()
        result.append(dict(zip(raw.FIELDS,[f"R{i:03}",*parts,int(amount)],strict=True)))
    return result


def sql(source):
    db=sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE ledger (id PRIMARY KEY, tx, cid, day, kind, currency, amount INTEGER)")
        db.executemany("INSERT INTO ledger VALUES(?,?,?,?,?,?,?)",
                       [tuple(r[k] for k in raw.FIELDS) for r in source])
        db.execute("""CREATE VIEW eligible AS SELECT DISTINCT tx,cid,day,amount FROM ledger
            WHERE kind='payment' AND currency='USD' AND day BETWEEN '2025-01-01' AND '2025-12-31'""")
        count,total,distinct,h1,h2=db.execute("""SELECT COUNT(*), SUM(amount), COUNT(DISTINCT cid),
            COUNT(*) FILTER (WHERE day<='2025-06-30'), COUNT(*) FILTER (WHERE day>='2025-07-01')
            FROM eligible""").fetchone()
        ids=[row[0] for row in db.execute("SELECT tx FROM eligible ORDER BY tx")]
        require(len(set(ids))==count)
        return ids,dict(count=count,sum=total,distinct=distinct,halves=dict(H1=h1,H2=h2))
    finally:
        db.close()


@lru_cache
def tables():
    fixtures={}
    for name in LEDGERS:
        source=rows(name)
        projected=views.project(source)["payments"]
        _,values=sql(source)
        require(all(values[k]==v for k,v in KEYS[name].items()))
        title="Procurement ledger "+name.title()
        fixtures[name]=views.Table(SLUGS[name],title,
            "Invented procurement transactions for PortalScope local testing. Amounts are in whole currency units.",
            dict(zip(raw.FIELDS,raw.NOTES,strict=True)),source)
        key=name+"-payments"
        fixtures[key]=views.Table(SLUGS[key],"Distinct payments "+name.title(),
            f"Synthetic snapshot derived from {title}. One payment per transaction. All currencies. "
            "Amounts are in whole currency units.",views.PAYMENTS,projected)
    return fixtures


def handle(site,name):
    return ("dataset-" if site=="dkan" else "")+SLUGS[name]


def check_samples(site,handles):
    targets={handle(site,n) for n in SLUGS}
    before=set(handles)-targets
    require(len(before|targets)<ENUMERATION_LIMIT)
    require(choose(before,20)==choose(before|targets,20))
    require(choose(before,18,"1")==choose(before|targets,18,"1"))

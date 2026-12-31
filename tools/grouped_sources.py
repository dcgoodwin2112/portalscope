"""Read-only bindings for the four new datasets, with no change to historical discovery."""
from functools import lru_cache
import json

from opendata_agent_check.aggregates import read, require
from tools import grouped_ledgers as data, run_payment_discovery as pay, procurement_study as source
from tools import run_procurement_receipts as study

api,base = pay.api,pay.base
PINS={
    "dkan":{
        "alder":("dataset-portalscope-alder-procurement-v1-22","6e8708fd-84c0-5401-9c41-38c992350fc0"),
        "alder-payments":("dataset-portalscope-alder-payments-v1-28","fc722458-0223-5a55-9ec6-7af9a11cbbab"),
        "linden":("dataset-portalscope-linden-procurement-v1-9","b61e03d7-95a2-5068-9a93-c6e2f3c4ac1c"),
        "linden-payments":("dataset-portalscope-linden-payments-v1-18","960ab843-12da-5dc3-b251-07625686531c"),
    },
    "ckan":{
        "alder":("3c6cc0a7-9e94-4a65-956e-577c5575d96e","83552cd8-e5bf-4463-baae-42b8c155a561"),
        "alder-payments":("9a44b06f-02e3-441f-8c49-d8c033c331f0","16f38218-1579-4086-891f-c1d521983248"),
        "linden":("e287da17-b5ce-46d9-8e53-bcbee69e4a74","6023f6a4-5b8f-472f-88c3-9bf91fd3203d"),
        "linden-payments":("cb70d3c5-e636-4cc7-bda7-814462f319ba","10bfbc3e-9b96-4a0a-addf-f3170deb72e5"),
    },
}
STANDARD=(("payments_2025","count"),("payments_2025","sum"))


def catalogue(adapter):
    api.check_adapter(adapter)
    got=adapter.enumerate()
    require(got.ok and not got.value.truncated and not got.value.skipped)
    site=adapter.platform
    names={api.identity(site,n)[0]:n for n in api.tables()}
    names.update({data.handle(site,n):n for n in data.SLUGS})
    require(len(names)==20 and names.keys()<=set(got.value.handles))
    data.check_samples(site,got.value.handles)
    return dict(sorted(names.items()))


def metadata(adapter,name,until):
    api.check_adapter(adapter)
    site=adapter.platform
    ds,rid=PINS[site][name]
    handle=data.handle(site,name)
    table=data.tables()[name]
    if site=="dkan":
        url=adapter.url("/api/1/metastore/schemas/dataset/items/"+handle,{"show-reference-ids":""})
        doc=read(adapter,url,"procurement-source",task=True,until=until)
        res,=doc["distribution"]
        require(doc["identifier"]==ds==handle and doc["accessLevel"]=="public" and res["identifier"]==rid)
        fields=res["data"]
        require(fields["format"]=="CSV" and fields["downloadURL"]==
                adapter.base+"/sites/default/files/"+data.COLLECTION+"/"+table.slug+".csv")
        description=doc["description"]
    else:
        url=adapter.url("/api/3/action/package_show",{"id":handle})
        wire=read(adapter,url,"procurement-source",task=True,until=until)
        require(wire["success"] is True)
        doc=wire["result"]
        res,=doc["resources"]
        require(doc["id"]==ds and doc["name"]==handle and doc["state"]=="active" and doc["private"] is False)
        require(res["package_id"]==ds and res["id"]==rid and res["datastore_active"] is True and
                res["state"]=="active" and res["format"]=="CSV" and res["url"]==adapter.base+"/datastore/dump/"+rid)
        description=doc["notes"]
    require(doc["title"]==table.title and description==table.description)
    return dict(title=table.title,description=table.description)


def verified(adapter,name,until):
    api.check_adapter(adapter)
    rid=PINS[adapter.platform][name][1]
    wire=read(adapter,api.calc.source_url(adapter,rid),"task-fetch",task=True,until=until)
    table=data.tables()[name]
    rows=source.validate_table(adapter.platform,name,rid,wire,table)
    require(api.calc.source_hash(rows)==api.calc.source_hash(table.records))
    return sorted(rows,key=lambda r:r[next(iter(table.notes))])


@lru_cache
def oracle(name,pair):
    require(pair in STANDARD+pay.Payments.EXTRA)
    ids,values=data.sql(data.rows(name.partition("-")[0]))
    label={v:k for k,v in pay.OPS.items()}.get(pair[1],pair[1])
    return dict(scope=pair[0],operation=pair[1],selected=ids,result=values[label])


def calculate(name,rows,pair):
    kind=api.kind(name)
    c=(pay.calculate(kind,rows,pair[1]) if pair in pay.Payments.EXTRA else api.calc.calculate(kind,rows,*pair))
    require(base.same(c,oracle(name,pair)))
    return c


class Operations(pay.Payments):
    @staticmethod
    def choices(name):
        return pay.Payments.EXTRA if name in data.SLUGS else pay.Payments.choices(name)

    @staticmethod
    def verify(j,name,pair):
        require(pair in STANDARD or (pay.Payments.enabled(j) and pair in pay.Payments.EXTRA))
        return oracle(name,pair)


def menu(j,name):
    if name not in data.SLUGS:
        return pay.menu(j,name)
    def block(pairs,description):
        return dict(definitions=description,links=[f"/calculate/{name}/{scope}/{op}" for scope,op in pairs])
    return [block(STANDARD,api.calc.glossary("payments")),
            block(pay.Payments.EXTRA,pay.DESCRIPTION) if pay.Payments.enabled(j) else None]


def progress(j,events,*,published,gap):
    stats=base.metrics(j,events,published=tuple(published)+tuple(data.SLUGS),gap=gap,
                       extension=Operations,additional=data.SLUGS)
    stats["listed"] &= pay.Payments.enabled(j)
    return stats


class Reader(pay.Browser):
    progress=staticmethod(progress)

    def run(self,name,arguments,until):
        address=arguments.get("url")
        route=self.links.get(address) if name=="read" and set(arguments)=={"url"} and isinstance(address,str) else None
        if not route or (route[0]!="catalogue" and route[1] not in data.SLUGS):
            return super().run(name,arguments,until)
        links={}
        event=dict(kind=route[0])
        if route[0]=="catalogue":
            links={"/dataset/"+h:("dataset",n) for h,n in catalogue(self.adapter).items()}
            payload=dict(datasets=list(links))
        else:
            action,key,*args=route
            event.update(source=key,absolute=address.startswith(self.adapter.base+"/"))
            if action=="dataset":
                payload=metadata(self.adapter,key,until)
                payload["rows"]="/rows/"+key
                links[payload["rows"]]=("rows",key)
                for label,pairs,group in zip(("PortalScope calculations","Additional PortalScope calculations"),
                                             (STANDARD,pay.Payments.EXTRA),menu(self.job,key),strict=True):
                    if group:
                        payload[label]=group
                        for path,pair in zip(group["links"],pairs,strict=True):
                            require(path==f"/calculate/{key}/{pair[0]}/{pair[1]}")
                            links[path]=("calculation",key,*pair)
            else:
                rows=verified(self.adapter,key,until)
                if action=="rows":
                    columns=list(data.tables()[key].notes)
                    payload=dict(columns=columns,records=[[r[k] for k in columns] for r in rows])
                else:
                    require(action=="calculation")
                    c=calculate(key,rows,tuple(args))
                    event["receipt"]=c
                    return study.page(self,api.Page(event=event,links={}),self.render(self.job,key,c))
        return study.page(self,api.Page(event=event,links=links),json.dumps(payload,separators=(",",":")))

    def ran(self,turn,number,call,result,since):
        e=result.event
        if e["kind"]=="dataset" and e["source"] in data.SLUGS:
            obj=json.loads(result.data)
            visible=[obj.get("PortalScope calculations"),obj.get("Additional PortalScope calculations")]
            require(visible==menu(self.job,e["source"]))
            self.presented.append(dict(event=len(self.events),digest=base.digest(visible)))
            return api.Browser.ran(self,turn,number,call,result,since)
        return super().ran(turn,number,call,result,since)


def preview():
    pay.native.preview()
    for site in PINS:
        a=pay.native.connect(site)
        catalogue(a)
        for name in data.SLUGS:
            metadata(a,name,None)
            rows=verified(a,name,None)
            for pair in STANDARD+pay.Payments.EXTRA:
                calculate(name,rows,pair)
        print(site,"four additional resources verified against SQL",flush=True)

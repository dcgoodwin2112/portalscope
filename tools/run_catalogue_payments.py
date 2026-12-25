"""Cross verified catalogue summaries with a repeated JSON instruction on local grouped trials."""
import argparse
from dataclasses import replace
from itertools import product
import json
import os
from pathlib import Path

from opendata_agent_check.aggregates import require
from opendata_agent_check.tasks import shown
from tools import run_grouped_payments as grouped

base, native, study = grouped.base, grouped.native, grouped.study
ROOT = Path("private/observatory/catalogue-payments-v1")
CONDITIONS = ("links", "summaries", "links-json", "summaries-json")
REMINDER = (" When you have the counts, begin your final answer with { and end it with }. "
            "Return only the JSON object with H1 and H2 integer counts, without Markdown or code fences. "
            "If you cannot find the answer, return NO ANSWER.")


def schedule():
    cells = [(site,ledger) for ledger,site in product(grouped.KEYS,native.ORIGINS)]
    for rnd in range(4):
        for model in tuple(base.MODELS)[::(-1 if rnd % 2 else 1)]:
            for slot in range(4):
                for offset in (0, 4):
                    yield [dict(round=rnd+1, model=model, site=site, ledger=ledger, question="halves",
                                arm="native", variant="extended",
                                condition=CONDITIONS[(slot+i+rnd+(model=="oss")) % 4])
                           for i,(site,ledger) in enumerate(cells[offset:offset+4])]


def filename(j):
    require(j["condition"] in CONDITIONS)
    return study.filename(j)[:-5]+"-"+j["condition"]+".json"


def question(j):
    original = grouped.pay.question(j)
    return (replace(original, sentence=original.sentence+REMINDER)
            if j["condition"].endswith("-json") else original)


def catalogue(site, summaries):
    # Both sites' complete metadata are verified by sources.preview before model access.
    # Use only the known fixture strings, including identical treatment of distractors.
    rows = {}
    for key, table in (grouped.api.tables() | grouped.data.tables()).items():
        slug = ("dataset-" if site=="dkan" else "") + table.slug
        rows["/dataset/"+slug] = dict(title=table.title, description=table.description)
    require(len(rows)==20)
    result = dict(datasets=sorted(rows))
    if summaries:
        result["summaries_in_dataset_order"] = [rows[url] for url in result["datasets"]]
    return result


def body(j):
    return catalogue(j["site"], j["condition"].startswith("summaries"))


def wire(data):
    return json.dumps(data,separators=(",",":"))


def protocol():
    return base.digest(["catalogue-payments/1", grouped.protocol(), CONDITIONS, REMINDER,
                        [wire(catalogue(site, mode)) for site in native.ORIGINS for mode in (False, True)]])


class Reader(grouped.Browser):
    design = staticmethod(protocol)

    def __init__(self,*args):
        super().__init__(*args)
        self.catalogues = []

    def run(self,name,arguments,until):
        page = super().run(name,arguments,until)
        if isinstance(page,grouped.api.Page) and page.event["kind"]=="catalogue":
            expected = body(self.job)
            require(page.data==wire(dict(datasets=expected["datasets"])))
            require(list(page.links)==expected["datasets"])
            return study.page(self,page,wire(expected))
        return page

    def ran(self,turn,number,call,result,since):
        if result.event["kind"]=="catalogue":
            self.catalogues.append(dict(event=len(self.events), digest=base.digest(result.data)))
        return super().ran(turn,number,call,result,since)


def validate(record,j):
    require(set(j)==set(base.FIELDS)|{"variant","condition"} and j["condition"] in CONDITIONS
            and j["variant"]=="extended" and j["question"]=="halves")
    data = body(j)
    core = {k:v for k,v in record.items() if k!="catalogues"}
    grouped.validate(core,j,design=protocol,question=question,catalogue=data)
    expected = [dict(event=i,digest=base.digest(wire(data)))
                for i,e in enumerate(record["initial"]["events"]) if e["kind"]=="catalogue"]
    require(base.same(record["catalogues"],expected))
    return record


def run(j):
    record, reader = native.play(j,Reader,question(j),grouped.Model)
    record.update(presented=reader.presented,charges=reader.model.charges,grades=reader.grades,
                  reminder=base.digest(reader.reminder) if reader.reminder else None,catalogues=reader.catalogues)
    return validate(record,j)


def load(j,root=ROOT):
    return study.load(root,j,validate,name=filename)


def preview(root=ROOT):
    require(root.absolute()==root.resolve())
    jobs = [j for batch in schedule() for j in batch]
    require(len(jobs)==len(set(map(filename,jobs)))==256)
    seen = set()
    for j in jobs:
        path = root/filename(j)
        if path.exists() or path.is_symlink():
            row = load(j,root)["initial"]
            require(row["id"] not in seen)
            seen.add(row["id"])
        text = wire(body(j))
        require(shown.preview(text,base.Redactor())==(text,len(text)))
    grouped.sources.preview()
    print("256 grouped starts ·",len(seen),"validated prior records",flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--run-local-models",action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    preview()
    if args.run_local_models:
        study.execute(schedule(), run, validate, ROOT, name=filename)

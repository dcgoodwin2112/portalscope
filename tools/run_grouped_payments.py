"""Grouped answer grading and at most one evidence-preserving JSON retry on local procurement portals."""
import argparse
import json
import os
from pathlib import Path
import re

from opendata_agent_check.aggregates import require
from opendata_agent_check.tasks import quality, shown
from tools import grouped_ledgers as data, grouped_sources as sources
from tools import run_payment_discovery as pay, run_procurement_receipts as study

base,native,api=pay.base,pay.native,pay.api
ROOT=Path("private/observatory/grouped-payments-v1")
KEYS=pay.KEYS | data.KEYS
PROMPT=("Use only the evidence already provided. Return just one JSON object with exactly the keys "
        "H1 and H2 and nonnegative integer counts. No prose, code fences or additional tools. "
        "If the evidence is insufficient return NO ANSWER.")
PARSED=("object","vector","labeled","fenced","prefixed")
UNREAD=("empty","declined","invalid-object","missing","masked")


def schedule():
    # The two ledger pairs alternate the opening slot. Both menus occur equally often in each position.
    for index,batch in enumerate(pay.schedule()):
        extra=[j | dict(ledger={"birch":"alder","willow":"linden"}[j["ledger"]]) for j in batch]
        yield from ((batch,extra) if (index//2+batch[0]["round"])%2 else (extra,batch))


def protocol():
    return base.digest(["grouped-payments/1",pay.protocol(),KEYS,PROMPT,quality.VERSION,sources.PINS,
                        {k:[t.slug,t.title,t.description,t.notes,t.records] for k,t in data.tables().items()},
                        [sources.menu(dict(variant=v),k) for v in pay.ARMS for k in data.SLUGS]])


def expected(j):
    return KEYS[j["ledger"]][j["question"]]


def diagnostic(shape,counts,key):
    require(shape in PARSED+UNREAD)
    if shape in PARSED:
        require(isinstance(counts,dict) and set(counts)=={"H1","H2"}
                and all(type(v) is int and 0<=v<10**12 for v in counts.values()))
    else:
        require(counts is None)
    return dict(shape=shape,counts=counts,facts=None if counts is None else counts==key,
                compliant=shape=="object")


def assess(text,key):
    """Save only normalized numbers from a complete response, never arbitrary model text."""
    if len(text)<=quality.TEXT and not text.strip(" \t\r\n"):
        return diagnostic("empty",None,key)
    result=quality.grouped_check(text,key,shown.KEYED)
    shape=result["shape"]
    counts=None
    if shape in ("object","prefixed","fenced"):
        body=text.strip()
        if shape=="prefixed":
            body=body.partition(":")[2]
        elif shape=="fenced":
            body=body.split("\n",1)[1].rsplit("\n",1)[0]
        counts=json.loads(body,object_pairs_hook=quality.unique)
    if shape in ("vector","labeled"):
        kind,answer=quality.grader.read(text)
        body=answer if kind=="answer" else text.strip()
        counts=(quality.labeled(body,key) if shape=="labeled" else
                dict(zip(key,map(int,re.findall(quality.COUNT,body)),strict=True)))
    parsed=diagnostic(shape,counts,key)
    require(parsed["facts"] is result["facts"] and parsed["compliant"]==(result["format"] is True))
    return parsed


def eligible(row,grade):
    # No correct-source, reference value, or grading signal enters this decision.
    return (row["job"]["question"]=="halves" and row["outcome"]=="no-answer" and
            not row["declined"] and grade["shape"] not in ("object","masked","missing","declined") and
            row["tokens"]+row["estimated"]+native.LIMITS["reply_tokens"]<=native.LIMITS["tokens"] and
            row["milliseconds"]<1000*native.LIMITS["seconds"] and
            row["calls"]<native.LIMITS["tool_calls"] and row["turns"]<native.LIMITS["turns"] and
            any(e["kind"]=="calculation" and e["delivered"] and
                e["receipt"]["operation"]==pay.OPS["halves"] for e in row["events"]))


class Model(study.Meter):
    def _request(self,*args):
        request=super()._request(*args)
        if self.recovery:
            require(self.recovery=="format" and "tools" not in request)
            require(request["messages"]==self.previous+[dict(role="user",content=PROMPT)])
        else:
            self.previous=request["messages"]
        return request


class Browser(sources.Reader):
    design=staticmethod(protocol)
    expected=staticmethod(expected)

    def __init__(self,*args):
        super().__init__(*args)
        self.grades=[]

    def reply(self,turn,reply):
        if self.job["question"]!="halves":
            return super().reply(turn,reply)
        if reply.calls or reply.stop!="end":
            return
        grade=assess(reply.text,expected(self.job))
        self.grades.append(grade)
        answer=grade["counts"] if grade["compliant"] else None
        outcome="no-answer" if answer is None else ("correct" if grade["facts"] else "wrong")
        self.last=self.snapshot(self.model.counters,outcome,declined=grade["shape"]=="declined",answer=answer)
        if self.first is None:
            self.first=self.last

    def correction(self):
        if self.model.recovery or not self.grades or not eligible(self.first,self.grades[0]):
            return None
        self.model.recovery="format"
        self.reminder=PROMPT
        return PROMPT


def increment(j,event,catalogue=None):
    """Rebuild a successful read from frozen public data without retaining a transcript."""
    site=j["site"]
    origin=native.ORIGINS[site]
    action=event["kind"]
    if action=="catalogue":
        address=origin
        handles=[api.identity(site,k)[0] for k in api.tables()]+[data.handle(site,k) for k in data.SLUGS]
        body=catalogue if catalogue is not None else dict(datasets=["/dataset/"+h for h in sorted(handles)])
    else:
        name=event["source"]
        table=(data.tables() if name in data.SLUGS else api.tables())[name]
        address=origin if event["absolute"] else ""
        if action=="dataset":
            address+="/dataset/"+(data.handle(site,name) if name in data.SLUGS else api.identity(site,name)[0])
            body=dict(title=table.title,description=table.description,rows="/rows/"+name)
            for key,group in zip(("PortalScope calculations","Additional PortalScope calculations"),
                                 sources.menu(j,name),strict=True):
                if group:
                    body[key]=group
        elif action=="rows":
            address+="/rows/"+name
            cols=list(table.notes)
            body=dict(columns=cols,records=[[r[k] for k in cols] for r in table.records])
        else:
            c=event["receipt"]
            address+=f'/calculate/{name}/{c["scope"]}/{c["operation"]}'
            body=json.loads(study.rendered(j,name,c))
    message,_=shown.result("read","",json.dumps(body,separators=(",",":")),base.Redactor())
    return len(message)+len("read")+len(json.dumps({"url":address}))+16


def validate(record,j,*,design=protocol,question=pay.question,catalogue=None):
    require(j["arm"]=="native" and j["variant"] in pay.ARMS and j["question"] in pay.QUESTIONS)
    require(j["site"] in native.ORIGINS and j["model"] in base.MODELS and j["ledger"] in KEYS
            and type(j["round"]) is int and 1<=j["round"]<=4)
    grades=record["grades"]
    rows=[r for r in (record["initial"],record["followup"]) if r is not None and
          r["outcome"] in base.GRADED and j["question"]=="halves"]
    require(type(grades) is list and len(grades)==len(rows))
    for row,g in zip(rows,grades,strict=True):
        require(base.same(g,diagnostic(g["shape"],g["counts"],expected(j))))
        require(g["compliant"]==(row["outcome"] in ("correct","wrong")))
        require(row["declined"]==(g["shape"]=="declined"))
        require(base.same(row["answer"],g["counts"] if g["compliant"] else None))
    def check(row,gap):
        require(base.same(row["job"],j) and row["protocol"]==base.digest([design(),j,row["id"]]))
        q=question(j)
        model=base.LocalModel(None,base.MODELS[j["model"]],retries=0)
        text,_=shown.question(q.asked(),base.Redactor())
        req=model._request(shown.system(q.answer_format),[dict(role="user",text=text)],
                           api.Browser.definitions(),native.LIMITS["reply_tokens"])
        require(row["first_request"]==base.digest(req))
        base.check_trial(row,gap,expected(j))
        require(base.same(row["progress"],sources.progress(j,row["events"],published=pay.pub.NAMES,gap=gap)))
    retry=bool(grades and eligible(record["initial"],grades[0]))
    core={k:v for k,v in record.items() if k!="grades"}
    study.validate(core,j,check=check,menu=sources.menu,question=question,format_prompt=PROMPT if retry else None)
    # Unlogged details are bounded: a trailing slash on the root URL
    # and one of three fixed refusal messages, at most once per refusal.
    final=record["followup"] or record["initial"]
    total=slashes=0
    for turn in range(1,len(record["charges"])):
        if retry and turn==record["initial"]["turns"]:
            continue
        pages=[e for e in final["events"] if e["turn"]==turn]
        size=sum(increment(j,e,catalogue) for e in pages)
        roots=sum(e["kind"]=="catalogue" for e in pages)
        total+=size
        slashes+=roots
        bound=(size+roots+128*final["refused"]+2)//3
        require(total//3<=record["charges"][turn][0]-record["charges"][0][0]
                <=(total+slashes+128*final["refused"]+2)//3)
        require(size//3<=record["charges"][turn][0]-record["charges"][turn-1][0])
        require(record["charges"][turn][0]-record["charges"][turn-1][0]<=bound)
    if retry:
        first,final=record["initial"],record["followup"]
        require(base.same(first["events"],final["events"]) and first["refused"]==final["refused"])
        require(len(record["charges"])==first["turns"]+1)
    return record


def run(j):
    r,browser=native.play(j,Browser,pay.question(j),Model)
    r.update(presented=browser.presented,charges=browser.model.charges,grades=browser.grades,
             reminder=base.digest(browser.reminder) if browser.reminder else None)
    return validate(r,j)


def preview(root=ROOT):
    require(root.absolute()==root.resolve())
    jobs=[j for batch in schedule() for j in batch]
    require(len(jobs)==len(set(map(study.filename,jobs)))==256)
    seen=set()
    for j in jobs:
        path=root/study.filename(j)
        if path.exists() or path.is_symlink():
            r=study.load(root,j,validate)
            require(r["initial"]["id"] not in seen)
            seen.add(r["initial"]["id"])
    sources.preview()
    print("256 starts ·",len(seen),"validated prior records",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--run-local-models",action="store_true")
    args=parser.parse_args()
    os.umask(0o077)
    preview()
    if args.run_local_models:
        study.execute(schedule(),run,validate,ROOT)


if __name__=="__main__":
    main()

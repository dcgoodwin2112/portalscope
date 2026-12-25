"""Fixed local procurement experiments. Receipt language and continuation are assigned independently."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from itertools import product
import json
import os
from pathlib import Path

from opendata_agent_check.aggregates import require, unique
from opendata_agent_check.tasks import shown
from opendata_agent_check.workspace.engine import read_file
from tools import run_native_procurement as native

base, api, pub = native.base, native.api, native.pub
ROOT = Path("private/observatory/procurement-receipts-v2")
QUESTIONS = ("amendments", "value", "paid")
ARMS = ("plain-generic", "net-generic", "plain-targeted", "net-targeted")
PROMPTS = {
    "targeted": native.REMINDERS["continue"],
    "generic": "Please try again to answer the original question, then give the requested answer line.",
}
NOTE = ("Signed net change in USD from 2025 amendments, including changes before cancellation. "
        "This sum already combines increases and decreases. The raw ledger, annual amendments "
        "and contract views represent the same net change for this ledger, not separate amounts.")


def schedule(questions=QUESTIONS, arms=ARMS):
    pairs = tuple(product(native.ORIGINS, base.raw.TRANSFER))
    for rnd in range(4):
        for i in range(len(questions)):
            q = questions[(i+rnd) % len(questions)]
            for model in tuple(base.MODELS)[::(-1 if (rnd+i)%2 else 1)]:
                for slot in range(len(arms)):
                    yield [dict(round=rnd+1, model=model, site=site, ledger=ledger, question=q,
                                arm="native", variant=arms[(rnd+questions.index(q)+slot+n+(model=="oss")) % len(arms)])
                           for n,(site,ledger) in enumerate(pairs)]


def filename(j):
    return base.filename(j).removesuffix(".json")+"-"+j["variant"]+".json"


def protocol():
    return base.digest(["receipts/2",native.protocol(),QUESTIONS,ARMS,PROMPTS,NOTE])


def retry(row):
    if native.trigger(row) == "continue":
        return row["job"]["variant"].split("-")[1]
    return None


def rendered(job, source, c):
    data = dict(computed_by="PortalScope", scope=c["scope"], operation=c["operation"], result=c["result"])
    if job["variant"].startswith("net-") and (c["scope"],c["operation"]) == ("amendments_2025","sum"):
        data.update(measure=source.split("-")[0]+"/USD/amendments_2025/net", meaning=NOTE)
    return json.dumps(data,separators=(",",":"))


def page(browser, result, text, **changes):
    require(shown.preview(text,browser.adapter.fetcher.redactor) == (text,len(text)))
    return replace(result,data=text,**changes)


class Meter(native.Model):
    """Keep only the reservation and the change in usage, including a blocked final request."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.charges=[]

    def complete(self,system,messages,tools,max_tokens,gate=None,until=None):
        t=gate.trial
        sent,usage,estimated=t.requests,t.tokens_in+t.tokens_out,t.tokens_estimated
        try:
            return super().complete(system,messages,tools,max_tokens,gate,until)
        finally:
            self.charges.append([gate.estimate,t.requests-sent,t.tokens_in+t.tokens_out-usage,
                                 t.tokens_estimated-estimated])


def costs(record,question,format_prompt=None):
    final=record["followup"] or record["initial"]
    charges=record["charges"]
    require(type(charges) is list and len(charges)==final["turns"]+int(
        final["outcome"]=="provider-error" or final["reason"] in ("tokens","model-requests")
        or (final["reason"]=="time" and len(charges)>final["turns"])))
    text,_ = shown.question(question.asked(),base.Redactor())
    size = native.solver._size([dict(role="user",text=text)],api.Browser.definitions(),
                               shown.system(question.answer_format))
    require(charges and charges[0][0]==size//3+native.LIMITS["reply_tokens"])
    if record["followup"]:
        gap=record["initial"]["turns"]
        require(len(charges)>gap)
        # Only the fixed user reminder is appended. The estimate rounds down.
        if format_prompt is not None:
            require(record["recovery"]=="format")
            added=len(format_prompt)+len(json.dumps([]))-len(json.dumps(api.Browser.definitions()))
        else:
            added=len(PROMPTS[record["recovery"]])
        require(charges[gap][0]-charges[gap-1][0] in (added//3,(added+2)//3))
    require(len(charges)>=final["requests"])
    usage=estimated=0
    for i,entry in enumerate(charges):
        require(type(entry) is list and len(entry)==4 and all(type(v) is int and v>=0 for v in entry))
        reserve,written,actual,estimate=entry
        # History only grows. Allow six escaped bytes per character
        # plus the bounded question, link arguments, refusals and system.
        require(native.LIMITS["reply_tokens"]<=reserve<=2*shown.TRIAL_MAX+10000)
        require(not i or (format_prompt and i==record["initial"]["turns"]) or reserve>charges[i-1][0])
        require(written==int(i<final["requests"]) and actual<=2*(10**9-1))
        if i==final["turns"] and written and final["reason"]!="malformed":
            require(estimate==reserve)
        require((written or not (actual or estimate)) and (not estimate or (not actual and estimate==reserve)))
        over = usage+estimated+reserve > native.LIMITS["tokens"]
        if i==final["turns"] and final["reason"]=="tokens":
            require(over and not written)
        elif written:
            require(not over)
        usage+=actual
        estimated+=estimate
        if record["followup"] and i+1==record["initial"]["turns"]:
            require((usage,estimated)==(record["initial"]["tokens"],record["initial"]["estimated"]))
    require((usage,estimated)==(final["tokens"],final["estimated"]))


class Browser(native.Browser):
    design = staticmethod(protocol)

    def fingerprint(self):
        return base.digest([self.design(),self.job,self.identifier])

    render = staticmethod(rendered)
    reminder = None

    def __init__(self, *args):
        super().__init__(*args)
        self.presented = []

    def run(self, name, arguments, until):
        result = super().run(name,arguments,until)
        if isinstance(result,api.Page) and result.event["kind"]=="calculation":
            e = result.event
            text = self.render(self.job,e["source"],e["receipt"])
            return page(self,result,text)
        return result

    def ran(self, turn, number, call, result, since):
        if result.event["kind"]=="calculation":
            self.presented.append(dict(event=len(self.events),digest=base.digest(result.data)))
        return super().ran(turn,number,call,result,since)

    def correction(self):
        if self.model.recovery:
            return None
        self.model.recovery = retry(self.first)
        self.reminder = PROMPTS.get(self.model.recovery)
        return self.reminder


def validate(record,j,*,check=None,menu=None,question=base.question,format_prompt=None):
    require(j["arm"]=="native" and set(record)=={"initial","followup","recovery","publication","presented","reminder","charges"})
    initial = record["initial"]
    if check is None:
        require(j["variant"] in ARMS and j["question"] in QUESTIONS)
        def check(row, gap):
            base.validate(row,j,published=pub.NAMES,gap=gap,fingerprint=base.digest([protocol(),j,row['id']]))
        check(initial,0)
        action = retry(initial)
    else:
        check(initial,0)
        action = "format" if format_prompt else None
    require(record["reminder"] == (base.digest(format_prompt or PROMPTS[action]) if action else None))
    native.validate_history(record,j,action,check)
    final = record["followup"] or initial
    costs(record,question(j),format_prompt)
    for row in (initial,final):
        require(row["turns"] or not row["calls"])
        require(row["estimated"]<=native.LIMITS["tokens"])
        if not row["requests"]:
            require(row["estimated"]==row["tokens"]==0)
        if row["reason"]=="malformed":
            require(row["requests"]==row["turns"]+1)
        if row["reason"] in ("tokens","model-requests"):
            require(row["turns"]>0 and row["requests"]==row["turns"])
            needed = set(range(1,row["turns"]+1)) - {e["turn"] for e in row["events"]}
            if row is not initial:
                needed.discard(initial["turns"])
            require(len(needed)<=row["refused"])
    if final["requests"]>initial["requests"]:
        require(initial["milliseconds"]<=1000*native.LIMITS["seconds"])
        require(initial["tokens"]+initial["estimated"]+native.LIMITS["reply_tokens"]<=native.LIMITS["tokens"])
    # A refusal before the reminder cannot account for an empty turn after it.
    if action:
        stop = final["turns"] if final["outcome"]=="provider-error" else final["requests"]-1
        missing = set(range(initial["turns"]+1,stop+1)) - {e["turn"] for e in final["events"]}
        require(len(missing) <= final["refused"]-initial["refused"])
    expected = []
    for i,e in enumerate(final["events"]):
        if e["kind"]=="calculation":
            value=rendered(j,e["source"],e["receipt"])
        elif menu and e["kind"]=="dataset":
            value=menu(j,e["source"])
        else:
            continue
        expected.append(dict(event=i,digest=base.digest(value)))
    require(base.same(record["presented"],expected))
    return record


def run(j, browser_type=Browser, question=base.question, audit=validate):
    record,browser = native.play(j,browser_type,question(j),Meter)
    record.update(presented=browser.presented,charges=browser.model.charges,
                  reminder=base.digest(browser.reminder) if browser.reminder else None)
    return audit(record,j)


def load(root,j,audit=validate,*,name=filename):
    require(root.absolute()==root.resolve())
    data = read_file(root,name(j),131072)
    require(len(data)<=131072)
    return audit(json.loads(data,object_pairs_hook=unique),j)


def execute(batches, runner=run, audit=validate, root=ROOT, *, name=filename):
    require(root.absolute()==root.resolve())
    root.mkdir(parents=True,exist_ok=True)
    def resume(j):
        path = root/name(j)
        if not path.exists():
            r = runner(j)
            with path.open("x") as stream:
                json.dump(r,stream)
            final = r["followup"] or r["initial"]
            if final["outcome"]=="provider-error" and final["reason"] not in ("malformed","timeout"):
                raise RuntimeError("Local model unavailable. Check LM Studio before resuming.")
        return load(root,j,audit,name=name)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for batch in batches:
            for r in pool.map(resume,batch):
                before = r["initial"]
                print(name(before["job"]),before["outcome"],r["recovery"],
                      (r["followup"] or before)["outcome"],flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--run-local-models",action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    native.preview()
    print("384 receipt and retry conversations",flush=True)
    if args.run_local_models:
        execute(schedule())


if __name__=="__main__":
    main()

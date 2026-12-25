"""Compare existing published links against two additional PortalScope payment operations."""
import argparse
from datetime import date
import json
import os

from opendata_agent_check.aggregates import require
from opendata_agent_check.tasks import quality, questions, shown
from tools import run_procurement_receipts as study

base, native, api, pub = study.base, study.native, study.api, study.pub
ARMS = ("existing", "extended")
QUESTIONS = {
    "distinct": "How many distinct contracts received at least one USD payment during 2025, including contracts later cancelled?",
    "halves": "How many USD payment transactions occurred in each half of 2025, including payments before cancellation? "
              "Return counts with keys H1 (January through June) and H2 (July through December).",
}
OPS = dict(distinct="count_distinct_contracts", halves="count_by_half_year")
DESCRIPTION = ("USD payments in 2025 including payments before cancellation, once per transaction ID. "
               "Count distinct contracts or count transactions by payment date in H1 (Jan–Jun) and H2 (Jul–Dec).")
# Independently reconciled against the transaction IDs in the frozen ledgers.
KEYS = {"birch": dict(distinct=5,halves=dict(H1=3,H2=4)), "willow": dict(distinct=4,halves=dict(H1=2,H2=2))}


def schedule():
    return study.schedule(tuple(QUESTIONS),ARMS)


def question(j):
    q = j["question"]
    text = QUESTIONS[q]
    return questions.Question("payment-discovery","business","number",
        f"For {j['ledger'].title()} procurement, "+text[0].lower()+text[1:],
        (("portal URL",native.ORIGINS[j["site"]]+"/"),),
        answer_format=shown.KEYED if q=="halves" else None)


def expected(j):
    return KEYS[j["ledger"]][j["question"]]


def protocol():
    return base.digest(["payments/1",native.protocol(),QUESTIONS,ARMS,OPS,DESCRIPTION,KEYS,shown.JSON_SYSTEM])


def calculate(kind, rows, op):
    require(kind in ("raw","payments") and op in OPS.values())
    payments = {}
    for r in rows:
        day = r["event_date" if kind=="raw" else "payment_date"]
        tx, contract, currency = r["transaction_id"],r["contract_id"],r["currency"]
        require(all(type(x) is str and x for x in (tx,contract,currency,day)))
        require(date.fromisoformat(day).isoformat()==day)
        if kind=="raw":
            require(r["event_type"] in ("award","amendment","payment","cancellation"))
            if r["event_type"]!="payment":
                continue
        if currency!="USD" or not day.startswith("2025-"):
            continue
        item = (contract,"H1" if day<"2025-07-01" else "H2")
        require(payments.setdefault(tx,item)==item)
    if op==OPS["distinct"]:
        value = len({cid for cid,_ in payments.values()})
    else:
        value = {h:sum(half==h for _,half in payments.values()) for h in ("H1","H2")}
    return dict(scope="payments_2025",operation=op,selected=sorted(payments),result=value)


class Payments:
    EXTRA = tuple(("payments_2025",o) for o in OPS.values())

    @staticmethod
    def target(j):
        return ("payments_2025",OPS[j["question"]])

    @staticmethod
    def enabled(j):
        return j["variant"]=="extended"

    @staticmethod
    def choices(source):
        return Payments.EXTRA if source in pub.NAMES and api.kind(source) in ("raw","payments") else ()

    @staticmethod
    def oracle(ledger,pair):
        require(pair in Payments.EXTRA)
        name = ledger+"-payments"
        paid = [r for r in api.tables()[name].records if r["currency"]=="USD"
                and "2025-01-01"<=r["payment_date"]<="2025-12-31"]
        result = len(set(r["contract_id"] for r in paid))
        if pair[1]==OPS["halves"]:
            first = sum(int(r["payment_date"][5:7])<=6 for r in paid)
            result = dict(H1=first,H2=len(paid)-first)
        require(result==KEYS[ledger][next(k for k,v in OPS.items() if v==pair[1])])
        return dict(scope=pair[0],operation=pair[1],selected=sorted(r["transaction_id"] for r in paid),result=result)


def progress(j,events,*,published,gap):
    stats = base.metrics(j,events,published=published,gap=gap,extension=Payments)
    # Raw and payment rows remain suitable even when the new operation is absent.
    stats["listed"] &= Payments.enabled(j)
    return stats


def links(source):
    return {f"/calculate/{source}/{scope}/{op}":("payment",source,scope,op)
            for scope,op in Payments.choices(source)}


def menu(j,source):
    # Reconstruct the expected declarations independently of route registration.
    original = pub.manifest(source) if source in pub.NAMES else None
    standard = {k:original[k] for k in ("definitions","links")} if original else None
    extra = None
    if Payments.enabled(j) and Payments.choices(source):
        extra = dict(definitions=DESCRIPTION,links=[
            f"/calculate/{source}/{scope}/{op}" for scope,op in Payments.EXTRA])
    return [standard,extra]


class Browser(study.Browser):
    design = staticmethod(protocol)
    expected = staticmethod(expected)
    progress = staticmethod(progress)

    def __init__(self,*args):
        super().__init__(*args)
        self.manual_system = shown.system(question(self.job).answer_format)

    def run(self,name,arguments,until):
        address = arguments.get("url")
        if name=="read" and set(arguments)=={"url"} and isinstance(address,str):
            route = self.links.get(address)
            if route and route[0]=="payment":
                api.check_adapter(self.adapter)
                _,source,scope,op = route
                require(Payments.enabled(self.job) and (scope,op) in Payments.choices(source))
                rows = api.verified(self.adapter,source,until)
                c = calculate(api.kind(source),rows,op)
                require(base.same(c,Payments.oracle(source.split("-")[0],(scope,op))))
                event = dict(kind="calculation",source=source,receipt=c,absolute=address.startswith(self.adapter.base+"/"))
                return study.page(self,api.Page(event=event,links={}),self.render(self.job,source,c))
        result = super().run(name,arguments,until)
        if not isinstance(result,api.Page) or result.event["kind"]!="dataset" or not Payments.enabled(self.job):
            return result
        extra = links(result.event["source"])
        if not extra:
            return result
        data = json.loads(result.data)
        data["Additional PortalScope calculations"] = dict(definitions=DESCRIPTION,links=list(extra))
        return study.page(self,result,json.dumps(data,separators=(",",":")),links=result.links | extra)

    def ran(self,turn,number,call,result,since):
        if result.event["kind"]=="dataset":
            data=json.loads(result.data)
            delivered=[data.get("PortalScope calculations"),data.get("Additional PortalScope calculations")]
            require(delivered==menu(self.job,result.event["source"]))
            self.presented.append(dict(event=len(self.events),digest=base.digest(delivered)))
        return super().ran(turn,number,call,result,since)

    def correction(self):
        return None

    def reply(self,turn,reply):
        if self.job["question"]!="halves":
            return super().reply(turn,reply)
        if reply.calls or reply.stop!="end":
            return
        diagnostic,outcome,candidate = quality.submission(reply.text,expected(self.job))
        answer = json.loads(candidate) if candidate else None
        self.first = self.last = self.snapshot(self.model.counters,outcome,
                                               declined=diagnostic["shape"]=="declined",answer=answer)


def validate(r,j):
    require(j["variant"] in ARMS and j["question"] in QUESTIONS)
    def check(row,gap):
        require(base.same(row["job"],j) and row["protocol"]==base.digest([protocol(),j,row["id"]]))
        model = base.LocalModel(None,base.MODELS[j["model"]],retries=0)
        q = question(j)
        text,_ = shown.question(q.asked(),base.Redactor())
        req = model._request(shown.system(q.answer_format),[dict(role="user",text=text)],
                             api.Browser.definitions(),native.LIMITS["reply_tokens"])
        require(row["first_request"]==base.digest(req))
        base.check_trial(row,gap,expected(j))
        require(base.same(row["progress"],progress(j,row["events"],published=pub.NAMES,gap=gap)))
    return study.validate(r,j,check=check,menu=menu,question=question)


def run(j):
    return study.run(j,Browser,question,validate)


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--run-local-models",action="store_true")
    args=parser.parse_args()
    os.umask(0o077)
    native.preview()
    for site in native.ORIGINS:
        for source in pub.NAMES:
            if not links(source):
                continue
            rows = api.verified(native.connect(site),source,None)
            for pair in Payments.EXTRA:
                require(base.same(calculate(api.kind(source),rows,pair[1]),Payments.oracle(source.split("-")[0],pair)))
    print("128 payment conversations · verified new operations on both portals",flush=True)
    if args.run_local_models:
        study.execute(schedule(),run,validate)


if __name__=="__main__":
    main()

"""Fixed link capabilities for the two local, synthetic payment inventories."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from importlib.resources import files
import json
import time

from ..aggregates import ORIGINS, read, require, unique
from ..discovery.grant_portals import connect
from ..discovery.run_discovery import LocalModel, MODELS as REGISTERED
from ..tasks import quality, questions, shown, solver
from ..tasks.budget import Budget
from ..tasks.model import ProviderError
from . import inspections, payment_diagnostics as diagnostics, procurement as calc

MODELS = {k: REGISTERED[k] for k in ("gemma", "oss")}
KEYS = {k:dict(H1=a,H2=b) for k,a,b in (("birch",3,4),("willow",2,2),("alder",6,2),("linden",1,5))}
FRESH = ("ash","elm","oak","spruce")
KEYS.update(ash=dict(H1=5,H2=2),elm=dict(H1=2,H2=6),oak=dict(H1=3,H2=3),spruce=dict(H1=4,H2=5))
QUESTION = ("For {} procurement, how many USD payment transactions occurred in each half of 2025, "
            "including payments before cancellation? Return counts with keys H1 (January through June) "
            "and H2 (July through December).")
DESCRIPTION = ("USD payments in 2025 including payments before cancellation, once per transaction ID. "
               "Count distinct contracts or count transactions by payment date in H1 (Jan–Jun) and H2 (Jul–Dec).")
NOTE = ("When you have the counts, begin your final answer with { and end it with }. "
        "Return only the JSON object with H1 and H2 integer counts, without Markdown or code fences. "
        "If you cannot find the answer, return NO ANSWER.")
RECOVER = ("The tool name was invalid. Make a fresh call using an exact tool name from the "
           "provided definitions and only links already available.")
CONTINUE = ("You may continue using the information and tools already available. "
            "If you have finished, give your final answer.")
RETRY = ("Use only the evidence already provided. Return just one JSON object with exactly the keys "
         "H1 and H2 and nonnegative integer counts. No prose, code fences or additional tools. "
         "If the evidence is insufficient return NO ANSWER.")
HALVES = "count_by_half_year"
DISTINCT = "count_distinct_contracts"
TOKENS = 100000
LIMITS = solver.Limits()
SECONDS = 360
# Catalogue-only display text. The verified dataset page remains identical in every arm.
CONCISE = {
    "raw": "Awards, amendments, cancellations and payments. Transaction IDs may repeat.",
    "payments": "One row per payment transaction, across all currencies.",
    "contracts": "One row per contract awarded through year end.",
    "annual": "One row per signed amendment during the year.",
}


@lru_cache
def all_tables():
    return json.loads(files(__package__).joinpath("payment_fixtures.json").read_text(encoding="utf-8"),
                      object_pairs_hook=unique)


@lru_cache
def tables(fresh=False):
    # Exchange only the raw/payment pairs. Preserve the other twelve links.
    return {name:t for name,t in all_tables().items()
            if not suitable(name) or (name.partition("-")[0] in FRESH)==fresh}


PROFILES = {"published":"Published baseline", "specific":"Specific titles", "coverage":"Coverage descriptions",
            "reference":"Calculation documentation", "bundle":"All three changes",
            "optimized":"Specific titles and concise summaries",
            "named":"Name the ledger in repeated descriptions"}


PLACEMENTS = {"silent":"Note hidden", "listing":"Catalogue only", "detail":"Dataset description only",
              "beside":"Beside the operation", "twice":"Catalogue and dataset", "length":"Length control"}
EXPERIMENTS = PROFILES | PLACEMENTS | inspections.PROFILES
REFERENCE = (" PortalScope calculation count_by_half_year groups USD payments in 2025 by payment date,"
             " once per transaction ID, including payments before cancellation.")
NEUTRAL = (" This synthetic dataset is maintained for local testing. These examples are fictional. "
           "Figures do not represent real businesses or government activities.")


def location(action,payload):
    """Observe the actual rendered field. Never save field text."""
    if action=="catalogue":
        descriptions = [d["description"] for d in payload["summaries_in_dataset_order"]]
        if sum(d.endswith(REFERENCE) for d in descriptions)==8:
            return "catalogue"
        if sum(d.endswith(NEUTRAL) for d in descriptions)==8:
            return "neutral"
    if action in ("menu","other-menu"):
        if payload["description"].endswith(REFERENCE):
            return "dataset"
        if payload["Additional PortalScope calculations"]["definitions"].endswith(REFERENCE):
            return "operation"
    return "none"


def display_fields(name, mode, actual, *, catalogue):
    """Project one verified publication. Never mutate the shared admission snapshot."""
    if mode not in PLACEMENTS or name.partition("-")[0] not in FRESH:
        return actual
    require(actual==profile_fields(name,"reference") and actual["description"].endswith(REFERENCE))
    if mode=="twice" or mode==("listing" if catalogue else "detail"):
        return actual
    note = NEUTRAL if catalogue and mode=="length" else ""
    return dict(actual,description=actual["description"][:-len(REFERENCE)]+note)


def profile_fields(name, mode):
    """The closed set of permitted public metadata. Only the eight synthetic records vary."""
    t = all_tables()[name]
    title, description = t["title"], t["description"]
    ledger, _, view = name.partition("-")
    if mode in PLACEMENTS:
        mode = "reference"
    if mode in PROFILES and ledger in FRESH:
        if mode in ("specific","bundle","optimized"):
            title = ledger.title()+" procurement "+("payments by transaction" if view else "ledger including payments")
        if mode=="named" and not view:
            description = description.replace("Invented procurement",f"Invented {ledger.title()} procurement",1)
        if mode=="optimized":
            source = "Synthetic "+ledger.title()+" snapshot." if view else "Synthetic data."
            description = CONCISE["payments" if view else "raw"]+" "+source+" Whole currency units."
        if mode in ("coverage","bundle"):
            description = ("One row per payment transaction, including payments before cancellation."
                           if view else "Awards, amendments, cancellations and payments. Transaction IDs may repeat.")
            description += " Payment dates span 2024 to 2026 in USD and CAD. Synthetic data."
        if mode in ("reference","bundle"):
            description += REFERENCE
    return dict(title=title,description=description)


def handle(site, table):
    return ("dataset-" if site=="dkan" else "") + table["slug"]


def catalogue(a, mode, fresh=False, published=None):
    if mode in inspections.PROFILES:
        inspections.check_inventory(a)
        return inspections.catalogue(mode,published)
    inventory = a.enumerate()
    require(inventory.ok and not inventory.value.skipped and not inventory.value.truncated)
    paths = {handle(a.platform,t):k for k,t in tables(fresh).items()}
    require(len(paths)==20 and paths.keys() <= set(inventory.value.handles))
    return catalogue_page(paths,mode,fresh,published)


def catalogue_page(paths,mode,fresh,published=None):
    links = {"/dataset/"+h:("dataset",paths[h]) for h in sorted(paths)}
    data = dict(datasets=list(links))
    if mode != "links":
        fields = ("title",) if mode=="titles" else ("title","description")
        summaries = []
        for _,name in links.values():
            actual = published[name] if published is not None else profile_fields(name,mode)
            item = display_fields(name,mode,actual,catalogue=True)
            summaries.append({k:item[k] for k in fields})
        data["summaries_in_dataset_order"] = summaries
        if mode=="concise":
            for item,(_,name) in zip(data["summaries_in_dataset_order"],links.values(),strict=True):
                item["description"] = CONCISE[kind(name)]
    return data,links


def metadata(a, name, until, mode=None):
    t = all_tables()[name]
    site = a.platform
    h = handle(site,t)
    pin = t["pins"][site]
    ds,rid = pin["dataset"],pin["resource"]
    def get(url):
        return read(a,url,"procurement-source",task=True,until=until)
    family = name.partition("-")[0]
    snapshot = family in ("alder","linden",*FRESH)
    publication = None
    if site=="dkan":
        doc = get(a.url("/api/1/metastore/schemas/dataset/items/"+h,{"show-reference-ids":""}))
        resource, = doc["distribution"]
        require(doc["identifier"]==ds==h and doc["accessLevel"]=="public" and resource["identifier"]==rid)
        description = doc["description"]
        if pin["publication"] or snapshot:
            folder = "portalscope-procurement-transfer-v1" if pin["publication"] else "portalscope-grouped-payments-v1"
            if family in FRESH:
                folder = "portalscope-continuation-v1"
            data = resource["data"]
            require(data["format"]=="CSV" and data["downloadURL"]==
                    a.base+"/sites/default/files/"+folder+"/"+t["slug"]+".csv")
        if pin["publication"]:
            url = a.url("/api/1/metastore/schemas/data-dictionary/items/"+t["slug"])
            require(data["describedBy"]==url)
            publication = get(url)
    else:
        doc = get(a.url("/api/3/action/package_show",{"id":h}))
        require(doc["success"] is True)
        doc = doc["result"]
        require(doc["id"]==ds and doc["name"]==h and doc["private"] is False and doc["state"]=="active")
        resource, = doc["resources"]
        require(resource["id"]==rid and resource["datastore_active"] is True and resource["package_id"]==ds)
        description = doc["notes"]
        if pin["publication"] or snapshot:
            require(resource["state"]=="active" and resource["format"]=="CSV" and
                    resource["url"]==a.base+"/datastore/dump/"+rid)
        if pin["publication"]:
            publication = resource["description"]
    if pin["publication"]:
        require(sha256(json.dumps(publication,sort_keys=True,allow_nan=False).encode()).hexdigest()==pin["publication"])
    actual = dict(title=doc["title"],description=description)
    require(actual==profile_fields(name,mode))
    return actual


def rows(a, name, until):
    t = all_tables()[name]
    rid = t["pins"][a.platform]["resource"]
    doc = read(a,calc.source_url(a,rid),"task-fetch",task=True,until=until)
    records = calc.verify_rows(a.platform,rid,doc,t["digest"])
    require(set(records[0])==set(t["columns"]))
    return sorted(records,key=lambda r:r[t["columns"][0]])


def kind(name):
    return name.partition("-")[2] or "raw"


def suitable(name):
    return name.partition("-")[0] in KEYS and kind(name) in ("raw","payments")


def menu(name):
    ledger = name.partition("-")[0]
    if ledger not in KEYS:
        return {}
    k = kind(name)
    short = ledger in ("alder","linden",*FRESH)
    scopes = ("payments_2025",) if short else calc.SCOPES[k]
    def block(definitions,pairs):
        return dict(definitions=definitions,links=[f"/calculate/{name}/{s}/{op}" for s,op in pairs])
    groups = {"PortalScope calculations": block(calc.glossary("payments" if short else k),
              [(s,op) for s in scopes for op in ("count","sum") if calc.allowed(k,s,op)])}
    if suitable(name):
        groups["Additional PortalScope calculations"] = block(DESCRIPTION,
            [("payments_2025",op) for op in (DISTINCT,HALVES)])
    return groups


def calculate(name, records, scope, operation):
    k = kind(name)
    if operation not in (DISTINCT,HALVES):
        return calc.calculate(k,records,scope,operation)["result"]
    require(suitable(name) and scope=="payments_2025")
    txs = {}
    for r in records:
        day = r["event_date" if k=="raw" else "payment_date"]
        if r.get("event_type","payment")=="payment" and r["currency"]=="USD" and day.startswith("2025-"):
            value = (r["contract_id"], "H1" if day<"2025-07-01" else "H2")
            require(txs.setdefault(r["transaction_id"],value)==value)
    if operation==DISTINCT:
        return len({x for x,_ in txs.values()})
    counts = {h:sum(v==h for _,v in txs.values()) for h in ("H1","H2")}
    require(counts==KEYS[name.partition("-")[0]])
    return counts


def adapter(site, until, dial, ca_file, model=False):
    a = connect(site,model=model,until=until,dial=dial,ca_file=ca_file,timeout=120)
    require(a.platform==site and a.base==ORIGINS[site] and a.fetcher.allow_private
            and a.fetcher.limits.max_redirects==0 and not a.fetcher.portal_api_disallowed
            and any(e["purpose"]=="home" and e["status"]==200 for e in a.fetcher.log.entries))
    return a


def admit(site, dial, ca_file, fresh=False, mode=None):
    until = time.monotonic()+SECONDS
    a = adapter(site,until,dial,ca_file)
    if mode in inspections.PROFILES:
        inspections.check_inventory(a)
        verified = {n:inspections.metadata(a,n,until,mode) for n in inspections.handles().values()}
        for year in inspections.KEYS:
            data = inspections.rows(adapter(site,until,dial,ca_file),year,until)
            inspections.calculate(year,data,HALVES)
        return verified
    catalogue(a,"links",fresh)
    # Split the requests across bounded sessions, without model channels.
    published = {}
    for i,name in enumerate(tables(fresh)):
        if i%10==0:
            a = adapter(site,until,dial,ca_file)
        published[name] = metadata(a,name,until,mode) if mode else metadata(a,name,until)
    a = adapter(site,until,dial,ca_file)
    for name in tables(fresh):
        records = rows(a,name,until)
        if suitable(name):
            calculate(name,records,"payments_2025",HALVES)
    return published


@dataclass(frozen=True)
class Page(solver.Result):
    links: dict = None
    route: tuple = ()
    step: dict = None
    placement: str = ""


class Model(LocalModel):
    retry = False
    identity_error = reminder_pending = False
    fault = None

    def _read(self,body,document,attempts):
        # The last completed validation step determines the coarsest safe label.
        self.safe_name_error = False
        self.fault = "envelope"
        reply = super()._read(body,document,attempts)
        self.fault = None
        return reply

    def _invalid_call(self,body,text,calls,stop,attempts):
        # Only an isolated name error qualifies. Apply the provider checks
        # normally skipped on this early exit, including decoded key echoes.
        if (not self.retry and self.fault=="call-name" and stop in ("tool","end")
                and len(calls)==1 and isinstance(calls[0].name,str)
                and isinstance(calls[0].arguments,dict) and self.single_function):
            self._validate_strings(body,text,calls,attempts)
            self.safe_name_error = True
        return super()._invalid_call(body,text,calls,stop,attempts)

    def _finish_error(self,reply,attempts):
        # This hook runs only after identity, shape and provider safety checks.
        self.fault = ("structure" if self.invalid_container else
                      "unsupported-stop" if reply.stop=="other" else
                      "missing-calls-text" if reply.text.strip() else "missing-calls")
        return super()._finish_error(reply,attempts)

    def _reply(self, document):
        if isinstance(document,dict) and document.get("model")!=self.name:
            self.identity_error = True  # LocalModel rejects this reply and accounts for the request.
        self.fault = "structure"
        result = super()._reply(document)
        # The provider normalizes falsy containers to an empty sequence. Only
        # use this distinction if the validated finish is already rejected.
        raw = document["choices"][0]["message"].get("tool_calls")
        self.invalid_container = raw is not None and type(raw) is not list
        choice = document["choices"][0]
        self.single_function = (len(document["choices"])==1 and type(choice.get("index",0)) is int
                                and choice.get("index",0)==0 and choice["message"].get("role","assistant")=="assistant"
                                and type(raw) is list and len(raw)==1 and raw[0].get("type","function")=="function")
        self.fault = diagnostics.validation(*result)
        return result

    charges = None

    def complete(self,system,messages,tools,max_tokens,gate=None,until=None):
        self.counters = gate.trial
        if self.reminder_pending:
            self.reminder_pending = False
            self.reservation = gate.estimate
        if self.retry:
            tools = []
            gate.estimate = solver._size(messages,tools,system)//3 + max_tokens
        t = gate.trial
        requests,measured,estimated = t.requests,t.tokens_in+t.tokens_out,t.tokens_estimated
        try:
            reply = super().complete(system,messages,tools,max_tokens,gate=gate,until=until)
        finally:
            if self.charges is not None:
                # The local channel has zero transport retries. Preserve the gate
                # reservation even when the request was blocked before writing.
                self.charges.append(dict(reserved=gate.estimate,sent=t.requests>requests,
                                         measured=t.tokens_in+t.tokens_out-measured,
                                         estimated=t.tokens_estimated-estimated))
        if self.retry and reply.calls:
            self.fault = "retry-call"
            raise ProviderError("malformed",reply.attempts)
        return reply


def grade(text, key):
    result = quality.grouped_check(text,key,shown.KEYED)
    shape = result["shape"]
    if len(text)<=quality.TEXT and not text.strip(" \t\r\n"):
        shape = "empty"
    valid = shape=="object"
    return dict(shape=shape,facts=result["facts"],compliant=valid,correct=valid and result["facts"] is True,
                incomplete=False,reason=None)


class Reader(solver.Tools):
    manual_system = shown.JSON_SYSTEM

    def __init__(self,a,j,model,until,published=None):
        self.published = published
        self.inspection = j["ledger"] in inspections.KEYS
        self.scope = inspections.SCOPE if self.inspection else "payments_2025"
        self.visits = {}
        self.a,self.j,self.model,self.until = a,j,model,until
        self.links = {a.base:("catalogue",),a.base+"/":("catalogue",)}
        self.catalogue = self.found = self.delivered = self.evidence = False
        self.grouped = self.noted = self.exposed = False
        self.answers = []
        self.stop = self.recovery = None
        self.requested = False
        self.steps = []
        self.refusals = []
        self.call_kinds = []
        self.turn = 0
        self.offered = self.selected = False

    @staticmethod
    def definitions():
        return [dict(name="read", description="Read the portal URL or follow an exact link from an earlier "
                     "result. Returns a compact read-only catalogue view. Use only returned links.",
                     schema=dict(type="object", properties={"url":{"type":"string"}},required=["url"],additionalProperties=False))]

    def run(self,name,arguments,until):
        # End this trial with its existing usage counters if verification fails mid-read.
        try:
            return self._read(name,arguments,until)
        except Exception:
            return solver.Result(stop=("limit","portal"))

    def target(self,source):
        if self.inspection:
            return source==self.j["ledger"]
        return suitable(source) and source.partition("-")[0]==self.j["ledger"]

    def dataset(self,source,until):
        mode = self.j["condition"].split("-")[0]
        if self.inspection:
            return inspections.metadata(self.a,source,until,mode),inspections.menu(source)
        doc = metadata(self.a,source,until,mode) if mode in EXPERIMENTS else metadata(self.a,source,until)
        groups = menu(source)
        if mode=="beside" and source.partition("-")[0] in FRESH:
            groups["Additional PortalScope calculations"]["definitions"] += REFERENCE
        return display_fields(source,mode,doc,catalogue=False),groups

    def _read(self,name,arguments,until):
        url = arguments.get("url")
        if name!="read" or set(arguments)!={"url"} or not isinstance(url,str) or url not in self.links:
            return solver.Result(refusal="Use the portal URL or copy an exact link from a previous result.")
        route = self.links[url]
        action,*args = route
        links,note = {},""
        step = dict(turn=self.turn,action=action,sent=False)
        self.steps.append(step)
        if action=="catalogue":
            payload,links = catalogue(self.a,self.j["condition"].split("-")[0],self.j["ledger"] in FRESH,self.published)
        else:
            source,*pair = args
            hit = self.target(source)
            step["action"] = action if hit else "other-"+action
            if action=="dataset":
                payload,groups = self.dataset(source,until)
                if not self.inspection or source in inspections.KEYS:
                    payload["rows"] = "/rows/"+source
                    links[payload["rows"]] = ("rows",source)
                payload.update(groups)
                for group in groups.values():
                    for path in group["links"]:
                        scope,op = path.split("/")[-2:]
                        require(path==f"/calculate/{source}/{scope}/{op}")
                        links[path] = ("calculation",source,scope,op)
                if f"/calculate/{source}/{self.scope}/{HALVES}" in links:
                    step["action"] = "menu" if hit else "other-menu"
            else:
                self.requested = True
                if action=="calculation":
                    scope,op = pair
                    # The exact link was activated by shown() in an earlier turn.
                    # Preserve the choice even if portal verification now fails.
                    if op==HALVES:
                        require(scope==self.scope)
                        step["action"] = "halves" if hit else "other-halves"
                    else:
                        step["action"] = "distinct" if op==DISTINCT else op
                if self.inspection:
                    if source not in self.visits:
                        self.visits[source] = inspections.rows(self.a,source,until)
                    data = self.visits[source]
                else:
                    data = rows(self.a,source,until)
                if action=="rows":
                    cols = ["inspected_date","result"] if self.inspection else all_tables()[source]["columns"]
                    payload = dict(columns=cols,records=[[r[k] for k in cols] for r in data])
                else:
                    payload = dict(computed_by="PortalScope",scope=scope,operation=op,
                                   result=inspections.calculate(source,data,op) if self.inspection else calculate(source,data,scope,op))
                    if op==HALVES and self.j["condition"].endswith("-late") and not self.noted:
                        self.noted = True
                        note = NOTE
        text = json.dumps(payload,separators=(",",":"))
        require(shown.preview(text,self.a.fetcher.redactor)==(text,len(text)))
        mode = self.j["condition"].split("-")[0]
        placement = location(step["action"],payload) if mode in PLACEMENTS else ""
        return Page(data=text,note=note,links=links,route=route,step=step,placement=placement)

    def mark(self):
        pass

    def not_run(self,turn,number,reason,*args):
        if reason=="refused":
            self.steps.append(dict(turn=turn,action="refused",sent=False))
            self.refusals.append(self.call_kinds[number-1])

    def ran(self,turn,number,call,result,since):
        return result

    def shown(self,pending):
        for page in pending:
            page.step["sent"] = True
            if page.placement:
                page.step["placement"] = page.placement
            self.offered |= page.step["action"]=="menu"
            self.links.update(page.links)
            self.links.update({self.a.base+path:v for path,v in page.links.items()})
            action,*args = page.route
            if action=="catalogue":
                self.catalogue = True
                continue
            name = args[0]
            hit = self.target(name)
            self.found |= action=="dataset" and hit
            grouped = action=="calculation" and args[-1]==HALVES
            self.grouped |= grouped
            self.delivered |= grouped and hit
            self.evidence |= hit and (action=="rows" or grouped)
            self.exposed |= bool(page.note)

    def reply(self,turn,reply):
        self.turn = turn
        # A sibling call can fail before the solver dispatches this choice.
        # Only capabilities activated in an earlier request are visible here.
        # The solver numbers issued calls across the trial. Only not_run records refusals.
        self.call_kinds.extend(diagnostics.refusal(call) for call in reply.calls)
        for call in reply.calls:
            args = call.arguments
            if call.name!="read" or not isinstance(args,dict) or args.keys()!={"url"} or type(args["url"]) is not str:
                continue
            route = self.links.get(args["url"])
            if route and route[0]=="calculation" and route[2:]==(self.scope,HALVES):
                self.selected |= self.target(route[1])
        if not reply.calls and reply.stop=="end":
            keys = inspections.KEYS if self.inspection else KEYS
            self.answers.append(grade(reply.text,keys[self.j["ledger"]]))
            if self.catalogue and not self.requested and self.stop is None:
                self.stop = dict(turn=turn,grade=self.answers[-1],attempted=False,sent=False,
                                 tokens=self.model.counters.tokens_in+self.model.counters.tokens_out)

    def recover(self,t):
        if self.recovery is None and self.model.safe_name_error:
            self.recovery = dict(turn=t.requests,fault=self.model.fault,tokens=t.tokens_in+t.tokens_out,
                                 estimated=t.tokens_estimated,sent=False)
            self.model.reminder_pending = True
            return RECOVER

    def correction(self):
        t = self.model.counters
        if self.stop and self.turn==self.stop["turn"] and self.j["condition"].endswith(("-continue-late","-combined-late")):
            self.stop["attempted"] = True
            return CONTINUE
        if (not self.model.retry and self.grouped and self.answers
                and self.answers[-1]["shape"] not in ("object","masked","declined","missing")
                and t.tokens_in+t.tokens_out+t.tokens_estimated+LIMITS.max_tokens<=TOKENS and time.monotonic()<self.until):
            self.before_retry = self.answers[-1]
            self.model.retry = True
            self.prior = (t.requests,t.tokens_in+t.tokens_out,t.tokens_estimated)
            return RETRY


def question(ledger,origin):
    template = inspections.QUESTION if ledger in inspections.KEYS else QUESTION
    return questions.Question("payment-discovery","business","number",template.format(ledger.title()),
                              (("portal URL",origin+"/"),),answer_format=shown.KEYED)


def trial(j,dial,ca_file,published=None):
    require(j["model"] in MODELS)
    until = time.monotonic()+SECONDS
    a = adapter(j["site"],until,dial,ca_file,True)
    model = Model(a.fetcher.model_channel(),MODELS[j["model"]],retries=0)
    reader = Reader(a,j,model,until,published)
    q = question(j["ledger"],a.base)
    active = j["condition"].endswith(("-recover-late","-combined-late"))
    if j["condition"].endswith(("-continue-late","-combined-late")):
        model.charges = []
    t = solver.solve(model,q,questions.Key("manual",""),"discovery",reader,Budget(TOKENS,until),
                     LIMITS,a.fetcher.redactor,trace=reader,recover=reader.recover if active else None)
    if t.outcome=="ungraded":
        final = reader.answers[-1]
    else:
        final = dict(facts=None,shape=None,compliant=None,correct=False,incomplete=True,
                     reason="model-identity" if model.identity_error else t.reason)
    tokens = t.tokens_in+t.tokens_out
    if reader.stop:
        reader.stop["sent"] = t.requests>reader.stop["turn"]
    if reader.recovery:
        reader.recovery["sent"] = t.requests>reader.recovery["turn"]
        reader.recovery["reservation"] = model.reservation
        reader.recovery["retryEstimated"] = t.tokens_estimated-reader.prior[2] if model.retry else 0
    extra = dict(recovery=reader.recovery) if active else {}
    if model.charges is not None:
        extra["charges"] = model.charges
    return dict(**j,**extra,fault=model.fault if final["reason"]=="malformed" else None,refusals=reader.refusals,
                stop=reader.stop,catalogue=reader.catalogue,found=reader.found,delivered=reader.delivered,
                offered=reader.offered,selected=reader.selected,steps=reader.steps,
                evidence=reader.evidence,grouped=reader.grouped,exposed=reader.exposed,
                first=reader.before_retry if model.retry else final,final=final,eligible=model.retry,
                sent=model.retry and t.requests>reader.prior[0],tokens=tokens,estimated=t.tokens_estimated,
                retry_tokens=tokens-reader.prior[1] if model.retry else 0,requests=t.requests,calls=t.tool_calls)

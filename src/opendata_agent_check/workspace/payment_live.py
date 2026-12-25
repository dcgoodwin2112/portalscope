"""Configurable local half-year payment trials, shared by Discovery and the CLI."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import product
from collections import Counter
import time

from .. import netpolicy
from ..aggregates import require
from . import inspections, payment_recovery, payment_sequence, payment_readiness as readiness
from . import discovery, payments, payment_path, payment_reader as reader, payment_diagnostics as diagnostics
from .engine import IDENTIFIER, Problem, Stopped

CATALOGUES = {"links":"Links", "titles":"Titles", "concise":"Concise", "summaries":"Full summaries"}
ALL_CATALOGUES = CATALOGUES | reader.EXPERIMENTS
TIMINGS = {"original":"Original", "late":"After calculation", "continue":"Neutral continuation + late note",
           "recover":"Tool-name recovery + late note","combined":"Continuation + tool-name recovery + late note"}
LEGACY = "payment-discovery/1"
PATH_VERSION = "payment-discovery/2"
STOP_VERSION = "payment-discovery/3"
COARSE_VERSION = "payment-discovery/4"
DETAIL_VERSION = "payment-discovery/4.1"
RECOVERY_VERSION = "payment-discovery/5"
SEQUENCE_VERSION = "payment-discovery/6"
PUBLISHER_VERSION = "payment-discovery/7"
PLACEMENT_VERSION = "payment-discovery/8"
VERSION = "payment-discovery/9"
LOCATED = (PLACEMENT_VERSION,VERSION)
ASSIGNED = (PUBLISHER_VERSION,*LOCATED)
SEQUENCED = (SEQUENCE_VERSION,*ASSIGNED)
WITH_DIAGNOSTICS = (COARSE_VERSION,DETAIL_VERSION,RECOVERY_VERSION,*SEQUENCED)
WITH_STOP = (STOP_VERSION,*WITH_DIAGNOSTICS)
SUFFIX = {"original":"", "late":"-late", "continue":"-continue-late", "recover":"-recover-late",
          "combined":"-combined-late"}
ERRORS = discovery.ERRORS | {
    "interrupted":"Workspace closed during this run. Unresolved assignments are unknown.",
    "worker":"Could not start every trial worker. Unresolved assignments are unknown.",
}
FATAL = ("auth","network","overloaded","rate-limit","bad-request","model-identity")
TRACKING = {"steps","offered","selected"}
DEFAULTS = dict(models=[],sites=[],ledgers=list(payments.LEDGERS),catalogues=list(CATALOGUES),
                timings=["original","late"],rounds=1,workers=1,baseline="")
EXTRA = {"requests","calls","grouped","exposed"}


def capabilities(w):
    cfg = discovery.capabilities(w)
    return dict(models={m:payments.MODELS[m] for m in payments.MODELS if reader.MODELS[m] in cfg["models"]},
                sites=cfg["sites"],ledgers=list(payments.LEDGERS),freshLedgers=list(reader.FRESH),catalogues=CATALOGUES,profiles=reader.EXPERIMENTS,timings=TIMINGS,
                inspectionYears=list(inspections.KEYS),inspectionProfiles=inspections.PROFILES,
                inspectionQuestion=inspections.QUESTION.format("[year]"),placements=reader.PLACEMENTS,
                question=reader.QUESTION.format("[ledger]"),version=VERSION)


def settings(models,sites,ledgers,catalogues,timings,rounds,workers,baseline="",*,options=None):
    if (type(rounds) is not int or not 1<=rounds<=4 or type(workers) is not int or not 1<=workers<=4
            or type(baseline) is not str):
        raise Problem("Choose one to four rounds and one to four workers.")
    if baseline and not IDENTIFIER.fullmatch(baseline):
        raise Problem("Choose a saved baseline ID.")
    allowed = options if options is not None else dict(models=payments.MODELS,sites=payments.SITES)
    for values,choices in ((models,allowed["models"]),(sites,allowed["sites"]),(ledgers,reader.KEYS | inspections.KEYS),
                           (catalogues,ALL_CATALOGUES),(timings,TIMINGS)):
        if (type(values) is not list or not values or len(values)>len(choices)
                or any(type(v) is not str or v not in choices for v in values) or len(values)!=len(set(values))):
            raise Problem("Choose registered local models, procurement sites, ledgers, catalogue formats and guidance.")
    if len({k in reader.FRESH for k in ledgers})!=1:
        raise Problem("Use one ledger inventory per study.")
    if set(ledgers).intersection(inspections.KEYS) or set(catalogues).intersection(inspections.PROFILES):
        if (not set(ledgers)<=inspections.KEYS.keys() or len(catalogues)!=1
                or catalogues[0] not in inspections.PROFILES or timings!=["combined"]):
            raise Problem("Select inspection years, one inspection title profile and only the combined policy.")
    elif set(catalogues).intersection(reader.EXPERIMENTS):
        if len(catalogues)!=1 or ledgers[0] not in reader.FRESH or timings!=["combined"]:
            raise Problem("Select one published profile, unfamiliar ledgers and only the combined policy.")
    if "combined" in timings and set(timings)-{"continue","combined"}:
        raise Problem("Pair the combined policy only with neutral continuation.")
    if "recover" in timings and set(timings)-{"late","recover"}:
        raise Problem("Pair tool-name recovery only with the after-calculation control.")
    if "continue" in timings and "original" in timings:
        raise Problem("Pair neutral continuation with the after-calculation control.")
    return dict(models=models,sites=sites,ledgers=ledgers,catalogues=catalogues,timings=timings,
                rounds=rounds,workers=workers,baseline=baseline,url="",version=VERSION)


def labels(s):
    text = {"original":"", "late":" + late note", "continue":" + continuation + late note",
            "recover":" + tool-name recovery + late note","combined":" + continuation + recovery + late note"}
    return {c+SUFFIX[t]:ALL_CATALOGUES[c]+text[t]
            for t,c in product(s["timings"],s["catalogues"])}


def batches(s):
    arms = list(labels(s))
    paired_arms = set(s["timings"]) in ({"late","continue"},{"late","recover"},{"continue","combined"})
    if paired_arms:
        arms = [c+SUFFIX[t] for c,t in product(s["catalogues"],s["timings"])]
    cells = list(product(s["ledgers"],s["sites"]))
    for rnd in range(s["rounds"]):
        for model in s["models"][::(-1 if rnd%2 else 1)]:
            def arm(slot,i):
                offset = i+rnd+(model=="oss")
                if paired_arms:
                    # Adjacent control/treatment slots. Reverse order across rounds and rotate catalogues.
                    pair,side = divmod(slot,2)
                    return arms[(2*(pair+i+rnd)+(side+offset)%2)%len(arms)]
                return arms[(slot+offset)%len(arms)]
            for slot in range(len(arms)):
                for start in range(0,len(cells),s["workers"]):
                    yield [dict(round=rnd+1,model=model,site=site,ledger=ledger,
                                condition=arm(slot,i))
                           for i,(ledger,site) in enumerate(cells[start:start+s["workers"]],start)]


def identity(r):
    return tuple(r[k] for k in ("model","site","ledger","round","condition"))


def planned(s):
    return {identity(j) for batch in batches(s) for j in batch}


UNWRITTEN = {"tokens","time","model-requests","timeout","network","bad-request","auth","rate-limit"}


def validate_stop(row,core):
    """A qualifying end-of-turn answer can interrupt the tool path exactly once."""
    stop = row["stop"]
    if stop is None:
        return
    require(type(stop) is dict and stop.keys()=={"turn","grade","attempted","sent","tokens"})
    turn = stop["turn"]
    require(type(turn) is int and 2<=turn<=row["requests"])
    require(type(stop["tokens"]) is int and 0<=stop["tokens"]<=row["tokens"]-row["retry_tokens"])
    require(type(stop["grade"]) is dict and stop["grade"].get("incomplete") is False)
    require(checked(core | dict(first=stop["grade"],final=stop["grade"],eligible=False,sent=False,retry_tokens=0)))
    before = [s for s in row["steps"] if s["turn"]<turn]
    rec = row.get("recovery")
    previous = turn-2 if rec and rec["turn"]==turn-1 else turn-1
    require(before and before[-1]["turn"]==previous and any(s["action"]=="catalogue" for s in before))
    require(all(s["action"] in PREVIEW for s in before))
    require(all(s["turn"]!=turn for s in row["steps"]))
    active = row["condition"].endswith(("-continue-late","-combined-late"))
    require(stop["attempted"] is (active and turn<reader.LIMITS.turns and len(before)<reader.LIMITS.tool_calls))
    require(stop["sent"] is (turn<row["requests"]))
    if stop["sent"]:
        require(stop["tokens"]+reader.LIMITS.max_tokens<=reader.TOKENS)
    if not stop["attempted"]:
        require(not stop["sent"] and stop["grade"]==row["first"])
    if not stop["sent"]:
        require(stop["tokens"]==row["tokens"] and not row["selected"])
        if stop["attempted"]:
            # An unwritten request can fail locally, but cannot yield a model reply.
            require(row["first"]["incomplete"] and row["first"]["reason"] in UNWRITTEN)


def checked(core):
    return payments.checked(core,extra_errors=("model-identity","portal"),ledgers=tuple(reader.KEYS | inspections.KEYS),
                            conditions=tuple(c+suffix for c in ALL_CATALOGUES for suffix in SUFFIX.values()))


PREVIEW = payment_path.DATASETS | {"catalogue","refused"}


def validate(row,j,version=VERSION):
    require(identity(row)==identity(j) and set(row)>=EXTRA)
    combined = row["condition"].endswith("-combined-late")
    sequence = version in SEQUENCED and (combined or row["condition"].endswith("-continue-late"))
    active = combined or row["condition"].endswith("-recover-late")
    require(not combined or version in SEQUENCED)
    mode = row["condition"].split("-")[0]
    if mode in inspections.PROFILES or row["ledger"] in inspections.KEYS:
        require(version in LOCATED and combined and mode in inspections.PROFILES and row["ledger"] in inspections.KEYS)
    elif mode in reader.EXPERIMENTS:
        require(version in ASSIGNED and combined and row["ledger"] in reader.FRESH)
        require(version in LOCATED or mode not in reader.PLACEMENTS)
        require(version==VERSION or mode not in ("optimized","named"))
    if active:
        require(version in (RECOVERY_VERSION,*SEQUENCED) and "recovery" in row)
    fields = EXTRA
    if version in (PATH_VERSION,*WITH_STOP):
        require(set(row)>=TRACKING)
        fields = EXTRA | TRACKING
    else:
        require(version==LEGACY and not row["condition"].startswith("concise"))
    if version in WITH_DIAGNOSTICS:
        require({"fault","refusals"}<=row.keys())
        fields = fields | {"fault","refusals"}
    if version in WITH_STOP:
        fields = fields | {"stop"}
    else:
        require(row["ledger"] in payments.LEDGERS and not row["condition"].endswith("-continue-late"))
    if active:
        fields = fields | {"recovery"}
    if sequence:
        require("charges" in row)
        fields = fields | {"charges"}
    core = {k:v for k,v in row.items() if k not in fields}
    require(checked(core))
    require(type(row["calls"]) is int and 0<=row["calls"]<=reader.LIMITS.tool_calls
            and type(row["requests"]) is int and 0<=row["requests"]<=reader.LIMITS.turns)
    require(type(row["grouped"]) is bool and type(row["exposed"]) is bool)
    require(row["exposed"]==(row["grouped"] and j["condition"].endswith("-late")))
    require(not (row["eligible"] or row["delivered"]) or row["grouped"])
    if version in WITH_STOP:
        if active:
            payment_recovery.validate(row,UNWRITTEN)
        validate_stop(row,core)
        if sequence:
            payment_sequence.validate(row)
        if row["eligible"]:
            require(row["calls"]<reader.LIMITS.tool_calls and row["requests"]-row["sent"]<reader.LIMITS.turns)
            require(row["tokens"]-row["retry_tokens"]+reader.LIMITS.max_tokens<=reader.TOKENS)
            reason = row["final"]["reason"]
            require(reason not in ("portal","data","turns","tool-calls"))
            require(row["sent"] or reason in UNWRITTEN)
    gap = row.get("recovery") or row.get("stop")
    if not (gap and gap["sent"] or row.get("stop") and row["stop"]["sent"]):
        require(row["requests"]<=row["calls"]+1+row["sent"])
    require(not (row["grouped"] or row["evidence"]) or row["catalogue"] and row["calls"]>=3 and row["requests"]>=4)
    require(not row["catalogue"] or row["calls"]>=1 and row["requests"]>=2)
    require(not row["found"] or row["calls"]>=2 and row["requests"]>=3)
    require(not row["sent"] or row["requests"]>=5)
    require(row["first"]["incomplete"] or row["requests"]>0)
    if version!=LEGACY:
        payment_path.validate(row)
    if version in WITH_DIAGNOSTICS:
        diagnostics.validate(row)
        if version==COARSE_VERSION:
            require(row["fault"] not in diagnostics.DETAILED)
    if version in WITH_STOP and row["catalogue"] and not row["first"]["incomplete"]:
        require(row["stop"] is not None or any(s["action"] not in PREVIEW for s in row["steps"]))


def delivery_pairs(cases, catalogues):
    """Hold the case and catalogue fixed. Both requests must have carried the intended result."""
    pairs = []
    for group in cases:
        for name in catalogues:
            pair = [group.get(k) for k in (name, name+"-late")]
            if all(r and r["delivered"] and not r["first"]["incomplete"] and not r["final"]["incomplete"]
                   for r in pair):
                pairs.append(pair)
    def totals(i):
        group = [p[i] for p in pairs]
        return dict(first=sum(r["first"]["correct"] for r in group),
                    final=sum(r["final"]["correct"] for r in group),
                    retries=sum(r["sent"] for r in group))
    return dict(count=len(pairs),original=totals(0),late=totals(1))


def stage(row):
    stop = row["stop"]
    if any(s["turn"]<stop["turn"] and s["action"] in payment_path.DATASETS for s in row["steps"]):
        return "dataset"
    return "catalogue"


def continuation(cases,catalogues):
    """Keep incomplete starts. Pair only recorded assignments with the same catalogue."""
    pairs = []
    controls,treated = [],[]
    for group in cases:
        for name in catalogues:
            a,b = group.get(name+"-late"),group.get(name+"-continue-late")
            if a:
                controls.append(a)
            if b:
                treated.append(b)
            if a and b:
                pairs.append((a,b))
    def totals(rows):
        stops = [r for r in rows if r["stop"]]
        sent = [r for r in stops if r["stop"]["sent"]]
        return dict(starts=len(rows),stops=len(stops),attempted=sum(r["stop"]["attempted"] for r in stops),
                    sent=len(sent),selected=sum(r["selected"] for r in rows),offered=sum(r["offered"] for r in rows),
                    evidence=sum(r["evidence"] for r in rows),correct=sum(r["final"]["correct"] for r in rows),
                    incomplete=sum(r["final"]["incomplete"] for r in rows),tokens=sum(r["tokens"] for r in rows),
                    additionalTokens=sum(r["tokens"]-r["stop"]["tokens"] for r in sent),
                    blockedCorrect=sum(r["stop"]["attempted"] and not r["stop"]["sent"] and
                                       r["stop"]["grade"]["correct"] for r in stops),
                    initialCorrect=sum(r["stop"]["grade"]["correct"] for r in stops),
                    viaFormatRetry=sum(not r["stop"]["grade"]["correct"] and r["sent"] and
                                       r["final"]["correct"] for r in sent),
                    newlyCorrect=sum(not r["stop"]["grade"]["correct"] and r["final"]["correct"] for r in sent),
                    lostCorrect=sum(r["stop"]["grade"]["correct"] and not r["final"]["correct"] for r in sent),
                    after={k:sum(r[k] for r in sent) for k in ("selected","evidence","delivered")},
                    afterCorrect=sum(r["final"]["correct"] for r in sent),
                    stages={s:dict(stops=sum(stage(r)==s for r in stops),sent=sum(stage(r)==s for r in sent),
                                   evidence=sum(stage(r)==s and r["evidence"] for r in sent))
                            for s in ("catalogue","dataset")})
    def changes(key,subset):
        return dict(gained=sum(not a[key] and b[key] for a,b in subset),
                    lost=sum(a[key] and not b[key] for a,b in subset))
    offered = [(a,b) for a,b in pairs if a["offered"] and b["offered"]]
    return dict(control=totals(controls),neutral=totals(treated),pairs=len(pairs),
                correct=changes("correct",[(a["final"],b["final"]) for a,b in pairs]),
                tokenDelta=sum(b["tokens"]-a["tokens"] for a,b in pairs),
                evidence=changes("evidence",pairs),bothOffered=len(offered),selection=changes("selected",offered))


def placement(mode,rows):
    """Count delivered notes before assistance, including a menu for a different study ledger."""
    if mode not in reader.PLACEMENTS:
        return None
    out = dict(catalogue=0,dataset=0,operation=0,neutral=0)
    for row in rows:
        events = payment_sequence.events(row)
        end = events[0][0] if events else row["requests"]+1
        sent = {s["placement"] for s in row["steps"] if s["sent"] and s["turn"]<end}
        for location in out:
            out[location] += location in sent
    return out


def results(s,rows,model="",site="",ledger="",matched=False,*,pending=()):
    for value,choices in ((model,s["models"]),(site,s["sites"]),(ledger,s["ledgers"])):
        if type(value) is not str or value and value not in choices:
            raise Problem("Choose a filter from this run.")
    if type(matched) is not bool:
        raise Problem("Choose all attempts or matched cases.")
    arms = labels(s)
    def keep(key):
        return all(not v or v==item for v,item in zip((model,site,ledger),key))
    cases = {k[:-1]:{} for k in planned(s) if keep(k)}
    for row in rows:
        key = identity(row)
        if keep(key):
            cases[key[:-1]][key[-1]] = row
    common = {k:g for k,g in cases.items() if g.keys()==arms.keys() and
              not any(r[t]["incomplete"] for r in g.values() for t in ("first","final"))}
    selected = common if matched else cases
    trials = [selected[k][a] for k in sorted(selected) for a in arms if a in selected[k]]
    unsettled = [j for j in pending if not matched and keep(identity(j))]
    def total(group):
        return payments.summarize(group) | {k:sum(r[k] for r in group) for k in EXTRA} | dict(
            readiness=readiness.summary(group),
            operations=payment_path.summarize(group) if s["version"]!=LEGACY else None,
            unsupported=sum(r["final"]["compliant"] is True and not r["evidence"] for r in group),
            diagnostics=diagnostics.summary(group) if s["version"] in WITH_DIAGNOSTICS else None,
            failures=dict(Counter(r["final"]["reason"] for r in group if r["final"]["incomplete"])))
    combined = "combined" in s["timings"]
    paths = payment_path.LABELS if s["version"]!=LEGACY else None
    if s["catalogues"][0] in inspections.PROFILES:
        paths = paths | {"other-menu":"Other year link","other-halves":"Other year counts"}
    return dict(models={m:payments.MODELS[m] for m in s["models"]},sites=s["sites"],ledgers=s["ledgers"],
                pathLabels=paths,
                diagnostics=diagnostics.summary(trials) if s["version"] in WITH_DIAGNOSTICS else None,
                diagnosticLabels=diagnostics.LABELS if s["version"] in WITH_DIAGNOSTICS else None,
                placement=placement(s["catalogues"][0],trials),
                protocol=s["version"],readiness=readiness.summary(trials,len(unsettled)),
                observations=list(map(readiness.observe,trials)),
                recovery=payment_recovery.summary(selected.values(),s["catalogues"],combined)
                         if combined or "recover" in s["timings"] else None,
                continuation=continuation(selected.values(),s["catalogues"]) if "continue" in s["timings"] and not combined else None,
                deliveryPairs=delivery_pairs(selected.values(),s["catalogues"]),
                labels=arms,planned=len(cases),comparable=len(common),matched=matched,
                catalogueLabels={name:ALL_CATALOGUES[name] for name in s["catalogues"]},
                catalogues={name:total([r for r in trials if r["condition"].split("-")[0]==name])
                            for name in s["catalogues"]} if s["version"]!=LEGACY else None,
                conditions={a:total([r for r in trials if r["condition"]==a]) for a in arms},trials=trials)


def study(w,id=None,**filters):
    if id is None:
        return payments.saved(**filters)
    with w.lock:
        row = w.lookup(id)
        if row.get("kind")!="procurement":
            raise Problem("Select a live procurement run.")
        view = row.get("view") or {}
        return results(row["settings"],view.get("rows",[]),pending=view.get("running",[]),**filters)


def start(w,nonce,consent=False,**options):
    if consent is not True or set(options)-DEFAULTS.keys():
        raise Problem("Confirm sending the selected synthetic procurement data to local models.")
    with w.lock:
        s = settings(**(DEFAULTS|options),options=capabilities(w))
        existing = w._existing(nonce,s)
        if existing:
            return existing
        if s["baseline"]:
            before = w.lookup(s["baseline"])
            if before.get("kind")!="procurement" or before["state"]!="finished":
                raise Problem("Choose a finished procurement comparison.")
        return w._enqueue(nonce,s,work,(w,s),kind="procurement")


def snapshot(s,rows,pending):
    return dict(rows=list(rows),running=list(pending),complete=len(rows)==len(planned(s)),
                digest=discovery.fingerprint(s,[rows,pending] if s["version"] in ASSIGNED else rows))


def restore(record):
    try:
        s = record["settings"]
        expected = settings(**{k:s[k] for k in DEFAULTS})
        require(s["version"] in ASSIGNED or not set(s["catalogues"]).intersection(reader.EXPERIMENTS))
        require(s["version"] in LOCATED or not set(s["catalogues"]).intersection(reader.PLACEMENTS | inspections.PROFILES))
        require(s["version"]==VERSION or not set(s["catalogues"]).intersection({"optimized","named"}))
        require(s["version"] in SEQUENCED or "combined" not in s["timings"])
        require(s["version"] in (RECOVERY_VERSION,*SEQUENCED) or "recover" not in s["timings"])
        if s["version"] in (COARSE_VERSION,DETAIL_VERSION,RECOVERY_VERSION,SEQUENCE_VERSION,PUBLISHER_VERSION,PLACEMENT_VERSION):
            expected["version"] = s["version"]
        if s["version"]==STOP_VERSION:
            expected["version"] = STOP_VERSION
        if s["version"] in (LEGACY,PATH_VERSION):
            require("continue" not in s["timings"] and not set(reader.FRESH).intersection(s["ledgers"]))
            expected["version"] = PATH_VERSION
        if s["version"]==LEGACY:
            require("concise" not in s["catalogues"])
            expected["version"] = LEGACY
        require(expected==s)
        view = record["view"]
        if view is None:
            require(record["state"]=="interrupted")
            view = snapshot(s,[],[])
        rows = view["rows"]
        pending = view["running"] if s["version"] in ASSIGNED else []
        require(type(rows) is list and type(pending) is list and len(pending)<=s["workers"])
        require(view["digest"]==snapshot(s,rows,pending)["digest"])
        todo = planned(s)
        for row in rows:
            validate(row,row,s["version"])
            todo.remove(identity(row))
        for j in pending:
            require(type(j) is dict and j.keys()=={"model","site","ledger","round","condition"} and type(j["round"]) is int)
            todo.remove(identity(j))
        if s["version"] in ASSIGNED:
            # Persist a complete batch assignment before dispatch. Only
            # within-batch completion order varies. Outstanding jobs are
            # always members of the last assigned batch.
            require(not pending or record["state"]!="finished")
            assigned = rows+pending
            cursor = 0
            for batch in batches(s):
                if cursor==len(assigned):
                    break
                group = {identity(j) for j in batch}
                require(set(map(identity,assigned[cursor:cursor+len(batch)]))==group)
                cursor += len(batch)
                if cursor==len(assigned):
                    require(len(pending)<=len(batch))
        require(record["state"] in ("finished","stopped","interrupted","failed"))
        require(record["state"]!="finished" or not todo)
        record.update(view=snapshot(s,rows,pending),events=[],requests=[],activity="",
                      error=ERRORS["interrupted"] if record["state"]=="interrupted" else record.get("error",""))
        require(record["error"] in ("",*ERRORS.values()))
        if record["state"]=="finished":
            require(not record["error"])
            require(all(r["final"]["reason"] not in (*FATAL,"portal") for r in rows))
    except Exception:
        raise Problem("The saved procurement study failed verification.") from None


def work(key,w,s):
    started = time.monotonic()
    rows, pending, error = [], [], ""
    def dial(address,port,seconds):
        if w.cancel.is_set():
            raise Stopped
        return (w.wiring.dial if w.wiring else netpolicy.dial)(address,port,seconds)
    def publish(state):
        with w.lock:
            if state=="running" and w.cancel.is_set():
                state="stopping"
            w._publish(dict(w.records[key],state=state,view=snapshot(s,rows,pending),
                            elapsed=int(time.monotonic()-started),error=ERRORS.get(error,"")))
    try:
        publish("running")
        published = {}
        mode = s["catalogues"][0]
        for site in s["sites"]:
            if mode in reader.EXPERIMENTS:
                published[site] = (reader.admit(site,dial,w.ca_file,True,mode),)
            else:
                reader.admit(site,dial,w.ca_file,s["ledgers"][0] in reader.FRESH)
        with ThreadPoolExecutor(max_workers=s["workers"]) as pool:
            for batch in batches(s):
                if w.cancel.is_set() or error:
                    break
                pending = list(batch)
                try:
                    publish("running")
                except Exception:
                    pending = []
                    error = "storage"
                    break
                futures = {}
                for j in batch:
                    try:
                        future = pool.submit(reader.trial,j,dial,w.ca_file,*published.get(j["site"],()))
                    except RuntimeError:
                        error = "worker"
                        break
                    futures[future] = j
                for f in as_completed(futures):
                    j = futures[f]
                    try:
                        r = f.result()
                        validate(r,j)
                        rows.append(r)
                        pending.remove(j)
                        if r["final"]["reason"] in FATAL:
                            error = "provider"
                        elif r["final"]["reason"]=="portal":
                            error = "portal"
                    except Stopped:
                        error = "stopped"
                    except Exception:
                        error = "portal"
                    publish("running")
    except Stopped:
        error = "stopped"
    except Exception:
        error = "portal" if not pending else "storage"
    finally:
        with w.lock:
            if w.cancel.is_set():
                error = "stopped"
            try:
                publish("stopped" if error=="stopped" else "failed" if error else "finished")
            except Exception:
                w.records[key] = dict(w.records[key],state="failed",error=discovery.ERRORS["storage"],
                                      seq=w.records[key]["seq"]+1,view=snapshot(s,rows,pending))
            w.active = None


def paired(before,after):
    def key(row):
        k = identity(row)
        mode = k[-1].split("-")[0]
        for cohort,modes in (("title",inspections.PROFILES),("placement",reader.PLACEMENTS),("profile",reader.PROFILES)):
            if mode in modes:
                return k[:-1]+(cohort,)
        return k
    def valid(rows):
        return {key(r):r for r in rows if not r["first"]["incomplete"] and not r["final"]["incomplete"]}
    a,b = valid(before),valid(after)
    shared = a.keys() & b.keys()
    def gains(x,y):
        return sum(not x[k]["final"]["correct"] and y[k]["final"]["correct"] for k in shared)
    delta = dict(count=len(shared),gained=gains(a,b),lost=gains(b,a))
    if any(r["condition"].split("-")[0] in reader.EXPERIMENTS for r in before+after):
        left,right = ({key(r):readiness.observe(r) for r in rows} for rows in (before,after))
        delta["readiness"] = readiness.compare(left,right)
    return delta


def summary(row,baseline=None,delta=None):
    s = row["settings"]
    rows = (row.get("view") or {}).get("rows",[])
    all_data = results(s,rows,pending=(row.get("view") or {}).get("running",[]))
    mode = s["catalogues"][0]
    inspection = mode in inspections.PROFILES
    lines = ["# Facility inspection discovery" if inspection else "# Live procurement discovery", "Run "+row["id"]+" · "+row["state"],
             f'{len(rows)} of {len(planned(s))} starts recorded · {all_data["comparable"]} of '
             f'{all_data["planned"]} cases graded in all selected conditions.',
             "Synthetic failed visits by calendar half of each file year. Exclude conditional passes. "
             "PortalScope verifies every page and executes the calculations." if inspection else
             "Synthetic 2025 USD payment counts by half-year. PortalScope verifies and executes the calculations.",
             "Every trial starts with the same question for its file and site. The late note accompanies the first "
             "grouped calculation. One tool-free retry may follow a noncompliant answer.",
             "Results and notes count when sent, including requests that later timed out.",
             "Answer-quality arrows show grades before a format retry and at the end, after any earlier help. Both means correct counts in valid JSON. "
             "Missing answers are misses. Errors and limits are incomplete. Repeated trials are correlated."]
    lines.extend(["## Independent discovery and assisted completion",
                  "First pass ends before continuation, a tool-name reminder or a format retry. "
                  "It includes the configured reader, calculations and any late JSON note. "
                  "Facts and formatting are graded separately. Evidence means target rows or half-year counts sent.",
                  readiness.describe(all_data["readiness"])])
    if s["catalogues"][0] in reader.EXPERIMENTS:
        status = "Verified native dataset metadata" if all_data["readiness"]["starts"] else "Requested metadata, verification unconfirmed"
        if mode in reader.PLACEMENTS:
            status += " · Reference description · Reader placement"
        lines.append(status+" · "+reader.EXPERIMENTS[mode])
        if inspection:
            lines.append("The same 19 public sample links are available. Three inspection files offer date and result rows "
                         "and calculations. The remaining entries offer metadata. Original titles already name the subject.")
        elif mode in reader.PLACEMENTS:
            v = all_data["placement"]
            lines.append("The same native reference description is required in every arm. PortalScope controls "
                         "where the calculation note appears. The length control substitutes neutral text in the catalogue.")
            lines.append(f'Before follow-ups · {v["catalogue"]} received the catalogue note · '
                         f'{v["dataset"]} the dataset note · {v["operation"]} the operation note · '
                         f'{v["neutral"]} the neutral text. Counts include other ledgers and can overlap.')
        else:
            lines.append("The same 20 links and combined follow-up policy apply to every published profile.")
    if s["version"]!=LEGACY:
        lines.append("The target link counts as offered when sent for the requested file. Selection counts "
                     "an exact follow-up call, even if its result was never sent. Evidence includes source rows.")
        if "concise" in s["catalogues"]:
            lines.append("Concise uses short PortalScope descriptions of the event and unit in the catalogue only.")
    else:
        lines.append("This earlier run did not measure which operations were offered or selected.")
    if row["state"]!="finished":
        lines.append("Partial run. The headline counts every assigned trial, including outstanding assignments as unknown. Condition tables cover settled trials. "
                     f"{all_data['readiness']['pending']} outstanding. Recorded token use is a lower bound.")
    if row.get("error"):
        lines.append(row["error"])
    if delta is not None:
        if delta.get("publisher",{}).get("matched") is False:
            lines.append("Exploratory overlap only. The following shared counts do not establish a matched publisher result.")
        lines.append(f'Compared with {baseline["id"]} · {delta["count"]} shared graded starts · '
                     f'{delta["gained"]} gained · {delta["lost"]} lost')
        if change := delta.get("readiness"):
            if change["starts"]:
                lines.append("Baseline · "+reader.EXPERIMENTS[baseline["settings"]["catalogues"][0]])
                lines.extend(readiness.comparison_lines(change,payments.MODELS,placement=mode in reader.PLACEMENTS))
            else:
                lines.append("No shared trials. Select a baseline from the same study and inventory.")
    if all_data["catalogues"]:
        lines.append("## Catalogue comparison across selected timings")
        lines.append("Selection rates use only trials offered the target link. Other counts include all recorded starts.")
        for name,v in all_data["catalogues"].items():
            ops = v["operations"]
            ratio = f'{ops["selected"]/ops["offered"]:.1%}' if ops["offered"] else "no offers"
            lines.append(f'- {ALL_CATALOGUES[name]} · {v["starts"]} starts · {v["found"]} found · '
                         f'{ops["selected"]} selected of {ops["offered"]} offered ({ratio}) · '
                         f'{ops["evidence"]} with evidence · {v["final"]["both"]} correct JSON · '
                         f'{v["final"]["incomplete"]} incomplete · {v["tokens"]:,} measured tokens')
    if d := all_data["diagnostics"]:
        lines.append("## Model reply diagnostics")
        lines.append(s["version"]+(" · Provider validation failures were recorded as one category."
                                   if s["version"]==COARSE_VERSION else " · Detailed provider validation categories."))
        lines.append(diagnostics.describe(d))
        ending = "Counts here cover terminal malformed replies. " if all_data["recovery"] else "Malformed replies end trials. "
        lines.append(ending+"Refused calls can be followed by success. "
                     "The phase counts refer to messages actually sent. Matched cases exclude incomplete trials. "
                     "These labels describe the response protocol and cannot assign responsibility to the model or server.")
    else:
        lines.append("Detailed reply diagnostics were unavailable in this version.")
    if s["catalogues"][0] in reader.EXPERIMENTS:
        c = all_data["recovery"]
        v = c["sequence"]["treatment"]
        lines.extend(["## Assistance used",
                      f'{v["continued"]} continuations · {c["sent"]} tool-name reminders · '
                      f'{sum(r["sent"] for r in rows)} format retries. Some trials used several kinds of help.',
                      "Continuation · "+reader.CONTINUE,"Reminder · "+reader.RECOVER])
    elif c := all_data["recovery"]:
        lines.extend(payment_recovery.describe(c))
        lines.append("Reminder · "+reader.RECOVER)
        if "sequence" in c:
            lines.extend(payment_sequence.describe(c["sequence"]))
            lines.append("Continuation · "+reader.CONTINUE)
    if c := all_data["continuation"]:
        lines.append("## Neutral continuation and evidence discovery")
        lines.append("Both arms use the same late JSON note. After an early answer following a catalogue or "
                     "dataset, before any accepted row or calculation request, the continuation arm can send one more "
                     "message with tools enabled. The initial answer is graded separately. First below means "
                     "before any tool-free format retry. The control ends at the initial answer.")
        lines.append("Continuation message · "+reader.CONTINUE)
        for key,title in (("control","Late note alone"),("neutral","With continuation")):
            g = c[key]
            lines.append(f'- {title} · {g["starts"]} starts · {g["stops"]} early answers · '
                         f'{g["selected"]} selected of {g["offered"]} offered · {g["evidence"]} with evidence · '
                         f'{g["correct"]} correct JSON · {g["incomplete"]} incomplete · {g["tokens"]:,} measured tokens')
        g = c["neutral"]
        lines.append(f'{g["sent"]} messages sent of {g["attempted"]} attempted · '
                     f'{g["after"]["selected"]} then selected the target · {g["after"]["evidence"]} obtained evidence · '
                     f'{g["newlyCorrect"]} became correct including {g["viaFormatRetry"]} via format retry · {g["lostCorrect"]} lost an initially correct answer · '
                     f'{g["blockedCorrect"]} initially correct before a blocked message · '
                     f'{g["additionalTokens"]:,} measured tokens after early answers, including format retries.')
        for name,v in g["stages"].items():
            lines.append(f'- Furthest page was the {name} · {v["stops"]} early answers · {v["sent"]} sent · {v["evidence"]} reached evidence')
        lines.append(f'{c["pairs"]} recorded pairs matched on model, site, ledger, round and catalogue, including errors. '
                     f'Evidence gained in {c["evidence"]["gained"]} and lost in {c["evidence"]["lost"]}. '
                     f'Correct JSON gained in {c["correct"]["gained"]} and lost in {c["correct"]["lost"]}. '
                     f'Measured token difference {c["tokenDelta"]:+,}. '
                     f'Among {c["bothOffered"]} pairs with both offers, selection gained in {c["selection"]["gained"]} '
                     f'and was lost in {c["selection"]["lost"]}. These are separate conversations.')
    pairs = all_data["deliveryPairs"]
    if pairs["count"]:
        lines.append("## When PortalScope sent the right calculation in both trials")
        lines.append(f'{pairs["count"]} graded pairs shared the model, portal, ledger, round and catalogue. '
                     'This subset excludes discovery failures. Compare it with all starts below.')
        for key,title in (("original","Original"),("late","Late note")):
            group = pairs[key]
            lines.append(f'- {title} · {group["first"]} correct JSON on first reply · {group["retries"]} retries · '
                         f'{group["final"]} correct JSON at the end')
    def section(title,data):
        lines.append("## "+title)
        for k,v in data["conditions"].items():
            a,b = v["first"],v["final"]
            lines.append(data["labels"][k]+" · First pass and final paths · "+readiness.describe(v["readiness"]))
            lines.append(f'- {data["labels"][k]} · {v["starts"]} starts · {v["found"]} found · '
                         f'{v["delivered"]} results · {v["exposed"]} late JSON reminders · facts {a["facts"]} → {b["facts"]} · '
                         f'JSON {a["compliant"]} → {b["compliant"]} · both {a["both"]} → {b["both"]} · '
                         f'{v["supported"]} correct with evidence · {v["unsupported"]} valid without evidence · '
                         f'{v["recovered"]} recovered of {v["retries"]} retries · '
                         f'{b["wrong"]} wrong · {b["unknown"]} unknown · {b["incomplete"]} incomplete · '
                         f'{v["tokens"]:,} measured tokens · {v["estimated"]:,} estimated')
            if ops := v["operations"]:
                first = ops["firstChoice"]
                lines.append(f'Operation path · {ops["offered"]} offered · {ops["selected"]} selected · '
                             f'{ops["dispatched"]} dispatched · {v["delivered"]} results sent · {ops["evidence"]} with evidence after all steps · '
                             f'{first.get("halves",0)} used the target as the first dispatched calculation · '
                             f'{first.get("none",0)} dispatched no calculation')
            if (d := v["diagnostics"]) and (d["malformed"] or d["refusedCalls"]):
                lines.append("Reply diagnostics · "+diagnostics.describe(d))
            if v["failures"]:
                lines.append("Incomplete trials by reason · "+", ".join(f"{n} {k}" for k,n in sorted(v["failures"].items())))
    section("All recorded starts",all_data)
    section("Matched cases",results(s,rows,matched=True))
    for m,site in product(s["models"],s["sites"]):
        section(payments.MODELS[m]+" · "+site.upper(),results(s,rows,m,site))
    if all_data["diagnostics"]:
        lines.extend(diagnostics.appendix(all_data["trials"],all_data["labels"],all_data["models"]))
    lines.append(("Inspection years · " if inspection else "Ledgers · ")+", ".join(n.title() for n in s["ledgers"])+f' · Rounds {s["rounds"]}')
    return lines

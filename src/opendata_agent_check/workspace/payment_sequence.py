"""Replay and measure the two bounded payment follow-ups in chronological order."""
from collections import Counter
from functools import lru_cache
import json

from ..aggregates import require
from ..redact import Redactor
from ..tasks import shown, solver
from . import inspections
from .payment_reader import FRESH, catalogue_page, handle, tables
from .payment_reader import CONTINUE, RECOVER, RETRY, LIMITS, TOKENS, ORIGINS, Reader, question

TRANSPORT = {"auth","rate-limit","network","bad-request","timeout","overloaded"}
BLOCKED = {"tokens","time","model-requests","timeout","network","bad-request"}


def events(row):
    return sorted((e["turn"],name,e) for name in ("stop","recovery") if (e:=row.get(name)))


@lru_cache
def opening_size(site,ledger):
    ask = question(ledger,ORIGINS[site]).asked()
    text,_ = shown.question(ask,Redactor())
    return solver._size([dict(text=text)],Reader.definitions(),Reader.manual_system)


def first_reservation(site,ledger):
    return opening_size(site,ledger)//3+LIMITS.max_tokens


@lru_cache
def catalogue_size(site,mode,fresh):
    # The only two catalogue URLs differ by a trailing slash. Rebuild
    # the public, deterministic response entirely from the pinned fixtures.
    if mode in inspections.PROFILES:
        data,_ = inspections.catalogue(mode)
    else:
        paths = {handle(site,t):k for k,t in tables(fresh).items()}
        data,_ = catalogue_page(paths,mode,fresh)
    text,_ = shown.result("read","",json.dumps(data,separators=(",",":")),Redactor())
    return len(text)+len("read")+len(json.dumps(dict(url=ORIGINS[site])))+16


def validate_growth(row,charges):
    # A reservation loses the remainder of division by three. Carry the
    # range of possible history sizes through adjacent fixed messages.
    low = high = opening_size(row["site"],row["ledger"])
    fixed = {turn:len(CONTINUE if name=="stop" else RECOVER) for turn,name,_ in events(row)}
    if row["eligible"]:
        fixed[len(charges)-1] = (solver._size([dict(text=RETRY)],[],Reader.manual_system)-
                                 solver._size([],Reader.definitions(),Reader.manual_system))
    # Page data is ASCII JSON. Quoting it can at most double its size.
    # The extra allowance per call covers the fixed link, envelope and note.
    ceiling = high+2*LIMITS.data_chars+1024*LIMITS.tool_calls+len(RECOVER)+len(CONTINUE)+len(RETRY)
    for i,c in enumerate(charges[1:],1):
        if i in fixed:
            low += fixed[i]
            high += fixed[i]
        else:
            actions = [s["action"] for s in row["steps"] if s["turn"]==i]
            require(actions)
            for action in actions:
                if action=="catalogue":
                    size = catalogue_size(row["site"],row["condition"].split("-")[0],row["ledger"] in FRESH)
                    low += size
                    high += size+1
                elif action=="refused":
                    # Refusals on a single turn share one fixed message.
                    high += 1024
                else:
                    low += 64
                    high += 2*shown.FIELD_MAX+1024
            if "refused" in actions:
                low += 16
        start = (c["reserved"]-LIMITS.max_tokens)*3
        low,high = max(low,start),min(high,start+2,ceiling)
        require(low<=high)


def validate(row):
    charges = row["charges"]
    n = row["requests"]
    require(type(charges) is list and charges and len(charges) in (n,n+1) and len(charges)<=LIMITS.turns)
    reason = row["final"]["reason"]
    blocked = len(charges)>n
    require(not blocked or reason in BLOCKED)
    require(blocked or reason not in ("tokens","model-requests"))
    if blocked and n:
        require(row["selected"]==any(s["action"]=="halves" for s in row["steps"]))
        require(row["eligible"] or any(s["turn"]==n for s in row["steps"]) or
                any(t==n and event.get("attempted",True) for t,_,event in events(row)))
    measured = estimated = 0
    minimum = solver._size([],Reader.definitions(),Reader.manual_system)//3+LIMITS.max_tokens
    for i,c in enumerate(charges):
        require(type(c) is dict and c.keys()=={"reserved","sent","measured","estimated"})
        reserve,m,e = c["reserved"],c["measured"],c["estimated"]
        require(all(type(v) is int for v in (reserve,m,e)) and c["sent"] is (i<n))
        require(LIMITS.max_tokens<=reserve<=TOKENS and 0<=m<=1_999_999_998)
        retry = row["eligible"] and i==len(charges)-1
        if i==0:
            require(reserve==first_reservation(row["site"],row["ledger"]))
        if retry:
            require(i>0 and measured+estimated+LIMITS.max_tokens<=TOKENS)
        else:
            require(reserve>=minimum and (not i or reserve>=charges[i-1]["reserved"]))
        fits = measured+estimated+reserve<=TOKENS
        if i<n:
            require(fits and (e==0 or e==reserve and m==0))
        else:
            require(m==e==0 and (reason=="time" or (reason=="tokens") is (not fits)))
        measured += m
        estimated += e
    require((measured,estimated)==(row["tokens"],row["estimated"]))
    if not blocked and (reason in TRANSPORT or reason=="time" and row["sent"]):
        require(n and charges[-1]["estimated"]>0 and all(s["turn"]<n for s in row["steps"]))
    if row["eligible"]:
        require(row["sent"] is (not blocked) and len(charges)>=2)
        require(charges[-1]["measured"]==row["retry_tokens"])
    validate_growth(row,charges)
    timeline = events(row)
    require(len({turn for turn,_,_ in timeline})==len(timeline))
    for turn,name,event in timeline:
        require(turn<=n-row["sent"])
        require(event["tokens"]==sum(c["measured"] for c in charges[:turn]))
        if not event.get("attempted",True):
            require(turn==len(charges))
            continue
        require(turn<len(charges) and event["sent"] is charges[turn]["sent"])
        require(not row["eligible"] or turn<len(charges)-1)
        if name=="recovery":
            for key in ("reservation","retryEstimated"):
                require(type(event[key]) is int)
            require(event["reservation"]==charges[turn]["reserved"])
            require(event["estimated"]==sum(c["estimated"] for c in charges[:turn]))
            require(event["retryEstimated"]==(charges[-1]["estimated"] if row["eligible"] else 0))
            if not event["sent"]:
                require(not row["eligible"])


def summary(rows):
    # Each request belongs to the most recent message that actually went
    # out. A format retry after a follow-up gets its own cost bucket.
    costs = {k:dict(requests=0,measured=0,estimated=0) for k in ("stop","recovery","format")}
    order = Counter()
    early = lost = gained = reached = blocked = blocked_correct = 0
    for row in rows:
        sent = [(turn,name) for turn,name,event in events(row) if event["sent"]]
        order["-".join(name for _,name in sent) or "none"] += 1
        if stop := row["stop"]:
            early += 1
            blocked += stop["attempted"] and not stop["sent"]
            blocked_correct += stop["attempted"] and not stop["sent"] and stop["grade"]["correct"]
            if stop["sent"]:
                lost += stop["grade"]["correct"] and not row["final"]["correct"]
                gained += not stop["grade"]["correct"] and row["final"]["correct"]
                reached += row["evidence"]
        for i,(turn,name) in enumerate(sent):
            end = sent[i+1][0] if i+1<len(sent) else row["requests"]
            for j in range(turn,end):
                charge = row["charges"][j]
                part = costs["format" if row["sent"] and j+1==row["requests"] else name]
                part["requests"] += 1
                for k in ("measured","estimated"):
                    part[k] += charge[k]
    total = {key:sum(v[key] for v in costs.values()) for key in costs["stop"]}
    return dict(early=early,blocked=blocked,blockedCorrect=blocked_correct,
                continued=order["stop"]+order["stop-recovery"]+order["recovery-stop"],
                reached=reached,gained=gained,lost=lost,order=dict(order),costs=costs,total=total)


def describe(sequence):
    lines = ["## Follow-up order and cost",
             "Both conditions allow one neutral continuation after an early answer. Only the combined "
             "condition allows a tool-name reminder. Each can be sent once, in either order. "
             "Outcomes after different messages may overlap. Each subsequent request is charged only once."]
    for key,title in (("control","Continuation only"),("treatment","Continuation plus recovery")):
        v = sequence[key]
        order,total = v["order"],v["total"]
        lines.append(f'- {title} · {v["early"]} early answers · {v["continued"]} continuations sent · '
                     f'{v["blocked"]} blocked ({v["blockedCorrect"]} initially correct) · {v["reached"]} reached evidence · '
                     f'{v["gained"]} early answers became correct · {v["lost"]} lost correctness')
        lines.append(f'Written messages · {order.get("none",0)} neither · {order.get("stop",0)} continuation only · '
                     f'{order.get("recovery",0)} reminder only · {order.get("stop-recovery",0)} continuation then reminder · '
                     f'{order.get("recovery-stop",0)} reminder then continuation')
        lines.append(f'After the first message · {total["requests"]} requests · '
                     f'{total["measured"]:,} measured tokens · {total["estimated"]:,} estimated')
        for name,label in (("stop","Continuation"),("recovery","Tool-name reminder"),("format","Format retry")):
            cost = v["costs"][name]
            lines.append(f'- {label} · {cost["requests"]} requests · {cost["measured"]:,} measured · {cost["estimated"]:,} estimated')
    return lines

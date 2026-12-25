"""Replay sealed native rankings through paired verification policies and a shared evidence reader."""
import argparse
from tools import cms_confirm_capture as cap, cms_confirm_policy as policy

t,s,b,require = cap.t,cap.s,cap.b,cap.require
reader = cap.n.scoring
digest = cap.digest


def inputs(entries):
    require(cap.frozen()==t.get("capture"))
    blocks = {site:cap.receipt(site,entries) for site in b.BASE}
    require(all(value==t.get("closed-"+site) for site,value in blocks.items()))
    return dict(capture=t.get("capture"),blocks=blocks)


class Calls:
    """Exclusive normalized receipts. Rebuild every key and the full invocation set offline."""
    def __init__(self,live):
        self.live = live
        self.data = {}

    def use(self,stage,context,call):
        name = stage+"-"+digest(context)
        if name not in self.data:
            if self.live:
                value,tokens = call()
                t.save(name,dict(value=value,tokens=tokens))
            record = t.get(name)
            require(set(record)=={"value","tokens"} and type(record["tokens"]) is int and record["tokens"]>0)
            self.data[name] = record
        return self.data[name]["value"]


def verify(calls,context,model,task,card,mode):
    candidate = {name:card[name] for name in ("title","description")}
    key = [context,mode,candidate]
    def request():
        args,cost = b.ask(model,task,policy.prompt(mode),policy.prior.VERIFY,candidate=candidate)
        return policy.prior.decision(args),cost

    def retry():
        def request_fix():
            args,cost = b.ask(model,task,policy.repair(mode),policy.REPAIR,candidate=candidate)
            return policy.repaired(args),cost
        return calls.use("fix",key,request_fix)

    first = calls.use("verify",key,request)
    final = policy.checked(first,retry)
    require(final in ("accepted","mismatch","uncertain","invalid"))
    return first,final


def answer(calls,context,model,task,selected,path,entries,files,cited):
    evidence = s.previous.old.View(entries,files,path).read(selected,task.state)
    require(evidence["file"]==(selected in files))
    original = reader.cards([selected],entries,files)[0]
    del original["number"]
    def read():
        args,tokens = reader.answer(model,task,original,evidence)
        return b.grade(task,cited,selected,args),tokens
    grade = calls.use("answer",[context,selected,digest([original,evidence])],read)
    require(set(grade)==set(reader.FIELDS) and all(type(v) is bool for v in grade.values()))
    require(not grade["cited"] or (grade["contract"] and selected==task.key))
    require(grade["supported"]==(grade["factual"] and grade["cited"]))
    return grade


def trial(calls,job,entries,updated,files,keys):
    site,j,m,k,stage,path,reverse = job
    task = t.TASKS[k]
    q = s.previous.old.terminal(path)
    context = [j,m,k]
    ids = path["final"]
    options = reader.cards(ids,updated if stage=="edited" else entries,files)
    choice = None
    if q and ids:
        choice = calls.use("select",[context,q,ids,options],lambda:reader.select(m,task,q,options))
        require(choice is None or type(choice) is int and 0<=choice<=len(ids))
    selected = ids[choice-1] if choice else None
    verdicts = {}
    grade = {}
    if selected:
        branches = [("prior","repair"),("scope","combined")]
        for mode,fixed in branches[::-1] if reverse else branches:
            verdicts[mode],verdicts[fixed] = verify(calls,context,m,task,options[choice-1],mode)
        # Only the open comparison always reads. Blocked paths never inherit its grade.
        grade = answer(calls,context,m,task,selected,path,entries,files,keys[k])
    for arm in policy.POLICIES:
        yield result(job,choice,verdicts,grade,arm,files)


def result(job,choice,verdicts,grade,arm,files):
    site,j,m,k,stage,path,_ = job
    task = t.TASKS[k]
    ids = path["final"]
    proposed = ids[choice-1] if choice else None
    verdict,status = policy.outcome(arm,verdicts,proposed,proposed in files)
    allowed = status in ("available","no_file")
    good = bool(proposed and proposed==task.key)
    before = {"repair":"prior","combined":"scope"}.get(arm,arm)
    raw = verdicts.get(before,verdict)
    kind = task.expected if task.expected in (b.NOFILE,b.MISSING,b.ABSENT) else "numeric"
    checked = bool(proposed and arm!="open")
    valid_check = checked and verdict in ("accepted","mismatch")
    correct = valid_check and (good==allowed)
    scores = {f:allowed and grade[f] for f in reader.FIELDS}
    if kind==b.ABSENT:
        scores["supported"] = None
    return dict(site=site,repeat=j,model=m,key=k,index=stage,arm=arm,kind=kind,
                initial=path["first"]["query"],query=s.previous.old.terminal(path),method=path["method"],
                firstRank=b.rank(path["ids"],task),rank=b.rank(ids,task),ids=ids,choice=choice,
                proposed=proposed,selected=proposed if allowed else None,proposedRight=good,
                checked=checked,verifiedCorrect=correct,raw=raw,verdict=verdict,status=status,
                attemptedFix=bool(arm in ("repair","combined") and raw=="invalid"),
                blockedRight=good and not allowed,blockedWrong=bool(proposed and not good and not allowed),
                right=allowed and good,wrong=allowed and not good,**scores)


def jobs(entries):
    for site,j in b.BLOCKS:
        blocks = {a:cap.block(site,a,j,entries)["paths"] for a in ("control","edited")}
        for i,(m,k) in enumerate(t.schedule(j)):
            order = ["control","edited"]
            if i%2:
                order.reverse()
            for a in order:
                yield site,j,m,k,a,blocks[a][m+"-"+k],bool((i//2)%2)


def collect(live=False):
    entries,files,keys = t.verified(live)
    updated = s.policy.descriptions(entries,files)
    pins = inputs(entries)
    if live:
        t.save("scoring",pins)
    require(t.get("scoring")==pins)
    calls = Calls(live)
    rows = []
    for i,job in enumerate(jobs(entries),1):
        rows.extend(trial(calls,job,entries,updated,files,keys))
        if live and i%32==0:
            print("graded",i,"of 512,",len(calls.data),"calls",flush=True)
    require(len(rows)==2560 and inputs(entries)==pins)
    end = dict(inputs=pins,calls=digest(calls.data),rows=digest(rows))
    if live:
        t.verified(True)
        t.save("closed",end)
    require(t.get("closed")==end)
    return rows,calls.data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("score","verify"))
    rows,data = collect(parser.parse_args().step=="score")
    print(len(rows),"paths",len(data),"downstream calls")

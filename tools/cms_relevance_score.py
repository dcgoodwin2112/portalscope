"""Sealed, paired selection with a separate pre-read relevance check."""
from pathlib import Path
from tools import cms_relevance_search as s

b, p, require = s.b, s.policy, s.require
ARMS = ("subject","slots","verified","described","both")
FIELDS = ("contract","factual","cited","supported")


def inputs():
    require(s.initial() == s.get("started"))
    return dict(plan=s.freeze(),proposals=s.get("started"),
                blocks=[s.get(f"end-{i}") for i in range(4)],
                scoring=b.snap.digest(Path(__file__).read_bytes()))


def cards(ids, entries, files):
    return [dict(number=i,title=entries[k]["title"],description=entries[k]["description"],
                 file=k in files) for i,k in enumerate(ids,1)]


def jobs(entries, files):
    updated = p.descriptions(entries,files)
    seen = {}
    for i,(site,j) in enumerate(b.BLOCKS):
        paths = s.closed(i,entries)
        for m,k,a in s.schedule(j):
            row = paths[f"{m}-{k}-{a}"]
            q = s.previous.old.terminal(row)
            variants = ["subject"] if a == "subject" else ["slots","described"]
            if (list(s.TASKS).index(k) + b.MODELS.index(m) + j) % 2:
                variants.reverse()
            for arm in variants:
                label = f"{i}-{m}-{k}-{arm}"
                options = cards(row["final"],updated if arm=="described" else entries,files)
                signature = (j,m,k,q,tuple(row["final"]),s.e.prior.digest(options),a=="subject")
                origin = seen.setdefault(signature,label)
                yield label,origin,site,j,m,k,arm,row,options


def select(model,task,q,options):
    tool = b.tool("read","Choose one dataset, or 0 if none matches.",
                  number=dict(type="integer",minimum=0,maximum=len(options)))
    args,tokens = b.ask(model,task,"Call read to choose the best matching dataset even if it lacks a file. "
                        "Choose 0 when none match.",tool,query=q,candidates=options)
    return b.choose(len(options),args),tokens


def answer(model,task,card,evidence):
    return b.ask(model,task,"Call answer. Rows are limited to the requested state for state files. "
                 "Use exact values, no currency symbols, grouping or units. Cite row numbers and "
                 "one exact field name. For a missing cell use unavailable with citations. "
                 "For a missing file use no_file, empty field and empty rows. Never treat missing as zero.",
                 b.ANSWER,dataset=card,evidence=evidence)


def run(job,entries,files,cited,cache):
    label,_,_,_,model,k,arm,row,options = job
    task = s.TASKS[k]
    term = s.previous.old.terminal(row)
    choice, verdict = None,"skipped"
    grade = b.grade(task,cited,None,None)
    reused = {}
    costs = {}
    if term:
        choice,costs["selection"] = select(model,task,term,options)
    if choice:
        selected = row["final"][choice-1]
        if arm != "subject":
            candidate = {k:options[choice-1][k] for k in ("title","description")}
            check_key = ("verification",job[3],model,k,s.e.prior.digest(candidate))
            if check_key in cache:
                reused["verification"],verdict = cache[check_key]
            else:
                check,costs["verification"] = b.ask(model,task,p.PROMPT,p.VERIFY,candidate=candidate)
                verdict = p.decision(check)
                cache[check_key] = label,verdict
        # The ungated comparison always reads its choice. The gated path
        # receives that grade only on independent acceptance.
        key = ("answer",job[3],model,k,selected)
        if key in cache:
            reused["answer"],grade = cache[key]
        else:
            evidence = s.previous.old.View(entries,files,row).read(selected,task.state)
            original = cards(row["final"],entries,files)[choice-1]
            del original["number"]
            args,costs["answer"] = answer(model,task,original,evidence)
            grade = b.grade(task,cited,selected,args)
            cache[key] = label,grade
    return dict(choice=choice,verdict=verdict,costs=costs,reused=reused,**grade)


def expand(job,score):
    label,origin,site,j,m,k,arm,row,_ = job
    task = s.TASKS[k]
    choice,verdict,costs = score["choice"],score["verdict"],score["costs"]
    term = s.previous.old.terminal(row)
    ids = row["final"]
    require(choice is None or (term and type(choice) is int and 0 <= choice <= len(ids)))
    check = bool(choice and arm != "subject")
    require(verdict in (("accepted","mismatch","uncertain","invalid") if check else ("skipped",)))
    expected = {x for x,y in (("selection",term),("verification",check),("answer",choice)) if y}
    shared = set(score["reused"])
    require(not shared.intersection(costs) and shared <= {"answer","verification"})
    require((set(costs)|shared)==expected and all(type(n) is int and n>0 for n in costs.values()))
    require(all(type(score[f]) is bool for f in FIELDS))
    selected = ids[choice-1] if choice else None
    require(not score["cited"] or (selected == task.key and score["contract"]))
    require(score["supported"] == (score["factual"] and score["cited"]))
    require(choice or not any(score[f] for f in FIELDS))
    kind = task.expected if task.expected in (b.NOFILE,b.MISSING,b.ABSENT) else "numeric"
    for policy in ({"subject":["subject"],"slots":["slots","verified"],"described":["described","both"]}[arm]):
        gated = policy in ("verified","both")
        blocked = bool(gated and choice and verdict != "accepted")
        used = None if blocked else selected
        grade = {f:score[f] and not blocked for f in FIELDS}
        if kind == b.ABSENT:
            grade["supported"] = None
        yield dict(label=label,origin=origin,site=site,repeat=j,model=m,key=k,arm=policy,kind=kind,
                   initial=row["first"]["query"],query=term,method=row["method"],ids=ids,
                   firstRank=b.rank(row["ids"],task),rank=b.rank(ids,task),choice=choice,
                   proposed=selected,selected=used,verdict=verdict if gated else "off",
                   blocked=blocked,declined=choice==0,invalid=bool(term and choice is None),
                   right=bool(used and used==task.key),wrong=bool(used and used!=task.key),**grade)


def check_reuse(job,score,seen):
    label,_,_,j,m,k,arm,row,options = job
    choice = score["choice"]
    expected = {}
    if choice:
        keys = {"answer":row["final"][choice-1]}
        if arm != "subject":
            keys["verification"] = s.e.prior.digest({x:options[choice-1][x] for x in ("title","description")})
        for stage,source in keys.items():
            fields = FIELDS if stage == "answer" else ("verdict",)
            values = tuple(score[f] for f in fields)
            first,grade = seen.setdefault((j,m,k,stage,source),(label,values))
            require(grade==values)
            if first != label:
                expected[stage] = first
    require(expected==score["reused"])


def collect(live=False):
    frozen = inputs()
    entries,files,keys = s.verified(live)
    schedule = list(jobs(entries,files))
    require(len(schedule)==288)
    if live:
        s.save("scoring",frozen)
    require(s.get("scoring")==frozen)
    scores,rows,cache,seen = {},[],{},{}
    for job in schedule:
        label,origin = job[:2]
        if label == origin:
            if live:
                s.save("answer-"+label,run(job,entries,files,keys[job[5]],cache))
            scores[label] = s.get("answer-"+label)
            if live and len(scores)%20==0:
                print("graded",len(scores),flush=True)
        rows.extend(expand(job,scores[origin]))
        if label == origin:
            check_reuse(job,scores[label],seen)
    require(len(rows)==480 and inputs()==frozen)
    closed = dict(inputs=frozen,scores=s.e.prior.digest(scores))
    if live:
        s.verified(True)
        s.save("closed",closed)
    require(s.get("closed")==closed)
    return rows,scores


if __name__ == "__main__":
    rows,scores = collect(True)
    print("closed",len(scores),"contexts",len(rows),"paths")

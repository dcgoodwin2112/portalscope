"""Local sealed re-evaluation of answer contracts and a second scope check."""
import argparse
import json
from pathlib import Path
import random

from tools import cms_status_policy as policy, cms_status_panel as panel

prior, b = policy.prior, policy.b
q, require, digest = prior.q, prior.require, prior.digest
ROOT = b.lab.ROOT / "status-scope" / "receipts"


def save(name, obj):
    with (ROOT / (name+".json")).open("xb") as stream:
        stream.write(b.snap.encode(obj))


def get(name):
    return json.loads(b.snap.read_file(ROOT, name+".json", 500000), object_pairs_hook=b.snap.unique)


class Calls:
    def __init__(self, live):
        self.live = live
        self.records = {}

    def use(self, stage, key, request):
        name = stage + "-" + digest(key)
        require(name not in self.records)
        if self.live:
            require(not (ROOT / (name+".json")).exists())
            value, cost = request()
            save(name, dict(value=value,tokens=cost))
        result = get(name)
        require(set(result)=={"value","tokens"} and type(result["tokens"]) is int and result["tokens"]>0)
        self.records[name] = result
        return result["value"]


def verify(calls, context, model, task, card, prompt):
    base = policy.base
    require(set(card)=={"title","description"})
    def check(repair):
        instr = prompt
        tool, parse = base.prior.VERIFY, base.prior.decision
        if repair:
            require(instr.count("Call verify")==1)
            instr = instr.replace("Call verify", "Use the criteria below") + base.FIX
            tool, parse = base.REPAIR, base.repaired
        def request():
            args, cost = b.ask(model, task, instr, tool, candidate=card)
            return parse(args), cost
        key = [context, model, task.question, card, instr, tool]
        value = calls.use("repair" if repair else "verify", key, request)
        require(value in ("invalid","accepted","mismatch","uncertain"))
        return value
    raw = check(False)
    return dict(raw=raw, fixed=base.checked(raw, lambda:check(True)))


def read(calls, ctx, task, selected, card, evidence, cited, mode):
    require(mode in ("original","full","status"))
    require(evidence["file"] is card["file"])
    require(mode != "full" or evidence["file"] is False)
    model = ctx[1]
    tool = policy.STATUS if mode == "status" else b.ANSWER
    def request():
        if mode == "original":
            args, cost = prior.sc.reader.answer(model, task, card, evidence)
        else:
            args, cost = b.ask(model,task,policy.INSTRUCTION,tool,dataset=card,evidence=evidence)
        if mode == "status":
            return dict(label=policy.status(args), claimsMissing=type(args) is dict and args.get("status")==b.NOFILE), cost
        return prior.normalize(task, cited, selected, args), cost
    key = [ctx, task.question, selected, digest([card,evidence]), mode, tool,
           policy.INSTRUCTION if mode!="original" else "original"]
    value = calls.use(mode, key, request)
    if mode == "status":
        require(type(value) is dict and set(value)=={"label","claimsMissing"})
        require(value["label"] in ("invalid", b.NOFILE, b.MISSING, "value"))
        require(type(value["claimsMissing"]) is bool)
        require(value["label"]=="invalid" or value["claimsMissing"]==(value["label"]==b.NOFILE))
    else:
        prior.check_grade(value, task, selected)
    return value


def trial(calls, row, entries, files, keys, reverse, indexed):
    ctx = [row[k] for k in ("site","model","repeat","key")]
    task, selected = q.TASKS[row["key"]], row["selected"]
    right = bool(selected and selected == task.key)
    require(right == row["right"] and row["wrong"] == bool(selected and not right))
    result = {k:row[k] for k in ("site","model","repeat","key","selected","kind","file","right","wrong")}
    result.update(original=False, full=False, compact=False, auto=False, fieldRemoval=False,
                  scope="skipped", scopeRaw="skipped", label="skipped", originalLabel="skipped",
                  fullLabel="skipped", falseMissing=False)
    if not selected:
        require(row["file"] is None)
        return result
    end = row["history"][-1]
    require(end["verdict"]=="accepted" and end["proposed"]==selected and selected in end["ids"])
    path = dict(first=dict(query=end["term"]), retry=None, final=end["ids"])
    evidence = prior.sc.s.previous.old.View(entries,files,path).read(selected,task.state)
    present = evidence["file"]
    require(row["file"] is present and present is (selected in files))
    card = prior.sc.reader.cards([selected],entries,files)[0]
    del card["number"]
    # Compact answers on a present file are diagnostic only.
    modes = ("original","status") if present else ("original","full","status")
    answers = {m:read(calls,ctx,task,selected,card,evidence,keys[row["key"]],m)
               for m in (reversed(modes) if reverse else modes)}
    ordinary, label = answers["original"], answers["status"]["label"]
    full = answers.get("full", ordinary)
    compact = ordinary["supported"] if present else policy.compact_credit(right,task.expected,present,label)
    source = {k:indexed[selected][k] for k in ("title","description")}
    checked = verify(calls,ctx,ctx[1],task,source,policy.SCOPE)
    result.update(original=ordinary["supported"], full=full["supported"], compact=compact,
                  auto=right and not present and task.expected==b.NOFILE,
                  fieldRemoval=right and not present and policy.field_only(full),
                  scope=checked["fixed"], scopeRaw=checked["raw"], label=label,
                  originalLabel=ordinary["status"], fullLabel=full["status"],
                  falseMissing=present and answers["status"]["claimsMissing"])
    require(not any(result[k] for k in ("original","full","compact")) or right)
    return result


def probes(calls, counts):
    jobs = [(m,*item) for item in panel.cases() for m in b.MODELS]
    random.Random(21122103).shuffle(jobs)
    for j in (1,2):
        for model,key,case,task,card in jobs if j==1 else reversed(jobs):
            ctx = ["panel",model,j,key,case]
            check = verify(calls,ctx,model,task,card,policy.base.SCOPE)
            initial = prior.evaluate("guard",task,card,counts,check)
            extra = dict(raw="skipped",fixed="skipped")
            if initial["verdict"]=="accepted":
                extra = verify(calls,ctx,model,task,card,policy.SCOPE)
            final = initial["verdict"] if extra["fixed"]=="skipped" else extra["fixed"]
            yield dict(model=model,key=key,case=case,repeat=j,raw=check["raw"],fixed=check["fixed"],
                       guard=initial["verdict"], scopeRaw=extra["raw"],scope=extra["fixed"],final=final)


def seal():
    modules = [__file__, policy.__file__, panel.__file__, prior.__file__, policy.base.__file__,
               policy.base.prior.__file__, b.__file__, b.api.__file__, b.snap.__file__, q.__file__,
               prior.sc.reader.__file__, prior.sc.s.previous.old.__file__,
               prior.sc.s.previous.old.replay.__file__, q.base.t.old.policy.__file__,
               prior.policy.prior.old.first.__file__, prior.policy.__file__]
    return dict(code=[b.snap.digest(Path(f).read_bytes()) for f in modules],
                upstream=q.get("closed"), terms=q.pins())


def collect(live=False):
    entries, files, keys = q.verified(live)
    pin = seal()
    source, _, _ = prior.collect()
    chosen = [r for r in source if r["arm"]=="rescue" and r["prompt"]=="original"]
    order = [(s,m,j,k) for s,j in b.BLOCKS for m,k in q.schedule(j)]
    require(len(order)==256 and order==[(r["site"],r["model"],r["repeat"],r["key"]) for r in chosen])
    if live:
        require(ROOT.resolve()==ROOT)
        ROOT.parent.mkdir(mode=0o700)
        ROOT.mkdir(mode=0o700)
        save("plan",pin)
    require(pin==get("plan"))
    calls = Calls(live)
    indexed = q.base.t.old.policy.descriptions(entries,files)
    rows = []
    for i,row in enumerate(chosen,1):
        reverse = (q.schedule(1).index((row["model"],row["key"]))+row["repeat"]) % 2 == 0
        rows.append(trial(calls,row,entries,files,keys,reverse,indexed))
        if live and not i%16:
            print(row["site"], row["repeat"], i,"of 256,",len(calls.records),"calls",flush=True)
    counts = prior.policy.prior.old.first.frequencies(indexed)
    tests = list(probes(calls,counts))
    require(len(tests)==144 and seal()==pin)
    closure = dict(inputs=pin, records=digest(calls.records), results=digest([rows,tests]))
    if live:
        q.verified(True)
        save("closed",closure)
    require(closure==get("closed"))
    require({path.name for path in ROOT.iterdir()} ==
            {"plan.json","closed.json"} | {key+".json" for key in calls.records})
    return rows,tests,calls.records


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("score","verify"))
    rows,tests,records = collect(parser.parse_args().step=="score")
    print(len(rows),"routes,",len(tests),"probe contexts,",len(records),"calls")

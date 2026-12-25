"""One optional reconsideration on saved local lists and assigned synthetic choices."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random

from tools import cms_notice_panel as panel, cms_notice_reader as reader

policy, status = reader.policy, reader.status
prior, q, b, require = reader.prior, reader.q, reader.b, reader.require
digest = status.digest
ROOT = b.lab.ROOT / "availability-warnings" / "receipts"


def save(name, obj):
    with (ROOT / (name+".json")).open("xb") as stream:
        stream.write(b.snap.encode(obj))


def get(name):
    return json.loads(b.snap.read_file(ROOT, name+".json", 500000), object_pairs_hook=b.snap.unique)


class Calls:
    def __init__(self, live):
        self.live, self.data = live, {}

    def choose(self, ctx, question, cards, current, mode, reason):
        require(1<=len(cards)<=8 and [x["number"] for x in cards]==list(range(1,len(cards)+1)))
        require(all(set(x)=={"number","title","description","file"} for x in cards))
        require(1<=current<=len(cards) and mode in ("neutral","warning"))
        if mode=="warning":
            require(reason and reason==policy.warning(question,cards[current-1]))
        prompt = policy.PROMPT+(reason if mode=="warning" else policy.NEUTRAL)
        tool = b.tool("read","Choose a record, or 0 if no option matches.",
                      number=dict(type="integer",minimum=0,maximum=len(cards)))
        name = mode+"-"+digest([ctx,question,cards,current,prompt,tool])
        if name not in self.data:
            require(len(self.data)<1184)
            if self.live:
                require(not (ROOT/(name+".json")).exists())
                args, tokens = b.ask(ctx[1],b.Task(question,"",""),prompt,tool,
                                     current=current,candidates=cards)
                save(name,dict(number=b.choose(len(cards),args),tokens=tokens))
            result = get(name)
            require(set(result)=={"number","tokens"} and type(result["tokens"]) is int and result["tokens"]>0)
            policy.resolve(current,len(cards),result["number"])
            self.data[name] = result
        return self.data[name]["number"]


def decide(calls, ctx, route, question, cards, current, target, diagnostic):
    site, model, j, key = ctx
    require(current is None or type(current) is int and 1<=current<=len(cards))
    require(target is None or type(target) is int and 1<=target<=len(cards))
    reason = policy.warning(question,cards[current-1]) if current else None
    run_control = bool(current and not reason and diagnostic)
    picks = {}
    if reason or run_control:
        modes = ["neutral","warning"] if reason else ["neutral"]
        if j==2:
            modes.reverse()
        for mode in modes:
            picks[mode] = calls.choose(ctx,question,cards,current,mode,reason)
    def choice(mode):
        return policy.resolve(current,len(cards),picks[mode]) if reason else current
    return dict(site=site,model=model,repeat=j,key=key,route=route,
                current=current,target=target,size=len(cards),warning=reason,
                neutral=choice("neutral"), warned=choice("warning"),
                neutralInvalid=bool(reason and picks["neutral"] is None),
                warnedInvalid=bool(reason and picks["warning"] is None),
                control=run_control, controlInvalid=run_control and picks["neutral"] is None,
                controlPick=picks.get("neutral") if run_control else None)


def native(row, indexed, files):
    task = q.TASKS[row["key"]]
    end = row["history"][-1]
    ids = end["ids"]
    cards = prior.sc.reader.cards(ids,indexed,files)
    current = end["choice"] if row["selected"] else None
    if current:
        require(end["verdict"]=="accepted" and ids[current-1]==row["selected"])
    target = ids.index(task.key)+1 if task.key in ids else None
    return task.question,cards,current,target


def seal():
    files = [__file__, panel.__file__, reader.__file__, policy.__file__, policy.previous.__file__]
    return dict(code=[b.snap.digest(Path(f).read_bytes()) for f in files],
                inputs=status.seal(), closed=status.get("closed"))


def collect(live=False):
    entries,files,keys = q.verified(live)
    pin = seal()
    answers,_,_ = status.collect()
    source,_,_ = prior.collect()
    rows = {(r["site"],r["model"],r["repeat"],r["key"],r["arm"]):r
            for r in source if r["arm"] in ("broad","rescue") and r["prompt"]=="original"}
    require(len(rows)==512 and len(answers)==256)
    indexed = q.base.t.old.policy.descriptions(entries,files)
    replay = status.Calls(False)
    notices = [reader.assess(rows[(r["site"],r["model"],r["repeat"],r["key"],"rescue")],
                             r,entries,files,keys,replay) for r in answers]
    native_rows, probes = [], []
    controls = Counter()
    if live:
        require(ROOT.resolve()==ROOT)
        ROOT.parent.mkdir(mode=0o700)
        ROOT.mkdir(mode=0o700)
        save("plan",pin)
    require(pin==get("plan"))
    calls = Calls(live)
    for i, row in enumerate(answers,1):
        ctx = tuple(row[k] for k in ("site","model","repeat","key"))
        for arm in ("rescue","broad"):
            group = ctx[:3]+(arm,)
            args = native(rows[ctx+(arm,)],indexed,files)
            trial = decide(calls,ctx,arm,*args,row["kind"]!=b.ABSENT and controls[group]<4)
            controls[group]+=trial["control"]
            native_rows.append(trial)
        if live and not i%64:
            print(i,"native starts,",len(calls.data),"calls",flush=True)
    jobs = [(m,k) for m in b.MODELS for k in panel.CASES]
    random.Random(21122232).shuffle(jobs)
    for j in (1,2):
        for m,k in jobs if j==1 else reversed(jobs):
            args = panel.challenge(k,j)
            probes.append(decide(calls,("local",m,j,k),"challenge",*args,True))
        if live:
            print("challenge",j,len(calls.data),"calls",flush=True)
    require(len(native_rows)==512 and len(probes)==80 and seal()==pin)
    require(len(calls.data)<=1184)
    result = dict(inputs=pin,calls=digest(calls.data),results=digest([notices,native_rows,probes]))
    if live:
        q.verified(True)
        save("closed",result)
    require(result==get("closed"))
    require({path.name for path in ROOT.iterdir()}==
            {"plan.json","closed.json"} | {name+".json" for name in calls.data})
    return notices,native_rows,probes,calls.data


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("score","verify"))
    a,n,p,c=collect(parser.parse_args().step=="score")
    print(len(a),"availability paths,",len(n),"native routes,",len(p),"challenge paths,",len(c),"calls")

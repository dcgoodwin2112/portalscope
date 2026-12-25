"""Separate the initial tool path and answer from later, assisted completion."""
from .payment_sequence import events


def observe(row):
    # A result from turn n reaches the model in request n+1, even when
    # that request produces a rejected tool name or an early answer.
    history = events(row)
    grade = row["first"]
    evidence = row["evidence"]
    offered,selected = row.get("offered"),row.get("selected")
    if history:
        turn,_,event = history[0]
        grade = event.get("grade")  # A rejected call carries no answer.
        earlier = [s for s in row["steps"] if s["turn"]<turn]
        sent = {s["action"] for s in earlier if s["sent"]}
        evidence = bool(sent & {"halves","rows"})
        offered = "menu" in sent
        selected = any(s["action"]=="halves" for s in earlier)
    continued = bool(row.get("stop") and row["stop"]["sent"])
    reminded = bool(row.get("recovery") and row["recovery"]["sent"])
    route = ("both" if continued and reminded else "continuation" if continued else
             "reminder" if reminded else "format" if row["sent"] else "direct")
    return dict(evidence=evidence,offered=offered,selected=selected,
                facts=grade and grade["facts"],compliant=grade and grade["compliant"],
                incomplete=grade is None or grade["incomplete"],
                supported=bool(evidence and grade and grade["correct"]),
                final=row["evidence"] and row["final"]["correct"],route=route,
                assisted=route!="direct" and row["evidence"] and row["final"]["correct"])


def summary(rows, pending=0):
    observations = list(map(observe,rows))
    def count(key, value=True):
        return sum(x[key] is value for x in observations)
    routes = {k:sum(x["final"] and x["route"]==k for x in observations)
              for k in ("direct","format","continuation","reminder","both")}
    return dict(starts=len(rows)+pending,pending=pending,evidence=count("evidence"),
                offered=count("offered") if not count("offered",None) else None,
                selected=count("selected") if not count("selected",None) else None,
                facts=count("facts"),wrong=count("facts",False),unknown=count("facts",None)+pending,
                supportedFacts=sum(x["evidence"] and x["facts"] is True for x in observations),
                compliant=count("compliant"),incomplete=count("incomplete")+pending,
                supported=count("supported"),assisted=count("final")-routes["direct"],final=count("final"),
                lost=sum(x["supported"] and not x["final"] for x in observations),routes=routes)


def describe(v):
    r = v["routes"]
    return (f'{v["starts"]} starts · {v["evidence"]} received evidence independently · '
            f'{v["facts"]} correct counts ({v["supportedFacts"]} with evidence) · '
            f'{v["wrong"]} wrong · {v["unknown"]} unknown · {v["compliant"]} valid JSON · '
            f'{v["supported"]} correct JSON with evidence before follow-ups · '
            f'{v["assisted"]} successful with assistance · {v["final"]} final successes with evidence. '
            f'Final successes by path · {r["direct"]} direct · {r["format"]} format only · '
            f'{r["continuation"]} continuation · {r["reminder"]} reminder · {r["both"]} both messages.')


def changes(left,right):
    """Pair all recorded starts by identity. Missing and ungradable are distinct."""
    common = left.keys() & right.keys()
    change = dict(starts=len(common),beforeOnly=len(left)-len(common),afterOnly=len(right)-len(common))
    for measure in ("evidence","supported","final","facts","compliant","offered","selected","assisted"):
        pairs = [(left[k][measure] is True,right[k][measure] is True) for k in common]
        change[measure] = dict(before=sum(x for x,y in pairs),after=sum(y for x,y in pairs),
                               gained=sum(y and not x for x,y in pairs),lost=sum(x and not y for x,y in pairs))
    return change


def compare(left,right):
    result = changes(left,right)
    def cohort(d,m,s):
        return {k:v for k,v in d.items() if k[:2]==(m,s)}
    result["cohorts"] = [dict(model=m,site=s,**changes(cohort(left,m,s),cohort(right,m,s)))
                         for m,s in sorted({k[:2] for k in left.keys() | right.keys()})]
    return result


def comparison_lines(change,labels,*,placement=False):
    lines = ["## Documentation placement comparison" if placement else "## Published metadata comparison",
             f'{change["starts"]} shared recorded starts including errors · {change["beforeOnly"]} baseline only · '
             f'{change["afterOnly"]} current only. Each pair uses the same model, portal, file, round and policy. '
             "Gains and losses refer to separate conversations."]
    for x in [change,*change["cohorts"]]:
        title = labels[x["model"]]+" · "+x["site"].upper() if x is not change else "All profiles compared"
        lines.append(f'- {title} · {x["starts"]} pairs · '+ " · ".join(
            f'{label} {x[k]["before"]} → {x[k]["after"]} ({x[k]["gained"]} gained, {x[k]["lost"]} lost)'
            for k,label in (("evidence","Independent evidence"),("facts","Correct counts"),("compliant","Valid JSON"),
                            ("supported","First-pass success"),("assisted","Assisted success"),("final","Final success with evidence"))))
    return lines

"""Fictional paired tables. Column names are the only change to each published CSV."""
from tools import transfer_cases as prior

b, require = prior.b, prior.require
# Subject, dimension, requested groups, values, and optional incomplete third group.
SERIES = (
    ("Vertigo recurrence", "Payer", "Public", "Private", "8.3", "11.6"),
    ("Tremor relief", "Payer", "Private", "Public", "28.4", "31.9"),
    ("Stroke rehabilitation", "Region", "North", "East", "52.4", "0"),
    ("Dental follow-up", "Age group", "18-29", "30-49", "71.3", "67.5"),
    ("Asthma control", "Hospital size", "Small", "Large", "54.8", "49.1"),
    ("Hearing screening", "Payer", "Medicare", "Medicaid", "81.6", "89.2"),
    ("Ankle recovery", "Region", "West", "South", "43.7", "39.4"),
    ("Cataract referral", "Age group", "50-64", "65-79", "21.6", "19.2"),
)
INCOMPLETE = (("South", "cell"), ("50-64", "past"), ("Medium", "absent"), ("Commercial", "cell"))
# One-based references after filtering. Each position is independent of column order.
POSITIONS = ((2,4), (3,1), (4,2), (1,3), (2,1), (4,3), (3,4), (1,2))
ORDER = ((0,1,2,3,4,5), (1,3,2,0,4,5), (3,0,1,4,5,2), (2,0,4,5,3,1))


def table(i, named):
    name, dim, a, z, x, y = SERIES[i]
    field = name + " rate" if named else "Score"
    columns = ["Measure Name", dim, field, "Benchmark", "Start Date", "End Date"]
    def record(group, value, benchmark, year="2025"):
        return [name, group, value, benchmark, "01/01/"+year, "12/31/"+year]
    records = [record(a,x,"36.1"), record(z,y,"41.3"),
               record("Overall","34.2","37.1"), record(a,"44.4","42.7","2024")]
    left, right = POSITIONS[i]
    other = iter(records[2:])
    rows = [records[0] if j == left else records[1] if j == right else next(other) for j in range(1,5)]
    if 2 <= i < 6:
        group, kind = INCOMPLETE[i-2]
        if kind == "cell":
            rows.append(record(group,"Not Available","39.5"))
        if kind == "past":
            rows.append(record(group,"33.3","32.1","2024"))
    if i == 1:
        columns.insert(0,"State")
        rows = [["MI",name,a,"24.6","28.5","01/01/2025","12/31/2025"]] + [["OH",*r] for r in rows]
        order = (0,2,4,3,1,5,6)
    else:
        order = ORDER[i%4]
    def reorder(row):
        return [row[k] for k in order]
    return prior.table(reorder(columns), [reorder(r) for r in rows])


def cases():
    tasks, cards, files, truth = {}, {}, {}, {}
    for i,(name,dim,a,z,x,y) in enumerate(SERIES):
        state = "OH" if i == 1 else ""
        scope = "Ohio (OH)" if state else "national"
        title = name+" rates by "+dim.lower()
        desc = f"Annual {name.lower()} rates and benchmarks by {dim.lower()} for 2024 and 2025."
        left, right = POSITIONS[i]
        for named in (False,True):
            k = f"ps26-{600+2*i+named:04}"
            cards[k] = dict(id=k,title=b.snap.checked_text(title),description=b.snap.checked_text(desc),
                            file=k+".csv",keywords=["simulation"],publisher="PortalScope fictional hospital series",
                            issued="2026-01-10",modified="2026-01-10")
            files[k] = table(i,named)
            rows = b.rows_for(files[k],state)
            field = name+" rate" if named else "Score"
            for label,value,n in ((a,x,left),(z,y,right)):
                r = rows[n-1]
                require(r[dim]==label and r[field]==value and r["Start Date"]=="01/01/2025"
                        and r["End Date"]=="12/31/2025" and r["Benchmark"]!=value)
            for missing in ([False,True] if 2 <= i < 6 else [False]):
                target = INCOMPLETE[i-2][0] if missing else z
                if missing:
                    require(not any(r[dim]==target and r["Start Date"]=="01/01/2025"
                                    and r[field]!="Not Available" for r in rows))
                question = f"For {a} and {target}, report the 2025 {scope} {name.lower()} rate by {dim.lower()}."
                j = (i+6 if missing else i)*2+named
                tasks[j] = b.Task(b.snap.checked_text(question),"",k,state)
                truth[j] = (None,{}) if missing else (field,{a:(x,left),z:(y,right)})
    require(set(tasks)==set(range(24)) and len(files)==len(cards)==16)
    for i in range(0,24,2):
        a,z = tasks[i],tasks[i+1]
        require(a.question==z.question and a.state==z.state)
        require(files[a.key][2]==files[z.key][2])
        require(sum(x!=y for x,y in zip(files[a.key][1],files[z.key][1],strict=True))==1)
    return tasks,cards,files,truth

"""Sixteen paired local inputs and independently specified references."""
from tools import column_cases as dental, transfer_cases as prior

b, require = prior.b, prior.require
# Measure, competitor, dimension, groups, complete-case decimals, negative intervention.
SUBJECTS = (
    ("Vaccination uptake","Vaccination eligibility","Region","West","North","72.3","81.6","cell"),
    ("Diabetes follow-up","Diabetes screening","Payer","Public","Private","0","31.8","year"),
    ("Cardiac recovery","Cardiac readmission","Age group","35-49","50-64","48.7","58.4","measure"),
    ("Hearing referral","Hearing improvement","Hospital size","Small","Large","21.5","19.2","group"),
    ("Asthma screening","Asthma control","Region","East","South","67.3","64.9","cell"),
    ("Kidney monitoring","Kidney testing","Payer","Medicaid","Commercial","36.7","0","partial"),
    ("Wound closure","Wound infection","Age group","18-39","40-59","93.4","87.1","measure"),
)
# Original question order for each new table, with two distractors and an older year.
ORDERS = ((2,0,4,1,3), (1,3,2,4,0), (3,0,1,2,4), (0,2,4,3,1),
          (4,1,0,3,2), (3,2,1,0,4), (0,4,3,1,2))
POSITIONS = ((2,4),(5,1),(2,3),(1,5),(3,2),(4,3),(1,4))
KINDS = ("year",) + tuple(x[-1] for x in SUBJECTS)


def fresh(i, missing):
    name, other, dim, a, z, x, y, kind = SUBJECTS[i]
    fields = ["Measure Name",dim,"Observed rate","Benchmark","Start Date","End Date"]

    def record(metric, label, value, benchmark, year="2025"):
        return [metric,label,value,benchmark,"01/01/"+year,"12/31/"+year]

    data = [record(name,a,x,"52.1"), record(name,z,y,"55.6"),
            record(other,a,"Not Available","34.9"), record(other,z,"77.1","60.2"),
            record(name,z,"42.8","51.7","2024")]
    if missing:
        # Alter only one cell. Keep the distractors, schema, wording and metadata fixed.
        column, change = {"cell":(2,"Not Available"),"year":(5,"12/31/2026"),
                          "measure":(0,other),"group":(1,"Overall"),"partial":(4,"02/01/2025")}[kind]
        data[1][column] = change
    order = ((0,1,2,3,4,5),(1,3,0,2,5,4),(3,1,4,5,2,0))[i%3]
    columns = [fields[c] for c in order]
    table = prior.table(columns,[[data[n][c] for c in order] for n in ORDERS[i]])
    wording = ("report the 2025 national "+name.lower()+" rate",
               "what was the national rate of "+name.lower()+" in 2025",
               "give the observed 2025 national "+name.lower()+" rate")[i%3]
    question = f"For {a} and {z}, {wording} by {dim.lower()}?"
    left,right = POSITIONS[i]
    truth = None,{}
    if not missing:
        truth = "Observed rate",{a:(x,left),z:(y,right)}
    return (name+" and "+other.lower()+" by "+dim.lower(),
            "National observed rates and benchmarks by "+dim.lower()+" across reporting periods.",
            table,question,truth)


def cases():
    old, entries, tables, answers = dental.cases()
    tasks, cards, files, keys = {}, {}, {}, {}
    for n in range(16):
        i, missing = n%8, n>=8
        if not i:
            idx = 19 if missing else 7
            orig = old[idx]
            card = entries[orig.key]
            title,desc = card["title"],card["description"]
            table,question,truth = tables[orig.key],orig.question,answers[idx]
        else:
            title,desc,table,question,truth = fresh(i-1,missing)
        k = f"ps26-{700+n:04}"
        cards[k] = dict(id=k,title=b.snap.checked_text(title),description=b.snap.checked_text(desc),
                        file=k+".csv",keywords=["simulation"],publisher="PortalScope fictional hospital series",
                        issued="2026-01-10",modified="2026-01-10")
        files[k] = table
        tasks[n] = b.Task(b.snap.checked_text(question),"",k)
        keys[n] = truth
        if not missing:
            field,pairs = truth
            rows = b.rows_for(table,"")
            for group,(value,position) in pairs.items():
                row = rows[position-1]
                require(group in row.values() and group in question and row[field]==value and
                        row["Measure Name"].lower() in question and row["Start Date"]=="01/01/2025"
                        and row["End Date"]=="12/31/2025")
    require(len(files)==len(cards)==len(tasks)==len(keys)==16)
    return tasks,cards,files,keys

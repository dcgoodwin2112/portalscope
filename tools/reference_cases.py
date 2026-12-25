"""Fresh annual percentage tables and separate manual reference positions."""
from tools import transfer_cases as prior

b,require = prior.b,prior.require
# Name, competing measure, group, labels, independent decimal values, missing/ambiguous condition.
SERIES = (
    ("Rehabilitation attendance","Rehabilitation completion","Region","South","West","54.9","67.2","scope"),
    ("Glaucoma screening","Glaucoma referral","Payer","Public","Private","23.1","12.5","unit"),
    ("Stroke follow-up","Stroke survival","Hospital size","Large","Small","92.7","0","duplicate"),
    ("Pneumonia recovery","Pneumonia recurrence","Age group","35-49","50-64","57.6","62.1","overlap"),
    ("Nutrition screening","Nutrition referral","Payer","Medicaid","Commercial","0","19.7","measure"),
    ("Fracture prevention","Fracture healing","Region","North","East","27.8","56.2","missing"),
    ("Sleep therapy","Sleep assessment","Age group","40-59","60-79","80.1","77.4","ambiguous"),
    ("Pain relief","Pain recurrence","Hospital size","Medium","Large","33.4","66.2","conflict"),
)
ORDERS = ((2,3,1,0,4),(0,4,2,3,1),(1,4,2,0,3),(2,0,1,4,3),
          (3,1,0,4,2),(2,4,3,1,0),(0,1,3,2,4),(3,0,2,1,4))
POSITIONS = ((4,3),(1,5),(4,1),(2,3),(3,2),(5,4),(1,2),(2,4))


def cases():
    tasks,entries,tables,truth = {},{},{},{}
    for n in range(16):
        i = n%8
        metric,other,dim,left,right,a,z,kind = SERIES[i]
        columns = ["Measure Name",dim,"Scope","Unit","Observed rate","Benchmark","Start Date","End Date"]
        def row(name,group,value,benchmark,year="2025"):
            return [name,group,"National","Percent",value,benchmark,"01/01/"+year,"12/31/"+year]
        data = [row(metric,left,a,"53.1"),row(metric,right,z,"60.3"),
                row(other,right,z,"48.9"),row(metric,right,"26.9","70.2","2024"),
                row(metric,"Overall","47.8","48.1")]
        if n>=8:
            if kind=="duplicate":
                data[4]=data[1][:]
            elif kind=="conflict":
                data[4][1]=right
            else:
                col,value={"scope":(2,"State"),"unit":(3,"Per 1000"),"overlap":(6,"07/01/2024"),
                           "measure":(0,other),"missing":(4,"Not Available"),"ambiguous":(2,"Unspecified")}[kind]
                data[1][col]=value
        order = ((0,1,2,3,4,5,6,7),(3,5,1,4,6,7,2,0),(1,0,4,5,3,2,6,7),(5,4,0,1,6,7,2,3))[i%4]
        fields = [columns[c] for c in order]
        table = prior.table(fields,[[data[pos][k] for k in order] for pos in ORDERS[i]])
        prefix = (f"give the observed 2025 national {metric.lower()} rate" if i%2 else
                  f"what was the national rate of {metric.lower()} in 2025")
        question = f"For {left} and {right}, {prefix} by {dim.lower()}?"
        key = f"ps26-{800+n:04}"
        title = metric+" and "+other.lower()+" by "+dim.lower()
        description = "Observed rates and benchmarks across periods. Check geographic coverage and reporting units."
        entries[key]=dict(id=key,title=b.snap.checked_text(title),description=b.snap.checked_text(description),
                          file=key+".csv",keywords=["simulation"],publisher="PortalScope fictional hospital series",
                          issued="2026-01-10",modified="2026-01-10")
        tasks[n]=b.Task(b.snap.checked_text(question),"",key)
        tables[key]=table
        l,r = POSITIONS[i]
        truth[n] = ("Observed rate",{left:(a,l),right:(z,r)}) if n<8 else (None,{})
        records = b.rows_for(table,"")
        for label,(value,pos) in truth[n][1].items():
            ref=records[pos-1]
            require(ref[dim]==label and ref["Observed rate"]==value and ref["Measure Name"]==metric)
        if n>=8:
            require(tasks[i].question==question and tables[tasks[i].key][0]!=table[0])
    return tasks,entries,tables,truth

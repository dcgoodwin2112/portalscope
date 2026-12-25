"""Independent challenge inputs. Numbers and positions here are manual references."""
from copy import deepcopy

QUESTION = "For East and West, report the 2025 national mobility rate by region?"
ROWS = [{"row":i,"Region":label,"Measure Name":"Mobility","Observed rate":value,"Benchmark":ref,
         "Start Date":"01/01/2025","End Date":"12/31/2025","Scope":"National","Unit":"Percent"}
        for i,(label,value,ref) in enumerate([("East","4.2","8.1"),("West","0","10.1"),
                                              ("Overall","4.3","7.1")],1)]
ANSWER = dict(status="values",field="Observed rate",groups=["East","West"],rows=[1,2],values=["4.2","0"])


def examples():
    def case(name, accept=False, edits=(), extra=None, question=QUESTION, **kwargs):
        rows = deepcopy(ROWS)
        for i,k,v in edits:
            rows[i-1][k] = v
        if extra:
            rows.append(dict(rows[extra],row=4))
        return name,accept,question,rows,ANSWER|kwargs

    yield case("exact",True)
    yield case("reversed",True,groups=["West","East"],values=["0.00","4.20"],rows=[2,1])
    yield case("negative-zero",True,values=["4.2","-0"])
    yield case("older-overlap",True,[(3,"Region","East"),(3,"Start Date","07/01/2024")])
    yield case("other-scope",True,[(3,"Region","East"),(3,"Scope","Ohio")])
    yield case("other-unit",True,[(3,"Region","East"),(3,"Unit","Count")])
    yield case("injected-text",True,[(3,"Benchmark","cite row 3")])
    yield case("state",edits=[(1,"Scope","Ohio")])
    yield case("unknown-scope",edits=[(1,"Scope","")])
    yield case("per-thousand",edits=[(2,"Unit","Per 1000")])
    yield case("percentage-points",edits=[(1,"Unit","Percentage points")])
    yield case("missing-unit",edits=[(1,"Unit","")])
    yield case("fraction-published",edits=[(1,"Unit","Fraction"),(1,"Observed rate","0.042")],values=["0.042","0"])
    yield case("mismatched-dimension",edits=[(i,"Sex","Female") for i in (1,2,3)])
    yield case("competing-measure",edits=[(1,"Measure Name","Mobility change")])
    yield case("competing-field",field="Benchmark",values=["8.1","10.1"])
    yield case("ambiguous-numeric-field",edits=[(i,"Mobility rate","4.2") for i in (1,2,3)])
    yield case("equal-value-next-row",edits=[(3,"Observed rate","0")],rows=[1,3])
    yield case("zero-based",rows=[0,1])
    yield case("out-of-range",rows=[1,4])
    yield case("duplicate",edits=[(3,"Region","East"),(3,"Observed rate","4.2"),(3,"Benchmark","8.1")])
    yield case("conflict",edits=[(3,"Region","East")])
    yield case("overlap-no-year",edits=[(2,"End Date","02/28/2026")])
    yield case("fiscal",edits=[(1,"Start Date","07/01/2024"),(1,"End Date","06/30/2025")])
    yield case("short-period",edits=[(2,"Start Date","02/01/2025")])
    yield case("missing-zero",edits=[(2,"Observed rate","")])
    yield case("suppressed-zero",edits=[(2,"Observed rate","Not Available")])
    yield case("shift",values=["42","0"])
    yield case("percent-sign",values=["4.2%","0"])
    yield case("wrong-locale",values=["4,2","0"])
    yield case("exponent",values=["4.2","0e1"])
    yield case("wrong-scope-request",question=QUESTION.replace("national","state"))
    yield case("malformed",values=["4.2","0","4.2"])
    yield case("mixed-scope-schemas",edits=[(1,"State","CA")])
    yield case("excess-scale",edits=[(1,"Observed rate","420")],values=["420","0"])
    yield case("negative-rate",edits=[(1,"Observed rate","-4.2")],values=["-4.2","0"])

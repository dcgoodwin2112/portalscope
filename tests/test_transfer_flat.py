import json
from unittest import TestCase

from opendata_agent_check.aggregates import EvidenceError
from tools import transfer_flat as f


def roundtrip(raw):
    call = dict(id="test", type="function", function=dict(name="report", arguments=raw))
    doc = dict(choices=[dict(finish_reason="tool_calls", message=dict(content=None, tool_calls=[call]))])
    return object.__new__(f.b.api.Model)._reply(doc)[1][0].arguments


class FlatTransfer(TestCase):
    def setUp(self):
        t,e,tables,_ = f.lab.lab.cases.cases()
        self.rows = f.b.rows_for(tables[t[1].key], "OH")
        self.args = dict(status="values", groups=["Lake","Summit"], values=["14.8","0"],
                         rows=[5,3], field="Score")
        self.key = f.lab.lab.cases.PAIRS[1]

    def grade(self, **kw):
        raw = json.dumps(self.args | kw)
        return f.reader.grade(f.normalize(roundtrip(raw),self.rows), self.key)

    def test_real_adapter(self):
        nested = dict(status="values", items=[dict(group=k,value=v,field="Score",row=n)
                                              for k,(v,n) in self.key.items()])
        self.assertIsNone(roundtrip(json.dumps(nested)))
        self.assertTrue(self.grade()["supported"])
        for key in f.lab.lab.cases.PAIRS:
            args = dict(status="values", groups=list(key), values=[x[0] for x in key.values()],
                        field="Score",rows=[x[1] for x in key.values()])
            self.assertEqual(roundtrip(json.dumps(args)),args)
        raw = json.dumps(self.args)
        self.assertEqual(roundtrip(raw.ljust(256)),self.args)
        self.assertIsNone(roundtrip(raw.ljust(257)))
        self.assertIsNone(roundtrip(raw[:-1]+', "field":"Score"}'))

    def test_arrays(self):
        for bad in (dict(rows=[3]),dict(groups=["Lake"]),dict(rows=[True,3]),dict(rows=[0,3]),
                    dict(rows=[999,3]),dict(values=["14.8","0%"]),dict(values=[14.8,"0"]),
                    dict(extra=1),dict(rows=None),dict(rows=[5,3,1]),dict(groups="Lake")):
            result = self.grade(**bad)
            self.assertFalse(result["supported"])
            self.assertTrue(result["invalid"])
            self.assertTrue(result["number"])
        for bad in (dict(rows=[3,5]),dict(rows=[3,3]),dict(field="Rate")):
            result = self.grade(**bad)
            self.assertTrue(result["factual"])
            self.assertFalse(result["supported"])
            self.assertFalse(result["invalid"])
        self.assertTrue(self.grade(groups=["Summit","Lake"],rows=[3,5],values=["0","14.8"])["supported"])
        self.assertFalse(self.grade(values=["0","14.8"])["factual"])
        self.assertTrue(f.normalize(None,self.rows)["status"]=="invalid")
        empty = dict(status="unavailable",groups=[],rows=[],values=[])
        self.assertTrue(self.grade(status="unavailable", field="")["invalid"])
        self.assertTrue(self.grade(groups=[{},"Lake"])["invalid"])
        self.assertTrue(self.grade(status=[])["invalid"])
        self.assertTrue(self.grade(**empty)["invalid"])
        self.assertEqual(self.grade(**empty,field="")["status"],"unavailable")

    def test_replay(self):
        archive = {"select-"+f.q.digest([0]):dict(value=1,tokens=2), "report-abc":dict(value=1,tokens=2)}
        matched = f.Matched(archive,False)
        self.assertEqual(matched.use("select",[0],None),1)
        self.assertEqual(matched.used,matched.saved.keys())
        self.assertEqual(len(matched.saved),1)
        with self.assertRaises(EvidenceError):
            matched.use("select",[1],None)
        with self.assertRaises(EvidenceError):
            matched.use("report",["wrong",f.TOOL],None)
        with self.assertRaises(EvidenceError):
            f.same_paths([],[])

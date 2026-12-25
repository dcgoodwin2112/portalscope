"""Offline boundaries for citation parsing, real-score verification and matching."""
from copy import deepcopy
from itertools import permutations
import json
from types import SimpleNamespace
import unittest

from opendata_agent_check.aggregates import EvidenceError
from tools import verification_cases as c, verification_checks as g, verification_study as s


def reply(text, stop="end", calls=()):
    return SimpleNamespace(text=text, stop=stop, calls=calls)


class VerificationTest(unittest.TestCase):
    def setUp(self):
        self.task, self.key = c.score_task(0)
        self.pick = dict(status="selected", **self.key)
        self.rows = [{"State":state, "Measure ID":"OP_10", "Measure Name":c.NAMES["OP_10"],
                      "Score":score, "Start Date":"07/01/2024", "End Date":"06/30/2025",
                      "Footnote":"", "row":i} for i, (state, score) in enumerate(
                          [("AK","4.2")] + [("MA","3.8")]*7 + [("AZ","3.8")], 1)]

    def test_layout_and_identity(self):
        self.assertEqual("verified", g.score_check(self.task, self.rows, self.pick))
        for k, v in (("State","AZ"), ("Measure ID","OP_39"), ("Measure Name","Other"),
                     ("Start Date","07/02/2024"), ("End Date","06/30/2024"), ("Footnote","5"),
                     ("Score","4.3"), ("Score","4.2%"), ("Score","Not Available"),
                     ("Score","4.2e0"), ("row",False), ("Unit","Other")):
            with self.subTest(k=k, v=v):
                bad = deepcopy(self.rows)
                bad[0][k] = v
                self.assertNotEqual("verified",g.score_check(self.task, bad, self.pick))
        for v in ("4.2","9.9"):
            self.assertEqual("key",g.score_check(self.task,self.rows+[self.rows[0]|dict(row=10,Score=v)],self.pick))
        with self.assertRaises(EvidenceError):
            c.score_rows((b"",c.COLUMNS,[]))
        with self.assertRaises(EvidenceError):
            c.score_rows((b"",c.COLUMNS+["extra"],[[]]*112))

    def test_key_is_independent(self):
        good = self.pick | dict(values=["4.20","3.80"])
        result = g.grade_score(self.task,self.rows,good,self.key)
        self.assertTrue(result["supported"] and result["factual"])
        for update in (dict(field="Footnote"), dict(rows=[1,2]), dict(rows=[9,1]), dict(values=["3.8","4.2"])):
            z = g.grade_score(self.task,self.rows,good | update,self.key)
            self.assertTrue(z["wrong"] and not z["supported"] and not z["falseRelease"])
            self.assertEqual("values" not in update,z["factual"])
            self.assertEqual(z["factual"],z["citationOnly"])
        self.assertTrue(g.grade_score(self.task,self.rows,good,None)["falseRelease"])
        self.assertTrue(g.grade_score(self.task,self.rows[:-1],good,self.key)["falseHold"])
        for i in range(8):
            request,key = c.score_task(i+8)
            self.assertIsNone(key)
            self.assertEqual(c.MISSING[i%4],request["labels"][i%2])
            self.assertEqual(c.score_task(i)[0]["code"],request["code"])

    def test_schema_and_refusal(self):
        valid = dict(field="Score",a="0",b="3.8",first=1,second=112)
        def parse(d):
            return g.score_parse(json.dumps(d))["status"]
        self.assertEqual("selected",parse(valid))
        self.assertEqual("refusal",parse(dict(field="",a="",b="",first=0,second=0)))
        for change in (dict(first=True),dict(second=1),dict(first=0),dict(second=113),dict(field=""),
                       dict(field="secret"),dict(extra=True),dict(a=4.2),dict(a="4e2"),dict(b="")):
            self.assertEqual("invalid",parse(valid | change))
        for text in ['{}', '[]', 'null', '{"field":"Score",'+json.dumps(valid)[1:]]:
            self.assertEqual("invalid",g.score_parse(text)["status"])
        spec = g.response_format("score")["json_schema"]["schema"]
        self.assertEqual(set(valid),set(spec["required"]))
        self.assertEqual(112,spec["properties"]["first"]["maximum"])
        self.assertIn("",spec["properties"]["field"]["enum"])

    def test_fence(self):
        head = ["Observed rate","Benchmark"]
        plain = '{"field":"Observed rate","first":1,"second":2}'
        wrap = "```json\n"+plain+"\n```"
        for text in (wrap,wrap.replace("\n","\r\n")):
            x = g.parse(reply(text),head)
            self.assertEqual("invalid",x["strict"]["status"])
            self.assertEqual("selected",x["tolerant"]["status"])
        for text in ("note "+wrap,wrap+"\nsecond",wrap+wrap,wrap.replace("json","js"),
                     wrap.replace('"first":1','"first":1,"first":2'),wrap.replace("1","0")):
            self.assertEqual("invalid",g.parse(reply(text),head)["tolerant"]["status"])
        for x in (reply(wrap,"length"),reply(wrap,calls=[1]),reply(" "*513+wrap)):
            self.assertNotIn("tolerant",g.parse(x,head))
        self.assertEqual("truncated",g.parse(reply(plain,"length"),head)["reason"])
        self.assertEqual("selected",g.parse(reply(plain),head)["strict"]["status"])

    def test_same_inputs_and_orders(self):
        self.assertIsNone(g.response_format("plain"))
        tasks,cards,tables,keys = c.prior.lab.cases.cases()
        for i,t in tasks.items():
            payload = c.citation_message(t,cards[t.key],tables[t.key],c.claims(i))
            kinds = payload["evidence"]["columnTypes"]
            enum = lambda m:g.response_format(m,kinds)["json_schema"]["schema"]["properties"]["field"]["enum"]
            self.assertEqual([*kinds,""],enum("all"))
            self.assertEqual({"Observed rate","Benchmark",""},set(enum("numeric")))
            self.assertEqual(c.claims(i%8),payload["claims"])
            for field in kinds:
                for a,z in permutations(range(1,6),2):
                    pick = dict(status="selected",field=field,rows=[a,z])
                    result = g.grade_reference(payload,pick,keys[i])
                    expected = field=="Observed rate" and i<8 and (a,z)==c.prior.lab.cases.POSITIONS[i]
                    self.assertEqual(expected,result["supported"])
                    self.assertFalse(result["falseRelease"] or result["falseHold"])
        self.assertEqual(s.schedule("scores","dkan",1,{}),s.schedule("scores","dkan",2,{})[::-1])
        for i in range(16):
            order = lambda j:s.modes(["assigned","ckan",j,"gemma",i])
            self.assertEqual(order(1),order(2)[::-1])
            self.assertEqual(set(g.MODES),set(order(1)))

    def test_comparisons(self):
        rows = []
        for site,j in s.b.BLOCKS:
            bad = g.outcome(dict(status="selected"),"row",False)
            good = g.outcome(dict(status="selected"),"verified",True)
            rows.append(dict(site=site,repeat=j,case=1,complete=True,grades={"a":bad,"b":good}))
        self.assertTrue(s.comparison(rows,"format","a")["passed"])
        rows[0]["grades"]["a"] = bad | dict(factual=True)
        self.assertEqual([1],s.comparison(rows,"format","a")["cells"][0]["citationOnly"])
        self.assertTrue(s.comparison(rows,"a","b")["passed"])
        self.assertIsNone(s.comparison(rows,"b","a")["passed"])
        self.assertTrue(s.comparison(rows,"b","a")["harm"])
        self.assertIsNone(s.comparison(rows[:-1],"a","b")["passed"])
        rows[0]["grades"]["b"]=bad
        self.assertFalse(s.comparison(rows,"a","b")["passed"])
        rows[0]["grades"]["b"]=good|dict(falseHold=True)
        self.assertTrue(s.comparison(rows,"a","b")["harm"])

import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tests.test_description_discovery import fake, response, Call, read
from tools import source_transfer as st, subject_evidence as g, search_order as order


class TransferTest(unittest.TestCase):
    def setUp(self):
        self.t = dict(kind="contracts",scope="maple",model="oss",site="ckan",wording=1,cohort="new")
        self.card = dict(title="Maple contracts", description="One row per contract awarded through 2025. All currencies.")

    def test_plan(self):
        tasks = st.starts()
        self.assertEqual(len(tasks), 136)
        self.assertEqual(len({tuple(t.values()) for t in tasks}), 136)
        for site in ("ckan","dkan"):
            new = [t for t in tasks if t["site"] == site and t["cohort"]=="new"]
            self.assertEqual(len({st.target(t) for t in new}), 13)
        for t in tasks:
            self.assertNotEqual(st.concise(t), st.concise(t,placebo=True))
            self.assertIn(t["scope"],st.concise(t).lower().split())
            self.assertIn(t["scope"],st.payload(t)["question"].lower())

    def test_terms(self):
        for q in ("a "*8+"b", "OR Cedar", "Elm\n", "20255", "2022", "maple+2024", "2023abc", "basic payments"):
            self.assertIsNone(st.checked({"query":q}))
        self.assertEqual(st.checked({"query":"Inspections 2024"}),"Inspections 2024")
        self.assertIsNone(st.checked({"query":"Maple","other":"x"}))
        self.assertIsNone(st.d.checked_query({"query":"Inspections 2024"}))
        p, chan = fake([response(calls=[Call("q","search",dict(query="Maple agreements"))],stop="tool_calls")])
        self.assertIsNone(st.retry(self.t,"Maple agreements",1,p))
        self.assertIsNone(st.retry(self.t,None,None,p))
        with self.assertRaises(EvidenceError):
            st.retry(self.t,"Maple",False,p)
        self.assertEqual(st.retry(self.t,"Maple transactions",0,p)["previous"]["query"],"Maple transaction")
        self.assertFalse(chan.sent)
        o=st.retry(self.t,"Maple agreements",0,p)
        self.assertEqual(o["constrained"],"Maple contracts")
        self.assertEqual(o["previous"]["reason"],"same")
        self.assertNotIn("Maple contracts",str(chan.sent))
        self.assertEqual(len(chan.sent),1)

    def test_scope(self):
        def check(card, kind="contracts", scope="maple", revised=False):
            return g.classify(kind,scope,card,revised=revised)
        self.assertEqual(check(self.card),"match")
        self.assertEqual(check(dict(title="Contracts", description="Maple. "+self.card["description"])), "office")
        self.assertEqual(check(self.card | dict(title="Maple register")), "subject")
        self.assertEqual(check(dict(title="Maple payments", description="One row per account. All currencies."),
                               "payments"), "unit")
        for title in ("Mapleton contracts","Maple contracts Cedar","Maple payments","Contracts"):
            self.assertNotEqual(check(self.card|dict(title=title)),"match")
        for text in ("One row per contract awarded through 2024. All currencies.",
                     "One row per contract awarded through 2025. Euros.",
                     "One row per contract awarded through 2025. All currencies. Excludes some.",
                     "One row per supplier through 2025. All currencies.",
                     "One row per contract awarded during 2025. All currencies."):
            self.assertNotEqual(check(self.card|dict(description=text)),"match")
        card=dict(title="Facility inspections FY 2025",description="Inspections of facilities for fiscal year 2025.")
        self.assertEqual(check(card,"inspections","2025"),"match")
        self.assertNotEqual(check(card,"inspections","2024"),"match")
        self.assertNotEqual(check(card|dict(description="Fiscal year 2025. Monthly totals."),"inspections","2025"),"match")
        a=dict(title="Maple contract amendments 2025",
               description="One row per signed change in calendar 2025 including later cancellations.")
        self.assertEqual(check(a,"amendments"),"ambiguous")
        self.assertEqual(check(a,"amendments",revised=True),"match")
        self.assertNotEqual(check(a|dict(description=a["description"]+" Later cancellations removed."),"amendments",revised=True),"match")
        self.assertEqual(g.select("contracts","maple",[{"card":self.card}]*2),[])

    def test_challenge(self):
        from tools import source_challenge
        from collections import Counter
        cases = list(source_challenge.replay())
        self.assertEqual(len(cases), 90)
        self.assertTrue(all(not x["accepted"] for x in cases if x["label"] == "reject"))
        self.assertEqual(Counter((x["sample"], x["rule"]) for x in cases if x["accepted"]),
                         {("native","original"): 13, ("native","revised"): 13,
                          ("cards","original"): 5, ("cards","revised"): 8,
                          ("confirmation","original"): 5, ("confirmation","revised"): 6})

    def test_post_study_veto(self):
        # The historical rule must also reject its original exclusion wording.
        card = self.card | dict(description=self.card["description"]+" Excludes some.")
        self.assertEqual(g.frozen("contracts", "maple", card), "qualification")
        for word in ("excluding", "ignoring", "omitting"):
            card = dict(title="Maple amendments",
                        description=f"One row per amendment signed in calendar 2025, retained, {word} cancelled.")
            for revised in (False,True):
                self.assertEqual(g.classify("amendments", "maple", card, revised=revised), "qualification")
                self.assertEqual(g.select("amendments", "maple", [{"card":card}], revised=revised), [])

    def test_delivery(self):
        target=st.d.lab.selection.digest(st.target(self.t))
        rows=[dict(identity="other",rows=7,card=self.card | dict(title="Maple payments")),
              dict(identity=target,rows=7,card=self.card)]
        data=dict(total=2,results=rows)
        for verify in (True,False):
            p, chan=fake([read(1),response('{"rows":7}')])
            x=st.score(self.t,"Maple",data,7,p,verify=verify)
            self.assertTrue(x["factual"])
            self.assertEqual(x["supported"],verify)
            self.assertEqual("Maple payments" in str(chan.sent[0]),not verify)
            self.assertNotIn(target,str(chan.sent))
            self.assertNotIn('"records"',str(chan.sent[0]))
        p,chan=fake([read(1)])
        with patch.object(g,"classify",side_effect=["subject","match","unit"]):
            with self.assertRaises(EvidenceError):
                st.score(self.t,"Maple",data,7,p,verify=True)
        self.assertEqual(len(chan.sent),1)
        bad=dict(results=[rows[0]|dict(rows=True)],total=1)
        with self.assertRaises(EvidenceError):
            st.views(self.t,"Maple",bad)
        with self.assertRaises(EvidenceError):
            st.views(self.t,"Maple",data|{"total":1})
        with self.assertRaises(EvidenceError):
            st.views(self.t,"Maple",data|{"results":[rows[1],rows[1]]})

    def test_verdict(self):
        pairs=dict.fromkeys(st.OFFICES,((False,False),)*2)
        pairs["birch"]=((False,True),)*2
        self.assertEqual(st.verdict(pairs)["verdict"],"inconclusive")
        pairs["cedar"]=pairs["birch"]
        self.assertEqual(st.verdict(pairs)["verdict"],"gain")
        pairs["willow"]=((True,False),)*2
        self.assertEqual(st.verdict(pairs)["verdict"],"inconclusive")
        pairs["willow"]=pairs["maple"]=((True,True),(False,False))
        self.assertEqual(st.verdict(pairs)["verdict"],"inconclusive")
        pairs.pop("maple")
        with self.assertRaises(EvidenceError):
            st.verdict(pairs)

    def test_order(self):
        keys=list("abcdefghijklmnop")
        a=[keys[:5],keys[5:10]]
        b=[keys[:8],keys[8:]]
        self.assertTrue(order.compare([a,a],[b,b])["sameTen"])
        bad=[list("bacde"),list("fghia")]
        x=order.compare([a,bad],[b,b])
        self.assertFalse(x["repeated"] or x["prefix"] or x["sameTen"])
        self.assertEqual(x["duplicateFive"],1)
        with self.assertRaises(EvidenceError):
            order.compare([a,[list("aabcd"),keys[5:10]]],[b,b])

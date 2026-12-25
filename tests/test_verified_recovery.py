import unittest
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tests.test_description_discovery import fake, response, read, Call
from tools import verified_recovery as v, search_reformulation as sr


class VerifiedRecovery(unittest.TestCase):
    def setUp(self):
        self.task = dict(site="ckan", office=1, model="oss", wording=2)
        self.card = dict(title="Distinct payments Ash",
                         description="Derived snapshot. One payment per transaction. All currencies.")
        self.target = v.d.lab.selection.digest(v.d.native.target("ckan", "ash"))

    def search(self, *positions):
        rows = [dict(identity=self.target if i == 6 else str(i), rows=6,
                     card=self.card if i in positions else self.card | {"title": "Payments Elm"})
                for i in range(1,9)]
        return dict(total=14, results=rows)

    def test_public_evidence(self):
        accepts = lambda card: v.source.eligible("ash", card)
        self.assertTrue(accepts(self.card))
        self.assertTrue(accepts(self.card | {"description":
            "Synthetic snapshot derived from Procurement ledger Ash. One payment per transaction. "
            "Multiple source copies count once. All currencies. Amounts are in whole currency units."}))
        self.assertTrue(accepts(self.card | {"description":"One payment per  transaction.\nAll currencies."}))
        for title in ("Payments Ashford", "Payments", "Non-Ash payments", "Contracts Ash",
                      "Procurement ledger Ash", "Ash payments Elm", "Ash payments Ash"):
            self.assertFalse(accepts(self.card | {"title":title}))
        for text in ("One payment per transaction.", "All currencies.", "One row per contract. All currencies.",
                     "Not guaranteed, e.g. one payment per transaction. All currencies.",
                     "One payment per transaction. All currencies. Excludes EUR."):
            self.assertFalse(accepts(self.card | {"description": text}))
        for extra in ["One row per contract.", "USD subset.", "Duplicates retained.",
                      "Synthetic snapshot derived from Procurement ledger Elm."]:
            self.assertFalse(accepts(self.card | {"description": self.card["description"] + " " + extra}))
        self.assertFalse(accepts(None))

    def test_windows(self):
        views = v.windows(self.task,"payments",self.search(6))
        self.assertEqual(len(views["plain5"]["rows"]),5)
        self.assertEqual(views["checked5"]["rows"],[])
        self.assertEqual([r["identity"] for r in views["progressive"]["rows"]],[self.target])
        self.assertEqual(views["progressive"]["fetched"],13)
        self.assertTrue(views["progressive"]["expanded"])
        self.assertEqual(v.windows(self.task,"payments",self.search())["checked8"]["rows"],[])
        two = v.windows(self.task,"payments",self.search(5,6))
        self.assertEqual(two["checked8"]["rows"],[])
        self.assertTrue(two["progressive"]["conflict"])
        self.assertFalse(two["progressive"]["expanded"])
        self.assertEqual(two["progressive"]["fetched"],5)
        self.assertEqual(len(two["progressive"]["rows"]),1)  # No look-ahead
        amb = v.windows(self.task,"payments",self.search(1,2))["progressive"]
        self.assertFalse(amb["expanded"] or amb["rows"] or amb["conflict"])
        short = self.search()
        short.update(total=5,results=short["results"][:5])
        self.assertFalse(v.windows(self.task,"payments",short)["progressive"]["expanded"])

    def test_delivery(self):
        view = v.windows(self.task,"payments",self.search(6))["checked8"]
        provider, channel = fake([read(1),response('{"rows":6}')])
        with patch.object(v, "verify", wraps=v.verify) as check:
            score = v.continuation(self.task,"payments",view,6,provider,checked=True)
            self.assertEqual(check.call_count,2)
        self.assertTrue(score["supported"])
        self.assertIn("outgoing transfers",str(channel.sent))
        self.assertNotIn("Elm",str(channel.sent))
        self.assertNotIn(self.target,str(channel.sent))
        self.assertNotIn('"records"',str(channel.sent[0]))
        provider, channel = fake([read(1)])
        with patch.object(v, "verify", side_effect=[None, EvidenceError()]):
            with self.assertRaises(EvidenceError):
                v.continuation(self.task,"payments",view,6,provider,checked=True)
        self.assertEqual(len(channel.sent),1)
        view["rows"][0]["identity"] = "wrong"
        provider, _ = fake([read(1),response('{"rows":6}')])
        score = v.continuation(self.task,"payments",view,6,provider,checked=True)
        self.assertTrue(score["factual"] and not score["supported"])
        view["rows"][0]["rows"] = 4
        provider, _ = fake([read(1),response('{"rows":4}')])
        score = v.continuation(self.task,"payments",view,6,provider,checked=True)
        self.assertFalse(score["factual"] or score["supported"])
        view["rows"][0]["card"] = dict(title="Contracts Ash")
        with self.assertRaises(EvidenceError):
            v.continuation(self.task,"payments",view,6,provider,checked=True)

    def test_prefix(self):
        rows = [dict(id="table"+str(i),private=False,state="active",title="t") for i in range(8)]
        doc = lambda items: dict(success=True,result=dict(count=8,results=items))
        v.window_evidence(doc(rows[:5]),doc(rows),"ckan")
        for bad in (rows[1:6],rows[:4],rows[:4]+[rows[4] | {"title": "changed"}]):
            with self.assertRaises(EvidenceError):
                v.window_evidence(doc(bad),doc(rows),"ckan")
        short = doc(rows[:5])
        short["result"]["count"] = True
        with self.assertRaises(EvidenceError):
            v.window_evidence(short,doc(rows),"ckan")
        dk = [dict(identifier=r["id"],title="t") for r in rows]
        v.window_evidence(dict(total="8",results=dk[:5]),dict(total="8",results=dk),"dkan")

    def test_rewrite(self):
        for word,stop,reason in (("ash","tool_calls","unchanged"),("elm","length","length"),
                                 ("ash+","tool_calls","invalid-query"),("payments","tool_calls","changed")):
            provider,channel = fake([response(calls=[Call("s","search",dict(query=word))],stop=stop)])
            result = sr.reformulate(self.task,"Ash",dict(total=0,results=[]),provider,questions=v.QUESTIONS)
            self.assertEqual(result["reason"],reason)
            self.assertIn("outgoing transfers",str(channel.sent))
            if stop=="length":
                self.assertIsNone(result["query"])

    def test_progressive_requests(self):
        for pos, sizes in (([6], [5,8]), ([1], [5]), ([1,2], [5]), ([], [5,8])):
            calls = []
            results = self.search(*pos)
            def fetch(q, size):
                calls.append(size)
                return results | dict(results=results["results"][:size])
            actual = v.progressive(self.task, "payments", fetch)
            self.assertEqual(calls, sizes)
            expected = v.windows(self.task, "payments", results)["progressive"]
            self.assertEqual(actual | {"conflict":False}, expected)
        with self.assertRaises(EvidenceError):
            v.progressive(self.task, "payments", lambda q, size: self.search(6) if size==8
                          else dict(total=14,results=self.search(7)["results"][1:6]))
        with self.assertRaises(EvidenceError):
            v.progressive(self.task, "payments", lambda q, size: self.search(6) if size==8
                          else dict(total=15,results=self.search(6)["results"][:5]))
        calls.clear()
        with self.assertRaises(EvidenceError):
            v.progressive(self.task, "payments+OR", fetch)
        self.assertEqual(calls, [])

    def test_retry_route(self):
        provider, channel = fake([response(calls=[Call("s","search",dict(query="payments"))],stop="tool_calls")])
        first = dict(results=[], total=0)
        self.assertEqual(v.recover(self.task,None,None,provider)["method"],"first")
        self.assertEqual(v.recover(self.task,"transactions",self.search(6),provider)["method"],"first")
        self.assertEqual(v.recover(self.task,"transactions",first,provider)["q2"],"transaction")
        self.assertFalse(channel.sent)
        row = v.recover(self.task,"transfers",first,provider)
        self.assertEqual((row["method"],row["q2"]),("model","payments"))
        self.assertEqual(len(channel.sent),1)

        provider, _ = fake([response(calls=[Call("s","search",dict(query="Ash+"))],stop="tool_calls")])
        failed = v.recover(self.task, "transfers", first, provider)
        self.assertIsNone(failed["q2"])
        self.assertEqual(failed["rewrite"]["reason"], "invalid-query")

    def test_design(self):
        self.assertEqual(len(v.starts()),96)
        self.assertEqual(len({tuple(t.values()) for t in v.starts()}),96)
        data = dict.fromkeys(range(8), ((False,False),)*2)
        decide = lambda: v.contrast(data)["decision"]
        data[0] = ((False,True),)*2
        self.assertEqual(decide(),"inconclusive")
        data[1] = data[0]
        self.assertEqual(decide(),"gain")
        data[2] = ((True,False),)*2
        self.assertEqual(decide(),"inconclusive")
        data[2] = data[3] = ((False,False),(True,True))
        self.assertEqual(decide(),"inconclusive")
        data = dict.fromkeys(range(8), ((True,False),)*2)
        self.assertEqual(decide(),"harm")
        data.pop(4)
        with self.assertRaises(EvidenceError):
            decide()

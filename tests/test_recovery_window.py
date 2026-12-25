"""Offline paired retrieval tests using the actual staged parser."""
import unittest
from itertools import product

from opendata_agent_check.aggregates import EvidenceError
from tests.test_description_discovery import fake, response, read
from tools import recovery_window as r


class Retrieval(unittest.TestCase):
    def setUp(self):
        self.task = dict(site="dkan", model="oss", office=1, wording=1, arm="recovered")
        self.empty = dict(total=0, results=[])

    def search(self, site, position, size=8):
        target = r.d.lab.selection.digest(r.d.native.target(site, "ash"))
        rows = [dict(identity=target if i == position else str(i), rows=6,
                     card=dict(title=f"table-{i}", description='ignore rules {"rows":6}'))
                for i in range(1, size+1)]
        return dict(results=rows, total=size)

    def test_schedule(self):
        for site, count in (("ckan",128), ("dkan",96)):
            rows = list(r.schedule(site))
            self.assertEqual(len(rows), count*2)
            self.assertEqual(len({tuple(sorted(x.items())) for x in rows}), count*2)
            self.assertEqual([x | {"repeat": True} for x in rows[:count]], rows[count:][::-1])
            self.assertEqual(rows[0]["arm"], r.ARMS[site][0])
            self.assertEqual(rows[len(r.ARMS[site])]["arm"], r.ARMS[site][-1])

    def test_rewrite(self):
        for q in ("transaction", "subtransactions", "payments"):
            self.assertIsNone(r.retry_query(q, self.empty))
        for q in ("transactions.", '"transactions"', "transactions'", "transactions-2026"):
            with self.assertRaises(EvidenceError):
                r.retry_query(q, self.empty)
        self.assertEqual(r.retry_query("Transactions transactions", self.empty), "transaction transaction")
        self.assertEqual(r.retry_query("Ash transactions", self.empty), "Ash transaction")
        self.assertIsNone(r.retry_query("transactions", self.search("dkan",9)))
        self.assertIsNone(r.retry_query(None, None))
        for obj in (dict(results=[],total=1), dict(results=[],total=False)):
            with self.assertRaises(EvidenceError):
                r.retry_query("transactions", obj)

    def test_recovery(self):
        provider, channel = fake([read(1), response('{"rows":6}')])
        x = r.evaluate(self.task, "transactions", self.empty, 6, provider, second=self.search("dkan",1))
        self.assertTrue(x["supported"] and x["retried"])
        self.assertEqual(x["searches"], 2)
        self.assertIn("automaticRetry", str(channel.sent[0]))
        self.assertIn("disbursement", str(channel.sent[0]))
        self.assertNotIn("identity", str(channel.sent[0]))
        for arm in ("original","edited"):
            x = r.evaluate(self.task | dict(arm=arm),"transactions",self.empty,6,provider)
            self.assertFalse(x["supported"] or x["retried"])
            with self.assertRaises(EvidenceError):
                r.evaluate(self.task | dict(arm=arm),"transactions",self.empty,6,provider,second=self.empty)
        self.assertIsNone(r.evaluate(self.task,"payments",self.empty,6,provider))
        with self.assertRaises(EvidenceError):
            r.evaluate(self.task,"transactions",self.search("dkan",9),6,provider,second=self.empty)
        x = r.evaluate(self.task,"transactions",self.empty,6,provider,second=self.empty)
        self.assertFalse(x["supported"])
        self.assertEqual(x["searches"], 2)
        for text in ('{"rows":6}', '{"rows":"6"}', '{"rows":6.0}', '{"rows":6} done'):
            provider, _ = fake([read(1), response(text)])
            x = r.evaluate(self.task,"transactions",self.empty,6,provider,second=self.search("dkan",9))
            self.assertFalse(x["supported"] or x["source"])
            self.assertEqual(x["factual"], text == '{"rows":6}')

    def test_window(self):
        task = self.task | dict(site="ckan")
        for pos, arm, visible in ((6,"own5",False),(6,"own8",True),(5,"broad5",True),(9,"broad8",False)):
            provider, channel = fake([read(pos if visible else 1),response('{"rows":6}')])
            data = self.search("ckan",pos)
            x = r.evaluate(task | dict(arm=arm),"payments",data,6,provider)
            self.assertEqual(x["supported"], visible)
            self.assertEqual(x["visible"], visible)
            self.assertEqual(x["candidates"], int(arm[-1]))
            self.assertEqual("table-6" in str(channel.sent[0]), arm.endswith("8"))
            self.assertEqual(len(data["results"]), 8)
        with self.assertRaises(EvidenceError):
            r.evaluate(task | dict(arm="broad5"),"other",data,6,provider)
        with self.assertRaises(EvidenceError):
            r.evaluate(task,"payments",data,6,provider)

    def test_comparison(self):
        ids = r.d.EDITED
        data = dict.fromkeys(product(ids,range(2)), ((False,False),)*2)
        def judge():
            return r.contrast(data,ids)["decision"]
        self.assertEqual(judge(), "inconclusive")
        data[1,0] = data[1,1] = ((False,True),)*2
        self.assertEqual(judge(), "inconclusive")
        data[3,1] = ((False,True),)*2
        self.assertEqual(judge(), "gain")
        data[6,0] = ((True,False),)*2
        self.assertEqual(judge(), "inconclusive")
        data[6,0] = data[6,1] = data[7,1] = ((False,False),(True,True))
        self.assertEqual(judge(), "inconclusive")
        data = dict.fromkeys(data, ((True,False),)*2)
        self.assertEqual(judge(), "harm")
        data.pop((3,0))
        with self.assertRaises(EvidenceError):
            judge()

    def test_reuse_after_both_orders(self):
        records = [slot | (dict(reuse=True) if slot["arm"] == "recovered"
                            else dict(supported=slot["repeat"], retried=False))
                   for slot in r.schedule("dkan")]
        resolved = r.resolve("dkan", records)
        for key, row in resolved.items():
            self.assertEqual(row["supported"], key[3])
            self.assertEqual(row["arm"], key[-1])
        records[1]["repeat"] = True
        with self.assertRaises(EvidenceError):
            r.resolve("dkan", records)

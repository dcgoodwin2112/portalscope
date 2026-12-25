import unittest

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.workspace.procurement import source_hash
from tools.ledger_evidence import reconcile
from tools.paging_evidence import traversal
from tools.procurement_views import project, raw, annual_rows


class LedgerEvidenceTest(unittest.TestCase):
    def test_reference(self):
        source = raw.rows("cedar")
        digest = source_hash(source)
        for kind, rows in (project(source) | {"amendments":annual_rows(source)}).items():
            def check(items, ledger=source):
                return reconcile(kind,items,ledger,ledger_digest=digest)
            self.assertEqual(check(rows[::-1]),"consistent")
            self.assertEqual(check(rows,None),"unknown")
            self.assertEqual(check(rows,raw.rows("maple")),"unknown")
            self.assertEqual(check(None),"unknown")
            self.assertEqual(check(rows[1:]),"count-conflict")
            self.assertEqual(check([rows[0] | {"extra":1}, *rows[1:]]),"schema-conflict")
            self.assertEqual(check([rows[1], *rows[1:]]),"content-conflict")
            self.assertEqual(check([rows[0] | {"currency":True}, *rows[1:]]),"unknown")
            self.assertEqual(check([rows[0]]*101),"unknown")
        payments = project(source)["payments"]
        other = project(raw.rows("maple"))["payments"]
        self.assertEqual(len(payments),len(other))
        self.assertEqual(reconcile("payments",other,source,ledger_digest=digest),"content-conflict")


class PagingEvidenceTest(unittest.TestCase):
    @staticmethod
    def captures():
        rows = [(str(i),2 if i<10 else 1) for i in range(28)]
        return {(j,k):(28,[rows[i:i+k] for i in range(0,28,k)]) for j in (0,1) for k in (5,8)}

    def test_order(self):
        cases = self.captures()
        self.assertEqual(traversal(cases),dict(total=28,repeated=True,same_order=True,
                         descending=True,duplicates={5:0,8:0}))
        cases[1,5][1][-1][-1]=("1",2)
        result=traversal(cases)
        self.assertEqual(result["duplicates"],{5:1,8:0})
        self.assertFalse(result["repeated"] or result["same_order"] or result["descending"])
        self.assertIsNone(traversal(cases,by_score=False)["descending"])

    def test_incomplete_or_drift(self):
        for entry in (("1",1),("1",True),("new",float("inf")),("",1)):
            cases = self.captures()
            cases[1,8][1][-1][-1]=entry
            with self.assertRaises(EvidenceError):
                traversal(cases)
        cases=self.captures()
        cases[1,8][1][-1].pop()
        with self.assertRaises(EvidenceError):
            traversal(cases)
        cases[1,8][1].pop()
        with self.assertRaises(EvidenceError):
            traversal(cases)
        cases.pop((1,8))
        with self.assertRaises(EvidenceError):
            traversal(cases)

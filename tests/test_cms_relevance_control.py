from unittest import TestCase
from unittest.mock import patch
from opendata_agent_check.aggregates import EvidenceError
from tools import cms_relevance_control as t


class AdditionalControl(TestCase):
    def test_scope(self):
        with self.assertRaises(RuntimeError):
            with t.replica():
                self.assertEqual(t.c.NAME,"portalscope-measures-c")
                self.assertEqual(t.n.ROOT,t.ROOT)
                self.assertEqual(t.c.LAB,t.ROOT/"lab")
                raise RuntimeError()
        self.assertEqual(t.c.NAME,"portalscope-measures-b")
        self.assertNotEqual(t.n.ROOT,t.ROOT)

    def test_saved_order(self):
        def row(ids):
            return dict(results=dict(a=ids),distinct=1)
        with patch.object(t.s,"verified",return_value=({"A":1,"B":1},{},{})),\
             patch.object(t.n,"queries",return_value=dict(a="x")),patch.object(t.n,"get") as get:
            get.side_effect=[row(["A","B"]),row(["B","A"])]
            with self.assertRaises(EvidenceError):
                t.check("second",1)
            get.side_effect=[row(["A","B"]),row(["A","B"])]
            self.assertEqual(t.check("second",2),row(["A","B"]))
            get.side_effect=[row(["C"])]
            with self.assertRaises(EvidenceError):
                t.check("edited",1)

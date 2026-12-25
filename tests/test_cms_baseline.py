from unittest import TestCase
from unittest.mock import patch, Mock

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_baseline as b

VALUE = dict(status="value", field="Score", value="25.4", rows=[2,1])


class Baseline(TestCase):
    def test_slots(self):
        self.assertEqual(len(set(b.order(1))), 24)
        self.assertEqual(b.order(2), b.order(1)[::-1])
        for bad in (True, 0.0, -1, "1", 3):
            self.assertIsNone(b.choose(2, dict(number=bad)))
        self.assertEqual(b.choose(0, dict(number=0)), 0)
        self.assertIsNone(b.choose(0, None))

    def test_support(self):
        t = b.TASKS["difference"]
        def score(a, selected=t.key):
            return b.grade(t, [1,2], selected, a)
        self.assertTrue(score(VALUE)["supported"])
        for bad in (dict(rows=[1]), dict(rows=[True,2]), dict(rows=[1,1]),
                    dict(field="Wrong"), dict(rows=[0,1]), dict(value=25.4)):
            result = score(VALUE | bad)
            self.assertTrue(result["factual"])
            self.assertFalse(result["supported"])
        self.assertFalse(score(VALUE, "other")["supported"])
        self.assertFalse(score(VALUE | dict(value="25.41"))["supported"])
        self.assertFalse(score(None)["factual"])

    def test_missing(self):
        t = b.TASKS["missing"]
        a = dict(status="unavailable", field=b.WORSE, value="", rows=[4])
        self.assertTrue(b.grade(t,[4],t.key,a)["supported"])
        z = a | dict(status="value",value="0")
        self.assertFalse(b.grade(t,[4],t.key,z)["supported"])
        f = b.TASKS["fracture"]
        self.assertTrue(b.grade(f,[4],f.key,z)["supported"])
        s = b.TASKS["survey"]
        nf = dict(status="no_file",field="",value="",rows=[])
        self.assertTrue(b.grade(s,[],s.key,nf)["supported"])
        self.assertFalse(b.grade(s,[],None,nf)["supported"])
        self.assertFalse(b.grade(s,[],"other",nf)["factual"])
        self.assertFalse(b.grade(s,[],s.key,a)["supported"])

    def test_read(self):
        cols = ["State", "Score"]
        table = (b"approved", cols, [["CA","1"],["NY","2"]])
        self.assertEqual(b.rows_for(table, "NY"), [dict(row=1, State="NY", Score="2")])
        self.assertFalse(b.rows_for(table, ""))
        portal = b.Portal("ckan", {"k":{}}, {"k":table})
        with patch.object(portal,"fetch",return_value=b"tampered"):
            with self.assertRaises(EvidenceError):
                portal.read("k","CA")
        with patch.object(portal,"fetch") as fetch:
            for q in ("http://other", "bad&query", None, "x OR y"):
                with self.assertRaises(EvidenceError):
                    portal.search(q)
            fetch.assert_not_called()

    def test_absent(self):
        t = b.TASKS["absent"]
        portal = Mock()
        portal.search.return_value = []
        retry = Mock(return_value=dict(query="library"))
        def run(a, probe):
            with patch.object(b,"ask",return_value=(a,10)):
                return b.evaluate(portal,"gemma",t,[],dict(query="libraries"),retry,probe)
        self.assertTrue(run(dict(number=0),[])["supported"])
        self.assertFalse(run(None,[])["supported"])
        self.assertFalse(run(dict(number=0),["x"])["supported"])
        retry.return_value = dict(query=None)
        self.assertFalse(run(dict(number=0),[])["supported"])

    def test_no_retry_on_nonempty_miss(self):
        t = b.TASKS["survey"]
        portal = Mock(entries={"other":dict(title="A",description="B")}, files={})
        portal.search.return_value = ["other"]
        retry = Mock()
        with patch.object(b,"ask",return_value=(dict(number=0),12)):
            result = b.evaluate(portal,"gemma",t,[],dict(query="survey"),retry,[t.key])
        self.assertFalse(result["repaired"])
        self.assertFalse(result["supported"])
        self.assertEqual(result["control"],1)
        self.assertEqual(result["rank"],0)
        retry.assert_not_called()

from unittest import TestCase
from unittest.mock import Mock, patch

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_enforced_capture as cap

e = cap.e


class Enforced(TestCase):
    def test_schedule(self):
        self.assertEqual(len(set(e.schedule(1))),96)
        self.assertEqual(e.schedule(2),e.schedule(1)[::-1])
        self.assertEqual(len(e.schedule(1,e.GENERATED)),72)
        self.assertEqual(len(e.TASKS),12)
        self.assertTrue({t.question for t in e.TASKS.values()}.isdisjoint(
                         t.question for t in e.b.TASKS.values()))

    def test_slots(self):
        self.assertEqual(e.parse({"topic":"care","modifier":"quality"}, False),"care quality")
        self.assertEqual(e.parse({"topic":"care","modifier":""},False),"care")
        self.assertEqual(e.parse({"topic":"care"},True),"care")
        for bad in ("bad url",True, [], "quality!", "x"*25, "AND", "2024", "s\n", "café", ""):
            self.assertIsNone(e.parse(dict(topic=bad),False))
        for bad in ("CARE","with another","NOT","2024",True):
            self.assertIsNone(e.parse(dict(topic="care",modifier=bad),False))
        self.assertIsNone(e.parse(dict(topic="care",modifier="quality"),True))
        self.assertIsNone(e.parse(dict(topic="care",url="x"),False))

    def test_clip(self):
        self.assertEqual(e.limit("a b c d",2),"a b")
        self.assertEqual(e.limit("a b",1),"a")
        self.assertIsNone(e.limit(None,1))
        for term in ("a b OR c","word one https://example.org","one two three four five six seven eight nine"):
            with self.assertRaises(EvidenceError):
                e.limit(term,2)
        with patch.object(e,"get",return_value=dict(query="a b c",tokens=5)) as get:
            self.assertEqual(cap.original(1,"gemma","ratio","clip"),"a b")
            get.assert_called_with("q-1-gemma-ratio-subject.json")

    def test_dispatch(self):
        for a in e.HARD:
            lookup, ask = Mock(),Mock()
            with self.assertRaises(EvidenceError):
                cap.path(a,"a b c",lookup,ask)
            lookup.assert_not_called()
            lookup.side_effect = [[],["x"]]
            record=cap.path(a,"public health",lookup,ask)
            self.assertEqual([c.args[0] for c in lookup.call_args_list],["public health","public"])
            ask.assert_not_called()
            self.assertEqual(record["final"],["x"])
            lookup = Mock(return_value=["other"])
            self.assertEqual(cap.path(a,"term",lookup,ask)["method"],"none")
            ask.assert_not_called()
            lookup = Mock(return_value=[])
            for bad in ("x y","query OR x","TERM"):
                with self.assertRaises(EvidenceError):
                    cap.path(a,"term",lookup,lambda:dict(query=bad))
            self.assertEqual(lookup.call_count,3)
        with self.assertRaises(EvidenceError):
            cap.validate("2024","slots")
        self.assertEqual(cap.validate("one two three","plain"),"one two three")

    def test_invalid(self):
        lookup=Mock(return_value=[])
        repair=Mock(return_value=dict(query="health"))
        row=cap.path("slots",None,lookup,repair)
        repair.assert_called_once()
        lookup.assert_called_once_with("health")
        self.assertEqual(row["method"],"model")
        self.assertFalse(row["final"])
        with patch.object(e.b,"ask",return_value=({"topic":"Health"},22)):
            result=e.generate("oss",e.TASKS["ratio"],"slots",dict(query="health"))
            self.assertIsNone(result["query"])

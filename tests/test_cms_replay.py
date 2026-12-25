from unittest import TestCase
from unittest.mock import patch
from opendata_agent_check.aggregates import EvidenceError
from tools import cms_replay as replay


class ReplayTests(TestCase):
    def test_pinned(self):
        entries = {"a":{"file":None}, "b":{"file":None}}
        with self.assertRaises(EvidenceError):
            replay.Replay(entries, {}, "x", ["a","a"])
        with self.assertRaises(EvidenceError):
            replay.Replay(entries, {}, "x", ["bad"])
        p = replay.Replay(entries, {}, "x", ["a"])
        with self.assertRaises(EvidenceError):
            p.search("y")
        with self.assertRaises(EvidenceError):
            p.read("b","")
        self.assertEqual(p.read("a",""), dict(file=False, rows=[]))

    def test_pairing(self):
        def jobs(different):
            def get(name):
                ids = ["a","b"] if different and name == "controls-1.json" else ["b","a"]
                return {t.probe:ids for t in replay.b.TASKS.values()}
            with patch.object(replay.run,"get",side_effect=get):
                return list(replay.jobs())
        rows = jobs(False)
        self.assertEqual(len(rows),88)
        self.assertEqual(len({r[1] for r in rows}),44)
        self.assertEqual(len({r[1] for r in jobs(True)}),66)
        self.assertTrue(all(r[3] != "absent" for r in rows))

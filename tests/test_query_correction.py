import unittest

from tests.test_description_discovery import Call, fake, read, response
from tools import query_correction as q


def search(text):
    return response(calls=[Call("s", "search", {"query": text})], stop="tool_calls")


class CorrectionTest(unittest.TestCase):
    def setUp(self):
        self.slot = q.schedule()[0]
        t = self.slot[0]
        from tools.source_challenge import native
        self.data = dict(total=1, results=[dict(identity=q.st.d.lab.selection.digest(q.st.target(t)),
                              card=native("contracts",t["scope"]), rows=7)])

    def trial(self, replies, *, first_empty=False, replay=False):
        slot = q.schedule()[96] if replay else self.slot
        channel = []
        calls = []
        def fetch(site, term):
            calls.append(term)
            if first_empty and len(calls) == 1:
                return dict(total=0,results=[])
            return self.data
        p, channel = fake(replies)
        row = q.matched(slot, fetch, lambda:p, 7)
        return row, channel.sent, calls

    def test_schedule(self):
        jobs = q.schedule()
        self.assertEqual(len(jobs), 104)
        for (a,j,r,x),(b,k,s,y) in zip(jobs[:48],jobs[95:47:-1]):
            self.assertEqual((a,j,r,x),(b,1-k,s,not y))
        self.assertEqual(sum(r for _,_,r,_ in jobs),8)
        for t,_,_,_ in jobs:
            self.assertIn(t["scope"].title(),q.st.payload(t)["question"])

    def test_confirmation(self):
        extra = q.confirmation()
        self.assertEqual(len(extra),72)
        self.assertEqual({t["kind"] for t,*_ in extra},{"payments","amendments","inspections"})
        for t,j,r,rev in extra:
            self.assertEqual(t["wording"],2)
            self.assertFalse(r)
            self.assertIn(t["scope"].title(),q.st.payload(t)["question"])
            self.assertIn((t,1-j,r,not rev),extra)

    def test_repair(self):
        template = q.st.concise(self.slot[0])
        row, sent, calls = self.trial([search("hidden:terms"), search(template), read(1), response('{"rows":7}')])
        self.assertEqual(calls,[template])
        self.assertEqual(row["initial"],"syntax")
        self.assertEqual(row["correction"],"valid")
        self.assertNotIn("hidden",str([sent,row]))
        self.assertIn("pattern",str(sent[1]))
        self.assertNotIn("pattern",str(sent[0]))
        self.assertNotIn("previous search",str(sent[0]))
        self.assertIn("previous search",str(sent[1]))
        self.assertFalse(row["scores"]["stop"]["supported"])
        self.assertTrue(row["scores"]["corrected"]["supported"])
        self.assertTrue(row["scores"]["template"]["supported"])
        self.assertEqual(row["requests"],4)

    def test_no_chain(self):
        row, sent, calls = self.trial([search("x OR y"), search("x  y"), read(1), response('{"rows":7}')])
        self.assertEqual(row["initial"],"operator")
        self.assertEqual(row["correction"],"spacing")
        self.assertEqual(calls,[q.st.concise(self.slot[0])])
        self.assertFalse(row["scores"]["corrected"]["supported"])
        self.assertEqual(len(sent),4)

    def test_unchanged(self):
        for empty in (False, True):
            row, sent, calls = self.trial([search("contracts"), read(1), response('{"rows":7}')],first_empty=empty)
            self.assertEqual(len(calls),1+int(empty))
            self.assertEqual(row["correction"],"none")
            self.assertEqual(len(sent),3)
            self.assertTrue(all(r["supported"] for r in row["scores"].values()))

    def test_replay(self):
        from tools.correction_results import summarize
        from opendata_agent_check.aggregates import EvidenceError
        rows = [dict(site=t["site"],model=t["model"],kind=t["kind"],scope=t["scope"],
                     wording=str(t["wording"]),run=str(j+1),replay=str(replay),
                     initial="syntax",state="invalid",correction="valid",stop="I",template="S",corrected="S")
                for t,j,replay,_ in q.confirmation()]
        summary = summarize(rows,confirmation=True)
        self.assertEqual(len(summary),12)
        self.assertTrue(all(x["template"] == "gain" for x in summary))
        with self.assertRaises(ValueError):
            summarize(rows[:-1],confirmation=True)
        for updates in (dict(scope="bad"),dict(stop="S"),dict(run="0"),dict(corrected="typo"),
                        dict(initial="valid"),dict(correction="none"),dict(correction="typo"),
                        dict(initial="typo"),dict(template="I"),dict(corrected="I")):
            with self.assertRaises(EvidenceError):
                summarize([rows[0] | updates, *rows[1:]],confirmation=True)

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import catalogue_calibration as c


class Calibration(unittest.TestCase):
    def test_setup(self):
        fixtures,slots,plan = c.setup({})
        self.assertEqual(plan["maxRequests"],96)
        self.assertEqual(len(slots),32)
        self.assertEqual(set(fixtures),{"contracts","requests"})
        for s in slots:
            payload,records,target = c.f.q.prepare(s,fixtures)
            self.assertNotRegex(json.dumps([payload,records]).lower(),"inspection|permit")
        with patch.object(c.cases,"freeze",return_value="bad"),self.assertRaises(ValueError):
            c.setup({})

    def test_band(self):
        _,slots,_ = c.setup({})
        def sample(n,reads=8):
            counter = {}
            rows = []
            for s in slots:
                key = (s["model"],s["site"])
                i = counter.get(key,0)
                counter[key] = i+1
                picked = i<n
                rows.append(s|dict(entry="accepted",exposed=True,read=i<reads,source=picked,
                                  receipt=picked,factual=True,format=True,supported=picked,tokens=0,
                                  requests=3,missing=0,error=None,outcome="answer"))
            return rows
        for n in range(9):
            result = c.evaluate(sample(n),slots)
            self.assertEqual(result["advance"],3<=n<=6)
            self.assertEqual(result["groups"][0]["unsupportedCorrect"],8-n)
            self.assertEqual(sum(v["source"] for v in result["groups"][0]["byCase"].values()),n)
        self.assertTrue(c.evaluate(sample(4,6),slots)["advance"])
        self.assertFalse(c.evaluate(sample(4,5),slots)["advance"])
        self.assertFalse(c.evaluate(sample(4)[:-1],slots)["advance"])
        rows = sample(4)
        rows[-1]["error"]="timeout"
        self.assertFalse(c.evaluate(rows,slots)["advance"])

    def test_consent(self):
        with tempfile.TemporaryDirectory() as td, patch.object(c.f.q,"installation",return_value={}), patch.object(c.f,"local_model") as live:
            out = Path(td)/"new"
            with patch("sys.argv",["lab","--out",str(out),"--consent","bad"]),patch("sys.stderr"):
                with self.assertRaises(SystemExit):
                    c.main()
            self.assertFalse(out.exists())
            live.assert_not_called()

    def test_rehearsal(self):
        from .test_catalogue_qualification import Channel, response
        from opendata_agent_check.tasks.model import Call

        def blind(slot):
            count = c.f.q.prepare(slot,fixtures)[1][0]["rows"]
            channel = Channel([response(calls=[Call("a","catalogue",{})],stop="tool_calls"),
                               response(calls=[Call("b","read",dict(number=1))],stop="tool_calls"),
                               response(json.dumps(dict(rows=count)))])
            channels.append(channel)
            return c.f.FunctionModel(channel,"scripted",retries=0)

        fixtures,_,plan = c.setup({})
        channels = []
        with tempfile.TemporaryDirectory() as td, patch.object(c.f.q,"installation",return_value={}), patch.object(c.f,"local_model",blind):
            out = Path(td)/"new"
            with patch("sys.argv",["lab","--out",str(out),"--consent",plan["consent"]]),patch("sys.stdout"):
                c.main()
            records = list(map(json.loads,out.read_text().splitlines()))
            self.assertEqual(len(records),34)
            self.assertFalse(records[-1]["advance"])
            self.assertEqual([g["supported"] for g in records[-1]["groups"]],[2]*4)
            self.assertEqual(sum(len(ch.sent) for ch in channels),96)
            for channel in channels:
                self.assertNotRegex(str(channel.sent).lower(),"inspection|permit")

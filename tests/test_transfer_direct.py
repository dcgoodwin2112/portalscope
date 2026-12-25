import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import transfer_direct as d


class Direct(TestCase):
    def test_fresh_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(d.lab,"ROOT",Path(tmp).resolve()), \
                patch.object(d,"ROOT",Path(tmp).resolve()/"direct"), patch.object(d.lab,"RANKS",Path(tmp).resolve()/"ranks"), \
                patch.object(d.lab,"pin",return_value={"base":1}), patch.object(d.lab,"verify"):
            d.lab.RANKS.mkdir()
            d.q.save(d.lab.RANKS,"closed","ranks")
            def score(live):
                self.assertEqual(d.s.ROOT,d.ROOT/"trials")
                self.assertIs(d.s.reader.normalize,d.flat.normalize)
                self.assertEqual(d.s.reader.TOOL,d.flat.TOOL)
                self.assertEqual(d.s.reader.PROMPT,d.flat.PROMPT)
                if live:
                    d.q.save(d.lab.ROOT, "started", {"inputs":"run"})
                    d.s.ROOT.mkdir()
                    d.q.save(d.s.ROOT, "plan", {"inputs":"run"})
                    d.q.save(d.s.ROOT,"closed",{"rows":"ok"})
                return [1],{},3
            with patch.object(d.s,"collect",side_effect=score):
                self.assertEqual(d.collect(True),d.collect(False))
                self.assertIs(d.s.reader.normalize,d.flat.NESTED)
                with self.assertRaises(FileExistsError):
                    d.collect(True)
                with patch.object(d.lab,"pin",return_value={"base":2}), self.assertRaises(EvidenceError):
                    d.collect(False)
                with patch.object(d.s,"collect",return_value=([2],{},3)), self.assertRaises(EvidenceError):
                    d.collect(False)
                with self.assertRaises(FileExistsError):
                    d.q.save(d.lab.ROOT,"started",{})
                (d.lab.ROOT/"started.json").write_text("{}")
                with self.assertRaises(EvidenceError):
                    d.plan()

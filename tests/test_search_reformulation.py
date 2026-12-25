import unittest
from opendata_agent_check.aggregates import EvidenceError
from tests.test_description_discovery import fake, response, Call
from tools import search_reformulation as sr


class Rewrite(unittest.TestCase):
    def test_initial(self):
        task = dict(site="ckan", office=1, model="gemma", wording=1)
        empty = dict(total=0, results=[])
        def attempt(text, stop="tool_calls"):
            provider, channel = fake([response(calls=[Call("x","search",dict(query=text))], stop=stop)])
            row = sr.reformulate(task,"Ash disbursement",empty,provider)
            self.assertEqual(row["requests"], 1)
            self.assertIn("Ash disbursement", str(channel.sent))
            self.assertNotIn("expected", str(channel.sent))
            return row
        row = attempt("payments")
        self.assertTrue(row["dropped"])
        self.assertFalse(row["unchanged"])
        self.assertFalse(attempt("Ash")["dropped"])
        self.assertTrue(attempt("ash disbursement")["unchanged"])
        self.assertIsNone(attempt("Ash+transactions")["query"])
        self.assertIsNone(attempt("Ash","length")["query"])
        provider, channel = fake([])
        with self.assertRaises(EvidenceError):
            sr.reformulate(task, "Ash", dict(total=1,results=[dict(identity="a",rows=4,card={})]), provider)
        with self.assertRaises(EvidenceError):
            sr.reformulate(task, None, None, provider)
        self.assertFalse(channel.sent)

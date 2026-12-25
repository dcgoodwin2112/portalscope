from unittest import TestCase
from unittest.mock import patch

from tools import cms_results as report


class Results(TestCase):
    def setUp(self):
        self.row = dict(arm="independent", origin="a", kind="numeric", supported=True, repaired=True,
                        model="oss", repeat=1, key="spending", initialRank=0, rank=1, right=True,
                        wrong=False, choice=1, valid=True, initialValid=True, contract=True,
                        factual=True, tokens=10, calls=2, selected="k")

    def test_usage(self):
        control = self.row | dict(arm="control", repaired=False)
        rows = [self.row, self.row | dict(origin="b"), control, control]
        with patch.object(report.run, "get", return_value=dict(tokens=5)):
            costs = report.usage(rows)
        self.assertEqual(costs["independent"], dict(calls=4, tokens=20))
        self.assertEqual(costs["control"], dict(calls=2, tokens=10))
        self.assertEqual(costs["queries"], dict(calls=1, tokens=5))
        self.assertEqual(costs["repairs"], dict(calls=1, tokens=5))

    def test_denominators(self):
        other = self.row | dict(kind="absent", right=False, choice=0, rank=0, origin="b")
        result = report.totals([self.row, other])
        self.assertEqual(result["firstVisible"], 0)
        self.assertEqual(result["finalVisible"], 1)
        self.assertEqual(result["paths"], 2)
        self.assertEqual(result["numericMatches"], 1)
        self.assertEqual(result["declined"], 1)
        self.assertEqual(result["recovered"], 1)

    def test_invalid_final(self):
        failed = self.row | dict(selected=None, valid=False, choice=None, contract=False)
        result = report.totals([failed, self.row | dict(contract=False)])
        self.assertEqual(result["finalInvalidQueries"], 1)
        self.assertEqual(result["choicesWithoutValidAnswer"], 1)

from collections import Counter
import unittest

from tools import catalogue_cases as cases
from tools import catalogue_qualification as q


class Cases(unittest.TestCase):
    def test_scopes(self):
        self.assertEqual(set(cases.CALIBRATION).intersection(cases.HELD),set())
        for name, expected, count, phrases in [
            ("contracts",1,13,("East office","calendar 2025","agreement signed")),
            ("requests",4,9,("South desk","July 2024 to June 2025","per closed case")),
            ("inspections",3,15,("River division","January through June 2024","a visit,")),
            ("permits",2,12,("Lake bureau","October 2024 through September 2025","an approved renewal"))]:
            f = cases.fixture(name)
            self.assertEqual(f["target"],expected)
            self.assertEqual(f["records"][expected-1]["rows"],count)
            self.assertEqual(Counter(r["rows"] for r in f["records"])[count],2)
            self.assertEqual(len(set(r["rows"] for r in f["records"])),3)
            descriptions = [r["card"]["description"] for r in f["records"]]
            for phrase in phrases:
                self.assertEqual(sum(phrase in text for text in descriptions),2)
            self.assertEqual([i for i,text in enumerate(descriptions,1) if all(p in text for p in phrases)],[expected])

    def test_separation(self):
        fixtures = cases.cases(cases.CALIBRATION)
        slots = list(q.schedule(fixtures,("tool",)))
        self.assertEqual(len(slots),32)
        self.assertEqual(set(r["case"] for r in slots),{"contracts","requests"})
        self.assertEqual(Counter(q.prepare(r,fixtures)[2] for r in slots),dict.fromkeys(range(1,5),8))
        # Keep the original calibration and held-back inputs distinct and unchanged.
        self.assertEqual(cases.freeze(), "fe851f65cbbf1d0aa016fe2081f81ba73d41d87539da1a9d34a73b5eba16553d")

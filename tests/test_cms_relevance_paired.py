from unittest import TestCase
from unittest.mock import patch
from opendata_agent_check.aggregates import EvidenceError
from tools import cms_relevance_paired as p


class Paired(TestCase):
    def test_scope(self):
        with self.assertRaises(EvidenceError):
            p.lists("remote")
        with patch.object(p.control,"receipt",return_value="current"),patch.object(p.n,"get",return_value="old"),\
             patch.object(p.control,"check",return_value={"results":{}}):
            with self.assertRaises(EvidenceError):
                p.lists("ckan")

    def test_keys(self):
        def job(entry="A",description="original",j=1):
            path = dict(first=dict(query="care"),retry=None,final=[entry])
            return ("label","origin","dkan",j,"oss","oregon","slots",path,[dict(description=description)])
        for other in [job("B"),job(description="new"),job(j=2)]:
            self.assertNotEqual(p.signature(job()),p.signature(other))
        self.assertEqual(p.signature(job()),p.signature(job()))

    def test_matching(self):
        with patch.object(p.score,"jobs",return_value=[]),patch.object(p.n,"queries",return_value={"oss-oregon-slots":"care"}),\
             patch.object(p.s,"schedule",return_value=[("oss","oregon","slots")]):
            entries = {"A":dict(title="A",description="care"),"B":dict(title="B",description="state")}
            group = [{"oss-oregon-slots":[k]} for k in entries]
            rows = list(p.paired("ckan",{1:group,2:group},entries,{}))
            self.assertEqual(len(rows),4)
            self.assertEqual(len({x[1][1] for x in rows}),4)
            for variant,row in rows:
                self.assertEqual(row[2],"ckan")
                self.assertEqual(row[-1][0]["title"],"B" if variant else "A")

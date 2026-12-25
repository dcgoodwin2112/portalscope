"""Verify question reversal without changing evidence or unblinding grades."""
import unittest

from tools import score_controls as c
from opendata_agent_check.aggregates import EvidenceError


class OrderTest(unittest.TestCase):
    def test_cross(self):
        for i in range(16):
            for site,j in c.s.b.BLOCKS:
                for model in c.s.b.MODELS:
                    order = c.order(["scores",site,j,model,i])
                    self.assertEqual(4 if i<8 else 2,len(order))
                    self.assertEqual(order,c.order(["scores",site,3-j,model,i])[::-1])
                    self.assertEqual(len(order),len(set(order)))
                    if i>=8:
                        self.assertFalse(any(flip for flip,_ in order))
                    else:
                        task,key = c.cases.score_task(i)
                        other,expected = c.reverse(task,key)
                        self.assertEqual(other["labels"],task["labels"][::-1])
                        for name in ("values","rows"):
                            self.assertEqual(expected[name],key[name][::-1])
                        self.assertTrue(c.describe(dict(status="selected",**key),expected))
                        self.assertFalse(c.describe(dict(status="selected",**expected),expected))
                        self.assertFalse(c.describe(dict(status="invalid"),expected))
        with self.assertRaises(EvidenceError):
            c.reverse(*c.cases.score_task(10))

    def test_support_contrasts(self):
        paths=[]
        for site,j in c.s.b.BLOCKS:
            for model in c.s.b.MODELS:
                for i in range(16):
                    for flip,mode in c.order(["scores",site,j,model,i]):
                        pos=i<8
                        aligned=(flip==(i%2==1)) if pos else None
                        hit=bool(pos and (aligned if model=="gemma" else mode=="plain"))
                        paths.append(dict(site=site,repeat=j,case=i+1,model=model,aligned=aligned,
                              flip=flip,mode=mode,repeated=True if mode=="schema" and not flip else None,
                              supported=hit,factual=hit,swapped=False,wrong=False,invalid=False,declined=not hit,
                              falseRelease=False,falseHold=False,reply=dict(fence=False,tokens=2,reason="refusal")))
        result=c.report(paths)
        self.assertEqual(result["tokens"],768)
        for x in result["results"]:
            self.assertTrue(x["passed"])
            self.assertEqual(x["sameProjection"],64)
            for cell in x["cells"]:
                self.assertEqual(cell["added"],list(range(1,9)))
                self.assertEqual(cell["lost"],[])
        for k in ("falseRelease","falseHold"):
            changed=[x | {k:True} for x in paths]
            self.assertFalse(any(x["passed"] for x in c.report(changed)["results"]))
        with self.assertRaises(EvidenceError):
            c.report(paths[:-1])

from unittest import TestCase
from unittest.mock import patch

from tools import cms_search_results as r


class Matching(TestCase):
    def test_verdict(self):
        rows = [dict(key=k, repeat=j, arm=a, hit=False)
                for k,t in r.b.TASKS.items() if t.key
                for j in (1,2) for a in ("plain","short")]

        def verdict():
            return r.compare(rows,"plain","short","hit")["verdict"]

        def change(k, arm, passes=(1,2)):
            for row in rows:
                if row["key"]==k and row["arm"]==arm and row["repeat"] in passes:
                    row["hit"]=True

        change("median","short")
        self.assertEqual(verdict(),"inconclusive")
        change("recall","short")
        self.assertEqual(verdict(),"gain")
        self.assertEqual(r.compare(rows,"short","plain","hit")["verdict"],"harm")
        change("contrast","plain",(1,))
        self.assertEqual(verdict(),"inconclusive")
        change("contrast","short")
        change("ulcer","short",(2,))
        change("spending","short",(2,))
        # Two flips can obscure two gains even if the other pass shows five gains.
        self.assertEqual(verdict(),"inconclusive")

    def test_cost(self):
        row = dict(origin="a",calls=2,tokens=100)
        self.assertEqual(r.usage([row,row,row|dict(origin=None)]),dict(unique=1,calls=2,tokens=100))

    def test_prefix(self):
        path = dict(ids=["A"], first=dict(query="A B C D"), sweep=[[],["B"],["C"]])
        values = list(r.prefix.variants(path))
        self.assertEqual(values,[("one","A",[]), ("two","A B",["B"]),
                                 ("three","A B C",["C"]), ("full","A B C D",["A"])])
        empty = dict(ids=[],first=dict(query="A"),final=[],retry=None)
        row = r.record(("L",None,"dkan",1,"gemma","median","one",empty),None)
        result = r.totals([row])
        self.assertEqual(result["empty"],1)
        self.assertEqual(result["invalid"],0)
        self.assertEqual(result["supported"],0)
        self.assertEqual(r.transitions([row]), {"empty-empty":1})

    def test_prefix_eligibility(self):
        def example(arm,key,pass_id=1):
            path = dict(first=dict(query="A B C"),ids=["X"],sweep=[[],["X"],["X"]])
            return f"{arm}-{key}-{pass_id}",None,"ckan",pass_id,"oss",key,arm,path
        jobs = [example("subject","survey"), example("plain","absent"),
                example("plain","median"), example("plain","median",2)]
        with patch.object(r.study,"jobs",return_value=jobs):
            paths = list(r.prefix.jobs({}))
        self.assertEqual(len(paths),8)
        self.assertIsNone(paths[0][1])
        self.assertEqual(paths[2][1],paths[3][1])
        self.assertNotEqual(paths[2][1],paths[6][1])
        self.assertNotEqual(paths[1][1],paths[2][1])

    def test_score_fields(self):
        data = dict(first=dict(query="x"),ids=[],final=["y"],retry=dict(query="A B C D"))
        score = dict(right=False, selected="y", wrong=True, supported=False, factual=True)
        row = r.record(("L","L","ckan",2,"oss","contrast","plain",data),score)
        self.assertEqual(r.transitions([row]),{"empty-wrong":1})
        self.assertEqual(row["finalWords"],4)
        result = r.totals([row])
        self.assertEqual(result["accurate"],1)
        self.assertEqual(result["numericSupport"],0)
        self.assertEqual(result["retries"],1)
        self.assertEqual(result["wrong"],1)

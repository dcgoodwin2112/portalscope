import unittest
from copy import deepcopy
import json
from opendata_agent_check.workspace import annual_observations as a
from opendata_agent_check.workspace import annual
from tests.test_annual import Annual as FixtureBase

# Import only the fixture builder, without rediscovering its tests.
fixture = FixtureBase.setUp
check = FixtureBase.check
del FixtureBase


def attempt(search="visible",selected="annual",answer="supported",cost=None):
    return dict(search=search,selected=selected,answer=answer,calls=cost,tokens=None)


class Observations(unittest.TestCase):
    def setUp(self):
        fixture(self)
        self.before = check(self)
        self.ids = dict(question="Q1",model="ModelA",method="Search",protocol="Trial1")
        self.blank = check(self,observations=dict(self.ids,create="blank"))
        self.data = deepcopy(self.blank["evidence"]["observations"])
        self.arms = self.data["arms"]

    def review(self,**changes):
        return check(self,observations=self.data,**changes)

    def invalid(self,value):
        with self.assertRaises(a.Problem):
            check(self,observations=value)

    def test_template(self):
        self.assertEqual(self.blank,self.review())
        self.assertEqual(self.before,check(self))
        self.assertNotIn("diagnostic",self.before)
        self.assertEqual(self.before["proposal"],self.blank["proposal"])
        self.assertEqual(self.before["decision"],self.blank["decision"])
        result=self.blank["diagnostic"]
        self.assertEqual((result["missing"],result["unknown"]),(9,0))
        self.assertEqual(len(result["rows"]),9)
        self.assertIn("Operator-reported",result["markdown"])
        self.assertEqual(result["markdown"].count("| Unknown | Unknown |"),9)
        self.assertEqual(result["repeat"]["annual"],"unknown")
        self.assertNotIn("Public counts",result["markdown"])
        self.assertEqual(self.blank,annual.assess(self.r,file=json.dumps(self.blank["evidence"])))

    def test_replay(self):
        for key in (*a.IDS,"version","source","reference","conditions"):
            self.invalid(self.data | {key:"Edited"})
        for bad in (None,[],1,{},self.ids,dict(self.ids,create="wrong"),dict(self.data,total=4)):
            self.invalid(bad)
        for label in ("(data)","hello\n","firm.example",0,"5551212","Q"*33,"Source|Other"):
            self.invalid(dict(self.ids,question=label,create="blank"))
        for key in ("source","measure","unit"):
            with self.assertRaises(a.Problem):
                self.review(**{key:"Edited"})
        with self.assertRaises(a.Problem):
            self.review(rows=[])
        self.e["rows"][0]["count"]=3
        with self.assertRaises(a.Problem):
            self.review()

    def test_shape(self):
        for arm in a.ARMS:
            bad=deepcopy(self.data)
            del bad["arms"][arm]
            self.invalid(bad)
            for slot in a.SLOTS:
                bad=deepcopy(self.data)
                del bad["arms"][arm][slot]
                self.invalid(bad)
        for cell in [{},attempt()|dict(extra=1),attempt("unknown"),attempt("hidden"),attempt(selected="none"),
                     attempt(selected="other"),attempt(answer="none"),attempt(answer="new"),
                     attempt(cost=True),attempt(cost=-1),attempt(cost=10001),attempt()|dict(tokens=1.5),
                     attempt()|dict(tokens=100000001),attempt(cost=0)|dict(tokens=3),
                     attempt("missing","none","none",1),attempt("rejected","other","incorrect")]:
            self.arms["annual"]["first"]=cell
            self.invalid(self.data)
        self.arms["annual"]["first"]=attempt()
        self.arms["monthly"]["first"]=attempt()
        self.invalid(self.data)

    def test_pairing(self):
        self.arms["annual"].update(first=attempt(),second=attempt(selected="other",answer="incorrect"),
                                   repeat=attempt("hidden","other","incorrect"))
        self.arms["monthly"].update(first=attempt("empty","none","none"),second=attempt(selected="monthly"),
                                    repeat=attempt("empty","none","none",0))
        self.arms["unrelated"].update(first=attempt("unknown","none","none"),
                                      second=attempt(selected="monthly",answer="factual"))
        for flag in ("unknown","different"):
            self.data["conditions"]=flag
            self.assertEqual(self.review()["diagnostic"]["contrasts"]["monthly"]["paired"],0)
        self.data["conditions"]="matched"
        d=self.review()["diagnostic"]
        self.assertEqual(d["contrasts"],dict(
            monthly=dict(paired=2,gained=1,lost=1,newWrong=1,newUnsupported=1),
            unrelated=dict(paired=1,gained=0,lost=0,newWrong=1,newUnsupported=0)))
        self.assertEqual((d["missing"],d["unknown"]),(1,1))
        self.assertEqual(d["repeat"],dict(monthly="same",unrelated="unknown",annual="changed"))
        self.assertEqual(d["rows"][2]["calls"],0)
        self.assertIn("| 0 | Unknown |",d["markdown"])
        self.assertTrue(d["rows"][4]["factual"])
        self.assertTrue(d["rows"][4]["unsupported"])
        self.assertFalse(d["rows"][4]["supported"])
        self.assertTrue(d["rows"][-1]["wrong"])
        self.assertTrue(d["rows"][-1]["delivered"])
        self.assertFalse(d["rows"][-1]["visible"])
        self.assertIn("2/2 paired",d["markdown"])
        self.arms["monthly"]["first"]=attempt("missing","none","none")
        self.assertEqual(self.review()["diagnostic"]["contrasts"]["monthly"]["paired"],1)

    def test_no_comparison(self):
        for slot in a.SLOTS:
            self.arms["annual"][slot]=attempt()
        d=self.review()["diagnostic"]
        self.assertEqual(d["repeat"]["annual"],"unknown")
        self.assertEqual(d["markdown"].count("Not comparable"),2)
        self.assertNotIn("0 lost",d["markdown"])
        self.assertIsNone(d["contrasts"]["monthly"]["lost"])
        self.data["conditions"]="matched"
        self.assertEqual(self.review()["diagnostic"]["repeat"]["annual"],"same")
        self.arms["annual"]["repeat"]["calls"]=3
        self.assertEqual(self.review()["diagnostic"]["repeat"]["annual"],"same")
        self.arms["annual"]["repeat"]["selected"]="monthly"
        self.assertEqual(self.review()["diagnostic"]["repeat"]["annual"],"changed")
        self.arms["annual"]["repeat"]["answer"]="unsupported"
        with self.assertRaisesRegex(a.Problem, "annual / repeat"):
            self.review()

    def test_binding(self):
        from opendata_agent_check.workspace.selection import signature
        # Reissue an otherwise identical worksheet bound to another valid local scan.
        for change in ("id","platform"):
            old=deepcopy(self.r)
            if change=="id":
                self.r["id"]="c"*16
            else:
                self.r["selection"]["platform"]="dkan"
            self.r["selectionDigest"]=signature(self.r)
            other=annual.assess(self.r,dataset="repairs")
            with self.assertRaises(a.Problem):
                self.review(snapshot=other["snapshot"])
            self.r=old

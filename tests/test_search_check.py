import json
import unittest

from opendata_agent_check.fetcher import Response, FetchResult
from opendata_agent_check.workspace import search_probe as p, search_check as c
from opendata_agent_check.workspace.selection import Problem


class Search(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="target", name="slug", private=False, state="active", notes="field")
        self.definition = dict(site="ckan", key="target", handle="slug")
        self.page = dict(count=1, results=[self.row])
        self.doc = dict(success=True, result=self.page)

    def test_errors(self):
        for change, reason in [
            (dict(count=True), "totals"), (dict(count=2), "totals"),
            (dict(count=2, results=[self.row]*2), "duplicates"),
            (dict(count=10, results=[self.row]*10), "limit"),
            (dict(results=[self.row | dict(private=True)]), "access"),
            (dict(results=[self.row | dict(name="other")]), "identity"),
            (dict(fallback=True), "fuzzy")]:
            with self.subTest(reason=reason), self.assertRaises(p.Stop) as e:
                p.parse(self.definition, dict(self.doc, result=self.page | change), False)
            self.assertEqual(e.exception.args[0],reason)
        with self.assertRaisesRegex(p.Stop,"error200"):
            p.parse(self.definition,dict(result=self.page),False)
        for bad in (dict(success=False),dict(error="x"),dict(success=1)):
            with self.assertRaises(p.Stop):
                p.parse(self.definition, self.doc | bad,False)

    def test_visibility(self):
        def seen(doc):
            return p.parse(self.definition,doc,False)
        self.assertEqual(seen(self.doc)['result'],'hit')
        self.page.update(results=[],count=0)
        self.assertEqual(seen(self.doc)['result'],'empty')
        self.page.update(count=9, results=[self.row | dict(id=str(i),name="slug"+str(i)) for i in range(8)])
        self.assertEqual(seen(self.doc),dict(result='miss',inspected=8,total=9))
        self.definition['site']='dkan'
        self.assertEqual(seen(dict(total="1",results={"dkan_dataset/target":{"identifier":"target"}}))["result"],"hit")
        with self.assertRaises(p.Stop):
            seen(dict(total=1,results={"dkan_dataset/conflict":{"identifier":"target"}}))

    def test_http(self):
        def answer(status=200,body=b'{}',media="application/json",cut=False):
            return FetchResult('fetched',Response("unused",status,{"content-type":media},body,cut))
        self.assertEqual(p.decode(answer()),{})
        for result, reason in [(answer(302),"redirect"), (answer(429),"rate"), (answer(403),"access"),
                               (answer(400),"rejected"), (answer(206),"partial"), (answer(503),"http"),
                               (answer(cut=True),"truncated"),(answer(media="text/html"),"media"),
                               (answer(body=b'{"a":1,"a":2}'),"json"), (FetchResult("deadline"),"timeout"),
                               (FetchResult("robots-disallowed"),"robots"), (FetchResult("error"),"transport")]:
            with self.subTest(reason=reason), self.assertRaises(p.Stop) as ex:
                p.decode(result)
            self.assertEqual(str(ex.exception),reason)

    def test_phrases(self):
        def phrases(a,b):
            return c.terms(json.dumps(dict(a=a,b=b)))
        self.assertEqual(phrases("rental repairs","Housing"),["rental repairs","Housing"])
        for a,b in [("Test","test"),("A","x:y"),("AND","case"),("","hello"),("http://x","hi"),
                    ("hello","a"*81),("a",False),("A  A","B")]:
            with self.assertRaises(Problem):
                phrases(a,b)

    def test_comparison(self):
        def pair(a='hit',b='hit',second=None,field="same"):
            return dict(reason="none",passes=[dict(a=dict(result=x),b=dict(result=b),field=field)
                                             for x in (a,second or a)])
        for before,after,decision in [
            (pair(),pair(),'retained'),(pair(),pair('miss'),'loss_a'),
            (pair(),pair(b='empty'),'loss_b'), (pair(),pair('miss','empty'),'shared_loss'),
            (pair('miss'),pair(),'no_baseline'),(pair(second='miss'),pair(),'unstable'),
            (pair(),pair('empty',second="hit"),'unstable'),
            (pair(),dict(reason="timeout"),'inconclusive'),(pair(),dict(reason='identity'),'incomparable')]:
            self.assertEqual(c.decide([before,after])["outcome"],decision)
        for restored,expected in [(pair(),"observed_again"),(pair('miss'),'unverified'),
                                  (pair(field="different"),'unverified'),(dict(reason="identity"),'unverified')]:
            result=c.decide([pair(),pair("miss"),restored])
            self.assertEqual((result["outcome"],result["recovery"]),("loss_a",expected))

    def test_review_edges(self):
        self.row["notes"]=None
        self.row["title"]="Title"
        self.assertEqual(p.parse(self.definition,dict(self.doc,result=self.row),True)["result"],"verified")
        with self.assertRaisesRegex(p.Stop,"malformed"):
            p.parse(self.definition,dict(self.doc,result=dict(results=[None],count=1)),False)
        with self.assertRaisesRegex(p.Stop,"access"):
            p.decode(FetchResult("refused"))
        with self.assertRaisesRegex(p.Stop,"identity"):
            p.parse(self.definition,dict(self.doc,result=dict(self.row,id="other")),True)
        with self.assertRaisesRegex(p.Stop,"transport"):
            p.decode(FetchResult("error",Response("unused",200,{},b"",False)))
        for reason in ("drift","identity"):
            self.assertEqual(c.decide([dict(reason=reason)])["outcome"],"incomparable")
        pair=dict(reason="none",passes=[dict(a=dict(result="hit"),b=dict(result="hit"),field="x")]*2)
        self.assertEqual(c.decide([pair,pair,pair])["recovery"],"not_applicable")
        bad=dict(pair,passes=[dict(a=dict(result="miss"),b=dict(result="hit"),field="x")]*2)
        check=dict(stages=[bad],spec=dict(scan="x",site="dkan"),id="example")
        self.assertEqual(c.summary(check)["outcome"],"no_baseline")
        self.assertIsNone(c.summary(check)["nextStage"])

    def test_endpoint(self):
        spec=dict(self.definition,terms=["clean water","rain"])
        self.assertEqual(p.endpoint(spec,"a"),"/api/3/action/package_search?rows=8&start=0&q=clean+water")
        self.assertEqual(p.endpoint(spec,"before"),"/api/3/action/package_show?id=target")
        spec["site"]="dkan"
        self.assertEqual(p.endpoint(spec,"b"),"/api/1/search?page-size=8&page=1&facets=false&fulltext=rain")
        self.assertIn("/items/target?",p.endpoint(spec,"after"))

    def test_interruptions(self):
        """A stop at any hop must leave a visible prefix, never a complete stage."""
        from types import SimpleNamespace
        from threading import Event
        from unittest.mock import patch
        from tests import fixtures
        from tests.support import Portal
        portal = Portal(tls=False)
        try:
            url = f"http://127.0.0.1:{portal.port}"
            portal.routes = fixtures.dkan_routes(url)
            spec = dict(site="dkan",key=fixtures.DATASETS[0]["id"],terms=["Rental","Housing"],
                        base="",url=url,interval=1)
            w = SimpleNamespace(sites={p.netpolicy.portal_url(url)[0]:"127.0.0.1"},cancel=Event(),ca_file=None)
            with patch.object(p,"probe_wait"):
                for slot in range(9):
                    start = portal.count()
                    transport = p.prepare(w,spec)
                    row = p.stage("baseline","x")
                    def on_save():
                        if portal.count()-start == slot:
                            cells=[row["setup"]]+[r[k] for r in row["passes"] for k in ("before",*r["order"],"after")]
                            if cells[slot]["dispatch"]=="unknown":
                                raise KeyboardInterrupt
                    with self.assertRaises(KeyboardInterrupt):
                        p.collect(w,spec,row,on_save,transport)
                    public = c.review(dict(spec=dict(spec,scan="x"),id="x",stages=[row]))
                    self.assertIsNone(public["nextStage"])
                    self.assertEqual((public["outcome"],public["reason"]),("inconclusive","interrupt"))
                    self.assertEqual(portal.count()-start,slot)
                for status,body in [(200,b"User-agent: *\nDisallow: /api/\n"),(404,b""),(403,b"")]:
                    start=portal.count()
                    portal.routes["/robots.txt"]=(status,{"Content-Type":"text/plain"},body)
                    row=p.stage("baseline","x")
                    p.collect(w,spec,row,lambda:None,p.prepare(w,spec))
                    self.assertEqual(row["reason"],"robots")
                    self.assertEqual(portal.count(),start+1)
        finally:
            portal.close()

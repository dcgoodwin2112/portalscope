"""Closed publisher advice, treatment previews and complete comparisons."""
import unittest

from opendata_agent_check.workspace import publisher as p
from .test_publisher import EARLY, PREFIX, TARGET, GOOD, reader, run, live, profile, Problem, EvidenceError


def record(mode="published",early=False):
    row = run(PREFIX+([EARLY] if early else [])+[[TARGET],GOOD],mode+"-combined-late")[0]
    s = profile(catalogues=[mode])
    return dict(state="finished",kind="procurement",settings=s,id="a"*16,view=live.snapshot(s,[row],[]))


class Optimization(unittest.TestCase):
    def test_scan(self):
        def finding(key,status,*items):
            return dict(id=key,status=status,items=[dict(status=x,key="private",detail="secret") for x in items])
        v = dict(platform="dkan",complete=False,rows=[
            finding("catalogue.description","fail","pass","fail","not-tested"),
            finding("private","fail"),finding("catalogue.modified","fail","refused"),
            finding("catalogue.licence","not-tested"),finding("access.api-link","fail"),
            finding("catalogue.dictionary-link","not-applicable"),finding("api.metadata","pass")])
        r = dict(kind="check",state="finished",diagnostic=None,view=v)
        a = p.recommendation(r)
        self.assertEqual([(x["check"],x["failed"],x["tested"]) for x in a["actions"]],
                         [("access.api-link",0,0),("catalogue.description",1,2)])
        from opendata_agent_check.workspace import compact
        checks = compact.summary(dict(r,settings={},publisher=a))["publisher"]["checks"]
        self.assertEqual(checks, [
            dict(check="access.api-link", status="fail", scope="check", failed=0, tested=0),
            dict(check="catalogue.description", status="fail", scope="items", failed=1, tested=2)])
        v["rows"][4]["omitted"] = 1
        self.assertEqual(p.scan(r)["actions"][0]["scope"], "items")
        self.assertIn("incomplete",a["message"])
        for word in ("private","secret"):
            self.assertNotIn(word,str(a)+str(p.lines(dict(publisher=a),None)))
        self.assertFalse(p.scan(r|dict(diagnostic=True))["actions"])
        self.assertFalse(p.scan(r|dict(view=v|dict(platform=None)))["actions"])
        self.assertIsNone(p.recommendation(r|dict(state="stopped")))

    def test_labels(self):
        from types import SimpleNamespace as Obj
        from opendata_agent_check.checks import Item, catalogue
        sample = [Obj(dataset=Obj(title=t,description=d)) for t,d in
                  [("Private Title","Hidden"),("private title","Other"),("","hidden"),("Unique","")]]
        sample.insert(1,Obj(dataset=None))
        items = [Item("private",status) for status in ("pass","not-tested","pass","pass","fail")]
        items[-1] = Item("private","fail","empty")
        evidence = catalogue.review_labels(sample,items)
        self.assertEqual(evidence,dict(publisher_sample=4))
        row = dict(id="catalogue.description",status="fail",evidence=evidence,items=[vars(i) for i in items])
        v = dict(platform="ckan",complete=False,rows=[row])
        advice = p.scan(dict(view=v,diagnostic=None))
        self.assertEqual({x["title"]:x["items"] for x in advice["review"]},
                         {"Missing title":[4],"Repeated title":[1,3],"Repeated description":[1,4]})
        self.assertEqual(items[1].detail,"")
        self.assertNotIn("private",str(advice))
        self.assertNotIn("hidden",str(items).lower())
        self.assertIn("Repeated title",str(p.lines(dict(publisher=advice),None)))
        self.assertEqual(p.prompts(row|dict(evidence={})),[])
        self.assertEqual(p.prompts(row|dict(evidence=dict(publisher_sample=3))),[])
        self.assertEqual(p.prompts(row|dict(omitted=1)),[])

    def test_untrusted(self):
        for label in ("Missing title · Repeated title · Repeated description",
                      "Repeated title","Repeated description","Missing title · unexpected"):
            row = dict(status="pass",evidence=dict(publisher_sample=1),items=[dict(status="pass",detail=label)])
            self.assertFalse(p.prompts(row))
        self.assertTrue(p.prompts(row|dict(items=[dict(status="pass",detail="Missing title")])))
        for mode in ("published","specific","optimized"):
            r = record(mode)
            row = run(PREFIX+[EARLY,EARLY],mode+"-combined-late")[0]
            row["steps"][1]["action"]="dataset"
            row["offered"]=False
            r["view"]=live.snapshot(r["settings"],[row],[])
            with self.assertRaises(Problem):
                live.restore(r)

    def test_edits(self):
        a = p.recommendation(record(early=True))
        self.assertEqual(a["files"][0]["missed"],1)
        self.assertEqual(a["files"][0]["unsupported"],0)
        self.assertEqual([x["profile"] for x in a["proposals"]],["specific","optimized","named"])
        first,last,named = a["proposals"]
        self.assertEqual(len(named["edits"]),4)
        for name in reader.FRESH:
            baseline = reader.profile_fields(name,"published")
            named_doc = reader.profile_fields(name,"named")
            self.assertEqual(named_doc["title"],baseline["title"])
            self.assertEqual(named_doc["description"],baseline["description"].replace("Invented ", "Invented "+name.title()+" ",1))
            view = name+"-payments"
            self.assertEqual(reader.profile_fields(view,"named"),reader.profile_fields(view,"published"))
        self.assertTrue(all(e["field"]=="description" for e in named["edits"]))
        self.assertEqual([len(x["edits"]) for x in (first,last)],[8,16])
        self.assertEqual(len(p.edits("specific","optimized")),8)
        self.assertEqual(len(p.edits("inspections","descriptive")),3)
        self.assertTrue(all(x["field"]=="title" for x in first["edits"]))
        self.assertEqual(last["step"]["ledgers"],["ash"])
        self.assertEqual(last["step"]["baseline"],"a"*16)
        self.assertEqual(last["step"]["catalogues"],["optimized"])
        for k in reader.tables(True):
            old = reader.profile_fields(k,"published")
            now = reader.profile_fields(k,"optimized")
            if k.partition("-")[0] in reader.FRESH:
                self.assertEqual(now["title"],reader.profile_fields(k,"specific")["title"])
                self.assertTrue(now["description"].startswith(reader.CONCISE[reader.kind(k)]))
                self.assertIn("Synthetic",now["description"])
                self.assertNotIn(reader.HALVES,now["description"])
                self.assertIn(dict(dataset=reader.all_tables()[k]["slug"],field="description",
                                   before=old["description"],after=now["description"]),last["edits"])
            else:
                self.assertEqual(old,now)
        self.assertIsNone(p.recommendation(record("bundle")))

    def test_failure(self):
        failed = run([True],"published-combined-late")[0]
        failed["first"]["reason"]=failed["final"]["reason"]="network"
        s = profile(catalogues=["published"])
        item = dict(settings=s,view=live.snapshot(s,[failed],[]),state="failed",error=live.ERRORS["provider"])
        live.restore(item)
        with self.assertRaises(Problem):
            live.restore(item|dict(state="finished",error=""))
        with self.assertRaises(Problem):
            live.restore(record()|dict(error=live.ERRORS["provider"]))

    def test_history(self):
        r = record("optimized")
        live.restore(r)
        row = r["view"]["rows"][0]
        with self.assertRaises(EvidenceError):
            live.validate(row,row,live.PLACEMENT_VERSION)
        s = r["settings"]|dict(version=live.PLACEMENT_VERSION)
        with self.assertRaises(Problem):
            live.restore(dict(settings=s,view=None,state="interrupted"))
        r = record()
        r["settings"]["version"]=live.PLACEMENT_VERSION
        r["view"]=live.snapshot(r["settings"],r["view"]["rows"],[])
        live.restore(r)
        self.assertFalse(p.recommendation(r)["proposals"])

    def test_impact(self):
        before,after = record(early=True),record("optimized")
        delta = live.paired(before["view"]["rows"],after["view"]["rows"])
        def check():
            return p.impact(before,after,delta)
        x = check()
        self.assertEqual((x["pairs"],x["direction"],x["supported"]["gained"],x["final"]["gained"]),(1,"Higher",1,0))
        self.assertEqual(x["cohorts"][0]["site"],"ckan")
        named = record("named")
        self.assertTrue(p.impact(before,named,live.paired(before["view"]["rows"],named["view"]["rows"]))["matched"])
        live.restore(named)
        with self.assertRaises(Problem):
            live.restore(dict(settings=named["settings"]|dict(version=live.PLACEMENT_VERSION),state="interrupted",view=None))
        self.assertFalse(p.impact(after,before,delta)["matched"])
        self.assertFalse(p.impact(before,before,delta)["matched"])
        self.assertFalse(p.impact(before,after|dict(state="failed"),delta)["matched"])
        for k,v in dict(workers=2,models=["gemma"],sites=["dkan"],rounds=2,ledgers=["oak"],version=live.PLACEMENT_VERSION).items():
            changed = after["settings"]|{k:v}
            self.assertFalse(p.impact(before,after|dict(settings=changed),delta)["matched"])
        q = delta["readiness"]
        q["afterOnly"]=1
        self.assertFalse(check()["matched"])
        q["afterOnly"]=0
        q["starts"]=0
        self.assertFalse(check()["matched"])
        q["starts"]=1
        q["final"]["after"]=0
        self.assertEqual(check()["direction"],"Mixed")
        q["cohorts"][0]["final"]["after"]=0
        self.assertIn("lost ground",check()["message"])

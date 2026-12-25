"""Publisher-only interventions, independent outcomes and replay using offline data."""
import unittest
from unittest.mock import patch, call
from types import SimpleNamespace
from threading import Event, RLock

from opendata_agent_check.workspace.engine import Problem
from tools import publisher_profiles as admin
from .test_combined_payments import BAD, EARLY, PREFIX, TARGET, GOOD, reader, live, run, config, EvidenceError

BASE = "published-combined-late"
EDIT = "bundle-combined-late"


def profile(**options):
    return config(**(dict(models=["oss"],sites=["ckan"],ledgers=["ash"],catalogues=["bundle"],
                          timings=["combined"])|options))


class Publisher(unittest.TestCase):
    def test_fields(self):
        for site in ("ckan","dkan"):
            paths = {reader.handle(site,t):n for n,t in reader.tables(True).items()}
            baseline,links = reader.catalogue_page(paths,"summaries",True)
            self.assertEqual(reader.catalogue_page(paths,"published",True),(baseline,links))
            for mode in reader.PROFILES:
                public = {n:reader.profile_fields(n,mode) for n in paths.values()}
                page,routes = reader.catalogue_page(paths,mode,True,public)
                self.assertEqual(routes,links)
                self.assertEqual(page,reader.catalogue_page(paths,mode,True)[0])
                for n,doc in public.items():
                    old = reader.profile_fields(n,"published")
                    if n not in admin.SLUGS:
                        self.assertEqual(doc,old)
                    else:
                        self.assertEqual(doc["title"]!=old["title"],mode in ("specific","bundle","optimized"))
                        self.assertEqual("2024 to 2026" in doc["description"],mode in ("coverage","bundle"))
                        self.assertEqual(reader.HALVES in doc["description"],mode in ("reference","bundle"))
                        self.assertNotIn('H1',str(doc))
            self.assertGreater(live.payment_sequence.catalogue_size(site,"bundle",True),
                               live.payment_sequence.catalogue_size(site,"published",True))
        a,req = run(PREFIX+[[TARGET],GOOD],BASE)
        b,other = run(PREFIX+[[TARGET],GOOD],EDIT)
        self.assertEqual(req[0],other[0])
        self.assertIn(reader.HALVES,str(other[1]))
        self.assertNotIn(reader.HALVES,str(req[1]))
        with self.assertRaises(EvidenceError):
            live.validate(b|dict(condition=BASE),a)

    def test_cutoff(self):
        seq = [([ [TARGET],GOOD ],"direct"),([[TARGET],"5 2",GOOD],"format"),
               ([EARLY,[TARGET],GOOD],"continuation"),([BAD,[TARGET],GOOD],"reminder"),
               ([BAD,EARLY,[TARGET],GOOD],"both"),([EARLY,BAD,[TARGET],"5 2",GOOD],"both")]
        rows = []
        for script,route in seq:
            r,_ = run(PREFIX+script,EDIT)
            x = live.readiness.observe(r)
            self.assertTrue(x["final"] and x["offered"])
            self.assertEqual(x["route"],route)
            self.assertEqual(x["supported"],route=="direct")
            self.assertEqual(x["selected"],route in ("direct","format"))
            self.assertEqual(x["evidence"],x["selected"])
            rows.append(r)
        v = live.readiness.summary(rows)
        self.assertEqual([v[k] for k in ("starts","evidence","facts","compliant","supported","assisted","final")],
                         [6,2,2,1,1,5,6])
        self.assertEqual((v["unknown"],v["supportedFacts"],v["routes"]["both"]),(4,2,2))
        r,_ = run(PREFIX+[[TARGET],BAD,GOOD],EDIT)
        x = live.readiness.observe(r)
        self.assertTrue(x["evidence"] and x["incomplete"] and x["final"])
        self.assertIsNone(x["facts"])
        r,_ = run(PREFIX+[GOOD,BAD,EARLY],EDIT)
        x = live.readiness.observe(r)
        self.assertTrue(x["facts"] and x["compliant"])
        self.assertFalse(x["supported"] or x["final"])
        r,_ = run(PREFIX+[BAD,GOOD,EARLY],EDIT)
        self.assertIsNone(live.readiness.observe(r)["facts"])

    def test_pair(self):
        first,_ = run(PREFIX+[EARLY,[TARGET],GOOD],BASE)
        last,_ = run(PREFIX+[[TARGET],GOOD],EDIT)
        missing,_ = run([True],EDIT)
        delta = live.paired([first],[last])["readiness"]
        self.assertEqual(delta["evidence"],dict(before=0,after=1,gained=1,lost=0))
        self.assertEqual(delta["final"]["gained"],0)
        self.assertEqual(live.paired([last],[first])["readiness"]["supported"]["lost"],1)
        delta = live.paired([first],[missing])
        self.assertEqual((delta["count"],delta["readiness"]["starts"],delta["readiness"]["final"]["lost"]),(0,1,1))
        self.assertEqual(live.paired([first],[last|dict(round=2)])["readiness"]["starts"],0)
        self.assertEqual(live.results(profile(),[missing],matched=True)["readiness"]["starts"],0)
        self.assertEqual(live.results(profile(),[missing])["readiness"]["unknown"],1)

    def test_limits(self):
        for opt in (dict(ledgers=["birch"]),dict(catalogues=["bundle","specific"]),dict(timings=["continue"]),
                    dict(timings=["continue","combined"])):
            with self.assertRaises(Problem):
                profile(**opt)
        with self.assertRaises(Problem):
            live.restore(dict(settings=profile()|dict(version=live.SEQUENCE_VERSION),view=None,state="interrupted"))
        s = profile(models=["gemma","oss"],sites=["ckan","dkan"],rounds=2,workers=2)
        batches = list(live.batches(s))
        def saved(jobs):
            return dict(settings=s,state="interrupted",view=live.snapshot(s,[],jobs))
        record = saved(batches[0])
        live.restore(record)
        self.assertEqual(len(record["view"]["running"]),2)
        record["view"]["running"].clear()
        with self.assertRaises(Problem):
            live.restore(record)
        for pending in (batches[-1],[batches[0][0],batches[-1][0]],batches[0][:1]):
            with self.assertRaises(Problem):
                live.restore(saved(pending))
        self.assertEqual(live.results(s,[],site="dkan",pending=batches[0])["readiness"]["unknown"],1)

    def test_storage(self):
        w = SimpleNamespace(lock=RLock(),records={"k":dict(seq=0)},cancel=Event(),ca_file=None,active="k")
        def publish(record):
            if record["state"]=="running" and record["view"]["running"]:
                raise OSError
            w.records["k"] = record
        w._publish = publish
        with patch.object(reader,"admit",return_value={}), patch.object(reader,"trial") as trial:
            live.work("k",w,profile())
        trial.assert_not_called()
        self.assertEqual(w.records["k"]["state"],"failed")
        self.assertEqual(w.records["k"]["view"]["running"],[])
        with patch.object(reader,"admit",side_effect=EvidenceError),patch.object(reader,"trial") as trial:
            live.work("k",w,profile())
        trial.assert_not_called()
        report = " ".join(live.summary(w.records["k"]|dict(id="k",settings=profile())))
        self.assertNotIn("Verified native",report)
        self.assertIn("verification unconfirmed",report)

    def test_partial_submit(self):
        class Pool(live.ThreadPoolExecutor):
            count = 0

            def submit(self,*args,**kwargs):
                self.count += 1
                if self.count>1:
                    raise RuntimeError
                return super().submit(*args,**kwargs)

        s = profile(sites=["ckan","dkan"],workers=2)
        records = {"k":dict(seq=0,settings=s)}
        w = SimpleNamespace(lock=RLock(),records=records,cancel=Event(),ca_file=None,active="k",
                            _publish=lambda record:records.update(k=record))
        r,_ = run(PREFIX+[[TARGET],GOOD],EDIT)
        with patch.object(reader,"admit",return_value={}),patch.object(reader,"trial",return_value=r), \
             patch.object(live,"ThreadPoolExecutor",Pool):
            live.work("k",w,s)
        record = records["k"]
        live.restore(record)
        self.assertEqual(record["error"],live.ERRORS["worker"])
        self.assertEqual(record["view"]["rows"],[r])
        self.assertEqual(record["view"]["running"][0]["site"],"dkan")

    def test_partial(self):
        s = profile(rounds=2)
        first = run(PREFIX+[EARLY,[TARGET],GOOD],EDIT)[0]
        second = run([True],EDIT)[0]|dict(round=2)
        def saved(rows):
            return dict(settings=s,id="k",state="interrupted",view=live.snapshot(s,rows,[]))
        with self.assertRaises(Problem):
            live.restore(saved([second]))
        live.restore(saved([first]))
        report = " ".join(live.summary(saved([first,second])))
        matched = report.split("## Matched cases")[1].split("## ")[0]
        self.assertIn("0 received evidence independently",matched)
        self.assertIn("1 successful with assistance",matched)

    def test_restoration(self):
        for fail in ("check","partial","during"):
            def op(site,mode,check=False,restore=False):
                if site=="ckan" and not restore and ((fail=="check" and check) or (fail=="partial" and not check)):
                    raise RuntimeError
            with patch.object(admin,"exclusive"), patch.object(reader,"admit") as verify, patch.object(admin,"administer",side_effect=op) as action:
                with self.assertRaises(RuntimeError),admin.temporary("specific"):
                    self.assertEqual(fail,"during")
                    raise RuntimeError
                self.assertEqual(action.call_args_list[:2],[call(k,"specific",check=True) for k in admin.SITES])
                if fail=="check":
                    self.assertEqual(action.call_count,2)
                else:
                    self.assertEqual(action.call_args_list[-2:],[call(k,"specific",restore=True) for k in admin.SITES])
                    self.assertEqual(verify.call_args_list[-2:],[call(k,None,admin.CA,True,"published") for k in admin.SITES])
        with patch.object(admin.seed,"local_admin") as local:
            for args in (("other","specific"),("dkan","foreign")):
                with self.assertRaises(EvidenceError):
                    admin.administer(*args)
            local.assert_not_called()

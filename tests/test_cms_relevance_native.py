from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from opendata_agent_check.aggregates import EvidenceError
from tools import cms_relevance_native as n

c = n.c


class Replica(TestCase):
    def test_require_parked(self):
        with patch.object(c.lab.seed_procurement,"local_admin"),patch.object(c.lab,"verify_files"),\
             patch.object(c.lab,"verify_inputs"),patch.object(c,"docker",return_value=b"still-running"):
            with self.assertRaises(EvidenceError):
                c.parked()

    def test_pinned_service(self):
        data = dict(Config=dict(Labels={"com.docker.compose.project":c.NAME,
                                       "com.docker.compose.service":"db"}),
                    State=dict(Running=False),Mounts=[dict(Type="volume",Name=c.NAME+"_pg_real")],Id="copy")
        def pin(value):
            with patch.object(c,"docker",return_value=json.dumps([value]).encode()):
                return c.identity("db",False)
        self.assertEqual(pin(data),"copy")
        for bad in [dict(State=dict(Running=True)),dict(Mounts=[]),
                    dict(Mounts=[dict(Type="volume",Name=c.SOURCE+"_pg_real")]),
                    dict(Mounts=data["Mounts"]+[dict(Type="bind",Source="/tmp")]),
                    dict(Config=dict(Labels={"com.docker.compose.project":c.SOURCE,
                                             "com.docker.compose.service":"db"}))]:
            with self.assertRaises(EvidenceError):
                pin(data|bad)

    def test_same_terminal(self):
        paths={"oss-k-slots":dict(first=dict(query="first"),retry=dict(query="last"),final=["A"]),
               "oss-k-subject":dict(first=dict(query="original"),retry=None,final=[])}
        class Fake:
            cache = {"last":[]}
            def search(self,q):
                assert q=="last"
                return []
            def confirm(self):
                pass
        with patch.object(n.s,"closed",return_value=paths),patch.object(n.s,"verified",return_value=({}, {}, {})),\
             patch.object(n.s.cap.native,"Index",return_value=Fake()):
            self.assertEqual(n.queries(0,{}),{"oss-k-slots":"last"})
            with self.assertRaises(EvidenceError):
                n.measure(0,False)
            self.assertEqual(n.measure(0,True)["results"],{"oss-k-slots":[]})

    def test_matching_receipts(self):
        paths={"oss-k-slots":dict(first=dict(query="term"),retry=None,final=["A"])}
        with patch.object(n.s,"closed",return_value=paths),patch.object(n.s,"verified",return_value=({"A":1}, {}, {})),\
             patch.object(n,"get") as get:
            get.return_value = dict(results={"oss-k-slots":["A"]},distinct=1)
            self.assertEqual(len(n.receipts("dkan")),4)
            for ids in [[],["A","A"],["B"]]:
                get.side_effect = lambda name:dict(results={"oss-k-slots":ids if not ids or name.startswith("edited") else ["A"]},distinct=1)
                with self.assertRaises(EvidenceError):
                    n.receipts("dkan")

    def test_file_seal(self):
        with TemporaryDirectory() as folder,patch.object(n,"ROOT",Path(folder)):
            n.save("sealed",{"token":1})
            self.assertEqual(n.get("sealed"),{"token":1})
            with self.assertRaises(FileExistsError):
                n.save("sealed",{})

    def test_no_marker_from_echo(self):
        entries = {"x":dict(description="first")}
        with patch.object(c.s,"verified",return_value=(entries,{"x":None},{})),\
             patch.object(c,"target",return_value="clone"),\
             patch.object(c,"docker",side_effect=lambda *a,data=None:data or b""):
            for site in ("ckan","dkan"):
                with self.assertRaises(EvidenceError):
                    c.update(site,False)

    def test_health_budget(self):
        from unittest.mock import Mock
        ids = {k:k for k in c.lab.GROUPS["dkan"]}
        with patch.object(c,"parked"),patch.object(c,"compose"),patch.object(c,"target"),\
             patch.object(c.b.snap,"read_file",return_value=json.dumps(ids)),\
             patch.object(c,"identity",side_effect=lambda name,running:name),\
             patch.object(c.b.check,"Fetcher") as fetch:
            fetch.return_value.fetch.return_value.response=Mock(status=200)
            c.start("dkan")
            self.assertEqual(fetch.call_args.kwargs["limits"].max_requests,2)

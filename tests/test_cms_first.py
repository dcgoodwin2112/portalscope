import unittest
from unittest.mock import Mock, patch

from tools import cms_first_capture as capture, cms_first_score as study, cms_first_policy as policy
from tools import cms_first_report as report
from opendata_agent_check.aggregates import EvidenceError


class Capture(unittest.TestCase):
    def test_ranking(self):
        index = Mock()
        index.search.return_value = ["x", "y"]
        result = capture.check(index, {"a": ["x", "y"]})
        self.assertEqual(result["queries"], 1)
        index.confirm.assert_called_once()
        with self.assertRaises(EvidenceError):
            capture.check(index, {"a": ["y", "x"]})


class Routing(unittest.TestCase):
    def test_first_or_final(self):
        for status in ("accepted", "skipped", "mismatch", "uncertain", "invalid"):
            call = Mock(side_effect=lambda step: dict(step=step, verdict=status))
            route = policy.route("alpha", "beta", call, True)
            expected = ["first"] if status == "accepted" else ["first", "final"]
            self.assertEqual([r["step"] for r in route], expected)
            self.assertEqual(call.call_count, len(expected))
            for a, z, adaptive, chosen in (("a","a",True,"first"),(None,"b",True,"final"),
                                          ("a",None,True,"first"),("a","b",False,"final")):
                self.assertEqual([r["step"] for r in policy.route(a,z,call,adaptive)], [chosen])

    def test_level(self):
        self.assertIsNone(policy.level("Heart failure (HF)"))
        self.assertEqual(policy.level("Nationally reported (HF)"), "National")
        self.assertFalse(policy.keywords("Years ratios reports values months"))

    def test_scope(self):
        topic = dict(title="Clinical records - by State", description="Mortality and readmissions")
        counts = policy.frequencies(dict.fromkeys("abc", topic))
        def check(q, verdict="accepted"):
            return policy.corroborate(q, topic, counts, verdict)[0]
        self.assertEqual(check("National mortality", "uncertain"), "uncertain")
        self.assertEqual(check("National mortality"), "mismatch")
        self.assertEqual(check("Mortality and readmission"), "uncertain")
        self.assertEqual(check("National mortality in (CA)"), "uncertain")
        self.assertEqual(check("Hospital mortality in (CA)"), "uncertain")
        self.assertEqual(check("Hospital readmission and mortality in (CA)"), "accepted")
        self.assertEqual(check("Hospital readmission and mortality in (CA)", "mismatch"), "mismatch")
        counts["mortality"] = 2
        self.assertEqual(check("Hospital mortality in (CA)"), "accepted")
        self.assertEqual(check("Hospital care in (CA)"), "uncertain")

    def test_repair(self):
        card = dict(title="Testing - National", description="Testing", file=True, number=2)
        calls = Mock()
        calls.use.side_effect = lambda stage, key, callback: callback()[0]
        def verify():
            return policy.verify(calls, [], "oss", study.t.T("National testing", "", "X"),
                                 card, policy.frequencies({"x": card}), True)
        with patch.object(policy.b,"ask",side_effect=[(None,3), (dict(verdict="accepted"),5)]) as ask:
            result = verify()
            self.assertEqual((result["raw"],result["verdict"]), ("invalid","accepted"))
            self.assertEqual(ask.call_count, 2)
            for call in ask.call_args_list:
                self.assertEqual(set(call.kwargs["candidate"]), {"title","description"})
            self.assertNotIn("Call verify",ask.call_args.args[2])
        with patch.object(policy.b,"ask",return_value=(dict(subject="mismatch",geography="match"),3)) as ask:
            self.assertEqual(verify()["verdict"], "mismatch")
            ask.assert_called_once()

    def test_paired_reader(self):
        k = "mental"
        key = study.t.TASKS[k].key
        entries = {key:dict(title="Metabolic disorders - State",description="",file=None),
                   "B":dict(title="Clinical survey - National",description="",file=None)}
        path = dict(first=dict(query="metabolic"),retry=dict(query="hospital"),
                    ids=[key],final=["B"],method="model")
        job = ("ckan",1,"gemma",k,"edited",path,False)
        data = {}
        def use(stage, ctx, call):
            name = (stage, study.digest(ctx))
            if name not in data:
                data[name] = call()[0]
            return data[name]
        calls = Mock()
        calls.use.side_effect = use
        def ask(model, task, text, tool, **kwargs):
            if tool["name"]=="read":
                return dict(number=1),1
            if tool["name"]=="answer":
                return dict(status="no_file",field="",rows=[],value=""),1
            return dict(subject="match",geography="match"),1
        with patch.object(policy.b, "ask", side_effect=ask):
            rows = {r["arm"]:r for r in study.trial(calls, job, entries, entries, {}, {k:[]},
                                                     policy.frequencies(entries))}
        self.assertTrue(rows["fixed"]["wrong"])
        self.assertFalse(rows["specific"]["selected"] or rows["specific"]["supported"])
        for arm in ("first", "both"):
            r = rows[arm]
            self.assertTrue(r["early"] and r["supported"] and r["right"])
            self.assertEqual(r["query"],"metabolic")
            self.assertEqual(r["finalRank"],0)
        self.assertEqual(sum(s=="select" for s,k in data),2)
        self.assertEqual(sum(s=="answer" for s,k in data),2)

        for r in rows.values():
            report.audit(r)
            report.audit_route(r, rows["fixed"])
        with self.assertRaises(EvidenceError):
            report.audit_route(rows["both"] | dict(history=[dict(step="first",term="metabolic",verdict="mismatch")]),rows["fixed"])
        with self.assertRaises(EvidenceError):
            report.audit_route(rows["first"] | dict(history=[dict(step="first",term="wrong",verdict="accepted")]),rows["fixed"])
        same = rows["fixed"] | dict(query="metabolic",distinct=False,history=[rows["both"]["history"][0]])
        with self.assertRaises(EvidenceError):
            report.audit_route(same | dict(proposed=None), same)
        for query in ("hospital",None):
            stats = report.opportunities([rows["both"]], {(k,1):dict(query=query)})
            self.assertEqual(stats["validFinalSkipped"],int(bool(query)))
            self.assertEqual(stats["replaced"]["supported"],int(bool(query)))
            self.assertEqual(stats["invalidTerminal"]["supported"],int(not query))
        stats = report.totals([rows["both"]])
        self.assertEqual(stats["distinct"],1)
        self.assertEqual((stats["firstOnly"],stats["recovered"],stats["retained"]),(1,1,1))
        for changes in (dict(early=False), dict(repairs=1), dict(fallback=True), dict(selected="B")):
            with self.assertRaises(EvidenceError):
                report.audit(rows["both"] | changes)
        with self.assertRaises(EvidenceError):
            report.audit(rows["specific"] | dict(supported=True))
        trace = rows["both"]["history"][0]
        with self.assertRaises(EvidenceError):
            report.audit(rows["both"] | dict(history=[trace | dict(fixed="mismatch")]))

        left = rows["specific"]
        blocked = left["history"][0]
        twice = [blocked | dict(step="first",term="metabolic"), blocked]
        with self.assertRaises(EvidenceError):
            report.audit(left | dict(history=twice,arm="both"))
        report.audit(left | dict(history=twice,arm="both",fallback=True))
        with self.assertRaises(EvidenceError):
            report.check_verdict(dict(raw="mismatch",fixed="accepted",verdict="accepted"),True)

    def test_panel(self):
        tests = [dict(model=model,strict=strict,case=case,key=k,repeat=j,correct=False,
                      verdict="uncertain",fixed="accepted" if strict else "uncertain",raw="invalid")
                 for model in study.b.MODELS for strict in (False,True) for case in ("topic","level","right")
                 for k in study.panel.PANEL for j in (1,2)]
        cell = report.diagnostic(tests)["gemma"]["specific"]["topic"]
        self.assertEqual((cell["correct"],cell["blocked"],cell["vetoes"]),(0,16,16))
        with self.assertRaises(EvidenceError):
            report.diagnostic([tests[0] | dict(fixed="accepted"), *tests[1:]])
        tests[0]["correct"] = True
        with self.assertRaises(EvidenceError):
            report.diagnostic(tests)

"""Generated metrics through the workspace and ordinary admission on loopback."""

import json
import unittest
from unittest.mock import patch

from opendata_agent_check import aggregates, compare
from opendata_agent_check.jsonio import Written
from opendata_agent_check.redact import Redactor
from opendata_agent_check.tasks import grouped, metrics, questions as q
from . import fixtures, test_workspace_agents as agents
from .ckan_guidance import sample
from .provider_fake import openai_reply


class Calculations(unittest.TestCase):
    def test_decimal_policy(self):
        self.assertEqual(metrics.calculate("sum", [Written("0.1"), "0.20", 3, -1]), "2.3")
        self.assertEqual(metrics.calculate("minimum", ["-10", "-2", "0.000001"]), "-10")
        self.assertEqual(metrics.calculate("maximum", ["10", "2"]), "10")
        self.assertEqual(metrics.calculate("average", ["-1", "-1.01"]), "-1.01")
        self.assertEqual(metrics.calculate("average", [1, "1.01"]), "1.01")
        for value in (None, "", True, False, "012", "1.2%", "1,000", "1e100", Written("1e100"),
                      "1000000000000000000", [], {}, "0.0000001", float("nan")):
            self.assertIsNone(metrics.calculate("sum", [1, value]), repr(value))

    def test_categories(self):
        for names in (["A"], ["B", "A"], ["A", "a"], ["A", "B\n"], ["A", None],
                      ["A", "B\u202e"], ["A", "REDACTED"], ["A", "B"*81], list("ABCDEFGHIJKLM")):
            self.assertFalse(metrics.valid_categories(names, "status", Redactor()))
        self.assertFalse(metrics.valid_categories(["A", "B"], "password", Redactor()))
        self.assertEqual(metrics.calculate(metrics.GROUPED, ["B", "B", "A"], ("A", "B")), "1 2")
        self.assertIsNone(metrics.calculate(metrics.GROUPED, ["B", "C"], ("A", "B")))

    def workspace(self, platform, rows, grant=False):
        a = agents.LiveAgents()
        self.addCleanup(a.doCleanups)
        a.setUp()
        a.data = a.data[:1]
        resource = a.data[0]["resources"][0]
        a.data[0]["resources"] = [resource]
        if grant:
            self.enterContext(patch.dict(aggregates.ORIGINS, {platform: a.url}))
            resource["id"] = aggregates.TABLES[platform]
        resource.update(table=dict(fields=list(rows[0]), rows=rows))
        self.rows = rows
        self.a = a
        self.src = a.generate(platform)
        self.chosen = [x for x in self.src["view"]["questions"] if x["template"] in metrics.ALL]
        self.ids = [x["id"] for x in self.chosen]
        return a

    def test_metric_order(self):
        from opendata_agent_check.workspace import builder

        def rows(measure, group):
            return [dict(permit_id=i, review_days=i+1, status=("A", "B")[i%2],
                         **{measure: 25+i, group: ("C", "D")[i%2]}) for i in range(4)]

        def metrics_for(run):
            return [(item["fields"]["column"], item["id"]) for item in run["view"]["questions"]
                    if item["template"] in metrics.ALL]

        aliases = rows("amount_usd", "award_type")
        choices = builder.choices(q.Whole(tuple(aliases), tuple(aliases[0]), True), Redactor())
        self.assertIn("sum", choices["amount_usd"])
        self.assertIn("grouped-counts", choices["award_type"])
        for platform in ("dkan", "ckan"):
            with self.subTest(platform):
                a = self.workspace(platform, rows("fee", "work_type"))
                before = metrics_for(self.src)
                ordinary = ["review_days"]*4 + ["status"]
                self.assertEqual([name for name, _ in before], ordinary)
                resource = a.data[0]["resources"][0]
                resource["table"] = dict(fields=list(aliases[0]), rows=aliases)
                renamed = a.generate(platform)
                self.assertEqual(metrics_for(renamed), before)
                self.check_file_questions(a, renamed, platform)
                # A matching origin or resource on its own is insufficient.
                with patch.dict(aggregates.ORIGINS, {platform: a.url}):
                    self.assertEqual(metrics_for(a.generate(platform)), before)
                other = "ckan" if platform == "dkan" else "dkan"
                with patch.dict(aggregates.ORIGINS, {platform: a.url}):
                    resource["id"] = aggregates.TABLES[other]
                    self.assertEqual([c for c, _ in metrics_for(a.generate(platform))], ordinary)
                resource["id"] = aggregates.TABLES[platform]
                self.assertEqual([c for c, _ in metrics_for(a.generate(platform))], ordinary)
                with patch.dict(aggregates.ORIGINS, {platform: a.url}):
                    self.assertFalse(a.url.endswith("/"))
                    pinned = a.generate(platform)
                    self.assertEqual(pinned["settings"]["url"], a.url + "/")
                    selected = metrics_for(pinned)
                    self.assertEqual([c for c, _ in selected], ["amount_usd"]*4 + ["award_type"])
                # Reopen and grade the stored selection, without reapplying current defaults.
                file = a.root / pinned["id"] / "questions.json"
                saved = file.read_bytes()
                loaded = q.load(saved, origin=a.url, platform=platform, redactor=Redactor())
                self.assertEqual([(x.inputs["column"], x.id) for x in loaded if x.template in metrics.ALL], selected)
                run = a.trial(selected=[key for _, key in selected])
                self.assertEqual(run["view"]["tasks"]["counts"]["fetch"]["correct"], 5)
                self.assertEqual(file.read_bytes(), saved)

    def check_file_questions(self, a, workspace, platform):
        from .test_cli import run
        out = a.root / "standalone"
        code, _, err = run(["questions", a.url+"/", "--allow-private", "--interval", "0", "--out", str(out)])
        self.assertEqual((code, err), (0, ""))
        file = q.load((out/"questions.json").read_bytes(), origin=a.url, platform=platform, redactor=Redactor())
        self.assertEqual([x.id for x in file], [x["id"] for x in workspace["view"]["questions"]
                                                if x["template"] in q.GENERATED])

    def test_both_grant_tables(self):
        for platform in ("dkan", "ckan"):
            a = self.workspace(platform, sample()[0], grant=True)
            self.assertEqual([x["template"] for x in self.chosen], list(metrics.ALL))
            self.assertTrue(set(self.ids) <= set(self.src["aggregateIds"]))
            self.assertEqual([x["fields"]["column"] for x in self.chosen], ["amount_usd"]*4+["award_type"])
            self.assertEqual(tuple(v for k, v in self.chosen[-1]["fields"].items() if k.startswith("category ")),
                             grouped.GRANT_CATEGORIES)
            answers = ["96494500", "477695.54", "13000", "991500", "45 54 45 58"]
            fake = a.provider()
            fake.script[:] = [openai_reply("ANSWER: " + value) for value in answers]
            run = a.trial(selected=self.ids, trace=True, aggregates=True)
            self.assertEqual(run["view"]["tasks"]["counts"]["fetch"]["correct"], 5)
            self.assertEqual(len(fake.requests), 5)
            for _, _, raw in fake.requests:
                self.assertEqual(len(json.loads(raw)["tools"]), 8)
                self.assertNotIn(b"fingerprint", raw)
                for answer in answers:
                    self.assertNotIn(answer.encode(), raw)
            folder = a.root/run["id"]
            doc = compare.parse((folder/"results.json").read_bytes())
            self.assertEqual(doc["tasks"]["trials"][-1]["answer_quality"], dict(facts=True, format=True))
            self.assertEqual(doc["tasks"]["questions"][-1]["answer_format"], "answer-line/1")
            file = (folder/"questions.json").read_bytes()
            questions = q.load(file, origin=a.url, platform=platform, redactor=Redactor())
            self.assertTrue(all(not x.hand for x in questions))
            self.assertNotIn(b'"answer":', file)
            self.assertNotIn(b"477695.54", file)
            self.assertEqual(run["view"]["trace"], "saved")
            # The scripted probe sees ten rows only, so it must decline all five.
            probe = a.trial(selected=self.ids, model="scripted")
            self.assertEqual(probe["view"]["tasks"]["counts"]["fetch"]["no_answer"], 5)

    def test_scripted_complete_and_restore(self):
        a = self.workspace("ckan", [dict(id=n, price=cost, status=s)
                                    for n, (cost,s) in enumerate([("10.01","B"),("3.42","A"),("2.00","A")])])
        self.assertEqual([x["fields"]["column"] for x in self.chosen], ["price"]*4+["status"])
        self.assertEqual(self.src["aggregateIds"], [])
        run = a.trial(selected=self.ids)
        self.assertEqual(run["view"]["tasks"]["counts"]["fetch"]["correct"], 5)
        self.assertEqual(run["view"]["tasks"]["counts"]["fetch-guided"]["correct"], 5)
        a.w.close()
        a.open()
        self.assertEqual(a.api.read(self.src["id"])["run"]["state"], "finished")
        report = a.api.preview(run["id"])["markdown"]
        self.assertIn("Factual agreement · 2 passed", report)
        self.assertLess(report.index("Eligibility"), report.index("## Grouped counts"))
        self.assertIn("2 checked of 2 scheduled", report)
        self.assertNotIn("price", report)

    def test_reestablish(self):
        a = self.workspace("ckan", [dict(price="1.00", status="A"), dict(price="3.00", status="B"), dict(price="3.00", status="B")])
        self.rows[0].update(price="0.90", status="C")
        a.portal.routes = fixtures.ckan_routes(a.url, datasets=a.data)
        run = a.trial(selected=self.ids)
        self.assertEqual([r["status"] for r in run["view"]["tasks"]["admission"]],
                         ["stale", "stale", "stale", "asked", "ungradable"])
        self.assertEqual(len(run["view"]["tasks"]["trials"]), 2)

    def test_numeric_and_group_grading(self):
        a = self.workspace("ckan", sample()[0], grant=True)
        fake = a.provider()
        fake.script[:] = [openai_reply("ANSWER: 96494501"), openai_reply("ANSWER: 477695.55"),
                          openai_reply('{"Competitive":45,"Continuation":54,"Cooperative agreement":45,"Formula":58}')]
        run = a.trial(selected=[self.ids[0], self.ids[1], self.ids[-1]])
        trials = run["view"]["tasks"]["trials"]
        self.assertEqual([t["outcome"] for t in trials], ["wrong", "wrong", "no-answer"])
        self.assertEqual(trials[-1]["answer_quality"], dict(facts=True, format=False))
        self.assertIn("Answer format · 0 passed · 1 failed", a.api.preview(run["id"])["markdown"])

    def test_no_contact_labels(self):
        for field, labels in [("person_name", ["Alice Smith", "Joe", "Joe"]),
                              ("contact_email", ["a@example.org", "b@example.org", "a@example.org"]),
                              ("status", ["a@example.org", "b@example.org", "a@example.org"]),
                              ("category", ["Alice", "Bob", "Carol"])]:
            whole = q.Whole(tuple({field: v} for v in labels), (field,), True)
            self.assertEqual(list(metrics.candidates({}, whole, [field], Redactor())), [])

    def test_decimal_lookup_probe(self):
        from opendata_agent_check.workspace.journey import Probe
        fields = (("table_id", "x"), ("column", "usd"), ("key_column", "row"), ("key_value", "A"))
        probe = Probe([q.Question("q1", "keyed-value", "number", "lookup", fields)], "ckan", "")
        probe.trial("q1", "fetch", 1)
        probe.complete("", [{"role": "user"}], [], 100)
        message = json.dumps(json.dumps(dict(result=dict(total=1, records=[{"row":"A", "usd":12.5}]))))
        reply = probe.complete("", [{"role": "tool", "error":False, "text":message}], [], 100)
        self.assertEqual(reply.text, "ANSWER: 12.5")

    def test_calendar_columns_are_not_measures(self):
        self.workspace("ckan", [dict(quarter=n, obligations_usd=100*n) for n in (1, 2, 3, 4)])
        self.assertEqual([x["fields"]["column"] for x in self.chosen], ["obligations_usd"]*4)

    def test_invalid_columns_and_inputs(self):
        a = self.workspace("ckan", [dict(id=n, password="secret", cost=cost, status="same")
                                    for n, cost in enumerate([1, None])])
        self.assertEqual(self.chosen, [])
        a = self.workspace("ckan", [dict(status="A"), dict(status="B"), dict(status="A")])
        doc = json.loads((a.root/self.src["id"]/"questions.json").read_bytes())
        item = next(x for x in doc["questions"] if x["template"] == metrics.GROUPED)
        item["inputs"]["categories"] = ["A", "a"]
        fake = q.make(metrics.GROUPED, item["inputs"])
        item.update(id=fake.id, text=fake.text)
        with self.assertRaises(q.QuestionsError):
            q.load(json.dumps(doc).encode(), origin=a.url, platform="ckan", redactor=Redactor())

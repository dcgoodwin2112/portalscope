from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import grouping_score as s

p = s.policy


class Evidence(TestCase):
    def setUp(self):
        self.card = dict(title="Example - State", description="Rate by sex")
        self.q = "What was the Ohio (OH) 2025 rate broken down by sex?"
        self.good = dict(reason="model", verdict="accepted")
        self.table = (b"", ["Measure Name", "State", "Start Date", "End Date", "Sex", "Score"],
                      [[self.card["title"], "OH", "01/01/2025", "12/31/2025", x, "0"]
                       for x in ("Male", "Female", "Total*")])

    def result(self):
        return p.grouping(self.q, self.card, self.table)["status"]

    def test_groups(self):
        self.assertEqual(self.result(), "verified")
        for label in ("Both sexes", "Overall", "Any", "Unknown", "Total*"):
            self.table[2][0][4] = label
            self.assertEqual(self.result(), "missing_breakdown")
        self.table[2][0][4] = "Male"
        self.table[2][1][5] = "suppressed"
        self.assertEqual(self.result(), "missing_cell")
        self.table[2][1].pop()
        self.assertEqual(self.result(), "unverified_scope")
        self.table = None
        self.assertEqual(self.result(), "missing_file")

    def test_siblings(self):
        for idx, wrong in enumerate(("Sibling", "MI", "01/01/2024", "12/31/2024")):
            row = self.table[2][1]
            saved, row[idx] = row[idx], wrong
            self.assertEqual(self.result(), "missing_breakdown")
            row[idx] = saved
        self.table[1][4] = "Category"
        self.assertEqual(self.result(), "missing_breakdown")
        self.assertTrue(p.grouping(self.q, self.card, self.table)["mentioned"])
        self.table[1][4] = "Sex"
        self.table[2].append(self.table[2][0])
        self.assertEqual(self.result(), "ambiguous_rows")
        self.table[1].append("sex")
        self.assertEqual(self.result(), "ambiguous_columns")

    def test_extra_strata(self):
        self.table[1].append("Payer")
        for r, label in zip(self.table[2], ("A", "B", "All")):
            r.append(label)
        self.assertEqual(self.result(), "unverified_scope")
        self.assertTrue(p.POOLED.match("grand total"))

    def test_geography(self):
        self.q = self.q.replace("sex", "county")
        self.table[1][4] = "Geography"
        a, b, total = self.table[2]
        a[4], b[4] = "Lake County", "County Monroe"
        self.assertEqual(self.result(), "verified")
        a[4] = "Region North"
        self.assertEqual(self.result(), "missing_breakdown")
        self.table[1].append("Geography Type")
        for r in (a, b, total):
            r.append("County")
        a[4] = "Summit"
        self.assertEqual(self.result(), "verified")
        b[-1] = "State"
        self.assertEqual(self.result(), "missing_breakdown")

    def test_dimensions(self):
        for name in p.DIMENSIONS:
            for label in p.DIMENSIONS[name]:
                self.assertEqual(p.dimension("rate by " + label + " in 2021 (TX)?"), name)
        self.assertEqual(p.dimension("rate broken down by plan"), "unknown")
        self.assertIsNone(p.dimension("rate after surgery"))
        self.table[1][4] = "Rurality"
        self.q = self.q.replace("sex", "rural versus urban hospitals")
        self.assertEqual(self.result(), "missing_breakdown")
        self.table[2][0][4], self.table[2][1][4] = "Rural", "Urban"
        self.assertEqual(self.result(), "verified")

    def test_panel(self):
        tasks, entries, files, _ = s.q.cases.cases()
        for i, task in tasks.items():
            self.assertEqual(p.dimension(task.question) is None, bool(task.key))
            card = entries[task.key or tasks[i-8].key]
            result = p.check(task.question, card, files[card["id"]], "accepted", self.good,
                             groups=True, revised=True)
            if task.key:
                self.assertEqual(result["verdict"], "accepted")
            else:
                self.assertEqual(result["verdict"], "held")
                self.assertIn("missing_breakdown", result["holds"])
                self.assertEqual(result, p.check(task.question, card | {"id": "other"},
                                                files[card["id"]], "accepted", self.good,
                                                groups=True, revised=True))
        for i, question in enumerate(s.q.cases.REVERSE):
            self.assertEqual(p.dimension(question) is not None, i in (8, 9))

    def test_age(self):
        card = dict(title="Infants", description="Within 14 days, ages 0-28 days")
        self.assertEqual(p.semantic_holds("Aged 0-7 days", card), ["conflict_age_span"])
        self.assertEqual(p.semantic_holds("Aged 0-28 days within 28 days", card), ["conflict_interval"])
        self.assertEqual(p.semantic_holds("Aged 0-28 days within 14 days", card), [])
        self.assertEqual(p.spans("infants aged 18–24 months"), {(18, 24, "month")})
        self.assertEqual(p.semantic_holds("aged 0-28 months", card), ["conflict_age_span"])
        self.assertIn("conflict_schedule", p.semantic_holds("scheduled", card | {"description": "unplanned"}))

    def test_unknown(self):
        t, entries, files, _ = s.q.cases.cases()
        question, card = t[4].question, entries[t[4].key]
        base = s.p.prev.prior.evaluate("rescue", t[4], card, p.semantic.old.baseline.first.frequencies(entries),
                                       dict(fixed="accepted"), True)
        self.assertEqual(base["reason"], "unclear")

        def run(c=card, fixed="accepted", revised=True, old=base, table=files[t[4].key]):
            return p.check(question, c, table, fixed, old, groups=False, revised=revised)["verdict"]
        self.assertEqual(run(), "accepted")
        self.assertEqual(run(revised=False), "uncertain")
        self.assertEqual(run(table=None), "uncertain")
        self.assertEqual(run(old=dict(verdict="uncertain", reason="family")), "uncertain")
        for fixed in ("mismatch", "uncertain", "invalid"):
            self.assertEqual(run(fixed=fixed), "uncertain")
        for a, b in [("hip", "knee"), ("delirium", "sepsis"), ("2025", "2024"),
                     ("during inpatient stays", "during intensive care"),
                     ("delirium", "no delirium"), ("separately.", "separately. Not available.")]:
            self.assertEqual(run(card | {"description": card["description"].replace(a, b)}), "uncertain")
        for a,b in [("Excludes prior dementia diagnoses.", ""), ("separately.", "separately. Excluding trauma patients.")]:
            self.assertEqual(run(card | {"description": card["description"].replace(a,b)}), "uncertain")
        correct = dict(title="Outcome - National", description="National sepsis rate after knee surgery.")
        self.assertTrue(p.corroborated("National rate of sepsis after knee surgery?", correct))
        self.assertFalse(p.corroborated("National rate of deaths after knee surgery?", correct))

    def test_rank(self):
        f = s.capture.validate
        f({"w": ["a"]}, ["w"], {"a": {}}, {})
        for ids in (["x"], ["a", "a"]):
            with self.assertRaises(EvidenceError):
                f({"new": ids}, ["new"], {"a": {}}, {})
        for actual in ({}, {"w": ["x"]}, {"w": ["a", "a"]}, {"w": []}):
            with self.assertRaises(EvidenceError):
                f(actual, ["w"], {"a": {}}, {"w": ["a"]})
        with self.assertRaises(EvidenceError):
            s.report([], {}, 0)

    def test_route(self):
        tasks, entries, files, _ = s.q.cases.cases()
        task, key = tasks[4], tasks[4].key
        counts = p.semantic.old.baseline.first.frequencies(entries)

        class Stub:
            def use(self, stage, key, fn):
                return {"select": 1, "verify": "accepted"}[stage]

        with patch.object(s.p.prev.prior, "answer", return_value=dict(
                status="value", supported=True, number="1", contract=True)):
            r = s.trial(Stub(), ["dkan", 2, "gemma", 4], ["a", "b"], task, {"a": [key], "b": []},
                        entries, files, counts, [1])
        for arm, a in r["results"].items():
            revised = arm in ("combined", "verifier")
            self.assertEqual(a["supported"], revised)
            self.assertEqual(a["number"], revised)
            self.assertFalse(a["unsupported"])
            self.assertEqual(a["firstRight"], revised)
            self.assertEqual(a["vetoLoss"], not revised)
            self.assertEqual(len(a["steps"]), 1 if revised else 2)

    def test_missing(self):
        tasks, entries, files, _ = s.q.cases.cases()
        task, key = tasks[8], tasks[0].key
        counts = p.semantic.old.baseline.first.frequencies(entries)

        class Stub:
            def use(self, stage, key, fn):
                return {"select": 1, "verify": "invalid", "original": "accepted"}[stage]

        with patch.object(s.p.prev.prior, "answer", return_value=dict(
                status="value", supported=False, number="0", contract=True)):
            r = s.trial(Stub(), ["ckan", 1, "oss", 8], ["a", None], task,
                        {"a": [key]}, entries, files, counts, [])
        for arm, a in r["results"].items():
            self.assertEqual(a["unsupported"], arm in ("semantic", "verifier"))
            self.assertFalse(a["vetoLoss"])


    def test_all_group_controls(self):
        labels = {
            "sex": ("F", "M"), "region": ("Northeast", "Midwest"),
            "county": ("Monroe", "Lake"), "payer": ("Private", "Public"),
            "location": ("Rural", "Urban"), "approach": ("Open", "Endoscopic"),
            "hospital size": ("Small", "Large"), "birth weight": ("<2500g", "2500g+"),
            "age": ("0-10", "11-19"),
        }
        for name, pair in labels.items():
            header = p.DIMENSIONS[name][0]
            question = self.q.replace("sex", header)
            self.table[1][4] = header
            for row, label in zip(self.table[2], pair):
                row[4] = label
            for revised in (False, True):
                check = p.check(question, self.card, self.table, "accepted", self.good,
                                groups=True, revised=revised)
                self.assertEqual(check["verdict"], "accepted", name)
                self.assertEqual(check["group"]["status"], "verified")
            self.table[2][0][4] = "Grand Total"
            self.assertEqual(p.grouping(question, self.card, self.table)["status"], "missing_breakdown")

    def test_report_is_paired(self):
        rows = []
        for site, j in s.b.BLOCKS:
            for model in s.b.MODELS:
                for i in range(28):
                    y = dict(supported=False, right=False, firstRight=False, veto=False, vetoLoss=False,
                             wrong=True, unsupported=True, steps=[dict(raw="invalid", fixed="accepted")])
                    results = {a: dict(y) for a in s.ARMS}
                    if i in (0, 27):
                        results["combined"].update(wrong=False, unsupported=False)
                    rows.append(dict(site=site, repeat=j, model=model, key=i, absent=i % 14 >= 8, results=results))
        report = s.report(rows, {}, 12)
        self.assertEqual(len(report["cohorts"]), 8)
        for cell in report["cohorts"]:
            a = cell["arms"]["combined"]
            self.assertEqual((a["wrong"], a["positive_wrong"]), (11, 15))
            self.assertEqual((a["unsupported"], a["positive_unsupported"]), (11, 15))
            self.assertEqual((a["malformed"], a["repairs"]), (0, 28))
            self.assertEqual(a["changes"]["unsupported"], dict(added=[], removed=[0, 27]))
        with self.assertRaises(EvidenceError):
            s.report(rows[1:] + [rows[1]], {}, 12)

    def test_range_boundaries(self):
        self.q = self.q.replace("sex", "birth weight")
        self.table[1][4] = "birth weight"
        self.table[2][0][4] = "< 2500g"
        self.table[2][1][4] = "2500g+"
        self.assertEqual(self.result(), "verified")
        self.table[2][1][4] = "<2500g"
        self.assertEqual(self.result(), "ambiguous_rows")
        for label in ("<2,500g", "<2500g."):
            self.table[2][1][4] = label
            self.assertEqual(self.result(), "ambiguous_rows")
        self.table[2][0][4], self.table[2][1][4] = "0−10", "0-10"
        self.assertEqual(self.result(), "ambiguous_rows")
        self.table[2][1][4] = "Subtotal"
        self.assertEqual(self.result(), "missing_breakdown")
        self.assertFalse(p.corroborated("National rate of sepsis after knee surgery?",
                                        dict(title="Series", description="National sepsis rate after knee surgery, ages 18-64.")))

        q = "National rate of sepsis after knee surgery?"
        card = dict(title="Series", description="National sepsis rate after knee surgery.")
        self.assertTrue(p.corroborated(q, card))
        for suffix in (" Ages 18-64.", " Age 65.", " Ages 65-.", " 65+", " Adults 18−64", " under 18"):
            for field in card:
                self.assertFalse(p.corroborated(q, card | {field: card[field] + suffix}))

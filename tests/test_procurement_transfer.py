"""Verify the held-out fixture family and counterbalancing without a live model."""
from collections import Counter
from itertools import product
import unittest

from opendata_agent_check.aggregates import EvidenceError
from opendata_agent_check.workspace import procurement as tools
from tools import procurement as raw, procurement_views as views, procurement_rounds as rounds
from tools import procurement_study as runner, procurement_schedules as design
from tools import verified_procurement_results as verified, seed_procurement as seed


class Transfer(unittest.TestCase):
    def test_inventory(self):
        name, tables = seed.collection("transfer")
        self.assertEqual(name, "portalscope-procurement-transfer-v1")
        self.assertEqual(len(tables), 8)
        self.assertEqual(len(set(t.slug for t in tables.values())), 8)
        self.assertFalse(set(tables).intersection(raw.CASES | views.SLUGS | views.ANNUAL_SLUGS))
        self.assertEqual(raw.EXPECTED["birch"], (27, 2, 5, 1185, 43710, 7, 4150))
        self.assertEqual(raw.EXPECTED["willow"], (31, 6, 3, -2050, 26325, 4, 5740))
        for key, table in tables.items():
            ledger, _, kind = key.partition("-")
            kind = kind or "raw"
            values = []
            for scope, operation in product(tools.SCOPES[kind], ("count", "sum")):
                if tools.allowed(kind, scope, operation):
                    receipt = tools.calculate(kind, table.records, scope, operation)
                    self.assertEqual(receipt, verified.oracle(ledger, kind, scope, operation))
                    values.append(receipt["result"])
            self.assertEqual(len(set(values)), len(values))
            self.assertEqual(tools.source_hash(table.records), tools.SOURCES[key])
            self.assertIn((key, "dataset-"+table.slug), tools.TABLES["dkan"].values())

    def test_schedule(self):
        jobs = list(design.transfer_schedule())
        self.assertEqual(len(jobs), 24)
        for model in runner.MODELS:
            slots = [(case, pair) for case, m, pair in jobs if m == model]
            self.assertEqual(len(slots), 12)
            self.assertEqual(Counter(a for _, pair in slots[::2] for a in pair), dict.fromkeys(design.ARMS, 3))
            self.assertEqual(Counter(p for _, p in slots[::2]), Counter(p for _, p in slots[1::2]))
            self.assertEqual(len(set(p for _, p in slots)), 6)
            self.assertEqual(Counter((case, arm) for case, pair in slots for arm in pair),
                             Counter(product(rounds.TRANSFER_RUNS, design.ARMS)))
        for arm, root in runner.TRANSFER_ROOTS.items():
            self.assertEqual(runner.treatment(root), (arm in ("original","clear"), arm in ("guide","clear")))
            self.assertNotIn(root, runner.SCOPE_ROOTS.values())

    def test_assignments(self):
        inventory = raw.TRANSFER | views.TRANSFER_ANNUAL | views.TRANSFER_VIEWS
        bound = runner.bindings(inventory)
        self.assertEqual(set(bound), set(rounds.TRANSFER_RUNS))
        for case, (ledger, n) in rounds.TRANSFER_RUNS.items():
            original = ("cedar" if ledger == "birch" else "maple")+f"-round-{n}"
            self.assertEqual(runner.questions(case), runner.questions(original))
            entries = runner.entries(case, bound[case])["questions"]
            self.assertEqual(len({(q["table"], q["question"]) for q in entries}), 14)
            for label, q in zip(rounds.order(case), entries, strict=True):
                key = label.split("-")[1]
                self.assertEqual(q["question"], raw.QUESTIONS[key])
                self.assertEqual(int(q["answer"]), raw.EXPECTED[ledger][list(raw.QUESTIONS).index(key)])
                self.assertEqual(q["table"], inventory[rounds.resource(case, label)])
        with self.assertRaises(EvidenceError):
            runner.bindings(dict(inventory, **raw.CASES))

    def test_report(self):
        from .test_procurement_annual import matrix
        from tools import procurement_scope_results as report
        names = {"cedar": "birch", "maple": "willow"}
        data = [dict(x, ledger=names[x["ledger"]], arm=arm, run=f'{int(x["run"],16)+i*100:016x}',
                     calculations=[], requested=0, calls=1, tokens=100, declined=False)
                for i, arm in enumerate(design.ARMS) for x in matrix()]
        data[1].update(outcome="other", incomplete="provider-error", model_timeout=True)
        data[2]["outcome"] = "wrong"
        with self.assertRaises(EvidenceError):
            report.match(data)
        html = report.index(data, transfer=True)
        self.assertIn("1 of\n104 groups were incomplete", html)
        self.assertIn("Birch", html)
        self.assertIn('clear-ckan-willow-round-3.html', html)
        self.assertIn("<th scope=row>Fetch</th><td>103</td><td>102</td><td>1</td>", html)
        self.assertEqual(html.count("<a href="), 49)
        self.assertIn("<th scope=row>Fetch</th><td>1</td><td>1</td><td>1</td><td>0</td>", html)
        data[1].update(incomplete="limit", model_timeout=False, output_limit=True)
        self.assertIn("<th scope=row>Fetch</th><td>1</td><td>0</td><td>0</td><td>1</td><td>1</td>",
                      report.index(data, transfer=True))
        self.assertIn("Pairings balanced within each model", html)
        with self.assertRaises(EvidenceError):
            report.match(data[:-1], transfer=True)

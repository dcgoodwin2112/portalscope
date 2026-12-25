"""Offline checks for the grant boundary study and paired analysis."""
from collections import Counter
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from opendata_agent_check.aggregates import EvidenceError
from tools import grant_boundary as study, grant_boundary_analysis as stats, grant_order, seed_procurement


class Boundary(unittest.TestCase):
    def test_fixtures(self):
        for site in ("dkan", "ckan"):
            collection, copies = seed_procurement.collection("grant-boundary-" + site)
            self.assertEqual(collection, study.COLLECTION)
            base = grant_order.tables(site)["original"]
            self.assertEqual(len({t.slug for t in copies.values()}), 4)
            for arm, copy in copies.items():
                self.assertEqual((copy.title, copy.description, copy.notes), (base.title, base.description, base.notes))
                self.assertCountEqual(copy.records, base.records)
                for op, source in (("minimum", 187), ("maximum", 87)):
                    self.assertEqual(copy.records[study.position(arm, op)-1], base.records[source])
            for wave, slots in (("W", [12, 88]), ("B", [95, 105])):
                a, z = copies[wave+"A"].records, copies[wave+"Z"].records
                self.assertEqual([i for i in range(1, 203) if a[i-1] != z[i-1]], slots)
                self.assertEqual(a[slots[0]-1], base.records[187])
                self.assertEqual(z[slots[0]-1], base.records[87])
                self.assertEqual(copies[wave+"A"].slug,
                                 study.tables("ckan" if site == "dkan" else "dkan")[wave+"Z"].slug)
        with self.assertRaises(EvidenceError):
            study.position("WA", "sum")

    def test_local_guards(self):
        found = SimpleNamespace(ok=True, value=SimpleNamespace(skipped=0, truncated=False, handles=[]))
        with patch.object(seed_procurement, "local_admin") as admin, patch.object(
                seed_procurement, "check_project") as check, patch.object(
                grant_order, "connect") as conn, patch.object(seed_procurement, "dkan") as create:
            conn.return_value.enumerate.return_value = found
            with self.assertRaises(EvidenceError):
                grant_order.create("remote", boundary=True)
            admin.assert_not_called()
            found.value.handles = ["dataset-ps-grants-417"]
            with patch.object(grant_order, "choose", return_value=[]), self.assertRaises(EvidenceError):
                grant_order.create("dkan", boundary=True)
            found.value.handles = []
            with self.assertRaises(EvidenceError):
                grant_order.create("dkan", boundary=True)  # changes default sample
            create.assert_not_called()
            with patch.object(grant_order, "choose", return_value=[]):
                grant_order.create("dkan", boundary=True)
            check.assert_called_with("dkan")
            create.assert_called_once_with("grant-boundary-dkan")

    def test_schedule(self):
        blocks = study.schedule()
        self.assertEqual(len(set(blocks)), 32)
        self.assertEqual(Counter(b.split("-")[2] for b in blocks), {b: 8 for b in "CDWB"})
        self.assertEqual(blocks[0], "gem-DK-C-swapped")
        self.assertEqual(blocks[8], "gem-DK-D-original")
        for pair in study.SITES:
            runs = [b.split("-")[2:] for b in blocks if b.startswith(pair)]
            self.assertEqual(runs[0][1], "swapped" if pair.endswith("DK") else "original")
            self.assertEqual(runs[1][1], runs[2][1])
            self.assertNotEqual(runs[4][1][1], runs[6][1][1])
            for wave, arm in runs[4::2]:
                self.assertEqual(arm.endswith("A"), (wave == "W") == pair.startswith("gem"))
        self.assertEqual(Counter(b.split("-")[2] for b in blocks[16::4]), {"W": 2, "B": 2})
        self.assertEqual(Counter(b[-1] for b in blocks[16::4]), {"A": 2, "Z": 2})

    def rows(self, op="minimum", attempt=1):
        for i, block in enumerate(study.schedule()):
            model, site, wave, arm = block.split("-")
            if model == "gem" and site == "DK" and (wave in "CD") == (op == "row-count"):
                yield dict(model=model, site=site, wave=wave, arm=arm, method="mcp", attempt=attempt, op=op,
                           first=i % 2 == 0, other=False, outcome="wrong", target="row", hundred=True,
                           total=True, errors=0)

    def test_counts(self):
        rows = list(self.rows("row-count"))
        rows[0].update(outcome="correct", errors=1)
        rows[1].update(total=False)
        rows[2].update(outcome="limit")
        rows[3].update(outcome="correct")
        z = stats.counts(rows)
        self.assertEqual(z["C"]["copy"]["graded"]["gain"], 1)
        self.assertEqual(z["C"]["totals"]["gain"], 1)
        self.assertEqual(z["C"]["errors"]["gain"], 1)
        self.assertEqual(z["D"]["order"]["scheduled"]["loss"], 1)
        self.assertEqual(z["D"]["order"]["graded"]["n"], 0)
        self.assertEqual(z["swapped"]["graded"]["ties"], 1)
        self.assertEqual(z["original"]["graded"]["n"], 0)
        with self.assertRaises(EvidenceError):
            stats.counts(rows[:-1])
        with self.assertRaises(EvidenceError):
            stats.counts(rows + rows[:1])

    def test_contrast(self):
        rows = list(self.rows()) + list(self.rows("maximum"))
        for r in rows:
            if r["arm"] == "BA":
                r.update(outcome="correct", target="value")
            if r["arm"] == "BZ" and r["op"] == "maximum":
                r.update(outcome="correct", target="unknown")
        z = stats.extrema(rows)
        self.assertEqual(z["graded"]["net"], 1)
        self.assertIsNone(z["graded"]["clears"])
        self.assertEqual(z["row"]["W"]["n"], 1)
        self.assertEqual(z["row"]["net"], -1)
        self.assertEqual(z["value"]["net"], 0)
        self.assertEqual(z["W"]["row"]["n"], 2)
        rows[0].update(outcome="limit", hundred=False)
        rows[4].update(other=True)
        z = stats.extrema(rows)
        self.assertEqual(z["graded"]["W"]["n"], 0)
        self.assertEqual(z["scheduled"]["W"]["n"], 2)
        self.assertIsNone(z["hundred"]["clears"])
        self.assertEqual(z["hundred"]["W"]["n"], 0)
        self.assertEqual(z["row"]["W"]["n"], 1)
        rows[0].update(target="not-seen")
        self.assertEqual(stats.extrema(rows)["row"]["net"], 0)

    def test_maximum_direction(self):
        rows = list(self.rows("maximum"))
        next(r for r in rows if r["arm"] == "BZ")["outcome"] = "correct"
        self.assertEqual(stats.extrema(rows)["B"]["graded"]["gain"], 1)

    def test_threshold(self):
        rows = [r for n in range(12) for r in self.rows(attempt=n+1)]
        for i in (0, 1):
            next(r for r in rows if r["attempt"] == i+1 and r["arm"] == "BA").update(outcome="correct")
            self.assertEqual(stats.extrema(rows)["graded"]["clears"], bool(i))

    def test_actual_page(self):
        page = dict(rows=100, rows_kept=100, offset=0, clipped=False, scope="page")
        self.assertTrue(stats.first_hundred(page))
        for change in (dict(scope="sample"), dict(offset=None), dict(offset=100), dict(rows=101),
                       dict(rows_kept=99), dict(partial=True), dict(clipped=True)):
            self.assertFalse(stats.first_hundred(dict(page, **change)))

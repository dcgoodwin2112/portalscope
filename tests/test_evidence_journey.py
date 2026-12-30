"""Independent checks against scripted grant controls. No portal or model connections."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from opendata_agent_check.discovery import rehearsal as lab, written_evidence as written
from opendata_agent_check.workspace import discovery, grant_review as review
from opendata_agent_check.workspace.api import public
from opendata_agent_check.workspace.grant_comparison import comparisons
from opendata_agent_check.workspace.engine import Problem


def matched(a, b):
    return comparisons(b, public(b)["evidenceReview"], public(a))[0]


class Journey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.control = lab.record("control", ["ckan"])
        cls.suite = lab.record("suite", ["ckan", "dkan"])

    def test_fixture(self):
        self.assertTrue(written.current())
        audit = public(self.suite)["evidenceReview"]
        self.assertEqual(audit["counts"]["measured"], 48)
        self.assertEqual(audit["counts"]["summary"], 12)
        self.assertEqual(audit["counts"]["fullRows"], 20)
        self.assertEqual(audit["counts"]["repeated"], 100)
        self.assertIn("Scripted rehearsal", audit["note"])
        for row, trial in zip(self.suite["view"]["rows"], audit["trials"], strict=True):
            c = trial["coverage"]
            self.assertEqual(c["covered"], row["covered"])
            self.assertEqual(trial["submissions"][-1]["passed"], row["passed"])
            if row["arm"] == "optimized":
                self.assertTrue(c["sufficient"] and c["summary"])
                self.assertEqual(c["covered"], 0)
                self.assertIn("Verified summary", trial["lines"][0])
            if row["arm"] == "native":
                self.assertEqual(trial["diagnosis"], "no_data")
            if row["arm"] != "guided":
                continue
            self.assertEqual(trial["diagnosis"], dict(unique="supported", triple="overlap", groups="empty",
                             missing="recovered", copies="calculation", mixed="supported")[row["case"]])
            if row["case"] == "triple":
                step, = c["steps"]
                self.assertEqual((step["calls"], step["added"], step["repeated"], step["remaining"]),
                                 ([3, 4], 150, 50, 52))
            if row["case"] == "mixed":
                self.assertEqual((c["needed"], c["outside"], c["remaining"]), (198, 4, 0))
            if row["case"] == "missing":
                self.assertEqual([(s["covered"],s["sufficient"],s["passed"]) for s in trial["submissions"]],
                                 [(100, False, False), (202, True, True)])
                self.assertEqual([s["request"] for s in c["steps"]], [4,6])
            if row["case"] == "copies":
                self.assertIn("Check calculation", trial["lines"][-1])
        for group in audit["contrasts"]:
            if group["right"] == "continuation":
                self.assertEqual((group["gained"], group["lost"], group["decision"]), (3, 1, "loss"))
                self.assertEqual(group["bounds"], [2,2])
                self.assertIn("Lost pass", next(p["label"] for p in group["pairs"] if p["change"] == -1))
            else:
                self.assertEqual(group["decision"], "gain")

    def test_reject(self):
        for field, value in (("contract","foreign"), ("version", 1), ("extra", "private"), ("confirmed",[1]),
                             ("confirmed",[3,3]), ("turns",[True,2,3,4,5]), ("turns",[1,2,4,3,5]),
                             ("turns",[1,2,3,4,6]), ("answers", [])):
            r = deepcopy(self.control)
            rows = r["view"]["rows"]
            rows[0]["evidenceTrace"][field] = value
            r["view"] = discovery.snapshot(r["settings"], rows, [])
            with self.assertRaises(Problem, msg=field):
                discovery.restore(r)
        for field, value in (("request", True), ("request",5), ("text","private"), ("format",False),
                             ("example",1), ("counts",False)):
            r = deepcopy(self.control)
            rows = r["view"]["rows"]
            rows[0]["evidenceTrace"]["answers"][0][field] = value
            r["view"] = discovery.snapshot(r["settings"], rows, [])
            with self.assertRaises(Problem, msg=field):
                discovery.restore(r)

    def test_old_or_uncertain(self):
        for trace, state in ((None, "not_recorded"), (dict(version=written.VERSION, unavailable=True), "unavailable"),
                             (dict(contract="0"*64), "different_contract"), (dict(confirmed=[3,5]), "uncertain")):
            r = deepcopy(self.control)
            row = r["view"]["rows"][0]
            if trace is None:
                del row["evidenceTrace"]
            elif "version" in trace:
                row["evidenceTrace"] = trace
            else:
                row["evidenceTrace"].update(trace)
            discovery.validate_cell(row, 1)
            t = review.trial(row, "")
            self.assertEqual(t["diagnosis"], state)
            self.assertTrue(row["passed"])
            if state == "uncertain":
                self.assertEqual(t["coverage"]["covered"], 102)
                self.assertEqual(t["coverage"]["unconfirmed"], 1)
            else:
                self.assertNotIn("covered", t["coverage"])
            self.assertEqual(matched(self.control, r)["decision"], "hold")
        self.assertEqual(review.trial({}, "", True)["diagnosis"], "incomplete")
        with patch.object(written, "current", return_value=False):
            self.assertEqual(matched(self.control, self.control)["measured"], 0)
        with patch.object(written, "marks", side_effect=ValueError("private")):
            cell = lab.cell(next(discovery.jobs(self.control["settings"])), "complete")
            self.assertTrue(cell["passed"])
            self.assertEqual(cell["evidenceTrace"], dict(version=written.VERSION, unavailable=True))

    def test_scoped_native_calls(self):
        for site in ("ckan", "dkan"):
            job = dict(model=lab.MODEL, site=site, case="mixed", arm="guided")
            r = lab.cell(job, "filtered")
            self.assertTrue(r["filtered"] and r["passed"])
            for keys in (["currency","currency","fiscal_year"], ["fiscal_year","currency"]):
                # Identical selected rows, counts and flags. Only the keys are noncanonical.
                altered = deepcopy(r)
                altered["path"][2]["filters"] = keys
                with self.assertRaises(lab.api.native.EvidenceError):
                    discovery.validate_cell(altered, 1)
            t = review.trial(r, "")
            self.assertEqual([s["added"] for s in t["coverage"]["steps"]], [100,98])
            self.assertEqual((t["coverage"]["covered"], t["coverage"]["outside"]), (198,0))
            bad = lab.cell(job, "invalid")
            self.assertEqual((bad["gets"], bad["refused"], bad["covered"], bad["passed"]), (2,1,0,False))
            self.assertEqual(review.trial(bad, "")["diagnosis"], "no_data")
        for patch_value in (dict(offset=True),dict(offset=-50,limit=1000,rows=50),dict(limit=False),
                            dict(filters=["currency","currency"]),dict(filters=["unknown"]),dict(filters={}),
                            dict(filters=["fiscal_year","currency"])):
            r = deepcopy(self.control)
            rows = r["view"]["rows"]
            rows[0]["path"][2].update(patch_value)
            r["view"] = discovery.snapshot(r["settings"], rows, [])
            with self.assertRaises(Problem):
                discovery.restore(r)

    def test_echo(self):
        for site in ("ckan","dkan"):
            fixture = lab.Fixture(site, "mixed", None)
            path = lab.script(site, "mixed", "filtered")[2][0][1]["url"]
            request = lab.api.route(site,"mixed",path)
            doc = fixture.document(request.path, request.args)
            self.assertEqual(lab.api.page(doc,site,"mixed",request)["total"],198)
            for edit in ("drop","wrong","rows"):
                changed = deepcopy(doc)
                if site == "ckan":
                    q = changed["result"]
                    if edit == "rows":
                        q["records"][0] = lab.study.generate("mixed")[0]
                    elif edit == "drop":
                        del q["filters"]
                    else:
                        q["filters"]["currency"] = "CAD"
                else:
                    q = changed["query"]
                    if edit == "rows":
                        changed["results"][0]["fiscal_year"] = "2024"
                    elif edit == "drop":
                        del q["conditions"]
                    else:
                        q["conditions"].reverse()
                with self.assertRaises(lab.api.native.EvidenceError):
                    lab.api.page(changed,site,"mixed",request)
            invalid = (['filters={"currency":"USD","currency":"USD"}', 'filters={"fiscal_year":2025.0}']
                       if site=="ckan" else ["conditions[1][property]=currency&conditions[1][value]=USD",
                           "conditions[0][property]=currency&conditions[0][value]=USD&conditions[0][operator]=!="])
            for extra in invalid:
                with self.assertRaises(lab.api.Unsupported):
                    lab.api.route(site, "mixed", path.split("offset=")[0]+extra)
        r = deepcopy(self.suite)
        rows = r["view"]["rows"]
        mixed = next(x for x in rows if x["case"]=="mixed" and x["arm"]=="guided")
        mixed["path"][3]["filters"] = ["currency","fiscal_year"]
        r["view"] = discovery.snapshot(r["settings"], rows, [])
        with self.assertRaises(Problem):
            discovery.restore(r)

    def test_stop_and_filter(self):
        for site in ("ckan", "dkan"):
            job = dict(model=lab.MODEL, site=site, case="mixed", arm="guided")
            r = lab.cell(job, "cut")
            self.assertFalse(r["finished"])
            t = review.trial(r, "")
            self.assertEqual(t["diagnosis"], "withheld")
            self.assertEqual(t["coverage"]["outsidePath"], 1)
            self.assertEqual(t["coverage"]["covered"], 0)
            self.assertEqual(t["stop"], "tool-calls")
            page = dict(filters=["currency","fiscal_year"], offset=100, limit=100, rows=98)
            self.assertEqual(len(written.page("mixed",page)), 98)
            fixture = lab.Fixture(site, "mixed", lab.Script(lab.script(site,"mixed","complete")))
            with patch.object(lab.study, "connect", return_value=fixture), patch.object(
                    lab.study, "inspect", return_value=("",lab.study.generate("mixed"))):
                raw = lab.study.run(job, identifier=lab.MODEL)
            with self.assertRaises(lab.api.native.EvidenceError):
                discovery.project(dict(raw, identifier="different"), job, 1)
            row = discovery.project(raw, job, 1)
            self.assertEqual(review.trial(row, "")["diagnosis"], "supported")

    def test_headline(self):
        g = public(self.suite)["evidenceReview"]["contrasts"]
        h = review.headline(g)
        self.assertEqual((h["decision"], h["lossGroups"]),("loss",2))
        self.assertIn("Scripted rehearsal", h["label"])
        for group in g:
            for pair in group["pairs"]:
                for key, arm in (("beforeRow","left"), ("afterRow","right")):
                    row = self.suite["view"]["rows"][pair[key]-1]
                    self.assertEqual((group[arm], group["site"]), (row["arm"], row["site"]))
        for missing in (True,False):
            r = deepcopy(self.control)
            rows = r["view"]["rows"]
            if missing:
                del rows[0]["searchTrace"]
            else:
                rows[0]["evidenceTrace"]["answers"] = [None]
            r["view"] = discovery.snapshot(r["settings"], rows, [])
            with self.assertRaises(Problem):
                discovery.restore(r)

    def test_outcomes(self):
        r = self.control["view"]["rows"][0]
        for k in ("counts", "example", "calculation"):
            self.assertEqual(review.trial(dict(r, passed=False, **{k:False}), "")["diagnosis"], k)
        self.assertEqual(review.trial(dict(r, format=False), "")["diagnosis"], "supported")
        self.assertEqual(review.trial(dict(r, finished=False, reason="time"), "")["diagnosis"], "stopped")
        self.assertEqual(review.trial(dict(r, finished=False, covered=0), "")["diagnosis"], "indeterminate")
        self.assertEqual(review.trial(dict(r, passed=False), "")["diagnosis"], "indeterminate")

    def test_limits(self):
        for key, value in (("workers", 2), ("timeout", 240), ("trial_seconds", 120), ("reply_tokens", 8192)):
            r = deepcopy(self.control)
            r["settings"][key] = value
            g = matched(self.control, r)
            self.assertEqual((g["decision"], g["excluded"], g["bounds"]), ("hold",6,[-6,6]))
            self.assertIsNone(g["before"])
            self.assertEqual(g["pairs"][0]["excluded"], "limits")
        r = deepcopy(self.control)
        r["view"]["rows"][0]["parallel"] = 2
        group = matched(self.control,r)
        self.assertEqual(group["measured"],5)
        pair, = [p for p in group["pairs"] if p.get("excluded")]
        self.assertEqual(pair["differences"][0]["setting"],"actualParallel")
        self.assertEqual(matched(self.control,dict(self.control,imported=False))["measured"],0)
        self.assertEqual(matched(self.control,dict(self.control,state="failed"))["decision"],"hold")
        r = deepcopy(self.control)
        r["settings"]["models"] = ["other"]
        for row in r["view"]["rows"]:
            row["model"] = "other"
        self.assertEqual(matched(self.control,r)["excluded"],12)

    def test_hidden_loss(self):
        for cause in ("history","limits","source"):
            r = deepcopy(self.control)
            cell = lab.cell(next(discovery.jobs(r["settings"])), "wrong")
            r["view"]["rows"][0] = cell
            if cause == "history":
                cell["evidenceTrace"]["confirmed"] = []
            elif cause == "limits":
                r["settings"]["timeout"] = 60
            else:
                r["imported"] = False
            g = matched(self.control,r)
            self.assertEqual((g["lost"],g["excludedLosses"],g["decision"]), (0,1,"loss"))
            self.assertIn("Lost pass outside", " ".join(p["label"] for p in g["pairs"]))

    def test_controls(self):
        a = self.control
        for name, verdict in (("repeat","retain"), ("extra","cost"), ("limits","hold"), ("partial","hold")):
            b = lab.record(name, ["ckan"])
            g = matched(a,b)
            self.assertEqual(g["decision"], verdict)
            if name == "extra":
                self.assertEqual(g["after"], dict(requests=42, reads=36, tokens=630, estimated=0, seconds=0))
            if name == "partial":
                self.assertEqual(g["bounds"], [-1,0])
                self.assertEqual(matched(b,a)["bounds"], [0,1])
            self.assertIn(g["note"], discovery.summary(b,a,discovery.paired(a["view"]["rows"],b["view"]["rows"])))
        b = deepcopy(a)
        b["view"]["rows"][0]["seconds"] = 1
        self.assertEqual(matched(a,b)["decision"],"retain")
        b["view"]["rows"][0].update(seconds=0, estimated=20)
        self.assertEqual(matched(a,b)["after"]["tokens"], 560)

    def test_offline(self):
        with TemporaryDirectory() as tmp, patch("socket.socket.connect", side_effect=AssertionError), \
                patch("socket.getaddrinfo", side_effect=AssertionError):
            root = Path(tmp)/"saved"
            ids = lab.build(root)
            lab.verify(root, ids)
            self.assertEqual(len(list(root.glob("*.json"))),12)
            with self.assertRaises(FileExistsError):
                lab.build(root)
            raw = "".join(f.read_text() for f in root.glob("*.json"))
            for text in ("award_ids", "predicted", "http:", "https:", "/api/", "grant-source",
                         lab.api.dataset("ckan","mixed"), lab.study.table("ckan","unique")):
                self.assertNotIn(text,raw)
            original = root/(ids["dkan"]["control"]+".json")
            original.write_bytes(original.read_bytes()+b" ")
            with self.assertRaises(ValueError):
                lab.verify(root, ids)

"""Verify public synthetic procurement records without launching a study."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from opendata_agent_check import compare
from opendata_agent_check.fetcher import Fetcher
from opendata_agent_check.results import Results
from opendata_agent_check.tasks import questions, record, runner, shown, solver
from opendata_agent_check.workspace import experiments, grading, procurement as p, reports
from opendata_agent_check.workspace.api import Actions
from opendata_agent_check.workspace.engine import Workspace, request_view, save
from tools import procurement as raw, procurement_views as views, procurement_rounds as rounds
from tools import procurement_schedules as paired

TARGETS = dict(rows=("physical_rows","count"), awards=("awards_2025","count"),
               active=("active_year_end","count"), amendments=("amendments_2025","sum"),
               value=("active_year_end","sum"), payments=("payments_2025","count"), paid=("payments_2025","sum"))


def archive(test, *, execute=True, guide=False, model="local-test"):
    """One historical question, one attempted tool call, no provider or portal connection."""
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    root = Path(tmp.name)
    key = "a" * 16
    folder = root / key
    folder.mkdir()
    rid, (_, dataset) = next((k, v) for k, v in p.TABLES["ckan"].items() if v[0] == "maple-annual")
    inputs = dict(dataset=dataset, dataset_title="Maple", resource=rid, resource_title="Annual",
                  wording=raw.QUESTIONS["amendments"],
                  grading=dict(mode="supplied", rule="number", author="PortalScope",
                               source="Synthetic procurement ledger maple", reviewed="2026-12-18"))
    prompt = dict(id="q1", template="hand", sentence=inputs["wording"], grading=inputs["grading"],
                  fields=dict(questions.make("row-count", inputs).fields))
    raw_questions = json.dumps(dict(questions=[dict(id="q1", template="hand", kind="number", inputs=inputs)])).encode()
    (folder / "questions.json").write_bytes(raw_questions)
    url = p.ORIGINS["ckan"] + "/"
    settings = dict(url=url, model=model, trace=False, selected=["q1"], conditions=["fetch-guided"], attempts=1,
                    aggregates=execute, scope_guide=guide, budget=50, tokens=10000, seconds=600)
    call = dict(trial=1, turn=1, call=1, tool=p.NAME, state="refused", requests=[], shown=False)
    log = []
    if execute:
        receipt = dict(scope="amendments_2025", operation="sum", selected=["P11", "P12", "P14", "P17", "P19"], result=-950)
        call.update(state="returned", requests=[1], verified=True, data=True, clipped=False, shown=True,
                    answerAgrees=True, calculation=receipt)
        log.append(dict(seq=1, method="GET", sent=True, status=200, bytes=500, elapsed_ms=1, truncated=False,
                        outcome="response", purpose="task-fetch", url=url + "api/3/action/datastore_search", detail=""))
    journeys = [dict(trial=1, number=1, attempt=1, condition="fetch-guided", turns=2, calls=[call], sent=True)]
    (folder / "requests.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
    grading.write_private(folder, p.PROOF, experiments.digest(json.dumps(journeys, sort_keys=True).encode()))

    fetcher = Fetcher(url, allow_private=True)
    fetcher.log.entries.extend(log)
    results = Results(fetcher, target=url)
    results.set_platform("ckan", "2", "api")
    result = runner.TaskResult(
        questions=[runner.Admitted("q1", "hand", "asked", fingerprint="b" * 64)],
        conditions={"fetch-guided": dict(available=True, reason=None, closed=None)}, guidance="adapter",
        trials=[solver.Trial("q1", "fetch-guided", outcome="correct", turns=2, requests=2, tool_calls=1)],
        bounds=dict(trials=1, model_requests=12, tokens_allowance=10000, portal_requests=50, mcp_calls=0, mcp_requests=0),
        used=dict(tokens_recorded=10, model_requests_written=2, model_requests_charged=2,
                  portal_requests=len(log), mcp_calls=0, mcp_requests=0))
    section = record.section(result, model=SimpleNamespace(provider="openai", name=model), hosted="operator", local=True,
                             model_id=record.identity("openai", model, experiments.BASE), redactor=fetcher.redactor,
                             options=runner.Options(conditions=("fetch-guided",)), questions_sha256=experiments.digest(raw_questions))
    if execute:
        section.update(aggregate_tools="procurement-v1", aggregate_questions=["q1"])
    if guide:
        section["scope_guide"] = "procurement-scopes-brief-v1" if guide == "brief" else "procurement-scopes-v2"
    results.set_tasks(section)
    body = json.dumps(results.document()).encode()
    (folder / "results.json").write_bytes(body)
    doc = compare.parse(body)
    view = dict(questions=[prompt], platform="ckan", journeys=journeys, tasks=experiments.project(doc, [prompt]))
    row = dict(kind="agent", state="finished", id=key, nonce="c" * 32, seq=1, imported=False, label="", started=0, elapsed=1,
               digest=experiments.digest(body), settings=settings, view=view, requests=[request_view(r) for r in log])
    save(root / (key + ".json"), row)
    workspace = Workspace(root)
    test.addCleanup(workspace.close)
    test.assertEqual(workspace.records[key]["state"], "finished")
    test.assertEqual(workspace.docs[key], doc)
    return workspace, workspace.records[key], doc


class Verified(unittest.TestCase):
    def test_all_scopes(self):
        tables = views.tables() | views.tables(True) | views.annual_tables()
        tables.update(views.transfer_tables())
        self.assertEqual({k:p.source_hash(t.records[::-1]) for k,t in tables.items()}, p.SOURCES)
        for site, pins in p.TABLES.items():
            self.assertEqual(len(pins),16)
            self.assertEqual({name for name,_ in pins.values()},set(tables))
            for rid, (name,dataset) in pins.items():
                prompt = dict(template="hand", grading=dict(mode="supplied",rule="number"),
                              fields=dict(dataset_id=dataset, table_id=rid))
                self.assertTrue(p.eligible(p.ORIGINS[site]+"/",site,prompt))
                self.assertFalse(p.eligible(p.ORIGINS[site]+"/sub/",site,prompt))
                self.assertFalse(p.eligible(p.ORIGINS[site]+"/",site,dict(prompt,grading={"mode":"manual"})))
                prompt["fields"]["dataset_id"] = "wrong"
                self.assertFalse(p.eligible(p.ORIGINS[site]+"/",site,prompt))
        for ledger in raw.CASES:
            case = ledger+"-round-1"
            for label in rounds.order(case):
                key = label.split("-")[1]
                name = rounds.resource(case,label)
                kind = name.partition("-")[2] or "raw"
                receipt = p.calculate(kind, tables[name].records[::-1], *TARGETS[key])
                self.assertEqual(receipt["result"], raw.EXPECTED[ledger][list(raw.QUESTIONS).index(key)])
                if key=="amendments" and kind!="contracts":
                    self.assertEqual(receipt["selected"], (["P11","P12","P14","P17","P19"] if ledger=="maple"
                                                           else ["T07","T09","T11","T17"]))
        self.assertFalse(p.allowed("contracts","amendments_2025","count"))
        self.assertFalse(p.allowed("annual","payments_2025","sum"))
        self.assertFalse(p.allowed("raw","physical_rows","sum"))

    def test_page(self):
        table = views.annual_tables()["maple-annual"]
        for site in p.TABLES:
            rid = next(k for k,(v,_) in p.TABLES[site].items() if v=="maple-annual")
            columns = list(table.notes)
            if site=="dkan":
                data = dict(query=dict(limit=100,offset=0,properties=columns,count=True,resources=[dict(id=rid,alias="t")]),
                            schema={rid:dict(fields=columns)}, count=5,
                            results=[dict(r,signed_change=str(r["signed_change"])) for r in table.records])
                query,rows = data["query"],data["results"]
                bad = dict(conditions=["x"],offset=1,limit=99,count=1,resources=[],properties=columns[:-1])
            else:
                data = dict(success=True,result=dict(limit=100,offset=0,resource_id=rid,include_total=True,
                            total_was_estimated=False,total=5,fields=[dict(id=k) for k in ["_id",*columns]],
                            records=[dict(r,_id=n) for n,r in enumerate(table.records)]))
                query,rows = data["result"],data["result"]["records"]
                bad = dict(filters={"x":1},offset=False,limit=90,include_total=1,total=True,records_truncated=True,
                           total_was_estimated=True,resource_id="other")
            self.assertEqual(p.validate_page(site,rid,data),table.records)
            for k,v in bad.items():
                with patch.dict(query,{k:v}), self.assertRaises(p.EvidenceError):
                    p.validate_page(site,rid,data)
            for value in (True,0,0.0,"001","-1300.0",None):
                with patch.dict(rows[0],signed_change=value), self.assertRaises(p.EvidenceError):
                    p.validate_page(site,rid,data)
            rows.pop()
            with self.assertRaises(p.EvidenceError):
                p.validate_page(site,rid,data)

    def test_archived_results(self):
        workspace, row, doc = archive(self)
        lines = reports.model_summary(row, row, dict(models=["A", "B"], conditions=[], coverage=[]))
        self.assertIn("optional PortalScope counts", str(lines))
        self.assertIn("Results delivered in 1 of 1", str(lines))
        self.assertNotIn("-950", str(lines))
        for bad in [{"aggregate_questions": []}, {"aggregate_tools": "grants-v1"}, {"aggregate_questions": ["bad"]}]:
            copy = deepcopy(doc)
            copy["tasks"].update(bad)
            with self.assertRaises(compare.CompareError):
                compare.parse(json.dumps(copy).encode())
        grouped = deepcopy(doc)
        grouped["tasks"]["questions"][0].update(answer_format=shown.LINE, prompt_version=shown.version(shown.LINE))
        grouped["tasks"]["trials"][0]["answer_quality"] = dict(facts=True, format=True)
        with self.assertRaises(compare.CompareError):
            compare.parse(json.dumps(grouped).encode())

        for what in ("requests", "sentence", "table", "receipt"):
            changed = deepcopy(row)
            if what == "requests":
                changed["requests"] = []
            elif what == "sentence":
                changed["view"]["questions"][0]["sentence"] = "Changed"
            elif what == "table":
                changed["view"]["questions"][0]["fields"]["table"] = "Changed"
            else:
                changed["view"]["journeys"][0]["calls"][0]["calculation"]["result"] = 0
            experiments.restore(workspace, changed)
            self.assertEqual(changed["state"], "failed", what)
        Actions(workspace).remove(row["id"])
        self.assertFalse((workspace.root / row["id"]).exists())

    def test_audit(self):
        from tools import verified_procurement_results as results
        tables = views.tables() | views.tables(True) | views.annual_tables()
        for name,table in tables.items():
            ledger,_,kind = name.partition("-")
            kind = kind or "raw"
            for scope in p.SCOPES[kind]:
                for operation in ("count","sum"):
                    if p.allowed(kind,scope,operation):
                        self.assertEqual(p.calculate(kind,table.records,scope,operation),
                                         results.oracle(ledger,kind,scope,operation))
        _, row, _ = archive(self)
        trial, = row["view"]["tasks"]["trials"]
        path, = row["view"]["journeys"]
        meta = dict(site="ckan",ledger="maple",question="amendments",representation="annual",round=1)
        results.audit(meta,trial,path,row)
        self.assertTrue(meta["calculations"][0]["intended"])
        c = path["calls"][0]
        for change in [dict(requests=[]), dict(shown=False), dict(answerAgrees=False), dict(verified=False),
                       dict(calculation=dict(c["calculation"],selected=["only"])),
                       dict(calculation=dict(c["calculation"],result=950))]:
            with patch.dict(c,change), self.assertRaises((ValueError,p.EvidenceError)):
                results.audit(meta,trial,path,row)

    def test_pairs(self):
        from .test_procurement_annual import matrix
        from tools import verified_procurement_results as results
        data = [dict(x,arm=arm, run=f'{int(x["run"],16)+i*100:016x}', calculations=[],
                     first_choice=False, requested=0, estimated=False, tokens=0, calls=0)
                for i,arm in enumerate(results.ARMS) for x in matrix()]
        data[1]["outcome"] = "wrong"
        data[2]["outcome"] = "other"
        data[339]["outcome"] = "no-answer"
        pairs,controls = results.match(data[::-1])
        self.assertEqual(results.counts(pairs),(310,310,311,1,1))
        self.assertEqual(len(controls),24)
        self.assertEqual(results.stability(pairs),dict(improved=1,declined=1,tied=101,incomplete=1))
        html = results.index(data)
        self.assertEqual(html.count("<a href="),24)
        self.assertIn("Gemma 4 E2B · Contract snapshot",html)
        self.assertIn("CKAN · 3",html)
        self.assertIn("DKAN · 3",html)
        for bad in (data[:-1],data+[data[0]],[dict(data[0],round=99)]+data[1:]):
            with self.assertRaises(p.EvidenceError):
                results.match(bad)

    def test_digests(self):
        record = dict(view=dict(journeys=[dict(calls=[])]),requests=[])
        digest = paired.study.evidence_digest(record)
        record["requests"].append(dict(seq=1))
        self.assertNotEqual(digest,paired.study.evidence_digest(record))
        record["requests"].clear()
        record["view"]["journeys"][0]["calls"].append(dict(calculation=dict(result=123)))
        self.assertNotEqual(digest,paired.study.evidence_digest(record))

    def test_misses(self):
        from tools import verified_procurement_results as results
        other = dict(scope="awards_2025",operation="sum",agrees=True,intended=False,shown=True)
        hit = dict(scope="active_year_end",operation="sum",agrees=False,intended=True,shown=True)
        def trial(outcome,calls):
            return dict(question="value",verified=dict(outcome=outcome,calculations=calls,requested=len(calls)))
        group = [trial("wrong",[other,other]),trial("no-answer",[hit]),trial("no-answer",[]),
                 trial("other",[]),trial("correct",[hit])]
        self.assertEqual(results.choices(group),[("Active contract value","awards 2025","sum",1)])
        missed = results.misses(group)
        self.assertEqual(sum(missed.values()),3)
        self.assertEqual(missed["Answer matched a different operation or scope"],1)
        self.assertEqual(missed["Intended result delivered, final answer missed"],1)
        self.assertEqual(missed["No calculation requested"],1)

    def test_schedule(self):
        pairs = list(paired.paired_schedule())
        self.assertEqual(len(set(pairs)),24)
        self.assertEqual(len(pairs),24)
        self.assertEqual(sum(r==paired.PAIRED_ROOTS[0] for _,_,r in pairs[::2]),6)
        for left,right in zip(pairs[::2],pairs[1::2],strict=True):
            self.assertEqual(left[:2],right[:2])
            self.assertNotEqual(left[-1],right[-1])

from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from opendata_agent_check.aggregates import EvidenceError
from tools import transfer_score as s

r, lab = s.reader, s.lab
cases = lab.lab.cases


class Transfer(TestCase):
    def setUp(self):
        self.tasks, self.entries, self.files, self.cited = cases.cases()
        self.keys = list(self.entries)
        self.counts = s.p.prev.p.first.frequencies(self.entries)

    def decision(self, i, arm="paired", fixed="accepted"):
        task = self.tasks[i]
        k = self.keys[i if i < 16 else i-4]
        card = self.entries[k]
        base = s.p.prev.prior.evaluate("rescue", task, card, self.counts, dict(fixed=fixed), True)
        return r.check(task.question, card, self.files[k], fixed, base, arm)

    def test_scope(self):
        for i in range(20):
            with self.subTest(i=i):
                self.assertEqual(bool(self.tasks[i].key), i < 8 or 12 <= i < 16)
                self.assertEqual(self.decision(i)[0] == "accepted", i < 8 or 12 <= i < 16)
                for denial in ("invalid","mismatch","uncertain"):
                    self.assertEqual(self.decision(i, fixed=denial)[0], denial)
        for i in (1,2,4,6):
            self.assertEqual(self.decision(i, "previous")[0], "held")
        for i in (0,3,5,7):
            self.assertEqual(self.decision(i, "previous")[0], "accepted")
        self.assertEqual(self.decision(13), ("accepted", "affirmed"))
        self.assertEqual(self.decision(13,"previous")[0], "uncertain")
        self.assertEqual(self.decision(19), ("held","excluded"))
        self.assertEqual(self.decision(18)[1], "conflict_interval")
        self.assertEqual(self.decision(14), ("accepted", "model"))
        self.assertEqual(r.procedure_check(self.tasks[14].question, dict(
            description="Numbness is excluded.", title="Wrist - National")), "excluded")

    def test_pair(self):
        for i, expected in enumerate(["verified"]*8 + ["incomplete_pair"]*2 + ["missing_cell","incomplete_pair"]):
            q = self.tasks[i].question
            table = self.files[self.keys[i]]
            self.assertEqual(r.coverage(q, table), expected)
            self.assertEqual(r.coverage(q, None), "missing_file")
        self.assertEqual(r.coverage("National rate by sex",table),"ambiguous_pair")
        self.assertEqual(r.coverage("For Male and Male, national rate by sex",table),"ambiguous_pair")

    def test_identity(self):
        q = self.tasks[1].question
        table = deepcopy(self.files[self.keys[1]])
        _, fields, rows = table
        self.assertEqual(r.coverage(q, table), "verified")
        self.assertEqual(r.coverage(q.replace("tendon healing", "late tendon healing"), table), "incomplete_pair")
        rows.reverse()
        self.assertEqual(r.coverage(q, table), "verified")
        self.assertEqual(r.coverage(q.replace("2025", "2024"), table), "incomplete_pair")
        self.assertEqual(r.coverage(q.replace("OH", "MI"), table), "incomplete_pair")
        self.assertEqual(r.coverage(q.replace("tendon healing", "tendon revision"), table), "incomplete_pair")
        self.assertEqual(r.coverage(q.replace("Lake", "Delta"), table), "incomplete_pair")
        extra = deepcopy(rows[-2])
        extra[fields.index("Geography")] = "Union"
        self.assertEqual(r.coverage(q, (table[0], fields, rows + [extra])), "verified")
        self.assertEqual(r.coverage(q.replace("county","sex"), table), "missing_dimension")
        rows[0][fields.index("Geography Type")] = "County"
        self.assertEqual(r.coverage(q, table), "ambiguous_rows")
        rows.pop(0)
        for row in rows:
            if row[fields.index("Score")] == "0":
                row[fields.index("Measure ID")] = "WRONG"
        self.assertEqual(r.coverage(q,table), "mixed_measures")

    def test_age(self):
        card = self.entries[self.keys[13]]
        q = self.tasks[13].question
        self.assertIsNone(r.procedure_check(q.replace("months","days"), card))
        self.assertIsNone(r.procedure_check(q.replace("months","years"), card))
        self.assertIsNone(r.procedure_check(q.replace("2025","2024"), card))
        self.assertIsNone(r.procedure_check(q, card | dict(title="Conflicting series - State")))
        self.assertIsNone(r.procedure_check(q, card | dict(description=card["description"]+" Not reported.")))
        self.assertIsNone(r.procedure_check(q.replace("glare","nausea"), card))
        self.assertIsNone(r.procedure_check(q.replace("cataract","eyelid"), card))

    def grade(self, i, mutate=lambda items: None):
        hits = cases.PAIRS[i]
        items = [dict(group=g,value=v,field="Score",row=n) for g,(v,n) in reversed(hits.items())]
        mutate(items)
        rows = s.b.rows_for(self.files[self.keys[i]], self.tasks[i].state)
        return r.grade(r.normalize(dict(status="values", items=items),rows),hits)

    def test_answers(self):
        for i in range(8):
            self.assertTrue(self.grade(i)["supported"])
        for k, v in (("row",1),("field","Measure ID"),("value","99.2"),("group","Overall")):
            result = self.grade(1,lambda a: a[0].update({k:v}))
            self.assertFalse(result["supported"])
            self.assertEqual(result["factual"],k in ("row","field"))
        self.assertEqual(self.grade(1,lambda a:a[0].update(value="1"))["unmatchedClaims"],1)
        self.assertEqual(self.grade(1,lambda a:a[0].update(value="abc"))["numericClaims"],1)
        self.assertTrue(self.grade(1,lambda a:a[0].update(row=True))["invalid"])
        self.assertTrue(self.grade(1,lambda a:a[0].update(value=0))["invalid"])
        self.assertFalse(self.grade(1,lambda a:a.pop())["supported"])
        self.assertFalse(self.grade(1,lambda a:a[0].update(a[1]))["supported"])
        self.assertTrue(self.grade(1,lambda a:a[0].update(value="0.00"))["supported"])
        self.assertEqual(self.grade(1,lambda a:a[0].update(value="suppressed"))["correctGroups"],1)
        self.assertEqual(self.grade(1,lambda a:a[0].update(row=1))["citedGroups"],1)
        self.assertFalse(self.grade(1,lambda a:a[0].update(value="0.2"))["factual"])

    def test_malformed(self):
        self.assertIsNone(r.numeric(True))
        self.assertIsNone(r.numeric("12.5%"))
        self.assertEqual(r.normalize(dict(status="unavailable",items=[]),[])["status"],"unavailable")
        for bad in [None, [], {}, dict(status="values",items=[{},{}]),dict(status="unavailable",items=[0])]:
            self.assertEqual(r.normalize(bad,[])["status"],"invalid")
        x = r.normalize(dict(status="values", items=[dict(group="secret",value="12")]),[])
        self.assertNotIn("secret", str(x))
        self.assertEqual(x["numbers"],1)
        self.assertFalse(r.grade(x,{})["supported"])

    def test_assignment_and_cache(self):
        class Stub:
            def __init__(self):
                self.data = {}
            def use(self, stage, key, call):
                self.data.setdefault(stage, {})
                if stage == "select":
                    return 1
                if stage == "verify":
                    return "accepted"
                self.data[stage].setdefault(str(key), None)
                if not self.data[stage][str(key)]:
                    self.data[stage][str(key)] = call()[0]
                return self.data[stage][str(key)]
        task = self.tasks[1]
        def run(ids):
            return s.trial(Stub(), ["dkan",2,"oss",1], ["topic",None],task,{"topic":ids},
                           self.entries,self.files,self.counts,[],cases.PAIRS[1])
        raw = dict(status="values", items=[dict(group=g, value=v, row=n, field="Score")
                                          for g,(v,n) in cases.PAIRS[1].items()])
        with patch.object(s.b,"ask", return_value=(raw,123)) as ask:
            row = run([task.key])
            self.assertEqual(ask.call_count,1)
            self.assertEqual(ask.call_args.args[1].key,"")
            self.assertEqual(ask.call_args.args[1].expected,"")
            self.assertEqual(set(ask.call_args.kwargs),{"dataset","evidence"})
            self.assertTrue(row["results"]["paired"]["supported"])
            self.assertTrue(row["results"]["previous"]["vetoLoss"])
            self.assertFalse(row["results"]["paired"]["vetoLoss"])
            self.assertTrue(row["results"]["paired"]["firstRight"])
            row = run([])
            self.assertTrue(row["assigned"]["supported"])
            self.assertFalse(row["results"]["paired"]["supported"])

    def test_schedule(self):
        self.assertEqual(lab.schedule(1),lab.schedule(2)[::-1])
        self.assertEqual(len(set(lab.schedule(1))),40)
        with self.assertRaises(EvidenceError):
            s.report([], {}, 0)


    def test_matched(self):
        rows = []
        for site,j in s.b.BLOCKS:
            for model in s.b.MODELS:
                for i, task in self.tasks.items():
                    result = dict(wrong=False, number=False, unsupported=False, visible=True,
                                  supported=False, right=False, firstRight=False, vetoLoss=False,
                                  veto=False, factual=False, invalid=False, status="no_read", steps=[])
                    results = {a:dict(result) for a in s.ARMS}
                    if task.key:
                        results["paired"].update(supported=True, right=True, factual=True)
                    else:
                        results["semantic"].update(wrong=True, number=True, unsupported=True)
                    assigned = dict(result, correctGroups=0, citedGroups=0) if i < 8 else None
                    rows.append(dict(site=site,repeat=j,model=model,key=i,absent=not task.key,
                                     grouped=i<12,assigned=assigned,results=results))
        data = s.report(rows,{},1)
        self.assertEqual(len(data["cohorts"]),32)
        for x in data["comparisons"]:
            self.assertTrue(x["supportGain"])
            self.assertEqual(x["fewerUnsupported"],x["reference"]=="semantic")
            self.assertFalse(x["harm"])
        rows[0]["results"]["paired"]["wrong"] = True
        data = s.report(rows,{},1)
        self.assertTrue(data["comparisons"][0]["harm"])
        self.assertFalse(data["comparisons"][0]["supportGain"])
        with self.assertRaises(EvidenceError):
            s.report(rows[1:]+[rows[1]],{},1)

    def test_unchanged_generator(self):
        from unittest.mock import patch
        with patch.object(s.b,"ask",return_value=({"topic":"MIgraine"},22)):
            proposal = s.q.old.generator.generate("oss",self.tasks[0],"slots",{"query":"migraine"})
        self.assertIsNone(proposal["query"])
        with patch.object(s.b,"ask",return_value=({"topic":"bad value"},22)):
            proposal = s.q.old.generator.generate("oss",self.tasks[0],"slots")
        self.assertIsNone(proposal["query"])

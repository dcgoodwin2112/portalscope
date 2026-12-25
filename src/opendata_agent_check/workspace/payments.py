"""Anonymous grouped-answer measurements shared by the workspace and offline report."""
from importlib.resources import files
from itertools import product
import json

MODELS = {"gemma": "Gemma 4 E2B", "oss": "GPT-OSS 20B"}
SITES = ("dkan", "ckan")
LEDGERS = ("birch", "willow", "alder", "linden")
CONDITIONS = {"links": "Links", "summaries": "Summaries",
              "links-json": "Links + reminder", "summaries-json": "Summaries + reminder"}


def grouped(row):
    """The ordinary workspace supplies a target table. Do not infer discovery or a retry."""
    view, settings = row.get("view") or {}, row["settings"]
    questions = [q for q in view.get("questions", []) if q["template"] == "grouped-counts"
                 or q.get("grading", {}).get("rule") == "grouped-counts"]
    if not questions:
        return None
    scheduled = len(questions) * len(settings["conditions"]) * settings["attempts"]
    checks = [t["answer_quality"] for t in (view.get("tasks") or {}).get("trials", [])
              if t.get("answer_quality")]
    def count(field):
        return dict(passed=sum(c[field] is True for c in checks),
                    failed=sum(c[field] is False for c in checks),
                    unknown=sum(c[field] is None for c in checks))
    return dict(scheduled=scheduled, checked=len(checks), facts=count("facts"), format=count("format"),
                both=sum(c["facts"] is True and c["format"] is True for c in checks),
                discovery=None, recovery=None)


def summarize(rows):
    def stage(key):
        values = [r[key] for r in rows]
        return dict(facts=sum(v["facts"] is True for v in values),
                    wrong=sum(v["facts"] is False for v in values),
                    unknown=sum(v["facts"] is None and not v["incomplete"] for v in values),
                    compliant=sum(v["compliant"] is True for v in values),
                    both=sum(v["correct"] for v in values),
                    incomplete=sum(v["incomplete"] for v in values))
    return dict(starts=len(rows), catalogue=sum(r["catalogue"] for r in rows),
                found=sum(r["found"] for r in rows), delivered=sum(r["delivered"] for r in rows),
                first=stage("first"), final=stage("final"),
                retries=sum(r["sent"] for r in rows),
                recovered=sum(r["sent"] and r["final"]["correct"] for r in rows),
                supported=sum(r["evidence"] and r["final"]["correct"] for r in rows),
                tokens=sum(r["tokens"] for r in rows), estimated=sum(r["estimated"] for r in rows),
                retry_tokens=sum(r["retry_tokens"] for r in rows))


def checked(r, *, conditions=CONDITIONS, extra_errors=(), ledgers=LEDGERS):
    """Keep the packaged study and static report on the same public schema."""
    fields = set("model site ledger round condition catalogue found delivered evidence first final "
                 "eligible sent tokens estimated retry_tokens".split())
    if (type(r) is not dict or set(r) != fields or r["model"] not in tuple(MODELS)
            or r["site"] not in SITES or r["ledger"] not in ledgers or r["condition"] not in tuple(conditions)
            or type(r["round"]) is not int or r["round"] not in range(1,5)
            or any(type(r[k]) is not bool for k in ("catalogue","found","delivered","evidence","eligible","sent"))
            or any(type(r[k]) is not int or not 0 <= r[k] <= 2*10**10 for k in ("tokens","estimated","retry_tokens"))
            or r["retry_tokens"] > r["tokens"] or r["sent"] and not r["eligible"]
            or r["found"] and not r["catalogue"] or r["evidence"] and not r["found"]
            or r["delivered"] and not r["evidence"]):
        return False
    errors = ("auth","rate-limit","overloaded","bad-request","network","timeout","malformed",
              "tool-calls","turns","output-tokens","time","tokens","model-requests","data")
    for v in (r["first"], r["final"]):
        if (type(v) is not dict or set(v) != {"shape","facts","compliant","correct","incomplete","reason"}
                or type(v["incomplete"]) is not bool
                or v["correct"] is not (v["facts"] is True and v["compliant"] is True)):
            return False
        if v["incomplete"]:
            if v["reason"] not in errors+extra_errors or any(v[k] is not None for k in ("shape","facts","compliant")):
                return False
        elif (v["reason"] is not None or v["compliant"] is not (v["shape"]=="object")
              or v["shape"] not in ("object","vector","labeled","fenced","prefixed","empty","declined",
                                    "invalid-object","missing","masked")
              or (type(v["facts"]) is not bool if v["shape"] in ("object","vector","labeled","fenced","prefixed")
                  else v["facts"] is not None)):
            return False
    if not r["eligible"]:
        return not r["retry_tokens"] and r["first"] == r["final"]
    return (r["catalogue"] and r["first"]["compliant"] is False and r["first"]["shape"] not in ("declined","masked","missing")
            and (r["sent"] or r["final"]["incomplete"] and not r["retry_tokens"]))


def compare(rows, model="", site="", ledger="", matched=False):
    from .engine import Problem
    for value, allowed in ((model, MODELS), (site, SITES), (ledger, LEDGERS)):
        if type(value) is not str or value and value not in allowed:
            raise Problem("Choose a listed study filter.")
    if type(matched) is not bool:
        raise Problem("Choose all starts or matched cases.")
    cases = {}
    for r in rows:
        if not checked(r):
            raise Problem("Invalid public study measurement.")
        key = (r["model"], r["site"], r["ledger"], r["round"])
        group = cases.setdefault(key, {})
        if r["condition"] in group:
            raise Problem("Duplicate study assignment.")
        group[r["condition"]] = r
    if (set(cases) != set(product(MODELS, SITES, LEDGERS, range(1, 5)))
            or any(g.keys() != CONDITIONS.keys() for g in cases.values())):
        raise Problem("Incomplete study matrix.")
    selected = [g for (m,s,l,_),g in sorted(cases.items())
                if (not model or model == m) and (not site or site == s) and (not ledger or ledger == l)]
    common = [g for g in selected if not any(r[k]["incomplete"] for r in g.values() for k in ("first","final"))]
    cohort = common if matched else selected
    return dict(study="catalogue-payments-v1", models=MODELS, sites=list(SITES), ledgers=list(LEDGERS),
                labels=CONDITIONS, planned=len(selected), comparable=len(common), matched=matched,
                conditions={c:summarize([g[c] for g in cohort]) for c in CONDITIONS},
                trials=[g[c] for g in cohort for c in CONDITIONS])


def saved(model="", site="", ledger="", matched=False):
    """Only the packaged snapshot is available. No caller-supplied path or trace."""
    data = files(__package__).joinpath("catalogue_sample.json").read_text(encoding="utf-8")
    return compare(json.loads(data), model, site, ledger, matched)

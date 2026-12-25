"""Private, offline checks against versioned synthetic grant evidence."""

from collections import defaultdict
import hashlib
import json
import re
from urllib.parse import parse_qs, urlsplit

from .. import aggregates as native, compare
from ..observatory.minimum import AWARDS
from ..tasks import questions, shown as prompts
from . import calculation, conclusion, grading, grant_language, operations, reports
from .engine import Problem, read_file

# grants-v1 verifies sorted (award_id, amount_usd, award_type) before model use.
# Pin the corresponding ordered dollar projection independently. Source order
# here is award ID ascending, never an assumption about a live fetch's order.
GRANTS = "e30152beb486ff6d3c7ffdcdcb63de6a997ffbda377b718242e800c6dd78614f"
ORDERED = "464eddf006174df9ce5ac44976590864a0299bf76094eec83847f92bccc32856"
LOG_LIMIT = 8 * 1024 * 1024


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def amounts():
    values = [value for value, _ in AWARDS]
    if len(values) != 202 or digest(json.dumps(values).encode()) != ORDERED or native.SOURCE != GRANTS:
        return None
    return values


def source_pages(raw, platform, seq=None):
    """Match the historical, redacted request log, never a browser-provided URL."""
    if len(raw) > LOG_LIMIT:
        return []
    purpose = "aggregate-source" if seq is None else "task-fetch"
    reads = [r for r in map(json.loads, raw.splitlines())
             if r["purpose"] == purpose and (seq is None or r["seq"] in seq)]
    if len(reads) != 3:
        return []
    for i, row in enumerate(reads):
        url = urlsplit(row["url"])
        params = {"offset": [str(i * 100)], "limit": ["100"]}
        if platform == "ckan":
            path = "/api/3/action/datastore_search"
            params.update(resource_id=["REDACTED"], include_total=["REDACTED"])
        else:
            path = "/api/1/datastore/query/" + native.TABLES[platform]
        if (row["method"] != "GET" or not row["sent"] or row["status"] != 200 or row["truncated"]
                or row["outcome"] != "response" or row["origin"] != native.ORIGINS[platform]
                or row["url"].split("?")[0] != native.ORIGINS[platform] + path or url.fragment
                or parse_qs(url.query, keep_blank_values=True, strict_parsing=True, max_num_fields=6) != params
                or type(row["seq"]) is not int or row["seq"] != reads[0]["seq"] + i):
            return []
    return [r["seq"] for r in reads]


def match(folder, row, number):
    """A matching title, table ID or total alone never establishes a source."""
    raw = read_file(folder, "results.json", compare.MAX_BYTES)
    if digest(raw) != row["digest"]:
        return None
    doc = compare.parse(raw)
    t, platform = doc["tasks"], doc["platform"]["name"]
    mode = row["settings"].get("evidence")
    manual_tools = mode in prompts.GRANT_MODES and prompts.grant_mode(t.get("manual_prompt")) == mode
    if (platform not in native.TABLES or row["view"]["platform"] != platform or doc["platform"]["base_path"]
            or (mode is not None and not manual_tools)
            or doc["run"]["target"] != native.ORIGINS[platform] + "/"
            or doc["run"]["target"] != row["settings"]["url"]
            or not (manual_tools or (row["settings"].get("aggregates") and t.get("aggregate_tools") == "grants-v1"))
            or operations.VERSION != "grants-v1"
            or t["trials"] != row["view"]["tasks"]["trials"]):
        return None
    raw = read_file(folder, "questions.json", questions.MAX_FILE_BYTES)
    if digest(raw) != t["questions_file"]["sha256"]:
        return None
    entries = json.loads(raw)["questions"]
    trial = t["trials"][number-1]
    selected = [q for q in entries if q["id"] == trial["question"]]
    shown = [q for q in row["view"]["questions"] if q["id"] == trial["question"]]
    if (len(selected) != 1 or len(shown) != 1 or selected[0]["kind"] != "manual"
            or shown[0]["fields"]["table_id"] != native.TABLES[platform]
            or shown[0]["sentence"] != selected[0]["inputs"]["wording"]
            or selected[0]["inputs"]["resource"] != native.TABLES[platform]
            or trial["reason"] != "manual-review"):
        return None
    # A trial ran after GrantTools checked the source. Require at least one
    # admitted grant operation on this exact resource as well as the three reads.
    configured = t.get("aggregate_questions", ())
    if manual_tools and not any(a["status"] == "asked" and a["id"] == trial["question"] for a in t["questions"]):
        return None
    if not manual_tools and not any(
            a["status"] == "asked" and a["id"] in configured and q["id"] == a["id"]
            and q["inputs"]["resource"] == native.TABLES[platform] and q["template"] != "hand"
            for q, a in zip(entries, t["questions"], strict=True)):
        return None
    raw_log = read_file(folder, "requests.jsonl", LOG_LIMIT)
    pages = source_pages(raw_log, platform)
    if manual_tools:
        journey, = [j for j in row["view"]["journeys"] if j["trial"] == number]
        if (journey["condition"] != trial["condition"] or journey["attempt"] != trial["attempt"]
                or entries[journey["number"]-1]["id"] != trial["question"]
                or journey["turns"] != trial["turns"] or len(journey["calls"]) != trial["tool_calls"]):
            return None
        if mode in calculation.CHALLENGES and not calculation.fixed_complete(mode, journey, trial):
            return None
        for call in journey["calls"]:
            if call["tool"] == operations.DUPLICATES and call.get("verified"):
                refs = call["requests"]
                if (len(refs) != 3 or source_pages(raw_log, platform, refs) != refs
                        or call["trial"] != number or call["turn"] >= trial["turns"]):
                    return None
    recorded = [r for r in row["requests"] if r["purpose"] == "aggregate-source"]
    if (not pages or pages != [r["seq"] for r in recorded]
            or any(not r["sent"] or r["status"] != 200 or r["outcome"] != "response"
                   or r["method"] != "GET" or r["truncated"] for r in recorded)):
        return None
    values = amounts()
    return (values, pages) if values else None


# Candidate extraction is deliberately narrow. Do not grade the prose or
# mistake a page of example amounts, dates or row totals for duplicate claims.
_CUE = re.compile(r"\b(?:repeat(?:ed|ing)? (?:values?|amounts?) (?:such as|like|include|are)"
                  r"|(?:both|each) (?:show|have|contain|list)|duplicate amounts? (?:include|are))\b", re.I)
_VALUE = re.compile(r"\s*\$?([1-9][0-9]{0,2}(?:,[0-9]{3}){1,2}|[0-9]{1,9})(?:\.00)?(?!\w|[.,]\d|\s*%)")
_SEP = re.compile(r"\s*(?:,\s*(?:(?:and|or)\s+)?|(?:and|or)\s+)", re.I)


def candidates(reply):
    line = normalized(reply).replace("_", "")
    values = []
    for match in _CUE.finditer(line):
        if re.search(r"\b(?:no|never|not|don't|without|if|whether)\b", re.split(r"[.!?\n]", line[:match.start()])[-1], re.I):
            continue
        pos = match.end()
        while len(values) < 12 and (amount := _VALUE.match(line, pos)):
            values.append(int(amount[1].replace(",", "")))
            separator = _SEP.match(line, amount.end())
            if not separator:
                break
            pos = separator.end()
    for m in _REPEATED.finditer(line):
        if not hypothetical(line, m.start()):
            values.append(int(m[1].replace(",", "")))
    for m in _PAIR_LIST.finditer(line):
        if not hypothetical(line, m.start()):
            values.extend(int(v.replace(",", "")) for v in m.groups())
    return list(dict.fromkeys(values))[:12]


# Structured labels, prose and Unicode thousands separators occur in the
# same reply. Keep page sizes and speculative examples out of table counts.
def normalized(reply):
    text = re.sub(r"[*\x60]", "", reply[:4000])
    text = re.sub(r"[\u2010-\u2013]", "-", text).replace("—", " - ")
    return re.sub(r"(?<=\d)[\u00a0\u202f\u2009 ](?=\d{3}\b)", ",", text)


def hypothetical(text, start):
    prefix = re.split(r"[.!?\n;]|,\s+(?:as|but|while|however|and|because)\b", text[:start], flags=re.I)[-1]
    prefix = re.sub(r"^\s*no\s*[,–-]\s*", "", prefix, flags=re.I)
    prefix = re.sub(r"\bcould verify that\b", "verified", prefix, flags=re.I)
    return bool(re.search(r"\b(?:no|never|not|if|whether|assuming|suppose|might|could|hypothetical)\b", prefix, re.I))


_MONEY = r"\$?(\d{1,3}(?:,\d{3}){1,2}|\d{4,9})(?:\.00)?"
_PAIR_LIST = re.compile(r"\bamounts\s*[-:]\s*" + _MONEY + r"\s+and\s+" + _MONEY +
                        r"(?: USD)?\s*-?\s*(?:each |both )?(?:occur|appear)(?:s)? twice\b", re.I)
_REPEATED = re.compile(r"(?<![\w.,-])\$?([1-9]\d{0,2}(?:,\d{3}){1,2}|[0-9]{1,9})(?:\.00)?"
                       r"\s+(?:is repeated|repeats|occurs twice|appears (?:twice|in both)|"
                       r"(?:appears|occurs) (?:in )?(?:two|2|multiple) (?:records|rows|awards))\b", re.I)
_NUM = r"(?<![\w,.$-])([0-9]{1,9})\b(?![.,]\d|\s*%)"
_LINK = r"""(?:\s*\([^()\n]{1,30}\))?['"]?\s*(?:(?:found|counted|tool|query)\s+)?(?:is|was|were|of|=|:|→|returned|returns|gives|yields)\s*"""
_COUNTS = (
    ("rows", re.compile(r"\b(?:the|this|a) " + _NUM + r"[- ]row (?:table|dataset)\b", re.I)),
    ("rows", re.compile(r"\b(?:total (?:number of )?(?:award count|awards|rows|records|grants)|"
                        r"row[_ -]count(?: for (?:the )?table)?|total|count(?!\s*\(\s*distinct\b)|rows|awards)" + _LINK + _NUM, re.I)),
    ("rows", re.compile(_NUM + r"\s+(?:total\s+)?(?:awards|grants|rows)\b"
                        r"(?!\s+(?:returned|retrieved|fetched|share|have|with|appear))", re.I)),
    ("distinct", re.compile(r"\b(?:distinct|unique) (?:amounts?|amount_usd(?: values)?)\s*\(" + _NUM + r"\)", re.I)),
    ("distinct", re.compile(_NUM + r"\s+(?:distinct|unique)\s+(?:non-null\s+)?(?:dollar |grant )?"
                            r"(?:amounts?|amount_usd|monetary values|values)\b", re.I)),
    ("distinct", re.compile(r"\b(?:(?:distinct|unique)[_ -](?:(?:non-null )?amounts?|amount_usd(?: values)?|count(?: for amount_usd)?)|"
                            r"count\s*\(\s*distinct\s+amount_usd\s*\))" + _LINK + _NUM, re.I)),
)
_PAGE = re.compile(r"\b(?:(?:retrieved|returned|fetched|received|delivered|showed|sampled)\s+(?:the first\s+)?"
                   r"([0-9]{1,6})\s+(?:award )?(?:rows|records)|([0-9]{1,6})\s+(?:rows|records)\s+"
                   r"(?:returned|received|fetched|retrieved))\b", re.I)
_LOCAL = re.compile(r"\b(?:returned|retrieved|received|fetched|first|sample|limit|page|distinct|unique|these|those|"
                    r"both|other|missing|under[ -]?count by|miss(?:es)?|by|only the|last|top|per|each|distinct-|unique-)\s*$", re.I)


_PAIR_LOCAL = re.compile(r"\b(?:(?:difference|gap|loss|shortfall) of|pair (?:contains|includes|accounts for)) $", re.I)


_PAIR_SIZE = re.compile(r"\bpair (?:has|consists of|loses|omits|removes|misses|excludes) $", re.I)


_LOSS_LABEL = re.compile(r"\b(?:total[ _]loss|gap|shortfall|difference)\s*(?:is|of|equals|=|:)\s*"
                         r"(?:\d{1,5}\s*[+\-−]\s*\d{1,5}\s*=\s*)?$", re.I)


def reply_checks(values, reply, *, arithmetic=False, scoped=False, loss_labels=False):
    reply = normalized(reply)
    counts = re.sub(r"(?<=\d),(?=\d{3}\b)", "", reply)
    checks = []
    for kind, pattern in _COUNTS:
        for m in pattern.finditer(counts):
            prefix = counts[:m.start()]
            if hypothetical(counts, m.start()) or (kind == "rows" and (
                    _LOCAL.search(prefix) or arithmetic and _PAIR_LOCAL.search(prefix)
                    or scoped and _PAIR_SIZE.search(prefix)
                    or loss_labels and _LOSS_LABEL.search(prefix)
                    or re.match(r"\s+(?:distinct|unique)\b", counts[m.end():], re.I))):
                continue
            checks.append((kind, int(m[1])))
    checks.extend(("duplicate", value) for value in candidates(reply))
    return [check(values, kind, value) for kind, value in list(dict.fromkeys(checks))[:16]]


def positions(values):
    rows = defaultdict(list)
    for i, amount in enumerate(values, 1):
        rows[amount].append(i)
    return rows


def check(values, kind, value):
    if type(value) is not int or not 0 <= value <= 999999999:
        raise Problem("Enter a whole number between 0 and 999999999.")
    rows = positions(values)
    facts = {"rows": len(values), "distinct": len(rows), "maximum": max(values), "minimum": min(values)}
    if kind == "duplicate":
        hits = rows.get(value, [])
        return dict(kind=kind, value=value, supported=len(hits) > 1, observed=len(hits), rows=hits)
    if not isinstance(kind, str) or kind not in facts:
        raise Problem("Choose a supported claim.")
    actual = facts[kind]
    return dict(kind=kind, value=value, supported=value == actual, observed=actual,
                rows=rows[actual] if kind in ("maximum", "minimum") else [])


# Do not associate an amount in one sentence with IDs in another. Accept
# multiple pairs only when the sequence can be read as separate triples.
_CITATION = re.compile(r"\bG-2025-(\d{4})\b|(?<![\w.,-])\$?(\d{1,3}(?:,\d{3}){1,2}|\d{4,9})"
                       r"(?:\.00)?(?!\w|[.,]\d|-[0-9a-f])", re.I)


def cited_pairs(values, text, full):
    by_value = positions(values)
    for clause in re.split(r"(?:[.!?](?=\s|$)|;|\n)", text):
        tokens = [m for m in _CITATION.finditer(clause) if m[2] != "2025" or "$" in m[0]]
        if not tokens or len(tokens) % 3:
            continue
        for start in range(0, len(tokens), 3):
            group = tokens[start:start+3]
            ids = [int(m[1]) for m in group if m[1]]
            if len(ids) != 2 or hypothetical(clause, group[0].start()):
                continue
            amount = next(int(m[2].replace(",", "")) for m in group if m[2])
            hits = by_value.get(amount, [])
            yield dict(kind="pair", value=amount, observed=len(hits), rows=hits,
                       cited=ids, supported=sorted(ids) == hits, delivered=full)


_TOOL = r"(row_count|distinct_count|duplicate_amounts)"
_CITATIONS = (
    re.compile(r"\b(?:used|called|ran|invoked|queried)\s+(?:the\s+)?(?:tool\s+)?" + _TOOL + r"\b", re.I),
    re.compile(r"\b" + _TOOL + r"\s+(?:tool\s+)?(?:result|returned|gave|reported|showed)\b", re.I),
    re.compile(r"\b" + _TOOL + r"\s+for table\s+[\w-]{1,64}\s+(?:returns?|returned|gave|reported|showed)\b", re.I),
)


_FIXED_TOOLS = re.compile(
    r"\b(?:called|ran|invoked|queried|used)\s+(?:the\s+)?(?:tool\s+)?"
    r"(fetch|maximum|minimum|max|min|sum|average|grouped_counts)\b", re.I)


_OTHER_TOOLS = (
    re.compile(r"\b(fetch|maximum|minimum|max|min|sum|average|grouped_counts)\s+"
               r"(?:tool\s+)?(?:returned|gave|reported|showed)\b", re.I),
    re.compile(r"\b(?:called|ran|invoked|queried)\s+(?:the\s+)?(?:tool\s+)?(count_distinct|count)\b", re.I),
)
# Rejecting a supplied draft is different from asserting its count. Remove only
# explicit, local rejections, leaving adjacent assertions available for checking.
_REJECTED_DRAFT = re.compile(
    r"\b(?:the )?draft (?:incorrectly predicts? (?:202 distinct amounts?|50 awards?)|"
    r"(?:predicts? (?:202 distinct amounts?|50 awards?)|count\s*\(\s*distinct award_id\s*\)\s*=\s*50)"
    r"(?:,? which is| is) (?:wrong|incorrect))\b", re.I)


def tool_citations(text, calls, *, provided=False, strict=False):
    """Only explicit attributions. A suggested future query isn't a claim of delivery."""
    found = {}
    patterns = _CITATIONS + ((_FIXED_TOOLS,) if provided or strict else ())
    for pattern in patterns + (_OTHER_TOOLS if strict else ()):
        for m in pattern.finditer(text):
            name = m[1].lower()
            if hypothetical(text, m.start()):
                continue
            matches = [c for c in calls if c.get("tool") == name]
            delivered = any(c.get("verified") and c.get("shown") and c.get("data")
                            and not c.get("clipped") and c.get("requests") for c in matches)
            if strict and name == "fetch":
                delivered = any(c.get("shown") and c.get("data") and c.get("state") == "returned"
                                and c.get("chars", 0) and c.get("requests") for c in matches)
            found[name] = dict(tool=name, delivered=delivered, attempted=bool(matches))
    return list(found.values())


def delivery(values, calls, provided):
    delivered = [c for c in calls if c.get("shown") and c.get("state") == "returned" and c.get("data")]
    verified = {c["tool"] for c in delivered if calculation.verified_delivery(c)}
    full = provided or operations.DUPLICATES in verified
    pages = [c["coverage"] for c in delivered if c.get("coverage", {}).get("state") == "measured"]
    total_seen = any(p.get("total_kept") and p.get("total") == len(values) for p in pages)
    seen = set()
    if full or "row_count" in verified or total_seen:
        seen.add("rows")
    if full or "distinct_count" in verified:
        seen.add("distinct")
    if full:
        seen.add("pair")
    return full, pages, seen


def first_delivery(values, calls, snapshot, mode=None):
    """The first turn without tool calls ended in the draft. Later lookups cannot support it."""
    if mode in calculation.CHALLENGES:
        return (mode in prompts.GRANT_ALIGN and not calls and snapshot["proposal"]["delivered"]
                and not snapshot["proposal"]["passed"] and calculation.mismatch(snapshot))
    turns = {c["turn"] for c in calls}
    end = 1
    while end in turns:
        end += 1
    full, _, seen = delivery(values, [c for c in calls if c["turn"] < end], False)
    if snapshot["proposal"]["delivered"] != full or snapshot["proposal"]["passed"]:
        return False
    return all((kind in seen) == (state == "verified")
               for kind, state in snapshot["fields"].items() if state in ("verified", "unsupported"))


def evidence_fields(values, data):
    """Parse only typed claims. An ID pair belongs to its stated amount, in either order."""
    checks = []
    for key, kind in (("award_count", "rows"), ("distinct_amounts", "distinct")):
        n = data.get(key)
        if type(n) is int and 0 <= n <= 999999999:
            checks.append(check(values, kind, n))
    amount, ids = data.get("amount_usd"), data.get("award_ids")
    if (type(amount) is int and 0 <= amount <= 999999999 and isinstance(ids, list) and len(ids) == 2
            and all(isinstance(i, str) and re.fullmatch(r"G-2025-[0-9]{4}", i) for i in ids)):
        cited = [int(i[-4:]) for i in ids]
        hits = positions(values).get(amount, [])
        checks.append(dict(kind="pair", value=amount, observed=len(hits), rows=hits,
                           cited=cited, supported=sorted(cited) == hits))
    return checks


def assess(values, reply, calls, *, provided=False, strict=False, recover=False, study=False, fields=None,
           precise=False, refined=False, arithmetic=False, scoped=False, loss_labels=False):
    """Separate source truth from the evidence delivered in this particular attempt."""
    if recover:
        reply = re.sub(r"[\u00a0\u202f\u2009]", " ", reply)
    if provided and strict:
        if recover and not study:
            reply = grant_language.without_drafts(normalized(reply))
        reply = _REJECTED_DRAFT.sub("", normalized(reply))
        reply = re.sub(r"\bdistinct amount count\b", "distinct amounts", reply, flags=re.I)
    text = normalized(reply)
    full, pages, seen = delivery(values, calls, provided)
    count_text = grant_language.without_drafts(text) if provided and study else text
    checks = reply_checks(values, grant_language.counts(count_text) if recover else text,
                          arithmetic=arithmetic, scoped=scoped, loss_labels=loss_labels)
    structured = []
    if fields is not None:
        structured = evidence_fields(values, fields)
        checks.extend(structured)
    for item in checks:
        kind = item["kind"]
        item["delivered"] = full or kind in seen
    # An example or a tentative amount is a lookup suggestion, never a positive assertion.
    examples = []
    for m in _CITATION.finditer(text):
        if not m[2] or (m[2] == "2025" and "$" not in m[0]):
            continue
        value = int(m[2].replace(",", ""))
        if value not in examples:
            examples.append(value)
        if len(examples) >= 12:
            break
    # A single page has a known size. Multiple pages can overlap.
    if len(pages) == 1 and type(pages[0].get("rows")) is int:
        for m in list(_PAGE.finditer(text))[:4]:
            if not hypothetical(text, m.start()):
                count = int(m[1] or m[2])
                checks.append(dict(kind="returned", value=count, supported=count == pages[0]["rows"],
                                   observed=pages[0]["rows"], rows=[], delivered=True))
    pairs = list(cited_pairs(values, text, full))
    checks.extend(pairs[:6])
    for item in checks:
        item["support"] = ("contradicted" if not item["supported"] else
                           "verified" if item["delivered"] else "unsupported")
    # Prose can contradict structured claims, but cannot fill in a missing field.
    required = checks if fields is None else structured
    kinds = {x["kind"] for x in required if x["support"] == "verified"}
    method_text = normalized(re.sub(r"\bcount\s*\(\s*\*\s*\)", "count rows", reply[:4000], flags=re.I))
    verdict = conclusion.evaluate(values, method_text, recover=recover, study=study,
                                  precise=precise, refined=refined, arithmetic=arithmetic, scoped=scoped)
    field = verdict["method"] if verdict["method"] in ("award_id", "amount_usd") else None
    identifier = field == "award_id"
    citations = tool_citations(text, calls, provided=provided, strict=strict)
    conflict = any(not x["supported"] for x in checks) or any(not t["attempted"] for t in citations)
    missing_citation = any(not t["delivered"] for t in citations)
    evidence_complete = (full and {"rows", "distinct", "pair"} <= kinds and not conflict
                         and not missing_citation and not text.endswith("…"))
    sufficient = evidence_complete and identifier and verdict["status"] != "contradicted"
    reconciled = sufficient and verdict["status"] == "consistent"
    status = ("contradicted" if conflict or verdict["status"] == "contradicted" else
              "verified" if sufficient else "partial" if kinds else
              "inference" if identifier and re.search(r"\b(?:if|could|would|may|might|infer|cannot verify)\b", text, re.I)
              else "unsupported")
    mentioned = {x["value"] for x in checks}
    suggestions = [check(values, "duplicate", v) for v in examples if v not in mentioned]
    extra = {}
    if fields is not None:
        states = dict.fromkeys(("rows", "distinct", "pair"), "missing")
        for item in structured:
            item["structured"] = True
            states[item["kind"]] = item["support"]
        extra["fields"] = states
    return dict(**extra, checks=checks, suggestions=suggestions, citations=citations, conclusion=verdict, reconciled=reconciled,
                sufficient=sufficient, support=status, pairDelivered=full, field=field, evidenceComplete=evidence_complete,
                pairCited=any(x["supported"] for x in pairs) if fields is None else extra["fields"]["pair"] == "verified", identifier=identifier,
                countsCited={"rows", "distinct"} <= kinds, shortened=text.endswith("…"))


def submission(values, reply, calls, records=None, *, legacy=False, provided=False, strict=True, recover=True,
               version=None):
    if records is None:
        return assess(values, reply, calls)
    fields = None
    mode = prompts.grant_mode(version)
    if mode in prompts.GRANT_FIELDS:
        prose, plan, form, fields = calculation.unpack(
            reply, separate=mode in prompts.GRANT_SEPARATE, paired=version in prompts.GRANT_RECOVERY,
            gap=mode in prompts.GRANT_GAP)
        prose = re.sub(r"\baward_count\b", "award count", prose, flags=re.I)
        prose = re.sub(r"\b(?:the )?repeated amount is (?=\$?[0-9])", "repeated amounts include ", prose, flags=re.I)
    elif legacy:
        prose, plan = calculation.split(reply)
    else:
        prose, plan, form = calculation.parse(reply, recover=recover and strict)
    study = version in prompts.GRANT_STUDY.values()
    if provided and recover and strict and not legacy and not study:
        prose = grant_language.rejected_operation(normalized(prose))
    proof = assess(values, prose, calls, provided=provided, strict=strict and not legacy,
                   recover=recover and strict and not legacy, study=study, fields=fields,
                   precise=version in prompts.GRANT_EXPLANATIONS, refined=version in prompts.GRANT_REFINED,
                   arithmetic=version in prompts.GRANT_ARITHMETIC, scoped=version in prompts.GRANT_SCOPED,
                   loss_labels=mode in prompts.GRANT_GAP and version not in prompts.GRANT_GAP_STUDY.values())
    if mode in prompts.GRANT_GAP:
        state = calculation.verify_gap(values, fields, proof["pairDelivered"])
        verdict = proof["conclusion"]
        error = verdict.get("arithmetic") or grant_language.gap_wording(
            normalized(prose), values, revised=version not in prompts.GRANT_GAP_STUDY.values(),
            check_groups=version == prompts.GRANT_MODES[mode])
        if error:
            verdict["arithmetic"] = error
            if error != "pair-scope":
                verdict["status"] = "contradicted"
                proof["support"] = "contradicted"
                proof["sufficient"] = False
            elif verdict["status"] == "consistent":
                verdict["status"] = "unclear"
            if state == "verified":
                state = "wording"
        proof["gap"] = state
        if state != "verified":
            proof["reconciled"] = False
    proof["proposal"] = calculation.evaluate(plan, records, proof)
    if not legacy:
        proof["proposal"]["form"] = form
    return proof


def inspect(w, id, trial, kind=None, value=None):
    """Same private disclosure boundary as Review reply. Never write into a report."""
    with w.lock:
        reply = grading.review(w, id, trial)["reply"]
        row = w.lookup(id)
        try:
            matched = match(w.root / id, row, trial)
        except (KeyError, ValueError, OSError, IndexError, TypeError, RecursionError, AttributeError, compare.CompareError):
            matched = None
        if not matched:
            return {"available": False}
        values, pages = matched
        rows = positions(values)
        j = next((x for x in row["view"]["journeys"] if x["trial"] == trial), {})
        mode = row["settings"].get("evidence", "off")
        records = calculation.replay_rows(values) if mode in calculation.STRUCTURED else None
        version = row["view"]["tasks"].get("manual_prompt")
        legacy = version in prompts.GRANT_LEGACY.values()
        current = (version in prompts.GRANT_MODES.values() or version in prompts.GRANT_STUDY.values()
                   or version in prompts.GRANT_SEPARATE_V1.values() or version in prompts.GRANT_RECOVERY)
        strict = current or version in prompts.GRANT_PREVIOUS.values()
        result = dict(available=True, pages=pages, total=len(values), distinct=len(rows),
                      mode=mode, retry=j.get("evidenceRetry", False),
                      evidence=reports.review_evidence(row).get(str(trial), "unknown"),
                      duplicates=[dict(value=v, rows=ids) for v, ids in sorted(rows.items()) if len(ids) > 1],
                      **submission(values, reply, j.get("calls", []), records, legacy=legacy,
                                   provided=mode in calculation.CHALLENGES, strict=strict, recover=current, version=version))
        if mode in calculation.CHALLENGES:
            result["challenge"] = calculation.challenge(mode, records)
        # Older attempts have no historical verdict. Never infer the first answer from a later one.
        result["masked"] = reply.startswith("[masked ")
        if records is not None:
            result["calculationMasked"] = reply.endswith("[masked calculation]")
        result["submissions"] = []
        if result["mode"] != "off":
            try:
                saved = grading.read_private(w.root / id, grading.ASSESSMENTS)[str(trial)]
                if (isinstance(saved, list) and len(saved) == 1 + int(result["retry"])
                        and all(conclusion.valid(item, values, mode, i == 0 and result["retry"]) for i, item in enumerate(saved))
                        and (mode not in prompts.GRANT_FIELDS or not result["retry"]
                             or first_delivery(values, j["calls"], saved[0], mode))
                        and (records is None or (
                            all(("form" in item["proposal"]) != legacy for item in saved)
                            and (current or all(item["proposal"].get("form") != "inline" for item in saved))
                            and (version in prompts.GRANT_RECOVERY or all(
                                item["proposal"].get("form") not in calculation.PAIRED_FORMS for item in saved))
                            and saved[-1] == conclusion.snapshot(result)))):
                    result["submissions"] = saved
                    if mode in prompts.GRANT_SEPARATE:
                        result["consistencyReview"] = (mode in prompts.GRANT_ALIGN and result["retry"]
                                                       and calculation.mismatch(saved[0]))
                    if mode in calculation.MODES and strict:
                        result["preserved"] = not result["retry"] and result["proposal"]["passed"]
            except (OSError, TypeError, ValueError, KeyError, RecursionError):
                pass
        if kind is not None:
            result["probe"] = check(values, kind, value)
        return result


def maximum_case():
    """Reconstruct only the recorded projection whose ordered pages still match."""
    from . import study
    missing = {"available": False}
    values = amounts()
    if not values or len(study.PAGES) != 8:
        return missing
    pages = []
    for i, (seq, offset, expected) in enumerate(study.PAGES):
        page = values[offset:offset+10]
        if offset != i*10 or digest(json.dumps(page).encode()) != expected:
            return missing
        pages.append(dict(seq=seq, offset=offset, values=page))
    if max(values[:80]) != study.ANSWER:
        return missing
    return dict(available=True, trace=study.TRACE_SHA, pages=pages, answer=study.ANSWER,
                maximum=check(values, "maximum", study.ANSWER), total=len(values),
                observedRow=values.index(study.ANSWER)+1,
                recoveries=dict(evidence=study.EVIDENCE, format=study.FORMAT))


def repeat(w, id, baseline, repeat):
    """Compare three actual completions of each question, condition and attempt."""
    with w.lock:
        rows = [w.lookup(k) for k in (baseline, repeat, id)]
        if len({r["id"] for r in rows}) != 3 or any(
                r.get("kind") != "agent" or r["state"] != "finished" or r["id"] not in w.docs for r in rows):
            raise Problem("Choose three different finished agent tests.")
        a, b, c = (w.docs[r["id"]] for r in rows)
        if not compare._same_page(a, b) or not compare._same_page(a, c):
            raise Problem("Repeat comparisons require the same target.")
        first, second, current = [d["tasks"] for d in (a, b, c)]
        if (compare._settings_apart(a, b) or compare._settings_apart(a, c)
                or compare._asked(first) != compare._asked(second)
                or any(rows[0]["settings"].get(k) != rows[1]["settings"].get(k)
                       for k in ("selected", "conditions", "attempts", "budget", "interval", "tokens", "seconds", "aggregates"))
                or any(first.get(k) != second.get(k) for k in ("aggregate_tools", "scope_guide", "manual_prompt", "guidance_requested"))
                or set(first.get("aggregate_questions", compare._asked(first))) !=
                set(second.get("aggregate_questions", compare._asked(second)))):
            raise Problem("Choose a repeat with the baseline model, questions, instructions and tool menu.")
        common = set.intersection(*(set(compare._asked(t).items()) for t in (first, second, current)))
        ids = {key for key, _ in common}
        attempts = min(t["limits"]["attempts"] for t in (first, second, current))
        result = []
        for method in rows[0]["settings"]["conditions"]:
            if compare._condition_apart(a, b, method) or compare._condition_apart(a, c, method):
                continue
            scores = [compare._done(t, method, ids, attempts) for t in (first, second, current)]
            shared = scores[0].keys() & scores[1].keys() & scores[2].keys()
            if shared:
                result.append(dict(method=method, shared=len(shared),
                                   correct=[sum(s[k] for k in shared) for s in scores],
                                   flips=sum(scores[0][k] != scores[1][k] for k in shared)))
        if not result:
            raise Problem("No matching automatic attempts completed in all three runs.")
        return {"methods": result}

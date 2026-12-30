"""Offline, single-description hypothesis. Never execute an operator observation."""
from datetime import date, datetime, timezone
import re
import unicodedata

from ..jsonio import intact_description, text
from ..observatory import clean
from ..redact import MARK
from .selection import Problem, digest, pin, signature

FIELDS = {"dataset", "description", "measure", "query", "observed", "depth", "outcome", "confirmed"}
LIMIT = ("Only the description at scan time was checked. The observation covers only the inspected results. Exact wording can miss synonyms. "
         "Titles, tags, fields, indexing and ranking may affect search. "
         "The publisher supplied the observation. Agent performance is unmeasured.")
STEPS = (
    ("Baseline", "Use an authorized local or staging copy. Obtain permission for edits, trials and restoration. Recheck the description and save it privately. "
     "Freeze two questions and verified answers, including one unaffected control. Record the original search and agent trials."),
    ("Unchanged", "Repeat both questions and the same search without editing. Measure ordinary variation."),
    ("Edited", "Confirm the record is unchanged. Manually add only the proposed phrase to the description. Verify reindexing before repeating both checks."),
    ("Restored", "Stop if anyone else edited the record. Otherwise restore the original description. Verify the text and index, then repeat both checks."),
)
PAIRED_STEPS = (
    ("Baseline", "Use an authorized local or staging copy. Obtain permission for edits, trials and restoration. "
     "Save the description privately. Freeze questions and verified answers, including an unaffected control. "
     "Record both searches and agent trials."),
    ("Unchanged", "Repeat both searches and the trials without editing. Measure ordinary variation."),
    ("Edited", "Confirm the record is unchanged. Add only the alternate wording to the description. "
     "Verify reindexing, then repeat both searches and the trials."),
    ("Restored", "Stop if anyone else edited the record. Otherwise restore the original description. "
     "Verify the text and index, then repeat both searches and the trials."),
)
RULE = ("Use native search without revealing the target. Keep the portal, data, search depth, questions, model, tools, guidance and grading fixed. "
        "Run each question twice per step. Record target rank, source chosen, evidence delivered and "
        "supported answer separately. Keep missing attempts and losses visible. "
        "A search gain alone cannot establish an answer gain. Treat drift, incomplete coverage or "
        "movement within unchanged variation as inconclusive.")


def phrase(value):
    if type(value) is not str or not 1 <= len(value) <= 80:
        raise Problem("Use a query and measure of 1–80 characters each.")
    value = unicodedata.normalize("NFC", value)
    # Combining marks are part of words in many writing systems.
    plain = "".join(c for c in value if not unicodedata.category(c).startswith("M"))
    # Public terms only. Treat domain-like words and common phone formats
    # as identifying text even when their separators vary.
    # Separators in common phone and identifier formats can be non-ASCII.
    folded = unicodedata.normalize("NFKC", plain)
    digits = re.sub(r"[‐‑–—]", "-", folded)
    if (re.search(r"\w[.][^\W\d_]{2,}(?!\w)",folded)
            or re.search(r"(?<!\d)\d{3}[ .,-]\d{2}[ .,-]\d{4}(?!\d)",digits)
            or re.search(r"(?<!\d)\d{3}[ ),.-]+\d{3}[ ,.-]+\d{4}(?!\d)",digits)
            or re.search(r"\d{8,}",digits)):
        raise Problem("This input resembles a web address or identifying number. Leave this query untested.")
    if (clean(value) != value or MARK in value or not any(c.isalpha() for c in value)
            or not re.fullmatch(r"(?:[^\W_]|%|°)[\w &'’()‐‑–—%.,/?°-]*", plain)
            or re.search(r"//|\.\.|[.]\w{2,}/|/[^ /]+/|\d{3}-\d{2}-\d{4}|\d{8,}", value)):
        raise Problem("Use public search words only. Decimal points, units, percentages and hyphens are supported. "
                      "Leave unsupported queries untested. Use only public terms.")
    return value


def contains(body, term):
    def fold(value):
        return re.sub(r"[\s_‐‑–—-]+", " ", unicodedata.normalize("NFKC", value).casefold().replace("’", "'")).strip()
    needle = fold(term)
    left = r"(?<!\w)" if needle[0].isalnum() else ""
    right = r"(?!\w)" if needle[-1].isalnum() else ""
    return re.search(left + re.escape(needle) + right, fold(body)) is not None


PAIR_FIELDS = {"alias", "equivalent", "query", "outcome", "depth", "observed"}
LABELS = {"found":"Target found", "miss":"Target absent from inspected results",
          "empty":"No results", "invalid":"Query rejected", "unknown":"Unknown or failed"}


def observation(row, start, paired):
    depth, outcome = row["depth"], row["outcome"]
    if type(outcome) is not str or outcome not in (LABELS if paired else ("found", "miss", "unknown")):
        raise Problem("Choose a recorded search outcome.")
    if type(depth) is not int or not 0 <= depth <= 100:
        raise Problem("Count up to 100 inspected results.")
    if outcome in ("found","miss") and not depth:
        raise Problem("Enter 1–100 inspected results for a hit or miss.")
    if outcome in ("empty","invalid") and depth:
        raise Problem("Enter zero inspected results for an empty or rejected search.")
    day = row["observed"]
    if (type(day) is not str or not re.fullmatch(r"\d{4}-\d\d-\d\d", day)
            or not start <= day <= datetime.now(timezone.utc).date().isoformat()):
        raise Problem("Use a UTC search date from the scan day through today.")
    try:
        date.fromisoformat(day)
    except ValueError:
        raise Problem("Use a valid calendar date.") from None
    return dict(query=phrase(row["query"]), observed=day, depth=depth, outcome=outcome)


def substitution(first, second, alias, measure):
    # Preserve punctuation, qualifier words and units outside a single literal span.
    def parts(query, term):
        words = query.casefold().split(" ")
        target = term.casefold().split(" ")
        return [(words[:i],words[i+len(target):]) for i in range(len(words))
                if words[i:i+len(target)]==target]
    left, right = parts(first, alias), parts(second, measure)
    return len(left)==1 and left==right and not (contains(measure,alias) or contains(alias,measure))


def compare_terms(pair, alternate, measure, hold):
    alias = pair["alias"]
    match = substitution(alternate["query"],pair["query"],alias,measure)
    if not match:
        hold.append("Use two distinct phrases. Change only one whole phrase and preserve scope, punctuation and units.")
    if not pair["equivalent"]:
        hold.append("Verify both phrases refer to the same measure, scope and unit.")
    if pair["observed"]!=alternate["observed"]:
        hold.append("Record both searches on the same UTC day.")
    if pair["outcome"]!="found":
        hold.append("First confirm that catalogue wording returns this dataset. Check access and indexing.")
    elif alternate["outcome"]=="miss" and pair["depth"]>alternate["depth"]:
        hold.append("Inspect at least as many results with the alternate wording as with catalogue wording.")
    reason = {"found":"The alternate search already finds the target. Check ranking or source choice.",
              "invalid":"The portal rejected the alternate search. Check the search interface first.",
              "unknown":"A failed or uncertain search cannot establish a wording difference."}
    if alternate["outcome"] in reason:
        hold.append(reason[alternate["outcome"]])
    return dict(control=pair, onlyTermChanged=match, catalogueLabel=LABELS[pair["outcome"]],
                alternateLabel=LABELS[alternate["outcome"]], agentPerformance="unmeasured")


DRAFT = "publisher-draft/1"
NEXT = {
    "verify_meaning": "Confirm the measure, unit and scope with the data owner before testing.",
    "verify_search": "Check access, indexing and query acceptance. Repeat the public search before interpreting a miss.",
    "match_depth": "Inspect at least as many results for the alternate search before comparing wording.",
    "inspect_choice": "Inspect ranking, competing sources and what an agent actually chose before changing wording.",
    "review_wording": "Resolve the wording or comparison issues below before considering a test.",
    "test_measure": "Test the missing measure against an unchanged description on a disposable copy.",
    "test_alias": "Test the alternate wording on a disposable copy. Keep the original term.",
}


def advise(review):
    pair = review.get("vocabulary", {}).get("control")
    outcome = review["search"]["outcome"]
    if review["status"] == "candidate":
        priority = "test_alias" if pair else "test_measure"
    elif not review["confirmed"] or (pair and not pair["equivalent"]):
        priority = "verify_meaning"
    elif outcome in ("unknown", "invalid") or (pair and pair["outcome"] != "found"):
        priority = "verify_search"
    elif pair and outcome == "miss" and pair["depth"] > review["search"]["depth"]:
        priority = "match_depth"
    elif outcome == "found":
        priority = "inspect_choice"
    else:
        priority = "review_wording"
    return dict(priority=priority, next=NEXT[priority], evidence="publisher_reported", agentEffect="unmeasured")


def proposal(review, selection_digest):
    platform = review["platform"]
    target = dict(scan=review["scan"], platform=platform, dataset=review["dataset"],
                  field="notes" if platform == "ckan" else "description")
    return dict(
        version=DRAFT, target=target, snapshot=digest([DRAFT, selection_digest, target]),
        freshness="unverified", deployment="publisher_only", addition=review["worksheet"]["change"],
        before="Confirm the portal, record and meaning. Compare the raw field with your original copy. Normalization can hide spacing changes. Save the original privately. "
               "Stop on any drift. Only the publisher may append the sentence on an authorized test copy.",
        risk="Similar terms can hide differences in scope or units and promote the wrong source.",
        verify="Test a fresh paraphrase, a competing scope and a missing year. Check source choice and supported "
               "answers against unchanged repeats. A better search rank alone cannot justify deployment.",
        restore="Stop if the record changed again. Otherwise the publisher restores the saved field, checks "
                "reindexing and repeats the original searches and trials.")


def assess(record, evidence):
    receipt = pin(record)
    if (record.get("imported") is not False
            or receipt.get("platform") not in ("ckan", "dkan")
            or record.get("selectionDigest") != signature(record)):
        raise Problem("Choose an intact local targeted scan.")
    if type(evidence) is not dict or set(evidence) not in (FIELDS, FIELDS | {'vocabulary'}):
        raise Problem("Supply the search evidence fields and optional vocabulary comparison from the guide.")
    matches = [row for row in receipt["items"] if row["handle"] == evidence["dataset"]]
    if len(matches) != 1:
        raise Problem("Choose one dataset from this targeted scan.")
    item = matches[0]
    if item.get("descriptionComplete") is not True:
        raise Problem("This scan cannot confirm the full description. Check for clipping or masking and run a new targeted scan.")
    raw = evidence["description"]
    if not intact_description(raw):
        raise Problem("Use the complete public API description up to 2,000 characters without hidden controls.")
    body = text(raw, 2000)
    if clean(body, 2000) != body or MARK in body or "[masked" in body:
        raise Problem("Cannot review masked text. Use only a public description.")
    body = unicodedata.normalize("NFC", body)
    if digest(body) != item["fields"]["description"]:
        raise Problem("Description differs from the scan. Check the decoded API field and dataset before considering a new scan.")

    paired = "vocabulary" in evidence
    start = record["started"][:10]
    alternate = observation(evidence,start,paired)
    query,measure = alternate["query"],phrase(evidence["measure"])
    confirmed = evidence["confirmed"]
    if type(confirmed) is not bool:
        raise Problem("Confirm the measure separately.")
    target = measure
    if paired:
        raw_pair = evidence["vocabulary"]
        if (type(raw_pair) is not dict or set(raw_pair)!=PAIR_FIELDS
                or type(raw_pair["equivalent"]) is not bool):
            raise Problem("Supply the catalogue search, alias and equivalence check from the guide.")
        target = phrase(raw_pair["alias"])
        pair = dict(**observation(raw_pair,start,True), alias=target, equivalent=raw_pair["equivalent"])
    for term in (measure,target):
        if set(re.findall(r"[^\W_]+", term.casefold())) <= {"the", "and", "or", "of", "in", "a", "an", "to", "for"}:
            raise Problem("Name a specific measure.")
    present, asked = contains(body, target), contains(query, target)
    hold = []
    if present:
        hold.append("The description already contains this phrase. Check ranking or source choice.")
    elif re.search(r"[<>*~\x60\[\]]|_\S+_|&(?:#\d+|#x[0-9a-f]+|[a-z]+);", body, re.I):
        hold.append("Formatting or escaped text may hide a match. Review the rendered description manually.")
    elif contains(body, target+"s") or (target.casefold().endswith("s") and len(target)>2 and contains(body, target[:-1])):
        hold.append("A possible singular or plural variant appears in the description. Review it first.")
    if not asked:
        hold.append("The query does not contain the measure phrase. Check the search wording.")
    outcome = alternate["outcome"]
    if paired:
        comparison = compare_terms(pair,alternate,measure,hold)
        comparison["measureInDescription"] = contains(body,measure)
    elif outcome != "miss":
        hold.append("The dataset was found." if outcome == "found" else "The search miss is not confirmed.")
    if not confirmed:
        hold.append("Verify the measure against the table or dictionary before proposing an edit.")
    result = dict(version="description-test/1", scan=record["id"], scanned=record["started"],
                  platform=receipt["platform"], dataset=item["handle"], query=query, measure=measure,
                  search=dict(source="Publisher observation · public native search, default sort, no filters",
                              observed=alternate["observed"], depth=alternate["depth"], outcome=outcome),
                  confirmed=confirmed, inDescription=present, inQuery=asked, limitation=LIMIT,
                  status="hold" if hold else "candidate", reasons=hold)
    if paired:
        result.update(version="vocabulary-test/1", vocabulary=comparison,
                      finding="possible_wording_gap" if not hold else "hold")
    if not hold:
        change = "Measures include " + measure.rstrip(".") + "."
        method = RULE
        if paired:
            change = "Other wording for "+measure.rstrip(".")+" — "+target.rstrip(".")+"."
            method = ("Repeat both queries at each stage. Include a competing scope and a missing period. "
                      "Track rejections and empty lists separately. "+RULE)
        steps = PAIRED_STEPS if paired else STEPS
        result["worksheet"] = dict(change=change, method=method,
                                   steps=[dict(stage=stage, action=action) for stage, action in steps])
        result["proposal"] = proposal(result, record["selectionDigest"])
    result["advice"] = advise(result)
    return result

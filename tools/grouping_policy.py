"""Conservative evidence checks for the local single-measure rate benchmark."""
import re

from tools import cms_file_policy as procedure, semantic_policy as semantic

DIMENSIONS = {
    "payer": ("payer", "payer type", "insurance type"),
    "sex": ("sex", "patient sex"),
    "hospital size": ("hospital size", "hospital bed size", "bed size"),
    "birth weight": ("birth weight", "birth weight category"),
    "approach": ("approach", "surgical approach", "open versus endoscopic approach"),
    "location": ("location", "rurality", "rural versus urban hospitals"),
    "county": ("county", "county name", "county fips"),
    "region": ("region", "census region"),
    "age": ("age group", "age band"),
}
SPLIT = re.compile(r"\b(?:broken down|split|grouped|stratified|breakdown|separately) by (.+)")
POOLED = re.compile(r"^(?:all|grand total|state total|subtotal|total|overall|combined|both|any|statewide|national|unknown|unspecified|suppressed|missing|other total|n a|na|null)\b")
PAIR = {"location": {"rural", "urban"}, "approach": {"open", "endoscopic"}}


def clean(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def dimension(question):
    text = clean(question)
    match = SPLIT.search(text)
    phrase = match[1] if match else text.partition(" by ")[2]
    if not phrase:
        return None
    for name, labels in DIMENSIONS.items():
        for label in labels:
            if phrase == label or re.fullmatch(re.escape(label) + r" (?:in|for|during) 20\d\d(?: [a-z]{2})?", phrase):
                return name
    return "unknown"


def coverage(name, table, title, state, year):
    """Only the lab's annual long-form tables. Never infer coverage from a title."""
    if table is None:
        return "missing_file"
    _, columns, rows = table
    if any(type(c) is not str for c in columns):
        return "unverified_scope"
    headers = [clean(c) for c in columns]
    if len(set(headers)) != len(headers):
        return "ambiguous_columns"
    dims = set(headers).intersection(DIMENSIONS.get(name, ()))
    if not dims and name in ("county", "region") and "geography" in headers:
        dims.add("geography")
    if len(dims) != 1:
        return "missing_breakdown"
    column = dims.pop()
    required = {"measure name", "score", "start date", "end date"}
    if not required.issubset(headers) or bool(state) != ("state" in headers):
        return "unverified_scope"
    allowed = required | {column, "measure id", "state"}
    if column == "geography":
        allowed.add("geography type")
    if set(headers) - allowed:
        return "unverified_scope"
    values = {}
    for row in rows:
        if len(row) != len(headers) or any(type(v) is not str for v in row):
            return "unverified_scope"
        data = dict(zip(headers, row, strict=True))
        if (data["measure name"] != title or data.get("state", "") != state
                or data["start date"] != "01/01/" + year or data["end date"] != "12/31/" + year):
            continue
        label = clean(data[column])
        if (name in ("birth weight", "age", "hospital size") and re.search(r"\d", label)
                and not POOLED.match(label)):
            # A boundary operator is part of the category, not punctuation.
            label = re.sub(r"[–—−]", "-", data[column].lower().strip().rstrip(".*"))
            label = re.sub(r"(?<=\d),(?=\d{3}\b|\d{3}[a-z])", "", label)
            label = re.sub(r"\s+", "", label)
        if column == "geography":
            level = clean(data.get("geography type", ""))
            if level and level != name:
                continue
            if not level and not (label.startswith(name + " ") or label.endswith(" " + name)):
                continue
            label = label.removeprefix(name + " ").removesuffix(" " + name)
        if not label or POOLED.match(label):
            continue
        if label in values:
            return "ambiguous_rows"
        values[label] = bool(re.fullmatch(r"-?\d+(?:\.\d+)?", data["score"].strip()))
    if name == "sex" and not ({"male", "female"} <= values.keys() or {"m", "f"} <= values.keys()):
        return "missing_breakdown"
    if len(values) < 2 or not PAIR.get(name, set()) <= values.keys():
        return "missing_breakdown"
    return "verified" if all(values.values()) else "missing_cell"


def grouping(question, card, table):
    name = dimension(question)
    if name is None:
        return None
    text = clean(card["title"] + " " + card["description"])
    mentioned = any(" " + label + " " in " " + text + " " for label in DIMENSIONS.get(name, ()))
    states = re.findall(r"\(([A-Z]{2})\)", question)
    years = re.findall(r"\b20[0-9]{2}\b", question)
    if len(states) > 1 or len(years) != 1 or not semantic.old.baseline.first.level(question):
        status = "unverified_scope"
    else:
        status = coverage(name, table, card["title"], states[0] if states else "", years[0])
    return dict(dimension=name, mentioned=mentioned, status=status)


# Keep age units distinct. Unqualified patient age ranges are years.
AGE = re.compile(
    r"\b(?:age[sd]?|adults?|patients?|infants?|children|women|men|newborns?)\s+"
    r"(\d{1,3})\s*(?:[-–—−]|to|through)\s*(\d{1,3})\b(?:\s*(days?|months?|years?)\b)?", re.I)


def spans(text):
    return {(int(m[1]), int(m[2]), (m[3] or "years").lower().rstrip("s"))
            for m in AGE.finditer(text)}


def semantic_holds(question, card):
    # Preserve legacy event/setting/schedule/age decisions. Only recompute interval.
    holds = [h for h in semantic.assess(question, card)["hold"] if h != "conflict_interval"]
    asked = spans(question)
    offered = spans(card["description"]) or spans(card["title"])
    if asked and offered and asked.isdisjoint(offered):
        holds.append("conflict_age_span")

    def windows(text):
        return semantic.concepts(AGE.sub(" ", text), "interval")

    want = windows(question)
    got = windows(card["description"]) or windows(card["title"])
    if want and got and want.isdisjoint(got):
        holds.append("conflict_interval")
    return holds


def corroborated(question, card):
    """Narrow exception for an unclassified single-word rate after one known procedure."""
    asked = procedure.procedures(question)
    if len(asked) != 1 or procedure.measures(question):
        return False
    text = card["description"].lower().split(".")[0]
    full = (card["title"] + " " + card["description"]).lower()
    if spans(full) != spans(question):
        return False
    for phrase in (question.lower(), full):
        if re.search(r"\b(?:age[sd]?|older|younger|under|over|pediatric)\b|\d\+|\d\s*[-–—−]", AGE.sub(" ", phrase)):
            return False
    # Remove only an explicit matching population exclusion from the negation scan.
    exclusion = re.search(r"\bexcluding (?:those with (?:a )?)?([a-z ]+ diagnosis)\b", question.lower())
    if "exclud" in question.lower() and not exclusion:
        return False
    if exclusion:
        phrase = exclusion[1].removesuffix("diagnosis") + "diagnoses"
        clause = ". excludes " + phrase + "."
        if clause not in full:
            return False
        full = full.replace(clause, ".")
    if (procedure.procedures(full) != asked or procedure.measures(full)
            or re.findall(r"\b20\d{2}\b", text) != re.findall(r"\b20\d{2}\b", question)
            or ("national" in text) != ("national" in question.lower())
            or "national" not in text or "state " in text or " for " in text
            or re.search(r"\b(?:no|not|never|exclu\w*|without|except|unavailable|unrelated|instead|only|non|unreported|missing|denied)\b", full)):
        return False
    match = re.search(r"\brate of ([a-z]{4,30}) (?:during|after|following|among|for)\b", question.lower())
    if not match or match[1] in semantic.STOP:
        return False
    outcome = match[1]
    proc = next(iter(asked))
    tail = re.fullmatch(r"(?:20\d\d )?(?:national )?" + outcome
                        + r" rate((?: during [a-z ]+)? (?:after|following) " + proc
                        + r" surgery)(?:, ages? [0-9 –—+-]+)?", text)
    return bool(tail and ("rate of " + outcome + tail[1]) in question.lower())


def check(question, card, table, fixed, base, *, groups, revised):
    verdict = base["verdict"]
    reason = base["reason"]
    if (revised and verdict == "uncertain" and fixed == "accepted" and reason == "unclear"
            and table is not None and corroborated(question, card)):
        verdict, reason = "accepted", "corroborated"
    evidence = grouping(question, card, table) if groups else None
    holds = (semantic_holds(question, card) if revised else list(semantic.assess(question, card)["hold"]))
    if evidence and evidence["status"] != "verified":
        holds.append(evidence["status"])
    if verdict == "accepted" and holds:
        verdict, reason = "held", holds[0]
    return dict(verdict=verdict, reason=reason, group=evidence, holds=holds)

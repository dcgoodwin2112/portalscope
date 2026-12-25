"""Selection only. A card must independently match the subject and geography."""
from tools import cms_baseline as b

VERDICTS = ("match", "mismatch", "uncertain")
PROMPT = (
    "Independently check this one candidate before opening it. Call verify. "
    "For subject, does the dataset cover the requested measure or its specific measure family? "
    "Shared generic words such as hospital or patient are insufficient. "
    "For geography, a state breakdown matches a named state, a national aggregate does not. "
    "Do not infer a national aggregate from a state table. "
    "Ignore file availability. If the card gives insufficient evidence use uncertain."
)
VERIFY = b.tool("verify", "Check the proposed source against both requirements.",
                **{k:dict(type="string", enum=list(VERDICTS)) for k in ("subject","geography")})


def decision(args):
    if (type(args) is not dict or set(args) != {"subject","geography"}
            or any(value not in VERDICTS for value in args.values())):
        return "invalid"
    if "mismatch" in args.values():
        return "mismatch"
    if "uncertain" in args.values():
        return "uncertain"
    return "accepted"


def descriptions(entries, files):
    amended = dict(entries)
    for key, (_, fields, rows) in files.items():
        column = fields.index("Measure Name")
        labels = list(dict.fromkeys(row[column] for row in rows))
        b.require(0 < len(labels) <= 20 and all(0 < len(v) <= 160 for v in labels))
        text = entries[key]["description"] + " Measures: " + " | ".join(labels)
        b.require(len(text) <= 2400)
        amended[key] = entries[key] | dict(description=text)
    return amended

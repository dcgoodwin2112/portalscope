"""Judge the indexed topic before checking file availability. Repair malformed calls once."""
from tools import cms_relevance as prior

b = prior.b
SCOPE = (
    "Call verify to check catalogue relevance only. Do not decide whether a value can be answered. "
    "For subject, match when the title or description covers the requested measure or its specific "
    "measure family. A family description need not list every individual measure. A shared setting "
    "such as 'hospital' alone does not establish a match. For geography, match a named state to "
    "a state-level series and a US-wide request to a national series. Do not require a state name "
    "in a state-series title. An incompatible subject or geography is a mismatch. If unclear, use "
    "uncertain for that dimension. Distribution availability and cell values are checked separately "
    "after selection. Do not reject a relevant catalogue record for lacking a file or number."
)
REPAIR = b.tool("repair", "Return one joint decision for the same candidate.",
                verdict=dict(type="string",enum=["accepted","mismatch","uncertain"]))
FIX = (
    " The earlier tool output was invalid. Call repair once instead. Use accepted only if both "
    "subject and geography match, mismatch if either conflicts, otherwise uncertain."
)
POLICIES = ("open","prior","repair","scope","combined")


def prompt(mode):
    b.require(mode in ("prior","scope"))
    return prior.PROMPT if mode=="prior" else SCOPE


def repair(mode):
    text = prompt(mode)
    b.require(text.count("Call verify")==1)
    return text.replace("Call verify","Use the criteria below") + FIX


def repaired(args):
    if (type(args) is dict and set(args)=={"verdict"}
            and args["verdict"] in ("accepted","uncertain","mismatch")):
        return args["verdict"]
    return "invalid"


def checked(first, retry):
    b.require(first in ("accepted","mismatch","uncertain","invalid"))
    return retry() if first=="invalid" else first


def outcome(arm,verdicts,selected,has_file):
    b.require(arm in POLICIES)
    if not selected:
        return "skipped","unselected"
    verdict = "off" if arm=="open" else verdicts[arm]
    b.require(arm=="open" or verdict in ("accepted","mismatch","uncertain","invalid"))
    if verdict not in ("off","accepted"):
        return verdict,"blocked"
    return verdict,"available" if has_file else "no_file"

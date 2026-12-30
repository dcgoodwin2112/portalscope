"""Private, append-only stage history for one paired local catalogue check."""
from contextlib import contextmanager
from html import escape
import hmac
import json
import os
import re
import secrets
import stat

from .. import netpolicy
from . import search_probe as probe, selection
from .imports import unique, reject_constant
from .selection import Problem, digest

VERSION = "search-check/1"
INVALID = "definition: Choose an intact search check and its original targeted scan."
LIMIT = 64
KEY = ".search-key"
REASONS = {
    "pending": ("Awaiting evidence", "Operator · Record two baseline passes and a changed pair."),
    "retained": ("Both phrases retained", "Publisher · Keep this check for the next catalogue change."),
    "loss_a": ("Phrase A left the first eight", "Catalogue operator · Check indexing and the recent change. Phrase B still found the target."),
    "loss_b": ("Phrase B left the first eight", "Catalogue operator · Check indexing and the recent change. Phrase A still found the target."),
    "shared_loss": ("Both phrases lost visibility", "Catalogue operator · Investigate the shared change before attributing a cause."),
    "unstable": ("Repeats disagree", "Operator · Review variation before drawing conclusions."),
    "no_baseline": ("No stable two-phrase baseline", "Operator · Confirm the original hits in a separate check."),
    "incomparable": ("Target or metadata changed during measurement", "Data owner · Verify identity, access and revision before repeating."),
    "inconclusive": ("Evidence incomplete", "Operator · Inspect the first stop and unstarted slots. Use a fresh check after resolving it."),
}
LIMITATION = ("First eight results only. Deeper matches, cause and index readiness are unverified. "
              "No agent was tested. A return to visibility cannot verify site restoration.")


def terms(text):
    try:
        data = json.loads(text, object_pairs_hook=unique, parse_constant=reject_constant)
        if isinstance(data,dict) and set(data) == {"a","b"}:
            pair = [data["a"],data["b"]]
            if all(type(s) is str and 1 <= len(s) <= 80 and all(
                    word.isalpha() and word.upper() not in {"NOT","AND","OR"} for word in s.split(" ")
                    ) for s in pair) and pair[0].casefold() != pair[1].casefold():
                return pair
    except (ValueError, RecursionError):
        pass
    raise Problem("invalid: Supply two distinct public phrases as a and b. Use letters and single spaces, 1–80 characters.")


def _spec(w, scan):
    record = w.lookup(scan)
    pin = selection.pin(record)
    url = record["settings"]["url"]
    origin, _ = netpolicy.portal_url(url)
    if not origin.is_ip or not netpolicy.is_loopback(origin.host):
        raise Problem("permission: Use a targeted scan on a literal loopback address.")
    if (len(pin["items"]) != 1 or pin["platform"] not in ("ckan","dkan")
            or pin["base"] != netpolicy.base_path(url) or record["selectionDigest"] != selection.signature(record)):
        raise Problem(INVALID)
    if record["settings"]["interval"] > 10:
        raise Problem("pacing: The saved interval cannot fit two passes in 90 seconds. Leave this check unstarted.")
    item = pin["items"][0]
    if not all(selection.safe(item[k]) for k in ("handle","key")):
        raise Problem(INVALID)
    return dict(version=VERSION, scan=scan, source=record["selectionDigest"], site=pin["platform"],
                base=pin["base"], url=url, handle=item["handle"], key=item["key"],
                interval=max(1,record["settings"]["interval"]), limit=probe.WINDOW)


@contextmanager
def library(w):
    with w.lock:
        fd = os.open(w.root, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
        try:
            info = os.fstat(fd)
            lease = os.stat(".lock",dir_fd=fd,follow_symlinks=False)
            if (info.st_uid != os.getuid() or info.st_mode & 0o077
                    or not os.path.samestat(lease,os.fstat(w.lease.fileno()))):
                raise Problem(INVALID)
            yield fd
        finally:
            os.close(fd)


def _read(fd, name, cap):
    f = os.open(name,os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,dir_fd=fd)
    with os.fdopen(f,"rb") as stream:
        s = os.fstat(f)
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or s.st_mode & 0o077 or s.st_uid != os.getuid() or s.st_size > cap:
            raise Problem(INVALID)
        return stream.read(cap+1)


def _write(fd, name, body):
    tmp = ".search-write-"+secrets.token_hex(16)
    f = os.open(tmp,os.O_WRONLY | os.O_CREAT | os.O_EXCL,0o600,dir_fd=fd)
    try:
        with os.fdopen(f,"wb") as stream:
            stream.write(body)
            stream.flush()
            os.fsync(f)
        os.replace(tmp,name,src_dir_fd=fd,dst_dir_fd=fd)
        os.fsync(fd)
    except BaseException:
        try:
            os.unlink(tmp,dir_fd=fd)
        except FileNotFoundError:
            pass
        raise


def _seal(fd, purpose, data):
    try:
        secret = _read(fd,KEY,32)
    except OSError:
        raise Problem(INVALID) from None
    if len(secret) != 32:
        raise Problem(INVALID)
    return hmac.digest(secret,digest([VERSION,purpose,data]).encode(),"sha256").hex()


def _save(fd, check):
    envelope = dict(check=check, seal=_seal(fd,"record",check))
    body = json.dumps(envelope,allow_nan=False).encode()
    if len(body)>65536:
        raise Problem(INVALID)
    _write(fd,".search-"+check["id"]+".json",body)


def _load(fd, key):
    if not isinstance(key,str) or not re.fullmatch("[a-f0-9]{16}",key):
        raise Problem(INVALID)
    try:
        data = json.loads(_read(fd,".search-"+key+".json",65536),object_pairs_hook=unique,parse_constant=reject_constant)
        check = data["check"]
        if (check["id"] == key and check["spec"]["version"] == VERSION
                and hmac.compare_digest(_seal(fd,"record",check),data["seal"])):
            return check
    except (KeyError,ValueError,TypeError,OSError,RecursionError,OverflowError):
        pass
    raise Problem(INVALID)


def _ids(fd):
    return sorted(m[1] for name in os.listdir(fd) if (m:=re.fullmatch(r"\.search-([a-f0-9]{16})\.json",name)))


def create(w, scan, text):
    with library(w) as fd:
        check = dict(id=secrets.token_hex(8),spec=_spec(w,scan),terms=terms(text),stages=[])
        keys = _ids(fd)
        if len(keys) >= LIMIT or check["id"] in keys:
            raise Problem("Use another workspace. At most 64 search definitions are allowed.")
        if not keys and KEY not in os.listdir(fd):
            _write(fd,KEY,secrets.token_bytes(32))
        _save(fd,check)
        return summary(check)


def _stable(row):
    x,y = row["passes"]
    return all((x[s]["result"]=="hit") == (y[s]["result"]=="hit") for s in ("a","b"))


def _hits(row):
    return {s for s in ("a","b") if all(p[s]["result"]=="hit" for p in row["passes"])}


def decide(rows):
    reason = next((r["reason"] for r in rows[:2] if r["reason"] != "none"),"none")
    if reason in ("identity","drift"):
        outcome = "incomparable"
    elif reason != "none":
        outcome = "inconclusive"
    elif any(not _stable(r) for r in rows[:2]):
        outcome = "unstable"
    elif rows and len(_hits(rows[0])) < 2:
        outcome = "no_baseline"
    elif len(rows) < 2:
        outcome = "pending"
    else:
        after = _hits(rows[1])
        outcome = ("retained" if len(after)==2 else "shared_loss" if not after
                   else "loss_a" if "b" in after else "loss_b")
    recovery = "pending"
    if len(rows)==3:
        original,_,restored = rows
        back = (original["reason"] == restored["reason"] == "none"
                and len(_hits(original)) == len(_hits(restored)) == 2
                and original["passes"][0]["field"] == restored["passes"][0]["field"])
        recovery = "observed_again" if back else "unverified"
        if outcome not in ("loss_a","loss_b","shared_loss") and back:
            recovery = "not_applicable"
    return dict(outcome=outcome,reason=reason,recovery=recovery)


def summary(check):
    rows = check["stages"]
    next_stage = probe.STAGES[len(rows)] if len(rows)<3 and all(r["reason"]=="none" for r in rows) else None
    result = decide(rows)
    if next_stage == "changed" and result["outcome"] != "pending":
        next_stage = None
    return dict(id=check["id"],scan=check["spec"]["scan"],platform=check["spec"]["site"],
                nextStage=next_stage,**result)


def review(check):
    data = summary(check)
    title, step = REASONS[data["outcome"]]
    if len(check["stages"]) >= 2:
        title = "Baseline vs changed · " + title
    if data["recovery"] == "unverified":
        step = "Restored visibility unverified. Check the restored passes and original metadata. " + step
    stages = []
    for row in check["stages"]:
        pairs = []
        for attempt in row["passes"]:
            calls = [{k:v for k,v in attempt[slot].items() if k!="field"} | dict(slot=slot)
                     for slot in ("before",*attempt["order"],"after")]
            pairs.append(dict(ref=attempt["ref"],start=attempt.get("start"),end=attempt.get("end"),
                              requests=sum(c["dispatch"]=="sent" for c in calls),calls=calls))
        stages.append(dict(name=row["name"],reason=row["reason"],setup=row["setup"],passes=pairs))
    rows = check["stages"]
    changed = None
    if len(rows)>=2 and all(row["reason"] == "none" for row in rows[:2]):
        changed = rows[0]["passes"][0]["field"] != rows[1]["passes"][0]["field"]
    return dict(data,version=VERSION,title=title,next=step,limit=LIMITATION,stages=stages,
                metadataChanged=changed, metadataNote="Title or description change · "+{True:"observed",False:"none observed",None:"unknown"}[changed],
                validation="accepted",modelCalls=0,window=probe.WINDOW)


def read(w, id=None):
    with library(w) as fd:
        if id is None:
            rows,unavailable = [],0
            for key in _ids(fd):
                try:
                    rows.append(summary(_load(fd,key)))
                except Problem:
                    unavailable += 1
            return dict(checks=rows,unavailable=unavailable)
        data = review(_load(fd,id))
        return dict(data,html=brief(data))


def remove(w, key, confirm):
    if key != confirm:
        raise Problem("Repeat the check ID with --confirm to remove its definition and history.")
    with library(w) as fd:
        _load(fd,key)
        os.unlink(".search-"+key+".json",dir_fd=fd)
        os.fsync(fd)
        return dict(removed=key)


def run(w, a):
    with library(w) as fd:
        check = _load(fd,a.id)
        spec = check["spec"]
        if _spec(w,spec["scan"]) != spec:
            raise Problem(INVALID)
        origin,_ = netpolicy.portal_url(spec["url"])
        if w.sites.get(origin) != netpolicy.same_server_key(origin.host):
            raise Problem("permission: Include --local ORIGIN for this exact loopback target on preview and run.")
        rows = check["stages"]
        weak = len(rows)==1 and rows[0]["reason"]=="none" and a.stage=="changed" and not summary(check)["nextStage"]
        if weak and not a.observe_only:
            raise Problem("The baseline is unstable or lacks both hits. Stop here. Use --observe-only for a planned ungraded comparison.")
        if a.observe_only != weak or (not weak and a.stage != summary(check)["nextStage"]) or any(
                r["request"] == a.request_id for r in rows):
            raise Problem("approval: Use a fresh preview for the next stage. Consumed stages cannot be replayed.")
        if not re.fullmatch("[0-9a-f]{32}",a.request_id):
            raise Problem("approval: Invalid request ID.")
        token = _seal(fd,"approval",[check,a.stage,a.request_id,w.sites[origin],a.observe_only])
        if a.dry_run:
            return dict(summary(check),origin=str(origin),stage=a.stage,approval=token,request_id=a.request_id,
                        setup=1,requests=8,modelCalls=0,observationOnly=weak,
                        notice="The local portal receives both saved public phrases. Robots rules or pacing may stop this stage.")
        if not a.approve or not a.approve.isascii() or not hmac.compare_digest(a.approve,token):
            raise Problem("approval: Preview with --dry-run and pass its --request-id and --approve unchanged.")
        transport = probe.prepare(w, spec)
        row = probe.stage(a.stage,a.request_id)
        check["stages"].append(row)
        _save(fd,check)
        probe.collect(w,dict(spec,terms=check["terms"]),row,lambda: _save(fd,check),transport)
        return review(check)


def cell_text(cell):
    if cell["dispatch"] == "not_started":
        return "Not started"
    if cell["result"] in ("hit","empty","miss"):
        return f"{cell['result'].capitalize()} · {cell['inspected']} of {cell['total']} inspected"
    return cell["result"].capitalize()


def brief(data):
    lines = []
    for stage in data["stages"]:
        for i, pair in enumerate(stage["passes"],1):
            words = {cell["slot"]:escape(cell_text(cell)) for cell in pair["calls"]}
            lines.append(f'<tr><th scope="row">{escape(stage["name"].capitalize())} {i}</th><td>{words["a"]}</td><td>{words["b"]}</td><td>{escape(stage["reason"])}</td></tr>')
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>PortalScope · Native search check</title>
<style>
body{{max-width:46rem;margin:4% auto;padding:0 4%;font:16px/1.45 system-ui;color:#143649}}
header{{border-top:5px solid #07746b;padding-top:14px;color:#04645e;font-weight:bold}}
h1{{line-height:1.12}}table{{width:100%;border-collapse:collapse;text-align:left;table-layout:fixed;overflow-wrap:anywhere}}
th,td{{border-bottom:1px solid #bfcccf;padding:8px 3px}}aside{{border-left:4px solid #087168;padding-left:14px}}
@media(max-width:480px){{table{{font-size:13px}}}}@media print{{body{{font-size:11pt}}}}
</style><header>PortalScope · {escape(data['platform'].upper())} · Native search · v1</header>
<main><h1>{escape(data['title'])}</h1><aside>{escape(data['next'])}</aside>
<p>{escape(data["metadataNote"])}</p>
<p>Visibility after restoration · {data['recovery'].replace('_',' ')}</p>
<table><thead><tr><th>Pass</th><th>Phrase A</th><th>Phrase B</th><th>Stage stop</th></tr></thead>
<tbody>{''.join(lines)}</tbody></table>
<p>A miss means the target was outside the inspected results. Empty means the search returned no records.</p>
<p>{escape(data['limit'])}</p></main></html>
"""

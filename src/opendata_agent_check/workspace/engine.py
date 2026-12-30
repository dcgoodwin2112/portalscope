"""Bounded live portal checks. The worker owns the runner and publishes immutable snapshots."""

import hashlib
import json
import os
import re
import secrets
import stat
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit

from .. import compare, netpolicy
from ..cli import sample_options
from ..fetcher import Fetcher, Limits
from ..observatory import checks, clean
from ..redact import MARK, Redactor
from ..requestlog import RequestLog
from ..results import Results
from ..run import Options
from . import selection
from .selection import Problem
from ..sample import MAX_SAMPLE
from .reports import CHECKS

ACTIVE = ("queued", "running", "stopping")
IDENTIFIER = re.compile(r"[0-9a-f]{16}")
MAX_LOG = 1200
EVIDENCE = frozenset("""links truncated first_relation first_target first_in final_url
    status description kind version platform generator row_limit row_limit_source
    listed total_reported publisher_sample datasets conforms_to datasets_read validated_against_schema
    bytes_read bytes robots group crawl_delay_seconds api_requests_judged
    disallowed_to_this_client made_despite_robots""".split())


class Stopped(Exception):
    pass


def ascii_host(url):
    # The browser and Python apply different IDNA rules to some Unicode labels.
    if not urlsplit(url).netloc.isascii():
        raise Problem("Use the ASCII (Punycode) spelling of the portal hostname.")


def allowed_sites(values, port):
    """Only the CLI can register an extra origin. Pin named sites to a private IP."""
    sites = {}
    for grant in values:
        url, _, address = grant.partition("=")
        origin = netpolicy.parse_origin(url)
        ascii_host(url)
        if origin.is_ip:
            if address:
                raise Problem("An IP literal cannot be remapped.")
            address = origin.host
        if origin.host == "localhost" and not address:
            address = "127.0.0.1"
        if not address:
            raise Problem("Pin a named local site with --local ORIGIN=PRIVATE_IP.")
        ip = netpolicy.same_server_key(address)
        if netpolicy.classify(ip) != "private" or origin.port == port or origin.port in (1234, 11434):
            raise Problem("Use a private portal address and a dedicated portal port.")
        sites[origin] = ip
    return sites


def target_url(value, sites):
    try:
        if not isinstance(value, str) or len(value) > 600 or "#" in value:
            raise ValueError
        origin, target = netpolicy.portal_url(value)
        url = str(origin) + target
        if (clean(url, 700) != url or Redactor().url(url) != url or MARK in url
                or Redactor().whole(target) != target):
            raise ValueError
    except (ValueError, UnicodeError):
        raise Problem("Enter a portal URL without credentials, secrets, query or fragment.") from None
    ascii_host(value)
    if origin not in sites and (origin.scheme != "https" or origin.host == "localhost"
                                or (origin.is_ip and netpolicy.classify(origin.host) != "public")):
        raise Problem("Use public HTTPS or register this exact local origin with --local.")
    return url


@dataclass(frozen=True)
class Settings:
    url: str
    sample: int = 5
    budget: int = 60
    interval: int = 1
    baseline: str = ""
    reuse: bool = False

    def validated(self, sites):
        for value, lo, hi in ((self.sample, 1, MAX_SAMPLE), (self.budget, 1, 200), (self.interval, 0, 30)):
            if type(value) is not int or not lo <= value <= hi:
                raise Problem("Check sample size, request limit and pacing.")
        if not isinstance(self.baseline, str) or type(self.reuse) is not bool or (self.reuse and not self.baseline):
            raise Problem("Select a saved baseline to reuse its sample.")
        url = target_url(self.url, sites)
        return Settings(url, self.sample, self.budget, self.interval, self.baseline, self.reuse)


def read_file(directory, name, limit):
    """Read one regular results file through a pinned directory. Never follow embedded paths."""
    parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise Problem("Expected a regular results file.")
            return stream.read(limit + 1)
    finally:
        os.close(parent)


def import_check(directory):
    body = read_file(directory, "results.json", compare.MAX_BYTES)
    doc = compare.parse(body)
    if doc.get("tasks") is not None or doc.get("mcp") or doc["schema_version"] != "0.5":
        raise Problem("Register a current portal check without MCP or agent tests.")
    limits = doc["run"]["limits"]
    if not (0 <= limits["min_interval_seconds"] <= 3600 and 1 <= limits["max_requests_per_origin"] <= 1000):
        raise Problem("Invalid recorded check limits.")
    layers = {"access": 1, "catalogue": 2, "pages": 3, "api": 4}
    if not doc["findings"] or any(
            f["id"] not in CHECKS or f["layer"] != layers[f["id"].split(".")[0]] for f in doc["findings"]):
        raise Problem("Expected only portal checks from layers 1–4.")
    if doc["run"]["complete"] and any(
            item["status"] in ("refused", "not-tested") for f in doc["findings"] for item in [f, *f["items"]]):
        raise Problem("Recorded coverage conflicts with the findings.")
    view = checks(doc)
    rows = view["rows"]
    if (len(rows) > 100 or len({f["id"] for f in rows}) != len(rows)
            or any(len({i["key"] for i in f["items"]}) != len(f["items"]) for f in rows)):
        raise Problem("Ambiguous or oversized check results.")
    origin, path = netpolicy.portal_url(doc["run"]["target"])
    ascii_host(doc["run"]["target"])
    if Redactor().whole(path) != path or MARK in path or "#" in doc["run"]["target"]:
        raise Problem("A redacted target cannot be registered.")
    if str(origin) != doc["run"]["origin"]:
        raise Problem("The recorded target and origin disagree.")
    return hashlib.sha256(body).hexdigest()[:16], doc


def scan_diagnostic(row):
    """A worker can finish recording a scan without receiving a single HTTP response."""
    log = row.get("requests")
    if (row.get("kind") or row.get("imported") or row["state"] != "finished" or not log
            or len(log) >= MAX_LOG or any(r.get("status") is not None for r in log)):
        return None
    return no_http_response()


def no_http_response():
    return dict(code="no-http-response", message="No HTTP response was recorded. Check network permissions, "
                "the target address, local mapping and certificate trust before retrying. "
                "Portal readiness could not be assessed.")


def request_view(entry):
    return {k: entry[k] for k in ("seq", "method", "sent", "status", "bytes", "elapsed_ms", "truncated",
                                   "outcome", "purpose")} | {"url": clean(entry["url"]), "detail": clean(entry["detail"])}


def projection(doc):
    result = checks(doc)
    for row, finding in zip(result["rows"], doc["findings"]):
        row["requests"] = finding["requests"][:200]
        row["evidence"] = {
            key: clean(v) if isinstance(v, str) else v
            for key, v in finding["evidence"].items()
            if key in EVIDENCE and type(v) in (str, int, bool)
        }
    result["datasets"] = [
        dict(key=clean(d["key"]), found=d["found"], recorded=d["distributions_recorded"],
             unmatched=d["unmatched_distributions"], distributions=[clean(x) for x in d["distributions"]],
             missing=[clean(x) for x in d["missing_distributions"]])
        for d in (doc["sample"] or {}).get("datasets", [])
    ]
    return result


def comparison(before, after, partial):
    """Pending checks cannot count as coverage differences or regressions."""
    result = compare.compare(before, after, item_limit=None)
    arrived = {f["id"] for f in after["findings"]}
    paired = (not any(MARK in d["run"]["target"] for d in (before, after))
              and compare._same_page(before, after) and compare._portal(before) == compare._portal(after))
    waiting = partial and not after["platform"]
    unknown = not before["platform"] or not after["platform"]
    paired = paired and not unknown
    notes = [clean(n.partition(" (")[0] if n.startswith("the runs were made by different tool versions") else n)
             for n in result["notes"] if not (partial and "second run is incomplete" in n)]
    if partial and not after["sample"]:
        notes = [n for n in notes if "sampled different" not in n]
    if waiting:
        notes = [n for n in notes if "detected no platform" not in n]
        notes.append("Waiting for portal detection.")
    elif unknown:
        notes.append("Portal identity could not be confirmed. Inspect side by side only.")
    elif not paired:
        notes.append("Different targets or installations. Inspect side by side only.")
    changes = {}
    for field, kind in (("changed", "changed"), ("coverage", "coverage")):
        for row in result[field]:
            if partial and row["id"] not in arrived:
                continue
            changes[clean(row["id"])] = dict(kind=kind, why=clean(row.get("why", "")),
                                             items=[clean(i["key"]) for i in row.get("items", [])])
    return dict(notes=notes, paired=paired, changes=changes if paired else {},
                unchanged=result["unchanged"] if paired else 0, provisional=partial)


def save(path, value):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(value, f, allow_nan=False)
    os.replace(tmp, path)


class LiveLog(RequestLog):
    def record(self, **kwargs):
        seq = super().record(**kwargs)
        self.notify("request", self.entries[-1])
        return seq


class LiveResults(Results):
    def add_finding(self, *args, **kwargs):
        super().add_finding(*args, **kwargs)
        self.notify("finding", self._findings[-1])

    def set_platform(self, *args, **kwargs):
        super().set_platform(*args, **kwargs)
        self.notify("platform", self._platform)

    def set_sample(self, **kwargs):
        super().set_sample(**kwargs)
        self.notify("sample", self._sample)


class Workspace:
    def __init__(self, root, sites=None, imports=(), ca_file=None, wiring=None, models=(), discovery_root=None, mcp=None):
        from . import discovery, experiments, payment_live, source_choice
        self.models = experiments.model_choices(models)
        import fcntl
        self.root = Path(root).expanduser()
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.root.is_symlink() or self.root.stat().st_mode & 0o077 or self.root.stat().st_uid != os.getuid():
            raise Problem("Use a private workspace directory owned by you (mode 700).")
        self.lease = open(self.root / ".lock", "a")
        try:
            fcntl.flock(self.lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.lease.close()
            raise Problem("This workspace is in use.") from None
        self.lock = threading.RLock()
        self.sites = sites or {}
        self.mcp = mcp or {}
        self.ca_file, self.wiring = ca_file, wiring
        self.worker = None
        self.cancel = threading.Event()
        self.records = {}
        self.docs = {}
        self.reports = {}
        self.keys = {}
        self.active = None
        self.draft = None
        self.author = None
        self.closing = False
        try:
            for file in self.root.glob("*.json"):
                if not IDENTIFIER.fullmatch(file.stem) or file.is_symlink():
                    continue
                record = json.loads(file.read_bytes())
                key = file.stem
                if record["id"] != key:
                    raise Problem("Workspace index mismatch.")
                if record.get("report"):
                    self.reports[key] = record
                    continue
                if record["state"] in ACTIVE:
                    record["state"] = "interrupted"
                    save(file, record)
                if record.get("kind") == "source":
                    source_choice.restore(record)
                elif record.get("kind") == "procurement":
                    payment_live.restore(record)
                elif record.get("kind") == "discovery":
                    discovery.restore(record)
                elif record.get("kind") in ("questions", "agent"):
                    experiments.restore(self, record)
                elif record["state"] == "finished":
                    try:
                        folder = self.root / key
                        digest, doc = import_check(folder)
                        if (digest != record.get("digest") or doc["run"]["target"] != record["settings"]["url"]
                                or projection(doc) != record["view"]):
                            raise Problem("Changed recording.")
                        if "selection" in record or "selectionDigest" in record or record["settings"].get("datasets"):
                            if record.get("selectionDigest") != selection.signature(record):
                                raise Problem("Selection changed.")
                        self.docs[key] = doc
                    except (OSError, ValueError, TypeError, KeyError):
                        record.pop("selection", None)
                        record.update(state="failed", error="The saved recording changed or is missing. Baseline disabled.")
                        save(file, record)
                self.records[key] = record
                self.keys[record["nonce"]] = key
            if discovery_root:
                discovery.archive(self, Path(discovery_root))
            for directory in imports:
                key, doc = import_check(directory)
                if key in self.records:
                    continue
                run = doc["run"]
                settings = Settings(clean(run["target"], 700), len((doc["sample"] or {}).get("datasets", [])) or 5,
                                    run["limits"]["max_requests_per_origin"], run["limits"]["min_interval_seconds"])
                self.records[key] = dict(id=key, state="finished", imported=True, label="CLI import",
                                         started=clean(run["started"]), elapsed=None, seq=1,
                                         settings=asdict(settings), requests=[], events=[], view=projection(doc))
                self.docs[key] = doc
        except Exception:
            self.lease.close()
            raise

    def shutdown(self):
        with self.lock:
            self.closing = True
            self.cancel.set()

    def close(self):
        self.shutdown()
        with self.lock:
            thread = self.worker
        if thread:
            thread.join()
        self.lease.close()

    def _publish(self, record):
        key = record["id"]
        record = dict(record, seq=record.get("seq", 0) + 1)
        save(self.root / (key + ".json"), record)
        self.records[key] = record
        return record

    def lookup(self, key):
        if not isinstance(key, str) or key not in self.records:
            raise Problem("Select an available run.")
        return self.records[key]

    def _existing(self, nonce, settings):
        if not isinstance(nonce, str) or not re.fullmatch("[a-f0-9]{32}", nonce):
            raise Problem("Invalid launch ID.")
        if self.author and self.author != threading.get_ident():
            raise Problem("Question verification is in progress.")
        if self.closing:
            raise Problem("Workspace is closing.")
        if nonce in self.keys:
            record = self.lookup(self.keys[nonce])
            if record["settings"] != settings:
                raise Problem("This launch ID was already used.")
            return {"id": record["id"]}
        if self.active:
            if self.draft and self.active == self.draft.id:
                raise Problem("A portal verification is running. Wait for it to finish or stop it.")
            raise Problem("One job is already running. Open it from Runs.")

    def start(self, nonce, **values):
        targets = values.get("datasets")
        if "datasets" in values:
            selection.configure(values, values.pop("datasets"))
        settings = Settings(**values).validated(self.sites)
        saved = asdict(settings)
        if targets is not None:
            saved["datasets"] = targets
        with self.lock:
            existing = self._existing(nonce, saved)
            if existing:
                return existing
            options = Options(sample_size=settings.sample)
            expected, prior = None, None
            if settings.baseline:
                old = self.lookup(settings.baseline)
                if old.get("kind") or old["state"] != "finished" or netpolicy.portal_url(old["settings"]["url"]) != netpolicy.portal_url(settings.url):
                    raise Problem("Use a finished baseline for this exact target.")
                if settings.reuse:
                    if (old.get("selection") or {}).get("targeted"):
                        prior = selection.pin(old)
                    doc = self.docs[settings.baseline]
                    options.saved_sample, options.saved_base_path = sample_options(doc)
                    expected = (doc["platform"] or {}).get("name")
                    if not expected:
                        raise Problem("This run has no identified platform.")
            return self._enqueue(nonce, saved, self._work, (settings, options, expected, targets, prior))

    def _enqueue(self, nonce, settings, worker, args, **extra):
        """Called under the workspace lock, after validation and deduplication."""
        key = secrets.token_hex(8)
        record = dict(id=key, state="queued", imported=False, nonce=nonce, settings=settings, label="",
                      started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), elapsed=0,
                      requests=[], events=[], view=None, **extra)
        self._publish(record)
        self.keys[nonce] = key
        self.active = key
        self.cancel.clear()
        self.worker = threading.Thread(target=worker, args=(key, *args), daemon=True)
        self.worker.start()
        return {"id": key}

    def stop(self, id):
        with self.lock:
            if self.draft and self.draft.id == id:
                # Verification can settle between a status poll and a Stop click.
                if id == self.active:
                    self.cancel.set()
                return {}
            record = self.lookup(id)
            if id == self.active and record["state"] in ACTIVE:
                self.cancel.set()
                self._publish(dict(record, state="stopping"))
            return {}

    def _work(self, key, settings, options, expected, targets, prior):
        started = time.monotonic()
        events, requests = [], []
        results = None
        state, error = "failed", "Check failed. Review the site settings and local storage."

        def check_stop():
            if self.cancel.is_set():
                raise Stopped

        def notify(kind, value):
            if kind == "request":
                requests.append(request_view(value))
                note = f"{value['method']} · {value['purpose']} · {value['status'] or value['outcome']}"
            elif kind == "finding":
                note = value["id"] + " · " + value["status"]
            elif kind == "platform":
                if expected and expected != value["name"]:
                    raise Problem("The platform changed. Start with a fresh sample.")
                note = "Detected " + value["name"].upper()
            else:
                note = "Selected sample"
            events.append(dict(n=len(events)+1, at=round(time.monotonic()-started, 1), text=clean(note)))
            snapshot = results.document()
            snapshot["findings"] = snapshot["findings"].copy()
            view = projection(snapshot)
            with self.lock:
                self.docs[key] = snapshot
                self._publish(dict(self.records[key], view=view, activity="", events=events[-300:], requests=requests[:MAX_LOG],
                                   elapsed=int(time.monotonic()-started)))
            check_stop()

        origin, _ = netpolicy.portal_url(settings.url)
        local = self.sites.get(origin)

        def activity(note):
            with self.lock:
                check_stop()
                self._publish(dict(self.records[key], activity=note))

        def dial(address, port, timeout):
            activity("Waiting for portal")
            return (self.wiring.dial if self.wiring else netpolicy.dial)(address, port, timeout)

        def wait(seconds):
            if self.wiring:
                self.wiring.sleep(seconds)
            else:
                activity(f"Pacing · {seconds:.1f} s")
                self.cancel.wait(seconds)
            check_stop()

        try:
            redactor = Redactor()
            log = LiveLog(redactor)
            log.notify = notify
            resolver = (lambda host, port: [local]) if local else (self.wiring.resolver if self.wiring else None)
            fetcher = Fetcher(settings.url, allow_private=bool(local), resolver=resolver, dial=dial, sleep=wait,
                              ca_file=self.ca_file if local or self.wiring else None, redactor=redactor, log=log,
                              limits=Limits(max_requests=settings.budget, min_interval=settings.interval))
            results = LiveResults(fetcher, target=settings.url)
            results.notify = notify
            with self.lock:
                check_stop()
                self._publish(dict(self.records[key], state="running", activity="Checking access"))
            run = selection.CatalogueRun(fetcher, results, settings.url, options).select(targets, prior)
            run.run()
            if (targets or prior) and not run.receipt:
                raise Problem("Targeted selection could not be verified. Check access and platform detection.")
            check_stop()
            path = self.root / key
            path.mkdir(mode=0o700)
            doc = results.write(path)
            digest, reread = import_check(path)
            if doc != reread or projection(reread) != self.records[key]["view"]:
                raise Problem("Published results differ from the live check.")
            with self.lock:
                self.docs[key] = reread
                record = dict(self.records[key], digest=digest)
                if run.receipt:
                    from .suitability import capture
                    record["selection"] = dict(run.receipt, suitability=capture(run, record))
                    record["selectionDigest"] = selection.signature(record)
                self.records[key] = record
            state, error = "finished", ""
        except Stopped:
            state, error = "stopped", "Stopped by operator. Evidence is partial."
        except Problem as exc:
            error = str(exc)
        except netpolicy.UrlError:
            error = "The portal path changed. Start with a fresh sample."
        except Exception:
            # Keep the failure local and the browser diagnostic free of raw exception text.
            error = "Check failed. Verify the portal settings and available workspace storage."
        finally:
            with self.lock:
                final = dict(self.records[key], state=state, error=error, elapsed=int(time.monotonic()-started))
                try:
                    self._publish(final)
                except OSError:
                    self.records[key] = dict(final, state="failed", error="Unable to save the run.", seq=final["seq"]+1)
                self.active = None

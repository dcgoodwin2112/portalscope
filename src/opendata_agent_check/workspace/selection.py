"""Read-only catalogue selection and bounded publisher metadata receipts."""
import hashlib
import json
import re
import unicodedata

from ..model import valid_key
from ..observatory import clean
from ..redact import MARK
from ..run import Run
from ..sample import MAX_DISTRIBUTIONS, MAX_SAMPLE

VERSION = "publisher-metadata/1"


class Problem(ValueError):
    """Only fixed, operator-facing diagnostics get to the browser."""


def safe(value):
    return valid_key(value) and MARK not in value and clean(value) == value


def label(value):
    """Only plain, redacted display names belong in the private picker."""
    shown = clean(value, 200)
    if (not shown or MARK in shown or shown.startswith("[masked") or "//" in shown
            or re.search(r"(?i)(?:\bwww\.|\b[a-z][\w+.-]*:\S|@|\?\S|(?:^|\s)/|\.\w+/)", shown)):
        return ""
    return shown


def parse(specs):
    """One handle per entry. A colon introduces a comma-separated resource list."""
    if type(specs) is not list or not 1 <= len(specs) <= MAX_SAMPLE:
        raise Problem("Select 1–20 datasets.")
    handles, resources, wanted = set(), set(), []
    for spec in specs:
        if not isinstance(spec, str) or len(spec) > 403:
            raise Problem("Invalid dataset selection.")
        handle, sep, suffix = spec.partition(":")
        keys = suffix.split(",") if sep else []
        if (not safe(handle) or handle in handles or len(keys) > MAX_DISTRIBUTIONS
                or not all(map(safe, keys)) or len(set(keys)) != len(keys) or resources.intersection(keys)):
            raise Problem("Choose distinct catalogue handles and up to three distinct resource IDs per dataset.")
        handles.add(handle)
        resources.update(keys)
        wanted.append((handle, keys or None, False))
    return wanted


def configure(values, targets):
    wanted = parse(targets)
    if "sample" in values and type(values["sample"]) is not int:
        raise Problem("Invalid selection size.")
    if values.get("reuse") or values.get("sample", len(wanted)) != len(wanted):
        raise Problem("Explicit datasets replace sampling. Omit the sample size and turn off reuse.")
    values["sample"] = len(wanted)


def digest(data):
    body = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(body.encode()).hexdigest()


def fingerprint(dataset):
    # Compare the adapter's bounded presentation, never addresses or table content.
    def text(value):
        return unicodedata.normalize("NFC", clean(value, 2000)).strip()

    resources = sorted([r.ref.key or "", text(r.title), text(r.format), text(r.media_type)]
                       for r in dataset.distributions)
    fields = dict(title=text(dataset.title), description=text(dataset.description),
                  licence=text(dataset.licence), resources=resources)
    return dict(metadata=digest([VERSION, dataset.ref.platform, dataset.ref.key, fields]),
                fields={k:digest(v) for k,v in fields.items()}, modified=digest(text(dataset.modified)))


def identify(dataset, handle, expected):
    key = dataset.ref.key
    name = dataset.ref.name if dataset.ref.platform == "ckan" else key
    if not dataset.identity_verified or not safe(key) or name != handle or expected is not None and key != expected:
        raise Problem("Dataset identity changed or was ambiguous. Check the current catalogue.")


def pin(record):
    """Bind generation and rechecks to a local receipt, never an imported plan alone."""
    receipt = record.get("selection")
    if (record.get("kind") or record.get("imported") or record["state"] != "finished"
            or not receipt or receipt["version"] != VERSION or not receipt["targeted"]):
        raise Problem("Choose a finished targeted scan with a current selection receipt.")
    return receipt


def signature(record):
    return digest([record["digest"], record["settings"], record["selection"]])


def receipt_handle(row, by_key):
    """Ordinary sample replay requests CKAN package IDs, not catalogue names."""
    ref = row.dataset.ref
    if by_key and ref.platform == "ckan" and row.requested is not None:
        return ref.name if row.handle == ref.key else ""
    return row.handle


class CatalogueRun(Run):
    """Capture the existing listing without adding a request or changing ordinary samples."""
    receipt = None

    def select(self, targets=None, prior=None, *, questions=False):
        self.targets, self.prior, self.questions = targets, prior, questions
        return self

    def _wanted(self, listing):
        if self.prior:
            if (self.adapter.platform != self.prior["platform"]
                    or self.adapter.written_path != self.prior["base"]):
                raise Problem("The installation changed. Start a fresh targeted scan.")
            wanted = [(row["handle"],row["selected"],True) for row in self.prior["items"]]
        elif self.targets is not None:
            wanted = parse(self.targets)
        else:
            return super()._wanted(listing)
        if not listing.ok or self.adapter.written_path == MARK:
            raise Problem("Catalogue membership could not be verified. Check access and request limits.")
        if any(handle not in listing.value.handles for handle,_,_ in wanted):
            raise Problem("A selected handle is outside the current catalogue window. No substitute was used.")
        return wanted

    def _sample(self, listing):
        targeted = self.targets is not None or bool(self.prior)
        if targeted and not self.questions:
            self.options.seed = "targeted-v1"
        super()._sample(listing)
        handles = [h for h in listing.value.handles if safe(h)] if listing.ok else []
        titles = {}
        if listing.ok:
            titles = {key:label(value) for key,value in listing.value.titles if value and key in handles}
        items, seen, used = [], set(), set()
        for n, row in enumerate(self.sampled):
            dataset = row.dataset
            prior = self.prior["items"][n] if self.prior else None
            if dataset is None:
                if targeted:
                    if row.got.reason == "budget":
                        raise Problem("Request limit reached before verifying all selected datasets.")
                    raise Problem("Selected metadata unavailable. Check the sample and request log.")
                continue
            if targeted:
                identify(dataset, row.handle, prior["key"] if prior else None)
                if dataset.ref.key in seen:
                    raise Problem("Two selections resolved to one dataset.")
                seen.add(dataset.ref.key)
            selected = [r.ref.key for r in row.distributions]
            if targeted:
                if (row.missing_distributions or not all(map(safe, selected))
                        or used.intersection(selected) or dataset.skipped_distributions):
                    raise Problem("Selected resources are missing, duplicated or incomplete. Inspect dataset metadata.")
                used.update(selected)
            handle = receipt_handle(row, self.options.saved_sample is not None and not targeted)
            if not safe(handle) or not safe(dataset.ref.key):
                continue
            if handle in handles and (title := label(dataset.title)):
                titles[handle] = title
            item = dict(handle=handle, key=dataset.ref.key, selected=[k for k in selected if safe(k)],
                        resources=[r.ref.key for r in dataset.distributions if safe(r.ref.key)],
                        labels=[label(r.title) for r in dataset.distributions if safe(r.ref.key)],
                        skipped=dataset.skipped_distributions, **fingerprint(dataset))
            if self.questions and item["metadata"] != prior["metadata"]:
                raise Problem("Bounded metadata changed since selection. Review a new scan before generating questions.")
            if targeted:
                item["descriptionComplete"] = (dataset.description_complete
                                               and MARK not in dataset.description
                                               and "[masked" not in dataset.description
                                               and clean(dataset.description, 2000) == dataset.description)
            items.append(item)
        if listing.ok:
            self.receipt = dict(version=VERSION, platform=self.adapter.platform, base=self.adapter.written_path,
                                targeted=targeted, handles=handles, items=items, titles=titles,
                                limited=bool(listing.value.skipped or listing.value.truncated
                                             or len(handles) != len(listing.value.handles)))


def changes(before, after):
    """Counts only. Keyed resource metadata is independent of presentation order."""
    a, b = before.get("selection"), after.get("selection")
    if not a or not b or any(x["state"] != "finished" for x in (before, after)):
        return None
    if a["version"] != VERSION or b["version"] != VERSION:
        return None
    def cohort(x):
        return [(i["handle"],i["key"],i["selected"]) for i in x["items"]]
    if (not a["targeted"] or not b["targeted"] or cohort(a) != cohort(b)
            or a["platform"] != b["platform"] or a["base"] != b["base"]
            or before["settings"]["url"] != after["settings"]["url"]):
        return None
    pairs = list(zip(a["items"], b["items"], strict=True))
    return dict(datasets=len(pairs), changed=sum(l["metadata"] != r["metadata"] for l,r in pairs),
                modified=sum(l["modified"] != r["modified"] for l,r in pairs),
                fields={f:sum(l["fields"][f] != r["fields"][f] for l,r in pairs)
                        for f in ("title","description","licence","resources")})

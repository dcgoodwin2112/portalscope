"""Private requirement presets. No selection, run identity or authorization is saved."""
from contextlib import contextmanager
import json
import os
import re
import secrets
import stat
import unicodedata

from ..publication import term
from . import selection, suitability
from .imports import reject_constant, unique
from .selection import Problem

FILE = ".suitability-profiles.json"
VERSION = "suitability-profiles/1"
LIMIT = 64
MAX_BYTES = 512 * 1024
INVALID = "Cannot read the private profile library. Check its format and permissions before retrying."


def _name(value):
    if type(value) is not str or len(value) > 72 or not value.isprintable():
        raise Problem("Use a short printable profile name.")
    name = " ".join(unicodedata.normalize("NFKC", value).split())
    if term(name) != name or len(name) > 72:
        raise Problem("Start with a letter or number. Use up to 72 characters without links or private information.")
    return name


def _read(directory):
    try:
        fd = os.open(FILE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    except FileNotFoundError:
        return []
    try:
        with os.fdopen(fd, "rb") as f:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                    or info.st_mode & 0o077 or info.st_size > MAX_BYTES):
                raise ValueError
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError
        doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject_constant)
        if type(doc) is not dict or set(doc) != {"version","profiles"} or doc["version"] != VERSION:
            raise ValueError
        rows = doc["profiles"]
        if type(rows) is not list or len(rows) > LIMIT:
            raise ValueError
        names, ids = set(), set()
        for item in rows:
            if type(item) is not dict or set(item) != {"id","name","requirements","pin"}:
                raise ValueError
            key, name, values = item["id"], item["name"], item["requirements"]
            if (not re.fullmatch("[a-f0-9]{16}", key) or key in ids or _name(name) != name
                    or name.casefold() in names or suitability.requirements(values) != values
                    or item["pin"] != selection.digest([VERSION,key,name,values])):
                raise ValueError
            names.add(name.casefold())
            ids.add(key)
        return rows
    except (TypeError, ValueError, RecursionError, OverflowError):
        raise Problem(INVALID) from None


@contextmanager
def _library(w):
    """The workspace lease serializes clients. Hold its thread lock through replacement."""
    with w.lock:
        try:
            directory = os.open(w.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                info = os.fstat(directory)
                lease = os.stat(".lock", dir_fd=directory, follow_symlinks=False)
                if (info.st_uid != os.getuid() or info.st_mode & 0o077
                        or not os.path.samestat(lease, os.fstat(w.lease.fileno()))):
                    raise Problem(INVALID)
                yield directory, _read(directory)
            finally:
                os.close(directory)
        except OSError:
            raise Problem("Cannot access the private profile library. Check workspace permissions.") from None


def _write(directory, rows):
    body = json.dumps(dict(version=VERSION, profiles=rows), allow_nan=False).encode("utf-8")
    if len(body) > MAX_BYTES:
        raise Problem("Profile library is too large. No changes were made.")
    tmp = ".profiles-" + secrets.token_hex(16)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, FILE, src_dir_fd=directory, dst_dir_fd=directory)
    except BaseException:
        os.unlink(tmp, dir_fd=directory)
        raise


def _view(item):
    return {k:item[k] for k in ("id", "name", "requirements")}


def listing(w):
    with _library(w) as (_, rows):
        return dict(profiles=[_view(row) for row in rows])


def create(w, name, requirements):
    name = _name(name)
    values = suitability.requirements(requirements)
    if suitability.requirements(values) != values:
        raise Problem("Use stable public labels in the profile.")
    with _library(w) as (directory, rows):
        if any(row["name"].casefold() == name.casefold() for row in rows):
            raise Problem("That profile name is in use. Choose another name.")
        if len(rows) >= LIMIT:
            raise Problem("The library holds 64 profiles. Remove an unused one before saving.")
        key = secrets.token_hex(8)
        if any(row["id"] == key for row in rows):
            raise Problem("Could not allocate a profile ID. Try again.")
        item = dict(id=key, name=name, requirements=values, pin=selection.digest([VERSION,key,name,values]))
        _write(directory, rows + [item])
        return _view(item)


def _find(rows, key):
    for row in rows:
        if row["id"] == key:
            return row
    raise Problem("Profile unavailable. Refresh the library and choose a saved profile.")


def resolve(w, key):
    with _library(w) as (_, rows):
        return _find(rows, key)["requirements"]


def delete(w, id, confirm):
    if confirm != id:
        raise Problem("Confirm the exact profile ID to delete it.")
    with _library(w) as (directory, rows):
        rows.remove(_find(rows, id))
        _write(directory, rows)
        return dict(id=id)

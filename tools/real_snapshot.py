"""Prepare an approved CMS hospital aggregate snapshot without any network access."""
import argparse
import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
import os
import stat

from opendata_agent_check.aggregates import require
from opendata_agent_check.redact import Redactor

DKAN = "http://127.0.0.1:18580"
CKAN = "http://127.0.0.1:18581"
SOURCE = "https://data.cms.gov/provider-data/data.json"
TERMS = "https://data.cms.gov/provider-data/topics/hospitals/about-data"
PROFILE = "portalscope/cms-aggregate/1"
REVIEWED = frozenset(("3n5g-6b7f", "rs6n-9qwg", "di9i-zzrc", "if5v-4x48", "qqw3-t4ie", "bs2r-24vh"))
FIELDS = frozenset(("State", "Measure ID", "Measure Name", "Score", "Footnote", "Footnote - Score",
                    "National Median", "Footnote - National Median", "Start Date", "End Date",
                    "National Rate", "Number of Hospitals Worse", "Number of Hospitals Same",
                    "Number of Hospitals Better", "Number of Hospitals Too Few"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()


def fingerprint(rows):
    """Ignore storage order, retain exact cell text and duplicate multiplicities."""
    return digest(encode(sorted(rows)))


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def checked_text(s, bound=180):
    require(type(s) is str and len(s) <= bound and s.isprintable() and s.strip())
    require(not s.lstrip().startswith(("=", "+", "-", "@")))
    require(not re.search(r"[<>@]|://|//|(?i:mailto:|javascript:|data:application)", s))
    require(Redactor().text(s, bound) == s)
    return s


def table(body):
    require(type(body) is bytes and 0 < len(body) <= 1_500_000)
    reader = csv.reader(io.StringIO(body.decode("utf-8-sig"), newline=""), strict=True)
    fields = next(reader, [])
    require(0 < len(fields) == len(set(fields)) and set(fields) <= FIELDS)
    require({"Measure ID", "Measure Name", "Start Date", "End Date"} <= set(fields))
    rows = []
    for row in reader:
        require(len(row) == len(fields) and len(rows) < 2000)
        for value in row:
            if value:
                checked_text(value, 256)
        rows.append(row)
    require(rows)
    return fields, rows


def read_file(root, name, cap):
    require(type(name) is str and re.fullmatch(r"[a-z0-9][a-z0-9_.-]*",name))
    folder = os.open(root,os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(name,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,dir_fd=folder)
        with os.fdopen(fd,"rb") as f:
            info = os.fstat(f.fileno())
            require(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= cap)
            data = f.read(cap+1)
            require(len(data)==info.st_size)
    finally:
        os.close(folder)
    return data


def read(root, approved):
    """An operator-approved manifest digest is supplied independently of the files."""
    require(root.is_dir() and not root.is_symlink())
    raw = read_file(root,"source.json",256_000)
    require(digest(raw) == approved)
    doc = json.loads(raw,object_pairs_hook=unique)
    require(set(doc) == {"profile","catalogue","terms","captured","catalogue_hash","entries"})
    require(doc["profile"] == PROFILE and doc["catalogue"] == SOURCE and doc["terms"] == TERMS)
    require(type(doc["captured"]) is int and re.fullmatch("[a-f0-9]{64}",doc["catalogue_hash"]))
    require(type(doc["entries"]) is list and 15 <= len(doc["entries"]) <= 25)
    seen, files = set(), {}
    for item in doc["entries"]:
        require(set(item)=={"id","title","description","keywords","modified","issued","publisher","file"})
        key = item["id"]
        require(re.fullmatch("[a-z0-9]{4}-[a-z0-9]{4}", key) and key not in seen)
        seen.add(key)
        checked_text(item["title"])
        checked_text(item["description"], 2400)
        checked_text(item["publisher"])
        for field in ("modified","issued"):
            require(date.fromisoformat(item[field]).isoformat()==item[field])
        require(type(item["keywords"]) is list and 0 < len(item["keywords"]) <= 40)
        for word in item["keywords"]:
            checked_text(word,100)
        file = item["file"]
        if file is None:
            continue
        require(key in REVIEWED and set(file)=={"url","sha256","captured"})
        require(type(file["captured"]) is int and file["captured"]>=doc["captured"])
        require(re.fullmatch(r"https://data\.cms\.gov/provider-data/sites/default/files/resources/[a-z0-9_]+/[a-zA-Z0-9_-]+\.csv", file["url"]))
        body = read_file(root,key+".csv",1_500_000)
        require(digest(body)==file["sha256"])
        fields, rows = table(body)
        files[key] = (body,fields,rows)
    require(set(files)==REVIEWED)
    return doc,files


def catalogue(doc, files, base):
    require(base in (DKAN, CKAN))
    prefix = base + ("/sites/default/files/" if base == DKAN else "/") + "snapshot/"
    result = []
    for item in doc["entries"]:
        key = item["id"]
        dataset = {"@type":"dcat:Dataset","identifier":"cms-"+key,
                   "accessLevel":"public","keyword":item["keywords"],"theme":["Hospitals"],
                   "publisher":{"@type":"org:Organization","name":item["publisher"]},
                   **{k:item[k] for k in ("title","description","modified","issued")}}
        if key in files:
            dataset["distribution"] = [{"@type":"dcat:Distribution","title":item["title"],
                 "format":"CSV","mediaType":"text/csv","downloadURL":prefix+key+".csv"}]
        result.append(dataset)
    return {"@type":"dcat:Catalog","dataset":result}


def build(root, approved, out):
    doc,files = read(root,approved)
    bundle = {name:catalogue(doc,files,url) for name,url in (("ckan",CKAN),("dkan",DKAN))}
    manifest = dict(profile=PROFILE,approved=approved,entries=len(doc["entries"]),
                    tables={key:dict(rows=len(rows),columns=fields,content=fingerprint(rows),
                                     sha256=digest(body)) for key,(body,fields,rows) in files.items()})
    out.mkdir(mode=0o700)
    (out/"snapshot").mkdir()
    for name,cat in bundle.items():
        (out/(name+".json")).write_bytes(encode(cat))
    for key,(body,_,_) in files.items():
        (out/"snapshot"/(key+".csv")).write_bytes(body)
    (out/"manifest.json").write_bytes(encode(manifest))
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("approved_sha256")
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.source,args.approved_sha256,args.output),indent=2))

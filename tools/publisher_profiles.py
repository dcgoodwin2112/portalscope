"""Temporarily test dataset title and description edits on the two disposable local portals."""
import argparse
from base64 import b64encode
from contextlib import contextmanager
import fcntl
import json
import signal
from pathlib import Path

from opendata_agent_check.aggregates import require
from opendata_agent_check.discovery.grant_portals import CA
from opendata_agent_check.workspace import inspections, payment_reader as reader
from tools import seed_procurement as seed
from tools.continuation_ledgers import SLUGS, PINS, COLLECTION

SITES = ("dkan","ckan")
BASE = "published"
PROFILES = reader.PROFILES | inspections.PROFILES

# Only fixture constants enter either interpreter, never public metadata or user strings.
DKAN = r'''$s=\Drupal::service("dkan.metastore.service");
$items=json_decode(base64_decode("ITEMS"),TRUE,64,JSON_THROW_ON_ERROR);
$transaction=\Drupal::database()->startTransaction();
try {
foreach ([FALSE,TRUE] as $apply) {
  foreach ($items as [$slug,$id,$rid,$old,$new,$url,$owner,$titleOnly]) {
    $d=json_decode($s->get("dataset",$id),TRUE);
    $current=["title"=>$d["title"],"description"=>$d["description"]];
    if ($d!==json_decode($s->get("dataset",$id,FALSE),TRUE) || $d["identifier"]!==$id ||
        $d["publisher"]["name"]!==$owner || $d["accessLevel"]!=="public" ||
        count($d["distribution"])!==1 || $d["%Ref:distribution"][0]["identifier"]!==$rid ||
        $d["distribution"][0]["downloadURL"]!==$url ||
        ($current!==$old && !(RESTORE && $current===$new))) throw new Exception("unexpected metadata");
    if (!$apply || CHECK_ONLY || $current===$new) continue;
    $s->patch("dataset",$id,json_encode($titleOnly ? ["title"=>$new["title"]] : $new));
    $s->publish("dataset",$id);
  }
}
unset($transaction);
} catch (\Throwable $e) { $transaction->rollBack(); throw $e; }
print "PROFILE-CHECKED";'''

CKAN = '''def action(op, **params):
    return toolkit.get_action(op)({"ignore_auth":True},params)
for apply in (False,True):
    for slug,key,rid,old,new,url,owner,title_only in items:
        d=action("package_show",id=key)
        r,=d["resources"]
        current=dict(title=d["title"],description=d["notes"])
        if not (d["name"]==slug and d["id"]==key and d["state"]=="active" and d["private"] is False
                and d["owner_org"]=="bd628e60-2059-451b-9430-8605bc730d0b"
                and r["id"]==rid and r["package_id"]==key and r["state"]=="active" and r["datastore_active"] is True
                and r["url"]==url
                and (current==old or restore and current==new)):
            raise ValueError("unexpected metadata")
        if apply and not check and current!=new:
            action("package_patch",id=key,title=new["title"],**({} if title_only else {"notes":new["description"]}))
print("PROFILE-CHECKED")'''


def fixtures(site,profile,restore):
    if profile in inspections.PROFILES:
        for year in inspections.KEYS:
            old,new = inspections.fields(year,"inspections"),inspections.fields(year,profile)
            ds,rid,url = inspections.identity(site,year)
            yield (inspections.handle(year),ds,rid,new if restore else old,old if restore else new,
                   url,"Placeholder Safety Administration",True)
    else:
        for name,slug in SLUGS.items():
            old,new = reader.profile_fields(name,BASE),reader.profile_fields(name,profile)
            ds,rid = PINS[site][name]
            url = ("https://oac-dkan.ddev.site/sites/default/files/"+COLLECTION+"/"+slug+".csv"
                   if site=="dkan" else "https://localhost:8443/datastore/dump/"+rid)
            yield (slug,ds,rid,new if restore else old,old if restore else new,url,"PortalScope",False)


def administer(site, profile, *, restore=False, check=False):
    require(site in SITES and profile in PROFILES)
    seed.local_admin()
    seed.check_project(site)
    items = list(fixtures(site,profile,restore))
    if site=="dkan":
        require(not seed.SITE.is_symlink() and "name: oac-dkan" in (seed.SITE/".ddev/config.yaml").read_text().splitlines())
        payload = b64encode(json.dumps(items).encode()).decode()
        code = DKAN.replace("ITEMS",payload)
        code = code.replace("RESTORE",str(restore)).replace("CHECK_ONLY",str(check))
        out = seed.run(["ddev","drush","php:eval",code],cwd=seed.SITE)
    else:
        code = f"items={items!r}\nrestore={restore}\ncheck={check}\n"+CKAN
        out = seed.run(["docker","exec","-i","oac-ckan-ckan-1","ckan","shell"],
                       text="exec("+repr(code)+")\nexit()\n")
    require(any(line.endswith("PROFILE-CHECKED") for line in out.splitlines()))


def baseline(profile):
    return "inspections" if profile in inspections.PROFILES else BASE


def verify(profile):
    for site in SITES:
        reader.admit(site,None,CA,True,profile)


def reset(profile, sites=SITES):
    failed = []
    for site in sites:
        try:
            administer(site,profile,restore=True)
        except Exception:
            failed.append(site)
    for site in SITES:
        try:
            reader.admit(site,None,CA,True,baseline(profile))
        except Exception:
            failed.append(site)
    if failed:
        raise RuntimeError("Check local fixture restoration on "+", ".join(sorted(set(failed))))


@contextmanager
def exclusive():
    with Path(__file__).open() as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


@contextmanager
def temporary(profile, *, check=False):
    require(profile in PROFILES)
    with exclusive():
        verify(baseline(profile))
        for site in SITES:
            administer(site,profile,check=True)
        touched = []
        try:
            if not check and profile!=baseline(profile):
                for site in SITES:
                    touched.append(site)
                    administer(site,profile)
                verify(profile)
            yield
        finally:
            reset(profile,touched)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("profile",choices=PROFILES)
    parser.add_argument("--action",choices=("check","exercise","restore","hold"),default="check")
    args = parser.parse_args()
    def stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    if args.action=="restore":
        with exclusive():
            reset(args.profile)
    else:
        with temporary(args.profile,check=args.action=="check"):
            print("Local profiles verified",flush=True)
            if args.action=="hold":
                input("Finish the read-only study, then press Return to restore both portals. ")
    print("Both original publications verified")

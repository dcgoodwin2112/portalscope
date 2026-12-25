"""Prepare an offline Docker lab from local DKAN code and the CKAN example environment."""
from pathlib import Path
import secrets
import shutil
import sys

from opendata_agent_check.aggregates import require


def prepare(out, drupal, template):
    require(template.name==".env.example" and drupal.name=="oac-dkan")
    out.mkdir(mode=0o700)
    for name in ("docroot","vendor","composer.json","composer.lock"):
        require(not (drupal/name).is_symlink())
    def secret():
        return secrets.token_hex(28)
    def env(name, values):
        with (out / name).open("x") as f:
            for k, v in values.items():
                print(k+"="+v, file=f)
        (out / name).chmod(0o600)
    source = dict(line.split("=",1) for line in template.read_text().splitlines()
                  if line and not line.startswith("#") and "=" in line)
    dbpw, ropw, jwt = secret(), secret(), secret()
    db = dict(CKAN_DB="ckandb",DATASTORE_DB="datastore",POSTGRES_USER="postgres",POSTGRES_PASSWORD=secret(),POSTGRES_DB="postgres",
              CKAN_DB_USER="ckandbuser",CKAN_DB_PASSWORD=dbpw,
              DATASTORE_READONLY_USER="datastore_ro",DATASTORE_READONLY_PASSWORD=ropw)
    env("pg.env",db)
    config = {k:source[k] for k in ("CKAN_VERSION","TZ","CKAN_MAX_UPLOAD_SIZE_MB")}
    config.update(db,POSTGRES_HOST="db",CKAN_SITE_ID="portalscope-real",
        CKAN_SITE_URL="http://127.0.0.1:18581",CKAN_SYSADMIN_NAME="lab_admin",
        CKAN_SYSADMIN_EMAIL="admin@example.invalid",CKAN_SYSADMIN_PASSWORD=secret(),
        CKAN_STORAGE_PATH="/var/lib/ckan",CKAN_SOLR_URL="http://solr:8983/solr/ckan",
        CKAN_REDIS_URL="redis://redis:6379/1",CKAN__PLUGINS="text_view datastore envvars",
        CKAN_SQLALCHEMY_URL=f"postgresql://ckandbuser:{dbpw}@db/ckandb",
        CKAN_DATASTORE_WRITE_URL=f"postgresql://ckandbuser:{dbpw}@db/datastore",
        CKAN_DATASTORE_READ_URL=f"postgresql://datastore_ro:{ropw}@db/datastore",
        CKAN___BEAKER__SESSION__SECRET=secret(),CKAN___API_TOKEN__JWT__ENCODE__SECRET="string:"+jwt,
        CKAN___API_TOKEN__JWT__DECODE__SECRET="string:"+jwt)
    env("ck.env",config)
    env("mysql.env",dict(MYSQL_DATABASE="portal", MYSQL_USER="portal",MYSQL_PASSWORD=secret(),
                         MYSQL_ROOT_PASSWORD=secret()))
    for name in ("composer.json","composer.lock","vendor","docroot"):
        src, dst = drupal/name, out/"site"/name
        if src.is_file():
            dst.parent.mkdir(exist_ok=True)
            shutil.copyfile(src,dst)
        else:
            def ignore(path, names):
                if Path(path)==drupal/"docroot"/"sites":
                    return set(names) - {"default"}
                if Path(path)==drupal/"docroot"/"sites"/"default":
                    return set(names) - {"default.settings.php","default.services.yml"}
                if Path(path)==drupal/"docroot"/"modules":
                    return {"custom"}
                return {".git",".env"}
            shutil.copytree(src,dst,symlinks=True,ignore=ignore)
    shutil.copyfile(Path(__file__).with_name("ck_front.conf"),out/"ckfront.conf")
    shutil.copyfile(Path(__file__).with_name("lab_gateway.conf"),out/"gateway.conf")
    shutil.copyfile(Path(__file__).with_name("real_lab.yml"),out/"compose.yaml")


if __name__ == "__main__":
    prepare(*(Path(x).resolve() for x in sys.argv[1:]))

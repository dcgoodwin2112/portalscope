"""Rebuild the installed public fixture pins from local synthetic definitions. No requests."""
import json
from pathlib import Path
from tools import continuation_ledgers as fresh, run_grouped_payments as g


def fixtures(include_fresh=False):
    tables = {}
    definitions = g.api.tables() | g.data.tables()
    if include_fresh:
        definitions.update(fresh.tables())
    for name,t in definitions.items():
        pins = {}
        for site in g.native.ORIGINS:
            key,rid = (fresh.PINS[site][name] if name in fresh.SLUGS else g.sources.PINS[site][name] if name in g.data.SLUGS
                       else g.api.identity(site,name)[1:])
            published = g.base.digest(g.pay.pub.pair(site,name)[1]) if name in g.pay.pub.NAMES else None
            pins[site] = dict(dataset=key, resource=rid, publication=published)
        tables[name] = dict(slug=t.slug, title=t.title, description=t.description,
                            columns=list(t.notes), digest=g.api.calc.source_hash(t.records), pins=pins)
    return tables


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1]/"src/opendata_agent_check/workspace/payment_fixtures.json"
    path.write_text(json.dumps(fixtures(True),indent=2)+"\n", encoding="utf-8")

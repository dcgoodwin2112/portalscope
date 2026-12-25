# 0.11e–f · Real data, local portals

21 December 2026 · Critical · base 3325d35. Codex coordinates
acquisition, implementation and local acceptance. Fable 5.2
independently ranks candidates, reviews threats and audits the work.
No publisher pilot or model trials. Checkpoint before 0.11g.

## Scope before import

Use a small, fixed set of non-identifying public aggregate tables
with documented reuse, existing metadata and plausible alternatives.
Prefer 15–25 entries and 5–8 complete tables of at most 2,000 rows.
Never truncate a table to make it fit. First choice from Fable is
hospital quality at state and national level. Other candidates are
BEA regional accounts and Census population estimates. Favor narrow
static downloads over crawling or unbounded archives. No hospital,
person or individual service records. No upload of data to reviewers.

Use the shared Fetcher, robots policy, TLS, a gap of at least 15
seconds, no automatic retries, no broad scans, and hard limits on
requests and bytes. Prefer a previously downloaded bulk release.
Keep only reviewed data, attribution, terms, hashes and timestamps
in private storage. Treat files as untrusted input. Restrict types,
fields, paths, text, link targets, table sizes and formula-like cells.
Do not execute instructions, arbitrary markup or supplied scripts.

0.11e turns an approved offline snapshot into a checked manifest,
local resource files and catalogue inputs. Document mapping and
omissions. Reject mismatches before writing to either site.
0.11f uses separate local runtime data, identities, ports, networks
and storage. Keep loaders away from production and existing labs.
No public URLs in activated distributions, no third-party pushers.
Compare full inventories, file digests and datastore rows with the
snapshot after import. Distinguish catalogue-only alternatives
from readable targets. Preserve the existing synthetic benchmark.
Do not claim equivalence to the publisher's ranking or configuration.

## Results · 21 December 2026

Used the [CMS Provider Data Catalog](https://data.cms.gov/provider-data/)
and [hospital data notes](https://data.cms.gov/provider-data/topics/hospitals/about-data).
Centers for Medicare & Medicaid Services is the source. No endorsement
implied. We chose the state and national tables over a whole archive
to avoid unnecessary files and retain matched metadata. The selected
21 entries are a subset. Fifteen are related metadata-only alternatives
in the lab, regardless of what is available from CMS.

| Subject | National ID | Rows | State ID | Rows |
|---|---|---:|---|---:|
| Medicare spending per beneficiary | 3n5g-6b7f | 1 | rs6n-9qwg | 56 |
| Outpatient imaging efficiency | di9i-zzrc | 2 | if5v-4x48 | 112 |
| Complications and deaths | qqw3-t4ie | 20 | bs2r-24vh | 1,120 |

Acquisition used a 15-second minimum interval. The first robots
request stopped on a redirect. Allowed one same-site redirect for
the policy check. The first catalogue projection omitted identifiers,
so we corrected extraction and read the static catalogue a second time.
Each CSV was downloaded once. The final acquisition log records policy
302/200, one catalogue response and six CSV responses 15–16 seconds
apart. No portal search, per-dataset API calls or remote evaluation.
Further runs reuse local files. The acquisition helper and data are
private. Only offline preparation and local operation are in Git.

The [operator guide](../docs/real-data-lab.md) records transformations,
limitations and local commands. The bundle rebuilt identically from
the local archive. DKAN harvested 21 entries with zero errors.
Both native catalogues matched all IDs, titles and descriptions.
Every downloaded file matched the source bytes and each datastore
reproduced the 1,311 rows across all six files. Both passed again
after switching. No accuracy scores or production claims follow.

## Review and operational findings

Claude Fable 5.2 reviewed the candidate set, scope and threats, then
the integrated lab changes against 3325d35 and fixes in fresh sessions.
Kept its CMS recommendation. Chose six static files over bulk export.
Review led to tighter checks on regular files and symlinks, the
approved digest, the internal network and private loader input.
The fresh audit left no blocking issue. The application mounts are
restricted at runtime and Compose is invoked with a limited environment.
The front network and locally tagged images remain trust assumptions.
Fable's fresh operator read-through identified missing success output
and recovery details. The guide now shows result fields, stop behavior,
both hosts, separate actions and project-specific recovery. Codex ran
the actual switch and readback on the provisioned workstation.

The initial empty PostgreSQL setup required explicit database names.
The replacement uses the separate pg_real volume. Concurrent startup
exceeded the Docker VM budget and the new Solr was killed. The existing
synthetic CKAN Solr also restarted during that interval. Bounded memory
and sequential operation replaced concurrent startup. Original Solr
returned healthy. Both original 53-entry inventories and previously
pinned records matched the saved pre-lab evidence after shutdown.

Six focused tests passed and all 13 targeted reversals were caught.
The full isolated suite passed 2,370 tests. The private offline brief
passed desktop, narrow and two-page print checks. Work remains on the
phase branch. Full mutation and installed-wheel release checks remain
before merge. No installed workspace interface changed.

## Next · 0.11g

Freeze the source, acceptable evidence and answer for each question
before inference. Distinguish a correct topic with missing local data
from a wrong selection. Include near-matched state and national titles,
unit and period distinctions, unavailable values, and a true missing
source. Track first responses and recovery separately. Reserve unseen
questions for confirmation. Run only on these local copies.

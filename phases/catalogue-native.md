# Local native search

21 December 2026 · Critical · Separate read-only step after initial
ranking preflight. Codex owns checkout code, tests, execution and
reporting. Fable 5.2 reviews design, boundaries, implementation and
aggregate interpretation.

Can existing native search surface published payment tables for
the same business concept? Use the full eight synthetic offices
in payment_reader.KEYS. One pinned payment dataset per office per
site. Do not edit or reindex. These are physical payment ledgers.
The half-year and distinct-contract projections have no independent
portal IDs. Do not grade them as missing in a native catalogue.

Compare four fixed query forms for each office. Use the office
alone, office plus “payments”, office plus “payment transactions”
and office plus “transfers”. All requests are plain text on
DKAN fulltext and CKAN package_search q, in the server's default
relevance order. Read at most eight results, no alternate queries
on failures. Verify pinned IDs, public metadata and record content
on both sides of the run. Repeat once in reverse order. Two sites
× eight targets × four forms × two passes = 128 GET searches.
Record ordinal only, plus result count and a digest of the ordered
IDs for stability, never raw results or unvalidated portal text.
Use the existing pinned CA, fixed loopback adapters, fetch limits,
no redirects and fixed timeouts. No credentials, model calls or
changes to portals. Preserve one private exclusive file.

Primary outcome per site is the number of targets in the first
eight. Also report first and top four. A missing ID is a miss only
for a valid bounded response. Count empty responses. Exclude a
study on transport failure, unsupported response shape, truncated
payload, duplicates, snapshot drift or invalid records. Compare
each expansion against office alone at the same target. Flag a
consistent descriptive change for at least two net gains and no
losses on both passes or the symmetric decline. Otherwise inconclusive.
Report repeat differences rather than taking the better result.
The lexical vocabulary was chosen in advance from site-independent
business terms. Search outcomes describe these local installations,
not defaults or implementation quality in general.

### After independent review and response-shape checks

Run each portal separately and exclude that site on any fault.
A change to the before/after verified target inventory, data, CA,
code or unfiltered catalogue count is drift. A changed search
ranking is a measured instability. Use server totals and the first
eight in returned wire order. A DKAN results object does not
guarantee ordering across clients. Treat first and top four as
secondary. The decision rule is for first-eight retrieval only.
Report ceiling and title overlap. The reverse pass measures stability
within one session. All eight office names are fixed ASCII names.
No user syntax, operators, arbitrary host or model route is accepted.
Explicitly check the CKAN success envelope, bounded IDs, count types,
duplicates and result sizes. The existing grant connector forces
loopback resolution. Task reads cap responses at 256 KiB.

Schema-only probes with an unrelated term and a no-match sentinel
confirmed DKAN's keyed results with string totals, CKAN's list and
integer counts, and both platforms' empty arrays. No target search
was performed. Snapshot previews include one unfiltered count and
read-only verification of all eight target resources on that site.
Use the frozen digest and a separate private output per site. Never
retry a partial study. Report complete studies only.

### Integrated review

Fable 5.2 required complete unfiltered index membership, baseline
headroom, a term-overlap check and a single marker directory.
Both preflights returned 53 unique indexed IDs including every
target. Office alone and office plus payments fully overlap all eight
titles. Neither alternative expansion fully overlaps any title.
Only the digest of the unfiltered set is retained, and drift excludes
the site. Rows use wire order with a digest for repeat comparison.
Queries run in blocks of sixteen with 120 seconds per block, fresh
loopback adapters and pinned CA. No client-side search cache.
The shared core digest includes the reader, ID checks and transport.

The fresh review found no blocker. The operator procedure uses
a clean revision and matching previews on each site. Office is
the reference. A rejected attempt may leave an empty output file.
The 26 targeted reverse tests passed after adding a cross-page
duplicate with every target present. The test vocabulary was
frozen in 95e0dd1.

- DKAN · `80bb422d555856830466e90cdd9f598e4440219a81df65eb808a8d24e6dccbc6`
- CKAN · `7e4faee658914aa5b1b27880763493545bfdb5aa48bd97748c6763615e72fd39`

## Results · 21 December 2026

Both previews matched on closure, log replay and separate count checks.
All 128 queries completed. Position, ordered result IDs and totals
were unchanged on the reverse pass. Fable's independent interpretation
agreed on all three declines and the office-only ceiling. These are
within-session observations. No query was retried or repaired.

| Portal | Office plus | First /8 | Top four /8 | Top eight /8 | Empty /8 | Server totals per query |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| DKAN | No other words | 6 | 8 | 8 | 0 | 2–4 |
| DKAN | payments | 8 | 8 | 8 | 0 | 1 |
| DKAN | payment transactions | 0 | 0 | 0 | 8 | 0 |
| DKAN | transfers | 0 | 0 | 0 | 8 | 0 |
| CKAN | No other words | 8 | 8 | 8 | 0 | 2–4 |
| CKAN | payments | 8 | 8 | 8 | 0 | 1–3 |
| CKAN | payment transactions | 8 | 8 | 8 | 0 | 13–14 |
| CKAN | transfers | 0 | 0 | 0 | 8 | 0 |

Office alone found every target in the window. The addition of
“payments” raised DKAN's secondary first-position count by two.
It could not improve top-eight retrieval. Every missing target
corresponded to an empty response. This rules out displacement
beyond rank eight for these misses. It does not identify the search
configuration that caused the difference. The common “payments”
term is present in all titles and “transfers” in none. See the
[separate vocabulary study](catalogue-vocabulary.md). No live
metadata or agent behavior was changed.

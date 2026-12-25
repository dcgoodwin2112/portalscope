# 0.14d · Row and field visibility for MCP

23 December 2026 · Base 2d5f538 · Critical for disclosure and replay.
Codex owns the task adapter, observation, workspace, CLI, reports, offline
viewer and tests. Fable 5.2 reviews scoped source and fixture cases.
Private portal records stay local.

## Plan and acceptance

Keep the exact messages, grading, permissions and tool budgets. Only a
successful profile reading of query_rows or sample_rows can supply row
counts. Match the tracked resource, protocol request, trial and tool.
Distinguish a server total, rows returned, whole rows retained by the
formatter, tracked non-null values in that preview and confirmation of
a later reply. A sample does not establish full table coverage.

Fable's plan review identified fields-only readings, error responses,
generic fallbacks and masking as cases where zero would be misleading.
Use typed results and bounded count-only observations. Keep missing
and unverified history unknown. Test empty pages, malformed records,
narrowed fields, clipping, absent acknowledgements, old evidence and
CLI, dashboard and report parity. Verify scripted, read-only trials
on the registered local DKAN HTTP and CKAN stdio sites. No benchmark
inference, third-party sites, new installs, hybrid operation or changes
to either portal.

## Implemented workflow

The approved profile reader marks successful row results in memory.
The counter checks the tracked resource, one answered protocol exchange,
the formatter output, masking and count bounds. It measures the actual
prepared message even when a private excerpt is shorter. A tracked
field partitions retained rows into non-null, null and missing. No
row contents or field names are added to the counters. The profile
total is a server claim. Its partial warning is independent of client
clipping. No total is inferred from a sample.

Open a finished trial, select the MCP cell and read Journey. Use
`workspace show RUN --compact` and inspect `data.run.mcpVisibility.pages`
for the same calls. The workspace tracks each question without
requiring text capture. Changes against Direct carry the comparable
preview only with delivery evidence. Reports count calls. They omit
per-page values. Existing runs without measurements stay unknown.

The file workflow uses `tasks --trace --track-data FILE` and
`observe --tasks DIR --include-trace`. Keep this output private.
The request log must be present. The file tracker targets a named
resource and optional field independently of the question. Old readers
may reject the added trace member. Old recordings need no migration.

## Local acceptance

Two passes used scripted first-page probes on the local development
portals with a one-second interval. The second pass repeated the first
after strengthening the request links. Both had three questions per
portal across Direct, Guided and MCP. The final local set contains 18
trials. The CLI and dashboard reopened the saved trials without MCP
permissions. No inference, remote publisher requests or portal edits.

| Final run | MCP pages with a later reply | Complete rows per call | Non-null values on Q2 and Q3 | Reported totals Q1 / Q2 / Q3 |
|---|---|---|---|---|
| DKAN HTTP | 3 of 3 | 10 of 10 | 10 and 10 | 202 / 68 / 68 |
| CKAN stdio | 3 of 3 | 10 of 10 | 10 and 10 | 202 / 202 / 202 |

Each portal supplied its own generated questions. Within each site the
three methods shared the row-count, distinct-values and keyed-value
questions. All three methods answered the count and declined the other
two. The probes test the workflow. These runs cannot establish relative
model accuracy or a difference between platforms.

The private installed demo uses only the final runs and their question
sets. Chrome with reduced motion and keyboard selection at 1,360 and
390 pixels showed the field counts without horizontal page overflow.
Both reports saved from the dashboard reopened through the installed
CLI in Markdown and HTML. Full and compact output agreed. The installed
wheel passed the independent DKAN and CKAN fixture exercises. All 13
changed package files matched the installed wheel byte for byte.

For a separate invented station fixture, the installed file CLI and
offline viewer showed four of seven wide rows fitting, all seven rows
with the reading missing after selecting only city, all seven readings
after selecting that field and a two-row sample. Both viewport sizes
passed all four preview and delivery checks.

## Independent review and dispositions

Claude Fable 5.2 received a scoped diff on base 2d5f538 for security
review, then separate fresh sessions reviewed the fixes and the
installed guide and operator examples. The coordinator executed the
checks locally. Private site data and session details stayed local.

- Initial review raised three main concerns. Reproduced inconsistent
  trace counts and replacement of an earlier cleaner after two
  registrations. Bind counts to excerpt length, argument paging,
  complete row shape and formatter note. Compose the cleaners.
  Only one cleaner is currently registered by the runner. Dropped the
  suggested size-budget failure after checking that Trace._add omits
  whole entries. Saved excerpts are shortened independently.
- Also bind workspace calls by trial, method and request sequence.
  Model requests can create gaps in the sequence. The regression
  uses request 8 in a single-item request list. A missing or duplicated
  link cannot yield a confirmed page.
- Fresh audit raised seven cases. Reproduced duplicate total sentences
  and the effect of an absent journey on other trials. Reject foreign
  note text and skip absent paths. Two limitations remain inherent to
  the chosen disclosure boundary. An excerpt can be too short for a
  recount, and an absent field can be a legitimate selection. Show
  when the excerpt is shortened and identify the external field
  selection. Check possible distributions on complete excerpts.
  Do not persist extra cells, raw identifiers or tracking names to
  authenticate private files. Treat counts as recorded observations.
- Dismissed three other audit hypotheses. Swapping same-trial
  requests fails the existing order check, now exercised with a
  sample and a query. Journey creates the tracker before each trial
  and catches parser errors. The real workspace retains the request
  truncation flag, verified on both transports and in the CLI test.
- The operator review identified the right compact command and
  interpreted a short page and an unconfirmed reply correctly. Compact
  mode is optional, also described in the help footer. Keep per-call
  details local to completed runs. Filtering calls by question is a
  possible future convenience. The viewer and operator guide explain
  the shortened-excerpt limit.

## Final verification

The isolated suite passed 2,631 tests. An initial excerpt-length
reversal survived because a separate row check also rejected the
example. Added a case that changes only the length, then reran the
whole affected selection from 2d5f538. All 98 named test groups passed
unmodified. All 476 selected reversals were caught, including 29 new
ones and the existing whole-suite redirect check. The release-wide
mutation sweep remains a pre-merge check. Work stays on the local
phase branch without a merge or release.

## Real-model follow-up

The [matched grant comparison](../docs/mcp-grant-access.md) used this
build on both local portals. Across 54 comparable attempts, Direct
answered two correctly, Guided 17 and MCP 18. The next test should
vary the positions of the minimum and maximum to check whether the
first page explains the difference in performance.

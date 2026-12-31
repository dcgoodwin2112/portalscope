# Title transfer and documentation placement

20 December 2026 · Driver Codex · Full review

## Findings

More descriptive inspection titles improved discovery on both portals. For
payment data, moving calculation guidance out of the catalogue made the
biggest difference for Gemma.

Keep catalogue summaries concise. When calculation guidance is needed, put
it beside the operation and test that placement against leaving it out. Use
the title to identify what a row represents and which outcomes the file
contains. Measure first-pass answers separately from discovery.

Each start is one fresh conversation. Evidence means the model received
target rows or the half-year calculation before any follow-up. Offered
and selected refer to the requested calculation. Counts and JSON are
independent first-pass checks. A supported answer needs both and evidence.
“With help” counts additional successes after a follow-up. “Final” includes
both. Every assigned start remains in the denominator.

### Facility inspections

| Condition | Starts | Offered | Selected | Evidence | Counts | JSON | Supported | With help | Final |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original title | 96 | 89 | 77 | 77 | 77 | 74 | 74 | 22 | 96 |
| Descriptive title | 96 | 91 | 87 | 87 | 84 | 77 | 76 | 20 | 96 |

Discovery rose from 80.2% to 90.6%, with five additional successes in each
block. The largest change was GPT-OSS on CKAN, from 15 to 20 of 24. Correct
first-pass counts rose by seven, but supported answers rose by just two.
More trials needed a format correction. Both title conditions reached 96 of
96 after help.

| Condition | Gemma DKAN | Gemma CKAN | GPT-OSS DKAN | GPT-OSS CKAN | Gained | Lost | Block 1 | Block 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original title | 20 | 21 | 21 | 15 | — | — | 37 | 40 |
| Descriptive title | 22 | 22 | 23 | 20 | 16 | 6 | 42 | 45 |

Each model and portal cell counts independent discoveries and covers 24
starts. Each block covers 48 starts
per condition. Gains and losses pair the same model, portal, year, round
and block with the original title.

Discovery improved in all four model and portal combinations, with
16 gains and six losses. Across 32 starts per file it moved from 28 to
29 for 2023, 23 to 29 for 2024 and 26 to 29 for 2025. The original
titles already contained the subject and year. This tests the additional
visit, date and result wording as a bundle.

Gemma improved from 41 to 44 discoveries but fell from 38 to 36
supported first-pass answers on 48 starts. GPT-OSS improved from 36 to
43 discoveries and from 36 to 40 supported first-pass answers. Across
models, successes requiring only format recovery rose from three to
11. First-pass supported answers improved by three in the first block
and fell by one in the second.

### Payment documentation

| Condition | Starts | Offered | Selected | Evidence | Counts | JSON | Supported | With help | Final |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hidden | 128 | 109 | 104 | 104 | 103 | 99 | 99 | 28 | 127 |
| Catalogue only | 128 | 87 | 72 | 72 | 72 | 74 | 72 | 43 | 115 |
| Dataset only | 128 | 109 | 95 | 95 | 90 | 89 | 87 | 36 | 123 |
| Beside operation | 128 | 110 | 107 | 107 | 107 | 102 | 101 | 23 | 124 |
| Neutral text | 128 | 111 | 99 | 99 | 99 | 102 | 99 | 24 | 123 |
| Catalogue and dataset | 128 | 86 | 71 | 71 | 71 | 69 | 68 | 39 | 107 |

Putting the note beside the calculation produced 107 independent
discoveries and 101 supported first-pass answers. Catalogue-only guidance
produced 72 of each. With no visible calculation note the results were 104
and 99. The operation placement led that control by four discoveries in
block one and trailed by one in block two. With recovery enabled, hiding
the note yielded 127 final successes versus 124 beside the operation.

| Condition | Gemma DKAN | Gemma CKAN | GPT-OSS DKAN | GPT-OSS CKAN | Gained | Lost | Block 1 | Block 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hidden | 22 | 22 | 31 | 29 | — | — | 51 | 53 |
| Catalogue only | 13 | 5 | 30 | 24 | 12 | 44 | 36 | 36 |
| Dataset only | 21 | 21 | 28 | 25 | 19 | 28 | 48 | 47 |
| Beside operation | 26 | 23 | 29 | 29 | 13 | 10 | 55 | 52 |
| Neutral text | 20 | 19 | 30 | 30 | 17 | 22 | 47 | 52 |
| Catalogue and dataset | 8 | 5 | 28 | 30 | 7 | 40 | 36 | 35 |

Each model and portal cell counts independent discoveries and covers 32
starts. Each block covers 64 starts
per condition. Gains and losses compare against the hidden-note control.

Gemma drove the difference. Across 64 starts per condition it reached
evidence 44 times with the note hidden, 39 with equal-length neutral text,
18 with the catalogue note and 13 with the note in both places. GPT-OSS
scored 60, 60, 54 and 58 respectively. Even among cases where both later
placements offered the target operation, selection rose from 32 to 37 of 39
for Gemma and from 48 to 52 of 53 for GPT-OSS when the note moved from the
dataset description to the menu.

| Mode | Catalogue | Dataset | Menu | Neutral | Gemma early | GPT-OSS early |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hidden | 0 | 0 | 0 | 0 | 20 | 3 |
| Catalogue only | 128 | 0 | 0 | 0 | 46 | 6 |
| Dataset only | 0 | 109 | 0 | 0 | 22 | 10 |
| Beside operation | 0 | 0 | 110 | 0 | 15 | 5 |
| Neutral text | 0 | 0 | 0 | 125 | 25 | 1 |
| Catalogue and dataset | 128 | 86 | 0 | 0 | 51 | 5 |

Delivery counts cover the first pass, including openings of other study
ledgers. Counts can overlap. An early answer comes after a catalogue or
dataset and before a row or calculation request. Each model has 64 starts
per payment condition.

Gemma answered early in 46/64 catalogue-only trials and 51/64 with
both placements, compared with 20/64 when hidden. It produced 32 wrong
first-pass answers in each condition that put the calculation note in
the catalogue, compared with five when hidden. GPT-OSS produced zero
wrong first-pass counts across the payment conditions. Missing answers
still cost it successes. The equal-length control yielded 99 independent
discoveries overall, versus 72 for the calculation text in that location.

Moving the note from catalogue to operation gained 44 discoveries and
lost nine in matched comparisons. Moving it from dataset to operation
gained 30 and lost 18. Relative to hiding the note, the operation
condition gained 13 and lost ten. Gemma improved on DKAN from 22 to 26
and CKAN from 22 to 23, while GPT-OSS moved from 31 to 29 and 29 to 29.
The common-offer counts above are descriptive subsets. The all-start
comparison is primary. With the note beside the calculation, 529
requests used 827,695 measured tokens. With the note hidden, 547
requests used 853,019 measured tokens.

## Study design

- Gemma 4 E2B and GPT-OSS 20B in local LM Studio on both DKAN and CKAN.
  Two blocks, four rounds per file in each, four workers. The second block
  reversed condition order. The portal URL and business question started
  each trial. The tools, follow-up policy and budgets stayed fixed. A late
  JSON note accompanied the first grouped result. Neutral continuation,
  tool-name recovery and a tool-free format retry could follow within the
  same limits. This tests discovery within PortalScope's reader and
  verified calculations. No native aggregate API was installed.
- Inspection study, 192 starts. Only the three native titles changed
  among 19 synthetic public sample records. The 16 other entries provide
  metadata. The original “Facility inspections, fiscal year 2024” became
  “Facility inspection visits by date and result (Pass, Pass with conditions,
  Fail), fiscal year 2024”. Both name the subject. Each inspection file
  offers dates and results, a failure count, a violation sum and half-year
  failure counts. Count exact Fail visits by calendar half of the file
  year. The fiscal label does not define the date split. The verified
  2023, 2024 and 2025 files have 413, 397 and 406 visits respectively.
  Expected H1/H2 failures are 70/70, 63/60 and 56/55.
- Payment study, 768 starts. Count 2025 USD transactions by payment
  date, once per transaction ID including payments before cancellation.
  Ash, Elm, Oak and Spruce have raw and payment views within a 20-entry
  catalogue. Hold the native reference descriptions on these eight
  entries. The reader controls exposure to this text on both sites.

> PortalScope calculation count_by_half_year groups USD payments in 2025 by payment date, once per transaction ID, including payments before cancellation.

The neutral control matches the 153 added characters per entry including
the separator. Tokenization can differ. Dataset description and operation
menu arrive together, changing only field position and context. Before
opening a dataset, hidden, dataset-only and operation-only conditions look
identical. Variation up to that step cannot be attributed to note placement.
Trials share files and questions. Two blocks address order sensitivity
only partially. All statements describe these models, files and reader.

## Operation and safety

See [the operator reference](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#inspection-titles-and-documentation-placement).
Use Discovery → Payments & inspections or the same procurement CLI with
one condition at a time. Verify preview recipients, bounds and loopback
targets before each run. Match within a family only. Read the placement
counts and trial steps alongside the all-start readiness summary.
Version 8 adds closed delivery markers and inspection profiles. It retains
the earlier payment results. The CLI and UI are read-only toward portals.

The separate publication helper checks local Docker projects, owner,
public records, titles, descriptions, resource identities and rows.
Only the named synthetic inspection titles and payment descriptions
were changed. Restoration protects unrelated edits and verifies both
sites. Revision history and timestamps can remain.

All 960 starts received final grades. The 4,077 requests used 6,649,673
measured tokens. The original metadata was restored. A fresh read
verified all 19 public sample records, each page of all three inspection
files, and both 20-record payment inventories with their source rows on
each site.

## Acceptance and review

| Acceptance | Evidence |
|---|---|
| Independent inspection discovery, complete rows and exact grades | Placement.test_inspections and test_pages on each portal, 12 live scripted paths |
| Metadata and row pins, reversal and rollback | Placement.test_pins and test_pages, local publication exercise |
| Matched placement and exposure before help | Placement.test_placement and test_invalid, Terminal.test_placement |
| Setup, saved run, comparison and reports | Terminal.test_placement and test_registry, installed wheel and Chrome |
| Historical replay | Nine earlier studies and ten version 7 runs, previous results retained |

Review tallies are received / reproduced / dropped, using fresh Codex
reviewers under the Observatory workflow.

- Plan 5 / 5 / 0. Verified calendar dates, subject-first baseline, full
  pagination and compact rows, placement controls, identity and replay
  boundaries against the sample generator and reader.
- Security 2 / 2 / 0. Impossible inspection routes and a relabelled
  placement could pass replay. Require earlier menu links and record the
  actual location of the delivered note. Covered by test_invalid and
  test_placement.
- Second audit 3 / 3 / 0 including the shared documentation finding.
  Reject a sent placement target without its menu and a distinct request
  after a metadata-only path. Six altered records rejected. Corrected
  the reference to protocol 8. The temporary test variable collision
  during remediation was corrected before the integrated suite.
- Acceptance 3 / 3 / 0. Corrected the protocol history, distinguished
  placement from native publication and late JSON reminders, and handled
  an older workspace serving the new client. Tested paired playback,
  upgrade guidance, study setup, consent reset, keyboard, filters, repeat,
  saved reports and the bundled study in Chrome at desktop, projector
  and narrow sizes with reduced motion.

The suite passed all 2,211 tests. The focused 72-test group passed.
All 215 affected mutations were killed, including 24 new checks.
The full run killed 3,743/3,743. The affected run included both added
second-audit mutations, covering all 3,745 distinct checks in total.
The offline wheel passed the installed DKAN and CKAN workspace, MCP,
tasks and validation checks. For all 16 runs, compared installed CLI
results and four filtered cohorts with shared Python results. Verified
both report formats and saved the comparisons within each block.
Local outputs are in `dist/inspection-placement-2026-12-20/` and its
sibling ZIP. No external deployment or release.

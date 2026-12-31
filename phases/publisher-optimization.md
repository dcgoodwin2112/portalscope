# Publisher optimization

20 December 2026 · PortalScope · 832 local trials · Full review

**Test the title first.** Payment titles that distinguished the ledger
from the transaction view improved discovery and supported answers in
both blocks. Rewriting descriptions at the same time made that result
less reliable. Inspection titles helped GPT-OSS, while Gemma gave fewer
supported first answers overall.

## What changed for publishers

A completed DKAN or CKAN check now lists failed publisher checks in
priority order, the tested counts and the next action. A separate review
flags missing titles and repeated titles or descriptions in the readable
sample. These flags leave the description-presence grade intact. They
are prompts for review. Only a measured retest can show an agent effect.

For the registered synthetic studies, open **Publisher optimization** in
Payments & inspections. Start with files ranked by missed evidence, then
by unsupported answers after receiving evidence. Inspect every proposed
native field edit, including edits to companion views. **Set up matched
retest** copies the settings for review. The CLI supports the same flow
with `optimize RUN_ID`, `--candidate`, `plan`, `run`, `compare` and
`report`. See the [operator reference](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#publisher-optimization).

The workspace only reads the portal. A publisher must make any edits
separately. The measured comparison requires both runs to finish with
the same protocol, models, portals, files, order, rounds, workers and
follow-up policy. It shows field changes, gains and losses separately
and warns when a model on a particular site did worse. Other overlaps
remain exploratory.

## Results

Independent discovery means the model received the relevant rows or
counts before a follow-up. A supported first answer also needs the
correct counts in the requested JSON format. Final success includes
assisted answers with evidence. The denominator includes all starts.

### Main test · 576 starts

| Native metadata | Starts | Discovery | Correct counts | Supported first answer | Final |
|---|---:|---:|---:|---:|---:|
| Original payments | 128 | 103 | 102 | 99 | 126 |
| Specific payment titles | 128 | 114 | 113 | 109 | 128 |
| Specific titles and rewritten descriptions | 128 | 107 | 107 | 101 | 126 |
| Original inspections | 96 | 82 | 77 | 70 | 95 |
| Descriptive inspection titles | 96 | 88 | 86 | 77 | 95 |

For instance, “Distinct payments Ash” became “Ash procurement payments
by transaction”. The companion ledger title now explicitly mentions
payments. The title edit gained 19 discoveries and lost 8. Ash accounted
for seven net gains, Oak five, Spruce one and Elm lost two. Supported
first answers rose from 54 to 57 in the first block and 45 to 52 in
reverse order. Final scores concealed most of the difference.

Holding these titles fixed, the summary rewrite gained 15 supported
answers and lost 23. Gemma went from 51 to 41 of 64 and GPT-OSS from
58 to 60. The changes affected wording and length together. We cannot
attribute the effect to length alone.

Inspection titles added visits, dates and possible results to the subject
and fiscal year. Discovery rose by three in each block. Supported answers
held at 36 in the first and rose from 34 to 41 in the second. GPT-OSS on
CKAN improved substantially. Gemma on DKAN delivered fewer supported
answers despite receiving evidence just as often.

Each cell shows independent discoveries / supported first answers.
There were 32 starts per payment cell and 24 per inspection cell.

| Publication | Gemma DKAN | Gemma CKAN | GPT-OSS DKAN | GPT-OSS CKAN |
|---|---:|---:|---:|---:|
| Original payments | 20 / 19 | 27 / 25 | 29 / 29 | 27 / 26 |
| Titles only | 27 / 24 | 28 / 27 | 32 / 32 | 27 / 26 |
| Titles and summaries | 23 / 18 | 24 / 23 | 31 / 31 | 29 / 29 |
| Original inspections | 23 / 20 | 20 / 16 | 22 / 18 | 17 / 16 |
| Descriptive titles | 23 / 16 | 19 / 17 | 22 / 21 | 24 / 23 |

### Follow-up · 256 fresh starts

The four raw ledgers still shared the same description after the rewrite.
We tried one further edit. Insert the ledger name into each original
description and leave all titles and payment views alone. This was an
exploratory follow-up with its own fresh controls and reverse repeat.

| Publication | Starts | Discovery | Correct counts | Supported first answer | Final |
|---|---:|---:|---:|---:|---:|
| Fresh original | 128 | 99 | 99 | 97 | 124 |
| Name inserted | 128 | 101 | 101 | 99 | 127 |

The four study records stopped triggering the repeated-description
flag on both sites. The first block gained two supported answers and
the reverse block tied. Across matched starts, 21 gained and 19 lost
support. Ash improved by six, while the other files together lost four.
Two original GPT-OSS runs on DKAN reached the tool-call limit on Oak.
Both remain in the denominator. This makes a three-answer change in
final success hard to interpret.

| Publication | Gemma DKAN | Gemma CKAN | GPT-OSS DKAN | GPT-OSS CKAN |
|---|---:|---:|---:|---:|
| Fresh original | 23 / 22 | 24 / 23 | 26 / 26 | 26 / 26 |
| Name inserted | 23 / 23 | 27 / 25 | 30 / 30 | 21 / 21 |

Clearing a scan flag did not deliver a consistent benefit. GPT-OSS moved
in opposite directions across portals. The fresh control also differed
from the main control by more discoveries than the estimated gain.

## What the scans measured

Six default scans of 20 of 53 datasets showed the same repeated
description counts for all three payment profiles, six on DKAN and five
on CKAN. None of the eight study datasets appeared. The fixture preserves
the older default benchmark sample. Always verify membership before
interpreting a repeat scan.

We also scanned each of the four payment profiles with fixed samples
selected to include all eight study records. Each portal used its own
seed, `publisher-4483` on DKAN and `publisher-12070` on CKAN. Selection
used membership alone. Both original samples and both edits in the main
test flagged all four raw descriptions. The description-presence check
passed in all 14 scans. Repeated text outside the study can also affect
the total flag count. Compare the edited items directly.

## Study design and limits

- Local Gemma 4 E2B and GPT-OSS 20B in LM Studio, both on DKAN and CKAN.
  Each publication used four rounds per file, model and site with four
  workers. We ran the main sequence in the order shown above, then in
  reverse. We did the same for the two follow-up profiles. Pair within
  each block by model, portal, file and round. These are fresh
  conversations on repeated tasks, with no claim of statistical
  independence across repeats.
- Ash, Elm, Oak and Spruce asked for USD payment transaction counts in
  each half of 2025, including payments before cancellation. Inspection
  files for 2023, 2024 and 2025 asked for visits marked Fail in each
  calendar half, excluding Pass with conditions.
- Each model started with a portal URL and a question. PortalScope
  supplied the same bounded reader, link order and calculation tools.
  Publication was native. The calculations were supplied by the reader.
  The combined policy can add a JSON note with a result. Neutral
  continuation, a rejected tool name reminder and format correction
  count as assistance. These results describe the configured reader
  and seven synthetic files. They do not predict an arbitrary live site.
- The main study used 2,443 model requests and 3,734,130 measured
  tokens. The follow-up used 1,103 requests and 1,718,412 measured
  tokens. Across 832 starts there were 830 completed final grades and
  two ungraded tool limits.
- Treat the payment title change as the first candidate for a new
  publisher pilot. Test with another question type and a sample that
  includes the edited datasets. Compare model and portal results before
  deciding whether to keep a change.

## Operation and safety

The fixture operator used `tools.publisher_profiles.temporary` outside
the workspace. The operator verified the expected native records before
and after each publication and restored the originals. The final check
covered both payment inventories, the preserved scan samples, the
inspection catalogue and the rows of all three years on both portals.
Portal revision history and modification timestamps can reflect the
temporary writes. No production portal was edited.

Version 9 adds `optimized` and `named`. Earlier recordings retain their
original rules. Repeat an older baseline before testing a new profile.
Export and execution use the regular plan, approval and consent flow.
No portal text enters the recommendation templates. Exact field previews
use registered synthetic records only.

## Acceptance and review

| Check | Evidence |
|---|---|
| Priorities, sample counts, flags, unsafe imports | `test_optimization.test_scan`, `test_labels`, `test_untrusted` |
| Proposed edits, incomplete runs, older versions, comparable settings | `test_edits`, `test_failure`, `test_history`, `test_impact` |
| CLI parity, export and reports | `test_terminal.test_optimization`, `test_publisher`, installed workspace smoke |
| Native admission, pairing and restoration | `test_publisher.test_fields`, `test_pair`, `test_restoration` and local verification |
| Dashboard | Installed wheel in Chrome at 390 and 1280–1340 pixels, keyboard controls, scan drilldown, edit previews, retest prefill, setting drift, consent, comparison and report |

Review counts are received / reproduced / dropped.

- Plan 5/5/0. Isolate summaries from documentation, show companion
  records, require identical settings, pair within blocks and preserve
  unknown coverage without disclosing portal text.
- Security 3/3/0. Reject contradictory finished records, correct API
  link advice and label unmatched overlaps in both interfaces.
- Second audit 2/2/0. Reject single-record duplicate claims and
  inconsistent recorded menu delivery.
- Acceptance 2/2/0. Show measured edits and block retest plan export
  when settings drift.

### Validation · 20 December 2026

| Stage | Checks | Review |
|---|---|---|
| Integrated publisher workflow | 2,219 tests passed with validation. Standard library suite passed with 12 optional skips. All 343 affected and all 3,784 full mutation checks passed on the final source. | 12/12/0 across four reviews |

Installed wheel checks passed for the workspace, MCP, tasks and
validation. Historical replay preserved results from 35 studies through
version 8. Verified all 14 native study exports, filtered cohorts, paired
reports, 14 scan summaries and the 90-file offline archive. The local
artifact is `dist/publisher-optimization-2026-12-20/index.html`. Session
records are in `private/observatory/optimization-v1/store`. Both output
directories stay outside version control.

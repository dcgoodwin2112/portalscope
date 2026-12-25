# Can an agent find the right procurement calculation?

18 December 2026 · Driver Codex · Local DKAN and CKAN

## Findings

**Show the calculations alongside the dataset.** Inline operations
raised matched business accuracy by 22.6 percentage points over rows
alone. The gain came mostly from Gemma. Giving models a separate link
to the same operations produced no overall gain here.

| Matched business attempts | Rows only | Directory link | Inline operations |
|---|---:|---:|---:|
| Both models and sites | 83/133 (62.4%) | 80/133 (60.2%) | 113/133 (85.0%) |
| Gemma 4 E2B · DKAN | 22/32 | 16/32 | 31/32 |
| Gemma 4 E2B · CKAN | 19/36 | 15/36 | 35/36 |
| GPT-OSS 20B · DKAN | 19/33 | 24/33 | 23/33 |
| GPT-OSS 20B · CKAN | 23/32 | 25/32 | 24/32 |
| Birch | 44/65 | 39/65 | 53/65 |
| Willow | 39/68 | 41/68 | 60/68 |
| Round 1 | 27/44 | 28/44 | 35/44 |
| Round 2 | 32/46 | 26/46 | 40/46 |
| Round 3 | 24/43 | 26/43 | 38/43 |

The rows regroup the same cases. Over rows alone, inline operations
gained 43 correct answers and lost 13. All correct answers in this
sample had qualifying evidence. Of 48 question, model, site and ledger
combinations, 38 had complete grading in every round and condition.
The totals correct in all three rounds were 15 with rows alone, 14
with the directory link and 26 with inline operations.

Of 144 scheduled business cases, 11 were incomplete in one condition
each. Three rows-only and four directory trials hit the tool-call limit.
Four GPT-OSS inline trials had malformed provider responses. Including
incomplete attempts in the denominator gives 87, 85 and 117 correct
out of 144 respectively. Restricting to the 137 cases graded under
both rows and inline gives 43 gains and 14 losses (+21.2 points).
The separate physical-row scores were 22/24, 22/24 and 23/24.

### What the models actually did

| All business attempts, including incomplete | Rows only | Directory link | Inline operations |
|---|---:|---:|---:|
| Received catalogue | 144 | 144 | 144 |
| Found a suitable dataset | 141 | 142 | 143 |
| Received the relevant operation list | Unavailable | 14 | 143 |
| Received the exact requested calculation | Unavailable | 13 | 122 |
| Received suitable rows | 104 | 86 | 1 |

The main obstacle in this bounded catalogue was the step after finding
the source. Of 72 business attempts per model with a separate directory,
Gemma received the relevant list once and GPT-OSS 13 times. Inline,
Gemma received the intended calculation 70 times and GPT-OSS 52 times.
All 164 calculation receipts across the complete study, including
controls and extra calls, matched the independent reference for the
operation chosen. A verified receipt can still answer a different question.

- **Gemma** scored 41/68, 31/68 and 66/68 on the matched business cases.
  In round one on CKAN, it opened several Birch datasets without giving
  a usable answer about net amendments in either of the first two
  conditions. Inline, it requested the annual amendment sum on the
  contracts table and reported the correct $1,185.
- **GPT-OSS** scored 42/65, 49/65 and 47/65. The separate link narrowly
  led on this sample, even though the model often used rows. Across
  all 72 inline attempts, 16 ended with an unusable reply after the right
  menu was delivered but before a qualifying data read or calculation.
  Seven of those concerned amendments. Five more missed after the
  intended calculation was delivered. Four had provider errors.
  We do not know from these records why an answer line was missing.

The largest matched changes from rows to inline were net amendments
(4/21 to 14/21) and cash paid (8/22 to 18/22). Year-end value went from
14/20 to 19/20. Wrong answers fell from 13 to 3 and no-answers from
37 to 17. Measured tokens fell from 600,621 to 531,788 on that same
cohort. The earlier [supplied-menu study](procurement-transfer.md)
used different wording, table assignments and budgets. Its 312/312 is
historical context, not a matched estimate of the cost of discovery.

### Next test

Keep the same starting information and baseline. For GPT-OSS, distinguish
a missing read after a menu from failure to return a usable numeric
answer after execution. Compare a single, neutral continuation when no
evidence has arrived with a format-only reminder when a verified result
has arrived. Preserve first answers, extra calls and matched costs. Then
test portal-published descriptions on the same local fixtures before
drawing conclusions about native DKAN or CKAN capabilities.

## What the models saw

The only task inputs were one portal URL and one plain-language question,
for example “For Birch procurement, what was the combined amended value
in USD of all USD contracts active at the end of 2025?” The ledger name
identifies the business context. No table, field, dataset ID, method,
API hint or grading key was supplied. The standard answer-line convention
and one generic read tool were identical throughout. The runner checked
the initial request fingerprint in every trial.

On a root read PortalScope enumerated the local catalogue and showed
links for the 16 registered synthetic procurement datasets. Each ledger
had four choices, including raw events, contracts, payments and annual
amendments. Cedar and Maple remained available alongside Birch and Willow.
The model had to choose. Unrelated site content and arbitrary URLs were
outside the study. Opening a dataset read and verified the site's metadata.
The projection included its title, description and a link to complete rows.

| Condition | What else appeared after opening a dataset |
|---|---|
| Rows only | No operations were available |
| Directory link | One link to a separate page of definitions and operations |
| Inline operations | The same definitions and individual operation links, available immediately |

The directory and inline conditions use the same full glossary, scopes,
counts and signed sums. They differ in visibility, the extra read and
the content shown with metadata. The separate directory costs one of
the eight allowed reads. This is a PortalScope simulation of publishing
operation links in catalogue metadata. The portal content stayed unchanged.
The study does not test raw website navigation, native SQL support or
whether either portal publishes these operations today.

Only a link delivered in an earlier model request can be followed.
Relative paths and their exact absolute equivalents on the initial origin
resolve to internal actions. No model-provided target is fetched. The
reader uses the local adapters with fixed origins, loopback resolution,
the fixture CA, robots checks and no redirects. It verifies the slug,
dataset, table, title, description and all requested rows against the
registered sources. Complete rows are ordered by their first identity
column. PortalScope reads the full table on each calculation, verifies
the selected identities and result against the independent projections,
and returns the scope, operation and number. Selected IDs remain in
the audit trail. No model prose or tool argument strings are retained.

## Design and grading

Each model answered six business questions per ledger on each site.
These cover new awards, active contracts, year-end value, signed changes,
payment count and cash paid. One count of physical ledger rows serves
as a separate control. The model picks its source, so there is no extra
attempt for each possible representation. Each question and condition
starts a fresh conversation. Two models × two sites × two ledgers ×
seven questions × three conditions × three rounds gives 504 trials.
There are 144 business attempts and 24 controls per condition.

Each block submits four concurrent trials with one local model across
the two sites and two ledgers. Conditions rotate over three rounds so
every condition occupies every position once for each question, model,
ledger and site. The questions and model submission order also rotate.
The repeated questions and shared data are correlated. Each trial has
a 360-second deadline, 120 seconds per model call, 4,096 reply tokens,
a 100,000-token allowance, 12 turns and eight tool calls. There is no
grading feedback or retry of a missed answer.

The primary comparison fixes model, site, ledger, question and round and
requires a grade in every condition. A decline or an unusable answer is
a miss. A provider error or exhausted limit is incomplete. The report
also includes all scheduled attempts, pairwise comparisons and controls.
Exact numeric grading uses the hand-reconciled independent answer key.

A suitable source is a table in the right ledger that supports the
requested operation. A correct answer has qualifying evidence if the
model received the complete rows from such a source or the specific
scope and operation it needed on that source. This is a delivery check.
A model could ignore the evidence. A correct number from another ledger
does not qualify. First choice refers to the first delivered calculation,
even if the model opened other datasets or read rows first.

## Running from the checkout

Use the [registered local environment](procurement-transfer.md), a
checkout on the Python import path and the existing local LM Studio
identifiers `google/gemma-4-e2b` and `openai/gpt-oss-20b`.

```sh
export PYTHONPATH=src:.
python -m tools.run_procurement_discovery
python -m tools.run_procurement_discovery --run-local-models
python -m tools.procurement_discovery_results
```

The first command checks both local inventories, dataset bindings,
rows and calculations without inference. The second runs the fixed
matrix and resumes validated individual records. The last command
reads the saved matrix offline and writes a static comparison, four
journey reports, public trial records and a ZIP under `dist`. Keep
`private/observatory/procurement-discovery-v2` private and intact.
For independent repetitions use a clean checkout with the registered
fixture CA and empty study store. These checkout tools are separate
from the installed grant Discovery workspace.

## Pilot exclusion

The first reader required an exact relative path. GPT-OSS resolved valid
paths into absolute URLs on the very same origin. Two diagnostic trials
reproduced this on both sites. We stopped that pilot and separated the
38 saved attempts. Two more diagnostic trials confirmed the fix, then
we ran the entire matrix in a fresh v2 store. No pilot or diagnostic
result contributes to the reported scores.

## Verification and review

- Plan and threat review received / reproduced / dropped · 5 / 5 / 0.
  Covered delivery order, coincidental results, separate admission
  budgets, raw metadata validation and plain-language question parity.
  See `Discovery.test_capability`, `test_coincidence`, `test_metadata`,
  `test_prompts`, `test_catalogue` and `test_schedule`.
- Security review · 4 / 4 / 0. Stop on unavailable providers, withhold
  selected IDs from model-facing receipts, bind menus and order rows
  deterministically, reject skipped turns. See `test_guard`, `test_order`,
  `test_proof` and `test_turns`.
- Independent audit · 2 / 2 / 0. Stop on model identity mismatch and
  reject impossible interrupted histories in `test_identity` and
  `test_interrupted`. Acceptance · 2 / 2 / 0. Validate terminal states
  and explain delivery without assuming successful navigation.
  See `test_final`, `test_export` and `test_breakdown`.
- 2,074 tests passed and the installed wheel passed the existing
  workspace, MCP, task and validation smoke checks. The experiment is
  checkout-only. Rechecked the two live catalogues, all registered
  source rows and every allowed operation after inference. Replayed
  the complete matrix offline. Verified 504 distinct IDs, identical
  initial requests across each triplet, all six archived files, nine
  local links, privacy scans and keyboard navigation to a journey at
  375 and 1,280 pixels.
- The initial full mutation run detected 3,353/3,353. After tightening
  offline replay and adding the outcome breakdown, the affected rerun
  detected 32/32, including all four additional mutations.

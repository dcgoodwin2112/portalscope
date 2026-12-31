# Procurement scopes and execution

> Historical procedure. The launch commands below require the [0.13.0 checkout](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/procurement-scopes.md). See the [retained readers](../docs/cleanup-dependencies.md#retained-boundaries).

18 December 2026 · Driver Codex · Local DKAN and CKAN

## Findings

**Clearer descriptions improved Gemma's selection of the year-end
calculation.** Adding the same rules to fetch alone gave a lower overall
score. Use both switches for an accuracy-oriented study on these fixtures.
Keep the other three conditions available for comparisons.

| Matched business trials | Fetch | Rules only | Original tool | Clarified tool |
|---|---:|---:|---:|---:|
| All | 235/307 (76.5%) | 219/307 (71.3%) | 296/307 (96.4%) | 305/307 (99.3%) |
| Gemma 4 E2B · DKAN | 67/77 | 57/77 | 71/77 | 76/77 |
| Gemma 4 E2B · CKAN | 55/74 | 58/74 | 69/74 | 73/74 |
| GPT-OSS 20B · DKAN | 55/78 | 55/78 | 78/78 | 78/78 |
| GPT-OSS 20B · CKAN | 58/78 | 49/78 | 78/78 | 78/78 |
| Round 1 | 82/102 | 71/102 | 96/102 | 102/102 |
| Round 2 | 72/102 | 73/102 | 99/102 | 101/102 |
| Round 3 | 81/103 | 75/103 | 101/103 | 102/103 |
| Cedar | 125/155 | 113/155 | 149/155 | 154/155 |
| Maple | 110/152 | 106/152 | 147/152 | 151/152 |

The rows regroup the same observations. Across 1,344 scheduled attempts,
96 physical-row controls were kept separate. Of 312 business attempts
per condition, five could not be matched across all four. Fetch had two
timeouts and two output limits. Rules only had one output limit. All
five were Gemma trials. A decline or an unusable submitted reply counts
as a graded miss.

| Change | Became correct | Became misses | Difference |
|---|---:|---:|---:|
| Original tool to clarified tool | 11 | 2 | +2.9 points |
| Fetch to rules only | 39 | 55 | −5.2 points |
| Rules only to clarified tool | 88 | 2 | +28.0 points |

The conclusion also holds using all available pairs per comparison.
Original and clarified tools scored 301/312 and 310/312. Rules alone
and clarified execution scored 221/311 and 309/311. Fetch and rules only
shared the same 307 graded trials as the four-way comparison.

### Where the wording helped

All 307 matched trials in each execution arm received a verified result.
On Gemma's 46 matched year-end questions, the first verified scope was
correct 35 times with the original description and 45 times with the
clarified one. Every wrong scope was a new-award calculation and the
submitted number matched it. Mix-ups dropped from eight to one for value
and from three to zero for count. GPT-OSS chose the right scope on all
48 year-end trials in both arms. It already had a perfect score with the
original tool on this sample.

| Matched question | Fetch | Rules only | Original tool | Clarified tool |
|---|---:|---:|---:|---:|
| New awards | 41/46 | 37/46 | 46/46 | 46/46 |
| Active count | 36/47 | 33/47 | 44/47 | 47/47 |
| Active value | 20/47 | 24/47 | 39/47 | 46/47 |
| Net amendments | 59/72 | 50/72 | 72/72 | 72/72 |
| Payment count | 39/48 | 39/48 | 48/48 | 47/48 |
| Cash paid | 40/47 | 36/47 | 47/47 | 47/47 |

Gemma's active-value score on raw events rose from 6/11 to 11/11
with the revised tool. On contract snapshots the change was 9/12 to
11/12. Two misses remain with the clarified descriptions.

- In round two on DKAN, Gemma returned $36,700 for Maple's active
  value. That is the sum of the five new awards. The four contracts
  active at year-end had an amended value of $23,350.
- In round three on CKAN, Gemma received the correct count of five
  Cedar payments from the payment view but gave no usable answer.

### Why guidance alone needs a separate test

Fetch and rules only each produced 57 wrong numeric answers on the
matched sample. No-answers increased from 15 to 31, including a rise
in explicit declines from 14 to 28. These totals mask individual changes
in both directions. Rules alone improved Gemma's CKAN score by three but
cost ten on DKAN. GPT-OSS tied on DKAN and lost nine on CKAN. There is
no consistent benefit from the added glossary alone. The evidence does
not tell us why the models declined more often.

Next, freeze the descriptions and test on unseen ledgers with different
award dates, cancellations and amendment signs. Preserve the same four
conditions and balance simultaneous pairings within each model.
Check whether a shorter fetch glossary reduces declines in a separate
test so wording length and the new data can be evaluated independently.

## Design

The [previous study](verified-procurement.md) found that some incorrect
year-end answers agreed with a correct calculation for new awards.
The primary comparison here changes the operation description while
holding the calculator and question constant. Two more comparisons
measure adding the same rules to fetch and offering execution with
the rules available. All four conditions use fresh trials.

| Condition | Workspace flags on trials | Business rules | Verified calculation |
|---|---|---|---|
| Fetch | Neither | No extra glossary | Unavailable |
| Rules only | `--scope-guide` | In fetch | Unavailable |
| Original tool | `--aggregates` | Original description | Optional |
| Clarified tool | Both | In the operation | Optional |

The two new conditions share identical, table-specific text. For
example, new awards first occurred during 2025 even if later cancelled.
Active contracts can have earlier award dates and must still be active
on December 31. Their value includes all signed changes through that
date. The glossary describes all applicable scopes on a table. It never
selects a scope for the agent, supplies keys or quotes an answer.

All conditions used fetch with the adapter API guide. The original
questions already describe the business rules. The guide tests the
additional value of mapping those rules to named scopes. The scope guide
and calculation conditions verify the complete pinned table at setup.
Only a calculation request triggers a separate verified read and local
count or sum. The two new arms move the rules between tool descriptions.
This tests the practical effect of offering execution with equivalent
rules. It cannot isolate arithmetic from menu layout or model behavior.

### Matched attempts

Every condition has 24 independent workspace jobs. Two sites × two
models × Cedar and Maple × three rounds. Each has 13 business attempts
and one physical-row check. The six business tasks use both raw events
and a relevant view. An extra annual table covers amendments. Each
question has an independently reconciled, private numeric reference.
The scripts fix the question order within each matched block and rotate
order across rounds. Two conditions run on both sites at once. Each
pairing runs together four times and each condition runs first in six
blocks. Concurrent pairings are balanced across the study overall.
The pairings within each model differ.

The local models are `google/gemma-4-e2b` and `openai/gpt-oss-20b`.
Each job has one attempt per question, 4,096 reply tokens, 350,000
run tokens, 1,200 seconds, 200 portal requests and no raw traces.
The comparison pairs site, ledger, model, round, question and table
representation. It includes graded no-answers as misses, excludes
incomplete trials across all four arms and reports pair-specific
sensitivity separately. The analysis keeps the whole assigned group
even when the model did not use the operation. Three rounds on the
same two ledgers measure repeatability on familiar data.

## Reproduce locally

Use the [verified study setup](verified-procurement.md) with all eight
registered tables per site and both models enabled on local LM Studio.
From the checkout with the package on the Python path, run

```sh
python -m tools.run_procurement_scopes
python -m tools.run_procurement_scopes --run-local-models
python -m tools.procurement_scope_results
```

The first command prepares revisions and previews all 96 jobs without
inference. The second rechecks the schedule and runs only missing,
authorized jobs. The third audits the completed workspaces and exports a
static index, per-trial JSON and 48 workspace comparisons in a directory
and ZIP under `dist`. Preserve the private stores. A missing completion
receipt after a launch blocks automatic replay of that job. Use a
separate checkout for a completely fresh study.

The analysis validates the selected IDs, prompt fields, private keys,
request logs, recorded delivery and arithmetic. A wrong answer is counted
as an award mix-up only when the submitted number agrees with a delivered
new-award result on a year-end question. The match alone cannot
explain the model's reasoning.

## Validation and review

- Plan review (three design checks, all adopted) covered dispatch,
  guide provenance and complete four-way cohorts. The original approval
  format remains reproducible. A hallucinated operation name in a
  fetch-only condition can be refused but cannot execute. See
  `Scope.test_guidance`, `test_rules`, `test_match` and `test_design`.
- Security review received / reproduced / dropped · 3 / 3 / 0.
  Corrected the snapshot unit to contract ID, required the full local
  launch flag and labelled reports with the guide version. See
  `Scope.test_launch`, `test_rules` and `Terminal.test_procurement_scopes`.
  The terminal test also verifies preview, consent, plan export and
  reporting. Fake provider requests check identical text and keep the
  answer key private.
- Second audit · 1 / 1 / 0. Acceptance walkthrough · 3 / 3 / 0, including
  the same repeat issue. A different guide cannot count as a baseline
  repeat. The report now separates first verified scope, recovery,
  execution, delivery and wrong-answer agreement. The setup help covers
  tables that only support one scope. See `Scope.test_repeat` and
  `test_match`. These comparison and reporting changes left the live
  model inputs, operations and grading unchanged.
- The full suite passed 2,046 tests. The initial affected pass detected
  258/258 mutations and the integrated pass detected 3,302/3,302.
  The offline wheel passed the workspace, task, validation and MCP
  checks. A local browser on a copy of a finished run exercised the
  keyboard, reduced motion, phone and desktop widths, both switches,
  consent reset, setup from a completed test and plan export.
- Replayed the prior 672 attempts and 24 model comparisons without
  inference. The new study produced 336 attempts per condition. The
  physical-row controls scored 24/24 in each condition except rules
  only, which recorded one no-answer. All 672 calculator receipts
  matched the independent projections. The two fetch conditions had
  zero calculation requests.
- Rechecked all 16 tables and four sets of bindings. Reopened the 96
  runs and all 48 saved comparisons, then checked the ZIP against the
  50 exported files. The static report passed link checks, keyboard
  navigation and width checks at 375 and 1,280 pixels.

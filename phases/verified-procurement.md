# Verified procurement operations · paired guided trials

> Historical procedure. The launch commands below require the [0.13.0 checkout](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/verified-procurement.md). See the [retained readers](../docs/cleanup-dependencies.md#retained-boundaries).

18 December 2026 · Driver: Codex · Local fixtures

## Question

Does offering verified counts and signed sums improve accuracy over
fetch alone, especially when changes sum to a negative amount? In the
[annual study](annual-amendments.md), GPT-OSS missed Maple's annual
amendment total three times on DKAN despite receiving all five rows.
That result motivated this experiment. Both arms here are fresh.

## Findings

**Offering the operation raised matched accuracy from 255/310 (82.3%)
to 290/310 (93.5%).** Of the 310 comparisons, 47 switched from a miss to
a correct answer, 12 switched the other way and 251 stayed the same.
The gain narrowed in the last round. These are repeated observations
on two synthetic ledgers.

| Matched business trials | Fetch only | Tool available | Gained | Lost |
|---|---:|---:|---:|---:|
| Round 1 | 83/104 | 99/104 | 19 | 3 |
| Round 2 | 84/103 | 98/103 | 16 | 2 |
| Round 3 | 88/103 | 93/103 | 12 | 7 |
| Gemma 4 E2B · DKAN | 65/78 | 70/78 | 10 | 5 |
| Gemma 4 E2B · CKAN | 59/76 | 68/76 | 13 | 4 |
| GPT-OSS 20B · DKAN | 67/78 | 78/78 | 11 | 0 |
| GPT-OSS 20B · CKAN | 64/78 | 74/78 | 13 | 3 |
| Cedar | 134/155 | 148/155 | 19 | 5 |
| Maple | 121/155 | 142/155 | 28 | 7 |

Each grouping describes the same trials. GPT-OSS improved on each
site in all three rounds. Gemma improved on both sites in rounds one
and two. In round three Gemma fell from 23/26 to 21/26 on DKAN and
tied at 21/25 on CKAN. Comparing the number right across three
repetitions for each fixed model, site, ledger, question and table,
31 combinations improved, 63 tied, eight declined and two had
incomplete grades. A tie can include different misses.

| Calculation | Fetch only | Tool available | Gained | Lost |
|---|---:|---:|---:|---:|
| New awards | 45/47 | 46/47 | 2 | 1 |
| Active contracts | 43/47 | 42/47 | 4 | 5 |
| Net amendments | 62/72 | 72/72 | 10 | 0 |
| Active contract value | 23/48 | 35/48 | 18 | 6 |
| Payment count | 41/48 | 47/48 | 6 | 0 |
| Cash paid | 41/48 | 48/48 | 7 | 0 |

### The annual amendment question

Each model went from 31/36 to 36/36. Raw events improved from 20/24 to
24/24, the contract snapshot from 22/24 to 24/24 and the annual table
from 20/24 to 24/24. Across all three representations the controls
scored 19/24, 21/24 and 22/24 in rounds one through three. Every
tool-enabled trial delivered the intended operation and a correct answer.

GPT-OSS on the dedicated Maple table illustrates why fresh controls
matter. On DKAN, it scored 3/3 with fetch and 3/3 with the operation,
after scoring 0/3 with fetch in the earlier study. On CKAN it improved
from 0/3 to 3/3 in the fresh comparison. In each tool-enabled case,
the operation selected P11, P12, P14, P17 and P19 and the submitted
number matched the verified sum of −950 USD. This result cannot
establish a persistent platform effect.

### Calculation accuracy and choice of scope

The largest gain came from raw records (104/143 to 132/143). The
existing contract and payment views improved from 131/143 to 134/143.
The dedicated annual view contributed the other four net gains.

| Active year-end value | Fetch only | Tool available |
|---|---:|---:|
| Gemma · Raw events | 0/12 | 7/12 |
| Gemma · Contract snapshot | 10/12 | 4/12 |
| GPT-OSS · Raw events | 3/12 | 12/12 |
| GPT-OSS · Contract snapshot | 10/12 | 12/12 |

For year-end value the operation helped reconstruct the raw ledger
(3/24 to 19/24), while performance on the snapshot fell (20/24 to 16/24).
All 16 wrong numeric answers with the tool available came from Gemma.
It chose `awards_2025` instead of `active_year_end` and submitted the
calculated result in 13 sums and three counts. The menu distinguished
these scopes, but the distinction did not consistently guide selection.

- Across 312 tool-enabled business attempts the model requested the
  operation first 304 times and used it at least once 307 times. All
  308 calls succeeded and were delivered. One trial requested a count
  and then a sum.
- On all 291 attempts that received the intended calculation, the final
  answer matched that result and the independent key. Sixteen attempts
  received only a different calculation. The other five skipped the tool,
  with one correct answer and four no-answers. These choices are
  observational and should not be used to estimate a causal effect.
- With every scheduled business attempt in the denominator, scores
  were 255/312 and 292/312. Two Gemma controls on CKAN were ungraded.
  The second-round Cedar award count on the snapshot timed out. The
  third-round Maple active count on raw data reached the reply limit.
  Both tool counterparts were correct. The 24 physical counts per
  arm all passed.
- Model tokens for business questions fell from 1,475,990 to 710,558
  (51.9% fewer, one control includes an estimate). Model tool calls
  fell from 402 to 316. Setup reads are extra portal work and are
  excluded from model call counts.

### Next experiment

Test explicit labels for “awarded during 2025” and “still active on
31 December 2025, including older awards” against the current menu.
Keep both options visible, use fresh positive and negative ledgers,
and include a guidance-only arm with the same scope descriptions.
Measure scope choice separately from execution, delivery and final
accuracy. Preserve the amendment and payment controls.

## What the model can do

The existing workspace `--aggregates` option recognizes supplied numeric
questions on the registered Cedar and Maple tables. The dashboard uses
the same selection and grading rules. Choose a procurement revision,
**Select procurement calculations**, a local model, and **Dedicated
aggregate operations**. Inspect the journey to see the selected scope,
IDs, result, delivery and agreement with the submitted number. Use a
separate run for grants. No raw trace is available with private grading.

The model can fetch as usual. It can also call `procurement_aggregate`
with two arguments, `scope` and `operation` (`count` or `sum`). Every
question assigned to a table gets the same menu. Models cannot supply a
URL, SQL, IDs, a filter expression or amounts to the operation. PortalScope
selects records and computes locally. No portal extension is installed.

| Scope | Available on | What is counted or added |
|---|---|---|
| `physical_rows` | Raw | Count all physical rows including copies, currencies and dates. |
| `awards_2025` | Raw, contracts | USD contracts awarded in 2025 including later cancellations. Sum uses original value. |
| `active_year_end` | Raw, contracts | USD contracts active on 31 December 2025. Sum includes original value and signed changes through that day, including earlier years. |
| `amendments_2025` | Raw, annual, contracts | Signed USD changes in 2025 including changes before cancellation. On contracts only a sum is available, by contract, including zero contributions. |
| `payments_2025` | Raw, payments | USD transactions in 2025 including payments before cancellation. Keep different transactions of equal amounts. |

Except for physical rows, raw copies count once by transaction ID. IDs in
the receipt refer to the units counted or added. For active value this
means the contributing contracts. The contract snapshot cannot identify
individual amendments. All amounts are whole units. Missing or changed
data fail verification. This first menu deliberately uses fixed business
rules and a closed set of local synthetic tables.

## Matched design

- Gemma 4 E2B and GPT-OSS 20B via LM Studio, DKAN and CKAN, Cedar and
  Maple, three rounds. Each of the 24 settings is run twice, once per arm.
  Every worker gets 14 questions. The 672 attempts yield 312 business
  pairs plus 24 physical-count pairs. For each setting the six calculations
  use raw and existing views, with a third representation for amendments.
- Independent stores and keys, same question IDs, wording, table bindings
  and reference numbers. The runner previews all 48 batches before the
  first model call. Portals run in parallel. Twelve settings start with
  each arm. Representations rotate as in the earlier study. Guided fetch,
  4,096 reply tokens, 350,000 tokens, 200 portal requests, 1,200 seconds
  per worker and one attempt per question. No conversational history is
  carried between questions. Local resources are shared, so timing may vary.
- Use every pair with both grades in the primary comparison, including
  declines and other no-answers as unsuccessful. Show scheduled denominators
  separately. Gains and losses compare the same model, site, ledger, round,
  question and representation. Repeat consistency compares the count right
  across all three attempts for each of the 104 distinct settings.
- The operation verifies one complete, bounded page at setup and on each
  call against the [frozen sources](../src/opendata_agent_check/workspace/procurement_sources.py).
  It requires the registered origin, dataset and table, checks exact
  totals, types and identities and honors refusals and request limits.
  An independently computed SHA-256 over normalized rows must match.
  The source contains no answer key. Each worker also checks the live
  sources before and after inference.
- The [exporter](../tools/verified_procurement_results.py) checks each
  receipt against the SQL-checked projections and hand-reconciled answers,
  including selected IDs, request references, scope and arithmetic.
  Delivery means the result was included in full in a subsequent model
  request. Agreement uses the exact numeric grading rule. An answer can
  agree with a wrong operation. A correct answer does not prove tool use.
  The tool-use breakdown is descriptive because the model chooses whether
  to call it.
- The two arms differ by the availability of a menu that explains and
  implements selection rules. The experiment cannot attribute the gain
  to arithmetic alone. It does not measure discovery, native portal SQL
  or generalization beyond the two reused synthetic ledgers.

## Reproduce from the checkout

Use the previously seeded [local sites and CA](annual-amendments.md#reproduce-from-the-checkout).
Verify the identifiers and hashes in the source registry if the sites
have been rebuilt. Never repoint an existing pin to unrelated data.

```sh
python -m unittest tests.test_verified_procurement tests.test_terminal.Terminal.test_verified_procurement
python -m tools.run_verified_procurement
python -m tools.run_verified_procurement --run-local-models
python -m tools.verified_procurement_results
```

Only the third command starts model calls. The runner uses private
`procurement-control-v1` and `procurement-verified-v1` stores under
`private/observatory`. Reopening uses verified completions. A start
receipt without a matching completion blocks automatic repetition.
Preserve interrupted stores and use clean stores for a new independent
experiment. The exporter reopens or saves 24 workspace comparisons
and creates a dated directory and matching ZIP under `dist`. The JSON
includes public synthetic selection IDs and operation results, with no
model prose or private grading keys. Keep study files private if adapting
this workflow to real data.

## Review and checks

- Plan review identified four risks covering per-table eligibility, source
  validation, delivery records and matched controls. All four informed
  the design. `Verified.test_all_scopes`, `test_page`, `test_schedule`
  and `test_pairs` cover these constraints.
- Security review received / reproduced / dropped · 4 / 4 / 0.
  The numeric check now rejects a one-cent difference, a CKAN slug refusal
  blocks the UUID, grouped recordings cannot claim the numeric menu and
  saved journeys have a separate digest. See `test_exact`, `test_refusal`,
  `test_run`, `test_digests` and `test_fresh_page`.
- Fresh audit and acceptance review received / reproduced / dropped ·
  3 / 3 / 0. Restored procurement runs compare the request log and prompt
  with the worker's copies, preserve optional columns and include access
  and delivery counts in standalone model reports. `test_run` and
  `test_audit` exercise these paths. Restore checks and reporting were
  tightened while trials ran. The menu, prompts, grading and schedule
  were unchanged.
- `Terminal.test_verified_procurement` checks CLI preview, consent,
  execution, exact agreement, report and plan export on a loopback provider.
  Workspace checks on a copy of a completed run covered keyboard selection,
  a 375-pixel screen, the procurement shortcut, aggregate toggle, study
  preview and consent reset without additional model calls.
- All 2,039 tests passed. The full mutation run caught 3,285/3,285.
  The affected pass caught 264/264 against `dc5d403`, including the four
  new cases for prompt integrity, request integrity, report disclosure
  and wrong-scope analysis. Together the logs cover all 3,289 registered
  cases. The focused tests also passed after adding the final model-by-table
  breakdown to the report. Repeat integrated gates before merging.
- A clean local wheel passed the workspace, MCP, scripted tasks and
  validation exercises. The previous three studies replayed without
  inference, matching all 656 attempts and 24 comparisons.
- Rechecked all 16 resources and both sets of table bindings after the
  study. Reopened all 48 runs and 24 new saved reports without further
  inference. All 26 files matched the ZIP. Verified the index at 375 and
  1,280 pixels, all 24 links, the ten tables and keyboard navigation.

# Procurement views · matched local trial

> Historical procedure. The launch commands below require the [0.13.0 checkout](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/procurement-views.md). See the [retained readers](../docs/cleanup-dependencies.md#retained-boundaries).

18 December 2026 · Driver: Codex · Follow-up to the [raw ledger study](procurement.md)

## Question and comparison

Will models calculate more accurately if the publisher offers a table
at the level of the question? In the earlier study only two of eight
guided year-end value answers were correct, even though all eight trials
received every row. The new experiment repeats the raw controls. It
does not use those older answers as the baseline.

Cedar and Maple now each have two additional materialized datasets on
the disposable development sites. Both are **static synthetic snapshots**.
They have their own dataset pages, field descriptions and datastore tables.
They do not track later source updates. The benchmark checks the source
and the derived records before and after each live batch.

| Ledger | Raw events | Contracts at 31 Dec 2025 | Distinct payments |
|---|---:|---:|---:|
| Cedar | 19 | 6 | 7 |
| Maple | 26 | 8 | 7 |

### Contract snapshot

One row per contract as of 31 December 2025, across currencies.
`original_award` plus `net_amendments_to_date` gives `amended_value`.
`net_amendments_2025` counts only signed changes within the calendar
year. `status_at_year_end` distinguishes active and cancelled agreements.
Cancelled contracts keep their last amended value. Agents still have
to select active USD contracts for the portfolio value.

For example, Maple M02 carries a 2024 award of 4,000 and a prior change
of 500. It contributes 4,500 to active value and zero to changes during
2025. Maple M04 carries a change of 400 during 2025. Cancellation removes
it from active value and leaves that change in the annual total.

### Payment snapshot

One row per payment transaction, retaining the contract, payment date,
currency, amount and number of physical source copies. Equal amounts
with distinct transaction IDs stay separate. Maple P18 appears twice
in the input and once in the view with `source_rows=2`. P13 and P16
each remain a separate 2,600 payment. Pre-cancellation payments,
prior-year records and non-USD rows stay in scope for publication.
The agent applies the date and currency filters.

### Locate the datasets

The [fixture definitions](../tools/procurement_views.py) contain the
stable slugs. On the local CKAN site open `/dataset/SLUG`. On DKAN
open `/dataset/dataset-SLUG`.

| Snapshot | Slug |
|---|---|
| Cedar commitments | `portalscope-cedar-contracts-2025-v1-12` |
| Cedar payments | `portalscope-cedar-payments-2025-v1-149` |
| Maple commitments | `portalscope-maple-contracts-2025-v1-12` |
| Maple payments | `portalscope-maple-payments-2025-v1-08` |

## Design

- Both sites have identical logical records. A separate SQLite projection
  verifies every field against the original events. All twelve derived
  answers agree with the frozen private numeric controls. Portfolio
  totals are absent from the published tables.
- Four questions use contracts (awards, active count, signed amendments,
  active value). Two use payments (count and sum). All six use the exact
  raw wording and numeric key. Row count runs on raw data only. A view
  has a different physical count, so that control stays out of the pairs.
- Two local sites × two ledgers × two models × two methods × six business
  questions give 96 pairs. Add 16 raw count controls for 208 attempts.
  Direct uses fetch alone. Guided adds the same PortalScope API syntax
  in each arm. Both receive the assigned resource. This measures use
  of the assigned structure. Choosing a view independently is a separate task.
- On Cedar, Gemma runs raw first and GPT-OSS runs views first. On Maple
  they switch. The two sites run side by side in separate stores.
  Adjacent questions in the view arm swap order to retain the same
  starting method after removing the first row-count question.
- The endpoint, models, question wording, response cap (4,096 tokens),
  200-request budget, 350,000-token run cap and 1,200-second deadline
  match the earlier study. No dedicated aggregate tools or raw traces.
- Match on portal, model, ledger, method and business question. Keep
  explicit declines and other graded no-answers. Exclude a pair from
  accuracy if either side did not reach a graded outcome. Retain both
  attempts in delivery and usage totals. Full row delivery means a
  measured, unclipped page containing every row of the assigned table.
  Useful filtered replies can also support a correct answer.
- The eight saved workspace reports compare **models** on the same
  resource. Their eligible pairs can differ from the main report, which
  compares **representations** for one model at a time across resource IDs.

## Reproduction

Use the same local environment and site grants as the [raw study](procurement.md).
From the checkout with the project environment active, run the following.

```sh
python -m unittest tests.test_procurement tests.test_procurement_views
python -m tools.run_procurement --compare-views
python -m tools.run_procurement --compare-views --run-local-models
python -m tools.procurement_view_results
```

The preview checks the real sites and prepares revisions. Only the
third command starts new inference. It validates and reuses completed
runs in `private/observatory/procurement-views-v1/{dkan,ckan}`.
For an independent repeat, use a fresh checkout and its own local CA copy.
The final command needs only the local evidence. It verifies report
snapshots and writes an exclusive dated folder and ZIP under `dist`.
The previous study continues to use its own stores and commands.

On both sites the catalogue grew from 27 to 31 datasets. The first ten
sampled datasets were unchanged. The study samples fifteen to reach
all six resources. One oversized candidate per site was skipped in
general question generation. All six resources contributed questions.

Both development sites are already seeded. Only on a disposable local
copy with the raw ledgers installed, exclusive access and idle import
queues, run `python -m tools.seed_procurement --create-local dkan --views`
and `python -m tools.seed_procurement --create-local ckan --views` once.
These are separate administrative operations, with no automatic rollback.
Inspect partial writes before retrying. No benchmark command creates datasets.

## Results · 18 December 2026

The benefit was concentrated in year-end value. Both representations
delivered every row in all eight guided value pairs. Raw events scored
0/8 on the repeat (2/8 in the earlier study), and contract views scored
6/8. Gemma improved from 0/4 to 4/4. GPT-OSS improved from 0/4 to 2/4,
with both correct answers on CKAN.

| Guided business questions | Raw | View | Gained | Lost |
|---|---:|---:|---:|---:|
| New awards | 6/6 | 5/6 | 0 | 1 |
| Active contract count | 7/8 | 8/8 | 1 | 0 |
| Signed changes in 2025 | 8/8 | 6/8 | 0 | 2 |
| Year-end active value | 0/8 | 6/8 | 6 | 0 |
| Payment count | 6/8 | 7/8 | 1 | 0 |
| Total cash paid | 8/8 | 7/8 | 0 | 1 |
| **All graded pairs** | **35/46** | **39/46** | **8** | **4** |

| Guided subset | Raw | View |
|---|---:|---:|
| Gemma 4 E2B | 16/22 | 20/22 |
| GPT-OSS 20B | 19/24 | 19/24 |
| DKAN | 18/24 | 20/24 |
| CKAN | 17/22 | 19/22 |
| Cedar | 18/23 | 20/23 |
| Maple | 17/23 | 19/23 |
| Full row delivery on both sides | 31/40 | 34/40 |

These are overlapping breakdowns of the same pairs. All four guided
regressions occurred with full row delivery on both sides. Excluding
the year-end value question, guided accuracy fell from 35/38 to 33/38.
Across the two payment questions, the net change was zero (14/16 in
both arms). The combined view effect does not isolate individual
fields or prove what calculation the model performed.

- **Guided attempts.** Counting all 48 scheduled business attempts per
  representation, 36 raw and 39 view answers were correct. Three model
  timeouts affected Gemma's CKAN award question on Cedar (view only)
  and Maple (both). Those two pairs are absent from graded accuracy.
- **Direct attempts.** Correct answers rose from 0/47 to 4/47 graded
  pairs, all gains coming from GPT-OSS on CKAN. Gemma reached its
  reply cap on one direct CKAN raw payment count. Across all 48 attempts
  per representation, 43 raw and 41 view trials began with HTTP 404.
- **Controls.** Physical counts on raw tables scored 8/8 guided and
  1/8 direct. All 208 scheduled attempts were recorded. Four were
  ungraded, leaving 93 of 96 business pairs with two grades.
- **Usage.** Guided business attempts consumed 262,721 tokens on raw
  events and 198,516 on views (24% fewer, including estimates on three
  attempts). Direct use increased from 509,227 to 737,958 tokens.
  View efficiency depended on the access method.

### Follow-up

The [annual-amendment study](annual-amendments.md) implements this test.

Repeat with the same guidance and a narrower annual-amendment view.
Separate the annual change from lifetime changes, keep an unchanged
year-end snapshot as a control and keep the two payment measures
separate. Repeat the matched questions before recommending a general
publication change. The current benchmark has one attempt per cell.

## Verification

- `Views.test_snapshots` checks both ledgers against the independent
  SQL projection, unchanged raw CSV, annual boundaries, prior-year
  changes, cancellation status, duplicates and equal payments.
  `Views.test_portals` covers both wire formats and malformed numbers.
- `Views.test_design` checks exact keys, assignment, method order and
  the dry-run boundary. `Views.test_pairs` covers missing, duplicated and
  ungraded attempts. `Views.test_relative_delivery` measures delivery
  against the size of the table used by that specific question.
- Independent plan review identified the control exclusion, method
  order, local creation guard and per-table measurement requirements.
- Stage security review received / reproduced / dropped · 2 / 2 / 0.
  Validate bounded DKAN integer syntax before conversion to avoid
  echoing invalid site data. Check sampled coverage before persisting
  a new question source, so temporary omissions can be retried.
  `Views.test_portals` and `Views.test_preflight` exercise the fixes.
- Independent fresh audit received / reproduced / dropped · 1 / 1 / 0.
  `Views.test_pairs` checks the separate scheduled, graded and ungraded
  row controls. A limit on a control must never masquerade as a wrong answer.
- All 2,019 tests passed. The changed mutation check caught 25/25
  mutations against `57d73a0`. A final focused pass also caught all 29
  procurement mutations. The full repository mutation gate remains
  open before merge.
- The installed wheel passed workspace, MCP, scripted tasks and validation
  checks. Offline replay reproduced the earlier study's 112 trial entries,
  four saved comparisons and HTML index unchanged.
- Verified the live six resources per site, the unchanged ten-dataset
  samples and the eight saved comparisons against the final export.
  All 208 trial entries matched on replay. All ten ZIP entries matched
  the output files. The index had eight working local report targets.
  Chrome verified keyboard navigation and no page overflow at 375 and
  1280 pixels.

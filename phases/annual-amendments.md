# Annual amendments · three guided rounds

> Historical procedure. The launch commands below require the [0.13.0 checkout](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/annual-amendments.md). See the [retained readers](../docs/cleanup-dependencies.md#retained-boundaries).

18 December 2026 · Driver: Codex · Local procurement experiments

## Question

Does publishing signed changes separately fix the amendment errors in
the [previous view comparison](procurement-views.md)? Does the large
gain on year-end value hold when we repeat the same calculations?
The previous comparison scored 8/8 on amendments from events, 6/8 from
contract snapshots and 0/8 versus 6/8 on year-end value. Those trials
are historical context. All comparisons below use new attempts.

## Findings

The annual table did not improve calculation accuracy. It tied the
contract table once and trailed it twice. With raw events as the baseline
it fixed zero misses and lost two correct answers. Compared with contracts,
it fixed two misses and lost five correct answers. All 24 amendment
comparisons had three grades.

| Net USD amendments | Raw events | Contract snapshot | Annual changes |
|---|---:|---:|---:|
| Round 1 | 7/8 | 6/8 | 6/8 |
| Round 2 | 7/8 | 8/8 | 6/8 |
| Round 3 | 7/8 | 8/8 | 7/8 |
| **Total** | **21/24** | **22/24** | **19/24** |
| Gemma 4 E2B · DKAN | 6/6 | 6/6 | 6/6 |
| Gemma 4 E2B · CKAN | 6/6 | 5/6 | 5/6 |
| GPT-OSS 20B · DKAN | 3/6 | 6/6 | 3/6 |
| GPT-OSS 20B · CKAN | 6/6 | 5/6 | 5/6 |
| Cedar | 12/12 | 12/12 | 11/12 |
| Maple | 9/12 | 10/12 | 8/12 |

Each breakdown reuses the same 24 comparisons. Of the eight distinct
model, portal and ledger combinations, raw events were correct in all
three rounds for seven, contracts for six and annual changes for five.
The raw table failed every time on GPT-OSS with Maple on DKAN. Contracts
scored 3/3 there and at least 2/3 in every combination. The annual table
scored 0/3 there, accounting for its entire net deficit against contracts.

All four wrong annual answers came from GPT-OSS on Maple, including one
on CKAN. Each followed delivery of all five rows. On DKAN two of the
three included an initial HTTP 400 followed by a successful fetch.
The fifth annual miss was a Gemma decline after a CKAN 404 on Cedar.
These observations separate retrieval failures from mistakes after
delivery. The records do not identify the arithmetic or selection error.

Each table had full delivery in 23/24 amendment attempts. The 21 cases
with full delivery across all three scored 19/21 raw, 20/21 contract
and 18/21 annual. The annual table used 80,980 measured model tokens
across the 24 attempts, 9% fewer than contracts (89,052) and 37% fewer
than raw events (129,128). Tool calls were 31, 27 and 30 respectively.

### The gain that repeated

For active year-end contract value the snapshot beat raw events in
every round, on both portals and with both models. It fixed 17 misses
and lost one correct answer. Among 20 pairs with full delivery to both
arms the scores were 4/20 raw and 18/20 contract.

| Active value | Raw events | Contract snapshot |
|---|---:|---:|
| Round 1 | 1/8 | 6/8 |
| Round 2 | 0/8 | 7/8 |
| Round 3 | 3/7 | 7/7 |
| **Matched** | **4/23** | **20/23** |
| Gemma 4 E2B | 0/11 | 11/11 |
| GPT-OSS 20B | 4/12 | 9/12 |
| DKAN | 2/12 | 10/12 |
| CKAN | 2/11 | 10/11 |

Gemma reached the reply token limit on the raw Maple value question on
CKAN in round three. Its correct snapshot counterpart is excluded from
the matched analysis. Including all scheduled attempts gives 4/24 and
21/24. This was the only ungraded attempt among 336. There were 267
correct, 52 wrong and 16 graded no-answers. All 24 physical counts passed.

| Matched calculation | Raw | Existing views | Annual for amendments only |
|---|---:|---:|---:|
| New awards | 23/24 | 21/24 | 21/24 |
| Active contracts | 18/24 | 23/24 | 23/24 |
| Net amendments | 21/24 | 22/24 | 19/24 |
| Active contract value | 4/23 | 20/23 | 20/23 |
| Payment count | 19/24 | 15/24 | 15/24 |
| Cash paid | 18/24 | 19/24 | 19/24 |
| **Matched** | **103/143** | **120/143** | **117/143** |
| Correct per scheduled calculation | 103/144 | 121/144 | 118/144 |

The existing views gained 17 correct answers overall, 16 from value
alone. The other five calculations together gained one. The previous
single-round amendment advantage for raw events did not repeat.
These are two small synthetic ledgers with repeated questions. Recheck
on new ledgers before treating small differences as a general rule.

Keep the snapshot for year-end value. Retain the annual table for
transaction-level inspection. Next test a verified sum over signed
changes with explicit currency, year, cancellation and identity rules.
Record the rows selected and the executed sum separately to distinguish
selection from arithmetic. Include unseen positive and negative totals.

## Published data

Each disposable local site has two additional materialized datasets.
They are static snapshots derived from the verified synthetic sources.
They do not automatically refresh.

| Ledger | Dataset slug | Signed changes in whole USD | Control sum |
|---|---|---|---:|
| Cedar | `portalscope-cedar-amendments-2025-v1-1546` | +1200, −500, +650, −300 | 1,050 |
| Maple | `portalscope-maple-amendments-2025-v1-792` | −1300, +400, +150, −300, +100 | −950 |

On CKAN, open `/dataset/SLUG`. DKAN uses `/dataset/dataset-SLUG`.
Each row gives a transaction ID, contract ID, amendment date, currency
and signed change. The table retains changes before cancellation, including
Cedar T11 and Maple P12. Maple P03 and P23 fall outside 2025. No lifetime
amount, original award or portfolio total appears in the table.

[The projection](../tools/procurement_views.py) reconciles event identity
and rejects conflicting copies. A separate SQL query verifies each row
against the raw events. USD sums must match the hand-reconciled grading
keys. The nine real fixture amendments are all USD with no copied amendments.
Offline tests cover copies, conflicts, other currencies and date boundaries.
The live results cannot validate those extra cases.

## Protocol

- Both local portals, two frozen ledgers, Gemma 4 E2B and GPT-OSS 20B
  through local LM Studio. Three rounds yield 24 runs of 14 attempts.
  Each run uses a new revision for that ledger, portal and round, shared
  between the two models. Each model gets a distinct worker and run ID.
- Every run asks the raw physical row count and the same six business
  questions on raw and existing views. It repeats just the signed-change
  question on the dedicated annual table. The yearly and lifetime columns
  coexist in the contract snapshot. That view lacks transaction IDs.
  Keep the original instruction to count each transaction once in every arm.
- Use the same adapter API guidance, private numeric keys, 4,096 reply
  tokens, 350,000 run tokens, 200 portal requests and 1,200 seconds per
  run. No raw conversation tracing or aggregate tool. The two sites run
  in parallel. Model timing can reflect shared resources. Direct access
  was outside this follow-up, which isolates the calculation after guidance.
- [The schedule](../tools/procurement_rounds.py) rotates amendment tables
  across all three positions, shifts calculation blocks and reverses
  ordering across ledgers. Independent prompts do not share answer history.
  Repeated attempts on the same fixtures are correlated observations.
- Compare within site, ledger, model, round and question. A graded
  no-answer is unsuccessful. Exclude an ungraded amendment attempt's
  entire three-way comparison from matched scores. For other questions,
  require both grades. Keep all attempts for coverage and scheduled scores.
  A complete consistency series requires grades for all arms in all three
  rounds. Raw physical counts stay separate.
- The specialized selection uses the annual table for signed changes
  and the existing views for the other five tasks. Those five outcomes
  are shared between the two selections. The twelve saved workspace
  comparisons match models within one site, ledger and round. The index
  compares table choices within each model.
- The assigned table changes with the question. This study does not
  measure autonomous choice of the best dataset or performance without
  API instructions. One unclipped measured page covering the assigned
  table counts as full row delivery. Filtered replies can also suffice.

## Reproduce from the checkout

Use the environment and local CA from the [original benchmark](procurement.md).
The two development sites are already seeded. The annual snapshots raised
each catalogue from 31 to 33 datasets while preserving the first 15.
Only on other disposable local copies with the raw and existing views,
an exclusive maintenance window and empty import queues, run
`python -m tools.seed_procurement --create-local dkan --annual` and
`python -m tools.seed_procurement --create-local ckan --annual` once.
These create public synthetic datasets and are not transactional.

```sh
python -m unittest tests.test_procurement_annual tests.test_terminal.Terminal.test_per_template
python -m tools.run_procurement --annual
python -m tools.run_procurement --annual --run-local-models
python -m tools.procurement_annual_results
```

The preview checks both local sites and prepares the six ordered revisions
per site. The ordinary limit of five generated questions per template did
not cover all eight resources. The study uses a sample of 18 datasets and
`--per-template 20`. It requires a verified question source for every
target. Unrelated exclusions in general generation do not reduce the
selected cohort.

Only the third command authorizes inference. The separate stores live
in `private/observatory/procurement-annual-v1/{dkan,ckan}`. Reopening
the completed study verifies existing markers and reuses the results.
An orphaned worker or start receipt without a verified result blocks
automatic reuse. Preserve interrupted evidence and use a clean checkout
and fresh private store for a new independent run.

The last command reopens the trials, compares worker records and grading
keys, saves or verifies twelve HTML reports and writes a fresh dated folder
and ZIP under `dist`. The JSON records use public study labels, run IDs,
trial outcomes, delivery classifications, token and call counts and
failure categories. The reports exclude answer keys and model replies.

## Verification and review

- `Annual.test_projection` covers both control sums, signed event identity,
  date boundaries, pre-cancellation and copied changes, duplicate conflicts and
  a different currency. `Annual.test_collision` checks separation from
  the existing harvest plan and the CKAN payload.
- `Annual.test_design`, `test_matching` and `test_stability` check
  resource assignments, unchanged prompts and keys, rotation, missing
  or repeated rows, distinct worker IDs and all-arm grading.
  `Terminal.test_per_template` checks both local adapter fixtures,
  invalid bounds, default approvals, export, repeat and persisted settings.
- Independent plan review identified reuse, matching, seeding and
  coverage risks. The new experiment has dedicated workspaces and
  harvest names, exact matrix checks and synthetic edge cases.
- Stage security review received / reproduced / dropped · 2 / 2 / 0.
  Preflight checks all existing annual markers before a restart. A
  start receipt or worker without a verified post-check blocks reuse.
  `Annual.test_resume` reproduces a failed post-check and a bad late marker.
- Independent fresh audit received / reproduced / dropped · 2 / 2 / 0.
  `Annual.test_journeys` covers missing or mismatched journeys. The
  resume test checks orphaned workers even if the CA or application
  version changed the approval. The live runner started before
  the start-receipt refinement. The trial protocol was unchanged.
- All 2,027 tests passed. All 67 affected mutations were caught against
  `e61010c` after two stale mutation targets were updated. The installed
  wheel passed workspace, MCP, tasks, validation and question-limit
  preview checks. The full repository mutation run remains a pre-merge gate.
- Reopened both prior benchmarks without inference. All 320 original
  attempts and all 12 previous comparisons matched their saved exports.
- Rechecked eight resources and the original 15-dataset sample per
  site, verified all 336 attempts and reopened twelve saved comparisons
  without new inference. All 14 files matched the archive. Checked the
  seven tables and twelve links at 375 and 1,280 pixels in Chrome with
  reduced motion and opened a comparison by keyboard at each width.

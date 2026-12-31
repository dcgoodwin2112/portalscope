# Procurement and amendments

> Historical procedure. The launch commands below require the [0.13.0 checkout](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/procurement.md). See the [retained readers](../docs/cleanup-dependencies.md#retained-boundaries).

18 December 2026 · Driver: Codex · Local research study

## Question

Does the accuracy gain from API instructions extend beyond counting rows?
Keep the two local models, sites and fetch methods from the operator exercise.
Change the data and add six questions that require interpreting the ledger.
The prior repeat on grant row counts scored 3/16 direct and 16/16 guided.
It used repeated questions. Treat that as context, not a matched control.

## What was frozen before inference

Two invented ledgers use seven columns, whole currency units and ISO dates.
Both sites carry identical logical records. A row ID identifies a physical
record. A transaction ID identifies one event even when copied. A contract ID
joins awards, signed amendments, payments and cancellation. The calendar
year is 2025. Except for the row count, include only USD.

| Question | Rule | Cedar | Maple |
|---|---|---:|---:|
| Physical rows | All dates, currencies and copies | 19 | 26 |
| Awards | Original awards in the year, even if later cancelled | 3 | 5 |
| Active contracts | Include prior awards, remove cancellations through year-end | 4 | 4 |
| Net amendments | Signed changes during the year, even if later cancelled | 1,050 | −950 |
| Active value | Original awards plus all changes through year-end on active contracts | 27,900 | 23,350 |
| Payment count | Distinct payment transactions in the year | 5 | 6 |
| Cash paid | Sum those payments, retaining equal amounts and pre-cancellation payments | 6,500 | 8,300 |

Cedar includes a cancellation the day after year-end and separate payments
of equal amounts. The second ledger, Maple, was held back from the first
batches. It changes the order, adds a copied payment, includes a prior
amendment and reverses the sign of the annual net change. Both were authored
together. No prompt or reference changes were made between batches.

The [source](../tools/procurement.py) contains the exact data, questions
and hand-reconciled controls. An independent SQLite query over the CSV and
a Python event replay must both reproduce all 14 controls. Read the entire
native table and check the resource, schema, total and every cell before
and after each batch. These are **supplied** numeric workspace keys,
checked against the fixtures outside the workspace. The agent does not
receive the reference values. No raw conversation trace is requested.

## Protocol

- Gemma 4 E2B and GPT-OSS 20B through the local LM Studio endpoint. Two
  independent foreground stores run side by side, one job per store.
  Gemma goes first on Cedar, GPT-OSS first on Maple.
- One attempt per model, site, ledger, method and question, 112 in total.
  The workspace alternates method order across questions. Direct uses
  fetch. Guided adds PortalScope's platform-specific API instructions,
  including URL patterns, row limits and filtering syntax. There is no
  published portal guidance intervention or dedicated aggregate tool.
- Each 14-trial run allows 200 portal requests, 350,000 model tokens,
  1,200 seconds and 4,096 tokens per reply. Shared inference means elapsed
  time includes contention. No speed ranking is warranted.
- A first request is the first sent model fetch, excluding setup traffic.
  A measured page requires recognized target rows shown to the model.
  Full delivery requires a single unclipped page from offset zero with
  every physical row retained. Filters, projections and split pages can
  be useful too. Delivery alone does not prove correct interpretation.

## Reproduction from the checkout

Use the project environment with the checkout on the import path. The
local development targets are `https://oac-dkan.ddev.site` and
`https://localhost:8443`, pinned to loopback with the existing
`private/observatory/live-sites/local-ca.pem`. The benchmark uses the
two resources in a ten-dataset sample on each site. A different catalogue
may produce a different sample, in which case preparation stops.

```sh
python -m unittest tests.test_procurement
python -m tools.run_procurement
python -m tools.run_procurement --run-local-models
python -m tools.procurement_results
```

Both original sample runs flagged one `too-large` exclusion and were
marked incomplete for general question generation. Both ledgers contributed
generated questions on each site. All 28 selected site-specific answers
were checked separately, and all 112 planned attempts finished.

The first command is offline. The second reads the sites, prepares two
sets per site and previews all eight runs. Only the third authorizes
inference. Stable IDs recover the same runs. Completed entries must match
the preview, private keys, model, settings, source, trial set and counts.
For a new independent repetition use a separate checkout with its own
private directory and local CA. Preserve previous evidence.

The final command reopens the private stores in
`private/observatory/procurement-v1/{dkan,ckan}`, checks the pairs, saves
or verifies four workspace reports, and writes a fresh dated folder and ZIP
under `dist`. It needs no inference. Each report compares the two models
within each method. The index also compares methods. The JSON contains
only study labels, outcomes, delivery classes and first HTTP status.

### Initial fixture setup only

Both current sites are already seeded. For **empty fixture slots on
disposable local copies only**, the separate administrative commands are
`python -m tools.seed_procurement --create-local dkan` and
`python -m tools.seed_procurement --create-local ckan`. They create public
synthetic data. They assume the sibling oac-dkan DDEV project, idle
import queues, the oac-ckan-ckan-1 container and its doe organization.
Use an exclusive maintenance window. Creation is not transactional.
If interrupted, inspect the site before retrying. Regular runs never seed.

The first DKAN import rejected dataset UUIDs shared with dictionaries.
Separate dataset identifiers fixed the collision. The four dataset pages
returned HTTP 200 and both catalogues grew from 25 to 27 entries with
the original five-item sample unchanged.

## Findings on 18 December 2026

The guided gain transferred to a second domain. Across 56 matched
questions, 40 went from unsuccessful to correct, three stayed correct
and 13 remained unsuccessful. None went from correct to unsuccessful.
The two ledgers produced similar guided totals with different errors.

| Local portal and model | Direct correct | Guided correct |
|---|---:|---:|
| DKAN · Gemma 4 E2B | 0/14 | 10/14 |
| DKAN · GPT-OSS 20B | 0/14 | 10/14 |
| CKAN · Gemma 4 E2B | 0/14 | 11/14 |
| CKAN · GPT-OSS 20B | 3/14 | 12/14 |
| **All** | **3/56** | **43/56** |

| Measure | Direct | Guided | Guided Cedar | Guided Maple |
|---|---:|---:|---:|---:|
| Physical rows | 1/8 | 8/8 | 4/4 | 4/4 |
| New awards | 1/8 | 7/8 | 4/4 | 3/4 |
| Active contracts | 0/8 | 5/8 | 3/4 | 2/4 |
| Net amendments | 0/8 | 8/8 | 4/4 | 4/4 |
| Active value | 0/8 | 2/8 | 1/4 | 1/4 |
| Payment count | 0/8 | 5/8 | 1/4 | 4/4 |
| Cash paid | 1/8 | 8/8 | 4/4 | 4/4 |
| **Total** | **3/56** | **43/56** | **21/28** | **22/28** |

- **Access.** The first direct request returned 404 in 49/56 trials,
  200 in four and 302 in three. Guided requests started with 52 HTTP
  200s and four 400s. Two correct direct answers followed an initial
  404. A status code alone is insufficient evidence of data delivery.
- **Delivery.** Four direct trials and 55 guided trials showed measured
  target rows. 51 guided trials showed all rows at once. Of those,
  41 were correct, nine wrong and one unanswered.
- **Answers.** Direct had one wrong and 52 unanswered, including 50
  explicit declines. Guided had 11 wrong and two explicit declines.
  Guided ledger questions excluding the control scored 35/48.
- **Interpretation.** All eight guided value trials received every row.
  GPT-OSS on CKAN was correct on both ledgers. The other six answers
  were wrong. The records cannot establish which calculation step failed.
  The 8/8 cash totals and 5/8 payment counts came from separate trials.
  They do not establish that the same transactions were identified.
- **Scope.** The grant results and both procurement ledgers support
  supplying API instructions. This study tested PortalScope's adapter
  guidance. It does not measure a change to the native portals or a
  change in Codex or Claude Code operator behavior.

### Follow-up experiment

The [view comparison](procurement-views.md) implements the following design.

Keep the API instructions and model limits fixed. Pair the raw event
ledger with a view containing one row per contract, the original value,
net changes through the cutoff and cancellation status. Keep the final
portfolio total out of the view. Verify every row independently and
require the model to choose and sum active contracts. Keep the row
control and a deduplicated payment comparison. Repeat before ranking
models or platforms.

### Verification and independent reviews

- The [operator guide](../src/opendata_agent_check/workspace/guide.md)
  and skill cover serial foreground commands, lock recovery, skill
  fallback, preview consent, model registration and controlled output.
  `Terminal.test_compact` checks reason totals and unknown-reason masking.
- `Procurement.test_sql_oracle`, `test_events`, `test_wire_contract`,
  `test_private_keys` and `test_plan_only` cover reconciliation, data
  drift, malformed records, supplied keys and the inference boundary.
- Independent planning review informed the separate control, held-out
  ledger, private references and treatment of delivery.
- Security review received / reproduced / dropped · 5 / 5 / 0.
  `test_local_admin` checks remote Docker rejection and hidden collisions.
  The live DKAN preflight detected the existing fixture. `test_completed`,
  `test_stale_keys` and `test_wire_contract` reject incomplete or
  duplicate trials, changed answers and arrays masquerading as records.
- Fresh acceptance audit received / reproduced / dropped · 3 / 3 / 0.
  `test_export` covers non-overwriting output and score drift across dates.
  `test_delivery` checks clipped or unshown data and ignores unsent and
  setup requests. A rerender of all four comparisons matched saved HTML.
  A deliberately altered pair count in memory was rejected.
- Clean wheel checks passed for workspace, MCP, tasks and validation.
  Headless Chrome verified all four report links were present, keyboard
  access to the first comparison and no page overflow at 375 and 1280 px.
  All six ZIP entries matched the exported files. The archive omits
  prompts, answers, private keys and local endpoints.
- All 2,013 tests passed on a clean rerun. The changed mutation run
  caught ten cases. The focused pass caught all fourteen study cases,
  including the six later additions. These cover all sixteen distinct
  mutations affected relative to `6363959`. The repository-wide mutation
  gate remains open before merge.

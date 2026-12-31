# Do procurement gains transfer to unfamiliar data?

> Historical procedure. The launch commands below require the [0.13.0 checkout](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/procurement-transfer.md). See the [retained readers](../docs/cleanup-dependencies.md#retained-boundaries).

18 December 2026 · Driver Codex · Local DKAN and CKAN

## Findings

**The gain transferred to Birch and Willow.** With the clarified
operation, both models answered every business question correctly in
all three rounds on both sites. They also passed all 24 physical-row
checks. The original operation scored 293/312 on those same business
attempts. The clarified version corrected 19 misses and lost none,
a gain of 6.1 percentage points.

| Common graded attempts | Fetch | Full glossary only | Original operation | Clarified operation |
|---|---:|---:|---:|---:|
| Both ledgers | 198/298 (66.4%) | 191/298 (64.1%) | 283/298 (95.0%) | 298/298 (100%) |
| Gemma 4 E2B · DKAN | 50/74 | 51/74 | 67/74 | 74/74 |
| Gemma 4 E2B · CKAN | 55/69 | 51/69 | 62/69 | 69/69 |
| GPT-OSS 20B · DKAN | 47/77 | 42/77 | 77/77 | 77/77 |
| GPT-OSS 20B · CKAN | 46/78 | 47/78 | 77/78 | 78/78 |
| Round 1 | 64/96 | 65/96 | 89/96 | 96/96 |
| Round 2 | 68/104 | 68/104 | 100/104 | 104/104 |
| Round 3 | 66/98 | 58/98 | 94/98 | 98/98 |
| Birch | 92/151 | 85/151 | 142/151 | 151/151 |
| Willow | 106/147 | 106/147 | 141/147 | 147/147 |

These rows regroup the same sample. In the [earlier four-way study](procurement-scopes.md)
the corresponding rates were 76.5%, 71.3%, 96.4% and 99.3%. The
new ledgers proved harder for the fetch conditions. The magnitude of
the wording gain depends on the sample. The new data are synthetic
and the task definitions were familiar. No claim about a different
portal, domain or question wording follows from a perfect score here.

### Why the denominators differ

The 1,344 attempts include 96 separately scored row checks, all correct.
All 312 business attempts were graded in both execution conditions.
Fetch had four timeouts and five output limits. Full guidance alone
had two timeouts and four limit stops, including three output limits.
One matched cell was incomplete in both fetch conditions, excluding
14 distinct cells from the four-way comparison.

Of 104 model, portal, ledger, question and table combinations, 94 had
complete coverage across all three rounds in all four conditions.
The counts correct in all three rounds were 45 with fetch, 46 with
the glossary, 85 with the original operation and 94 with the clarified
operation.

### Where the gain came from

The original tool returned 334 calculations and the clarified one
returned 336, including physical-row checks. All 670 matched the
independent reference for the specific calculation requested. Both
fetch-only conditions recorded zero calculation requests.

Across all 312 business attempts per execution condition, 17 of the 19
original misses matched the result of counting or summing new awards
on year-end questions. Fourteen were values and three were counts.
On Willow, Gemma also returned the payment sum of 5,740 for amendments
of −2,050 on DKAN. GPT-OSS missed one CKAN award count without requesting
the operation. In the four-way matched subset Gemma chose the active
scope first on 30/44 year-end questions with the original descriptions
and 44/44 with the clarified descriptions. Its contract-snapshot
value score moved from 4/12 to 12/12.

For example, in the first DKAN round on Birch, Gemma used the contracts
view to answer the year-end value question. With the original tool it
requested the sum of new awards. That correctly returned $25,200 for B4
and B5. With clarified wording it requested the active year-end sum,
which included B1, B3, B4, B5 and B6 at their amended values. The correct
answer was $43,710. The error was choosing which contracts and amounts
to include. The arithmetic in both receipts checked out.

### Guidance and execution

The glossary alone reduced wrong numeric answers from 89 to 79 but
raised no-answers from 11 to 28. Explicit declines rose from 7 to 28.
The net result was 35 gains and 42 losses against fetch alone. On
the raw event tables accuracy fell from 67/134 to 53/134. On the
contract and payment views it rose from 113/140 to 120/140. The annual
view held at 18/24. These different patterns motivated a separate
full-versus-brief glossary study on fresh attempts.

Offering execution with the same rules gained 107 correct answers on
298 common attempts, or 35.9 percentage points. The matched token
totals were 1,473,274 with fetch, 1,786,295 with full guidance alone,
668,917 with the original tool and 672,726 with the clarified tool.
These totals describe this local workload. They do not establish
latency or hosting costs for a production deployment.

## What changed

We froze the [original comparison](procurement-scopes.md) questions,
operation descriptions, allowed scopes, scoring and inference limits.
Two new synthetic ledgers change the answer values, contract histories,
event order and distribution of repeated rows. The questions already
describe the business rules. The glossary maps those rules to scopes.

| Independent control | Birch | Willow |
|---|---:|---:|
| Physical rows | 27 | 31 |
| New USD awards in 2025 | 2 | 6 |
| Active USD contracts at year end | 5 | 3 |
| Signed 2025 USD amendments | +1,185 | −2,050 |
| Active USD value at year end | 43,710 | 26,325 |
| Distinct USD payments in 2025 | 7 | 4 |
| Cash paid in USD in 2025 | 4,150 | 5,740 |

Birch includes older contracts that remain active, a cancellation just
after the cutoff, a last-day award and a copied positive change. Willow
includes a large prior-year write-down, a copied award, a cancellation
on December 31 and an award in the following year. Both contain changes
and payments before cancellation, exact copies, equal payments with
different IDs, and foreign currency events. Neither ledger has equal
totals across different allowed raw calculations.

The source records are in [the fixture definitions](../tools/procurement.py).
Hand totals, a chronological replay and SQLite projections check the
answers independently. Each site has one raw ledger and three derived
tables per case. Both catalogues grew from 33 to 41 datasets without
altering their default first 20 selections. A separate seed selects all
eight new tables in an 18-dataset sample. The runner verifies the table
bindings, numeric references and recorded prompts. PortalScope checks
each full source against a pinned local identity and normalized hash
before calculating. The operations execute in PortalScope over site data.

## Design

Two models (Gemma 4 E2B and GPT-OSS 20B) × two local portals × two new
ledgers × three rounds × four conditions give 96 independent jobs.
Each job contains 13 business attempts and one physical-row check.
Both sites run the same question order concurrently. For each model,
each pair of conditions runs together twice, once first and once second.
Every condition starts first three times per model. This refines the
earlier study's overall balancing. Within a ledger and model, order
can still differ systematically. For example, Gemma ran the original
tool second on Birch and first on Willow. GPT-OSS reversed that order.
Avoid attributing differences in those subgroups to the ledger alone. The four conditions are fetch alone,
a glossary on fetch, the original verified tool and the verified tool
with that same glossary. All receive the same adapter API instructions.
The glossary-only and both execution conditions check the assigned
tables at setup. Fetch alone skips that verification. Only execution
allows a model to request a verified count or signed sum.

One attempt per question and job, 4,096 reply tokens, 350,000 run tokens,
200 portal requests, 1,200 seconds, no raw traces. The two execution
conditions retain the option to fetch. The study compares all scheduled
conditions, including unused tools. Each matched cell fixes ledger, model,
portal, round, question and representation. No-answers count as misses.
Provider errors and exhausted limits are excluded from the shared graded
cohort and reported separately. Repeatability requires complete grading
on every condition across all three rounds for the same question.
The earlier and new studies use different ledgers. Their overall rates
are descriptive comparisons across samples.

## Reproduce locally

The two local sites have already been seeded. Only for matching disposable
development fixtures with empty slots and import queues, use
`python -m tools.seed_procurement --create-local dkan --transfer` or
the corresponding `ckan` command once. These create public synthetic
test resources. Creation is additive and nontransactional. Inspect
partial creations before retrying. The study requires registered dataset
and resource IDs. A separately seeded CKAN site can generate different
UUIDs, which must be independently verified before updating the pins.

Use the [local environment](procurement.md) and the same LM Studio models.
For the workspace, use **Sampling options** or the CLI flags
`--sample 18 --sample-seed 1 --per-template 20`. The seed selects and
ranks candidates. The study pins the chosen questions and original wording.

```sh
python -m tools.run_procurement_scopes --transfer
python -m tools.run_procurement_scopes --transfer --run-local-models
python -m tools.procurement_scope_results --transfer
```

The first command prepares and previews the 96 jobs. Only the second
command runs inference. Successful batches require a matching approval,
completed worker and post-run verification receipt. Preserve the four
stores under `private/observatory/procurement-transfer-v1`. The final
command audits the workers, rechecks receipts against the independent
projections and produces a static index, redacted trial data and 48
local model comparisons under `dist`. Omit `--transfer` to use the
original study with its own stores and schedule.

## Checks and review

- Plan review received / reproduced / dropped · 3 / 3 / 0. Preserved
  both catalogue samples, bound each root to its intended treatment
  and balanced the schedule within models. See `Transfer.test_schedule`,
  `test_assignments`, `test_inventory` and `Procurement.test_sql_oracle`.
- Seed and execution security · 2 / 2 / 0. Verified every stored row
  before inference and carried the sample seed into the trial file.
  Second audit · 1 / 1 / 0. A missing nondefault seed in restored
  settings now fails closed. See `Terminal.test_sampling`.
- Acceptance walkthrough · 2 / 2 / 0. Added the specific model and
  ledger caveat, plus a breakdown of incomplete attempts by cause.
  `Transfer.test_report` checks incomplete triplets and the report.
- All 2,051 tests passed. The initial full mutation run detected
  3,314/3,314. The affected rerun detected 100/100 including the
  additional incomplete-attempt breakdown. The installed wheel passed
  workspace, task, MCP and validation smoke tests. Verified saved
  sampling options and plan export at desktop and phone widths with
  keyboard operation and reduced motion.
- Reopened the previous 96 jobs and 48 saved comparisons without new
  inference. The prior report reproduced exactly. Checked the transfer
  ZIP against all 50 files and opened the static report at 375 and
  1,280 pixels, including keyboard navigation to a model comparison.
- Replayed the 96 new jobs, all 1,344 attempts and 48 comparisons.
  Both live inventories, old and new table identities, normalized
  contents and study assignments matched the saved evidence.

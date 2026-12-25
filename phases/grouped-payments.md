# Grouped payment facts and one formatting retry

19 December 2026 · Driver Codex · Local DKAN and CKAN

## Findings

Agents returned the right counts in valid JSON in **49 of 64** grouped
attempts with the added operations and one retry, up from **25 of 64**
on the first reply. All 49 agents that received the intended grouped
calculation eventually succeeded. The retry used no additional portal
reads. Most of the improvement came from removing Markdown around
already correct results.

### All scheduled grouped attempts

Each row covers 16 starts per menu. The ordinary column counts correct,
valid first answers with the original menu. Arrows compare the first
and final submissions with the added operations. Every valid JSON
answer in that condition happened to contain the correct counts.

| Model and site | Ordinary | Correct counts | Valid JSON | Correct and valid | Received result |
|---|---:|---:|---:|---:|---:|
| Gemma · DKAN | 1 | 13 → 14 | 3 → 14 | 3 → 14 | 14 |
| Gemma · CKAN | 1 | 10 → 10 | 3 → 10 | 3 → 10 | 10 |
| GPT-OSS · DKAN | 3 | 10 → 13 | 10 → 13 | 10 → 13 | 13 |
| GPT-OSS · CKAN | 7 | 9 → 12 | 9 → 12 | 9 → 12 | 12 |
| **Total of 64** | **12** | **42 → 49** | **25 → 49** | **25 → 49** | **49** |

- **Gemma** supplied correct numbers inside code fences 17 times. All
  17 became valid JSON with unchanged counts. One empty reply also
  became correct. **GPT-OSS** produced six invalid objects that became
  correct. Those seven original answers had unknown facts. We observed
  no conversion of a verifiably wrong pair into a right one.
- All 24 eligible requests were sent. They used 31,967 measured tokens,
  27.1 seconds summed across trials and zero additional tool calls.
  No correct counts were lost. A second submission and a format reminder
  were offered together, so this run cannot isolate the effect of the
  reminder wording from the opportunity to answer again.
- The ordinary menu produced 12 right pairs, nine wrong, 39 unknown
  and four incomplete. Of 17 valid objects, five were wrong. With the
  added operations, 42 pairs were right initially, zero were verifiably
  wrong, 19 were unknown and three were incomplete. After the retry,
  12 remained unknown. Provider errors and limits stay visible in
  coverage and never count as factual mistakes.

### Comparing the same cases

The report leads with the **57 matched grouped cases** where both
menus returned grades. Seven pairs were incomplete due to six malformed
provider responses and one tool-call limit, all on GPT-OSS. The ordinary
menu produced 11 correct, valid answers (nine supported), compared with
24 initially and 46 finally with the added operations (all supported).
There were 36 gains and one loss, on GPT-OSS with Linden on DKAN in
round four. The model stopped at the catalogue in that condition.

| Ledger | Matched | Ordinary correct JSON | Added correct counts | Added correct JSON |
|---|---:|---:|---:|---:|
| Birch | 16 | 2 | 11 → 12 | 7 → 12 |
| Willow | 11 | 2 | 7 → 8 | 3 → 8 |
| Alder | 14 | 2 | 8 → 11 | 3 → 11 |
| Linden | 16 | 5 | 15 → 15 | 11 → 15 |
| **All** | **57** | **11** | **41 → 46** | **24 → 46** |

On the two new unequal ledgers, correct JSON rose from 14 to 26 of
30 matched cases after the reminder. The ordinary menu scored 7 of 30.
On the distinct-contract control the ordinary menu scored 12 of 60
matched cases and the added operations scored 52 of 60, without retries.
Across all 64 scheduled controls per menu those scores were 13 and 55.
Three tool limits and one provider error prevented four control matches.

### Next experiment

Twelve of the 15 remaining grouped misses with the added operations
stopped after reading the catalogue alone. Nine declined and three
returned invalid objects. The other three reached the right dataset
and encountered a malformed provider response before execution.
Compare links alone with links plus verified dataset titles and short
descriptions. Hold order, operations and recovery fixed. Track opening
the right dataset, receipt delivery and first and final answers. Keep
provider failures separate. A second comparison could move the explicit
no-code-fences instruction into the first request to reduce retry cost.

## Plan before execution

- Keep Birch and Willow and add two synthetic ledgers with unequal halves
  in opposite directions. Use separate raw and payment resources on both
  local sites. Only create missing collections with collision checks,
  preserve previous samples and studies, and verify bindings and complete
  content against pinned fixtures before model access.
- Repeat the payment comparison over all four ledgers. Four rounds on two
  portals, two models, two menus and two questions give 256 independent
  starts. Retain the distinct-contract question as a scalar control.
  Compare the ordinary menu with two additional PortalScope operations.
  Use one bounded reader. Keep the initial request identical per pair.
- Preserve the first submission. Separate exact JSON compliance from
  unambiguous factual agreement using the shared grouped checker. Count
  unassessable replies separately. Attempt one tool-free correction after
  a delivered grouped calculation and noncompliant reply, excluding
  declines, incomplete runs and exhausted budgets. Do not use the expected
  answer, correct source or facts to decide. Keep history and evidence
  fixed. Measure request cost, grade changes and failures.
- Verify SQL totals and receipt selection independently. Test both
  platforms, old archive replay, prompt parity, no tool calls or
  answer feedback on retry, bounded grading, incomplete trials, export
  privacy and static report layouts. Run integrated checks and review.

## Method

This follow-up to the [payment study](procurement-receipts.md) repeats
the same two business questions with Gemma 4 E2B and GPT-OSS 20B on
local DKAN and CKAN. Each first request gives one question, one portal
URL and a single read tool. The model follows links from a bounded
catalogue of 20 synthetic resources. All calculations run in PortalScope.
The reader checks the complete registered source on every calculation.
Eight historical Birch and Willow resources still supply verified native
metadata. For Alder and Linden the reader supplies a payment menu on
both the raw ledger and the payment view. It includes transaction count
and cash sum. The extended condition adds the same two PortalScope
operations on every study ledger. The eight Cedar and Maple resources
remain distractors with rows only.

### Data and controls

Each distinct payment transaction ID counts once, including payments
before cancellation. Keep only USD payments dated January 1 through
December 31, 2025. Use the payment date, with H1 ending June 30 and H2
starting July 1. Count paid contracts by distinct contract ID on these
same transactions. The new ledgers include copied records, equal payment
amounts, payments before cancellation, other currencies, adjacent years
and both sides of the midyear boundary. SQL on the source ledger checks
transaction membership, half-year counts, paid contracts and cash sums.

| Ledger | H1 | H2 | Transactions | Paid contracts |
|---|---:|---:|---:|---:|
| Birch | 3 | 4 | 7 | 5 |
| Willow | 2 | 2 | 4 | 4 |
| Alder | 6 | 2 | 8 | 4 |
| Linden | 1 | 5 | 6 | 3 |

Willow can hide a swap or a coincidental count. Report the new ledgers
separately. The larger catalogue and different payment menus on new
resources make direct causal comparisons with the previous run unsafe.
The cleanest comparison uses the same conversation before and after
the reminder, alongside menu pairs from this run.

### What counts as correct

- **Facts** use the shared grouped-answer checker. A complete object,
  fenced or answer-prefixed object, labeled pair or ordered two-count
  vector can establish factual agreement. Unreadable, masked, ambiguous,
  missing and declined replies have unknown facts. No partial credit.
- **Formatting** requires a single JSON object with exactly H1 and H2
  in either order, each a nonnegative integer below one trillion.
  Duplicate or extra keys, strings and booleans fail. A valid object can
  still contain wrong numbers.
- **Strict success** requires both. A supported success also requires
  suitable source rows or the intended calculation on the right ledger
  to have reached the model. Evidence availability does not prove use.
  The distinct-contract control keeps its numeric answer line and has
  no retry.

### One more opportunity

After any delivered half-year calculation, a noncompliant final answer
can trigger one reminder. Even an empty reply can qualify. Explicit
declines, masked or oversized responses, valid objects (including wrong
ones), provider errors, limits and known exhausted budgets do not.
The trigger does not consult the correct ledger or expected answer.
An agent that never received a grouped result gets no retry.

The second request appends a fixed JSON reminder to the same question
and tool history. It omits the agent's previous answer and all tool
definitions. The reader rejects any proposed call. No additional portal
query or key is supplied. This measures a second submission from the
same evidence. A new correct answer cannot establish that the previous
one contained the correct facts. The original limits remain shared
across both stages (8 tool calls, 12 turns, 100,000 tokens and 360
seconds, with 4,096 tokens and 120 seconds per reply).

Four rounds × two portals × two models × four ledgers × two menus ×
two questions give 256 independent starts. Menu order rotates. Matches
fix round, portal, model, ledger and question. Matched scores require
a grade before and after in both menus. Retain all assigned starts in
coverage, including errors and exhausted limits. Missing or declined
answers count as misses. Carry the first score forward when no retry
occurs. Repeated observations on these same ledgers are correlated.

## Run and replay

The two local fixtures already have the four additional tables each.
The creation command is for an unseeded matching local development
fixture only. Use `python -m tools.seed_procurement --create-local dkan --grouped`
or the equivalent with `ckan`. It rejects collisions and checks the
existing 20-dataset default and 18-dataset transfer samples. Generated
IDs on a different site require independent verification and new pins.
The tables remain on the local sites. No earlier resources were replaced.

From the checkout, the first command after setting the environment
validates both sites and saved records. Only the second starts inference.
The final command works offline.

```sh
export PYTHONPATH=src:.
python -m tools.run_grouped_payments
python -m tools.run_grouped_payments --run-local-models
python -m tools.grouped_payment_results
```

The runner resumes verified trials under
`private/observatory/grouped-payments-v1`. This store is separate
from all earlier studies. The public export under `dist` contains
an index, four journey pages, sanitized grades and a ZIP. It omits
model prose, submitted numbers, calculation values, request content
and private resource IDs. The installed workspace is unchanged.

## Verification and review

All 18 new tests are in `tests/test_grouped_payments.py`. Review counts
are received / reproduced / dropped.

- Plan and threat review · 3 / 3 / 0. Isolate the catalogue and protocol,
  preserve the initial grade and remove tools while sharing the budget.
  See `test_schedule`, `test_sources`, `test_grades` and `test_recovery`.
- Fixture security · 1 / 1 / 0. Reject additions that could truncate the
  catalogue before writing. Check prior samples and SQL totals with
  `test_samples`, `test_ledgers` and `test_oracle`.
- Model security · 3 / 3 / 0. Exclude exhausted budgets, bind visible
  menus and source content, and validate history growth. See
  `test_exhausted`, `test_binding`, `test_row_drift` and `test_cost`.
- Independent audit · 1 / 1 / 0. Reconstruct page lengths and bound
  both per-request and cumulative costs. See `test_per_turn`, `test_cost`
  and `test_tamper`. Checked 288 synthetic routes.
- Acceptance · 2 / 2 / 0. Exclude blocked attempts from lost facts and
  reject hidden whitespace as a retry trigger. See `test_blocked`,
  `test_scores` and `test_eligibility`. The source-independent trigger
  and sanitized output have `test_wrong_ledger` and `test_export`.
- The running process used the original whitespace-only definition of
  empty. The final implementation limits it to JSON whitespace. Raw
  text is discarded, so the two empty replies cannot be distinguished
  further. One triggered recovery. Withholding that recovery would
  leave 48/64 correct JSON answers and all 17 fence repairs intact.
- Revalidated both local inventories, native manifests and additional
  resources. Independently checked 256 unique starts, paired initial
  requests, selected transaction IDs, all 182 receipts, first and final
  grades and unchanged evidence across retries. Usage was 1,176,962
  measured tokens and zero estimated.
- Checked the six offline files byte for byte against the ZIP and replay,
  scanned for private fields, recounted the public grades and verified
  all nine links. Tested reduced motion and keyboard navigation at
  375, 1,280 and 1,920 pixels. Three earlier archives replayed unchanged
  (504, 672 and 512 trials).
- 2,125 tests passed. The installed wheel passed workspace, MCP, task
  and validation checks.
- All 3,457 registered mutations were detected. The affected run
  detected 95/95 and a focused pass detected all 36 new mutations
  with the final per-request regression test.

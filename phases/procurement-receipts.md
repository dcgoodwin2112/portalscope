# Can agents interpret verified totals and select more complex operations?

18 December 2026 · Driver Codex · Local DKAN and CKAN

## Findings

**The clearer receipt helped GPT-OSS interpret the number it received.**
On scheduled amendment attempts, it received the intended signed sum
25 times under each receipt style. With the original receipt it reported
the right number 13 of those times. With the explicit signed net receipt
it reported all 25 correctly. This is a comparison of delivered results,
which can occur on different trials. The full scheduled and matched
comparisons below retain misses before delivery.

| Amendments, both retry policies pooled | Original receipt | Signed net receipt |
|---|---:|---:|
| Gemma 4 E2B · DKAN | 16/16 | 15/16 |
| Gemma 4 E2B · CKAN | 16/16 | 16/16 |
| GPT-OSS 20B · DKAN | 9/16 | 13/16 |
| GPT-OSS 20B · CKAN | 4/16 | 12/16 |
| All scheduled | 45/64 | 56/64 |
| Matched across all four conditions | 43/52 | 47/52 |
| Matched GPT-OSS only | 11/20 | 16/20 |

Before retries both receipt styles had 39/64 correct amendment answers.
After a stall, the original receipt yielded six correct amendment
answers in 16 retries and the signed net receipt yielded 17 in 17.
All six incorrect numbers in the original receipt condition came from
GPT-OSS. Four times it returned zero after receiving the same total
twice. Twice it reported −$24,015 after seeing both the $1,185 net
change and $25,200 in awards. These observations cannot reveal the
model's reasoning. There were no wrong numbers with the signed receipt,
though six attempts lacked usable answers and two were incomplete.
The original condition had six unusable answers and seven incomplete
attempts. Gemma was already near ceiling and lost one answer.

### Was the targeted retry better?

All 50 retries followed missing answers and delivered the intended
calculation. GPT-OSS triggered 49. One Gemma attempt recovered with
the targeted reminder. Among the 50 stalls, the targeted prompt
yielded 22/26 correct answers and the generic prompt 18/24. Each
had one incomplete retry. The targeted retries added 75 requests,
49 tool attempts and 87,730 measured tokens. Generic retries added
72 requests, 48 tool attempts and 82,351 measured tokens.

| Matched questions | Cases | Original + generic | Signed + generic | Original + targeted | Signed + targeted |
|---|---:|---:|---:|---:|---:|
| All | 84/96 | 76 → 79 | 70 → 80 | 72 → 79 | 70 → 82 |
| Net amendments | 26/32 | 19 → 22 | 17 → 22 | 19 → 21 | 18 → 25 |
| Year-end value | 29/32 | 28 → 28 | 28 → 29 | 28 → 29 | 25 → 28 |
| Cash paid | 29/32 | 29 → 29 | 25 → 29 | 25 → 29 | 27 → 29 |
| Gemma · DKAN | 24/24 | 24 → 24 | 24 → 24 | 24 → 24 | 23 → 23 |
| Gemma · CKAN | 24/24 | 23 → 23 | 24 → 24 | 24 → 24 | 22 → 23 |
| GPT-OSS · DKAN | 18/24 | 14 → 16 | 10 → 15 | 10 → 14 | 12 → 18 |
| GPT-OSS · CKAN | 18/24 | 15 → 16 | 12 → 17 | 14 → 17 | 13 → 18 |

Rows regroup the same matched cases. Pooling receipt styles, targeted
finished at 161/168 versus 159/168 for generic (seven gains and five
losses). On all scheduled starts it was 177/192 versus 172/192. The
stalls came from independent conversations, not identical histories.
Both prompts helped. The small matched difference leaves the specific
advantage of targeting uncertain.

Across all three questions, final counts in table order were 84, 88,
84 and 93 of 96 scheduled starts. Fourteen malformed provider replies
and one tool-call limit affected 12 cases. All 349 correct final
answers had qualifying evidence. The signed wording reached a model
on 56 amendment starts, one year-end value start and no cash paid
starts. The original amendment receipt appeared on 57 amendment starts
and one year-end value start. The two controls therefore mainly measure
retry behavior and run variability.

### Distinct counts improved much more than grouped answers

| Matched cases | Matched / scheduled | Existing menu | With payment operations |
|---|---:|---:|---:|
| Both questions | 61/64 | 17 | 38 |
| Distinct paid contracts | 31/32 | 7 | 26 |
| Payment counts by half-year | 30/32 | 10 | 12 |
| Gemma · DKAN | 16/16 | 2 | 9 |
| Gemma · CKAN | 16/16 | 4 | 12 |
| GPT-OSS · DKAN | 15/16 | 5 | 9 |
| GPT-OSS · CKAN | 14/16 | 6 | 8 |

The extended menu gained 27 correct answers and lost six. Across all
64 attempts per condition there were 17 versus 38 correct, with 13
versus 38 supported by qualifying evidence. Two malformed responses
and one tool limit in the existing condition explain the three excluded
pairs. Four existing-menu successes were Gemma on Willow after receiving
only a transaction count. That total alone cannot establish the number
of contracts or how the transactions split across halves.

With the additional operations, 26 of 32 distinct-count attempts
received the intended result. All 26 produced the correct answer.
For the grouped question, 25 of 32 received the intended result.
Only 12 returned the correct JSON. The other 13 ended without a
usable answer, four for Gemma and nine for GPT-OSS. Both models
returned six correct grouped answers apiece. We cannot tell whether
an unusable reply contained the right numbers from these saved grades.
This study required strict JSON and deliberately offered no retry.

The overall gain varied by round. Existing versus extended counts were
3 versus 11, 3 versus 10, 3 versus 9, and 8 versus 8 on matched pairs.
The last round's tie and the small, repeated sample warrant caution.

### Next decision

Keep the signed net receipt and distinct-count operation available for
further testing. Use the next run to separate grouped facts from JSON
compliance, then compare one tool-free format retry on identical evidence.
Include ledgers with unequal halves and different contract and transaction
counts. Track missing replies and provider errors separately. Prioritize
this before expanding the operation catalogue or choosing a retry default.

## Design before execution

- Run a fresh 2 × 2 comparison with Gemma 4 E2B and GPT-OSS 20B on
  each portal and ledger. Four rounds of amendments, year-end active
  value and cash paid give 384 starts. Use published menus in every
  condition. Compare original receipts with an explicit signed net
  amendment sum and an equivalence label across views. No question
  or grading feedback enters the receipt. Keep the other sums unchanged.
- Independently assign generic or targeted continuation before each
  conversation. Use the same menu-without-data trigger, existing limits
  and tools, at most once. Disable the unrelated formatting reminder.
  Compare matched assignments, all attempts, eligible rates, actual
  continuation gains, failures and incremental cost. These are fresh
  conversations, so eligible subsets may differ. Do not infer a paired
  retry effect from unmatched stalls.
- Separately run two payment questions on the same ledgers and portals,
  four rounds with and without two projected PortalScope operations
  (128 starts). Count distinct paid contracts and count payments by
  half-year. Keep groups exact, date boundaries inclusive, USD only,
  copies deduplicated by transaction ID, cancelled contracts included
  and missing required fields rejected. Use independently checked
  reference answers. Keep the existing site metadata and data intact.
- Preserve the registered browser, model identity, link and publication
  checks. Never send a key or private answer to a model or export.
  Validate immutable treatment identity, receipts and all trial counters
  on replay. Isolate both experiments from archived studies.
- Check offline fixtures, adverse histories, protocol parity and prior
  archive reproduction. Recheck live inventories and verify matched
  counts and receipts independently. Export a portable HTML report
  and public records. Review the full diff, run tests, mutation checks
  and installed package checks.

## Method and local operation

All starts use a fresh conversation with the local Gemma 4 E2B or
GPT-OSS 20B, a portal URL, a question and one generic reader. The
reader requires a previously delivered link. It verifies the published
profile on all eight Birch and Willow resources on each portal and
the complete pinned table before execution. All calculations run in
PortalScope. No publication changes are required. The eight Cedar and
Maple distractors still have rows only. See the [publication protocol](procurement-native.md).

### Receipt and retry conditions

The four combinations run in rotated order. For a fixed question,
model, portal and ledger, each combination occupies each of the four
positions once across four rounds. The first request is identical
within a comparison. The signed net receipt adds a ledger-specific
measure name and states that the result includes both increases and
decreases and is equivalent across the three views of the same ledger.
The message is attached to **every** amendment sum in that condition,
regardless of the question. Other operations use the original receipt.

A model that finishes after seeing any operation menu without reading
any rows or calculation may continue once. Selection is independent of
its answer's grade. The targeted reminder mentions the missing read
and suggests following a relevant link. The generic reminder asks for
another attempt. The reader preserves the question and tool evidence,
omits the previous free-form response and shares the original budget
across both attempts. No additional formatting retry is allowed.
The limits are eight tool calls, 12 turns, 100,000 tokens and 360 seconds,
with 4,096 response tokens and 120 seconds per model request.

### Payment operations

The payment study compares the same existing published menu against
that menu with two extra choices supplied by PortalScope. These are
available only on original ledgers and payment views for the two study
ledgers. The model receives both choices regardless of its question.
One returns the distinct contract count. The other returns **both**
transaction counts with keys H1 and H2. The grouped grade requires
a single JSON object with those two keys and nonnegative integer
values. Key order is irrelevant. Extra or duplicate keys, booleans,
prose and incomplete answers fail the format check. Neither condition
offers a retry.

Both queries cover USD payments from January 1 through December 31,
2025. Each transaction ID counts once, including before cancellation.
The second half starts July 1. Amounts do not identify transactions.
The registered sources reject unexpected content, including missing
identifiers or dates. Each result and its complete set of contributing
transaction IDs must match a second calculation on the frozen payments
projection. The totals also match the following hand checks.

| Ledger | Paid contracts | First half | Second half | Transactions |
|---|---:|---:|---:|---:|
| Birch | 5 | 3 | 4 | 7 |
| Willow | 4 | 2 | 2 | 4 |

A correct number can arise from the wrong operation. In particular the
Willow payment count equals the number of paid contracts, and Birch
has as many year-end active contracts as paid contracts. Both equal
halves on Willow also make a swap invisible. Report exact operation
use and qualifying row delivery separately from numerical accuracy.
A supported answer has matching evidence available. The trace cannot
establish whether the model used that evidence.

### Replay and interpretation

Within each study a match fixes model, site, ledger, question and round.
Keep every assigned attempt in coverage. For matched accuracy require
a grade at both stages in every condition, carrying the first grade
forward when there is no retry. Wrong and missing answers are misses.
A provider failure or exhausted limit is incomplete. These repeated
observations on two local synthetic ledgers do not establish generalized
effects on other portals. The bounded catalogue reader understands the
published profile. It does not test unrestricted web navigation.

The checkout commands below require the published fixtures for preview
and the registered LM Studio models for inference. Only the commands
with the model flag start trials. They resume validated files in
`private/observatory/procurement-receipts-v2`. The final command uses
the saved records offline and writes a local report directory and ZIP
under `dist`. The public records omit raw answers, keys, calculation
values, selected identifiers, private trace IDs and portal URLs.

```sh
export PYTHONPATH=src:.
python -m tools.run_procurement_receipts
python -m tools.run_payment_discovery
python -m tools.run_procurement_receipts --run-local-models
python -m tools.run_payment_discovery --run-local-models
python -m tools.procurement_receipt_results
```

We stopped the first pilot after 68 saved starts when review found that
a label could change without invalidating an unexposed treatment. The
fresh matrix binds each trial ID and assignment to its protocol, logs
the rendered calculation fingerprint and keeps per-request accounting.
No pilot observation contributes to this comparison.

## Verification and review

Review counts are received / reproduced / dropped. All new tests are
in `tests/test_procurement_receipts.py`.

- Plan and threat review · 6 / 6 / 0. Preserve prior browser fingerprints,
  withhold keys from exports, distinguish coincidental answers from
  evidence, enforce grouped grading, and check link eligibility and
  refusal counts after continuation. See `test_links`, `test_calendar`,
  `test_replay`, `test_grade`, `test_match` and `test_menu`.
- Receipt security · 2 / 2 / 0. Reject impossible reservations, missing
  requests and false terminal states. See `test_budget`, `test_replay`
  and `test_variants`. The schedule test caught an initial rotation
  error before model runs. See `test_slots`.
- Payment and export security · 2 / 2 / 0. Bind the treatment including
  round and trial ID, and track actual usage per reservation. Reject
  claims of calls with no model reply. See `test_binding`, `test_schedule`
  and `test_boundary`.
- Independent audit · 3 / 3 / 0. Validate blocked and sent attempts,
  bound reported usage and verify the actual payment menu against the
  independent expected projection. See `test_meter` and `test_menu`.
- Acceptance · 3 / 3 / 0. Check initial and retry reservation sizes
  and elapsed time at retry. Separate receipt exposure from assigned
  variant and question-specific evidence in the report. See
  `test_reservations` and `test_summary`.
- 2,107 tests passed. The offline wheel passed workspace, MCP, task
  and validation smoke checks. Replayed both earlier discovery archives
  (504 and 672 trials) byte for byte.
- Rechecked all 16 published manifests and both sites after the runs.
  Verified 512 unique starts, comparable initial requests, 610 native
  metadata reads and 456 calculation receipts. Cross-checked all 51
  new payment receipts with SQL over the original ledgers and all 405
  other receipts against the reference projection. Total measured usage
  was 2,261,461 tokens with zero estimated tokens.
- Independently recounted the public trial grades, checked the six
  exported files against the ZIP and offline replay, scanned for
  private fields and verified all nine links. Tested keyboard access
  and layout at 375, 1,280 and 1,920 pixels with reduced motion.
- On 19 December the full mutation run finished with 3,413/3,413
  detected. The affected rerun detected 70/70 after final audit changes,
  including all eight additional mutations.

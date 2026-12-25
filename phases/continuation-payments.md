# Neutral continuation on unfamiliar procurement ledgers

Driver: Codex. December 19, 2026. Full review. One integrated stage.

## Outcome

**One neutral continuation improved evidence discovery in this
benchmark.** The model received verified evidence and returned correct
JSON in 215/256 control trials (84.0%) and 239/256 continuation trials
(93.4%). This is a gain of 24 answers, or 9.4 percentage points.
All four model and portal combinations improved. The main change was
getting to the target operation. Selection moved little when the same
link was available to both conversations.

The local workspace completed run `64b4d41061356137` in 17 minutes
3 seconds. All 512 starts count, including incomplete replies.
Every selected target calculation was delivered. All 454 deliveries
ended with correct counts in valid JSON. No trial used source rows or
chose a competing calculation. In this particular run evidence,
selection and final correct JSON therefore have the same numerator.

| Model and portal | Evidence without → with, out of 64 | Target offered without → with | Selection when both saw the link | Evidence after a follow-up |
|---|---:|---:|---:|---:|
| Gemma 4 E2B on DKAN | 58 → 62 | 59 → 62 | 56 → 57 of 57 | 12/14 |
| Gemma 4 E2B on CKAN | 51 → 63 | 52 → 64 | 51 → 52 of 52 | 6/7 |
| GPT-OSS 20B on DKAN | 54 → 57 | 61 → 64 | 54 → 54 of 61 | 4/4 |
| GPT-OSS 20B on CKAN | 52 → 57 | 59 → 64 | 52 → 53 of 59 | 7/8 |
| All | 215 → 239 of 256 | 231 → 254 | 213 → 216 of 229 | 29/33 |

### Where the gain came from

- Across 256 separate pairs, evidence improved in 34 and declined in
  10. In 229 pairs both conversations saw the link. Selection improved
  in 11 and declined in eight, a net gain of three. The other 27 pairs
  accounted for the remaining 21 net gains. The both-offered comparison
  conditions on a step that the intervention can itself affect.
- The control had 35 early answers. The continuation arm had 33.
  All 33 received a follow-up. Of those, 15/19 recovered from the
  catalogue and 14/14 recovered after seeing a dataset. No initially
  correct answer was lost. Within the continuation arm 210 starts got
  evidence without needing the prompt and another 29 reached it after
  the prompt. The between-arm gain is smaller because the control
  independently succeeded 215 times.
- Before any format retry, 195 control and 221 continuation trials
  had correct JSON. The tool-free retry recovered all 20 and 18
  attempts respectively. One of the 29 continuation successes also
  needed that retry. In round four on CKAN, Gemma initially declined
  the Oak question after seeing titles. The follow-up led to the menu
  and half-year counts. Gemma then gave the right numbers in a code
  fence and corrected the format without another query.
- All 17 incomplete trials were malformed GPT-OSS responses following
  the target menu. Four occurred in control and 13 in continuation.
  None had received a follow-up. The imbalance affects the comparison,
  but the message cannot explain failures that preceded it.
  Restricting to the 54 of 64 cases graded in every condition gives
  186/216 versus 212/216. That filter excludes whole cases and changes
  the mix of models. The primary comparison retains all starts.
- Measured tokens increased 11.3%, from 1,180,118 to 1,313,363. No
  estimates were needed. The 33 follow-ups and subsequent turns used
  131,218 tokens. Tokens per evidence-backed correct answer were nearly
  unchanged at 5,489 versus 5,495. Model requests rose from 984 to
  1,063 and tool calls from 710 to 756.

### Transfer and catalogue detail

| Catalogue | Evidence without → with, out of 64 | Follow-ups reaching evidence | Measured tokens without → with |
|---|---:|---:|---:|
| Links | 54 → 60 | 7/7 | 233,281 → 258,471 |
| Titles | 61 → 61 | 5/6 | 284,856 → 295,621 |
| Concise descriptions | 51 → 58 | 10/11 | 310,784 → 359,123 |
| Full summaries | 49 → 60 | 7/9 | 351,197 → 400,148 |

The gain appeared in all four rounds (+4, +11, +6, +3) and across Ash
(45 → 59), Elm (54 → 58), Oak (57 → 59) and Spruce (59 → 63), each out
of 64 trials per arm. Ash accounts for 14 of 24 net gains. Titles alone
already achieved 61/64 in control. Treat the ordering as specific to
these fixtures. The [earlier study](concise-payments.md) used different
ledgers and varied format guidance.

**Recommendation.** Keep the neutral message available as an optional
recovery policy. Continue showing unassisted discovery as a separate
measure of portal readiness. Next investigate malformed GPT-OSS tool
responses with a bounded diagnostic that can distinguish invalid
arguments, missing calls and other provider failures without retaining
model text. Test any repair separately from the continuation policy.

## Scope

- Add four new synthetic ledgers and their payment projections with independent SQLite answers.
  Add only to the two named disposable local fixtures after validating identities, collisions,
  sample stability and inventory. Preserve the original twenty-link benchmark and saved studies.
- Offer the four unfamiliar targets in a separate twenty-link inventory, replacing the eight
  original raw/payment targets. Hold the remaining links fixed. Require live metadata and row pins.
- Compare the late JSON note alone with that same policy plus one neutral continuation.
  Only a completed tool-free stop after the catalogue or dataset and before any accepted row or calculation
  request qualifies, regardless of grade. Preserve tools, history, deadlines, caps and separate
  format recovery. Record initial stop, eligibility in both arms, delivery, recovery and failures.
- Keep CLI, GUI, reports, validation and matching together. Compare evidence, target selection,
  final correct JSON and cost across all starts and matched pairs. Distinguish within-trial
  recoveries from independent between-arm differences. No raw model or portal text in saved trials.
- After offline tests and review, use both registered models on both local sites, four catalogue
  formats, four unfamiliar ledgers, four rounds, two arms, four workers (512 starts).
  No outside services or remote publication. Record test, review and live evidence here.

## What the agent sees

The agent starts with a portal URL, a read tool and a question about
the number of USD payment transactions in each half of 2025, including
payments made before cancellation. It must return two integer counts
in JSON. PortalScope exposes a fixed list of real synthetic resources
and verified computations through a read-only interface. The portals
host the data. PortalScope provides the menus and calculations.

Both conditions include the same late JSON note on the first grouped
calculation. A completed early answer after catalogue or dataset
inspection can trigger this message in the continuation arm.

> You may continue using the information and tools already available. If you have finished, give your final answer.

No prior answer text is copied back. The tool history and available
links are preserved. The trigger ignores correctness. Refused calls do
not unlock links or count as accepted evidence requests. Any accepted
request for rows or a calculation, including on a different ledger,
rules out this message. After a grouped result, a separate format retry
can still occur with tools disabled. Provider errors cannot trigger
either intervention. Both use the original budget.

The two trials in a pair are independent conversations with the same
model, portal, ledger, catalogue and round. Their relative order
reverses from round to round. A continuation can only change the
conversation after the early answer. Use the observed early answers
to measure what happened after the intervention. Use the two complete
arms to assess the combined effect of policy and run-to-run variation.
The same questions and data recur. These are descriptive comparisons.

## Local publication and verification

| New ledger | H1 | H2 | Physical rows | Payment view rows |
|---|---:|---:|---:|---:|
| Ash | 5 | 2 | 17 | 10 |
| Elm | 2 | 6 | 18 | 11 |
| Oak | 3 | 3 | 16 | 9 |
| Spruce | 4 | 5 | 19 | 12 |

Each ledger includes duplicated boundary transactions on June 30 and
July 1, a July 2 cancellation, a foreign payment, and dates outside
2025. Ash also has equal payments on the same day with separate IDs.
An independent SQLite query checks the expected counts and transaction
IDs. The projections preserve foreign and out-of-year payments.

Before writing, checked both local Docker project identities, both
original inventories, public and hidden collisions, and both historical
samples. Used the create-only `tools.seed_procurement` command with
`--continuation` once per local site. Each catalogue grew from 45 to
53 datasets. No existing resource was edited. The published identifiers
are specific to these installations. A different installation would
require independently verified pins before running the benchmark.
Each twenty-link inventory passed live metadata, resource and row
checks before inference. Changing the ledger names, sorted positions
and available operations can affect transfer. All four new ledgers
use the same short menu as Alder and Linden. The task, schema and
selection of distractors remain familiar.

## Verification and independent reviews

- Plan review 6 received, 6 reproduced, 0 dropped. Read the previous
  `payment_reader.py` at lines 84–88, 101–103, 134–139 and 343–375,
  `payment_path.py` at 30–60, `payment_live.py` at 45–47 and 83–130,
  `tasks/solver.py` at 156–171 and `tools/seed_procurement.py` at 135–191.
  These showed family-specific pins, a single first grade, contiguous
  tool turns, matching restricted by delivery, suffix-based guidance
  and independent site creation. Added family checks, two-site preflight,
  a bounded gap, separate grades, matched starts and late-note parity.
- Security review 2/2/0. Partial studies lacked paired accuracy and token
  deltas. An unsent continuation could claim a response-only failure.
  Added both deltas and rejected impossible responses. Local authentication
  or rate-limit closures can occur before writing, as defined in
  `tasks/providers.py` at line 28.
- Acceptance walkthrough 3/3/0. Exposed paired JSON changes and control
  stops, clarified that the stage denotes the furthest page, and documented
  that rejected guesses cannot suppress the continuation. Scripted cases
  cover a return to the catalogue and an unoffered calculation.
- Second audit 4/4/0, grouped by retry feasibility, stage and blocked
  grades, overlapping recovery counts and token checks. Reproduced an
  eighth-call retry, impossible tool failures, a blocked correct guess
  and a follow-up after 100,000 measured tokens. Rejected those impossible
  retries and reservations. Track blocked correct answers separately.
  Show how many newly correct submissions also needed format recovery.
- `tests.test_neutral_payments.Neutral` covers inventory and admin guards,
  both portal message sequences, independence from grade, deadlines,
  preserved links, format and call limits, early and final grades, replay,
  matching and order. `tests.test_terminal.Terminal.test_continuation`
  checks approval binding, launch, filters, repeat and report parity.
  Reopened temporary copies of all 384 version 1 and 512 version 2 trials
  and compared their measurements with the prior exports.
- Reverified both twenty-link inventories on both sites after inference.
  Independently checked 512 assignments, 90 filter combinations, all
  treatment and pooled groups and paired changes. The installed CLI,
  attached workspace and generated HTML agree. Chrome exercised keyboard,
  reduced motion, narrow and projector layouts, scripted starts and stops,
  real filters and saved reports. All eight operation paths and four
  catalogue evidence rates matched the export. The installed wheel
  passed workspace, MCP, tasks and validation smoke checks.
- The suite passed 2,167 tests. The full run caught 3,591 of its 3,592
  launch-time mutations. One pattern (`neutral-unsent`) became stale when
  review consolidated checks on unwritten requests. The updated pattern
  and seven new review checks passed in the 136/136 affected run. Verified
  both logs together cover all 3,599 current entries with no survivors.
  The focused run caught all 38 new mutations.
- Local report `12bda0f924846fa6` and exports in
  `dist/continuation-payments-2026-12-19/` retain the study. Reopen it
  with `sh tools/serve_discovery.sh --workspace private/observatory/continuation-payments-v1/store --attach-cli`.
  No new inference is needed to read the results.

# Catalogue discovery and first-response formatting

19 December 2026 · Driver Codex · Local DKAN and CKAN

## Findings

Keep the original question and allow one tool-free retry after the
calculation. Adding catalogue summaries produced **55 correct final
JSON answers out of 64**, compared with **50/64** for links alone.
Repeating the JSON instruction in the question reduced final accuracy,
especially for Gemma. The two changes should be judged separately.

### All scheduled attempts

Each condition had 64 starts. Arrows compare first and final submissions.
A case without a retry keeps its first score. Found means that a
qualifying dataset page reached the model. Result means that PortalScope
delivered the intended half-year calculation for the requested ledger.

| Catalogue and prompt | Found | Result | Correct counts | Valid JSON | Both | Retries | Incomplete |
|---|---:|---:|---:|---:|---:|---:|---:|
| Links · original | 51 | 50 | 41 → 50 | 31 → 50 | 31 → 50 | 19 | 1 |
| Summaries · original | 57 | 55 | 42 → 55 | 28 → 56 | 27 → 55 | 28 | 0 |
| Links · extra reminder | 35 | 31 | 30 → 31 | 46 → 48 | 29 → 31 | 2 | 3 |
| Summaries · extra reminder | 36 | 29 | 29 → 29 | 46 → 46 | 29 → 29 | 0 | 4 |

**Format and accuracy moved in opposite directions.** Across the two
catalogue types Gemma produced 20 valid first replies without the
extra reminder and 38 with it. It found the right dataset in 49/64
versus 8/64 attempts. Its correct final JSON fell from 47/64 to 6/64.
Of 34 wrong objects in the reminder conditions, 32 reported zero for
both halves. None of the 34 had supporting rows or a grouped result.
In 33 cases the agent had yet to open an eligible dataset. These traces
show when the models stopped. They do not identify the internal cause.

GPT-OSS produced 39 correct first JSON replies without the reminder
and 54 with it. It needed 19 retries without the reminder and none
with it. Final successes across all assignments were 58/64 versus
54/64. Seven of its eight provider errors occurred with the reminder.
Among the 25 GPT-OSS cases completed in every condition, pooling both
catalogue types gave 45/50 versus 47/50 correct final replies.

### Correct final JSON by portal and model

Each cell covers 16 scheduled attempts. The two right columns reinforce
the format instruction beside the question.

| Model and site | Links | Summaries | Links + reminder | Summaries + reminder |
|---|---:|---:|---:|---:|
| Gemma 4 E2B · DKAN | 12 | 10 | 1 | 3 |
| Gemma 4 E2B · CKAN | 11 | 14 | 2 | 0 |
| GPT-OSS 20B · DKAN | 14 | 16 | 13 | 12 |
| GPT-OSS 20B · CKAN | 13 | 15 | 15 | 14 |

### Matched cases and cost

Eight malformed provider responses on GPT-OSS affected seven of the
64 cases. The remaining 57 cases had first and final grades in all
four conditions. With the original question, summaries improved discovery
from 44 to 50 and final success from 44 to 48. Ten cases improved, six
regressed. First-reply joint success went from 25 to 24. Final scores
were unchanged on DKAN (22/28 for both) and improved on CKAN (22/29
to 26/29). With the extra reminder the two matched final scores were
27/57 for links and 26/57 for summaries.

All 165 intended calculations reached the model and led to correct final
JSON. All 49 retries succeeded without more tool calls. Of these, 26
removed code fences around already correct counts. Twenty invalid
objects and three empty responses had unknown initial facts. The retry
allows a second submission, so these cases do not prove improved arithmetic.

With the original question, summaries increased measured tokens across
64 starts from 251,287 to 419,222 (+66.8%). These totals include 25,875
and 56,581 retry tokens respectively. The enriched catalogue also takes
more context on subsequent turns. The reminder conditions used 188,226
and 270,391 tokens, often because the agent stopped early. Total usage
was 909 model requests and 1,129,126 measured tokens, including 85,236
tokens on retries and no estimated tokens.

These are repeated, correlated trials on four local synthetic ledgers.
A few changed outcomes can shift the comparison considerably. The
previous links study ended at 49/64 versus 50/64 here. Use the fresh
four-way comparison for effects within this run.

## Plan before execution

- Repeat the grouped question from the [payment study](grouped-payments.md)
  with the added operations in all conditions. Cross the original list
  of dataset links with a catalogue enriched by verified titles and short
  descriptions, and the original JSON request with a question-level reminder
  reinforcing the existing system instruction against code fences. Keep links and order, operations,
  reader limits, grading and the tool-free retry fixed.
- Rotate four conditions over four rounds for each ledger, site and
  model. Run 256 fresh conversations with local Gemma 4 E2B and GPT-OSS
  20B. Use an isolated, resumable store. Bind catalogue and instruction
  to every assignment. Admit only pinned, verified local fixture data.
- Report all assigned starts and matched four-way grades. Separate
  reaching the right dataset, receiving the calculation, verifiable
  facts, format compliance, joint success, recoveries and failures.
  Report measured cost. Preserve incomplete starts and first grades.
- Provide the same sanitized breakdown in Discovery and the installed
  workspace CLI, labeled as saved research with no model access.
  Include model, site and ledger filters and comparison of conditions.
  Show grouped outcomes for ordinary agent runs where recorded, keeping
  missing discovery or recovery evidence distinct from failed attempts.
- Test assignment, disclosure and replay, compare with the archived
  study, independently recount outcomes and verify the installed wheel,
  browser layouts, CLI parity, suite and mutations.

## Method and replay

PortalScope uses a bounded, read-only catalogue. Both portals retain
the same 20 registered resources and the [same four ledgers and grading
rules](grouped-payments.md#data-and-controls). Each trial starts with
one question, the portal URL and one read tool. Every condition has
the same verified payment operations. PortalScope runs these operations
over validated portal data.

The summaries condition appends the pinned public titles and descriptions
in dataset order, including distractors. Preview verifies every string
on the local portals. Each catalogue request enumerates the live links.
Only the list of links grants access to a dataset. The first request
is identical within each prompt pair. Both prompts include the system
rule against code fences. The extra version also asks for opening and
closing braces and H1 and H2 integer counts in the question. Both allow
an explicit decline. This tests the entire added wording.

Conditions rotate through every position within a model, portal and
ledger. Each start has its own conversation. Recovery uses the original
tool history, omits the previous answer and removes all tools. It never
reveals a grade or answer key. Missing or declined replies are misses.
Provider errors and limits remain incomplete. The saved rows contain
only controlled labels, flags, assigned cells and usage. Neither report
nor workspace contains the submitted counts, raw replies, URLs or private
record identifiers.

From the checkout with the existing fixtures and local LM Studio models,
the first command verifies admission, the second runs or resumes, and
the third exports the private results to a sanitized offline directory
and ZIP under `dist`.

```sh
export PYTHONPATH=src:.
python -m tools.run_catalogue_payments
python -m tools.run_catalogue_payments --run-local-models
python -m tools.catalogue_payment_results
```

The private store is `private/observatory/catalogue-payments-v1`.
The packaged sample is a reviewed copy of the exported `trials.json`.
A rerun does not replace the packaged sample. Use **Discovery → Payment
study** or the equivalent CLI commands below. Both are read-only and
require no portal or model access.

```sh
portalscope workspace payments
portalscope workspace payments --model gemma --site ckan --ledger alder --matched
```

Regular agent tests show grouped facts, format, joint passes and coverage
in their results, reports and CLI output. They start with a table and
do not run this research retry. Independent discovery and retry measures
are unavailable for those tests.

## Verification and review

Counts are received / reproduced / dropped. Tests are in
`tests/test_catalogue_payments.py` unless noted.

- Plan and threat review · 4 / 4 / 0. Check two prompt fingerprints per
  quartet, distinct storage names with extended operations throughout,
  ordered catalogue exposure and the public field allowlist.
  See `test_balance`, `test_wire`, `test_no_paths`, `test_catalogue`,
  `test_binding`, `test_order` and `test_disclosure`.
- Runner security · 1 / 1 / 0. The test double supplied Birch data to
  Willow. Fixed the fixture and exercised two catalogue reads on all
  ledgers in `test_repeat`. No live trials used the double.
- Workspace security · 1 / 1 / 0. Reject extra fields and inconsistent
  stages before showing or exporting a study. See `test_disclosure`,
  `test_scores`, `test_duplicate` and `test_export`.
- Independent second audit · 1 / 1 / 0. Any retry requires a delivered
  catalogue. A calculation on a different ledger remains eligible.
  See `test_retry_catalogue`.
- Acceptance · 1 / 1 / 0. Keep the inspected condition and outcome
  filter when changing cohorts. Chrome retained Summaries and Retried
  through model, portal and ledger changes. Checked reduced motion,
  keyboard activation and 375, 1,280 and 1,920 pixel layouts.
- `test_matched`, `test_agent` and `tests.test_terminal.Terminal.test_payments`
  cover matched denominators, absent measurements and command parity.
  Verified all 90 filter combinations, an ordinary grouped run on a
  disposable CKAN fixture and installed wheel commands in foreground
  and attached modes. Workspace, MCP, task and validation smoke tests passed.
- Rechecked all local resources before and after the study and verified
  assignments, selected transactions, 165 receipts and all grades against
  independently calculated counts. Replayed the earlier grouped archive
  byte for byte. Recounted the public results, checked ZIP integrity,
  disclosure and the identical packaged JSON.
- The integrated suite passed all 2,140 tests. All 3,486 mutations
  were detected. The affected check caught 117/117 and the focused
  rerun caught all 29 new mutations.

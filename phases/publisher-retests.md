# Publisher retests

22 December 2026 · Codex owns workspace code, CLI scenarios, checks and docs.
Base `2967923`. Critical review for disclosure and interpretation of grades.

## Scope and acceptance

Preserve existing execution, matching, consent, grades and saved records.
Take a check to a trial and retest on disposable DKAN and CKAN. Inspect
failures directly from history. Identify and reopen two saved reports
from the same minute. Exercise keyboard, narrow layout and reduced motion.
Use synthetic answers to demonstrate one gain and one loss with a flat
total, asymmetric attempts, non-matches and explicit declines. Require
agreement between full and compact CLI, browser and exported counts.
Keep questions, labels, model replies and addresses out of report metadata.
No live publisher, model trial, threshold policy or new study format.

Claude Fable 5.2 reviewed the plan and comparison excerpt. Use the existing
completed pairs, keep per-method denominators and report exclusions per
side only after completion. Do not infer unsupported evidence from a
wrong grade. Check reversal, no overlap and changed keys. Retain the
existing per-question movement metric for repeated attempts. Both
comparison paths use the same last-entry semantics in the matching map.

## What a publisher can do

1. Open a failure count in Runs. The inspector opens on the first
   failed finding and filters the list to failures. Coverage and
   execution status stay separate. A scan with no results has no count.
2. Retest the sample, or prepare questions and review a scripted or
   model test. Targeted scans can reuse selected resources. An ordinary
   scan starts fresh sampling for questions. The setup shows overlap
   before launch. Final eligibility still depends on answer rechecks.
3. Follow a gained or lost attempt to its journey. The CLI's
   [operator guide](../src/opendata_agent_check/workspace/guide.md#retest-the-same-questions)
   covers the same comparison and the difference between a changed
   attempt and a changed question. Exclusions count scheduled trials
   independently on each side, including unavailable methods.
4. Preview and save from Reports. Use the controlled title, UTC time,
   source links and full snapshot ID to distinguish reports. Existing
   snapshots retain their original text. Generate a new report from
   the runs to include the new counts.

### Flat total acceptance case

The loopback provider double returns 7, 9, 7 for a table with seven
rows, then 9, 7 on the repeat. The common method has two matched
attempts. Both runs scored one correct among those two.

| Attempt | Baseline | Repeat | Interpretation |
|---|---|---|---|
| 1 | Correct | Wrong | Lost |
| 2 | Wrong | Correct | Gained |
| 3 | Correct | Unscheduled | Outside the matched score on the baseline only |

One question has unchanged net accuracy. An operator can inspect both
changed attempts. Reversing the run order swaps both directions and
the side of the exclusion. This is a synthetic check of the interface,
not an estimate of model quality or a portal effect.

## Review and validation

Codex coordinated local checks. Claude Fable 5.2 reviewed scoped source
and guide excerpts in separate read-only sessions. No reviewer received
private records or operated the fixtures. The review covered the diff
from `2967923` and the final report fixes.

- **Plan and security review.** Keep provisional counts separate from
  excluded work. Use fixed report labels and counts. Source-choice
  evidence can distinguish unsupported counts, format problems and
  wrong counts. A general no-answer trial can identify an explicit
  decline. Other missing or unusable replies remain undifferentiated
  unless the original study recorded a more specific reason.
- **Integrated review.** Hardened the source history label against a
  missing or incomplete score and handled unavailable roster fields
  in the preview. No legacy producer missing the fields was found.
  The concerns about mismatched run arrays and deleted movement data
  were dropped. The workspace compares exactly two documents and
  removes movement only for an incomparable model result. A scheduled
  but ineligible question belongs in the outside count by design.
- **Fix audits.** Finished baselines are checked by `Actions.read` and
  restored documents by `experiments.restore`. Source support already
  requires the receipt, count and format. Existing report writers
  provide creation time and sources. Deliberately damaged workspace
  files are outside this change. A direct `Actions.preview(id, id,
  persist=True)` did reproduce a one-run report with two identical
  source references. The API now rejects it before saving. A fresh
  audit found no remaining issue with the guard. The browser and CLI
  already excluded that selection.
- **Test findings.** The first complete run exposed a regression in
  `tests.test_verified_procurement.Verified.test_run`. A model report
  without comparison fields raised a key error. It now omits the
  movement section. A browser harness initially clicked a hidden
  prior save button. The corrected harness waits for the open dialog
  and checks each saved title and source count. Saving also disables
  the button during the request.
- **Operator exercise.** Fable wrote steps from the installed guide.
  Codex ran them on disposable loopback DKAN and CKAN from the wheel.
  The reviewer interpreted `moved` as an arithmetic difference. The
  guide now explicitly defines the three per-question counts. Both
  fixtures produced two distinct same-minute comparison snapshots.
  Reopened HTML matched byte for byte with private file permissions.
  This was a guided technical check, not a usability study with publishers.
- **Browser.** Chrome with reduced motion, 1360 × 930 and 390 × 844.
  Exercised keyboard login and failure detail, sample reuse, a targeted
  resource retest and question generation, scripted agent retest,
  changed-attempt links, cross-model reports with provider doubles,
  single and paired reports, save and reopen. No public portal or
  inference service was contacted.
- **Checks.** `tests.test_terminal.Terminal.test_publisher_retest`,
  `test_registry`, the verified procurement regression and both
  installed `tools/wheel_workspace_check.py` paths passed. A separate
  local sweep of all 4,096 combinations of correct, wrong, no-answer
  and limit outcomes across three attempts per side confirmed the
  count identities and exclusions.
- **Final validation.** The full suite passed all 2,590 tests. After
  the direct API guard, `tools/mutation_check.py --changed 2967923`
  reran the isolated baseline and detected all 125 affected mutations,
  including nine new reversals. The earlier diagnostic wrapper failed
  to write text to a binary log. The final run used the unmodified
  command. The rebuilt wheel passed operator, browser and package
  checks. No release or public deployment was attempted.

## Next checkpoint

For 0.12a, build on the existing configuration, study plan and repeat
operations. Define what a named evaluation must retain when a question
set or baseline disappears. Require the operator to review any changed
selection. Keep the first policy exercise for 0.12b focused on this
flat-total case, with insufficient coverage distinct from a pass.
Run the full unfiltered mutation set before merge and release CI before
distribution.

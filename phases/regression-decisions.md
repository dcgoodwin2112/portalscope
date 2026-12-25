# 0.12b · Regression decisions

Codex owns workspace logic, CLI, Observatory, operator guide and tests.
Base 86e1bf6. Critical for grading integrity and disclosure. Independent
review by Fable 5.2. No new network operations, grading rules or CI jobs.

Assess a completed named repeat against its fixed baseline offline.
Apply explicit limits per method. Keep the original matched attempts and
grade each run only once. Snapshot a decision on request. Keep existing
launches, comparisons and reports unchanged.

## Acceptance

- A gain and a loss at equal accuracy must expose the loss. Tolerance
  changes the decision without changing the observations.
- A missing method, unmatched attempts and manual questions have distinct
  explanations. Insufficient coverage and incompatible runs cannot pass.
- Require an explicit gate to affect automation. Verify attached and
  standalone commands, output files, report reopening and browser parity.
- Exercise saved local DKAN and CKAN runs in a private copy. Use provider
  doubles for controlled transitions. No new model or site requests.

## Decision rule

The operator supplies a minimum coverage percentage and maximum number
of losses for this assessment. Apply the same two limits separately to
Direct and Guided when both were scheduled. Use the named evaluation's
fixed baseline. Require the correct source, pinned settings and intact
results on both sides. Retiring an evaluation stops new assessments and
leaves saved reports available. No launch approval or model access is
needed to inspect a completed repeat.

1. Reject unfinished, unnamed or damaged inputs. Report incompatible
   results separately when the comparison or fixed settings disagree.
2. For each required method, count the original selected automatically
   graded questions times attempts. Keep missing questions and incomplete
   trials in the denominator. Use existing comparison pairs for the
   numerator. An absent method or zero matches cannot pass. Compare by
   integer multiplication so a rounded percentage never changes a result.
3. If a method misses coverage, return insufficient coverage. Still show
   observed losses, the questions excluded for manual review, and
   previously correct attempts that lack a matching completion.
4. With sufficient coverage, return regression when any method loses
   more correct answers than permitted. Otherwise return within limits.
   Neither outcome attributes a cause. A selected tolerance can permit
   losses, even a drop in total accuracy. The check alone cannot
   establish improvement.

The UI starts at full coverage and zero losses. The CLI requires both
values and offers an opt-in automation gate. Changing a limit does not
rewrite a past decision. Snapshots include the two run IDs, selected
limits and a short fingerprint derived from the baseline pin, repeat
digest and limits. The fingerprint is for identification. It cannot
authenticate a store controlled by its owner.

## Independent reviews

Claude Fable 5.2 reviewed scoped source and operator excerpts in
separate sessions. Codex exercised the scenarios locally. No hosted
reviewer operated a portal or received a private recording.

- **Before implementation.** The plan and threat review identified
  the denominator, baseline coverage ceiling, missing previously correct
  attempts, integrity of the repeat, and private question keys. Added
  per-method reasons, baseline checks, locked digest checks and a fixed
  output vocabulary. Owner limits remain explicit and retrospective.
  A CI owner should record them before testing. Changing a threshold
  after observing an outcome is possible.
- **Integrated diff against 86e1bf6.** Seven review points. Reproduced
  a partial repeat passing at 50% and an allowed loss count of zero,
  multiple identical saves, a save/preview ambiguity and the common
  gate exit status. Kept unmatched completions outside graded losses,
  added an explicit warning, clarified completed no-answer trials,
  added a fingerprint and described exit codes. With insufficient
  coverage an exceeded loss limit remains visible. The CLI deliberately
  uses one failed gate status and separate JSON decisions. Explicit new
  saves are separate snapshots. Three conditional concerns did not
  reproduce. Both matching paths use the same completion map, the
  recorded view contains selected questions only and the inspection
  link opens the correct run pair.
- **Fresh operator.** The reviewer identified the intended decisions
  but assumed the default directory in an excerpt without the setup
  function. The installed section and command help now identify the
  workspace and attachment options and explain exporting the report
  before propagating a failed gate. Codex executed that sequence with
  the installed command against both provider doubles.
- **Independent audit.** Three follow-ups and no blocking findings.
  Reproduced duplicate clicks and preview failure after persistence.
  The UI now remembers the saved report and reopens it, announces a
  preview error locally and disables controls while saving. Scoped the
  manual count explicitly and added a fingerprint comparison as defensive
  checks. A final narrow review raised no blocker. A lost response to a
  save can still leave a snapshot in Reports. Check there before retrying.
  No automatic retry, CI job, new permission or grading change.

## Validation

- A private copy of the two local 0.12a evaluations provided two
  scripted repeats per portal. All four met 100% coverage with zero
  allowed losses. Each matched two Direct and two Guided attempts,
  all correct in both runs. The same baseline is reused on each portal.
  These checks exercise software behavior only.
- Loopback provider doubles on DKAN and CKAN returned one correct
  answer out of two before and after, with one gain and one loss.
  Zero tolerated losses failed the gate. Allowing one passed with the
  loss still visible. The failed checks saved exportable HTML reports.
  Synthetic missing trials and changed prompt versions exercised
  insufficient and incompatible results.
- Browser checks used reduced motion, keyboard launch, repeat switching,
  the inspection round trip and a forced preview failure after saving.
  Reopening used the same report. The page fit widths of 320, 390, 768,
  1024 and 1360 pixels. The existing top navigation needs scrolling on
  phones. See the [publisher workspace follow-up](publisher-workspace.md).
- Named terminal scenarios, attached and standalone operation, action
  inventory and installed wheel workflows passed on both fixtures.
  The full suite passed 2,593 tests. No new live site or model calls.
- The initial changed-mutation run found one stale privacy mutation
  when the shared output filter changed. Scoped the new receipt to
  regression checks and restored the prior filter elsewhere. The
  privacy and gate reversals both failed their tests as intended.
  A final Fable review of the receipt raised two conditional concerns.
  Neither was a disclosure or status defect. This action raises errors
  for invalid inputs and returns decisions for valid checks. It has
  no job state. The output intentionally records the operator's gate
  choice in both the JSON file and the receipt.
- The final `tools/mutation_check.py --changed 86e1bf6` run passed
  its isolated baseline and detected all 64 affected mutations,
  including 13 new regression cases. The full unfiltered mutation
  sweep and release CI remain pre-merge and release work.

# Phase 0.28a · Variation across named repeats

25 December 2026 · Base bcf4108 · Major, with grading and report disclosure
review. Codex owns shared assessment, CLI, Observatory and tests. Claude
Fable 5.2 checks evidence contracts. Claude Opus 5.6 independently traces
publisher actions and challenges interpretation. No private material or
raw sessions in review.

## Acceptance before implementation

Measure variation offline on a fixed baseline and one to four distinct
finished repeats of the same active evaluation. The operator selects
runs believed unchanged. The program cannot verify that claim. Use the
same saved evidence and question revision, fixed grading and method
settings. Never change a grade, gate decision, model grant or named run.

For each method, intersect eligible automatically graded question IDs,
reference fingerprints and attempt numbers across all runs. Keep planned
and individually completed counts. A switch means a common slot changed
correctness at least once relative to baseline. One repeat shows a single
difference. No common slots means no paired scores. Incomplete coverage
is inconclusive. Distinguish MCP identity exclusions from missing grades.
Only aggregate evidence belongs in exported reports.

Both reviewers requested explicit selection, per-run missing evidence,
no causal verdict and rejection of duplicates. Fable requested a distinct
switch count and the available history size. Opus requested no phantom
zero scores and a path from an empty evaluation. Repeated IDs cannot
enter twice. Independently saved scripted runs can be byte-identical.
Flag identical result files rather than silently discarding them.
Test flat totals with churn, missing slots, altered fingerprints, stale
dependencies, unrelated records, save and reopening, privacy and CLI
parity. Use disposable doubles only.

## Implementation

`workspace variation REPEAT [REPEAT ...] --save` and **Evaluations →
Measure repeat variation** share the same offline assessment. The CLI
also supports an attached owner. Reports use numbered repeats and keep
source IDs in the private workspace. A single repeat shows one difference.
The view uses a separate shared subset per method and suppresses accuracy
for incompatible methods. Missing completed grades remain visible. A
no-answer is an unsuccessful completion, not a missing attempt.

`regression.assess` checks the pin, digests, methods, settings and grading
compatibility on each pair. Its decision and gate are independent of this
view. The variation assessment additionally checks saved question files,
current fingerprints and unique slots. Selection order labels the rows.
The finished count describes history, not eligibility. Identical files
are flagged. Browser saves are bound to the displayed evidence, ordered
selection and history size. Control and intervention labels are never
inferred from timestamps or grades.

## Review and verification

- Fable 5.2 and Opus 5.6 independently reviewed the plan, integrated
  assessment and UI and the fixes in tool-free sessions. Identities were
  verified. Codex performed execution and integrated the changes.
- Both reviewers identified scores under method exclusion and stale
  preview risk. Excluded methods now omit correct counts. A mismatched
  fingerprint prevents saving and the browser clears stale evidence.
  Errors direct the operator to check Reports before retrying. The
  history label explains that compatibility is checked on comparison.
- A suspected runner mismatch was not reproducible. Regression already
  takes the labels from the pinned baseline and checks runner settings.
  The view now derives its own labels directly from that baseline. Run
  lookup uses exact IDs. Selecting the same repeat twice fails. Manual
  questions are excluded using the verified question revision.
- The fake provider in `Terminal.test_variation` returned one correct
  answer in two attempts on the baseline and on repeat one. Different
  attempt numbers were correct. The view reported one gain and one loss.
  An incomplete second repeat narrowed the common subset on **every**
  run. The existing gate response was identical before and after saving.
- Installed wheel checks passed on disposable DKAN and CKAN doubles.
  Two scripted repeats per site produced two common attempts per method
  for Direct and Guided. The unchanged data and scripted answers verify
  the mechanics only. No real portal or inference request was made.
- Codex exercised both offline workspaces in Chrome after stopping the
  fixture servers. Missing site grants blocked the live launch preview
  while variation remained available. Checked keyboard, reduced motion,
  320/375/1024/1280 pixel layouts, accessible table roles, selection
  changes, stale-save rejection and focus, report reopening and CLI HTML
  equality. Tests use only local synthetic data.
- No staging pilot, publication or default grading changes. The next
  increment will pair an explicitly declared edit with unchanged controls.
  Keep the original regression decision separate.

The full suite passed 2,703 tests. The 49 affected test groups passed
unmodified in an isolated copy. All 280 affected mutations were killed,
including 19 new cases. Nine report exports across the two scripted
workspaces matched their corresponding CLI snapshots. The full project
mutation sweep remains a pre-merge check.

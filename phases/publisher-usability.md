# Publisher usability · Guided walkthrough follow-up

26 December 2026 · Base f5245d2 · Standard UI work with independent plan
and implementation reviews. Codex owns code, browser exercises and tests.
Fable 5.2 reviews evidence boundaries. Opus 5.6 traces the operator path.

## Acceptance plan

- Read generated questions without decoding field names. Inspect the
  original separately. Never substitute into operator wording or change
  a question, model input, grade or portable report.
- Follow actual saved references from scan to question set to evaluation
  to repeat to report and back. No automatic launches. Treat missing
  sources, duplicate names and retired evaluations explicitly.
- Identify repeats without memorizing IDs. Select the edited test
  deliberately, understand the order and leave controls optional.
  Reject contradictory order before preview. Server validation and
  fingerprints stay authoritative.
- Exercise both installed DKAN and CKAN workflows with local synthetic
  sites and scripted trials. Check keyboard, narrow screens, labels,
  fallback, invalid links and saved exports. No production sites or PR.

Both reviewers requested a literal fallback, unambiguous identity across
views, and no role inferred from score, URL or timestamp. Use chronological
positions in the retained history as a reading aid only. Show original
run IDs alongside names. Keep the CLI and all persisted formats intact.

## Changes and review

- Display generated questions using the supplied dataset, table, column,
  key and category names. Keep the original sentence and separate fields
  under a disclosure. Unknown, incomplete and custom inputs retain literal
  wording. Search includes both versions. Fable identified a possible
  mismatch on the suitability screen. Use the measured projection there,
  checking custom provenance separately and falling back to literal text
  if the saved question cannot be matched.
- Link checks through explicit sample reuse, including chained rescans.
  Connect a question revision, its baseline, active evaluation, repeats and
  reports through recorded IDs. Opus requested handling partial deletion.
  A regression record can identify its evaluation directly. For the other
  comparisons a surviving repeat must establish the relationship. If
  none remains, the snapshot stays in Reports without an inferred link.
- Distinguish positions in finished history from positions in a comparison.
  Renaming uses the existing private run label. Deletion can renumber
  history. Each action still targets the original ID. Only an explicit
  edited-run link selects that role. Never preselect a control. Review
  the sequence before previewing. Saved role links use the exact ordered
  vocabulary from the report with its matching source count. Unknown
  formats keep generic positions. No role is assigned by score.
- Both reviewers examined the integrated diff and fresh revisions. Verified
  that the history element exists before retirement cleanup and question
  sets retain their own path. Named trials use UTC whole-second workspace
  starts. Tied starts block role preview, with full timing, compatibility
  and save checks left to the server. Grouped fields use numbered
  `category N` keys. No server or persisted schema changes.

## Evidence

Codex executed tests. Claude Fable 5.2 and Opus 5.6 provided independent
static reviews only. No production portal or real agent trial was used.

- Built an offline Python 3.14 wheel. Verified that packaged JS, CSS
  and guide match source, and that the eight display templates match
  the installed question generator without modifying question objects.
- Ran the installed workspace and publisher checks on disposable DKAN
  and CKAN fixtures, fresh and with synthetic workspaces created by a
  local rebuild of 0.11.0. The API link changed from fail to pass to fail.
- Prepared named evaluations with one unchanged, one edited and one
  verified restored repeat per fixture. Used the browser to inspect
  questions, select the middle run, assign controls, preview, save,
  reopen and follow source links. Both scripted methods were within
  limits on both fixtures. HTML and Markdown matched CLI snapshots
  byte for byte. Checked both previews again on the final wheel.
- Extended `tests/observatory-smoke.mjs` at requested widths 320 and
  1280 with reduced motion on the narrow run. Covered escaping, custom
  wording, fallback, history changes, duplicate and reversed roles, ties,
  legacy inventories, missing sources and live retirement. Used the
  keyboard to open original prompt details in the installed interface.
- Full Python suite passed with 2,714 tests. No behavioral Python change
  or new mutation definition. Preserve the pre-merge full mutation and
  manual CI checks for the eventual PR head.

This is guided and automated evidence. The independent publisher timings
in [the first-use exercise](../docs/first-use.md) remain open.

## Final walkthrough · Selected question numbers

26 December 2026 · Base 8678cac · Codex implementation and tests.
The guided walkthrough showed that source Q9 became Q2 in a two-question
evaluation. Keep both references where they differ. Read the saved set
once per view alongside the run, match by ID, and omit the hint when
the set is missing, unreadable or ambiguous. Keep the run number for
grading and comparison. The [operator example](../docs/agent-operations.md)
explains the equivalent CLI lookup.

Fable 5.2 recommended keeping both numbers together, spelling out the
source for assistive technology, overlapping local reads and testing the
matrix and stale views. The cell loop already binds the question, and
the poll checks the epoch before rendering. Fable's second review found
that the test invalidated the page too early. Moved invalidation into
the pending read and confirmed that removing the guard in a temporary
copy now fails that test. Opus 5.6 reviewed the revised labels and
fallback independently with no remaining findings. Both reviews were
static.

Codex ran Chrome checks at requested widths 320 and 1280, including
reduced motion, pinning and the accessible name. Replayed synthetic
outputs through the wheel's UI assets. DKAN showed source Q2 and Q9
for run Q1 and Q2. CKAN kept Q1 and Q2 without redundant labels. Both
fresh and upgrade fixture checks passed. These are local scripted
workflows. The guided walkthrough does not measure unaided first use.

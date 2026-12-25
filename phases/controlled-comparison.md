# Phase 0.28b · Controlled comparison

25 December 2026 · Base 89e762e · Major with evidence and privacy review.
Codex owns implementation and verification. Fable 5.2 challenges contracts
and disclosure. Opus 5.6 independently reviews interpretation and the
publisher path. Tool-free reviews use scoped technical material only.

## Protocol before development

On one named evaluation, select one edited repeat and one to three
controls. Mark unchanged runs before the edit separately from restored
runs after it. Declare a change category before inspecting results. The
baseline is fixed and cannot count as a control. Reject tied, overlapping,
missing or reversed timing. Use the existing validated intersection of
completed slots per method. No launches, live edits or grade changes.

Measure the change in correct answers from baseline on those shared
attempts. Compare the absolute edited change with the largest absolute
control change. Only strictly greater counts as larger. Preserve signs,
gains, losses and exclusions per run. Show one control as a single
contrast only. Suppress range conclusions on incomplete evidence,
identical files or incompatible methods. Do not pool methods or infer
causation, significance or a regression decision.

Both reviewers requested explicit chronology, churn, low-control caveats,
privacy and preview binding. Results digests identify files, not portal
states. Equal hashes cannot verify restoration. A changed hash cannot
verify a publisher edit. Label roles as operator declarations throughout.
No probability estimates are justified by operator-selected runs.

Test unchanged, improvement, loss, equal magnitude with opposite signs,
flat scores with churn, invalid controls, stale selection, missing grades
and suppressed methods. Require CLI and Observatory parity, portable
aggregate-only HTML/Markdown and unchanged regression behavior.

## Implementation and review

The Observatory link is **Evaluations → Review → Compare a portal change**.
The installed [operator guide](../src/opendata_agent_check/workspace/guide.md#compare-a-portal-change)
covers the equivalent `workspace intervention` command. The feature reads
saved named repeats. It never edits a portal or starts a model. The
selection and the declaration are the operator's responsibility.

Codex implemented the clients, common Python comparison, report and
tests. Fable 5.2 and Opus 5.6 independently reviewed the protocol, then
the integrated code and the fixes in fresh, tool-free sessions. Both
reviewers walked through technical material only. Codex ran the tests.

- Opus identified an interpretation gap. When the edited run stays at
  baseline and both controls gain three, its displacement is smaller but
  it scores three below both. The per-method summary and JSON now give
  the signed distance from the observed control interval as well as the
  original magnitude comparison. `Intervention.test_control_interval`
  verifies the example and boundaries. The summary separates pre-edit
  and restored nets. Both count in the interval, so a lagging restoration
  can widen it. The guide advises leaving uncertain restorations out.
- Fable flagged saving without the displayed fingerprint and unrecorded
  selection bias. The browser action now requires the preview fingerprint
  on save and rechecks the evidence under lock. CLI saves compute a fresh
  result. The report discloses that selection can follow inspection of
  outcomes. There is no preregistration or restoration guarantee.
- Sequence counters describe updates within runs. The timeline instead
  requires distinct, nonoverlapping recorded intervals including the
  baseline. Result timestamps sit inside these intervals. Workspace
  timestamps can widen them but cannot reverse the verified result
  order. The trial runner truncates elapsed seconds. Reject ties rather
  than imposing an order. This assumes an intact local workspace.
- Checked the remaining audit concerns. The baseline has null gains,
  losses and net. Inconclusive methods label any shared counts and
  withhold the contrast. The guide explains nulls. A capabilities test
  and the browser exercise confirm the change categories. Reason strings
  and platform and runner labels come from controlled vocabularies.
  Keep ordered source IDs in the private snapshot. Exact timestamps,
  identifiers and the evidence fingerprint stay out of portable reports.

## Acceptance

- `Terminal.test_intervention` uses a loopback provider double. The
  baseline scored 1/2. A control with one gain and one loss also scored
  1/2. The edited repeat scored 2/2 and the restored repeat 1/2. The
  regression response stayed identical, and saving made no additional
  calls. Also exercised partial evidence, invalid assignments, changed
  declarations, timing conflicts, retirement and aggregate exports.
- Installed the wheel offline and checked scripted DKAN and CKAN fixtures.
  Direct and Guided each shared two attempts per run with no change.
  Also exercised the nonzero example above on both platforms with fake
  answers. Roles were assigned for testing. No external portal, real
  model trial or actual metadata change was involved.
- With the fixtures stopped, checked both comparisons in Chrome on
  both workspaces. Covered keyboard use, reduced motion, table semantics,
  320/375/1024/1280 pixel layouts, reversed roles, selection reset,
  stale-save rejection and report reopening. CLI and browser snapshots
  matched byte for byte in HTML and Markdown for both platforms.
- Verified the route back to evaluation settings in empty states with
  zero repeats on DKAN and one repeat on CKAN.
- The initial 50 affected test groups passed in isolation. All 293
  affected reverse mutations failed as intended. Rechecked all 23 new
  reversals after review, including four additions, for 297 distinct
  affected mutations across the two passes. A repository-wide mutation
  sweep remains a pre-merge check.
- The full suite passed 2,708 tests. The next phase is 0.28c decision reports.

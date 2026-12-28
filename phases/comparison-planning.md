# 0.29 · Publisher acceptance and comparison planning

28 December 2026 · Base aa0da11 (published 0.12.0) · Critical for disclosure and launch integrity.
Codex owns docs, Python, clients, tests, integration and local execution.
Claude Fable 5.2 reviews contracts and threats. Claude Opus 5.6 reviews
operator experience and interpretation. Both reviewed a screened technical
summary independently before implementation. No checkout or portal access.

## Acceptance

Publishers can start at the published wheel and complete the offline
[exercise](../docs/first-use.md). Test operator instructions separately
from the human timing target. Both clients can save an optional immutable
plan for one named evaluation before any bound repeat, preview each role,
launch with current approval and inspect deviations in a decision report.
No training, real inference, portal edits, outbound site checks, external
pilot, changes to permissions, scoring or regression exits.

## Plan review

- Fable found risks around prior repeats, stale concurrent previews,
  skipped roles and deletion. Record prior repeat history, count extras,
  include the planned role in the preview digest and persist the binding
  in the first queued record. Protect active history. Use the existing
  strict timestamp check for evidence. Do not infer portal state.
- Opus requested simpler presets, explicit instructions for each role and
  an incomplete headline even if the regression check passes. Use a short
  sequence chooser within existing control limits. Never count unscheduled
  runs as replacements. Historical reports remain unchanged.
- Keep one plan per active evaluation. Disclose the scope of history
  explicitly. Retirement ends the plan. Do not imply knowledge of activity
  outside the retained evaluation, verified edits or blind selection.
- Rehearse failed, skipped and extra runs, an incompatible version,
  stale saves, anonymous exports and restart in both clients. Test the
  released starter independently from these new features.

## Integrated review and fixes

Codex screened the technical excerpts, diff and operator instructions.
The independent reviewers had no tools, test results to grade, portal
data, workspace files or model transcripts. Verified returned model IDs
`claude-fable-5-2` and `claude-opus-5-6` for plan, integrated and fresh
audit sessions. Both did static review. Codex ran all checks.

| Review over aa0da11 | Reproduction and impact | Disposition |
|---|---|---|
| Fable · security and contracts | Opening a step after a repeat passed a route label into `bindRegression`, which warned about a missing repeat. A library refresh rebuilt the panel, removing an open report and its saved link. | Keep step and extra routes out of the regression selector. Refresh the panel only when the plan changes. Rechecked after a polling interval in Chrome. |
| Fable · concurrent launches | An active job could appear to permit a second launch if relying on the button alone. | Dropped. `Workspace._existing` already refuses another job under the owner lock. Exact replay still returns the original ID. |
| Opus · launch timing | An immediate launch could consume a role in the previous finish second. The report would reject those runs forever. | Before enqueue, compare the current second with the baseline and all finished scheduled intervals. A rejected start consumes no slot. Tested a clock behind the previous finish. |
| Opus · disclosure | A count of skipped roles obscured loss of the edit. Previewing without a slot in the CLI had no warning. The observer script assumed a UI. | Name omitted roles and warn when no decision is possible. Disclose extra repeats in both clients. Added the CLI setup check and separated the task card from the worked example. |

Received seven integration findings, reproduced six in the reviewed paths
and dropped one. Fresh Opus fix audit and Fable operator walkthrough found
no blocking errors. Fable's conditional cases were checked against the
shared controller, active named evaluation validation in `variation.assess`,
fresh generated IDs on each save and partial report tests. Retain the
server-side revalidation if another client consumes a previewed step.
A stale browser preview may need reopening. Changing files outside the
workspace or using an older writer is outside the history guarantee.

## Local verification

- Verified the released 0.12.0 wheel checksum, installed a clean extracted
  copy offline and ran the neutral [participant card](../docs/publisher-task.md)
  with revision `c0cf7ade0f77`. Rehearsed desktop and mobile in isolated
  Chrome profiles. Browser downloads were byte-identical to the CLI
  example after stopping the server. No example entered Runs. Human
  setup, eight-minute task and twenty-second offline timings remain pending.
- Built and installed a development 0.13.0 wheel locally. Ran
  `tools/wheel_workspace_check.py` and `tools/wheel_publisher_check.py`
  against disposable DKAN and CKAN fixtures. Repeated publisher checks
  on copies seeded by the published 0.12.0 wheel. A simulated API link
  changed the finding from fail to pass and back, while both scripted
  methods stayed at two correct answers out of two. Old reports stayed
  readable. New repeats required a current baseline.
- Tested keyboard activation, reduced motion, 1440 px DKAN and 375 px
  CKAN in Chrome using the installed build. Saved plans in the Observatory,
  ran all three steps, inspected a partial decision, saved the complete
  decision and read the report from the attached CLI. In the other
  direction, created plans in the CLI, skipped the edit in the browser,
  ran an extra repeat and confirmed in both clients that no planned
  decision was available.
- `tests.test_planning` and `Terminal.test_comparison_plan` exercise
  limits, approval replay, interrupted, extra and omitted roles, stale
  saves and export privacy. `Terminal.test_partial_plan_reports` checks
  both HTML and Markdown when two controls finished but the last
  restoration is pending. The planned range stays unavailable and the
  existing regression result survives unchanged.
- Full suite with the validation extra passed twice, 2,717 tests on the
  integrated build. Added the two-control partial export case during
  the final run and verified it separately with the other three focused
  planning tests. All four passed. The CLI's standalone exit control was
  excluded when checking equality with the nested regression evidence.
- `tools/mutation_check.py --changed aa0da11` detected all 386 reversals,
  including the eleven new planning cases. The installed package matched
  the working source. Syntax, tracked diff and local documentation links
  passed checks. The full repository mutation sweep and release CI remain
  pre-merge and release work. No branch, package or report was published.

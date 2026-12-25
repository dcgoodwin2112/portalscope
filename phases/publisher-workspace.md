# 0.13 · Publisher workspace

22 December 2026 · Follow-up to [regression decisions](regression-decisions.md).
All three increments were [implemented and validated locally](0.13-validation.md).
See the [operator guide](../src/opendata_agent_check/workspace/guide.md#find-work-in-the-publisher-workspace)
for current commands.

## Observations before the change

The [initial review](observatory-review.md) exposed problems with trial
setup and identifying reports. The retest and evaluation work improved
the first path. A report type and two run IDs still leave a publisher
with work to do. In a private copy with two local portals, ten runs and
eight reports, recent regression checks had the same heading and UTC
minute. Identifying the right one required recognizing source IDs or
opening it. This is an interface observation from local testing.

The navigation contains seven destinations plus Preview plan. In
headless Chrome at 390 pixels the strip needed 551 pixels and had
359. Evidence was clipped and Reports and Preview plan started
offscreen. At 320 pixels Guidance also extended beyond the strip.
At 768, 1024 and 1360 pixels all destinations fit. The active run link
in the header is hidden at widths up to 1340 pixels. The existing
page itself fit the tested widths.

Claude Fable 5.2 independently prioritized identification, navigation
and CLI parity. Keep parity a condition of each increment. Start with
the evidence needed to distinguish reports before reorganizing routes.

## Delivered increments

| Order | Publisher task | Scope and acceptance |
|---|---|---|
| 0.13a | Find the right repeat and decision | In Runs, Evaluations and Reports, distinguish the saved decision, portal platform, runner, baseline and repeat. Test two snapshots for the same pair with different limits, two sites in one minute, retirement and a missing source. Full CLI listings and dashboard should agree. Compact output and exports keep private labels out. |
| 0.13b | Start a check or resume work | Make checks, question sets, evaluations, comparisons and reports easy to reach. Keep the active run and stop controls accessible on a phone. Preserve keyboard navigation, old links, attachment, review of limits and fresh model consent. Test an empty store and a populated one. |
| 0.13c | Reach a specialist tool when needed | Group discovery studies, guidance, evidence and study plans without losing contextual links from a run. Keep diagnostics adjacent to the result they explain. Verify the same tasks with a fresh CLI operator and the installed wheel. |

Use a fixed set of safe snapshot fields for future list summaries.
Do not infer an old decision from fresh limits or parse arbitrary
report bodies into list labels. Preserve the original snapshot on
reopening. The tested workflow lets an operator find the strict
decision, inspect a lost attempt and export the correct report without
starting a new job. Keep the external pilot deferred.

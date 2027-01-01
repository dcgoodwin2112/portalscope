# PortalScope project plan

**AI Agent Observatory** · 31 December 2026 · [Roadmap](ROADMAP.md)

## Current checkpoint

**1F accepted. The local build covers [2A verification](phases/verify-replay.md) and [2B live observation](phases/follow-journey.md). The [2C feasibility check](phases/discovery-feasibility.md) is complete.** Use the [verified core record](phases/verified-core.md#scope-review), [breaking changes](docs/reference.md#changes-to-supported-commands) and [experiment findings](docs/experiment-findings.md). Keep the draft and earlier 1A work separate. No publication, live studies or human sessions are scheduled.

## Active goal

Verify a known-table task, understand an attempt and retest one controlled change. An operator must be able to work from the CLI alone. The optional Observatory provides interactive investigation. A short finding and structured output must agree on what the evidence supports.

### Cleanup status

- **1A–1C** · The baseline, caller audit and safeguards for these cuts are in place. Recheck each affected reader, writer and authorization path before further removal.
- **1D** · Trimmed the public base. Kept the CKAN wording fix and selected fields consistently across portals.
- **1E** · Removed five root commands, eleven workspace operations and twenty options on retained commands. The CLI and Observatory use the same trial rules. Runs, Journey and Compare are the main destinations.
- **1F** · Owner accepted the [remaining readers and controls](docs/cleanup-dependencies.md#retained-boundaries) at `c826ed4`. See the [2A acceptance example](ROADMAP.md#2a-acceptance-example).

### Verification checkpoint

- **2A** · Select a known table, declare a comparison and review each attempt. The all-run finding and pairwise gate are separate. Use [the installed guide](src/opendata_agent_check/workspace/guide.md#forward-a-comparison-finding).
- **2B** · Use [Journey or CLI watch](src/opendata_agent_check/workspace/guide.md#follow-an-active-journey) during a trial. A display pause leaves execution alone.
- **2C** · Four authored questions tested a simple catalogue matcher. Two definite cases resolved with descriptions. Both ambiguous cases included an unrelated candidate. Keep the probe outside the product.

**Next decision.** Prioritize a human walkthrough of a known-table comparison. Ask whether an operator can locate a missing call, explain an inconclusive finding and choose a safe retest. If the next priority is independent discovery, agree on a new evaluation using held-out cases before authorizing model trials. No publisher deployment or public pilot follows from either exercise.

See [integrated checks](phases/follow-journey.md#integrated-verification) for test results, the repaired mutation target and the exact build boundaries.

### Cleanup decision

Recheck the [1F protections](docs/cleanup.md#exit-checks) at each removal. The owner accepted 1F on 31 December 2026. Human usability remains unmeasured.

## Shipped in 0.13.0 · A trustworthy publisher workflow

The [phase record](phases/comparison-planning.md) covers the development
build and automated checks. The [original starter](docs/first-use.md)
requires its historical build. The [0.13.0 exercise](docs/publisher-development.md)
covers planning and upgrades separately.

| Increment | Acceptance |
|---|---|
| 0.29a · First use, prepared | Run five independent publisher sessions. Record setup, explanation and offline access separately. Fix observed blockers. |
| 0.29b · Planning, implemented | Bind roles at launch, preserve gaps and distinguish manual selections from planned ones in both clients and exported decisions. |
| [0.29c · Continuity, implemented](phases/publisher-continuity.md) | Start a fresh test with the prior selection after upgrading. Keep histories separate and warn about missing MCP identity. Human observation remains open. |
| [0.29d · Publisher polish](phases/publisher-polish.md) | Distinguish comparison status from the baseline check and test [development tasks](docs/publisher-development.md) separately. |

When sessions resume, observe the released starter with five new operators. Rehearse the
upgrade separately using a disposable copy. Check whether publishers can
identify the correct series, explain a missing MCP pair and save a new
evaluation without treating history as a control.

See [installed integration evidence](phases/publisher-integration.md)
and [walkthrough fixes](phases/publisher-usability.md) for the release baseline.

## Shipped in 0.12.0

### Phase 0.28 · Evaluation reliability

| Increment | Publisher question | Scope |
|---|---|---|
| [0.28a · Repeat variation](phases/repeat-variation.md) | How much do answers change when I expect the same result? | Compare operator-selected repeats offline in both clients. Keep planned attempts, shared coverage, gains and losses visible. |
| [0.28b · Controlled comparison](phases/controlled-comparison.md) | Did the edited run move more than the unchanged runs? | Compare a declared intervention with unchanged controls on the same eligible attempts. Keep restoration and order visible. |
| [0.28c · Decision reports](phases/decision-reports.md) | What can I defend in a report? | Distinguish uncertainty, insufficient evidence and method exclusions without changing the regression gate. |

### Phase 0.27 · Onboarding

Can a new publisher finish one meaningful retest without a checkout,
model configuration or external site? [Implementation and acceptance](phases/publisher-onboarding.md)

| Increment | Scope | Acceptance |
|---|---|---|
| 0.27a · First use | Provide an installed synthetic DKAN example and clear paths to a portal check and existing work. | A clean environment outside the checkout can use the CLI and Observatory. No external calls, model grants or saved example runs. |
| 0.27b · Publisher improvement | Inspect the homepage, simulate one API link change and repeat with the same grant table. | The real discovery finding changes. The scripted count stays fixed. Both clients produce the same downloadable report with clear limits. |
| 0.27c · Acceptance | Validate the wheel, browser controls, keyboard and narrow screens. Prepare an offline handoff. | Check automated parity separately from a new human operator completing the exercise unaided within eight minutes and opening the fallback within twenty seconds. |

The first two increments and automated acceptance shipped in 0.12.0. The [unaided publisher and fallback timing](docs/first-use.md)
remain open before claiming human acceptance.

Keep an authorized real check a separate action. No trials, portal edits,
model installs or package publication are part of this phase. Do not
claim human acceptance from an automated run.

## Why compare repeats

The [suitability study](phases/profile-performance.md) tracked 48 planned
attempts on unchanged local grants. Only 21 of 24 pairs completed. Three
CKAN maximum answers were lost. Use repeated controls before attributing
movement to an edit. Adapt the [common comparison protocol](docs/validation.md)
to named evaluations without weakening the existing regression gate.
Keep the verified min/max study behind that work.

## Operating principles

The CLI and the optional Observatory must share evidence, limits, grades
and reports. Preserve recorded unknowns, count losses separately and keep
the core dependency-free. See [agent operations](docs/agent-operations.md),
the [operator guide](src/opendata_agent_check/workspace/guide.md),
[development workflow](AGENTS.md) and [review roles](REVIEWERS.md).

## Prior work

- [0.11.0 checkpoint and earlier phase index](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/release-011-history.md)
- [Publication review](phases/publication.md) and [checklist](docs/publication.md)
- [Previous presenter handoff](phases/demo-handoff.md) and [presenter card](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/demo-presenter.md) for the separate recorded demonstration
- [Design decisions](DECISIONS.md) and [earlier revisions](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/plan-history.md)

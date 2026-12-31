# PortalScope project plan

**AI Agent Observatory** · 31 December 2026 · [Roadmap](ROADMAP.md)

## Current checkpoint

**Planning complete. Cleanup execution and new development are paused.**
The [cleanup plan](docs/cleanup.md) supersedes the broad 1B benchmark
assignment and the previous sequence. Work by explicit prompt. Do not
launch the earlier 1B assignment. The previous 1A work remains a reference
until its retained changes are selected and verified. No merge, release,
human sessions, live portal work, inference or staging is implied.

## Active goal

Reduce the maintained product to the capabilities needed to observe,
verify and reproduce an agent journey. An operator must be able to do
the work from the CLI. The optional Observatory remains interactive.
Protect private evidence, general tests and publisher control.

**Next assignment when started** · Fable leads the read-only 1B inventory.
Use the [disposition tables](docs/cleanup.md#workspace-operation-disposition)
as hypotheses. Identify each consumer, test, stored format, permission
and package dependency. Challenge every proposed keep. Return the deletion
order, blocked cuts, findings register and release decisions. Astra checks
the inventory against the actual sources and package. Opus challenges
safety and compatibility. Do not start a new benchmark or redesign.

### Evaluation checks

Phase 1C protects existing behavior before deleting writers or shared
logic. Use small synthetic cases, independent blind judgments, known
good and bad results and explicit unknowns. Capture authoritative old
outputs on the public build. Record differences on the proposed build.
No broad corpus, production grader redesign or new event schema.

### Rotation checkpoint

After 1B and 1C check reproducibility, handoff cost, rework and missed
risks. Preserve independent non-author review of every affected boundary.
Astra coordinates the later deletion batches. Record the tested revision
and any unresolved exceptions before the [1F decision](docs/cleanup.md#exit-checks).

## Shipped in 0.13.0 · A trustworthy publisher workflow

The [phase record](phases/comparison-planning.md) covers the development
build and automated checks. The [published starter](docs/first-use.md)
is ready for independent observations. The [0.13.0 exercise](docs/publisher-development.md)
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

- [0.11.0 checkpoint and earlier phase index](phases/release-011-history.md)
- [Publication review](phases/publication.md) and [checklist](docs/publication.md)
- [Previous presenter handoff](phases/demo-handoff.md) and [presenter card](docs/demo-presenter.md) for the separate recorded demonstration
- [Design decisions](DECISIONS.md) and [earlier revisions](phases/plan-history.md)

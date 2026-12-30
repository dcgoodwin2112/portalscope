# PortalScope project plan

**AI Agent Observatory** · 30 December 2026 · [Roadmap](ROADMAP.md)

## Current checkpoint

**Phase 1A is ready for local PR review.** The [consolidation
record](phases/consolidation.md) maps the candidate to the public
base and records verification. Further implementation remains paused. Follow the [roadmap](ROADMAP.md) adopted
on 30 December 2026 and its [review assignments](REVIEWERS.md).
No scheduled goal is active. Phase labels are independent of releases.

Keep the catalogue wording and monthly source unchanged. Neither
intervention met its promotion rule. The [staging hold](docs/staging-decision.md)
stands. A scripted regression can test the diagnosis workflow but cannot
show a real agent benefit. Only publishers control deployment.

Use the [installed rehearsal](src/opendata_agent_check/workspace/guide.md#rehearse-discovery-offline)
and [publisher handoff](docs/publisher-handoff.md) on the unreleased build.
It retains the 0.13.0 version string. Check capabilities before relying
on new commands. Publication, release and starting 1B remain separate
decisions. Human acceptance remains open.

## Active goal

Help a publisher diagnose a failed question, choose a defensible next
step and detect a regression. The CLI and Observatory share one record.
The [project intent](INTENT.md) leaves deployment with the publisher.
The second assignment remains paused until separately started.

| Work | Driver | First reviewer | First handoff |
|---|---|---|---|
| 1A · Release readiness | Astra | Fable | Compare the release candidate against the published 0.13.0 baseline. Document exclusions and verify the complete workflow from installation through a decision on both platforms. |
| 1B · Evaluation validity | Fable | Astra | Own the independent offline reference cases, grading tests, rules and stopping criteria. Opus checks the methods and denominators. |

Keep 1B separate from the product candidate. Astra supplies a screened
record schema, validator and scorer entry points, aggregate rejection counts,
known omissions and file boundaries. Fable returns a versioned manifest,
synthetic inputs, provenance, expected states, attribution rules and tests.
Use the [phase template](phases/template.md) when starting each assignment.

### Evaluation checks

A fresh non-author labels a held-out sample blind. Record disagreements
and resolve or explicitly exclude disputed cases. Require the grader to
pass known good and bad controls. Preserve unknown causes. For future
rejections use safe reason codes and report the unknown share. Avoid
retaining raw queries. Astra independently reproduces the results in
a clean checkout. Apply the critical checks for grading changes.

### Rotation checkpoint

After 1A and 1B compare reproducibility, handoff time, avoidable rework,
missed defects and unaided operator outcomes. Keep the rotation if each
deliverable is independently usable. If handoffs dominate, narrow the
interface before starting Advisor work. Record any reassignment and
unresolved tradeoffs.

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

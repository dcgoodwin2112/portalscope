# PortalScope project plan

**AI Agent Observatory** · 26 December 2026 · [Product roadmap](ROADMAP.md)

The published baseline is [0.11.0](https://github.com/dcgoodwin2112/portalscope/releases/tag/v0.11.0).
The next proposed release is 0.12.0. Phase IDs below track development
independently of package versions.

## Current priority · 0.12.0 pre-release review

[Phases 0.27 and 0.28](phases/publisher-integration.md) are together in
the local 0.12.0 development build. The installed CLI and Observatory
exercise covers first use, a changed and restored homepage, repeat
variation, decision reports and an upgrade from 0.11.0. The exercise
uses temporary DKAN and CKAN fixtures with scripted answers.

The [guided walkthrough follow-up](phases/publisher-usability.md) covers
readable questions, related work links and explicit run roles. The
workspace and CLI keep the same evidence and comparison rules.

The proposed pre-release includes both phases for testing together.
The final guided walkthrough surfaced one more issue. A selected subset
can change a question's position. The Observatory now shows the source
number when it differs, matched by ID within the saved question set.

Review the full branch and run manual CI before release. Separately,
observe a [new publisher using the installed package](docs/first-use.md).
Record any assistance and the independent offline time. Keep staging
pilots separate.

## Phase 0.28 · Evaluation reliability

| Increment | Publisher question | Scope |
|---|---|---|
| [0.28a · Repeat variation](phases/repeat-variation.md) | How much do answers change when I expect the same result? | Compare operator-selected repeats offline in both clients. Keep planned attempts, shared coverage, gains and losses visible. |
| [0.28b · Controlled comparison](phases/controlled-comparison.md) | Did the edited run move more than the unchanged runs? | Compare a declared intervention with unchanged controls on the same eligible attempts. Keep restoration and order visible. |
| [0.28c · Decision reports](phases/decision-reports.md) | What can I defend in a report? | Distinguish uncertainty, insufficient evidence and method exclusions without changing the regression gate. |

## Phase 0.27 · Onboarding

Can a new publisher finish one meaningful retest without a checkout,
model configuration or external site? [Implementation and acceptance](phases/publisher-onboarding.md)

| Increment | Scope | Acceptance |
|---|---|---|
| 0.27a · First use | Provide an installed synthetic DKAN example and clear paths to a portal check and existing work. | A clean environment outside the checkout can use the CLI and Observatory. No external calls, model grants or saved example runs. |
| 0.27b · Publisher improvement | Inspect the homepage, simulate one API link change and repeat with the same grant table. | The real discovery finding changes. The scripted count stays fixed. Both clients produce the same downloadable report with clear limits. |
| 0.27c · Acceptance | Validate the wheel, browser controls, keyboard and narrow screens. Prepare an offline handoff. | Check automated parity separately from a new human operator completing the exercise unaided within eight minutes and opening the fallback within twenty seconds. |

The first two increments and automated acceptance are implemented in
the 0.12.0 development build. The [unaided publisher and fallback timing](docs/first-use.md)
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

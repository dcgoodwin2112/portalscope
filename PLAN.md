# PortalScope project plan

**AI Agent Observatory** · Revision 120 · 22 December 2026

PortalScope helps publishers check how AI agents use DKAN and CKAN,
investigate failures and evaluate a change against the same questions.
The terminal and the local Observatory share runs, grades and reports.
The [public repository](https://github.com/dcgoodwin2112/portalscope)
uses GPL-2.0-or-later. The project domain is `portalscope.dev`.

**Current package 0.10.0, pre-release.** The milestones below describe
work in the checkout. A completed local study does not publish a new
version or change the installed defaults.

## Current priority · Observatory workflow review

The 0.11 local milestone is [consolidated and tested](phases/0.11-validation.md).
The [final two studies](phases/verification-close.md) complete the planned
local verification work. Keep the external pilot on hold. Focus next on
how a publisher gets from a portal URL to a defensible decision.

| Order | Work | Acceptance |
|---|---|---|
| Now | [Observatory workflow review](phases/observatory-review.md) | Walk a fresh operator through a first check, agent test, matched retest and report on each platform. Identify the biggest obstacles before redesign. |
| Next | 0.12 · Repeatable regression evaluations | Run a named evaluation against an explicit baseline and emit machine-readable outcomes, thresholds and reasons for excluded comparisons. Give the owner control over CI. |
| Then | 0.13 · Publisher workspace | Make ordinary checks, questions, evaluations, comparisons and reports easy to find. Group specialist experiments separately. Preserve the same operations in the CLI. |
| Later | 0.14 · Native API and MCP | Compare matched questions across native, guided, MCP and eligible hybrid access. Record which evidence each agent actually saw. |
| Deferred | 0.11i · Optional publisher pilot | Only with separate approval, test one staging change under agreed request limits, verify restoration and report uncertainty. No public refresh during local evaluation. |

Keep the existing local models as anchors. Defer additional installations,
new benchmarks and recovery tuning until a specific product question
requires them. Apply the [shared workflow](AGENTS.md), independent
methods review and independent interpretation. Preserve short,
auditable checkpoints for future phases.

## 0.11 · What is ready

| Milestone | Status and evidence |
|---|---|
| [0.11a · Selection](phases/publisher-pilot.md) | Implemented. Choose datasets and resources, verify membership and preserve the resolved selection on repeat. |
| [0.11b · Independent discovery](phases/source-choice.md) | Implemented. Hide target IDs, compare plausible sources and require a supported fact. |
| [0.11c · Repeatability](phases/repeated-source.md) | Implemented. Match evidence, settings and questions. Keep unchanged controls and report losses. |
| [0.11d · Publisher decision](src/opendata_agent_check/workspace/guide.md#compare-repeated-title-edits) | Available locally from either interface. Report an inconclusive comparison when the evidence warrants it. |
| [0.11e–f · Real-data lab](phases/real-data-lab.md) | Verified locally. Each platform has the same six frozen files with 1,311 rows and 15 metadata-only alternatives. |
| [0.11g · Baseline](phases/cms-baseline.md) | Measured independent discovery and supported answers on the original local catalogue. |
| [0.11h · Publisher experiments](phases/0.11-evidence.md) | Completed locally. Test searchable measure names and specific titles. Keep experimental verifiers, recovery and schema restrictions separate from installed policy. |

Read the [validation record](phases/0.11-validation.md) for the release
boundary, operator acceptance and outstanding risks. The
[study history](phases/0.11-evidence.md) preserves the earlier
comparisons, including negative results and follow-ups.

## Operating without the dashboard

An agent or a human at a terminal should be able to set up a site, run a
readiness scan, prepare and verify questions, run and monitor evaluations,
compare the results and generate a report without opening Observatory.
The dashboard stays available for live inspection, exploration and review.
Both interfaces must use the same policy, run IDs, evidence and grades.
Keep the existing file-based commands and offline viewer usable on their own.

[Phases 6a–6d](phases/agent-operations.md) introduce `portalscope workspace`
for foreground studies, attached jobs, Discovery, authoring, private review
and reports. Use [the operator guide](src/opendata_agent_check/workspace/guide.md)
in a fresh session. Keep the registry and installed-wheel parity checks
alongside future dashboard work. The [operator acceptance follow-up](phases/agent-operations.md#operator-acceptance-follow-up)
covers explicit cross-model comparisons, unreachable scans and compact
output.

## Design and project history

- [Earlier grant, procurement and Observatory work](phases/observatory-history.md)
- [Original checker scope, design principles and adapter contract](phases/checker-design.md)
- [Revision history](phases/plan-history.md) and [decision log](DECISIONS.md)
- [Operating instructions](README.md) and [local research procedures](docs/real-data-lab.md)

Keep the core dependency-free. Both interfaces must honor the same
request limits, grants, refusal rules and privacy boundaries. Report
findings with evidence and distinguish untested, refused, unavailable
and incorrect outcomes. PortalScope does not rank portals publicly,
host customer results or edit a publisher's live data.

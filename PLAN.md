# PortalScope project plan

**AI Agent Observatory** · Revision 143 · 25 December 2026

PortalScope helps publishers check how AI agents use DKAN and CKAN,
investigate failures and evaluate a change against the same questions.
The terminal and the local Observatory share runs, grades and reports.
The [public repository](https://github.com/dcgoodwin2112/portalscope)
uses GPL-2.0-or-later. The project domain is `portalscope.dev`.

**0.11.0 development preview.** The last tagged pre-release is 0.10.0.
The [publication checkpoint](phases/publication.md) consolidates product
work through suitability and measured performance. See the
[changelog](CHANGELOG.md) for user-facing changes. Keep private research
separate and publish approved product increments at phase boundaries.
No package upload or new tag is part of this checkpoint.

## Current priority · Demo readiness

Pause new studies and the external pilot. Prepare an eight-minute
publisher walkthrough on reviewed local recordings. Use the existing
workspace, with CLI parity and a separate fallback when services are
unavailable. Keep the demo build independent of a package release.

| Phase | Focus | Ready when |
|---|---|---|
| [0.15a](phases/demo-readiness.md) | Curated workspace and frontend review · Rehearsed locally | Both portals’ recordings, inspection of a changed attempt and three saved reports work without live connections. |
| [0.15b](phases/observatory-design.md) | Publisher experience · Implemented and checked locally | Open the latest scan, inspect failures by layer, review a filtered set and its trial plan, name an evaluation and find the next test in a report. |
| [0.15c](phases/demo-handoff.md) | Walkthrough and handoff · Technical checks passed | Fresh operator choices, scripted replay, installed CLI and offline failover checked. Human rehearsal on the event equipment remains. |

Next, use the [presenter card](docs/demo-presenter.md) and
[offline briefing](docs/publisher-demo.html) for a timed rehearsal.
Confirm the event date before freezing the kit two days beforehand.
Limit changes after the freeze to blockers.

Codex coordinates implementation with Fable 5.2 and Opus 5.6 under
the [standing assignments](REVIEWERS.md). The next experiments below
remain parked until after the demo.

## 0.26 · Dataset suitability

[Publisher checks](phases/publisher-suitability.md) in the Observatory
and CLI use resource evidence captured during normal workspace scans.
Keep matches, contradictions and evidence gaps separate. Review the saved
summary before sharing. No automated interpretation of private requests.
The independent research corpus remains outside grading. Future discovery
evaluations require reviewed questions and contemporaneous evidence.

### 0.26b · Verify publisher changes

[Suitability comparisons](phases/suitability-retest.md) connect Publisher
fixes and CLI optimization advice to a repeat of the same selection.
Review requirements that became verifiable, resolved conflicts and lost
matches separately. The report describes observations on paired resources.

### 0.26c · Reusable suitability profiles

[Private requirements profiles](phases/suitability-profiles.md) let
publishers check repeated scans and different portals with the same
conditions. The Observatory and CLI share profiles. Site selection,
model permissions and grading stay independent. The new link to question
setup carries only scan context.

### 0.26d · Suitability and measured performance

[Compare suitability and answers](phases/profile-performance.md) connects
a saved profile and targeted scans to a fixed evaluation in the Observatory
and CLI. The local no-edit check on DKAN and CKAN found the grant table met
both requirements, but the agents returned no correct minima in 16 planned
attempts. The study measures this workflow and repeat variation only.

The per-attempt evidence view found no confirmed delivery of the minimum.
The maximum reached all 16 attempts but only seven answers were correct.

Next, compare a publisher-provided single-row minimum and maximum operation
with the existing paged access on fresh local questions. Keep an unchanged
control, verify the returned values independently and track discovery,
delivery and accuracy separately. Defer any live publisher recommendation.

## Publisher workflow and access methods

The 0.11 local milestone is [consolidated and tested](phases/0.11-validation.md).
The [final two studies](phases/verification-close.md) complete the planned
local verification work. Keep the external pilot on hold.
The [publisher retest workflow](phases/publisher-retests.md) now takes a
publisher from a failed check to evidence, a trial, a matched retest and
a saved report. [Named evaluations](phases/named-evaluations.md)
reuse this comparison contract in the Observatory and CLI.
[Regression checks](phases/regression-decisions.md) apply explicit
limits to completed repeats. A publisher can save the decision and
inspect lost answers even when overall accuracy stays level.
The [publisher workspace](phases/0.13-validation.md) now links saved
checks to the correct repeat, keeps active work reachable across views
and groups specialist studies under Tools. Both local portals passed
the scripted workflow. The scans also identified readiness issues.

| Order | Work | Acceptance |
|---|---|---|
| Validated locally | [Observatory review](phases/observatory-review.md) and [publisher retests](phases/publisher-retests.md) | Inspect a failed check and follow each gained or lost attempt to evidence. Generate and reopen reports from both clients. |
| Validated locally | [0.12a · Named evaluations](phases/named-evaluations.md) | Save a fixed baseline, review the exact selection and limits, approve each launch and inspect matched repeats. Tested on both development portals. |
| Validated locally | [0.12b · Regression decisions](phases/regression-decisions.md) | Check coverage and losses per method. Keep insufficient coverage and incompatibility distinct. Export decisions and opt in to a CLI gate. |
| Validated locally | [0.13a · Identify evaluations and reports](phases/publisher-workspace.md) | Find the correct decision across sites, repeats and limits without opening each report. Keep CLI listings useful and portable output private. |
| Validated locally | [0.13b–c · Publisher navigation](phases/publisher-workspace.md) | Make checks, questions, evaluations, comparisons and reports easy to find on desktop and phone. Preserve access to active work and group specialist experiments separately. |
| Implemented locally | [0.14a · Compare recorded access methods](phases/access-methods.md) | Compare Direct, Guided and MCP within one saved run. Surface missing attempts, gains, losses and recorded delivery. Use the same counts for Direct and Guided in the workspace and reports. |
| Validated locally | [0.14b · Local MCP trials](phases/live-mcp.md) | Register local DKAN HTTP and CKAN stdio profiles. Review limits and run generated questions from the CLI or dashboard. Both local portals passed scripted workflows, stop and restart. |
| Implemented locally | [0.14c · Inspect changed answers](phases/access-evidence.md) | Open a changed grade at the matched attempt. Compare initial guidance, preview delivery, clipping, complete rows and tracked values where recorded. Keep shareable reports aggregated. |
| Implemented locally | [0.14d · MCP row and field visibility](phases/mcp-visibility.md) | Compare rows returned, whole rows prepared, non-null values, missing fields and delivery. Test DKAN HTTP and CKAN stdio. Keep report counts aggregated. |
| Implemented locally | [0.14e · Target-row visibility](phases/grant-order.md) | Inspect exact values, confirmed row IDs, native cutoffs and unknown delivery separately for unique minima and maxima. [Grant order study](docs/grant-order.md) compares both positions on both portals. |
| Validated locally | [0.14f · Counts and page boundaries](phases/grant-boundary.md) | [432 additional trials](docs/grant-boundary.md) separated target delivery from accuracy. Count totals varied with tool success. The delivery drop across 100 rows held on both portals. The extra accuracy drop held on CKAN only. |
| Validated locally | [0.14g · Optional next-page guidance](phases/grant-pagination.md) | [384 additional trials](docs/grant-pagination.md) found gains past the first page and losses on it. MCP counts tracked delivery of the total. No copy consistently led. Keep hints off by default. |
| Validated locally | [0.14h · Running extrema and count guidance](phases/grant-retention.md) | [624 primary attempts and 48 separate diagnostics](docs/grant-retention.md). Count guidance improved 69/96 to 86/96. Running extrema tied the earlier hint overall. Both remain optional. |
| Validated locally | [0.14i · Minimal count and fixed pages](phases/grant-fixed.md) | [288 fresh trials](docs/grant-fixed.md). Gemma attempts with refused row calls fell from 39/48 to zero. GPT-OSS lost two correct counts. A reminder failed to protect first-page answers. Keep both options experimental. |
| Proposed | Verify the calculation across pages | Compare a verified aggregate with combining per-page extrema in code. Measure page coverage, independent browsing and output truncation separately. |
| Proposed | Check unfamiliar totals | Replicate the smaller signature on new counts. Measure GPT-OSS invalid limits, declines and cost before changing defaults. |
| Proposed | Explain CKAN comparison exclusions | Distinguish missing portable program identity from missing graded attempts. Investigate a private workspace comparison bound to the approved runtime without weakening portable checks. |
| Demo | Walk through the evidence | Inspect a scripted gain and loss, a short page and a clipped preview with the publisher. Check whether the distinction between coverage and delivery is clear. |
| Deferred | Hybrid trials | Require one verified site, dataset binding and enforceable shared limits across both routes. Keep aggregate tools explicit. |
| Deferred | 0.11i · Optional publisher pilot | Only with separate approval, test one staging change under agreed request limits, verify restoration and report uncertainty. No public refresh during local evaluation. |

The [historical experiment review](phases/historical-findings.md)
shows why the Observatory separates finding a table, receiving evidence,
finishing an answer and citing the right records. Preserve paired gains
and losses by model and site. Keep previously unrecorded stages unknown.

The [overnight reliability review](phases/overnight-reliability.md)
verified all 5,300 mutation checks and reconciled request counts across
the workspace, CLI and reports. Previously saved reports retain their
original content. Generate a fresh report for separate direct and MCP
request totals.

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

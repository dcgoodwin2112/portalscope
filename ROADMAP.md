# PortalScope roadmap

**Adopted 30 December 2026 · 12–18 month direction**

[Project intent](INTENT.md) · [Current checkpoint](PLAN.md#current-checkpoint) · [Review roles](REVIEWERS.md) · [0.13.0 pre-release](https://github.com/dcgoodwin2112/portalscope/releases/tag/v0.13.0) · [Release notes](CHANGELOG.md)

## What a publisher should get

A publisher should be able to ask **“Why did the agent miss this question, who can do something about it, and how will we know if it happens again?”** An agent can do the whole job from the CLI. A human can open the same record in the Observatory, challenge the recommendation and export the evidence. Either can continue where the other stopped.

A useful decision can be *leave the portal alone*. Suppose an agent asks for annual payments and the client blocks its search before sending it. The report should show that boundary, route the next test to the tool owner and withhold a metadata draft. If a valid fixed query later loses the payments dataset, show the lost result and ask the publisher to investigate indexing. Neither observation establishes that changing the title will fix an answer.

## Starting point

The [0.13.0 pre-release](phases/comparison-planning.md) supports planning
a comparison, identifying missing attempts and starting a fresh series
after an upgrade. Independent publisher acceptance remains open.
The phases below describe planned work. Before recommending an edit,
establish that the request reached the portal and the evaluation can
distinguish an unsupported answer from missing evidence.

## Sequence and accountable leads

The horizons are planning ranges. Revisit later assignments at each checkpoint. Phase labels are independent of release versions. Move on evidence, and advance independent rows in parallel. Each row names one driver and the first independent reviewer. The driver owns the design, code or study, tests, documentation, fixes and handoff.

### First 90 days · Make the diagnosis trustworthy

| Outcome | Driver | Review | Evidence to move on |
|---|---|---|---|
| 1A · Explain a failed question | Astra | Fable | Reconcile the candidate against 0.13.0. Classify each change for inclusion, deferral or removal. A fresh operator installs the candidate, diagnoses a failure on each platform, switches clients in both directions and reopens the report offline. Keep negative findings visible. Publication is a separate decision. |
| 1B · Check the evaluation itself | Fable | Astra | Deliver a versioned, executable offline reference set and grader tests. Distinguish valid, blocked, empty, ambiguous and confirmed-absent cases. Include known good and bad answers, wrong-source numbers and unknown causes. Pass the [independent checks](PLAN.md#evaluation-checks). |
| 2A · Make the first decision unaided | Fable | Astra | Provide runnable examples, a candidate task and an observer sheet. Fresh operators identify the stop, responsible party and appropriate next test or reason to wait without coaching. Revise repeated barriers before expanding the interface. |
| 2B · Distinguish client limits from portal behavior | Astra | Fable | Replay 1B through realistic search on disposable DKAN and CKAN fixtures. Show which requests actually arrived. Label context-only, download-and-compute and connected MCP access separately, with assistance explicit. Mark unsupported profiles untested. |

Once implementation is authorized, start 1A and 1B together. Draft 2A against the pinned candidate, freeze its task after triage and run 2B against accepted cases. Begin model-free regression examples as soon as the candidate is pinned. No model run is required to start.

**Publisher validation remains open.** Keep the [first-use exercise](docs/first-use.md) and [upgrade exercise](docs/publisher-development.md) separate. Keep the five first-time publisher sessions tied to 0.12.0. Test the candidate separately and never pool builds. Record unaided completion, correct interpretation, inappropriate edits, time and who could authorize the next step. Automated rehearsals cannot establish publisher acceptance.

### Months 3–6 · Choose the next action and catch regressions

| Outcome | Driver | Review | Evidence to move on |
|---|---|---|---|
| 3A · Catch a lost result | Astra | Opus | Extend the existing CLI regression gate with a repeatable CI example. A seeded loss triggers a finding, unchanged controls stay quiet, a compatible patch preserves the baseline and changed semantics require a fresh series. Show missing checks separately. |
| 3B · Choose what to test next | Fable | Astra | Own the Advisor rules, executable examples and versioned output. Group by responsible party and order by strength of evidence, distinct questions affected, risk and effort. Show the reason for each position. Withhold edits on unsupported cases. |
| 3C · Carry the decision across clients | Astra | Fable | Use the same Advisor result in CLI JSON, Observatory and offline report. A fresh operator can challenge the evidence, assign the work, reject a draft and reproduce the rationale without silent reranking. |

Run 3A independently of the Advisor. Check fixed searches and readiness often. Keep model comparisons opt-in, separately budgeted and dependent on validated cases and compatible profiles. Separate portal, data, client and model changes. Flag confounded comparisons.

For 3B, distinguish evidence measured here, evidence from another setting and general guidance. Include the publisher, platform maintainer, client developer and unknown owner. Offer an inert reproduction packet for an upstream issue. Do not file it automatically. Require 1B and the relevant 2B evidence before freezing the rules. Test abstention on absent, ambiguous and unknown-cause cases. A diagnostic next step is useful even when benefit is unmeasured. Never present a universal score or predicted uplift.

### Months 6–12 · Test relevance outside the original benchmark

| Outcome | Driver | Review | Evidence to move on |
|---|---|---|---|
| 4A · See what happens before arrival | Fable | Astra | Design a privacy-minimal, voluntary observation record for an assistant starting without a portal URL. Record source cited, answer support and unknowns. Demonstrate on synthetic examples. An observed citation cannot establish a visit or causal effect. |
| 4B · Establish a read-only baseline | Astra | Fable | On one separately authorized portal, run bounded checks with agreed routes, limits and stop conditions. Separate direct observation from operator reports. Document what could not be measured. No intervention required. |
| 5A · Compare access and meaning | Fable | Astra | Select one recurring failure. Compare the smallest relevant alternatives from field documentation, native aggregation, summary publication and connected tools. Deliver a matched local decision report and an inert draft or a documented reason to abstain. |
| 5B · Supply any missing execution support | Astra | Opus | Only if 5A requires it, implement a narrowly scoped adapter on disposable fixtures after review of the protocol. Verify permissions, parity, costs and failure handling before collecting results. |

4 and 5 can proceed independently. Move observation earlier if a willing publisher and appropriate permission become available. Use source labels for synthetic questions, publisher-provided questions and approved de-identified requests. Keep raw logs out of scope.

Before another intervention study, require the applicable 1B and 2B checks, a decision that could change, a stronger local comparison where feasible and authorized, and a frozen protocol. Count supported answers, regressions, unsupported claims, requests, tokens, elapsed time and missing starts. Include unchanged repeats, unseen questions and out-of-scope controls. Keep native access, connected access and assistance separate. If the proposed mechanism never triggers in a small screen, stop. Reopen only with a different, decision-relevant premise.

### Months 12–18 · Conditional verification

**6 · Verify one publisher-controlled change. Astra drives. Fable reviews. Opus independently audits the safeguards.** Keep staging on hold until there is replicated local benefit, a willing publisher, explicit scope, a baseline, request limits, acceptance criteria and rehearsed rollback. The publisher alone deploys and restores. PortalScope measures and reports keep, revert or inconclusive. If no change qualifies, improve monitoring and handoff instead. Expand beyond DKAN and CKAN only for a concrete publisher need and a reusable conformance test.

## Decisions and boundaries

After 1A and 1B, [review the rotation](PLAN.md#rotation-checkpoint) and adjust
the division of work before expanding it. Keep [phase assignments](#sequence-and-accountable-leads)
here, current status in [the plan](PLAN.md) and execution evidence in phase records.

Preserve the dependency-free core. Keep portal checks read-only and run
interventions on disposable copies. Never apply proposals, host findings or
rank sites publicly. A passing check cannot certify an agent answer. Keep
experimental guidance optional until repeated evidence supports a change.

Adoption sets direction only. Recruitment, model runs, external access,
publication and staging each require the applicable permission. Publishers
alone control deployment. Keep private research and recordings separate
from the product.

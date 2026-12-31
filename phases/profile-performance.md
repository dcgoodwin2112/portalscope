# 0.26d · Suitability and measured agent performance

25 December 2026 · Base ac85e1e · Critical for grading and disclosure.
Codex owns the shared assessment, CLI, UI, tests, documentation and all
local execution. Fable 5.2 reviews contracts and threats. Opus 5.6 traces
the operator path and audits fixes. Codex checks every outgoing technical
excerpt. No portal records or private model output for reviewers.

## Plan and acceptance before trials

Test whether a publisher can reliably connect suitability to named agent
repeats on both local portals. Hypothesis for this workflow check is stable
suitability without edits. Answers may vary. Hold one existing synthetic
grant table per portal fixed using the original 202-row pagination fixture
and previously verified question fingerprints. Target only that resource.
Generate portal-verified row count, minimum and maximum amount questions.
Profile requires CSV and a successful datastore query. Require the same
resources and versioned evidence, fixed question set and runner settings.
Do not disclose the profile to models. No portal edits or public requests.

Use the registered local Gemma 4 E2B and GPT-OSS 20B, two attempts per
question with guided fetch and the adapter guide. No aggregate tools,
traces or recovery interventions. Sequential baselines in Gemma then
GPT order for DKAN, reversed for CKAN. Reuse the sample and reverse
the baseline order on repeat. One rescan per site, four named repeats,
48 planned attempts. No replacement of failed or missing attempts.

Report per model and method. Only identical question and answer fingerprints
and completed attempt pairs can contribute to accuracy. Count no-answer
as unsuccessful. Show missing and unverified slots, paired gains and losses,
and independent resource totals. A higher or lower matched count with
complete coverage describes movement only. Partial coverage is inconclusive.
Reject mismatched settings, source or chronology. No causal conclusion,
platform ranking or inference about untested resources. Exercise actual
metadata transitions on disposable doubles independently.

Fable and Opus flagged order, drift, ceiling effects, small groups, private
identifiers and denominator shrinkage. Keep changes in both directions
visible, require explicit IDs and use aggregate exports only. No claims of
anonymity. Confirm both clients read the same saved data without inference.

## Implementation and operator path

A named repeat, a later scan and a private immutable profile are the
three inputs. The original scan comes from the fixed question set. No
extra portal or model requests are made during comparison. Start from
**Evaluations → Compare suitability and answers** or a paired suitability
result. The terminal operation is
`workspace performance REPEAT --scan RESCAN --profile PROFILE --save`.
The installed [guide](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/src/opendata_agent_check/workspace/guide.md#compare-suitability-and-answers)
covers the setup and report boundaries.

The assessment checks the current targeted selection receipts and scan
order, uses the existing named regression checks, joins questions to
selected dataset and resource keys, then reconciles per-method counts
against the regression comparison. A stale revision cannot earn credit.
The private view connects verified minimum and maximum questions to the
strongest confirmed observation in the existing target tracker. A value
alone cannot establish row identity. Missing observations and incomplete
negative coverage cannot establish absence.

## Local results

Both grant resources met the CSV and API requirements on both scans.
No change was recorded in the metadata fields compared. All six questions
matched the original reference fingerprints. We observed 44 completions
in 48 planned attempts. The four limit outcomes left 21 of 24 paired
slots. No runs were replaced.

| Portal | Local model | Correct / planned | Correct on matched slots | Limits | Lost slots |
|---|---|---|---|---|---|
| DKAN | Gemma 4 E2B | 3/6 → 3/6 | 3/4 → 3/4 | 0 → 2 | 0 |
| DKAN | GPT-OSS 20B | 2/6 → 2/6 | 2/6 → 2/6 | 0 → 0 | 0 |
| CKAN | Gemma 4 E2B | 4/6 → 2/6 | 4/5 → 2/5 | 1 → 1 | 2 |
| CKAN | GPT-OSS 20B | 4/6 → 3/6 | 4/6 → 3/6 | 0 → 0 | 1 |

There were no gained slots. Both Gemma comparisons are inconclusive.
The three lost slots were all CKAN maximum questions. This is one
unchanged repeat, and independent attempts can differ even when paired
by ordinal. The profile verifies declared format and an API query.
It cannot certify complete retrieval or correct computation.

A follow-up inspection of existing measured replies found these patterns.

| Question | Correct | Wrong | Limited | Observed delivery |
|---|---:|---:|---:|---|
| Count | 16 | 0 | 0 | No extremum tracking applies |
| Minimum | 0 | 13 | 3 | 5 beyond the cutoff, 11 without a match in measured previews |
| Maximum | 7 | 8 | 1 | Row and value matched in all 16 attempts |

No measured extrema attempt had a flagged unmeasured data call.
Confirmed exposure cannot demonstrate that a model used a value. These
observations motivate a controlled local test with an independently
verified one-row operation and unchanged control. There was no metadata
treatment on the model sites. A disposable CKAN fixture separately moved
from a declared format conflict to a match while its scripted answer
remained correct.

## Review and validation

Codex authored the implementation, tests, operator materials and study
scripts. Verified tool-free reviewers `claude-fable-5-2` and
`claude-opus-5-6` each reviewed the design and risks, integrated code,
fixes and visibility addition in independent static sessions. They
received scoped technical excerpts only. Codex performed all local
execution and verified model counts separately from stored trial slots.
No evaluated agent reviewed its own work.

* Fable challenged stale grading, joins, timing, private output and
  duplicate slots. We check the recorded finish time as well as elapsed
  time. A signature is already checked on both receipts. The selection
  validator rejects reused resource IDs across datasets. Tests cover
  running rescans, wrong references, missing matches, stale fingerprints,
  duplicate slots and aggregate export omissions.
* Opus flagged misleading matched-only scores, untested resources and
  independent attempts. We lead with correct out of planned, separate
  the tested cohort and show coverage, slot movement and finished repeat
  history. The history count includes earlier repeats. It does not
  represent eligibility. Profiles cannot be edited in place. A deleted
  profile cannot authorize a new summary. Source IDs remain in private
  report records only.
* Both reviewers queried delivery bounds and priority. The existing
  tracker rejects invalid question numbers, validates states and returns
  a single strongest observation. The adapter checks the trial index
  and slot. Confirmed values survive partial coverage. Real tracker tests
  check out-of-range numbers and both call orders. Unknown evidence
  always stays separate from a measured negative.
* Installed wheel tests passed for DKAN and CKAN doubles including
  standalone and attached operation. Independent local result checks
  covered all 48 attempts and the 32 extremum observations. Authenticated
  Chrome exercised both portals and models, paired scan navigation,
  input invalidation, summary creation, keyboard, reduced motion and
  375 and 1440 pixel widths. The review workspace and combined report
  are private and outside version control.
* The changed mutation check and focused reruns together killed all 282
  affected mutations, including 20 new ones. The first pass found two
  stale mutation anchors and two tests masked by receipt validation.
  Re-signing the disposable test receipt isolated the replay checks.
  The full mutation sweep remains a pre-merge check.
* The full discovery run passed 2,697 tests. The final focused run
  passed all 18 target, performance, terminal scenario and registry
  checks, including the additional real-tracker integration test added
  after discovery started. Missing-profile and unavailable-evaluation
  browser states also passed on a separate copy.

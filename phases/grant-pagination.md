# 0.14g · Explicit pagination and MCP count replication

23 December 2026 · Critical · Base efdb146. Codex implements workspace
and CLI controls, instrumentation, local fixtures and paired analysis.
Fable 5.2 reviews plan, threats, integration, fixes and anonymized results.

## Before observations

Test a default-off PortalScope-generated next-page instruction against
fresh untreated trials on the exact 0.14f 95/105 copies. Use both
generated minimum and maximum questions. Compare the target at 105
as primary and 95 as a check for harm on first-page answers. Keep
Direct, Guided and MCP, three attempts per method, two copies,
two conditions and four model/site combinations. Expect 288 trials.
Alternate treatment first by copy and model/site. Hold inputs,
question keys, tool menus and data previews fixed. Require page and
order preflight and frozen fingerprints before and after each block.
First page vs boundary hypothesis comes from 0.14f. No change to MCP
or native servers. Guidance is a client simulation.

Offer one concrete next offset on eligible successful, intact,
nonempty unfiltered pages for the selected table when a reported
total exceeds rows covered. Never include a target, answer, raw
field, URL or tool-supplied instruction. No automatic page fetch or
extra budget. Do not skip clipped or partial rows. Use zero for an
omitted offset only for supported profiles with a first-page default.
Keep the intervention explicit in dry runs, saved settings and reports.
Track preparation, delivery and a subsequent request separately. Keep
private diagnostic counts and fixed labels, no raw traces or replies.

Replicate the count discrepancy with two freshly created resources
per site with identical order, metadata and bytes apart from necessary
identifiers. Reverse the opaque handle assignments across portals.
Run MCP-only counts with three attempts per copy/site/model, reversing
copy order in a second wave. Include the two existing resources as
concurrent comparators subject to the same schedule, 96 attempts total.
Audit confirmed 202 totals, row calls, wrong resource arguments,
samples, refusals and server errors separately. Do not attribute a
cause to error text. Only use local disposable sites and create-only
admin with collision, queue and sample checks. Never replace data.

Use 0.14f local Gemma 4 E2B and GPT-OSS 20B, 32,768 context,
4,096 reply tokens, eight tools, twelve turns and unchanged sampling.
One second between portal calls, 200 native requests, 3,600 seconds
and two million tokens per block. Verify dry-run endpoints, recipients,
profile, bounds, hashes, admission, return order and all 202 records.
No aggregate tools, assisted recovery, new dependencies or public runs.

Match by model, portal, copy, method, operation and attempt for guidance
and within wave by model, site, method and attempt for count copies.
Report all scheduled outcomes including interruptions as unsuccessful,
paired graded accuracy excluding interruptions, and delivery for pairs
measurable on both sides. Count wrong and no answer as misses.
Retain unmeasured calls as unknown. Report cross-resource attempts and
exclude confirmed foreign reads from clean pairs. No outcome retries.
Quarantine drift or failed admission. No generalization beyond these
repeated local trials.

Require more 105 answers correct with guidance on both portals, a net
gain greater than 1 per 12 pooled scheduled attempts and a positive
paired graded difference for an accuracy signal. Report losses at
95, by model and route, including reversals. Separately test for more
confirmed follow-up pages and more verified target deliveries.
For each count pair flag the same copy leading in both waves by more
than 1/12 in each, and check first vs second and within-copy changes
with the same rule. A stable association with one identifier cannot
establish why. Small or contradictory differences remain inconclusive.

## Plan review

Fable prompted an additional preflight on both sites and all
methods, using the existing scripted solver to check the exact
next offset, omitted-offset behavior, final pages and unchanged
data. Use the same first-page request for each positive control.
Include all eligible scheduled attempts even if the model's own
calls do not elicit an instruction. Report reach and budget losses
separately. An incomplete recording cannot establish delivery.
Use independent model conversations, with normal local inference
caching. Restrict to registered local portals and ordinary generated
extrema questions with no trace or extra tools. Never take offsets
from text, expected answers, tool limits or other resources.

## Implementation and review

The pre-observation section above was frozen before running models
(SHA-256 `cd2610f33d3ad5fb0cc20c8cffb3024c4dd97bfef0151b464d4d82c4c63e8180`
for the original phase file). [Results and follow-up](../docs/grant-pagination.md)
include both fresh arms and both count waves. The schedule is in
`tools/grant_pagination.py`. For the normalized pairing logic and its
tests use the [0.13.0 analysis](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/tools/grant_pagination_analysis.py)
in its original checkout. The local runs used the workspace
CLI. No private workspace, model reply, resource ID or host is needed
for the committed tests.

Codex implemented the feature, local experiment and validation on
efdb146. Fresh Claude Fable 5.2 sessions reviewed the plan, scoped
diff, security fixes, installed instructions and anonymous totals.

- The paired CLI test reproduced a loss of native coverage when a client
  note changed. Keep the original result for measurement. Verify equal
  tool data, requests and observations with the hint enabled and disabled.
  A scripted local check initially compared entire response envelopes.
  Comparing the actual ordered rows confirmed that omitted and zero
  offsets returned the same data.
- Review raised foreign resources, repeated offsets, untrusted arguments,
  masking and malformed settings. Narrowed row arguments, matched the
  resource and tool, validated integer offsets and rejected incompatible
  protocol markers. Record the resource comparison even when execution
  is refused. The older redaction test caught a missing condition in
  a partial journey. The lookup now tolerates this. The frozen live
  runner always supplied the condition. Subsequent dashboard labels and
  guide changes left the experiment unchanged.
- No state accumulation was found in either observer. The existing
  native parser rejects duplicate parameters. The legacy baseline merges
  defaults and CKAN uses the same metadata builder across these copies.
  Existing controls plus tests addressed these concerns. The fixture
  mutation check caught an ambiguous test that could pass on a slug
  collision. It now verifies rejection before connecting.
- The fresh audit found no outstanding security issue. It highlighted
  repeated hints, clipped follow-ups and changed projections. A matching
  later return is deliberately counted once per outstanding offset.
  Report prepared notes, subsequent replies, matching returns, verified
  page deliveries and target evidence separately. The Journey explains
  skipped hints. A match cannot demonstrate compliance or intent.
- Operator review led to explicit approval, show and compare instructions.
  Fable independently identified the row 105 gain, row 95 loss and
  inconclusive copy differences. The apparent MCP row/value discrepancy
  reflects 11 value-only matches and three with a verified ID at row 105.
  Both reviews favored keeping the control and investigating budget
  losses and missing evidence.

## Validation

All 24 scripted trials passed across both copies, both sites and three
methods. They checked omitted, zero, 100 and 200 offsets, including
the final two rows. Checked local recipients, approval bounds, question
fingerprints and the complete ordered records before and after each
block. The two new count resources per site used create-only local
fixtures after the pagination runs finished. No outcome was retried.

Reconciled 384 attempts and 788 call records with saved results.
Verified 48 report snapshots in both HTML and Markdown through an
offline-installed wheel. Installed CLI checks passed for DKAN and
CKAN. Keyboard and reduced-motion checks at 1360 and 390 pixels
covered setup, disabling hints with trace selection, saved journeys
and report previews. Both standalone summaries passed layout checks.
The full suite passed 2,658 tests and detected all 5,465 reversals,
including 872 affected by this change.

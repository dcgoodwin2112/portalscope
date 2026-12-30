# 0.33 · Does the dataset still appear in search?

Verified locally 30 December 2026 · Implementation base `613671e` ·
Critical review for request boundaries and disclosure.
Human acceptance is deferred. The [staging hold](../docs/staging-decision.md)
stands. No release, external portal access or model study.

## Result

The installed CLI detected all four deliberate losses on real local
indexes. The same phrases found their targets again after restoration.
Each cell counts hits in two passes. A and B always use the same target
within one row. Each row uses a different synthetic dataset.

| Native fixture | Term removed from description or notes | Original A / B | Changed A / B | Restored A / B |
|---|---|---|---|---|
| DKAN 4.1.6 | A | 2 / 2 | 0 / 2 | 2 / 2 |
| DKAN 4.1.6 | B | 2 / 2 | 2 / 0 | 2 / 2 |
| CKAN 2.11.7 | A | 2 / 2 | 0 / 2 | 2 / 2 |
| CKAN 2.11.7 | B | 2 / 2 | 2 / 0 | 2 / 2 |

All changed losses here were empty responses. The ninth-place case
was simulated. These fixtures show that the tool can detect this change.
They cannot estimate how often real edits cause losses, prove an index
is ready from the search result, or predict an agent's answer.
See the [installed workflow](../src/opendata_agent_check/workspace/guide.md#check-local-search-visibility)
and [validation record](#validation-record).

## Frozen goal

Starting from the installed CLI and a targeted scan, let an agent check
whether the same dataset still appears in the first eight native search
results for each of two public phrases. Save a baseline, repeat the check
after a change, distinguish a reproducible loss from an inconclusive
comparison and verify restoration. Show the same evidence and next step
in the read-only Observatory view and an offline brief. Prove this on
fresh disposable DKAN and CKAN installations with no model calls.
Publishers retain control over changes. Stop at a verified local handoff
or a documented blocker after completing all independent work.

**Example.** A publisher searches for “rental repairs” and “housing
maintenance”. Both phrases returned the same dataset on two baseline passes. After a
description change, only the first still finds it. The second returns
eight other datasets twice. The original ID still resolves. Report the
loss for the second phrase at this depth and ask the catalogue operator
to inspect the change and indexing. A ninth result would be outside the
window. We have no evidence about what an AI agent would ask or answer.

## Why this comes next

[0.32](discovery-diagnosis.md) interpreted supplied observations. Its
four independent agent operators needed additional evidence before
assessing the draft. This phase collects one missing observation directly
and makes it reusable. A search check can run even when an edit is
unjustified. It cannot establish equivalence, approve a draft or turn a
search hit into an agent answer.

The earlier private comparison found both pre-search validation failures
and accepted queries with different results across platforms. An operator
phrase and a model's proposed tool call follow different rules. This phase
tests the former. Preserve old study records and unexplained causes. Defer
prospective model validation receipts to their own authorized protocol.

## 0.33a · Define the claim and freeze an independent test

Codex owns product code, integration, local execution and the final call.
Before implementation, get independent contract and threat reviews from
Claude Fable 5.2 and Claude Opus 5.6 under [the workflow](../REVIEWERS.md).
Use separate sessions for seeding cases, writing the expected decisions,
operating the installed CLI and auditing results. Reviewers receive only
authorized technical material. Store fixtures and results privately.

1. Freeze the expected outcome for a target displaced to ninth place,
   the same visible list after a failed request, and a replacement dataset
   with the old title. Only the first can demonstrate a bounded loss.
2. Fix the matrix below, slot order, budgets, native fixture versions,
   identities, interventions, indexing checks, restoration rules and
   scoring key before testing. Use unrelated development examples. Seal
   one primary and one disjoint reserve set. Use different phrases, IDs,
   result order and decoys. Keep case names and answers out of runtime.
3. An independent oracle sees the fixture truth and captured requests.
   It must not call the product parser or derive expected answers from
   product output. Give the product only a normal scan, inputs and HTTP
   responses. Cover every closed reason code separately with unit cases.

| Frozen family per platform | Expected outcome |
|---|---|
| Two stable hits, including changed order | Retained at depth eight. No rank alarm. |
| Only phrase A loses its hit to a valid empty page | Loss for A if all comparison checks hold. |
| Only phrase B loses its hit to a valid full page | Loss for B, even if the evaluator knows it is ninth. |
| Both phrases lose their hits | Show both observations. Investigate the shared change. No isolated loss. |
| Baseline never had the target for one phrase | No established hit to lose. Show any new hit separately. |
| Disagreement across unchanged or current repeats | Inconclusive. Preserve all observations. |
| Same title under another identity or reused handle | Incomparable. Resolve identity before retesting. |
| Different definition, scan binding or stale approval | Refuse mismatched execution or comparison. |
| Invalid local phrase or missing permission | No requests. Distinct input and permission reasons. |
| Explicit rejection, rate limit, access refusal or redirect | No search result. Keep reasons distinct. No follow-up traffic. |
| Timeout, interruption, truncated or contradictory response | Unknown where attempted. Unstarted slots remain unstarted. |
| Restored field with a stale index | Restoration unverified until both searches and identity recover. |

Twelve families on each platform per set. Test variants within families
individually, including duplicate IDs, ignored limits, inconsistent totals,
HTTP 200 error envelopes, fuzzy fallback and partial work. A family passes
only if all its variants pass. Report variant totals and family totals.
A rule that always abstains must fail both positive loss families.

## 0.33b · Collect a bounded native search receipt

Implement one opt-in CLI workflow with create, preview, run, compare and
export operations. Expose capabilities and examples in the installed guide.
Working command name is `workspace search-check`. Reuse existing approval,
cancellation, request logging, storage and redaction paths. Do not change
the semantics of `workspace regression`, Discovery, scans or offline
`metadata-plan`. Existing Discovery restricts search to identifiers.
Preserve that restriction. Keep the core dependency-free.

- Require a finished local targeted scan with a verified selection.
  Reuse `workspace/selection.py` for the scan binding and stable key.
  Pin platform, exact origin and base path, identity, phrase slots,
  search parameters, default sort and protocol version. Allow the field
  under test to change. Record drift separately. A changed definition
  requires a fresh baseline. Never silently replace a saved baseline.
- The operator supplies two distinct public phrases in a private input
  file. Store exact inputs only in the protected workspace definition.
  Use opaque references and A/B labels elsewhere. Never expose phrases,
  guessable hashes, raw responses, returned titles or query URLs in
  logs, errors, receipts or exports. Disclose that the local server sees
  the query. Use synthetic phrases and private fixture logs.
- Limit this phase to explicitly granted, pinned loopback fixtures.
  An ordinary private-network grant alone is insufficient. No external
  hosts, forwarding, redirected requests, authorization headers, arbitrary
  paths or imported execution. Validate both phrases and permissions
  before any traffic. Preview sends nothing. Bind approval to the exact
  inputs and destination. Refuse stale previews and changed references.
- Each pass checks the target by ID before and after the pair, with one
  first-page query per phrase. Use native DKAN fulltext or CKAN package
  search, no extra filters, explicit limit eight. No hidden retries,
  pagination or ID injected into the query. Maximum four requests per
  pass, one at a time, at least one second apart. Respect stricter
  existing limits, timeouts, response caps and site policy. Count failed
  requests. Stop the affected pass on refusal, drift or loss of isolation.
- Record validation, permission, dispatch and response separately.
  Distinguish confirmed no-send, uncertain dispatch, transport failure,
  explicit rejection, valid empty, inspected miss and hit. Preserve
  unknown, skipped and unstarted stages. Use closed reason codes and
  a safe unclassified value. Model calls are always zero. Measure
  inspected count, coverage, requests, bytes and elapsed time where
  available. Record position only when ordering is trustworthy.
- Accept only valid native success envelopes with consistent identity,
  totals and page bounds. Do not interpret CKAN slugs as stable IDs,
  infer rank from unordered objects, or treat access errors as empties.
  Distinguish a complete page from a full window with further matches.
  A consistent total above eight permits only a first-eight observation.
  If the total is unavailable or the page cannot be validated, keep the
  comparison inconclusive. Never claim removal from the index.
  A bounded search cannot exclude a deeper match.

## 0.33c · Decide and explain

Use one Python comparison for CLI JSON, a read-only Observatory view
and a standalone HTML brief. Display both phrases' individual results,
coverage, missing attempts, comparator state, uncertainty and next check.
Keep raw inputs private. Reopening the record requires no portal or model.
The dashboard cannot launch or approve this new check in this phase.
Expose action, outcome and reason separately. Successful command
execution may return a loss or an inconclusive comparison. Use the
existing CLI error contract for invalid inputs and refusals.

- Run two unchanged baseline passes, two passes in the changed state
  and two after restoration. Alternate A/B order within each pair.
  Keep the first result even when a later attempt differs.
- Require matching definitions, verified target identity, comparable
  conditions, two baseline hits for each phrase, two
  valid changed misses or empties for one phrase and two continuing
  hits for the other before reporting a repeated first-eight loss. Both
  phrases refer to the same target. This comparison cannot establish
  cause.
- A single changed miss is an observation pending confirmation.
  Missing or unstable evidence cannot produce a pass. Distinguish
  incompatible definitions from incomplete comparisons. Preserve
  simultaneous losses and gains without averaging them away.
- Report recovery of visibility separately from restoration of the site.
  The CLI can verify repeated hits and compare direct identity and field
  observations. It must say that index settlement is unverified. Never
  overwrite an earlier loss or infer that the edit caused it.
- The next check goes to the operator for invalid input or missing
  evidence, the data owner for identity drift and the catalogue operator
  for a confirmed search change. Never prescribe automatic edits.

## 0.33d · Challenge the installed workflow

Run the sealed synthetic matrix against clean wheels. Separately use
fresh disposable installations with real local indexes, one isolated
trajectory per platform and phrase direction. The fixture manager alone
may change a synthetic public field and restore it in a guarded cleanup.
Use unrelated development data to verify field indexing before freezing
the evaluation. Protect unrelated changes and stop on target drift.

Four native trajectories × six passes × at most four requests give
a ceiling of **96 measured requests**. Account for setup, targeted scans,
index checks and cleanup separately. Predeclare their caps and an overall
deadline before starting. Use independent index-readiness evidence.
The fixture manager owns that evidence. Bind each check to the fixture
revision, pass timestamps and receipt reference. Verify original field
and inventory after restoration. Keep these checks outside the product.
If settlement is missing, stale or mismatched, the native intervention
is inconclusive even when the CLI observed a first-eight loss.
Never poll the measured phrase until it gives the desired result. Keep
failed starts, requests, stale reads and inconclusive outcomes visible.
A native engine that keeps matching despite the edit is an observed
result. Do not change the query or substitute a test double to get a loss.

Two fresh agent operators, one per platform, get a local target, task,
public terms and the installed guide. Record first attempts separately
from help. Check that omitting the local grant gives actionable guidance
and zero traffic. Verify the saved CLI result in the Observatory, then
reopen through the CLI and compare the same offline export byte for byte.
Test keyboard use, reduced motion, narrow and desktop layouts, offline
reopening with scripts disabled and disclosure canaries. Check older
workspaces, unchanged legacy decisions, clean installation, full isolated
tests and affected mutations. Obtain separate integrated and fix reviews.

## Finish, hold and handoff

- **Engineering pass.** All frozen families and variants match, including
  positive controls. No false loss, false clearance, unintended traffic,
  disclosure or unauthorized change. Both clients agree. Preserve the
  first score. Permit one repair and one unopened full reserve run.
  Never tune against reserve. A remaining failure holds the affected path.
- **Native confirmation.** Report each direction on each platform.
  Require unchanged hits, observed controlled loss and verified restoration
  for that trajectory to pass. Report absent, unavailable or unstable
  effects separately. A synthetic pass cannot close a native gap.
- **Stop immediately** on disclosure, unexpected access, broken isolation
  or restoration failure. Secure the affected fixture, preserve evidence
  and complete independent offline checks. If native infrastructure is
  unavailable, record the precise blocker. Do not broaden permissions.
- Deliver the local wheel, installed guide, saved comparisons, paired
  briefs, private audit and public-safe phase record. Keep research
  separate. No training, new model trials, human sessions, CI deployment,
  release, live portal work or change to staging eligibility.

## Roadmap review

Fable 5.2 ranked validation receipts first and reversible regressions
second. Opus 5.6 reversed those priorities. Both independently endorsed
this combined task after a second review, conditional on exact identity,
a working comparison phrase, local-only access, safe receipts and a
read-only dashboard. Both advised dropping a separate model-validation
sandbox. Codex chose the two-direction check and required repeated hits
and misses. Raw validator text is excluded even when a cause is unknown.
Opus identified the risk of silently giving the CLI evidence only a
fixture manager has. The plan separates index readiness accordingly.
Fable preferred excluding any miss with more than eight matches. We
retain demonstrable displacement from the first eight because that
window is the user question. Deeper membership stays unknown. Cover
both exhaustive and non-exhaustive pages in the oracle.

## Validation record

**Independent challenges.** Separate sessions prepared the synthetic
cases and expected outcomes. The reference, primary and reserve were
sealed before evaluation. A separate auditor reproduced the first score
and checked the saved evidence. All 26 variants and 12 families passed
on each platform. The reserve was unused. All eight preflight refusals
made zero comparison requests. Among 550 scripted comparison attempts,
the two interrupted dispatches remained unknown in the product.
Synthetic traffic was matched by sequence. No unexpected request or
phrase canary appeared in the checked outputs.

**Native interventions.** A separate fixture manager used unrelated
development records first. The fresh DKAN installation included a
synthetic public homepage before measurement. Existing roles and routes
were checked. The manager checked DKAN postings and tracker state or
CKAN indexed metadata and revision against the direct record. An auditor
matched 24 pass references and times to 12 stage intervals with 24 index
proofs. Each target and inventory were checked after restoration.
The interventions changed only synthetic records. All projects parked.

All 96 comparison GETs returned 200, split evenly between identity
and search. Separately count 12 robots checks, 46 targeted scan requests
and 85 setup, inventory and cleanup requests in evaluation. Two CKAN
startup checks returned 502 before readiness. Scan responses included
six 404s and two 400s. All four targeted scans finished. Preserve these
exceptions. No measured phrase was retried to improve a result.

**Clients.** Two fresh agent operators independently identified the
correct loss using the installed guide on separate scripted exercises.
Both needed a sandbox retry before the initial scan sent traffic. No
interpretation help was required. For 44 scripted comparisons, two
operator checks and four native comparisons, the Observatory and CLI
agreed on the JSON and identical HTML bytes. Reopening the CLI reproduced
the comparison. Browser checks included keyboard, reduced motion,
375 and 1330 pixel layouts and offline briefs with scripts disabled.

**Review and regression.** Codex integrated the change. Fable 5.2 and
Opus 5.6 reviewed technical design, integrated code and fixes separately.
Their findings led to stronger repeat and recovery rules, approvals
bound to history, explicit ungraded observations, interruption receipts
and clearer baseline versus changed labels. Installed tests confirmed
request accounting and dashboard action binding. The isolated test suite
passed and tests caught all 354 affected reversals, including 31 new
ones. An early surviving reversal led to a missing-success-flag test.
All 227 package files matched the wheel and clean installation. Fresh
workspace and publisher checks passed on both platforms. An upgrade
check initially used two builds with the same version. The corrected
0.12.0 upgrade required a fresh baseline. Separate same-version checks
preserved the named regression result and earlier saved reports.

**Limits.** The local installation retains the 0.13.0 version label.
Check capabilities. Keep the A/B key separately. An approval remains
valid until the check changes. Damaged definitions count toward the
64-record limit and need a separate workspace. Integrity checks cannot
detect a same-owner rollback. Use the saved JSON for times, identities
of passes and dispatch details. Neither the product nor its export
certifies recovery of the site. Human acceptance and staging stay on hold.
Run all mutations before a future merge.

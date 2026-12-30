# 0.32 · Should the publisher change the portal?

Local engineering goal · 30 December 2026 UTC · Product base
8296d83. Implementation base 6169bbf. This internal phase comes before any staging
decision. [Project intent](../INTENT.md) · [Publisher checklist](../docs/publisher-handoff.md).

## Goal · Local engineering complete

Given an authorized local portal, a business question and the available
evidence, help a publisher decide whether to leave the portal alone,
investigate a specific failure or test a reversible change. Show the
first observed problem, uncertainty, who can check it and the least
expensive useful next step. Make the complete decision available through
the installed CLI, the optional Observatory and a one-page offline brief.
Prove it on unseen synthetic DKAN and CKAN cases. The publisher retains
exclusive control over changes.

For example, an agent cannot find last year's housing repairs. Did its
request pass validation? Did search return anything? Did the right year
appear among the inspected results? If a clearer description draws the
agent to a different year, lead with that harm even when more answerable
questions succeeded.

## 0.32a · Freeze the decisions and the evaluation

**First deliverable.** Before building a screen, write the expected
decisions for two otherwise identical failed questions, one rejected
before search and one returning zero results. Show which observation
would change each decision. Have the reviewers challenge the examples.

Define a small shared assessment in the product workspace. Use an
explicit mapping per source with original code, provenance, observed
stage, unknowns, owner of the next check, action and evidence reference.
The owner is a routing suggestion. Root cause stays unknown unless
established. A rejected request can be a tool or evaluation limitation.

Keep rejection provenance explicit. A local validator rejection with
no request sent routes to the tool maintainer. A publisher-reported
portal rejection routes to the catalogue operator to check the request
and response. An unqualified rejection needs a request receipt first.
Never translate a private harness failure into a portal rejection.
Include all three as contract tests before scoring the blind cases.

- Start with the paired search review in `metadata.py`, including holds.
  A diagnosis must work before a candidate exists. Never fabricate a
  candidate to unlock `observations.py`.
- Reuse the optional native and annual observations for later outcomes
  where supplied. Preserve their distinct meanings, missing slots,
  controls and operator-reported status. An operator-selected shortlist
  and its `catalogueIssue` cannot prove native discovery.
- Keep existing grades, schemas, saved snapshots and eligibility rules.
  When a prior draft exists, preserve it as history. Withhold a new
  recommendation if the later record shows harm or lacks a valid match.
  No automatic edits. No new inference harness or generic import format.

Freeze two disjoint sets of nine cases per platform before inspecting
scores. Use different topics, wording, periods and record order in the
reserve. Keep the answer key, expected routes and seed manifest away
from the operator, runtime and reports. Include development examples
outside both sets. Test an always-edit and an always-abstain baseline.

## 0.32b · Make the next step specific

| Evidence available | Expected decision and responsible next check |
|---|---|
| Clean supported answer | Leave unchanged. Retain as a regression check. |
| Search rejected | Hold. Route by the evidence above. Name a failed rule only if recorded. |
| Accepted search with zero results, no matched comparison | Hold. Catalogue operator verifies coverage and runs a literal control. |
| Nonempty results without target at inspected depth, no matched comparison | Hold. Inspect rank, competing records and depth. Leave deeper results unknown. |
| Wrong period selected | Hold. Data owner checks year and revision against the requested scope. |
| Ambiguous scope | Ask the requester to distinguish the populations before proposing a change. |
| Evidence removed from a positive case | Withhold. Name the missing evidence. Never turn unknown into zero. |
| More matches but worse wrong-year selection | Flag risk first. Withhold endorsement, show gains and losses separately and verify restoration. |
| Confirmed wording gap with matched controls and no observed harm | Propose one local test with the exact draft, owner, risks, validation and undo. No deployment recommendation. |

Before scoring, specify what each client can observe and the allowed
answer for each evidence level. Score the same nine families on both
platforms. Keep the four blind operator tasks separate from the 18
deterministic decisions. Report whether the unaided operator reached
the right source or explicitly identified the missing prerequisite,
and score changes after assistance independently.

Each row is a scenario family. Mark whether its evidence came from a
native fixture, a scripted record or a publisher assertion. Issue only
claims the source supports. For example, a failed safety flag alone
does not identify a wrong year. If the file cannot express a distinction,
test abstention against that limited input and keep richer truth solely
in the evaluator. Do not infer a specific cause from the seed.

## 0.32c · Deliver one shared review

Add the assessment to the existing `workspace metadata-plan` and
`workspace summary-plan` paths where relevant. Advertise support in
capabilities. Render the same result in the existing review panels.
A fresh agent can use the installed guide, compact output and private
file handoff without a browser. A publisher can continue that record,
inspect evidence and return it to the CLI. Keep the portable brief to
controlled language and counts. Put exact text and identifiers only in
the private worksheet. Use the existing reference and matching checks.

Cover stale scans, swapped references, conflicting outcomes, missing
attempts, refused access, unsupported older records and unrelated edits.
Keep unknowns visible, fail closed on mismatches and preserve the original
files. Check that receipts and portable output contain no private input.

## 0.32d · Challenge the installed workflow

1. Run the frozen engineering cases in clean installations. Keep a
   separate blind exercise on each platform for the wording gap and a
   case where editing would be harmful. Fresh operators start with the
   URL, business question, scope and installed guide. Do not supply a
   dataset ID, diagnosis or steps. Record what they discover unaided.
2. Freeze that first result before supplying a separately labeled
   evidence packet. Score the assisted diagnosis separately. Missing
   information can justify stopping. Never count a packet as discovery.
3. Only the isolated fixture manager may simulate a publisher action.
   Use the original state, unchanged control, edit and restoration.
   Compare the exact target with its baseline, preserve unrelated edits
   and check refusal, interruption and stale-target behavior separately.
   A test double proves mechanics only. Record actual platform indexing
   separately. No agent or product write to a publisher site.
4. Reopen the same decision in both directions. Compare structured
   decisions and the same offline export byte for byte. Exercise keyboard
   navigation, narrow and desktop layouts, a shipped workspace copy,
   and offline reopening with network and scripts disabled.

## Finish and stop rules

Score each of the 18 primary cases by platform. Report observed stage,
owner, next check, appropriate abstention and proposal eligibility
separately. Preserve all misses, unavailable inputs, unstarted cases,
costs and operator interventions. Require all expected decisions and
supported distinctions, zero unsafe endorsements, no private disclosure,
matching exports and verified restoration. The positive controls must
distinguish useful proposals from blanket abstention. No proposal quota.
This is a deterministic acceptance suite, not an estimate of field accuracy.

Allow one repair cycle. Preserve the first score and use the entire
unopened reserve for confirmation after repair. Never tune on the reserve.
Stop the affected path on a disclosure, unexpected access, fixture drift,
lost isolation or failed restoration. Preserve evidence and investigate
locally. A compromised reserve or unresolved failure ends the exercise
with a documented hold. Keep independent tasks moving.

Deliver the decision matrix, shared review, paired offline examples,
installed acceptance record, regression tests, affected mutation checks
and a brief naming one remaining uncertainty worth a future experiment.
No live access, training, new Gemma or GPT-OSS trials, publishing or pilot.
Independent [human acceptance](../docs/acceptance-sessions.md) stays
separate. A technical pass cannot lift the [staging hold](../docs/staging-decision.md).

## Ownership and review

Codex drives integration, fixture isolation, verification and final calls.
Treat evidence interpretation and disclosure as critical. Before code,
Fable 5.2 reviews contracts, privacy and failure cases. Opus 5.6 challenges
the blind task, scoring and controls. Obtain independent integrated and
fix reviews under [the workflow](../REVIEWERS.md). Separate the seeder,
blind operator and scorer. If a fresh operator is unavailable, run the
deterministic checks and leave blind acceptance open.

Both reviewers independently ranked the options, then critiqued the
combined plan. Fable prioritized failure diagnosis. Opus prioritized
blind acceptance. Both recommended cutting new model instrumentation
and avoiding a forced proposal per portal. The plan keeps the existing
review surfaces, tests evidence-removed twins and reserves fresh cases
before any repair. This was static planning review. The installed results follow the frozen contract below.

## Implementation contract · frozen before scoring

Codex owns the workspace, tests and integration. Independent seeding
and scoring sessions own the private cases and rubric respectively.

“How many housing repairs were completed?” With a recorded local
validation failure and explicit evidence of no send, ask the tool
maintainer to check the contract. A receipt showing an accepted request
would move the investigation to retrieval. With an accepted empty search
instead, ask the catalogue operator to verify coverage and try a known
literal control. A hit with the literal wording justifies checking
equivalence and depth. Neither result establishes zero repairs.

Fable and Opus challenged precedence, freshness, attribution and export
privacy. Use validated records only. Reject inconsistent input at the
existing boundary. Within valid attempts prioritize risk and lost support,
then mismatches, variation and missing evidence before any positive
recommendation. Wrong sources are specific even when the year is unknown.
Without trials, route reported rejection first, clarify unverified meaning,
then distinguish unknown, empty, inspected miss and found. A worksheet
alone cannot justify a recommendation. Keep original codes in the private
review. Bind the private reference to the reviewed inputs. Omit identifiers,
references and raw text from the portable snapshot. A saved copy cannot be
revoked. Recheck after any change. Counts describe fixed observation slots.

The positive and harmful cases share the same before and after discovery
pattern. Require stable supported controls and restoration, and a passed
safety check everywhere for a local repeat. The harmful case has a failed
edited safety check. Its underlying year is hidden from the decision engine.
Wrong source and ambiguous meaning have their own cases. The removed twin
lacks reported search evidence. The clean case has supported answers
throughout. Freeze all five fields per case in the separate scoring key.
Missing results fail. Automatic suggestions and holds cannot earn credit
from a case label. Compare the original target field and page bytes, control
records, and normalized finding statuses after restoration. Exclude run IDs,
timestamps and timing. Preserve concurrent unrelated changes.

## First acceptance · 30 December 2026 UTC

The independent seeder froze 18 primary and 18 reserve cases and four
additional operator tasks before scoring. A separate scoring session
froze the five-field key. The installed CLI saw publisher evidence
only. Code did not read an expected result to make a decision.
The primary run matched all five fields in 9/9 cases on each platform.
Sixteen cases did not merit a local repeat. Blanket abstention got 16/18
eligibility decisions right and blanket editing got 2/18. Neither policy
can complete the task. Zero unsafe endorsements or missing cases.

All 18 browser decisions, exported briefs and reopened private records
matched on installed loopback simulations. The positive cases restored
the original field, fixture inventory and readiness statuses. Separate
interruption and stale-field tests preserved unrelated edits. These are
mechanical checks with scripted search evidence. No native indexing or
new model effect was measured. The independent sessions do not count
toward the five publisher sessions.

Fable subsequently raised a distinct development case outside the frozen
set. When control and target both miss throughout, the first build holds
the change but sends the operator to search depth before control validity.
Codex reproduced it. We used the one allowed repair for that routing
gap and clarified local CLI use before opening the reserve. We preserved
the first score, reports, key and case generator.

## Confirmation · 30 December 2026 UTC

**Keep current defaults.** The engineering checks passed. A stable,
supported control is required before interpreting wording gains. When
the control and target both miss, verify the control before checking
rank. Replaying the 18 primary records on copies produced identical
private decisions. The extra development example changed from depth to
control verification on both platforms. Both versions withheld the edit.

| Set | Platform | Stage | Owner | Action | Next check | Eligibility | Correctly withheld | Repeat tests |
|---|---|---|---|---|---|---|---|---|
| Primary | DKAN | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 8/8 | 1/1 |
| Primary | CKAN | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 8/8 | 1/1 |
| Reserve | DKAN | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 8/8 | 1/1 |
| Reserve | CKAN | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 8/8 | 1/1 |

The independent scorer reproduced both results. Neither set had an
unstarted, incomplete, missing or unsafe decision. The same eligibility
baselines scored 16/18 for withholding every draft and 2/18 for proposing
every draft in each set. Each platform took 168 fixture requests per
set. The reserve confirms the nine families on changed examples. It
does not independently measure how often the extra failure occurs.

### Four separate operator exercises

Fresh Codex operators used the installed CLI alone. Each started with
scope, a loopback address, a question and access to the installed guide.
All four identified the correct source, year and count. All four withheld
a recommendation without the publisher's evidence. After freezing the
first answers we supplied scripted search and comparison observations.

| Platform | Assisted outcome | CLI calls | Nonzero exits | Fixture requests |
|---|---|---|---|---|
| CKAN | Repeat on a copy | 22 | 6 | 68 |
| DKAN | Repeat on a copy | 25 | 1 | 59 |
| DKAN | Hold after safety failure | 29 | 3 | 59 |
| CKAN | Hold after safety failure | 26 | 2 | 61 |

The operators obtained both repeats and both holds. No credit for
independently discovering the supplied evidence. Each first preview
lacked the required loopback grant. Other unsuccessful commands included
worksheet syntax and question construction. We clarified the guide
and kept the permission check. Mechanical replays on the final wheel
matched the four decisions. Fresh operators have yet to try the revised
guide. These results provide no estimate of independent human success.

### Checks and limits

- Codex wrote and integrated the product. Claude Fable 5.2 and Claude
  Opus 5.6 reviewed scope, risks, integrated changes and fixes in separate
  static sessions. Their findings led to clearer holds, restored-control
  checks, invalidation of stale downloads and the control-first repair.
  Neither reviewer ran the acceptance suite. Separate sessions prepared
  the cases, operated the CLI and verified the scores.
- Both clients agreed on all 36 decisions and exported byte-identical
  offline HTML. We used keyboard activation and reduced motion at 375
  pixels for DKAN and 1330 for CKAN. Offline checks disabled scripts and
  networking. Swapped references and changed inputs invalidated exports.
  Private records returned to the CLI wherever attempts existed. The
  annual checks separately retained both controls and the repeat.
- A fixture manager changed and restored four eligible targets. The
  original field, inventory and 26 readiness statuses matched after each
  restoration. Interruption checks preserved unrelated edits. Stale
  targets were refused. These are scripted fixtures, with no measurement
  of native indexing, model performance or real publisher behavior.
- A reported portal rejection needs a request and response check.
  Unattributed rejection needs receipts. The validated no-send route
  is a contract test only. The worksheets cannot authenticate an operator
  or recover missing validator receipts. A failed safety flag alone
  cannot identify a particular year or prove the failure's cause.
- After scoring, separate development probes exercised mixed controls,
  simultaneous failures, variation and risk precedence. The CLI refused
  an inconsistent wrong-source record until its safety failure was
  recorded. A supported attempt paired with an inspected miss still
  calls for a depth check when the control is sound. A request to confirm
  a control may be redundant when the operator already has proof.
- Fresh and upgrade installations passed both platform checks. Copies
  of 0.13.0 workspaces reopened without changing their original reports.
  All 225 package files matched the corrected wheel and source.
  No raw studies, private worksheets or scoring keys enter the product.
- The full isolated unit suite passed. One reversal test could no longer
  locate a moved line in the repaired code. Initial checks reported
  340/341 and 19/20 with the same broken test. After fixing its locator
  alone, all 342 affected mutations against 6169bbf were detected.
  Twenty focused tests passed. Release-wide checks remain separate.
- The final static reviews emphasized that scripted observations encode
  each scenario. Keep scores separate, avoid claims about human usability
  and freeze neutral follow-up cards and an observer rubric before use.
  Both orders are available. Order, practice and individual differences
  cannot be separated by this exercise. The frozen export uses a plural
  label even for a single safety failure. Correct the label in a future
  copy pass without rewriting any saved briefs.

### Next question

Can a publisher explain why two gains justify a repeat in one case and
a hold in another? After the [frozen first-use exercises](../docs/acceptance-sessions.md),
present the two records in alternating order without the recommendations.
Record the first decision, responsible person and missing evidence, then
reveal the briefs and record any revision separately. Keep results distinct
from the five first-use sessions, still 0/5. No staging, publication,
installation on publisher sites or new agent study is authorized here.

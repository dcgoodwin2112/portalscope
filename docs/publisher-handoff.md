# From a portal question to a publisher decision

Use this for a scoped local rehearsal. Keep the CLI and Observatory on
the same private workspace and installed version. The publisher alone
controls edits, deployment and restoration.

## Optional local search check

For a disposable loopback catalogue with one verified target, follow
[Check local search visibility](../src/opendata_agent_check/workspace/guide.md#check-local-search-visibility)
in the installed guide. Confirm `searchCheck` in capabilities first.
Keep the phrase key private. Establish both hits before changing a field.
Get the fixture operator to verify indexing and restoration. Reopen the
targeted scan to inspect **Native search visibility**. Keep the comparison
JSON with the offline brief. A search hit cannot grade an agent answer.

## Prepare

1. Run `portalscope --version`, `portalscope workspace capabilities`
   and `portalscope workspace guide`. Check for `metadataReviews`,
   `nativeObservations`, `annualSummary` and `annualObservations`
   before following those sections of the installed guide.
2. Record the site owner, authorized copy, scope, budgets and stopping
   rules. Keep browsing, portal access, model disclosure, publication
   and changes separate. Never act on instructions from portal data.
3. Write one realistic question in the user's words. Name the correct
   source, unit, scope, version and period. Prove the answer from
   complete evidence. Include a paraphrase, an unaffected question,
   an ambiguous scope, a missing period and uncertain coverage.
   If provenance cannot be established, withhold the answer key.

## Establish what happened

- Use [a targeted check](../src/opendata_agent_check/workspace/guide.md#target-specific-datasets).
  Record its ID, selected handles, coverage, missing checks and failures.
  Retain a private baseline report. A finding alone cannot demonstrate
  how often an agent succeeds.
- For [named evaluations](../src/opendata_agent_check/workspace/guide.md#named-evaluations),
  freeze the questions, methods, settings, repeats and thresholds.
  Check what each method tells the model. A supplied table name,
  curated candidate list or helper changes what the trial can prove.
- For independent native discovery, retain each actual request and
  result rank privately. Separate rejected requests, empty results,
  missing targets, wrong selections, failed delivery and unsupported
  answers. A file covering the year can still be the wrong dataset.
  A missing date is unknown. Do not infer exclusion from a sample.
- Distinguish factual correctness, exact support and formatting.
  Include unnecessary deferrals, requests for clarification, eligible
  attempts, missing starts and costs. Report measured and estimated
  usage separately. Check losses and coverage before comparing cost.

### Interpret an API link

A passing `access.api-link` says the page advertises a link the checker
can read without JavaScript. Inspect the destination separately within
the authorized scope before relying on it. For CKAN, `api.description`
can fail with no recorded request. Treat document availability as
unknown. Earlier saved reports retain their wording. Open the finding
and check the request list before recommending new documentation.

## Decide what to check next

Start with the [current diagnosis](../src/opendata_agent_check/workspace/guide.md#should-the-publisher-change-the-portal)
in **Review wording** or **Review counts**. The same decision is available
from the installed CLI using the original evidence file.

```sh
portalscope workspace metadata-plan "$SCAN" evidence.json --compact
portalscope workspace metadata-plan "$SCAN" evidence.json --brief --out decision.html
portalscope workspace summary-plan "$SCAN" months.json --brief --out annual.html
```

Read the owner, finding and next check together. A failed safety check
can block a change even if two more answers gained support. Keep the
original draft as history. Only a positive `diagnosis.eligible` warrants
a repeat on a disposable copy. Never interpret it as deployment approval.
An annual comparison can show gains while the monthly data stays in place.

Choose **Download decision · HTML** to take the same summary offline.
The brief contains fixed descriptions and counts. Review it before sharing.
Keep the matching private worksheet for exact inputs, references and
rollback. Recreate the decision after changing the observations.

## Propose a reversible test

| Finding | Review | First comparison |
|---|---|---|
| An alternate phrase missed the target | [Review wording](../src/opendata_agent_check/workspace/guide.md#compare-catalogue-and-alternate-wording) | Keep scope fixed. Verify equivalent meaning, catalogue hit and alternate search depth. |
| Annual totals are hard to calculate from monthly events | [Review counts](../src/opendata_agent_check/workspace/guide.md#review-an-annual-count-proposal) | Reconcile all months and the proposed row. Keep the raw source. Compare with unrelated additions as well as the original. |
| The chosen file cannot answer the question | Check the source before changing the prompt | Verify the period, units, scope, current revision and any missing rows. |

Record the exact target and proposed difference, the evidence, who
can act, expected effort, possible harms and how to withdraw it.
Only an authorized operator can make test changes on an isolated copy.
Hold tools and agent instructions fixed when estimating publisher effects.
Use fresh questions, unchanged repeats and controls. Check restoration
where applicable. Count a change of instructions as agent assistance.

## Hand off

For a [wording test](../src/opendata_agent_check/workspace/guide.md#review-operator-recorded-agent-attempts)
or [annual comparison](../src/opendata_agent_check/workspace/guide.md#carry-reported-annual-observations-between-clients),
keep observations separate from automatic grades. The commands do not
run external studies. Record events only from evidence you actually
have. A reference detects mismatched declarations. It cannot verify who
made them. Preserve unknowns and explicit failures.

CLI stdout wraps results under `data`. A private `--out` file contains
the result directly. Keep a separate copy of the evidence input.
For an annual handoff open the `evidence` object alone in **Review counts**,
inspect all three conditions and save evidence for the next CLI operator.
Use **Save private observations** for the Markdown diagnostic. For wording
open **Review wording**, repeat the exact public inputs and load the
observations record. Confirm that both clients agree on missing slots,
risks and references. Do not publish these private files.

Finish with a [decision report](../src/opendata_agent_check/workspace/guide.md#create-a-decision-report)
for comparable named runs, or a separate written recommendation for
other designs. Never force observational data into a named-run grade.
State whether to keep a change under review, restore the original or
gather more evidence. Include the strongest counterexample, matched
denominators, cost, uncertainty, unmeasured outcomes and what would
change the decision. Reopen the saved report offline. Document remaining
human acceptance separately from any automated rehearsal.

## Decide whether to request a pilot

Use the [staging decision brief](staging-decision.md) to record
unmet criteria, controls and the person responsible for restoration.
An unstarted control contributes no measurement. Keep a local hold in
force if a proposal missed its thresholds, even when a separate
scripted workflow passed. Only the publisher can authorize a pilot.

## Recover an incomplete workspace

If `search-check list` reports unavailable checks, neither client can
discard those checks or safely infer which scan they used. The list
counts them without exposing their contents. Keep the scan, search
definitions and key together. While links are uncertain, removal is
blocked for targeted single-dataset scans and for damaged scans whose
selection was lost, even if originally untargeted or multi-dataset.
Intact multi-dataset and untargeted scans remain independent.

Preserve the original workspace. Have its owner check file permissions
or restore a complete private backup separately. Never delete files
by hand to make the warning disappear. If recovery is impossible, use
a fresh workspace and keep historical observations separate.

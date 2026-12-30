# 0.29e and 0.30a–b · A description change worth testing

29 December 2026 · Base 9f66f2c · Critical (operator input and disclosure).
Codex owns the receipt, Python contract, CLI, UI, tests, acceptance and docs.
Claude Fable 5.2 reviews the contract and integrated diff. Claude Opus 5.6
independently checks the operator path and fixes. Reviews are tool-free
using screened technical excerpts only. Codex runs the actual checks.

## Before implementation

Both reviewers requested a scan-time limit, strict match, operator attribution,
a confirmed measure and no edit for an unknown search. Fable highlighted
truncation and redaction. An adapter can drop an entire trailing token, so
a short fingerprint alone cannot establish completeness. Require a fresh
receipt with an explicit completeness flag. Opus requested an observed depth,
date, fixed search conditions, a restoration check and a separate frozen
first-use packet. Restrict this iteration to public unfiltered search.
An exact phrase is lexical evidence only. It can be part of a longer phrase.

## Acceptance

Use one targeted local scan in each client. A confirmed public measure
named in a query, missing from an intact description and absent from
the inspected results according to the operator should generate the same
manual plan in both. A hit, unknown observation, missing confirmation or
present term should explain why to hold. Reject stale, clipped, ambiguous,
imported and invalid evidence. No description in output, no new requests,
model calls, edits, saved judgments or changes to regression eligibility.
Prepare two offline observer exercises. Keep human outcomes pending.
Actual discovery trials and decision reports belong to later increments.

## Implementation and review

- Fable and Opus independently reviewed the plan, integrated excerpts
  and refinements. Returned identities were claude-fable-5-2 and
  claude-opus-5-6. Codex screened authored snippets and summaries before
  each tool-free exchange. No workspace data, raw replies or credentials
  were supplied. The reviews were static. Neither reviewer ran the product.
- A targeted scan retains an optional completeness bit alongside existing
  fingerprints. Legacy scans remain readable. For this feature they need
  replacement. Imported scans, masked text and mismatches cannot supply
  a plan. No new stored description. Only the two clients' existing
  private JSON channels handle the pasted text.
- Fable and Opus identified rejected measure labels and false absence
  from formatting. The checker accepts decimal units, percentages and
  combining marks. It holds possible simple plural variants, markup and
  entities for manual review. Use the decoded public API value. Exact
  phrase matching cannot resolve meaning, irregular forms or synonyms.
  The private JSON includes operator-provided words and a dataset handle.
  Screening cannot reliably remove names. Supply only public inputs.
- Opus requested stronger restoration guidance and a minimum of ten
  results. Require authorization and a check for intervening edits.
  Retain the actual inspected window (1–100) because small catalogues
  may have fewer than ten results. Zero hits are unknown. No full-index
  absence claim follows from a limited search.
- The plan uses four manual stages, two questions and two repeats per
  question per stage as a starting design. This is a private worksheet.
  It cannot execute, bind a regression role or authorize a portal change.
  The later confirmation study needs its own sample design.
- Both reviewers caught premature opening of the old store during setup.
  Check a third copy before handing off the untouched participant copy.
  Confirm identical file digests. Opus independently checked that repair.
  Run [the separate scripts](../docs/acceptance-sessions.md) from the
  checkout. The observer must wait for participants to stop their app
  before discarding a temporary workspace.

## Local evidence

- Verified checksums for the frozen 0.12 task and both published wheels.
  Rehearsed the 0.12 → 0.13 upgrade and observer setup on disposable
  DKAN and CKAN. Included eight existing synthetic reference reports in
  the separate observer package. No human participants were scored.
- Installed the development wheel offline. Ran the workspace and
  publisher wheel checks against both loopback fixtures. Confirmed the
  frozen 0.13 wheel exercise remains runnable without the new action.
- Exercised Chrome keyboard submission, invalid text, a hold, a candidate,
  stale output invalidation and JSON download on DKAN (1320 px) and CKAN
  (375 px) with reduced motion. Compared each download to the CLI JSON.
  Also checked attached stdin against the foreground CLI, old scans
  and a description clipped mid-word. No new portal requests during review.
- Tests include `tests.test_metadata_plan`, the terminal registry and
  `tests.test_terminal.Terminal.test_metadata_plan`. No live site,
  inference, workflow dispatch, publication or release in this increment.
- All 2,730 unit tests passed with the optional validation dependency.
  After adding a short pointer in the agent guide and installed skill,
  rechecked the built wheel's guide and skill and ran 15 package, operator
  entry point, action inventory, matching and parity tests successfully.
- The changed mutation sweep against 9f66f2c caught all 420 reversals,
  including nine new checks for description review.

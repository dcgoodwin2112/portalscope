# 0.29c · Carry settings forward after an upgrade

28 December 2026 · 3dafc04 on codex/publisher-planning · Critical.
Codex owns the implementation, documentation, tests, packaging and local
execution. Fable 5.2 reviews threats and contracts. Opus 5.6 reviews
the operator path and audits the integration independently. Reviewers
receive screened technical material only. No private workspace records.

## Before work

Publishers can read historical decisions, but must reconstruct a saved
selection by hand after upgrading. Offer a single reviewed trial for
an active evaluation with a different or missing writer version. Keep
the original questions, selection and supported settings. Do not attach
a comparison baseline, repeat, plan, consent, private trace or gate.
An operator can explicitly save a finished test as a new evaluation.
Old reports must stay readable. Keep the original version boundary.
No new dependencies, actual model inference, external portals or publishing.

Fable's independent plan and threat review identified replay, changed
settings, access and identity risks. Include purpose, workspace, pin,
current version, request ID and preview in a separate approval. Recheck
under lock. Only permit an exact retained retry to return the same run.
Keep private history references out of exports. Never infer runtime
identity from a local registration. Opus asked to distinguish a candidate
from a named baseline, explicitly describe partial and failed starts and
record whether the operator is testing future changes or has verified a
restoration. Treat this as an operator declaration only.

## Acceptance

Use disposable 0.12.0 upgrade copies on both loopback platforms. Check
read-only previews, current-version refusal, no historical reassignment,
missing versions, changed pins, consent, nonce reuse, interruption,
offline exports and fresh named repeats. Exercise the CLI and browser.
Investigate exclusions for missing MCP identity independently of grading.

## What carries over

The fresh test points to the same saved question revision. It reuses the
question IDs, methods, attempts, model, supported tools and run budget.
The operator must recheck the target, references, permissions and model
recipient. Portal references are queried again and supplied keys stay
fixed. This does not migrate the store or create an evaluation on its own.
A finished test becomes a baseline only on explicit save.

The prior evaluation ID and declared purpose are local navigation metadata.
They appear in workspace JSON, including compact responses, and are omitted
from study recipes and portable HTML reports. Neither supplies an input to
pairing or scoring. Retiring the old evaluation removes the active link.
Keep the old evaluation if the historical series still matters.

## Identity investigation

The registered CKAN command takes arguments. Its private owner check
covers the local registration. The portable recording omits argument
values and environment values. A match in the registration alone cannot
prove that two recorded programs used the same inputs. DKAN can use an
identified HTTP endpoint and profile without that ambiguity.

| Fixture transport | Baseline correct | Repeat correct | Matched | Lost | Gate at 100% coverage, zero losses |
|---|---|---|---|---|---|
| DKAN HTTP | 1/1 | 1/1 | 1 | 0 | Within limits |
| CKAN stdio | 1/1 | 1/1 | 0 | 0 | Insufficient coverage |

`LocalMCP.test_portable_http` and `test_portable_stdio` use scripted
answers and disposable server doubles. These are examples of recording
eligibility. They say nothing about comparative platform performance.
The preview flags missing identity, while the existing gate and
variation analysis still exclude unverifiable pairs. No private arguments
or environment values were added to the portable schema. Preserve this
boundary even when the owner can still start the same program.

## Integrated review

Codex screened technical excerpts and diffs before each tool-free static
review. Fable 5.2 and Opus 5.6 reviewed the plan and the integrated
change independently. Codex ran all browser, CLI and package checks.

- Fable flagged two concerns. Clarified that compact JSON is also private
  workspace output. Guarded the optional evaluation list and history row
  in the browser. The installed index supplies the list, so an absent-list
  crash was not reproduced on supported stores. Tests covered traced
  baselines, hidden launch details, consent, workspace isolation and
  nonce reuse with a different purpose or ordinary trial.
- Opus identified four wording problems. The old error could recommend
  starting a new baseline while already trying to start one. Direct
  operators to standalone setup when settings differ. Removed pairing
  language from fresh previews, described restoration as a declaration
  and added the MCP notice to the CLI checklist. A link back to earlier
  starts helps operators check for an existing run before retrying.
- Codex reproduced an attached-only refusal on dry-run after the direct
  CLI path passed. Added the command to the owner's preview checks,
  tested attached approval and detached launch, then verified the
  foreground retry returns the same ID.

## Installed acceptance

- Built and installed the local 0.13.0 development wheel outside the
  checkout. Both installed workspace and publisher checks passed on
  disposable DKAN and CKAN fixtures. The upgrade path used copies
  seeded by the published 0.12.0 wheel. Historical files and reports
  stayed unchanged, and old controls could not enter the new decision.
- Chrome smoke checks at 320 and 1280 pixels passed. Tested the complete
  upgrade path at 1440 pixels for DKAN and 375 for CKAN with reduced
  motion and keyboard selection. Chose future changes on DKAN. On CKAN
  canceled the restoration confirmation before approving it. Both had a
  single fresh test. Saved new evaluations, followed the private links
  back and checked both histories through the attached CLI.
- The test provider was a loopback double. Automated checks do not
  establish human acceptance or real-model performance. Independent
  publisher sessions for 0.29a remain pending.
- Verified returned identities `claude-fable-5-2` and `claude-opus-5-6`
  for each stage. Of six primary integration concerns, five were directly
  observable, including four language and guidance issues. The optional
  list case was guarded defensively. Both independent fix audits found
  no confirmed blocker. Checked all trial launch callers, shared CLI
  flags and MCP comparisons. Seventeen focused tests passed, including
  traced model settings, both MCP preview paths and owner attachment.
- The validation-enabled full suite passed 2,721 tests. The two new
  transport cases added during that run passed in the focused suite.
  The changed sweep against 3dafc04 detected 358 of 358 reversals.
  Supplemental isolated checks covered the owner fix and affected MCP
  tests, with 367 distinct changed mutations covered across the runs.
  All installed package files matched their source. Full repository
  mutation testing and CI remain pre-merge and release work.

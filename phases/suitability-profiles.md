# 0.26c · Reusable suitability profiles

Base 6d8b6eb · 24 December 2026 · Critical for private local storage.
Codex owns the Python workspace, browser, CLI, tests and documentation.
Fable 5.2 covers contracts and security. Opus 5.6 independently reviews
the publisher workflow and safety fixes. Codex screens technical excerpts
under the owner's standing authorization and runs all acceptance checks.

## Acceptance

Save a named set of requirements, apply it across the two saved local
portal pairs, inspect a single dataset, customize without overwriting,
compare, export and remove the profile. Use both the installed workspace
CLI and browser. No portal calls or models for profile operations.
No saved dataset choice, baseline, site, model settings or permissions.
Keep agent evaluation setup separate from suitability and do not infer
answer accuracy. Exercise a fresh packaged client, attached mode and
disposable local fixture retest.

## Plan and threats

Fable and Opus independently flagged ambiguous names, concurrent changes,
untrusted files, loss of edits on retest and disclosure. Validate and bound
the registry under the workspace lock. Use a private temporary file and
atomic replacement under a pinned directory. Normalize names, use immutable
IDs and require exact confirmation. Recheck the selected ID on every use.
Require saved reports to match equivalent inline conditions byte for byte.
Only share technical excerpts for review. Keep original scans untouched.

## Review and verification · 25 December 2026

Codex wrote the implementation and tests, performed the disclosure check
and ran verification. Fable 5.2 and Opus 5.6 each completed four tool-free
static reviews covering planning and threats, the integrated change,
fixes and a final focused audit. Only technical descriptions and scoped
source excerpts were supplied. They ran no operator tasks. Both reported
no remaining high-severity blocker in the final excerpts.

| Issue | Decision and verification |
|---|---|
| Storage | The directory must still match the workspace lease. Reject links, pipes, excessive size, unknown versions, duplicate properties and inconsistent entries. Exercise concurrency, permission changes, write failure, Unicode and full capacity. |
| Disclosure | Use explicit private listing. Exclude profiles from the general index and run data. The portable summary identifies omitted text labels. Compare rendered bytes with equivalent inline requirements. |
| Profile identity | Normalize names and reject duplicates. Server lookup is mandatory on each check and save. Confirm deletion by exact ID. Recreating a name cannot reactivate its previous ID. |
| Dialog timing | Opus flagged a late reply overwriting newly edited requirements. Disable dismissal while pending, guard disconnected forms and skip applying a late save to a closed editor. Exercise Escape under delayed responses. |
| Selection | The picker lives outside the requirements form. Keyboard type-ahead changed CSV to a 30-day check on both portals. The form must match a selected profile. A deleted ID produced an unavailable warning and no result. |
| Retest | A saved CSV profile persisted through an explicit repeat on both disposable portal fixtures. A change to a requirement detached the profile. Dataset and baseline changes preserved it. |

### Acceptance

Reused the two saved local DKAN and CKAN scan pairs from 0.26b. No new
requests to those installations or public portals. Tested four profiles
against each pair. All eight private comparisons matched their equivalent
inline results. HTML and Markdown were byte-identical for each pair.
The shareable reports contained no profile names, IDs or free labels.

| Profile | DKAN | CKAN |
|---|---|---|
| CSV and data API | 5/6 matched | 4/6 matched |
| Updated within 30 days | 6 unknown | 6 unknown |
| API and download | 5/6 matched | 5/6 matched |
| Private label and current status test | 6 unknown | 6 unknown |

All classifications were stable across the repeated samples. This checks
profile equivalence, without measuring agent performance. Verified the
installed wheel in standalone and attached modes, the separate review
launcher, Chrome keyboard controls, reduced motion, widths of 320, 390,
1024 and 1360 pixels and the link to question setup. The link carries
scan context only. No profile data enters model prompts. No real model
calls, changes to grading or automatic query generation.

Profile names and requirements are private local data. Directory and file
permissions restrict access. The digest detects inconsistencies and does
not authenticate locally altered data. Keep backups. A bad registry
blocks profile operations until restored. Inline checks remain separate.

The development suite passed all 2,691 tests. Final checks included
tests.test_profiles, Terminal.test_profiles, Terminal.test_registry and
the updated wheel, disclosure and browser checks. The incremental run
caught 250 of 251 reversals. The suitability-cli target changed during
implementation when validation moved before workspace opening. All 40
focused mutations, including that updated target, were caught against
the final code. Cross-checking the ID sets covered all 268 affected
mutations. Rerun the integrated suite and complete mutation set before
merging.

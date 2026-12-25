# 0.26b · Verify publisher changes

24 December 2026 · b149c62 · Critical for report disclosure. Codex owns
the workspace, tests, docs, integration and local verification. Fable 5.2
reviews contracts and security. Opus 5.6 independently traces the publisher
path and audits fixes. Both reviewed the plan and threats. Codex screens
technical excerpts under the standing authorization. No portal data shared.

## Acceptance

Reassess two saved scans under the same conditions, from Check suitability
and workspace suitability --baseline. Show what became verifiable, what
conflicts cleared and what got worse, even when totals stay even. Preserve
private evidence in the local UI and CLI. Export aggregate comparisons only.
Reuse the existing scan setup after an external edit. No automated writes
to portals, no inference about agent performance or causes. Exercise real
local read-only repeats on DKAN and CKAN and controlled metadata changes
on disposable fixtures. Verify the installed CLI and browser.

## Before work

Both reviewers flagged version drift, misleading gains, swapped resources,
equal timestamps and private report content. Use the same evaluator on both
versioned snapshots and refuse uncertain pairs. Distinguish observed support
following missing evidence from resolved contradictions. Compare explicit
conditions separately from automatic publication warnings. The local digest
checks consistency, not authenticity. Do not accept external files.

## Evidence and decisions

Codex authored all components and ran the tests. Fable 5.2 and Opus 5.6
each completed four tool-free static reviews covering the plan and threats,
integrated code, fix audit and focused follow-up. Their scope was redacted
technical descriptions and selected source excerpts. No portal records,
operator paths, raw transcripts or screenshots were shared.

| Issue | Decision and verification |
|---|---|
| Stable identity | A real CKAN repeat returned six unidentified resources. Replay requests package IDs while listing uses names. Verify the ID sent before recording the catalogue name. A fresh repeat recovered all six. Match by package and resource IDs, including after a slug rename. Reject replacements and duplicates. |
| Scope and time | Compare the full selection before applying a dataset filter. Exercise each of the five dataset filters per live pair. Refuse missing, stale, incomplete, swapped or same-second receipts. A legacy missing base also fails closed. |
| Direction | Exercise all nine transitions, opposing changes that cancel in totals, a corrected field still blocked by retirement and swapped retirement warnings. Show warning additions and removals. |
| UI handoff | Warn if a linked baseline is unavailable. Carry reviewed conditions in memory for the newly launched repeat only. Explicitly label example conditions. Disable editing during save. Offer a new selection when comparison fails. |
| Reporting | Include scope and UTC times in saved summaries. Keep private observations and handles in the two local clients. Check the saved report and source IDs separately. Refusal leaves no partial report. |

A null entry contributes to the unfiltered unidentified count, so an
unidentified entry cannot reach the resource join. Selected conditions
are always evaluated on both scans. Unrequested status warnings use
separate counts. Both scan timestamps must be UTC and match their
receipts. The publisher advice object is rebuilt on every read.

### Local verification

| Site | CSV and query matched | API and download matched | Age within 30 days |
|---|---|---|---|
| DKAN | 5 of 6 → 5 of 6 | 5 of 6 → 5 of 6 | 6 unknown each time |
| CKAN | 4 of 6 → 4 of 6 | 5 of 6 → 5 of 6 | 6 unknown each time |

No writes to the local installations. These were repeatability checks on
different samples. On each disposable portal fixture, correcting two media
types moved CSV matches from zero of two to two of two. One conflict
cleared and one unknown became verifiable. Browser automation exercised
Publisher fixes, setting a condition, reusing the sample, launching,
restoring the chosen filter, comparing and opening a saved report.
Real saved pairs also passed standalone and attached CLI, Chrome keyboard
and reduced-motion checks at desktop and narrow widths down to 320 px.
Tested the packaged wheel and the isolated four-scan launcher.

The full development suite passed 2,682 tests. After the last refinements,
reran focused tests including test_retest_suitability, test_suitability
and test_registry, wheel acceptance, browser checks and reverse mutations.
The age check uses each scan's own time. Replacing a file with new IDs
requires a new baseline. Results describe the selected conditions only.

The incremental run caught 289 of 291 reversals. The cohort mutation
target changed during review and a time-order reversal initially survived
because the self-comparison guard also rejected the test case. Updated the
target and tested distinct scans tied on time. All 26 focused mutations
were caught on the final code, including both of those cases. Verified
294 of 294 affected IDs across runs. The full mutation set and a fresh
integrated suite remain pre-merge checks.

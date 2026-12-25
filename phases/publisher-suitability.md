# Publisher suitability · 0.26

Base 36a2dd4. Codex owns integration and verification. Fable 5.2
and Opus 5.6 independently review the design, safety and implementation.
Treat stored metadata and report boundaries as critical. This is a
publisher workflow, independent of the research annotation study.
No automatic question interpretation, model calls or new portal requests
beyond ordinary readiness scans. No agent accuracy or prevalence claims.

Both partners flagged stale or ambiguous identity, conflicting formats,
time semantics and report disclosure. Preserve a versioned projection
inside the existing selection digest. Never substitute dataset metadata
edits for resource refresh. Check a single resource at a time. Unsupported
or absent evidence stays unknown. Explicit retirement overrides a match.
Only assess conditions selected by the operator. Reports omit names,
source addresses and free text. A missing receipt requires a fresh scan.

Acceptance covers a declared CSV with a working data API, mismatch,
missing and stale evidence, invalid identifiers, conflicting resource
facts, exact date boundaries, report privacy and offline CLI / browser
parity on both local installations. Exercise a fresh wheel and the changed
mutations. Reverse by leaving the branch. No change to legacy scan scores.

## Review and verification · 24 December 2026

Codex authored the adapters, evidence contract, workspace, CLI, tests and
documentation. Codex screened the technical material shared for review
under the standing authorization and ran all acceptance checks locally.
Fable 5.2 and Opus 5.6 each reviewed the plan and threats, integrated
diff and security boundaries, then independently audited the fixes.
Review was static. Portal records stayed local.

| Area | Finding and disposition | Verification |
|---|---|---|
| Provenance | Both reviewers challenged active as proof of currency, conflicting declarations and ambiguous identities. Require explicit facts, track omissions and preserve original probe scope. | test_provenance, test_ambiguous_ids, test_no_stitching and local status checks |
| Dates | CKAN timestamps without offsets cannot establish a UTC day. Keep these unknown and explain how to resolve them. | test_dates and local age checks |
| Reporting | Both reviewers identified an uninitialized count for retirement warnings. Reproduced a save failure without a requested status, then fixed the tally. A suggested warning for zero retired items did not reproduce. | test_retirement_report, test_status_opt_in, reverse mutation and exported reports |
| Client parity | An empty form produced a server error response. Validate before submitting and invalidate results on edits. | Browser and installed CLI scenarios, both local portals |

The full suite passed 2,675 tests during development. Rechecked final
changes with the suitability module, Terminal.test_suitability,
test_registry and test_regression. The condition matrix covers 6,561
combinations. The incremental mutation run killed 352 of 354 and found
two outdated regression targets. Repaired their anchors and ran both
with all 13 suitability mutations, including the new warning test.
All 15 were killed, giving 355 distinct kills across runs. Repeat the
full suite and complete mutation set before merge.

The installed wheel passed tools/wheel_workspace_check.py with standalone
and attached clients. Chrome checks covered keyboard, reduced motion,
320, 390, 1024 and 1360 pixel layouts, invalid input, all three outcomes
and report opening. A separate local review workspace holds the two final
scans and saved summaries. Verified its launcher with an attached CLI
listing two checks and checked HTML and Markdown exports.

## Local publisher acceptance

Open a completed scan and choose **Check suitability** or use
`portalscope workspace suitability RUN --format csv --access api`.
Each local sample contained five datasets and six resources. These are
different selections and cannot rank platforms.

| Requirement checked separately | DKAN | CKAN |
|---|---|---|
| CSV and successful Data API query | 5 matched, 1 conflict | 4 matched, 2 conflicts |
| Data API and download response | 5 matched, 1 conflict | 5 matched, 1 conflict |
| Age at most 30 days | 6 unknown | 6 unknown |
| Explicit current status | 6 unknown | 6 unknown |

All six DKAN resources lacked a usable modification date. Four CKAN
timestamps lacked offsets and two resources lacked usable dates. These
are gaps in evidence. Exact labels can miss synonyms or complex coverage.
No file-content validation, inference about untested resources or live
agent trials. Earlier and imported recordings need a fresh scan.

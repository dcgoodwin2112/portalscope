# Reliability and consistency review

23 December 2026 · Base 08acdd2 · Codex leads implementation. Claude
Fable 5.2 reviews the plan, integrated work and operator workflow.
Treat evidence and disclosure checks as Critical. No new network grants.

## Morning report

**All scheduled checks completed.** The local run finished in about
63 minutes of the eight-hour budget. It corrected the selection gap,
the combined request total, an incorrect baseline label and a failure
to render an incomplete delivery history. No fresh portal or model trial was needed.
The next product step remains the walkthrough of Direct, Guided and MCP.

| Pinned revision | Unit tests passed | Named groups passed before mutation | Reversals caught | Survivors | Broken or timed out |
|---|---:|---:|---:|---:|---:|
| c0f56d6 | 2,609 | 431 | 5,288 | 0 | 0 |
| a7670c3 | 2,616 | 438 | 5,300 | 0 | 0 |

Each pass used the full manifest, including unchanged files. A private
driver used the repository's copy and reversal functions. It scrubbed
the child environment, used a temporary home for each test group and
kept a result ledger keyed by revision, ID and mutation hash. The
integrated ledger has 5,300 distinct IDs with matching hashes and a
named failure for every reversal. This counts manifest entries. Two
older entries reverse the same expression with reordered test groups.

**Stability check.** We compared the first five failure descriptions
for the 5,288 shared entries. Forty lists differed. In 24 cases the test
names agreed after dropping subtest details such as temporary paths
and function addresses. Sixteen had different test names. One acquired
an extra test for imported helpers. Some other failures appeared only
during the parallel sweeps. Their cause remains unconfirmed. We reran
all 40 reversals twice in isolation on the integrated revision with
clean baseline checks. All 80 runs caught the reversal and each pair
failed the same set of test methods. No reproducible survivor remains.

### Maintenance priorities

1. Keep the import-aware selector for development and run the full
   manifest before merge. In future sweeps retain the full normalized
   failure list and investigate extra failures under heavy concurrency.
2. Bring the private checkpoint and restart logic into the shared
   checker if full sweeps become frequent. Keep timeouts and harness
   errors separate from successful detection.
3. Review the duplicate reversals `s4-no-total-passes` and
   `s7c-total-before-partial` for an opportunity to test distinct cases.
   Neither entry was removed in this review.

The package version and original private snapshots remain unchanged. The verification wheel and regenerated local reports are
separate. No branch was merged or published. Release CI remains a
separate gate.

## Acceptance

1. Match module, class and method selectors to edited test files. Recheck
   0.14b against 5eb9446 and include the 67 omitted reversals.
2. Use an isolated snapshot, validate the suite and named test groups,
   then exercise all reverse mutations with individual checkpoints.
   Distinguish timeouts, broken reversals and test failures.
3. Compare CLI reads, dashboard data, report exports and saved results
   against independent expectations. Include partial work, older runs,
   missing methods, changed answers and exclusions.
4. Reproduce failures, fix bounded defects and recheck affected paths.
   Preserve the original recordings. Use only disposable local fixtures
   and copies. End by 08:54 EST, on a material scope decision or when
   acceptance is met. Leave a morning report.

Codex owns tools, tests, any verified product fixes and documentation.
Fable receives only reviewed source and anonymized counts. No portal
or model runs, publishing, new dependencies or destructive cleanup.

## Changes and review

The previous 0.14b run checked 386 reversals. The old selector treated
`tests.module.Case.method` as a file path. Replaying that range against
the original manifest with the corrected selector finds 453 checks.
All 67 additional reversals failed as expected on unmodified product
code. Their 11 named baseline groups passed. The earlier gap concerned
test selection. The 67 additional checks found no defect in the original
product.

- `c0f56d6` matches dotted module boundaries, includes both sides of
  renames and accounts for untracked code and shared fixtures.
- `a7670c3` follows static imports within the tests, including helpers
  used indirectly by a test module. Dynamic imports and string-based
  references can evade this shortcut. Retain the full pre-merge sweep.
- In `a7670c3`, the workspace API computes sent counts once. The
  dashboard, compact CLI and new reports use these counts. Direct
  requests include portal setup. Task budget counters are a separate
  measurement. The CKAN process makes its own internal HTTP requests.
  No new use of the network or change to trial budgets is involved.

| Finding | Reproduction | Result |
|---|---|---|
| The evidence appendix included MCP messages in the direct portal total. | In `Surfaces.test_mcp_counts` the server received eight direct requests and five MCP messages. The report previously called all 13 portal requests. | Separate counts in both report formats. Check against requests received by the fixture and the trace-backed access summary. |
| Baselines with MCP were labeled Fetch only. | `Surfaces.test_baseline_tools` repeats a three-method run and inspects the pair. | Show the baseline methods in the same order as the dashboard. |
| A missing delivery flag could stop report generation. | Reproduced a `KeyError` by removing acknowledgements from a disposable CKAN run. The tested historical workspaces did not show this error. | Preserve unknown delivery for partial histories and aggregate calculations. Check that interrupted runs withhold final verdicts. |

Claude Fable 5.2 reviewed the plan, integrated diff and a separate audit
of fixes against 08acdd2. The operator review used installed help and
guide excerpts. No private copies, identifiers or replies were shared.
Codex reproduced the issues and ran the commands. No parallel authoring.

- The threat review informed the scrubbed environment, per-test
  temporary directories, pinned copies, loopback-only test guard,
  process-group timeout handling and checkpoint ledger. Test selection
  now uses a disposable git repository for rename and import cases.
- The integrated review prompted separate labels for sent messages
  and budget charges, stronger checks for positive delivery and a
  nullable request purpose, plus coverage for indirect imports.
  The fix audit raised one further helper-chain gap, confirmed with
  an intermediate support module. The selector now scans Python
  helpers too. Two conditional crash concerns were cleared by tracing
  callers. Agent reports receive API projections, and specialist runs
  have separate routes in `app.js`. Existing reports keep their content.
- The fresh operator exercise surfaced a trap with shell redirection.
  The guide now uses the returned report ID and `--out` for raw HTML.
  Verified both local exports byte for byte after a restart without
  grants.

## Cross-interface acceptance

- `tests.test_workspace_consistency` exercises CLI, API, compact results,
  trace replay, both export formats and saved snapshots. It covers a
  missing MCP method, a changed answer, a stale repeat, insufficient
  regression coverage, an interrupted job and older evidence.
- The installed wheel passed both scripted fixture workflows. Eight
  private workspace copies contained 39 agent entries (33 distinct IDs),
  35 finished and four stopped. Recounted 80 method summaries and 35
  intersections from the recorded trials. All agreed. The 43 existing
  report records stayed byte-identical. Copies can share runs.
- Chrome at 1360 and 390 pixels with reduced motion checked the
  counts, coverage, keyboard preview, saving and page widths. The
  test waits for the visible dialog to avoid reading an earlier
  preview. The saved DKAN run recorded 21 direct and four protocol
  requests. CKAN recorded 22 direct and six protocol requests.
  Both had two tool calls and two matched attempts. These results
  verify reporting on scripted trials only.

# 0.12a · Named evaluations

22 December 2026 · Base `f2f96d1`. Codex owns the shared workspace code,
CLI, dashboard, tests, installed acceptance and documentation. Critical
review for consent, disclosure and integrity of comparisons.

## Plan

Use a finished agent test as an explicit fixed baseline. Link a unique
private name and an opaque evaluation ID to that record. Retain the
source revision and method settings. Keep editable configurations separate.
Preview a locked repeat with current grants and model availability.
Require approval for every new launch and explicit model consent.
Protect the source and baseline until retirement. Never automatically
replace a missing revision, enable traces or copy private answer keys.
Use the existing match and report paths. Thresholds belong in 0.12b.

Claude Fable 5.2 reviewed the plan and study validation excerpts before
implementation. Pin source and settings independently of live export,
bind the approval to the launch ID and current preview, check it again
under the workspace lock, and publish association with the queued job.
Check name collisions, failed dependencies, stale approvals and retries.

## Acceptance

Save on one client, reopen in the other and preview without traffic.
Run a scripted evaluation with Direct and Guided on each provisioned
local DKAN and CKAN copy. Inspect matched scores and saved reports,
test restart and retirement, then park the labs. Exercise real-model
consent only against a loopback provider double. Check compact output
and portable reports for disclosure, and verify desktop, mobile,
keyboard and reduced motion. No inference or public pilot.

## Delivered workflow

Each evaluation has an opaque ID, a private name and one fixed baseline.
A baseline can anchor one active evaluation. Save from a finished agent
test or the Evaluations library. Repeats link back to that baseline.
Inspect the questions, granted destination, recipient, optional local CA
fingerprint, methods, tool settings, costs and trace reset before launch.
A repeat uses the same source revision. Rechecking a portal answer can
still make a question stale. An incomplete baseline remains visible with
a coverage warning and uses the existing paired scoring rules.

The CLI equivalents are `save-evaluation`, `evaluations`, `evaluate` and
`retire-evaluation`. See the [operator guide](../src/opendata_agent_check/workspace/guide.md#named-evaluations).
The same flow works through an attached owner. A compact foreground
result includes the original baseline, repeat ID and matched comparison.
Reports use the existing report command. No private name or approval is
stored in the exported study or report.

Retirement releases the deletion protection on the baseline and its
question set without deleting either. Historical runs still refer to
their original baseline. A subsequent evaluation starts a new history.
Deleting an individual repeat removes that run from the list. Existing
editable configuration shortcuts still work independently.

## Local acceptance

The separate frozen-data lab passed its DKAN catalogue checks but its
home page returned 403. PortalScope honored the refusal and stopped
before detection. No grades came from that copy. Both research stacks
were returned to their original parked state. The ordinary development
portals were already running. Both used existing TLS trust and explicit
loopback mappings, with no changes to the portals.

For each development site, scan a sample of five, generate questions
and choose the first two row counts. Run one scripted attempt per
question with Direct and Guided, then save that test as the baseline.
In the retained two-site workspace, repeat once from the CLI and once
from the browser. Use identical request IDs for the CLI retry. Save and
reopen both HTML comparisons on each site.

| Development portal | Questions generated | Baseline correct | CLI repeat correct | Browser repeat correct | Excluded per comparison |
|---|---:|---:|---:|---:|---:|
| DKAN | 34 | 4/4 | 4/4 | 4/4 | 0 on each side |
| CKAN | 32 | 4/4 | 4/4 | 4/4 | 0 on each side |

All four comparisons preserved the baseline. The two sites supplied
different questions. These are workflow checks with a script. They
provide no estimate of AI model performance or cross-site ranking.
Readiness was separate. DKAN had 18 passing and eight failed checks.
CKAN had 18 passing, seven failed and one inapplicable check.

Chrome acceptance covered desktop and 390 px width, reduced motion,
keyboard review and launch, creating from the library and from a run,
repeat history and saving a report. The CLI reopened browser-created
evaluations, previewed them and retired the temporary entries. A restart
showed two named evaluations with two repeats each and four snapshots.
All four private HTML files matched their saved snapshots. Separate
loopback provider doubles exercised model consent, its reset on return
and a lost answer on each platform. No public sites or actual inference
services were used.

## Review and validation

Claude Fable 5.2 reviewed the integrated diff against `f2f96d1` and
the fixes in separate sessions. It provided operator steps from guide
excerpts. Codex executed those steps locally. Reviewers received scoped
source and instructions only.

- The initial critique highlighted source revision drift and request
  replay. The first mutation pass caught 86 of 87 then-selected changes.
  The surviving reversal removed the pin check. Launch still rejected
  the stale approval, so the original test missed the weaker preview.
  A new assertion checks rejection at preview. All 12 named evaluation
  mutations were detected in the focused rerun.
- The integrated review raised a concern about boolean CLI consent.
  The parser takes a string. The attached provider test confirmed that
  missing or stale consent fails and a matching receipt works. The
  active job and association are published under the workspace lock.
  Retirement during a run is rejected. Stopped and failed comparisons
  keep the existing no-verdict behavior.
- Local addresses and CA fingerprints are reviewed afresh. A changed
  grant after preview invalidates the approval. The browser now exposes
  the CA fingerprint and incomplete baseline coverage. The local or
  public access mode must match the baseline.
- The audit raised a possible mismatch between displayed and approved
  questions. Execution records the full selection before admission, so
  incomplete coverage did not reproduce it. The UI additionally checks
  ID membership and count before enabling launch. Manual replies get a
  separate disclosure. A fresh audit found no remaining issue with
  those checks. The trace flag is forced off. The nonce checks both
  settings and evaluation identity.
- The operator exercise clarified duplicate names, preview lifetime,
  request retries and the finished state in the guide. The browser
  harness initially read a hidden login heading and a later check
  looked for source IDs on the save receipt. The corrected checks use
  the visible page and the evaluation listing.
- `test_evaluations`, `test_evaluation_approval`, the terminal action
  inventory and installed wheel checks passed. The full suite ran
  2,592 tests. Full unfiltered mutations and release CI remain separate
  pre-merge and release checks.
- The integrated `tools/mutation_check.py --changed f2f96d1` run
  passed its isolated baseline and detected all 93 affected mutations,
  including the asset server checks and the strengthened pin test.

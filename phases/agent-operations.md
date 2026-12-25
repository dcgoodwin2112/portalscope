# CLI and Observatory parity

18 December 2026 · Implementation and verification · PortalScope 0.10.0

**Goal.** A fresh session can run a study from an approved target to a
portable report without a browser, one-time browser code or running web
server. A human can open the same results in Observatory later. When
both clients are present, they see the same run and can coordinate it.
The [operator guide](../docs/agent-operations.md) covers the current release.

## Implementation status

All four milestones are available on this branch. Start with
[the packaged guide](../src/opendata_agent_check/workspace/guide.md) or
`portalscope workspace guide`. The original gap analysis below records
the starting point. The [verification log](#verification-log) records
the evidence for the new interface.

## Evidence before Phase 6

The installed command exposed 13 subcommands. The workspace dispatched
25 actions. These counts measure different things. Test parity by user
outcome, including what is saved, what is withheld and how a run stops.

| Outcome | Available today | Remaining work for a terminal session |
|---|---|---|
| Check a site, reuse a sample | `check`, `--same-sample`, `compare` and a read-only workspace import for compatible layer 1–4 checks | Register the same exact local grants, choose a workspace baseline, stream progress and write the same run record |
| Prepare questions | `questions` creates three template families. `tasks` can consume more portal-derived templates | Generate all calculations, select IDs, build and verify custom questions, preview imports and save revisions |
| Grade with supplied keys or manual review | Standalone hand-written questions have a different file contract | Preserve private references and provenance, pending reviews and explicit decisions without returning keys |
| Run evaluations | `tasks` offers scripted, local and hosted providers, multiple conditions, MCP and traces | Expose saved sets, built-in probe, configurations, grant tools, correction modes and selected trials under workspace policy |
| Run Discovery | The checkout runner supports fixed grant schedules, continuation and serial follow-ups | Expose the registered models, portals, scenarios, methods, workers, deadlines, token limits and baseline available in the dashboard |
| Inspect and compare | Standalone results, `compare`, `trace`, `observe`, `aggregates`, `agent-paths` and recovery commands | Retrieve journeys, claims, guidance, grades, matched and unmatched trials, per-cell reasons and costs by ID |
| Report and manage | Standalone runs write Markdown. Offline HTML supports replay | Preview, save, list, export and reopen the same script-free HTML and Markdown summaries. Support run names, pins, repeats, cancellation and explicit deletion |

The standalone task runner's `--max-seconds` covers the run. It cannot
reproduce Discovery's per-call timeout by accepting the same number.
Likewise, Discovery's Guided grant study and a generic `fetch-guided`
trial have different starting information, tools and grading. Preserve
these differences. Keep CLI-only capabilities including validation, MCP
and hosted providers available without granting them to the browser.

**Browser-free proof.** On 18 December, on each bundled loopback fixture,
the public CLI ran a scan and same-sample comparison, generated three
questions with one per template, ran six scripted trials and produced
Markdown and offline HTML. In a separate temporary store, the Python
workspace actions imported the scan, reran its sample, generated questions,
ran two scripted trials and saved a comparison and an evaluation report.
Both HTML and Markdown outputs matched after reopening the store. A second
owner was refused. No GUI, model inference or public portal was involved.
The latter exercise used internal functions, not a shipped CLI interface.

## One implementation, two clients

Keep execution in Python. The shared boundary starts at
[`Actions`](../src/opendata_agent_check/workspace/api.py) and
[`Workspace`](../src/opendata_agent_check/workspace/engine.py).
Give the CLI named, validated operations over that boundary. Keep the
HTTP adapter responsible for browser authentication and origin checks.
Retain redaction and field allowlists in the common layer. Move any
decision that affects a grade, matched cohort or report out of JavaScript
and test it against the existing UI. No browser scripting, arbitrary
action passthrough, direct record edits or parsing human output.

- **Default execution.** Run in the foreground against a private store.
  Acquire its existing lease and wait for the worker to settle before
  returning. A closed browser or a detached terminal must never mark an
  active run complete. Persist a launch identity before making requests.
  A retried launch with the same identity and settings returns the same
  job. A deliberate repeat creates a new ID.
- **Coexistence.** The current store takes an exclusive file lock and
  reopening it marks unfinished work interrupted. A busy store should
  return a structured error, never break the lock or silently create a
  second store. For concurrent use, let the existing owner accept local
  commands over an owner-only Unix socket on supported systems. Verify
  the peer, protocol and workspace identity. Reuse that transport for a
  headless worker when detached jobs are needed. Keep the default
  foreground command independent of a daemon. Preserve the standalone
  CLI on platforms without workspace support.
- **Draft lifetime.** The builder, import selection and private references
  currently live in memory. Before separate invocations can verify and
  save a set, support a single verify-and-save operation with explicit
  selection and a source digest. A preview can be revalidated on apply.
  Reject changed inputs. For live editing, use the owner's expiring
  draft. Never serialize a private key into an invocation, plan or log.
- **Machine output.** Make a versioned JSON result available for each
  operation. Include operation, request ID, run ID, state, coverage,
  effective settings, warnings and artifact references as applicable.
  Use a separate JSON Lines mode for bounded progress with sequence
  numbers, resumable reads and one terminal record. Keep diagnostics
  on stderr. Distinguish an execution error from a completed run with
  missing coverage or wrong answers. Make grading thresholds opt-in.
- **Authority.** Bind plans to explicit target grants, question digests,
  permitted model IDs, disclosure choices and budgets. Preview locally
  before sending data. Scope a noninteractive authorization to a specific
  study or an explicitly approved batch. Fail closed on drift. A saved
  configuration, a model reply and a portal page confer no permissions.
  Keep private review separate from safe summaries. A model assessment
  must never silently become a human decision.

## The handoff between a person and an agent

Make **Export study plan** and **Copy CLI command** available from
the dashboard setup and a completed run. A person can configure a
comparison once, ask an agent to rerun it after a portal change, and
open the resulting run ID. In the other direction, allow the dashboard
to preview a CLI plan without executing it. Show which inputs changed
before the repeat. An exported plan must never grant access on its own.

Keep three artifacts distinct.

| Artifact | What it records | How it travels |
|---|---|---|
| Study plan | Version, target alias, pinned question revision or generation rules, conditions, model identifiers, repetitions, budgets and baseline references | Reusable JSON without credentials, grading keys, private prompts, workstation paths or saved consent. Bind references locally and reject missing inputs |
| Run record | Immutable effective settings, resolved input digests, execution state, evidence, limitations and artifact references | Private workspace with a stable ID. A repeat creates a related run. A resume reconciles the existing one |
| Report | Selected, redacted findings and matched denominators with source run IDs | Regenerate offline from the same saved records. A shared copy omits private labels and addresses |

For a new target, separate permission to scan from permission to send
records to a provider. The operator may authorize both in one request.
If only a scan is authorized, return a readiness report and a proposed
evaluation plan with the data recipients and bounded workload. No UI
step should be required to apply an already authorized plan.

## Delivery sequence

The acceptance criteria below apply to both clients.

### 1. One complete workflow without the dashboard

Add a `portalscope workspace` command group alongside the existing
file-based commands. Start with capabilities, plan validation, scan,
question generation, scripted and registered local trials, read, compare
and report. Allow a versioned JSON study plan to compose the same
operations. Include a local-only preview showing the matrix size, data
recipients, request ceilings, timeouts and artifact policy. A live
preflight that reads a portal must be explicit. Never promise an exact
cost before questions have been generated.

For a prepared study, set SITE and use the approval digest from the preview.

```sh
portalscope workspace capabilities --json
portalscope workspace plan study.json --target "$SITE" --json
portalscope workspace run study.json --target "$SITE" --approve "$APPROVAL" --jsonl
portalscope workspace show RUN_ID --json
portalscope workspace compare BEFORE_ID AFTER_ID --json
portalscope workspace report AFTER_ID --baseline BEFORE_ID --format html --out summary.html
```

**Acceptance.** Begin with an empty private directory and one fixture
of each platform. Run a scripted workflow with browser and web server
absent. Reopen it in Observatory. Repeat in the opposite direction.
Compare IDs, samples, question fingerprints, grades, limitations and
report content after normalizing only timestamps and generated IDs
between independent runs. Reopening one run preserves its exact ID.
A busy workspace, refused request, stale question, interrupted launch
and duplicate submission each have a distinct tested outcome.

### 2. Discovery and long-running jobs

Expose explicit model, portal, case and method lists, parallelism,
per-reply and per-call limits, whole-trial budget, matched baseline,
single-cell repeats, status, watch, stop and reconnect. Add owner
attachment and headless background execution. Keep partial outcomes and
count scheduled, settled and matched trials separately. Bind reuse to
the original protocol and question set. Do not broaden grant methods
to arbitrary sites.

**Acceptance.** Reconstruct the Qwen Guided and Optimized setups at
4,096 and 8,192 tokens, 240 seconds per call, one worker and both portals.
Verify the 12-cell plans without live inference. Test a scripted provider,
the saved study and a disconnected client. Replay and report generation
must send zero portal or model requests. With a separately authorized
live run, compare the same stored result in both clients.

### 3. Authoring, grading and investigation

Cover custom calculations, import preview and selection, saved revisions,
private grading, reference visibility, review provenance, claims,
guidance, calculation feedback, recovery, three-way comparisons,
configuration reuse, labels, pins and report lifecycle. Require explicit
IDs for destructive operations. Keep supplied keys inaccessible and raw
replies out of routine JSON, progress, errors and shared reports.

**Acceptance.** Use mixed grading and an intentionally incorrect claim.
Assert that changing a manual decision leaves automated grades intact.
Test missing and modified evidence, expired previews, arbitrary input
fields, redaction canaries, out-of-scope origins and attempted privilege
expansion. Verify the same matched denominator and report on both paths.

### 4. Prevent drift and support fresh sessions

Map every entry in the workspace action registry to an end-to-end test
or an explicit presentation-only exemption. Include decisions currently
made in the browser. Require a paired terminal test when adding a new
operation. Exercise a clean installed wheel away from the checkout.
Keep one operator guide and machine-readable examples. Add thin optional
Codex and Claude Code skill entry points for users outside the repository
once the command contract is stable. Each should discover the installed
version and use the same guide and plan format.

**Acceptance.** A new session with only a target, approved scope and
installed PortalScope can discover supported operations, run the study,
explain missing coverage, deliver a portable report and hand off a run ID
to another session. No repository internals or previous chat required.

## Standalone CLI baseline

On both fixtures, replayed the guide’s shell blocks using scripted trials
and a local OpenAI-compatible provider double. Each path produced six
trials per portal, two scan reports, a task report, a comparison and
offline HTML. The installed CLI fixture smoke test and 114 focused tests
passed across workspace agents, Discovery, authoring, imports, grading,
claims and aggregates. The inventory below matched all 25 registered
actions at that time. Two new actions now cover plan exchange and CLI review provenance.

## Coverage inventory

Check the live registry in `workspace/api.py` when implementing each row.
Names here are internal references for tests, never a public RPC promise.

| Workflow | Current actions |
|---|---|
| Launch, monitor and retrieve | `start`, `index`, `read`, `stop`, `studyPlan` |
| Questions and grading | `generate`, `build`, `draft`, `reveal`, `saveQuestion`, `previewImport`, `checkImport`, `stageGrading`, `review`, `assess` |
| Evaluation and diagnosis | `trials`, `discover`, `checkClaims`, `grantCase`, `guidanceReview`, `repeatComparison` |
| Run management | `configuration`, `edit`, `remove` |
| Reports | `preview`, `report`, `deleteReport` |

## Verification log

18 December 2026 · Codex driver · Claude Fable 5.2 reviews in independent
sessions. The named scenarios are in [test_terminal.py](../tests/test_terminal.py).

| Phase | Evidence | Fable findings received / reproduced / dropped |
|---|---|---|
| 6a · Foreground study | `test_study`, `test_safety`, `test_direct` on both loopback platforms. The CLI and dashboard share run IDs, sample reuse, saved HTML, task projections and reports. Duplicate requests, interrupted records, busy stores, invalid grants and drift are tested. | 4 / 4 / 0. Reserve output before requests, keep started IDs, require a matching disclosure digest, separate result data and distinguish error codes. |
| 6b · Discovery and handoff | `test_discovery`, `test_owner` and a Chrome walkthrough on desktop, 375 px and 1280 × 720. Both Qwen limits and both methods planned 12 cells each. A provider double completed the matrix and a one-cell repeat. A browser setup exported to the CLI and a CLI run reopened in the dashboard. | 4 / 4 / 0. Fix stop status, warn after disconnection, tailor the copy command to the owner and verify the socket before announcing readiness. |
| 6c · Questions and private evidence | `test_revisions`, `test_private`, `test_native_guidance`, `test_manage`. Revalidated portal answers, private grading inputs and selection. Rejected the unsupported 323500 duplicate claim. Matched scores stayed separate from reviews. Tested altered evidence, native metadata and saved snapshots. | 4 / 4 / 0. Suppress private file output on stdout, bind receipts to verification, isolate drafts and allowlist attached operations, record CLI provenance. |
| 6d · Fresh sessions | `test_registry`, `test_entry_points` and [wheel_workspace_check.py](../tools/wheel_workspace_check.py) cover the 27-action inventory, machine-readable examples, skill export and a clean installation on both platforms. | See integrated checks below. |

The initial Fable plan review raised four design issues. We addressed all
four with opt-in same-user attachment, explicit grants and digest checks,
distinct assessment channels and tests for retries and changed settings.
The digest checks are for a trusted operator. They cannot certify who
authorized a study. The same-user boundary is documented in DECISIONS.md.

A separate Fable audit after 6c returned four observations. Three reproduced.
Failed commands left an empty file, an unfinished repeat lost its baseline,
and the peer test could pass with one side disabled. The fourth suggested
a save could return success without a verified draft. The existing state
machine already rejected that path. A guard now also rejects any future
unrecognized state. The peer checks were exercised independently.

No real model benchmark or external portal was required. Model recipients
in the test runs were scripted or loopback doubles. The researcher still
needs live model authorization for a future performance comparison.

### Integrated checks

- The final Fable 5.2 acceptance review returned four findings, all
  reproduced and corrected. Plan and run accept dry runs locally and when
  attached. Preview ceilings use the enforced settings and solver limits.
  The installed examples reach the actual import and grading parsers.
  The guide covers both project skill directories. The parity scenarios
  also check that each mapped command executed successfully.
- A fresh operator used the exported skill and the installed CLI alone
  against a temporary CKAN fixture. The scan sampled five datasets and
  sent 34 requests. Both selected questions finished in both conditions
  with zero model tokens. The one usability finding reproduced. The
  readiness report now labels check totals separately from item gaps.
- The final suite passed 1,998 tests. The complete mutation run detected
  3,207 of 3,207 changes, including all 12 new terminal cases. An early
  focused run missed the client peer check because both ends were mocked
  together. Separate client and server tests detected each omission.
- A clean wheel outside the checkout passed both portal studies, launch
  reconciliation, detached scans, offline report reopening, both MCP
  profiles, scripted task tables and validation commands. Both exported
  skills passed the skill validator. Chrome repeated the study exchange
  and narrow and projector layouts with no reported browser errors.
- The dashboard and worker accept CLI attachment only by explicit choice.
  Use exclusive access for deletion. The short-path constraint comes
  from the operating system’s Unix socket limit. The local checks do
  not cover hosted providers, live inference or a release deployment.

## Operator acceptance follow-up

18 December 2026 · Codex implementation · Local verification

Four independent sessions, one per operator and portal, completed the
same task on local DKAN and CKAN. Codex and Claude Code each generated
questions, ran Gemma 4 E2B and GPT-OSS 20B and produced reports. Two
initial Codex scans recorded no HTTP response. The subsequent scans
reached both sites. The historical data remains unchanged.

| Operator need | Implementation | Regression tests |
|---|---|---|
| Compare two models without claiming the portal changed | Explicit workspace model mode, paired counts by method and key source, saved HTML and Markdown | `Terminal.test_models`, `Terminal.test_model_keys` |
| Detect a scan that never reached HTTP | Derive a diagnostic from recorded attempts, stop the study, preserve inspection | `Terminal.test_blocked` |
| Keep full evidence out of routine agent transcripts | Project a compact response at the owner for local and attached calls | `Terminal.test_compact`, `Terminal.test_discovery` |

Replay used copies of the four stores and verified model scores against
all 32 original trials. Each model completed eight direct and eight
guided attempts. Both answered all guided attempts correctly. GPT-OSS
answered one direct attempt correctly and Gemma answered none. These
are repeated observations on the same small grant sample. They provide
a regression check for the comparison and report, without establishing
relative performance on other data.

### Follow-up verification

- Independent plan review covered model identity and configuration,
  scan evidence and the owner socket. Independent security review
  found that a reply without an answer can be malformed or an explicit
  decline. It also identified missing key provenance. The fixes preserve
  those distinctions and exclude manual work from paired scores.
- A fresh audit distinguished all-attempt and paired declines, and
  reproduced changing portal instructions under the same source label.
  The regression in `Terminal.test_portal_guidance_comparison` exercises
  two different DKAN guidance texts. The report and dashboard warn
  that the recorded source does not prove the content stayed fixed.
- 2,003 tests passed. The affected mutation check against `bd4695c`
  detected all 230 changes including nine new cases. The full repository
  mutation pass remains a pre-merge check.
- Clean wheel checks passed on both loopback fixtures, including
  attachment, saved reports, MCP, scripted tasks and validation. The
  installed CLI regenerated all four comparison reports from copies,
  reopened them byte for byte, detected both unreachable scans, and
  reduced comparison data from roughly 32 KB to 2 KB per session.
- Chrome exercised keyboard selection, switching comparison modes,
  report preview, save and reopen, and blocked scans with reduced motion
  at 1280 × 720 and 375 × 820. No browser errors or page overflow.
  No live model calls or new external portal requests were needed.

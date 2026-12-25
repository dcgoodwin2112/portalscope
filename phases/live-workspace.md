# PortalScope as a live testing workspace

**5a through 5d · Driver Codex · 17 December 2026**

Open PortalScope, enter a site, start a bounded test and investigate the first
interesting result while the rest of the work continues. After changing the
site, rerun the same test and see what changed. Generate a short report from
the saved evidence.

I recommend making **Runs** the home screen and **Compare with baseline** a
choice at launch. The highest-value interaction is selecting a changed result,
seeing the two pieces of evidence side by side, then running the experiment
that would test the next explanation.

Phases 5a and 5b replace the future Watch and Ask sequence in the
[Observatory plan](observatory.md#delivery-status-and-next-steps). See the
[updated project plan](../PLAN.md). The CLI and saved replays stay independent. The three
screen studies use local fixture evidence.
Run IDs, timings and in-progress states are illustrative. The studies illustrate the intended workflow.

## What the current product taught us

I checked both loopback fixtures twice, reusing the sample within each pair.
I compared the results, generated questions, ran scripted direct and guided
trials, then opened both combined exports and both comparison pages in a
browser at 1360 × 840.
The scripted replies exercised navigation, with no live model involved.

| Local fixture change | Observed result | What the workspace should make easy |
|---|---|---|
| DKAN home page gained API description links | `access.api-link` went from fail to pass. The home page went from zero to two qualifying links. Another 25 findings stayed the same. | Open the changed row, inspect request 2 and test separately whether agents follow the link. |
| CKAN enabled SQL | `api.sql` went from fail to pass on a one-row query. Another 25 findings stayed the same. | Distinguish a working portal operation from an operation offered to a model, selected and used correctly. |
| All four check runs finished successfully with incomplete coverage | The DKAN rerun located four of five sampled datasets. A resource required authentication. | Keep job state, coverage and individual outcomes separate. A finished job can contain failures and gaps. |

The current combined export opened on the first agent question. Both exports
gave Present a permanent place in the header. On the checks screen the first
visible evidence was the selected layer's finding summary. To investigate
the corresponding HTTP request I had to look in the saved files. Today the
user also assembles the runs, pairs and output paths before opening the UI.

Both Compare pages correctly showed “0 with different coverage” alongside
notes that the runs were incomplete. Those answer two different questions.
Show **what was missed** beside each run and **what differed** between
runs. On CKAN, the viewer reported one changed item. Let the user select
that item directly to inspect the supporting request.

Keep the midnight palette, mint selection, plain-language outcomes, evidence
tables and restrained motion. Use smaller headings, tabular numbers and more
room for results. Retain Mission Control's overview, use the Living Network
to inspect real calls in Journey, and open the Digital Twin from a verified
source match. Keep the grant stories and Present in offline examples. Give
the live header to the current job, its limits and Stop.

## The operator's workflow

### 1. Start from a URL or a previous run

[View the new run study](live-workspace/setup.png)

- Open a local workspace once with a proposed `portalscope serve`. After that
  use the browser for every run. An empty workspace opens the form. Returning
  users see active work and recent runs with **New run** always available.
- Enter a public HTTPS URL including any base path, or select an approved
  local origin. Allow pasting an approved local URL too. Validate syntax
  on entry. Typing, previewing a plan and selecting a baseline send no
  traffic to the site. Explain blocked addresses and how to register a local
  development site. Detect DKAN or CKAN after launch.
- Default to **Portal checks**. Show the sample, layers, pacing, maximum
  requests per origin and who receives data. A separate **Agent tests** choice
  adds question set, named model, access methods, attempts, call, time and
  token ceilings, and trace disclosure. Keep unsupported options out of the
  form until available. Never launch a model as a side effect of a check.
- Offer a compatible baseline and **Reuse sample**. Label fresh sampling
  explicitly. Save the settings with the run. **Rerun** opens an editable
  copy with differences highlighted. A changed target starts a fresh setup
  and clears incompatible sample and question selections.
- History shows target, start time, test type, model where relevant, job state
  and coverage. Allow labels, filtering, pinning a baseline, opening, comparing
  and removing local records. One run has one stable address in the workspace.

### 2. Inspect results before the job finishes

![Provisional DKAN findings with a selected API link change and its HTTP evidence](live-workspace/live.png)

Put the current action, elapsed time, budget consumed, sample coverage and
completed outcomes above a stable table and evidence panel. Report “11 of 60
requests allowed” separately from progress. A ceiling cannot predict the
number of requests. The four check layers are filters because the runner
can return to an earlier layer.

| Select | Show in context |
|---|---|
| Finding | Status and reason, affected items, excluded items, related requests, what the check establishes and one relevant next test |
| Request | Method, redacted route, status or refusal, latency, bytes and the checks that used it. Show reuse and blocked requests without counting them as fresh traffic. |
| Sample | Enumerated, selected, located and unavailable datasets or distributions, with reasons and any truncation |
| Activity | Ordered events, current wait, last update and stop reason. Quiet periods can mean pacing or waiting for a model. |

Selecting a row pins it. Continue updating counters and show “3 new results”
without moving focus, ordering or scroll position. **Follow live** returns to
the newest activity. Filtering, exploring history and closing the tab leave
the worker alone. **Stop run** stops future work at the next safe boundary,
shows any outstanding request and preserves partial evidence. Retry creates
a new run. No changes to an active experiment's inputs.

Use text and symbols alongside color, keyboard navigation, reduced motion and
a quiet status region for milestones. On narrow screens open the inspector as
a detail view with Back restoring the exact filter, row and scroll position.

### 3. Test an agent against the same site

[View the agent trial study](live-workspace/agents.png)

Offer **Test with an agent** on a finding or finished run. Carry the target
and the originating finding into setup. Explain whether a graded question
actually exercises that finding. A generic fetch test may bypass discovery.
Show **Generate questions** as a separate budgeted portal read. Let the user
review the prompts, selected datasets, eligible questions and planned trial
count before starting. Reuse a saved set when possible and recheck eligibility.

Show a question-by-condition matrix with attempts underneath. Selecting a
trial opens its call sequence, evidence, guidance and data visibility. Align
direct and guided routes by call number, label elapsed time separately and
show only observed steps. Distinguish requests, returned results, delivery
to a later model turn and the final grade. While a reply is outstanding show
the wait. Do not infer reasoning, delivery or correctness from a tool call.

The [CKAN maximum example](../src/opendata_agent_check/observatory/maximum.html)
illustrates the payoff. A user can pin the first completed trial while the next trial
runs, see eight pages covering rows 1–80, then locate the largest grant at
row 88. A generic site only gets row highlights with matching source, version,
ordering and query evidence. Otherwise show the known counts and the gap.
Keep specialized grant experiments labeled. Show factual accuracy, formatting,
verified evidence and recovery separately where captured. Preserve original grades.

### 4. Compare during the run and after it

Use the same comparison component beside live results and on **Compare**.
Start with one active job and one saved baseline. It covers the common
before-and-after workflow without doubling site pressure or competing for
one local model. Let users watch conditions within a job and browse any saved
pair while it runs. Later, two independent active jobs can use the same
two-column view once shared budgets and isolation are tested.

- **Live.** Show provisional changes only for aligned, completed observations.
  Use Pending until a counterpart arrives. If identity or sample membership
  is unresolved, show the two observations without a change verdict. Keep
  unavailable, refused, skipped and stale work separate from incorrect answers.
- **Final.** Recompute from the published files using Python's existing
  comparator. Show changed findings, unchanged findings and coverage differences
  separately. For trials show matched completions, scheduled totals, exclusions
  and measured effort. Selecting a change opens both sides at the same item or
  attempt. A repeat baseline can reveal normal variation.
- **Different setups.** Keep model changes, different portals, paths or question
  sets visible. Allow descriptive side-by-side inspection even when a paired
  result is unavailable. Explain the exact mismatch and offer a compatible
  rerun. Label a local-versus-production review as cross-environment. Never
  attribute a difference to a site edit just because the newer run improved.

### 5. Produce a report that stands alone

Offer **Generate report** from a finished run or comparison. **Reports**
lists saved versions with their source run IDs. Start with Markdown and
script-free, printable HTML. Browser printing provides PDF output. Keep raw
JSON and the private replay in a separate technical export area.

Default to a concise first page with scope and date, what changed, what the
evidence supports, outstanding problems, coverage limits and the next test.
An optional appendix gives check IDs, settings, comparable denominators and
redacted evidence references. Show a preview before saving. A stopped run
can produce a clearly marked partial record without a final verdict.

> **DKAN example** — The home page now links to its API description. One of
> 26 findings changed and 25 stayed the same. Four of the five sampled
> datasets were located. This check establishes that links are present.
> To measure their effect, repeat the same agent questions and inspect which
> routes each attempt actually used.

Build reports from an allowlist. Omit local addresses, sensitive parameters,
credentials, raw replies, hidden source data and traces by default. Test
the entire file, including metadata and print output. Exports must work
offline without access to the workspace or a running server.

## How to build on the existing code

Keep execution separate from exports. A local application may start jobs. A downloaded
`observe` file remains inert with respect to the network and runner. Reuse
display components and Python projections without relaxing the export policy.
Use the standard library and bundled browser assets for the first pass.

| Existing code | Proposed change |
|---|---|
| [CLI setup](../src/opendata_agent_check/cli.py) and [task commands](../src/opendata_agent_check/tasks/commands.py) | Extract typed run settings, validation, budget preview and execution functions shared by CLI and server. Accept named options and IDs. Never build a shell command or parse console text. |
| [Run](../src/opendata_agent_check/run.py), [RequestLog](../src/opendata_agent_check/requestlog.py) and [Results](../src/opendata_agent_check/results.py) | Add an optional observer for cleaned request, platform, sample and finding events. Retain request sequence IDs in the display projection. Prove identical artifacts with the observer off and on, allowing for clocks and generated IDs. |
| [Task runner](../src/opendata_agent_check/tasks/runner.py) and [Trace](../src/opendata_agent_check/tasks/trace.py) | Emit trial lifecycle and bounded tool metadata. Reconcile delivery when a later request actually includes a result. Keep detailed capture opt-in. Never expose an answer key ahead of grading. |
| [Viewer](../src/opendata_agent_check/observatory/app.js) and [projections](../src/opendata_agent_check/observatory/__init__.py) | Split screen state from rendering. Update stable rows by ID. Share evidence views with replay. Keep job controls and server access in a separate entry point. |
| [Compare](../src/opendata_agent_check/compare.py) and [comparison projection](../src/opendata_agent_check/observatory/comparison.py) | Share eligibility rules for provisional rows and final comparisons. Extend detail beyond changed-item counts. Reuse the sanitized projection for reports. |

**Execution and recovery.** A single worker owns each immutable job. Record
queued, running, stopping, finished, stopped, interrupted or failed separately
from coverage and grades. Assign a run ID and monotonic event sequence. Start
with a snapshot plus short, cursor-based polling during active work. This
is enough for paced requests and whole model replies. Bound retained events,
recover a missed cursor from the latest snapshot and stop polling at completion.
A slow or disconnected browser must never block the worker or repeat a request.

`Results.write` validates and publishes the files at the end. Tailing
`trace.jsonl` cannot provide this experience. Keep a private, bounded progress
record separately, reconcile against the published artifacts and surface any
mismatch. Rebuild history from workspace-owned run directories. After a crash,
mark unfinished work interrupted and never automatically repeat a model call.
Offer prior CLI runs through a validated, read-only import from explicitly
registered directories. Keep retention and deletion visible.

**Network and privacy.** Bind the UI to loopback only. Validate Host and
Origin, authenticate reads, protect state changes against cross-site requests
and deduplicate starts. Use short-lived sessions and same-origin local assets.
The browser never fetches a portal directly. All outbound requests stay with
`Fetcher`, including address and redirect checks, robots rules, pacing, limits
and redaction. Permit public HTTPS through the normal checks. Require an
explicitly registered exact origin for local HTTP or private access. A local
grant cannot authorize other private destinations, the workspace itself or
a model endpoint. Check each connection and redirect.

Keep secrets, provider destinations, MCP commands, profile paths and output
paths outside browser control. Offer only operator-configured choices and
enforce ceilings server-side. Treat portal and model text as untrusted data.
Redact before storing or sending events, filter fields again for display and
escape all outputs. Never put a session secret into a report or URL history.

## Delivery order and acceptance

| Increment | Deliverable | Demonstration required before moving on |
|---|---|---|
| 5a · First live check | New run, underlying worker, local and public target policy, live findings and requests, Stop, reconnect, saved history and existing Markdown report | From the browser, start DKAN and CKAN independently. Select a finding before completion, refresh, reconnect, stop one and reopen the other after restart. Compare with CLI output. Simulate a public address with the injected resolver and loopback transport. |
| 5b · Rerun and compare | Baselines, same sample, import prior runs, provisional changes, final comparison and printable single-run or comparison report | Recreate both one-change examples above. Show no false regression for pending work. Prove coverage stays visible, a different target is flagged and the report opens offline without secrets. |
| 5c · Live agent tests | Explicit generation or reuse of questions, trial and condition view, budgets, Journey, Evidence, comparison and reports | Run scripted direct and guided attempts on both fixtures. Verify late delivery, stale questions, a missing trace and cancellation. Reconcile counts and grades with CLI. Then validate with the existing local models in a separately authorized run. |
| [5c.1 · Custom questions](#phase-5c1--portal-verified-questions) | Operator wording with portal-derived answers | Verify an additional field on both portals, save a revision, recheck at launch and exclude stale results. |
| [5c.2 · Bulk imports](#phase-5c2--bulk-question-imports) | Bounded local parsing, field mapping and batch verification | Preview without requests and save only verified selections after explicit confirmation. |
| [5c.3 · User-supplied answers](#phase-5c3--user-supplied-answers) | Private keys with provenance and review status | Prove key isolation and exclude ungraded questions from accuracy. |
| [5d · Evidence review](#phase-5d--evidence-review) | Verified source views, operation selection, answer quality and recovery when supported, repeat comparisons and reusable configurations | Reconstruct the CKAN row-88 case from saved evidence. Remove the source match and verify that the row claim disappears. Explain the difference between a portal change and a different client toolset. |

**First release target — 5a and 5b together.** A portal maintainer should be
able to test a change and take away the evidence without returning to a shell.
Validate 5c with the existing local models before expanding the model list. Defer open-ended chat, parallel
model execution, presentation authoring, scheduled scans and shared hosting.

Before implementation, bring the proposed scope change and threat model through
the project's Full review for network, imports, disclosure, MCP and model work.
Use loopback fixtures and scripted providers in automation. Include duplicate
starts, malicious cross-origin requests, forbidden redirects, an unsupported
site, a robots refusal, a vanished dataset, an interrupted worker and a slow
viewer. Check narrow screens and keyboard-only operation. Keep CLI, replay and
print fixtures in the regression set. For a usability check, ask a new user
to find the changed check, explain a coverage gap, and save an accurate report
without help. Record where they get stuck before adding more controls.

## Integrated stage · 16 December 2026

Full tier. Implement the worker and event projection, authenticated loopback
service, baseline and report paths, then the local browser interface. Test
fixture parity, failure states and trust boundaries before staging for review.
Plan review received 6, reproduced 6 by inspection, dropped 0. The session,
per-origin address grant, cancellation boundary, durable job reservation,
sample and import identity, and separate report allowlist all need explicit
controls. See the implementation log below for verification.

### Implementation log

| Acceptance check | Evidence |
|---|---|
| 5a · Start DKAN and CKAN, inspect and reuse persisted results | `tests.test_workspace.Live.test_dkan_reuse_parity_and_reports` and `test_ckan_item_and_partial_comparison`. Browser smoke test with the installed wheel on both loopback fixtures. |
| 5a · Cancellation, concurrent start, reconnect, interruption and shutdown | `test_cancel_pacing_cursor_and_restart`, `test_no_work_during_drain`, `test_no_work_after_close`. Reloaded Chrome during work, reattached and stopped. Reopened completed checks after a workspace restart. |
| 5a · Target and service isolation | `test_origin_limits_and_import`, `test_inbound_boundary`, `test_public_https_and_redirect`, `test_robots_and_unsupported`. Public DNS and TLS simulated through injected loopback wiring. |
| 5b · Provisional and final comparison | `test_ckan_item_and_partial_comparison`, `test_dkan_reuse_parity_and_reports`, `test_unknown_catalogue_size_and_import`. Keyboard-selected DKAN API link retained focus across new events and completion. The two controlled reruns each had 1 changed and 25 unchanged findings. |
| 5b · Reports, retention and import integrity | `test_redacted_identity_and_evidence`, `test_reject_replaced_baseline`, `test_remove_checks_folder_before_deleting`, `test_import_bounds_and_version_masking`, `test_dkan_reuse_parity_and_reports`. Saved and reopened reports, downloaded both formats and read the HTML with networking disabled. |

The browser checks used Chrome at 1360 × 920, 1280 × 800 and 375 × 820
with reduced motion. The small screen used a separate inspector with Back.
No external target or real model was contacted. An independent human
usability session remains future validation.

### Review and verification

- Stage security received / reproduced / dropped **6 / 6 / 0**. Fixed
  unavailable catalogue counts, deletion with unexpected files, unsafe
  evidence keys, masked identities, replaced recordings and shutdown races.
- Second audit **7 / 7 / 0**. Guarded encoded paths, shutdown during drain,
  unknown identity, unmatched items, version notes, nonfinite limits and
  inconsistent import layers. The comparator now withholds change claims
  on unknown installations and terminal partial runs.
- Acceptance **6 / 6 / 0** including the overlapping item issue. Clarified
  reports for refused items, URL matching, pinned keyboard focus, partial
  comparisons and unverified distribution selection. The original CLI files
  remain private. Only the separate workspace export uses the sharing rules.
- Cold read **1 / 1 / 0**. A failed baseline once blocked the newer
  recording. Replaced the baseline on disk, restarted the installed
  workspace, opened the rerun from History and previewed its report.
- Final adversarial **2 / 2 / 0**. The workspace requires an ASCII
  hostname to avoid browser and Python IDNA disagreement. The comparator
  now supplies all recorded item changes to the workspace. The CLI still
  displays up to 50. Verified with 60 changed items in
  `test_international_name_and_full_item_count`.
- All **1,837 tests** passed. A separate clean wheel installation passed
  all 16 workspace tests. Two initially surviving mutations needed a
  digest-only change and a known platform to isolate the masked-target
  guard. Both were caught after strengthening those tests. The integrated
  run caught **290 of 290** affected mutations.
- The repository-wide sweep caught all 2,910 mutations present at its
  start. The affected run included the two added during the final review.
  Verified both logs together cover all 2,912 current IDs. This is local
  integration evidence. Recheck the exact PR head before a merge.

### Report preview follow-up · 16 December 2026

- Reproduced literal Markdown in **Open report**. The shared preview now
  renders the headings, paragraphs and lists generated by the workspace.
  HTML-like text stays literal. Downloads retain the original files.
- Browser regression check — generate a report, save it, reopen it by
  source run ID and compare the displayed text and heading structure.
  Passed in Chrome with reduced motion at 1360 × 920, 1280 × 720 and
  375 × 720. Also checked comparison reports, Escape, hostile text and
  both download formats. All 23 workspace and packaging tests passed.
  No Python mutations were affected.
- Acceptance review (1 received, 1 reproduced, 0 dropped) found the
  shared dialog had no accessible name. Linked it to its heading and
  verified all three dialog names in Chrome’s accessibility tree.

## Phase 5c · Live agent tests

16 December 2026 · Full tier · Local implementation based on `a145576`.

The worker now accepts two additional job types. Generating a question set
reads the portal and stops for review. A separate test rechecks the set and
asks the selected questions with Direct, Guided or both. The same worker,
stop control, session, saved history and local-origin grants cover all jobs.
Model names come from the operator at startup. The scripted option uses
one real fetch and only the result text carried to its next turn.

| Acceptance | Evidence in `tests.test_workspace_agents.LiveAgents` |
|---|---|
| Both methods and repeated attempts on DKAN and CKAN, CLI agreement, trace loss, comparison, report and retention | `test_dkan_cli_parity`, `test_ckan_cli_parity` |
| Changed answer and stale eligibility, including equal question IDs | `test_stale_and_changed_answer_not_compared` |
| Limits, registered models, explicit consent and replaced files | `test_isolation_limits_and_replaced_set`, `test_interrupted_and_replaced_results`, `test_masked_prompt_requires_visible_fields` |
| Provider requests, usage and no delivery after a token cutoff | `test_local_provider_and_allowance` |
| Stop while a response is outstanding and between retry attempts | `test_stop_in_flight_and_late_delivery`, `test_stop_during_provider_retry` |

### Review and local verification

- Plan review **4 received / 4 reproduced / 0 dropped**. Confirmed the
  shared resolver, model log address, question fingerprints and cancellation
  behavior by inspecting the fetcher, recorder and solver. The implementation
  uses a literal loopback endpoint, filtered log events, prompt fields only
  and cancellation outside the optional trace.
- Security and acceptance review **2 / 2 / 0**. Checked that per-cell
  transitions use only the comparator's matched attempts and that a stop
  preserves delivery on a written request. Closed jobs clear pending trace
  status. The browser header now clears its running indicator on completion.
- Fresh audit **3 / 3 / 0**. A regression test reproduced lost delivery
  during provider retry pacing. A sent model request now confirms the
  pending results even if the worker stops before retry. Masked fields
  block real-model selection at launch. Reports identify each side of
  a scripted versus model comparison and explain mismatches.
- Built a wheel using a locally cached build backend. All 25 workspace tests
  passed against a clean installation. Chrome exercised both portals,
  finding context, model consent, keyboard selection, two attempts, matched
  and cross-site comparisons, partial and saved reports, refresh and stop.
  Checked 375, 1280 and 1360 pixel widths with reduced motion enabled.
- All 1,846 tests passed with the validation extra installed.
- All 187 affected mutations in the initial check were caught. A separate
  pass caught all 13 new mutations including the two added during the
  fresh audit. Their union covers all 189 affected IDs.
- The subsequent authorized local comparison below covers both models.
  Run the repository-wide mutation sweep on the integrated head before merge.

## Grant operations in the workspace

16 December 2026 · Full tier · Based on `df39f9e`.

The operator enabled dedicated operations for a repeat of the local grant
comparison. The control is off by default. Both methods offer fetch, plus
the same seven tools when enabled. Journey and reports distinguish calls,
verified responses and delivery. The CLI and workspace compare matching
attempts and identify a tool change.

### Local comparison

Gemma 4 E2B and GPT-OSS 20B in LM Studio each answered the same two
generated questions on the local DKAN and CKAN grant fixtures. We reused
the four earlier fetch-only runs and their question sets. The new jobs
kept the same model identifiers, adapter guide, one attempt per method,
100 portal requests, 420 seconds, 150,000 tokens and 4,096 tokens per reply.
Private traces were off. Model order was Gemma on DKAN, GPT-OSS on CKAN,
Gemma on CKAN and GPT-OSS on DKAN.

| Portal | Model | Direct correct before → after | Guided correct before → after | Matched completions |
|---|---|---|---|---|
| DKAN | Gemma | 0 → 2 | 1 → 2 | 4 |
| DKAN | GPT-OSS | 0 → 2 | 1 → 2 | 4 |
| CKAN | Gemma | 0 → 2 | 1 → 1 | 3 |
| CKAN | GPT-OSS | 1 → 2 | 1 → 2 | 4 |

On the 15 shared completions, 5 correct became 15. Gemma's earlier guided
CKAN distinct reply hit its output limit and is excluded from both sides
of that comparison. It succeeded on the repeat. Across all scheduled
attempts, the number correct on the award total (202) rose from 5/8 to
8/8. On distinct amounts (200), it rose from 0/8 to 8/8.

All 16 new trials made one call to the appropriate operation. Each returned
a verified result and reached a later model turn. Total recorded tokens
fell from 199,175 to 44,603. Tool calls fell from 21 to 16. Sent portal
requests rose from 63 to 70 including 12 additional source verification
reads. Checked each saved result digest, admission fingerprint, grade,
request, delivery flag and matched count against its workspace recording.

This is one attempt per combination on two installations of the same
synthetic data. PortalScope supplied the menu and field constraints. The
study does not establish independent API discovery, performance on other
tables or accuracy on the other five operations.

### Acceptance and review

| Acceptance | Evidence in `tests.test_workspace_aggregates.GrantOperations` |
|---|---|
| Seven fixed queries on each portal and strict argument checks | `test_native_results_and_scope` |
| Reject bad totals, estimates, unexpected groups and source changes | `test_independent_validation` |
| Request and time bounds, aliases and refusal of subsequent tools and trials | `test_limits_and_refusals`, `test_refusal_closes_later_trials` |
| Registered fixture and model eligibility | `test_operator_scope` |
| Provider payload, restoration, delivery, reporting and matched comparison | `test_comparison_and_delivery` |

- Preflight review **3 / 3 / 0**. Verified the scope and shared refusal
  requirements, the need to cross-check native totals and the separation
  of verified results from delivery in the existing execution path.
- Security review **1 / 1 / 0**. A loopback refusal caused two provider
  requests. The fix closes the next trial before it can ask the model.
  Reproduced one request after the fix. Also capped native task responses.
  Independent fresh audit **0 / 0 / 0**.
- Acceptance review **1 / 1 / 0**. Reproduced a delivered error displayed as
  a success in the side-by-side route table. A render check now shows
  “Error delivered” and keeps the operation name for stopped calls.
- Chrome exercised the four jobs, saved reports, mixed selections, keyboard
  toggling and comparison layouts at 375, 1280 and 1360 pixels with reduced
  motion. The full suite passed 1,852 tests. An isolated wheel passed all
  31 workspace tests.
- All 206 affected mutations were caught, including six new regression
  checks. The full repository mutation sweep remains a pre-merge gate.

## Phase 5c.1 · Portal-verified questions

16 December 2026 · Full tier · Based on `a9a9345`.

**Delivered.** In **Review questions → Add question**, select a dataset
and table in the source set. Load eligible fields, choose one of seven
whole-table calculations and edit the question. Check the answer through
the portal and inspect the prompt before adding trial guidance. Reveal
the reference separately. Saving creates a self-contained revision and
selects the new question. The original set remains available.

**Acceptance evidence** in [the builder tests](../tests/test_workspace_builder.py)

| Requirement | Passing test in `Builder` |
|---|---|
| Find measures beyond the generated sample, keep prior sets intact and reopen a revision on both platforms | `test_revision_and_restore` |
| Support counts, distinct values, sum, average, minimum, maximum and grouped counts with the right instructions | `test_calculations` |
| Keep references out of the model payload, public snapshots, saved questions, traces and reports | `test_private` |
| Reject unverified keys, expired drafts, invalid fields, changed files and lost table membership | `test_limits`, `test_changed_source`, `test_missing_table` |
| Reject concurrent launches, stop checks and exclude stale or ungradable answers | `test_stop`, `test_stale` |

The operator must match the wording to the selected calculation. A phrase
such as “in June” does not filter a table. The editor makes the scope
explicit. See [limits and grading](../docs/reference.md#portal-verified-questions).

### Review and local verification

- Preflight threat review 4 received / 4 reproduced / 0 dropped. Keep the
  reference outside published settings and views, separate operator text
  from portal fields, bind question identity to wording and verified inputs,
  and keep portal checks on the single worker without a provider.
- Security 1 / 1 / 0 and acceptance 4 / 4 / 0. Both found the row total
  exposed the reference for a row-count question. Removed it from field
  discovery and verification. Reset stale bindings and wording, retain a
  mobile stop control across navigation and clarify that guidance is added
  after the preview. Fresh audit 1 / 1 / 0. Clear revealed text when the
  draft expires. Verified the ten-minute timeout using browser virtual time.
- In Chrome with reduced motion, checked keyboard activation, 1280 × 720
  and 375 × 812 layouts, invalidation on edit and table change, stopping
  from Runs and returning to the previous set. Verified grouped counts
  and privately revealed 202 rows on both registered grant tables.
- On local DKAN and CKAN, added a sum of `outlays_usd` for FY 2023 program
  spending. Both portals verified 188,593,000 USD. Each original 32-question
  set remained available alongside its 33-question revision. Both questions
  passed fresh admission. Direct and Guided scripted probes on both portals
  read 10 of 48 rows and returned no answer. No real model was called.
- The full suite passed 1,870 tests and the installed wheel passed 49
  workspace tests. The changed mutation pass caught 119 of 119. The follow-up
  caught 33 of 33 with overlap, covering all 126 affected IDs. The full
  repository mutation sweep remains a gate before integration and merge.

## Phase 5c.2 · Bulk question imports

16 December 2026 · Full tier · Based on `13f1c69`.

**Delivered.** Open **Review questions → Import questions**. Preview
the built-in example, download a template for the selected set or choose
a versioned JSON file. Inspect up to 15 questions locally, map tables,
edit the operation, field or wording and choose which rows to verify.
**Check answers** runs one portal job. Each selected row receives a
verified prompt or an error. Reveal individual references separately.
Save a verified subset together as a new question set. The original and
its tests remain available. The revision opens with its additions selected.

See [the format and limits](../docs/reference.md#bulk-question-imports)
and [the three-question example](../docs/program-outlays.json).
User-supplied keys remain in 5c.3. Consider CSV after the JSON workflow
is stable.

### Acceptance and review

[Bulk import tests](../tests/test_workspace_imports.py) use local portal
fixtures and a loopback provider double.

| Requirement | Passing test in `Bulk` |
|---|---|
| Hostile input, duplicate keys, malformed files, size limits and authentication | `test_local_only`, `test_transport` |
| Resolve ambiguous titles with explicit saved bindings and revalidate edits | `test_mapping`, `test_revalidate` |
| Share one budget across tables and reuse a complete read for multiple questions | `test_budget_across_tables`, `test_shared_check` |
| Isolate references, retain grant tool eligibility, require consent and exclude stale answers | `test_grant_eligibility`, `test_subset_and_admission` |
| Cancel safely, reject source changes and restore or delete independent revisions | `test_cancel_and_digest`, `test_shared_check` |
| Select only the new additions when extending an imported revision | `test_bulk_then_single` |

- Preflight threat review 4 received / 4 reproduced / 0 dropped. Preserve
  duplicate keys until validation, isolate preview from portal connections,
  validate edited text and anchor selection, and save only verified items
  from the current draft. The larger request allowance requires an
  authenticated import route.
- Security review 2 / 2 / 0. Fixed selection inheritance after adding a
  single question to a batch. Extended detection of credential labels,
  command expressions and URI references. Acceptance 3 / 3 / 0 included
  the same selection issue. Preserved deselections and errors on return
  to editing and made it possible to correct a rejected row-count field.
  Fresh audit 1 / 1 / 0. Block domain and IP paths without a scheme.
  Always inspect the wording before a model trial. Text validation cannot
  establish what a question means or whether the author is trustworthy.
- Chrome with reduced motion, keyboard, 1280 × 720 and 375 × 812 checks
  covered duplicate JSON keys, unsafe rows, manual table mapping,
  correction, private reveal, expiry, subset selection and reopening
  after restart. Cancelled a 15-row job and checked Stop from Runs.
  Reproduced a late Stop returning a missing-run error after completion.
  Made that action idempotent and repeated both browser checks.
- Local DKAN and CKAN each verified the FY 2023 program outlays sum
  (188,593,000 USD), maximum (7,986,000 USD) and average (3,929,020.83
  USD). Six DKAN and seven CKAN requests covered the final batch on each
  portal. Both revisions grew from 32 to 35 questions. All six additions
  passed fresh admission. Direct and Guided scripted trials saw 10 of 48
  rows and returned no answer in all 12 attempts. No real models ran.
- The full suite passed 1,880 tests. The installed wheel passed 59 workspace
  tests. The changed mutation check caught all 31 initially affected IDs.
  A second pass caught 42 of 42 with overlap, covering all 51 affected IDs
  on the final diff. The repository-wide mutation run remains a gate before
  integration and merge.

## Phase 5c.3 · User-supplied answers

16 December 2026 · Full tier · Based on `665d857`.

**Delivered.** Portal verification stays the default. Use **Add question →
Supply an answer or review manually** for one question or **Import questions
→ Import private answers or manual questions** for a batch. Each supplied
key has an author, source and review date. Support exact numbers, normalized
text and grouped counts with ordered or JSON replies. Preview public
prompt fields and provenance locally before saving a new revision.

Manual questions run without trusted keys. Open the completed attempt in
Journey to read the private redacted reply and record a decision. These
decisions appear in review counts and never enter accuracy or matched
verdicts. Results, comparison and workspace reports distinguish grading
sources. See [private grading and manual review](../docs/reference.md#private-grading-and-manual-review)
for the import format, retention and scoring details.

### Acceptance and review

[Grading tests](../tests/test_workspace_grading.py) use loopback fixtures
and an injected model service double.

| Requirement | Passing test in `Grading` |
|---|---|
| Separate private storage, permissions, disclosure and deletion | `test_isolation`, `test_failed_save` |
| Score numeric, text and grouped references and persist review decisions | `test_grades` |
| Keep manual replies and declines outside totals and matched pairs | `test_manual_decline`, `test_grades` |
| Reject paired verdicts across changed keys, wording, rules and formats | `test_matching` |
| Retain independent revisions, reject altered keys and verify provenance after restart | `test_revision_and_tamper`, `test_provenance_restore` |
| Validate single and mixed private entries without network activity | `test_invalid_and_partial`, `test_isolation` |

- Preflight threat review 4 received / 4 reproduced / 0 dropped. Separate
  storage, prompt identity and grading identity. Manual declines need an
  explicit ungraded outcome. Keep the table binding required by Journey.
- Security review 2 / 2 / 0. Reject reference values repeated in authored
  fields and labels. Check provenance on restore against the run's own
  saved question digest, even after the owning set is deleted.
- Acceptance review 3 / 3 / 0 included the same field disclosure. Keep
  invalid batch errors visible and explain that the scripted probe
  always declines operator-authored questions without a known operation.
  Fresh audit 2 / 2 / 0. Check answers against the displayed dataset and
  resource IDs and clear a saved draft when deleting the owning revision.
- Chrome with reduced motion, keyboard activation, 1280 × 720 and 375 × 812
  layouts covered single entry, mixed imports, invalid files, private
  reveal while editing, consent and disabled traces. Reopened a DKAN
  numeric question and a CKAN grouped JSON and manual batch after restart.
  Checked private review decisions, pending reset and report counts.
- On CKAN the scripted probe declined both questions under Direct and
  Guided. Only the grouped question contributed to each accuracy denominator.
  No real model was run. Correct answers and near misses were checked
  with the loopback model double.
- The full suite passed 1,888 tests. The installed wheel passed 67
  workspace tests. The initial affected
  mutation pass caught 114 of 115. Added a test for a manual decision
  submitted against an automatically graded trial. The subsequent
  69-of-69 pass covers that survivor and all further changes for 119
  distinct affected IDs overall. The full repository mutation sweep
  remains an integration gate before merge.

### Mixed grading with local models · 16 December 2026

Tested the committed workspace at `ff5ef4f`. Both local portals matched
the FY 2025 grant fixture digest across three pages. We reused one saved
question set per site and imported a new revision through the private
batch form. Two portal questions asked for the row count and counts by
award type. The batch repeated both with supplied keys, added a text
lookup by award ID and asked for an explanation of why distinct award
amounts can undercount grants.

Each model ran each question once with Direct and once with Guided
(adapter instructions). Jobs ran sequentially in the order DKAN Gemma,
CKAN GPT-OSS, CKAN Gemma, DKAN GPT-OSS. The job caps were 160 portal
requests, 900 seconds and 600,000 tokens. Each trial allowed eight tool
calls. Mixed selections use ordinary fetch and disable raw traces.

| Portal | Local model | Direct correct/completed | Guided correct/completed | Cut short |
|---|---|---|---|---|
| DKAN | Gemma 4 E2B | 0/5 | 2/3 | 2 |
| CKAN | Gemma 4 E2B | 0/5 | 3/4 | 1 |
| DKAN | GPT-OSS 20B | 0/5 | 3/5 | 0 |
| CKAN | GPT-OSS 20B | 1/5 | 4/4 | 1 |

Completed automatic trials include no-answer outcomes. The last column
counts automatic trials that hit the tool-call limit. Manual replies
stay outside both the completed totals and Direct vs Guided pairs.

On the 16 pairs completed both ways, Direct got 1 right and Guided got
12 right. Of 40 scheduled automatic trials, 13 were correct, 2 were wrong,
21 returned no answer and 4 stopped early. All four interruptions involved
grouped counts. The four jobs used 112 sent portal requests, 695,377
recorded tokens and 392 seconds in total.

| Task | Portal key · correct/scheduled | Supplied key · correct/scheduled |
|---|---|---|
| Row count | 4/8 | 4/8 |
| Counts by award type | 0/8 | 1/8 |
| Award type for one ID | No matching question | 4/8 |

All eight row-count pairs agreed. Guided got both versions right on
both sites with both models. Direct returned no answer on all eight
row-count trials. For grouped counts, outcome labels agreed in five
of eight pairs. Only three of the 16 grouped trials yielded assessable
facts and formatting. All three passed format and only one passed facts.

**What Journey showed.** On CKAN, GPT-OSS received two of the four
filtered totals before reaching the call limit on the guided portal
question. With the same wording and a supplied key it fetched all four
totals with four filtered requests and answered correctly. Gemma's two
portal-graded CKAN grouping attempts passed format and failed facts.
Direct received an error. Guided received the first 100 rows and a
reported total of 202. The records show what was delivered, without
revealing how the models used it.

**Interpretation.** Reconstructed solver instructions, question text and
ordered data fields matched within each repeated task. Each was a separate
model attempt. Changes in outcomes cannot be attributed to the grading
source. In a separate offline check both row-count rules accepted `202`
and rejected `200`. The portal integer rule rejected `202.0` while the
supplied exact-number rule accepted it. Both grouped rules accepted the
correct sequence and rejected a transposition.

**Manual review.** All eight replies remain pending for a human reviewer.
Three attempts received portal data in a later turn, all with guidance.
GPT-OSS on DKAN treated a row total as proof of distinct award IDs. The
call delivered ten records and the total, insufficient to verify uniqueness.
The review should distinguish a sound explanation from a verified count.

Manual questions still receive the short-answer instructions from
[`shown.system`](../src/opendata_agent_check/tasks/shown.py) through
[`solve`](../src/opendata_agent_check/tasks/solver.py). A follow-up
should test instructions that ask for an explanation and separate what
the agent verified from what it inferred. Keep private replies out of
reports and manual decisions outside accuracy.

**Verification.** Restored both question sets and all four results from
disk. Checked digests, private key versions, admission, prompt identity,
trial order, access methods, grades, matched counts and private file
permissions. Reopened four saved reports and checked the grading labels
and pending counts without exposing keys or private replies. Opened
Journey's review controls on each run. The eight focused grading tests
and the full suite of 1,888 tests passed. The changed mutation check
found no affected code in this documentation update.

## Mixed question runs

17 December 2026 · Follow-up to [the first mixed grading study](#mixed-grading-with-local-models--16-december-2026).

Manual questions now ask for a brief explanation of the evidence and its
limits. Journey distinguishes successful response delivery from a missing
request, an unsuccessful request, data that never reached another turn,
or an incomplete record. This works for earlier runs using their saved
metadata. A reviewer still decides whether the evidence supports a claim.

In a mixed selection the server offers all seven dedicated operations to
eligible, portal-verified grant questions only. Other questions keep
ordinary fetch. Setup, Journey and reports identify the menu per question.
Compare warns when tools or manual instructions change. This keeps
operator keys and manual decisions separate from tool eligibility.

### Local before and after

We reran the two saved question revisions in the same job order, with the
same model IDs, Direct and Guided methods, budgets and one attempt per
question and method. Both portals still matched the 202-award fixture.
We enabled dedicated tools for the first two questions only. The three
supplied-key questions kept their previous prompts and tools. The sixth
question used the new manual instructions. Raw traces stayed off.

| Local fixture and model | Direct | Guided | Correct on shared completions |
|---|---|---|---|
| DKAN · Gemma 4 E2B | 0/5 → 1/5 | 2/5 → 2/5 | 2/8 → 3/8 |
| CKAN · Gemma 4 E2B | 0/5 → 2/5 | 3/5 → 3/5 | 3/7 → 5/7 |
| DKAN · GPT-OSS 20B | 0/5 → 2/5 | 3/5 → 4/5 | 3/10 → 6/10 |
| CKAN · GPT-OSS 20B | 1/5 → 3/5 | 4/5 → 4/5 | 4/8 → 6/8 |

Direct and Guided columns count correct answers out of scheduled automatic
trials. The last column keeps only attempts completed in both rounds,
including no-answer outcomes. The first round recorded 13 correct, 2
wrong, 21 unanswered and 4 cut short. The repeat recorded 21 correct,
3 wrong, 13 unanswered and 3 cut short. Two hit the tool-call limit and
one hit the output-token limit. Each round also recorded eight manual
replies outside accuracy and matched results.

| Question | Grading source | Before | After |
|---|---|---|---|
| Row count | Portal | 4/8 | 8/8 |
| Counts by award type | Portal | 0/8 | 5/8 |
| Row count | Supplied | 4/8 | 5/8 |
| Counts by award type | Supplied | 1/8 | 0/8 |
| Award type for one ID | Supplied | 4/8 | 3/8 |

Of 33 shared completions, correct answers rose from 12 to 20. The questions
that gained tools went from 4/13 to 12/13. The unchanged questions scored
8/20 both times, with one gain and one loss. Recorded tokens fell from
695,377 to 486,405 and total job time from 392 to 358 seconds. Portal
requests increased from 112 to 120, including 12 source verification reads
in the second round. Single attempts vary. These are observations about
the tested client configurations, with no measured change to either site.

**What reached the model.** Verified aggregates reached a later turn in
15/16 eligible attempts. All eight row counts passed. Seven grouped
attempts contained the right counts, including two Gemma attempts on
DKAN that failed the required format. Gemma's guided CKAN attempt hit
the call limit after eight refusals. Private arguments were not recorded.

**Manual evidence.** Successful portal responses reached the agent before
3/8 replies in the original study and 5/8 in the repeat. On CKAN,
GPT-OSS correctly explained why distinct amounts can undercount awards
but cited examples that the fixture shows are unique. Both guided Gemma
replies were shortened in private storage. All eight decisions remain
pending. No claim about improved explanation quality follows from delivery
alone.

### Verification

- `GrantOperations.test_mixed_tools_and_explanation` checks the actual
  provider payloads on loopback, out-of-menu calls, retention and reports.
- `GrantOperations.test_stale_grant_does_not_block_fetch_only` covers a
  mixed run whose only eligible question becomes stale.
- `Grading.test_review_delivery` checks delivery, missing evidence,
  redirected and failed responses, non-delivery and privacy.
- The full suite passed 1,890 tests. After adding the stale-question
  regression, all 70 workspace tests passed. Reopened both revisions,
  reconciled fingerprints and digests for all eight runs, and checked
  the four paired reports after restart. Chrome checks covered per-question
  labels, rerun consent, disabled traces and comparison evidence at desktop
  and mobile widths.

## Phase 5d · Evidence review

17 December 2026 · [Operator guide](../docs/reference.md#claim-level-evidence)

Keep three questions separate. What reached the model? Which individual
claims agree with the source? Does the reviewer accept the explanation?
Only the reviewer answers the last question. Reuse the existing private
review boundary and keep the raw answer and claim checks out of reports.

The first supported source is the versioned FY 2025 grant fixture on
registered local DKAN and CKAN sites. A grant-enabled run verifies the
sorted award IDs, amounts and types before offering tools. For manual
review, match the saved result and question digests, resource, trial,
admitted grant operation, three source reads and pinned amount projection.
Withhold verdicts when any link is missing. Ordinary fetch coverage alone
cannot establish a source match.

### Acceptance cases

* **GPT-OSS on CKAN.** Replay the saved mixed run. The Direct answer
  correctly cites the 202-row table but offers $323,500, $715,250 and
  $623,250 as examples of repeats. Guided suggests $504,750 and $622,250.
  Each occurs once. The two actual pairs are $439,250 on awards 0108 and
  0173, and $590,750 on 0119 and 0153. This accounts for 200 distinct
  amounts across 202 awards. Keep both human decisions pending.
* **Gemma on CKAN.** Check the digests of eight ordered ten-row pages
  from the saved maximum study. The highest delivered amount was $977,000
  at row 14. The full table reaches $991,500 at row 88. Reordering or
  removing source evidence must hide the row-level reconstruction.
  Show evidence and format recovery from separate studies with their
  own denominators.
* **Repeatability.** Journey shows first choice, verified delivery and
  recovery after failed calls. Save a named reference to the original
  configuration without carrying over consent. Compare with a repeat of
  the baseline on shared completed automatic attempts. Keep client tool
  changes separate from claims about portal improvements.
* **Privacy and integrity.** Test missing or altered evidence, unrelated
  attempts, private reply disclosure, grade isolation, reloading settings
  and reports. Check the Evidence and Journey paths at desktop and phone
  widths. No new model generation is needed to replay these cases.

## Grant evidence requirements

17 December 2026 · [Operator guide](../docs/reference.md#claim-level-evidence)

Compare optional and required evidence on the same manual grant question.
Can an agent show why counting distinct amounts undercounts awards? Ask
for the field to count and the evidence for the recommendation. Keep the
existing five automatic questions in each run. Only the manual question
changes policy. The earlier fetch-only study is a historical reference.

Each arm had the same four tools. A new duplicate lookup reads and verifies
all three pages and groups records locally. It can return exact counts,
repeated amounts and matching IDs. A required trial also gets explicit
citation instructions and at most one fixed reminder within its limits.
No answer key or prior private response goes into that reminder.

### Paired experiment

Run Gemma 4 E2B and GPT-OSS 20B on both registered portals, Direct and
Guided, once per policy. Reverse the policy order for half the pairings.
The two sites expose the same synthetic 202 awards and 200 distinct amounts.
Confirm saved question fingerprints, tool eligibility, verified source
reads, delivery, private reply isolation and automatic grades on reopening.

| Measure across eight explanations | Optional | Required |
|---|---:|---:|
| Verified duplicate lookup delivered | 0 | 8 |
| Both counts correctly cited from delivered evidence | 5 | 8 |
| Repeated amount with both matching award IDs | 0 | 7 |
| Correct counting field recommended | 4 | 4 |
| Complete on recheck | 0 | 3 |
| Passed the live evidence check | 0 | 1 |
| Reminders sent | 0 | 7 |
| Recorded explanation tokens | 23,334 | 40,010 |

A correct pair and the correct recommendation are separate findings.
Gemma gave a correct pair in all four required explanations. Only Guided
CKAN also recommended counting award IDs. GPT-OSS gave a correct pair in
three required explanations. Both Direct replies passed on recheck.
Guided DKAN cited a real pair but recommended counting the amount field.
Guided CKAN gave the counts and repeated amounts without matching IDs.
Counting rows works on this fixture, but the question asks for a field.

The original live matcher missed some parenthesized totals, multiple
pairs and recommendations phrased as counting the award IDs. We inspected
all saved replies against the recorded calls, improved the patterns, then
rescored both arms offline. The two extra passes are retrospective. A new
prospective repeat would be needed to measure reminders under the revised
checker. These small samples cannot separate the effects of instructions
and reminders or demonstrate a portal improvement.

| Automatic scores (optional → required) | Scheduled | Completed in both |
|---|---:|---:|
| DKAN · Gemma | 5/10 → 5/10 | 5/9 → 5/9 |
| CKAN · Gemma | 3/10 → 5/10 | 3/10 → 5/10 |
| DKAN · GPT-OSS | 6/10 → 6/10 | 6/10 → 6/10 |
| CKAN · GPT-OSS | 6/10 → 7/10 | 6/9 → 7/9 |
| Total | 20/40 → 23/40 | 20/38 → 23/38 |

The automatic prompts and tools were unchanged. No-answer outcomes count
as completed. The change in automatic scores illustrates run-to-run
variation. All 16 manual decisions remain pending. The new paired reports
omit private replies. Workspace tests cover both portal adapters, altered
source pages, delivery, tool attribution, mixed eligibility, privacy and
the bounded retry. Browser checks cover consent reset, review, hiding
evidence and reopening comparisons at desktop and phone widths.

## Conclusion verification

Choose **Required + reconcile conclusion** to ask the agent to apply its
recommended field to the cited awards and compare the result with the
verified total. The checker projects the count on the matched FY 2025
fixture. It separates a wrong field, an unclear method, a valid row count
without an identifier and a correct identifier without an explanation.
The evidence still has to reach the model and support the citations.
Journey and Evidence show the first and final checks privately, alongside
the current recheck. A reviewer retains the decision.

### Paired repeat on 17 December 2026

Reran both policies with Gemma 4 E2B and GPT-OSS 20B on local DKAN and
CKAN. Each portal served the same synthetic records. Reused each portal's
six saved questions and grading identities. Both runs offered the same
tools, Direct and Guided, one attempt each and at most one fixed reminder
for the explanation. Reversed policy order for two of the four pairings.
Measured both policies against the same conclusion criterion at run time.

| Across eight manual attempts per policy | Required | Required + reconcile |
|---|---:|---:|
| Verified duplicate result delivered | 8 | 8 |
| Live evidence complete without considering field choice | 6 | 7 |
| Recommended award ID | 4 | 6 |
| Fully supported on first reply | 3 | 3 |
| Reminders sent | 5 | 5 |
| Fully supported on final reply | 4 | 5 |
| Fully supported on subsequent offline recheck | 3 | 5 |
| Recorded explanation tokens | 36,790 | 62,879 |
| Portal reads during explanations | 32 | 36 |

| Required → reconciliation | First reply | Final reply | Automatic |
|---|---:|---:|---:|
| Gemma · DKAN | 0/2 → 0/2 | 0/2 → 1/2 | 5/10 → 4/10 |
| Gemma · CKAN | 0/2 → 0/2 | 0/2 → 0/2 | 4/10 → 5/10 |
| GPT-OSS · DKAN | 2/2 → 1/2 | 2/2 → 2/2 | 5/10 → 6/10 |
| GPT-OSS · CKAN | 1/2 → 2/2 | 2/2 → 2/2 | 8/10 → 6/10 |

**One additional live pass.** Gemma on DKAN Direct gave a correct field,
reason and citation after a reminder. On CKAN Direct it recommended
`award_id` but omitted the matching IDs. In both Guided reconciliation
answers it cited the right pairs yet recommended `amount_usd`. Under the
question's distinct-count rule, each pair collapses to one award. The
result is 200 instead of 202. A privacy filter masked Gemma's Guided CKAN
control reply. It counts as unverifiable in the scheduled denominator.
Omitting that entire matched pair gives 4/7 and 5/7.

**Why replay differs.** Review of the 15 readable final replies exposed a
tool attribution the live matcher missed. GPT-OSS on DKAN Direct credited
`row_count` in the control. The verified duplicate lookup supplied 202,
but the agent never called `row_count`. The revised matcher flags that
claim. It also recognizes a row-count suggestion on DKAN and a parenthesized
distinct count on CKAN without treating the latter as a recommendation.
Neither Gemma correction changes a pass. Replay cannot tell us what
GPT-OSS would have done with a reminder. The live verdicts stay intact.

Automatic questions kept the same tools and instructions. They scored
22/40 → 21/40 as scheduled and 21/35 → 21/35 on attempts completed in
both arms. All 16 manual decisions remain pending. Four paired workspace
reports exclude replies and verdict histories. With one trial per cell
and 71% more recorded explanation tokens, keep this option experimental.
Repeat the manual question with more samples before changing the default.

### Verification

Reopened the saved runs, checked question identities, verified tool reads,
delivery and private history permissions, and regenerated paired reports.
Browser checks covered consent reset, keyboard reveal, hiding, the 200/202
projection, a masked reply, historical runs and phone width. The independent
security review raised three findings, all reproduced and fixed. Deletion
now recognizes the private file, field matching rejects lookalikes and
explicitly reversed conclusions fail. A fresh audit raised two more,
both reproduced and fixed, covering contradictory follow-up sentences
and SQL observations misread as advice. No findings were dropped. The
prose matcher remains bounded to this question and can misread unusual
phrasing.

The final suite passed all 1,908 tests. The installed wheel included
the policy, schema and review UI. Two obsolete mutation targets for
aggregate refusal and origin checks were repaired. The 56 affected
mutations with named tests were detected on recheck, including four
new conclusion checks. The full-suite mutation passed in the initial run.

## Structured recommendations

PortalScope can now test a proposed grant count separately from the prose.
The model names an operation and field and predicts the result. The
workspace executes only non-null or distinct counts on the award ID or
amount column of the verified FY 2025 snapshot. It never runs model SQL.
Check the [operator reference](../docs/reference.md#structured-recommendations)
for supported layouts and feedback rules.

### Initial three-policy comparison

On 17 December 2026 we repeated the same mixed-grading set on local DKAN
and CKAN with Gemma 4 E2B and GPT-OSS 20B. Each of the 12 jobs ran six
questions in Direct and Guided, one attempt each. Both portals held the
same 202 synthetic grants, including two pairs with matching amounts.
The saved grading identities, model settings, tools and limits were
unchanged. The test varied policy order by model and portal.

**Prose** used the previous reconciliation prompt and its conditional
reminder. **Hold** and **Share** had identical first prompts. Both
requested a review even when the first reply passed, subject to the
existing limits. A valid proposal after a verified duplicate lookup
qualified for feedback. Hold named the operation and field. Share also
returned the executed count. No earlier draft or prediction was sent back.

| Measure | Prose | Hold | Share |
|---|---:|---:|---:|
| Award ID recommended, reading final prose individually | 4/8 | 6/8 | 8/8 |
| First prose and evidence passed the live check | 3/8 | 4/8 | 1/8 |
| Final prose and evidence passed the live check | 4/8 | 0/8 | 1/8 |
| Valid initial calculation | — | 4/8 | 3/8 |
| Initial plan counted IDs and correctly predicted 202 | — | 4/8 | 2/8 |
| Result delivered for review | — | 0/8 | 1/8 |
| Valid final calculation | — | 2/8 | 2/8 |
| Final plan counted IDs and correctly predicted 202 | — | 2/8 | 2/8 |
| Final plan and explanation both passed | — | 0/8 | 0/8 |
| Recorded explanation tokens | 43,154 | 44,234 | 41,342 |
| Portal reads during explanations | 32 | 27 | 22 |
| Automatic questions as scheduled | 24/40 | 23/40 | 21/40 |
| Automatic questions completed in all three | 22/35 | 23/35 | 20/35 |

The first row is a separate reading of the redacted final answers. Count
an unambiguous recommendation to use the ID, even when the calculation,
prediction or citations fail. Gemma moved from 0/4 to 2/4 to 4/4 on that
measure. GPT-OSS named the right key in all 12 answers. The prose checker
missed one field recommendation in Share. Explanations can still omit the
required pair or contradict the recorded calls. Tool limits, output limits
and provider errors affected automatic trials. No manual grades changed.

Only GPT-OSS on CKAN Guided saw a computed count. Its first plan was
already correct. The benefit of feedback cannot be inferred from the
difference in field choice. The three initially complete Hold submissions
all lost a requirement on revision. No first-draft prose was retained.

### Format recovery and manual-only repeat

The initial parser required one line of JSON. Accepting fenced and multiline
JSON offline gave 5/8 correct proposals in each group. Adding exactly three
labeled fields recovered all 16 final plans, of which 7/8 Hold and 6/8
Share were correct. The original verdicts remain unchanged. Both recovered
formats and the original format use the same allowlist and calculation.

We repeated just the manual question in 16 fresh trials with the updated
parser. We reversed Hold and Share order within each model and portal.
The same evidence rule still governed feedback. Both groups submitted
eight valid initial proposals.

| Fresh repeat | Hold | Share |
|---|---:|---:|
| Initial plan correct | 6/8 | 7/8 |
| Computed count delivered for review | 0/8 | 5/8 |
| Final plan executed | 7/8 | 8/8 |
| Final plan correct | 5/8 | 7/8 |
| Plan and explanation both passed | 1/8 | 1/8 |

| Correct final plans | Hold | Share | Results delivered in Share |
|---|---:|---:|---:|
| Gemma · DKAN | 0/2 | 2/2 | 1/2 |
| Gemma · CKAN | 1/2 | 1/2 | 0/2 |
| GPT-OSS · DKAN | 2/2 | 2/2 | 2/2 |
| GPT-OSS · CKAN | 2/2 | 2/2 | 2/2 |

**Execution exposed errors. The effect of feedback is unresolved.** All
five proposals that received feedback were already correct. Gemma on
CKAN Direct said it queried the table and predicted 50. No tool calls
were recorded. Counting the proposed ID field returned 202. The workspace
withheld the result because the duplicate lookup was missing. In a
different reply, GPT-OSS on CKAN Guided gave a legitimate count using
`distinct(amount_usd)` that the prose checker missed. Review the wording
before drawing conclusions from the automatic explanation verdicts.

Keep calculation checks available in Evidence. In a follow-up, preserve a
complete first answer and test revisions of identical incorrect proposals
with the same verified evidence in both arms. The two real-model runs used
fresh samples, a single attempt per cell and one synthetic dataset. They
cannot establish differences between portal platforms.

### Checks and review

Reopened all 20 jobs, compared question identities and delivery records
and independently recalculated every accepted operation from the pinned
rows. The first 12 jobs reproduced their live scores after the parser
update. Eight paired workspace reports exclude the private replies.
Browser checks covered keyboard review, hiding, consent, versioned
reopening, recovery labels and phone width. The installed wheel smoke
test and 1,914-test suite passed. The changed mutation run passed 38/38.
After the parser extension, the named affected checks passed 53/53.

The plan review identified four integration risks for schema versions,
input bounds, delivery and count semantics. Tests cover each one and an
invisible-character case. Security review raised three findings, all
reproduced and fixed, covering incomplete replies, inconsistent history
and altered lines. The separate audit raised three, all reproduced and
fixed, covering stale history, conflicting advice and masking or delivery
labels. Follow-up review raised two more, both reproduced and fixed, for
conflicting labeled blocks and inconsistent version metadata. No findings
were dropped.

## Targeted correction

**17 December 2026.** A complete first reply now ends a structured trial.
The two ordinary policies still permit a single review of an incomplete reply.
Only a validated plan with verified duplicate evidence can receive its
computed count during that review. Older prompt versions retain their
original replay behavior.

### Controlled test on DKAN and CKAN

The previous study sent execution feedback only on proposals that were
already correct. This study supplied identical flawed drafts to both arms.
Both received the same verified totals and both repeated amounts with
their award IDs. Only one arm also saw the draft's executed count.
No answer key, prior private reply or model tool was available.
Each run verified the three pages of the same synthetic FY 2025 grant
table on the selected local portal. The portal remained read-only.

We tested Gemma 4 E2B and GPT-OSS 20B via LM Studio. Each combination of
model, portal, Direct or Guided instructions, draft and feedback policy
ran three times. The two policies ran in opposite orders across model
and portal combinations. The 96 attempts produced 96 manual replies
from 96 written model requests. One DKAN detection timeout occurred
before any model request. The replacement job completed.

**Execution feedback did not improve correction overall.** Success
required an accepted calculation on `award_id` predicting and returning
202. We kept unreadable proposals in the denominator. These are fresh
responses to supplied drafts, not revisions of an earlier model message.

| Correct proposals | Withheld | Shared |
|---|---:|---:|
| Gemma · DKAN | 10/12 | 6/12 |
| Gemma · CKAN | 11/12 | 11/12 |
| GPT-OSS · DKAN | 11/12 | 11/12 |
| GPT-OSS · CKAN | 12/12 | 12/12 |
| **Total** | **44/48** | **40/48** |

| Same attempts grouped by draft | Correct withheld | Correct shared | Full pass withheld | Full pass shared |
|---|---:|---:|---:|---:|
| Distinct amounts, predicted 202, returned 200 | 22/24 | 23/24 | 4/24 | 10/24 |
| Distinct award IDs, predicted 50, returned 202 | 22/24 | 17/24 | 12/24 | 6/24 |
| **Total** | **44/48** | **40/48** | **16/48** | **16/48** |

Of 48 matched settings, 38 succeeded in both arms, two only with feedback,
six only without it and two in neither. The explanation checks moved in
opposite directions across draft types. The full pass requires an accurate
proposal, both counts, a correct pair and a consistent explanation. These
are automated signals. All human grades remain pending.

### Why format matters

| Measure | Withheld | Shared |
|---|---:|---:|
| Requested single-line JSON | 40/48 | 34/48 |
| Other accepted format | 5/48 | 7/48 |
| Executable proposal | 45/48 | 41/48 |
| Correct among executable proposals | 44/45 | 40/41 |
| Both counts recognized | 29/48 | 20/48 |
| Matching award pair recognized | 40/48 | 45/48 |

Eight of Gemma's ten unparsed replies ended with exactly
`operation: count_distinct, field: award_id, predicted: 202`.
The accepted labeled format requires three lines. Five of the six DKAN
wrong-prediction attempts with feedback used this one-line form.
In a separate offline sensitivity check, allowing this exact layout adds
two correct proposals without feedback and six with feedback, yielding
**46/48 in both arms**. The original run grades stay unchanged. The other
two replies used a disallowed field or were masked by the privacy filter.

GPT-OSS made two executable errors on DKAN Guided. Without feedback it
counted non-null amounts, accidentally giving 202 while missing the
requested key. With feedback on the wrong prediction, it recommended
award IDs in prose but submitted a distinct amount count that returned
200. Checking the executable plan exposes that disagreement.

Both possible results were present in the verified summary. This tests
the value of labeling the result of a particular draft. The study uses
one table, three attempts per setting and a rule-based interpretation of
prose. It cannot establish differences between platforms. The checker
can misread “distinct amount count” as a row count. Updated recognition
of this wording, rejected drafts and tool attributions changed no full
pass in a separate replay. Keep automatic execution checks and qualified
first-answer preservation. Leave feedback optional. Test format recovery
and cases where the answer is less obvious before making it a default.

### First-answer preservation and validation

In eight additional structured attempts with lookup tools available, seven
made a tool call. No first answer met every requirement. All eight were
reviewed, six ended with correct calculations and none passed the full
check. A second DKAN launch failed during detection before sending a
model request and was retried. Separately, replaying the new stopping
rule against 32 historical first-answer verdicts would have kept all
four qualifying first replies, including all three that previously lost
evidence on revision. This was an offline replay of the decisions. No
private draft prose was recovered or rewritten.

- `test_passing_first_answer_is_final` and
  `test_calculation_feedback_is_bounded_and_private` cover preservation,
  partial evidence, review eligibility, persistence and replay.
- `test_fixed_corrections`, `test_fixed_terminal_call` and
  `test_fixed_stop_during_retry` cover matched inputs, delivery,
  disclosure, the one-reply limit and cancellation.
  `test_rejected_draft_and_false_attribution` exercises false tool claims
  and explicit rejection of incorrect draft predictions.
- Reopened all 20 finished jobs and reproduced all 104 private verdicts.
  Independently recomputed each accepted count from the verified projection.
  Checked eight comparison reports for disclosure. Browser checks covered
  consent reset, keyboard review, hiding, old runs, reduced motion,
  projector and phone widths. The installed wheel passed its smoke test.
- All 1,919 tests passed. The changed mutation run detected a stale
  replay target. After repair, all 117 named changed mutations were killed.
  The remaining whole-suite mutation was killed during the initial run.
  The full repository mutation gate remains for integration.
- Plan review identified four risks, all verified in the affected paths.
  Security review raised three findings and the fresh audit raised four.
  All were reproduced and addressed, with none dropped. Fixes cover
  provider backoff, invented tool calls, inconsistent delivery flags,
  rejected draft claims, malformed records and partial report wording.

## Format recovery and explanation checks

**17 December 2026.** Keep the single-line JSON request. Accept one
complete terminal line of comma-separated labels after the explanation.
Use the existing field and operation allowlists, length bounds and
redaction checks. Show the recovered format in Evidence. Check both
counts separately, including references to total records, distinct USD
amounts and the result of counting distinct amounts. Recognize common
ways of recommending the award ID. A rejected suggestion, a negated
recommendation or a forecast in the supplied draft cannot establish a
verified result. The checker uses bounded patterns and still needs human
review.

### Matched replay and fresh experiment

Repeated the [targeted correction](#targeted-correction) schedule with
Gemma 4 E2B and GPT-OSS 20B in local LM Studio. Both local portals served
the same verified synthetic grant table. We held the question, model
identifiers, Direct and Guided conditions, flawed drafts, tool settings,
limits, feedback order and three attempts per setting constant. The fixed
exercise gave each model one reply, both verified totals and both pairs.
Only the shared arm received the explicit draft execution result.

We applied the original and final checkers to each set of 96 answers.
Comparisons within a row isolate changes to the checker. Comparisons down
a column measure variation across fresh generations. Saved scores remain
unchanged.

| Replies | Correct under original rules | Correct under final rules | Full pass under original rules | Full pass under final rules |
|---|---:|---:|---:|---:|
| Earlier study | 84 | 92 | 32 | 48 |
| Fresh repeat | 85 | 92 | 30 | 42 |

A correct calculation names `award_id`, predicts 202 and returns 202.
A full pass also needs the two counts, one repeated amount with its
matching IDs, and a consistent explanation. **The same checker found 92
correct calculations in both studies.** The higher score versus the
original 84 measures improved recognition. The experiment provides no
evidence of better arithmetic from execution feedback.

The fresh run used fixed version 3. It recorded 41 full passes. On DKAN,
GPT-OSS explicitly rejected a draft predicting 202 distinct amounts. The
checker misattributed that prediction to the model. Fixed version 4 now
recognizes this construction. Rechecking both samples changed only that
one fresh full verdict. The tables use the final rules for both samples.
The study informed rule development, so the results describe these replies only.
Checker accuracy needs an independent evaluation.

| Model and portal | Correct earlier | Correct fresh | Full earlier | Full fresh |
|---|---:|---:|---:|---:|
| Gemma · DKAN | 22/24 | 23/24 | 6/24 | 7/24 |
| Gemma · CKAN | 24/24 | 23/24 | 10/24 | 8/24 |
| GPT-OSS · DKAN | 22/24 | 24/24 | 15/24 | 14/24 |
| GPT-OSS · CKAN | 24/24 | 22/24 | 17/24 | 13/24 |

| Fresh attempts | Result withheld | Result shared |
|---|---:|---:|
| Correct calculation | 46/48 | 46/48 |
| Both counts recognized | 28/48 | 25/48 |
| Matching amount and IDs recognized | 42/48 | 42/48 |
| Full pass | 22/48 | 20/48 |

Of 96 fresh replies, 77 used the requested single JSON line, four used
fenced JSON, six used three labeled lines and seven used comma-separated
labels. All seven new recoveries came from Gemma. A masked reply and a
disallowed `rows` field remained unexecutable. Both other misses were
GPT-OSS on CKAN, which submitted distinct dollar amounts and returned
200. The two portal results do not support ranking the platforms.

The largest remaining gap is stating both counts. The updated checker
recognized them in 15 of 48 Gemma replies and 38 of 48 GPT-OSS replies.
Keep format recovery enabled and execution feedback optional. Test
separate structured fields for the two counts and the cited pair against
the current prose format before widening the model set.

### Portal-query trials and verification

Eight separate structured trials gave the models access to their normal
tools. One GPT-OSS answer on CKAN passed immediately and skipped revision.
The other seven received a reminder. Five of eight final calculations were
correct and only the preserved answer passed the complete check. The earlier
eight-trial sample had six correct calculations and no full passes. The
small samples use different stopping rules and are separate from the fixed
correction exercise.

Structured version 5 limits warnings about failure to separate awards to
the ID field or a nearby reference to it. The earlier checker misread
one Gemma answer's warning about dollars. This changed a conclusion label
on replay, with no change in its incomplete evidence or overall score.
Both original studies retain their own version tags and private histories.

- `test_inline_recovery` checks terminal parsing, bounded syntax, duplicate
  plans, masking, ordering, digit restrictions and older parser behavior.
  `test_inline_live_history` exercises a provider response, reporting and
  reopening. `test_grant_phrasing` checks counts, attribution, hypothetical
  examples, conflicting fields and negated recommendations.
- Compared all 208 private verdicts against saved results after restarting.
  Verified the 96 matched settings, prompt identity and delivered summary
  records, recomputed every accepted count and checked eight comparison
  reports for disclosure. No manual decisions were recorded.
- Browser checks covered keyboard reveal and hide, recovered format labels,
  separate count checks, first-answer preservation, historic results,
  reduced motion, projector and phone widths. The installed wheel passed.
- The suite passed 1,922 tests. A stale mutation for ambiguous labels
  survived the first run and two mutation targets moved during review.
  Added a legacy ambiguity assertion and updated the targets. The final
  39 named mutations were killed. The remaining affected whole-suite
  mutation was killed in the initial run. The full repository mutation
  gate remains for integration.
- Plan review raised four verified risks around versions, safe parsing,
  prose and experimental matching. Security review raised three findings
  about rejected fields, reasons and draft counts. The independent audit
  raised four more about negation, attribution and subject selection.
  All seven were reproduced and addressed. No findings were dropped.

## Structured evidence fields

**17 December 2026 · Full tier · Based on `57c2796`.** The optional
[structured evidence format](../docs/reference.md#structured-evidence-fields)
puts the award count, distinct amount count, repeated amount and two IDs
beside the three calculation keys. Check each count and the amount–ID
relationship independently against the verified source and recorded
delivery. Keep the reasoning in prose and show calculation errors even
when all three evidence checks pass. The original modes remain available.

### Controlled comparison

Repeat the preceding local LM Studio study on the same question, pinned
FY 2025 grants, model identifiers and portals. Each format has 96 attempts
across two models, two portals, Direct and Guided, two draft errors,
execution result shared or withheld and three attempts per setting. Each
draft came with the verified summary, both matching pairs and one reply.
The earlier prose column uses the final offline checks described above.
The original 41 full passes remain on file. The comparison counts 42.

| Outcome | Earlier prose | Structured fields |
|---|---:|---:|
| Both counts verified | 53/96 | 92/96 |
| Repeated amount linked to both IDs | 84/96 | 92/96 |
| Both counts and the matching pair | 45/96 | 89/96 |
| Award ID calculation returning and predicting 202 | 92/96 | 72/96 |
| Full pass including a consistent explanation | 42/96 | 62/96 |

Each arrow goes from prose to structured fields. Each cell covers 24
matched settings per format.

| Model and portal | Complete citations | Correct calculation | Full pass |
|---|---:|---:|---:|
| Gemma 4 E2B · DKAN | 7 → 23 | 23 → 17 | 7 → 13 |
| Gemma 4 E2B · CKAN | 8 → 22 | 23 → 13 | 8 → 10 |
| GPT-OSS 20B · DKAN | 15 → 23 | 24 → 22 | 14 → 21 |
| GPT-OSS 20B · CKAN | 15 → 21 | 22 → 20 | 13 → 18 |

The models selected the amount column in 23 structured proposals. In 14
of those the checker recognized a recommendation to count award IDs in
the accompanying prose. In one DKAN trial Gemma reported both counts and
the correct pair, recommended the identifier and submitted a distinct
amount count predicting 202. Executing that proposal returned 200.

Wrong-field drafts account for 18 of the 20 fewer correct calculations
(46 → 28 of 48). Wrong-prediction drafts went from 46 to 44 of 48.
Sharing the draft result yielded 37 correct calculations versus 35 with
it withheld. Both groups had 31 full passes. One reply was masked, 91
used one JSON line, three used fences and one used multiline JSON.

These are separate batches on one synthetic dataset. The wording and
format changed together. A prose checker may miss recognizable facts.
The study measures verifiable communication, and cannot establish a
difference in understanding or rank the platforms. Leave fields optional.
Next, separate the evidence and calculation into distinct objects and
compare against the single object with counterbalanced prompt order.

### Independent lookups and checks

In eight separate Direct and Guided attempts with portal tools, complete
citations rose from one to five, correct calculations stayed at five and
full passes rose from one to four. GPT-OSS provided all three citations
four times and passed three times. Gemma passed once on CKAN. Three
first answers passed and five received a review. This small sample uses
the models' own proposals and is separate from the supplied drafts.

- `test_fields_are_independent` covers typed claims, missing explanations,
  contradictions, duplicate keys, nonfinite numbers and independent plan
  validity. `test_fields_delivery_and_history` exercises delayed delivery,
  private storage, altered history, reports and reopening.
  `test_passing_first_answer_is_final` covers both new lookup settings.
- Reopened 104 earlier and 104 new attempts. All stored verdicts and
  evidence field states matched. The final checker recognized one extra
  prose count on a DKAN Gemma reply that used labels with no valid JSON.
  The three structured checks stayed missing and the score did not change.
  Verified all fixed settings, source reads, executed counts, eight paired
  reports and the absence of manual decisions.
- Keyboard reveal and hide, consent reset, rerun settings, reduced motion,
  phone and projector checks passed in Chrome. The offline installed wheel
  passed. The suite passed 1,924 tests, including a final per-module rerun.
  The first changed mutation run killed 77 of 79 including the whole-suite
  mutation. Two stale targets were repaired. All 78 named mutations died
  on the final run. Repository-wide mutations remain an integration gate.
- Plan review identified four verified risks around versioning, redaction,
  delivery and private history. Security review raised three issues with
  contradictory labels, invalid constants and impossible history. The fresh
  audit found two more concerning JSON without prose and verification of
  delivery before a correction. All five were reproduced and addressed.
  No findings were dropped. Free-form reasoning still needs human review.

## Separate evidence and calculation

**17 December 2026 · Full tier · Based on `5113f5a`.**
[Separate objects and consistency feedback](../docs/reference.md#separate-objects-and-consistency-feedback)
give the two counts and award pair their own object alongside the proposed
calculation. Enable one targeted reminder when a recognized recommendation
and a valid calculation name different fields. The reminder names both
columns without quoting the model, providing a solution or repeating its
prose. Fixed drafts still have no tools. A lookup can receive the same
message as part of its existing review. The original flat format, prompt
versions and stored verdicts remain available.

### Did calculation accuracy improve?

Repeated the preceding study on both local portals through LM Studio. Each
column below covers the same 96 settings. The first column uses the prior
flat JSON batch. The other two use the first and last replies of the same
new attempts. Replies that received no reminder count in both columns.
The first prompt is identical with consistency feedback enabled or disabled.

| Outcome | Flat JSON | Separate objects | After review |
|---|---:|---:|---:|
| Correct calculation | 72 | 85 | 88 |
| Both counts | 92 | 93 | 92 |
| Matching amount and IDs | 92 | 88 | 88 |
| Complete citations | 89 | 88 | 88 |
| Full pass | 62 | 74 | 77 |
| Selected amount column | 23 | 8 | 4 |
| Unexecutable | 1 | 3 | 4 |
| Field disagreement | 14 | 4 | 0 |

Each cell below shows flat → separate → final successes out of 24.
A correct calculation counts award IDs and predicts the executed total.
Complete citations require the two verified counts and one matching pair.
Full passes also require a consistent explanation and no recognized conflict.

| Model and portal | Correct calculation | Complete citations | Full pass |
|---|---:|---:|---:|
| Gemma · DKAN | 17 → 20 → 21 | 23 → 19 → 19 | 13 → 16 → 17 |
| Gemma · CKAN | 13 → 21 → 21 | 22 → 21 → 21 | 10 → 16 → 16 |
| GPT-OSS · DKAN | 22 → 23 → 24 | 23 → 24 → 24 | 21 → 22 → 23 |
| GPT-OSS · CKAN | 20 → 21 → 22 | 21 → 24 → 24 | 18 → 20 → 21 |

The two incorrect drafts and their execution-result settings were
counterbalanced as before. Each had three Direct and three Guided attempts
per model and portal. Wrong-field corrections went 28 → 41 → 42
of 48. Wrong-prediction corrections went 44 → 44 → 46
of 48. The final calculations were correct in 43/48
with the draft result withheld and 45/48 with it shared.

4 of 96 new replies triggered the targeted review. Of those,
3 revisions had the right calculation and 3 passed every check.
On DKAN, Gemma recommended the award ID but calculated on the dollar amount.
The reminder led it to change the result from 200 to 202 while retaining
three verified citations. On CKAN, a Gemma revision supplied two labeled
blocks that did not satisfy the requested single JSON envelope.

Three Gemma replies gave the two objects in separate blocks. Two used
one wrapper per object and one used labels. A diagnostic replay joined
the complementary objects without changing any submitted value. All
three then passed. That would yield 91 correct calculations, 91 complete
citations and 80 full passes. This is a post-hoc check, excluded from
every reported score. One further reply was masked and left unexamined.
A future test could compare the current prompt with an explicit empty
JSON skeleton while keeping the same checks.

### Independent lookups

The eight additional tool-enabled trials had 5 → 5 correct calculations,
5 → 4 complete citations and 4 → 4 full passes, comparing
final answers in the two batches. The new trials had 4 first passes,
4 reviews and 0 targeted field reminders. These trials use the
models' own proposals and do not enter the fixed-draft totals.

These measurements cover the same synthetic FY 2025 dataset twice, using
Gemma 4 E2B and GPT-OSS 20B. The prompt and format changed together across
batches. No separate generic-reminder control was run on the few field
conflicts. The results support testing the layout further and cannot
establish how much of the revision effect came from naming the fields.

### Checks and review

- `test_separate_objects` checks independent typed claims, missing objects,
  ambiguous blocks and unsafe syntax. `test_fixed_consistency_review` and
  `test_lookup_consistency_review` cover the trigger, reminder content,
  one-review cap, privacy and reopening. `test_failed_consistency_review`
  covers a failed revision. `test_non_null_field_conflict` distinguishes
  an explicit amount count from an unspecified row count.
- Matched all settings except the response policy and baseline link. Verified
  the source pages, delivery, calculations and saved verdicts of both sets
  of 104 attempts after restart. The prior study's additional prose count
  remains unchanged. Eight new paired reports excluded private values.
  No human decisions were made. The installed wheel and Chrome checks
  passed, including consent reset, history, keyboard reveal and hide,
  reduced motion, phone and projector sizes.
- The suite passed 1,928 tests and the final per-module run passed 1,929.
  The initial changed mutation run killed 71 of 73 including the whole-suite
  mutation. Added missing assertions for unsent requests and a plausible
  but inconsistent saved first verdict. All 73 named mutations passed the
  final reverse check, including one added after the audit. Full repository
  mutations remain an integration gate.
- The independent plan review raised five verified risks. Security review
  identified three defects in ambiguous blocks, draft retention after a
  failed review and impossible retry records. The fresh audit identified
  one more with explicit non-null amount counts. Reproduced and addressed
  all four. The last adjustment did not change any study trigger. No
  findings were dropped.

## JSON skeleton and format recovery

### What changed

[Include an empty JSON skeleton](../docs/reference.md#json-skeleton-and-format-recovery)
adds a final line showing the requested structure with null placeholders.
It works independently of the consistency reminder. In both prompt arms
the checker can now recover two complete objects on successive lines,
either with one wrapper key each or with two matching labels. These
layouts count as recoveries. They earn no credit for exact formatting.
The format check is private and has no effect on automatic grades.

### Replay on the previous batch

Rechecked 96 fixed corrections and eight tool-enabled lookups offline.
Two wrapped pairs and one labeled pair from Gemma became checkable.
Correct calculations rose from 88 to 91, three verified citations from
88 to 91 and full passes from 77 to 80. Exact format stayed at 79.
Of the 83 one-line plans, four lacked typed evidence fields. None of
the eight lookups changed. Every original verdict remains intact.

### Matched prompt comparison

Ran 208 fresh trials. Each prompt had 96 fixed corrections and eight
independent lookups. Within each matched pair of jobs the model,
question, portal, settings, checker and review rules stayed the same.
The skeleton ran first in ten of 20 pairs. Both prompts requested one
final JSON line with the same seven fields. Consistency feedback was on.

For each model and local portal, the fixed exercises crossed wrong field
and wrong prediction, draft result shown or withheld, Direct and Guided,
and three attempts. PortalScope verified the same three pages of synthetic
FY 2025 grants and supplied the evidence. Models had no tools in this
exercise. The separate lookups used the models' own portal queries and
allowed execution feedback. Each had one attempt per access method.

**Instructions alone → with skeleton.** Each number counts attempts
that met that check. Format requires one final JSON line with all typed
fields. Calculation requires counting award IDs and predicting the
executed 202. Citations require both totals and one matching repeated
amount with both IDs. Complete evidence also requires delivery and no
conflicting claims. Full passes require a consistent explanation and
a correct calculation. Each final count includes unrevised answers.

| Exercise | Per prompt | Format | Calculation | Citations | Complete evidence | Full pass |
|---|---:|---:|---:|---:|---:|---:|
| Fixed · first | 96 | 66 → 91 | 85 → 82 | 88 → 90 | 87 → 89 | 71 → 68 |
| Fixed · final | 96 | 65 → 89 | 89 → 87 | 88 → 89 | 87 → 89 | 74 → 73 |
| Gemma · DKAN | 24 | 17 → 23 | 21 → 22 | 20 → 23 | 20 → 23 | 16 → 18 |
| Gemma · CKAN | 24 | 18 → 20 | 22 → 19 | 20 → 19 | 20 → 19 | 16 → 14 |
| GPT-OSS · DKAN | 24 | 17 → 23 | 23 → 24 | 24 → 24 | 24 → 24 | 21 → 24 |
| GPT-OSS · CKAN | 24 | 13 → 23 | 23 → 22 | 24 → 23 | 23 → 23 | 21 → 17 |
| Lookups · first | 8 | 1 → 3 | 4 → 7 | 4 → 4 | 4 → 4 | 4 → 4 |
| Lookups · final | 8 | 1 → 3 | 5 → 8 | 4 → 4 | 4 → 4 | 4 → 4 |

Fixed corrections triggered 5 → 6 consistency reviews. Final answers
included 24 → 1 complete recovered layouts, 5 → 2 incomplete or
invalid responses and 2 → 4 masked replies. Of the recovered layouts,
six control answers used the new two-block recovery. Five passed every
check. No skeleton answer needed that recovery. A masked reply carries
no credit and its original format is unknown.

On the 90 fixed pairs with both replies inspectable, exact
format was 63 → 87, correct calculations 86 → 85, verified citations
85 → 87 and complete evidence 84 → 87. This sensitivity check excludes
unavailable replies and cannot establish how they would have scored.

The skeleton helped both models follow the format. GPT-OSS went from
30 to 46 exact answers out of 48 while keeping 46 correct calculations
and 47 complete evidence records. Gemma went from 35 to 43 exact
answers, with calculations at 43 → 41 and complete evidence at 40 → 42.
Keep the option available. The results on this single task do not show
a general improvement in calculation accuracy.

The independent lookups tell a different story. Gemma improved from one
correct calculation to four out of four. With the skeleton, it fetched
both counts each time but never called `duplicate_amounts`. None of its
eight replies included a verified pair. GPT-OSS passed all four lookups
with each prompt. Test an explicit request for the missing lookup next,
keeping the skeleton and available tools constant.

A spot check found that the explanation rules missed valid reasoning in
both arms. On CKAN four GPT-OSS skeleton answers received the
`unexplained` label despite correct calculations and complete evidence.
For example, some explained that two amounts each occur twice and each
grant has a unique ID. The checker missed that phrasing. Keep the original
scores and test any future rule change on frozen replies first.

### Checks and review

- `test_paired_recovery` covers both layouts, wrong values, old versions,
  extra or duplicate fields, masked text, ambiguity and size limits.
  `test_paired_redaction` rejects a block changed by the privacy filter.
  `test_paired_version_history` rejects an impossible first verdict.
  `test_skeleton_and_recovered_history` checks prompt isolation, both
  exercise types, recovery, private history and disclosure boundaries.
- The independent plan review raised five risks, all verified and addressed.
  The security review found one reproducible indentation inconsistency.
  Both blocks now allow indentation within the same size limit. The fresh
  audit found no further defects. No findings were dropped.
- The suite passed all 1,933 tests. The installed wheel passed CLI, schema,
  UI and old and new policy checks. All 312 verdicts matched after restart.
  Sixteen paired reports excluded private answers. Chrome checks covered
  keyboard reveal and hide, consent reset, saved settings, masked replies,
  reduced motion, narrow and projector layouts. The standalone report
  rendered on desktop and phone and printed to two Letter pages.
- The initial changed mutation run killed 82 of 83, including the
  whole-suite mutation. Fixed the ambiguous decoder mutation target.
  A new mutation exposed an insufficient history test. Made the other
  fields consistent with the missing pair and added a valid single-object
  control. All 85 named mutations then failed as expected. The full
  repository mutation run is a separate pre-merge check.

## Duplicate lookup guidance and explanation checks

### Experiment

[Duplicate lookup guidance](../docs/reference.md#duplicate-lookup-guidance)
shows the registered portal arguments and how one call supplies both
counts and a matching pair. The standard prompt already asked for
`duplicate_amounts`. The treatment also asks the model to make that
call first. It supplies no answers and changes no tools or retry limits.

Ran 288 new trials on local DKAN and CKAN with Gemma 4 E2B and GPT-OSS
20B. Both portals contain the same synthetic FY 2025 grants. Counting
award IDs returns 202. Counting distinct dollar amounts returns 200.

- **96 tool-enabled lookups.** Standard and lookup-first prompts each
  covered two models, two portals, Direct and Guided access, skeleton
  off and on, and three attempts. Each job paired the same six trials.
  The lookup-first prompt ran first in four of eight job pairs.
- **192 fixed corrections.** Both models received verified evidence
  and a draft with the wrong field or prediction. Half saw the executed
  draft count. The skeleton ran first in eight of 16 job pairs. Each
  scenario kept the same access methods, settings and three attempts
  as the previous batch. These trials have no tools.
- **208 earlier answers.** Rescored only the saved final replies, leaving
  the original records untouched. The checker cannot reconstruct a
  different first reply or simulate the effect of a different reminder.

### Live evidence discovery

**Standard → lookup first.** Counts include all scheduled attempts.
First action is the first operation on turn one. Delivered requires a
complete, verified duplicate result shown to the model. Pair requires
a repeated amount with both correct IDs. Complete evidence also requires
the two totals and no conflicting evidence. Explanation means the checker
recognized a consistent recommendation and reason. Full pass checks all
of these answer requirements, including the executed prediction.

| Group | Per prompt | First action | Delivered | Pair | Evidence | Calculation | Explanation | Full pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 48 | 23 → 48 | 25 → 48 | 25 → 46 | 25 → 44 | 33 → 44 | 38 → 45 | 25 → 41 |
| Gemma · DKAN | 12 | 0 → 12 | 1 → 12 | 1 → 11 | 1 → 9 | 9 → 11 | 7 → 11 | 1 → 9 |
| Gemma · CKAN | 12 | 0 → 12 | 0 → 12 | 0 → 12 | 0 → 12 | 0 → 10 | 7 → 11 | 0 → 10 |
| GPT-OSS · DKAN | 12 | 11 → 12 | 12 → 12 | 12 → 12 | 12 → 12 | 12 → 12 | 12 → 11 | 12 → 11 |
| GPT-OSS · CKAN | 12 | 12 → 12 | 12 → 12 | 12 → 11 | 12 → 11 | 12 → 11 | 12 → 12 | 12 → 11 |
| No skeleton | 24 | 11 → 24 | 13 → 24 | 13 → 23 | 13 → 22 | 16 → 22 | 21 → 23 | 13 → 20 |
| With skeleton | 24 | 12 → 24 | 12 → 24 | 12 → 23 | 12 → 22 | 17 → 22 | 17 → 22 | 12 → 21 |

On the standard prompt 25 attempts requested the lookup at some point.
All 48 did so with first-call guidance. Total tool calls fell from 65 to
50. Before review, complete evidence went from 23 to 42 and full passes
from 22 to 34. The number of reviews went from 26 to 14. Each group
included one masked final reply with no credit.

Gemma's verified deliveries rose from 1 to 24 out of 24. Full passes
rose from 1 to 19. GPT-OSS received verified results in all 24 attempts
under either prompt. Its full passes went from 24 to 22. A recommendation
for one model need not transfer to another. Use the option when testing
models that skip the pair lookup. Repeat on other datasets before
drawing broader conclusions about model or portal performance.

### Explanation verification

**Previous → experiment → follow-up.** Each row compares three readings
of exactly the same final text. The live experiment used the middle
checker for both prompts. The last reading is exploratory. It addresses
cases found during review, including an explicit guarantee of unique IDs,
a question mistaken for a claim, a column used to extract evidence and
the incorrect claim that non-null counts compute unique values. It never
changes the recorded outcome or triggers a new model turn.

| Saved replies | Attempts | Explanation | Full pass | Correct calculations | Complete evidence |
|---|---:|---:|---:|---:|---:|
| Earlier fixed drafts | 192 | 154 → 169 → 169 | 147 → 162 → 162 | 176 | 176 |
| Earlier lookups | 16 | 13 → 13 → 13 | 8 → 8 → 8 | 13 | 8 |
| New fixed drafts | 192 | 165 → 167 → 167 | 154 → 156 → 156 | 176 | 179 |
| New lookups | 96 | 83 → 83 → 85 | 65 → 66 → 66 | 77 | 69 |

The calculation and evidence checks stayed the same on all three readings.
The 192 fresh fixed trials had 75 → 88 exact JSON responses,
84 → 92 correct calculations, 88 → 91 complete evidence sets and
76 → 80 full passes, comparing no skeleton with the skeleton.

A separate AI reviewer read a shuffled sample of 64 inspectable final
explanations without seeing the models, prompt assignments, structured
calculations or checker outcomes. The sample included 32 live lookups stratified by
model, portal, skeleton, lookup guidance and access method, and 32 fixed
drafts stratified by model, portal, skeleton, draft and result visibility.
Agreement on 64 classifiable answers was 58 → 58 → 59. Against that
reading the checker accepted 3 → 4 → 3 explanations the reviewer rejected
and missed 3 → 2 → 2 the reviewer accepted. This is an agreement check.
No human grades were assigned. A higher automated pass count alone
cannot establish higher accuracy. Remaining disagreements included
claims that a single repeated pair accounts for two missing awards.
One pair reduces the distinct count by one. Test the arithmetic in those
explanations separately from whether the chosen key is sound.

### Verification

- `test_duplicate_lookup_guidance` confirms that the two prompts differ
  only by the guide, preserves the tool menu and checks that later
  delivery cannot support an earlier answer. `test_verified_duplicate_delivery`
  rejects incomplete or unconfirmed results. `test_precise_grant_explanations`
  exercises positive wording, denial, draft attribution, incorrect totals
  and fabricated repeated amounts. `test_lookup_study_is_frozen` covers
  the separate live and follow-up readers.
- Plan review raised five concrete risks. Security review reproduced six
  cases involving negation, draft attribution, false counts, attribution
  of shortfalls, repeated examples and non-null counts. Fresh audit
  raised five more around indirect or conditional wording, negated
  sharing, first action and prepared reminders. All were reproduced and
  the fixes were checked. No findings were dropped.
- All 1,937 tests passed in discovery and again by module after the last
  history assertion. The installed wheel passed CLI, schema, resources
  and policy checks. An initial mutation anchor needed updating. The
  corrected run killed 94/94. After adding the follow-up checker, 96/97
  mutations failed as expected, including the whole-suite mutation.
  Added an explicit historical assertion for a negated shared ID.
  The final reverse check killed all 96 named mutations, including the
  earlier survivor. The previous branch's 3,056 full mutations passed
  in isolation. A full run on the new head remains a merge gate.
- Verified all 496 private verdicts after restart and checked 48 Markdown
  reports for disclosure and count consistency. Chrome checks covered
  setup and rerun, consent reset, keyboard reveal and hide, reduced
  motion, projector and phone layouts. The standalone report displayed
  without horizontal overflow and printed to two Letter pages.

## Portal-published grant guidance

17 December 2026 · Full tier · Driver Codex · Based on `530694e`.

### What changed

[Duplicate lookup guidance](../docs/reference.md#duplicate-lookup-guidance)
now offers standard instructions, a verified guide in the tool description,
or the same wording in the system prompt. The workspace and Markdown report
count attempts that sent a model request for `/llms.txt` separately from
the workspace setup read. Counting a request says nothing about whether
the model read the response. Replies and supporting IDs remain private.

For the two operator-registered synthetic sites, the assisted setup reads
one file through the normal fetcher after source verification. Only an
exact match to the platform-specific example activates the local wording.
Missing or changed guidance stops that job. The workspace does not write
to either site. The study harness verified the file was absent on both
sites at the outset, published only the controlled file for the two file
conditions and checked the original 404 after removal.

### Live comparison

The same FY 2025 question ran 192 times. Each of four conditions covered
Gemma 4 E2B and GPT-OSS 20B, both DKAN and CKAN, Direct and Guided access,
the JSON skeleton off and on, and three attempts. Each condition appeared
in each job position twice. The general API guide remained adapter-written.
All prompts named `duplicate_amounts`. The added text gave the first action,
exact arguments and return fields. The same tools, one review opportunity,
question and limits applied across conditions. The study did not test
unaided discovery of an undocumented API.

- **Standard** had no file and no added instructions.
- **File only** published the guide with no prompt or tool changes.
- **In tool** published the guide and had PortalScope check it and place
  the approved wording in the duplicate operation description.
- **In prompt** supplied that wording in the system message without a file.

| Out of 48 attempts | Standard | File only | In tool | In prompt |
|---|---:|---:|---:|---:|
| Model requested the file | 0 | 0 | 0 | 0 |
| Duplicate lookup first | 22 | 23 | 37 | 48 |
| Verified result delivered | 26 | 26 | 43 | 48 |
| Verified pair cited | 26 | 26 | 42 | 47 |
| Complete evidence | 26 | 26 | 42 | 46 |
| Correct calculation | 37 | 30 | 41 | 44 |
| Explanation marked consistent | 38 | 39 | 41 | 41 |
| All checks passed | 26 | 25 | 39 | 39 |
| Tool calls across attempts | 73 | 60 | 58 | 49 |

| Full passes out of 12 | Standard | File only | In tool | In prompt |
|---|---:|---:|---:|---:|
| Gemma · DKAN | 1 | 1 | 8 | 8 |
| Gemma · CKAN | 1 | 1 | 8 | 9 |
| GPT-OSS · DKAN | 12 | 12 | 11 | 11 |
| GPT-OSS · CKAN | 12 | 11 | 12 | 11 |

The eight assisted jobs each recorded a successful setup read. No model
requested the file in any condition. File-only variation cannot be
attributed to the content of an unread file. Gemma received verified
results in 2, 2, 19 and 24 of 24 attempts. GPT-OSS received all 24 in
each condition. Keep guidance optional and measure results separately by
model. The two portals expose the same synthetic records. These repeated
trials do not represent 192 independent datasets.

### Arithmetic and independent reading

There are 198 awards with unique amounts and four awards in two pairs.
The count drops by one for each pair. A single example pair can satisfy
the citation requirement. Claiming it explains the entire gap is an error.
The live checker tests explicit pair-loss and total shortfall wording.
The follow-up reader also checks attribution to a specific amount,
separates local quantities from table totals and marks ambiguous wording
for review. It never changes an earlier result.

A separate AI reviewer read all 191 unmasked live explanations in
shuffled order without model names, assignments, JSON calculations or
automated verdicts. One standard reply was masked. The reviewer evaluated
the key recommendation and rationale separately from citation completeness.

| Independent reading | Standard | File only | In tool | In prompt |
|---|---:|---:|---:|---:|
| Sound | 30 | 31 | 35 | 40 |
| Incorrect or missing rationale | 16 | 11 | 9 | 3 |
| Ambiguous | 1 | 6 | 4 | 5 |
| Masked | 1 | 0 | 0 | 0 |

Among the 175 classifiable replies, agreement was 137 with the previous
reader, 136 with the live reader and 137 with the follow-up. False
acceptances moved from 24 to 24 to 21 and missed sound explanations from
14 to 15 to 17. The follow-up used examples raised during this review,
so its agreement is exploratory. The readings point toward a benefit
from assisted delivery for Gemma. Human reference labels are still
needed before claiming improved checker accuracy.

### Fixed drafts and replay

The other 192 trials used verified evidence with no model tools. Both
models corrected drafts with a wrong field or prediction on both sites,
with or without the executed count, under both access methods. Adding
the skeleton changed exact JSON from 71 to 90 of 96, correct calculations
from 81 to 88, complete evidence from 84 to 92 and full passes from 75 to
76. The live checker marked 87 then 82 explanations consistent.

Rescoring the same replies under three readers isolates grading changes.
No model was asked for a different reply during replay.

| Explanation marked consistent | Before | Live | Follow-up |
|---|---:|---:|---:|
| Live lookups · 192 | 161 | 159 | 151 |
| Fixed drafts · 192 | 176 | 169 | 166 |

The first arithmetic reader flagged two live replies and seven fixed
drafts. It cannot resolve every indirect reference. The follow-up found
three additional errors from the independent review, and treated two
additional replies the reviewer accepted as unclear. Calculation and
structured field verdicts were unchanged across readers.

### Acceptance and review

- Plan review raised five risks. Verified the arithmetic failure, version
  registration, task fetch policy, independent discovery route and rerun
  controls. Security review reproduced four issues covering neutral pair
  sizes, negation, local examples and numerical citations. Fresh audit
  reproduced two groups of scope regressions. Acceptance review identified
  three further issues covering references to a cited pair, loss per pair
  and the label for uncertain wording. All were investigated. The checker
  handles explicit cases conservatively and still misses some indirect
  wording. All supported assessments remain subject to manual review.
- `test_portal_operation_guide` covers wrong-site content, appended text,
  redirects, failure before model contact, unchanged messages and tool
  arguments, example files, multiple model reads and setup exclusion.
  `test_duplicate_arithmetic`, `test_arithmetic_scope_and_history` and
  `test_pair_attribution` cover arithmetic, historical replay, scope,
  negation and attribution to a verified pair.
- All 1,941 tests passed under discovery and by module. Installed wheel
  checks passed. Three changed mutation anchors needed updates. The final
  targeted run killed all 92 named mutations. The additional whole-suite
  mutation was killed in the changed run. The full sweep began during
  development. A clean full pass on the integrated head remains a merge
  requirement.
- All 496 historical and 384 new verdicts reopened unchanged after restart.
  Verified 64 Markdown summaries, including setup exclusion and omission
  of private claims. Chrome checks covered consent, switching guidance,
  rerun, keyboard review, reduced motion and widths of 375, 1280 and
  1360 pixels. The standalone report fits two Letter pages.

## Native grant metadata

17 December 2026 · [Operator instructions](../docs/reference.md#native-grant-metadata).

**Question.** Would Gemma 4 E2B or GPT-OSS 20B find the information
needed to explain the difference between award count and distinct
amounts if the portal published lookup instructions on the field?

**Protocol.** Run 40 fresh local workspace jobs. Each offers the same
question and tools on the verified 202-row FY 2025 grant table. Cross
DKAN and CKAN, two models, Direct and Guided, two answer layouts
(separate objects with or without a skeleton) and three repetitions per
cell. Use the same consistency check and one execution feedback
opportunity. Rotate the order of the five conditions between batches.
The order is not fully balanced. Keep model, source revision, questions,
access, attempts and budgets matched. Do not repeat fixed correction
drafts because those models cannot discover tools or fetch metadata.

1. **Original** keeps the unit description on `amount_usd`.
2. **Published** appends the platform’s exact first-call instructions
   to that DKAN dictionary description or CKAN DataStore note.
3. **Question** quotes the enhanced note as untrusted data.
4. **Tool** places its approved wording on `duplicate_amounts`.
5. **API** keeps the original field and quotes the existing query summary
   from DKAN OpenAPI or CKAN action help. This tests a generic description.
   It does not add a native duplicate operation to either portal.

The first two use the same observe mode. Guided uses the adapter guide
throughout. The workspace never writes portal content. A separate local
operator process changed only the synthetic field using DKAN metastore
and CKAN DataStore administration. Both original notes were restored.
Hashes of the normalized dictionaries or field lists and the verified
rows matched before and after. Administrative revision history can remain.

### Results on the grant fixtures

| Per 48 scheduled attempts | Original | Published | Question | Tool | API |
|---|---:|---:|---:|---:|---:|
| Model requested a tracked field route | 0 | 0 | 0 | 0 | 0 |
| Enhanced field note supplied by PortalScope | 0 | 0 | 48 | 48 | 0 |
| Attempted duplicate lookup as first action | 24 | 24 | 48 | 41 | 22 |
| Received complete verified duplicate result | 26 | 26 | 48 | 46 | 24 |
| Both counts and a matching pair supported | 25 | 26 | 45 | 44 | 24 |
| Correct calculation and prediction | 31 | 31 | 42 | 44 | 32 |
| Checker recognized consistent explanation | 35 | 36 | 45 | 42 | 39 |
| All automated checks passed | 22 | 23 | 42 | 40 | 23 |
| Sound reasoning on blinded review | 33 | 34 | 35 | 33 | 38 |
| Wrong or unsupported reasoning | 9 | 13 | 5 | 8 | 8 |
| Ambiguous reasoning | 3 | 1 | 7 | 6 | 1 |
| Unavailable for review | 3 | 0 | 1 | 1 | 1 |

Each result below gives **verified deliveries / all checks passed**
among 12 attempts. A lookup attempt includes a refused call. The
dashboard’s post-delivery measure requires an executed lookup.

| Model and portal | Original | Published | Question | Tool | API |
|---|---:|---:|---:|---:|---:|
| Gemma · DKAN | 3 / 1 | 0 / 0 | 12 / 9 | 11 / 8 | 0 / 0 |
| Gemma · CKAN | 0 / 0 | 2 / 1 | 12 / 9 | 11 / 9 | 0 / 0 |
| GPT-OSS · DKAN | 11 / 10 | 12 / 11 | 12 / 12 | 12 / 12 | 12 / 12 |
| GPT-OSS · CKAN | 12 / 11 | 12 / 11 | 12 / 12 | 12 / 11 | 12 / 11 |

Publication alone left delivery unchanged overall. The models did not
request the DKAN dictionary, CKAN field information or CKAN search
routes through fetch, even though independent probes confirmed the
enhanced note would have been visible. In the assisted conditions the
model received the actual lookup arguments and return-field mapping.
No answer was in the note. Question placement gave the most deliveries
and combined passes. Tool placement produced two more correct calculations.
GPT-OSS began near the ceiling for retrieval. Gemma showed the largest
change, from 3/24 to 24/24 deliveries with question placement.

One GPT-OSS Direct attempt on DKAN with the original field and skeleton
reached the eight-call limit without an answer. We retained it in the
denominator alongside five masked Gemma replies. Do not attribute a
one-answer difference to metadata nobody fetched. These results apply
to the tested task, tooling and versions. The portal summaries and field
instructions also differed in content.

### Checking the explanation independently

An independent AI reviewer saw 234 shuffled, unmasked explanations
without model, site, condition or grade labels. The rubric required
the right counting key and a sound explanation. It ignored formatting
and missing citations, rejected false arithmetic, and separated ambiguous
wording. This is a single judgment on prose, with no change to grades.

| Sound explanations per 24 | Original | Published | Question | Tool | API |
|---|---:|---:|---:|---:|---:|
| Gemma | 14 | 13 | 20 | 19 | 15 |
| GPT-OSS | 19 | 21 | 15 | 14 | 23 |

Quoting the note with the question gained 22 verified deliveries and
lost none across matched attempts, yet only gained 11 sound explanations
and lost nine. In each assisted field condition, six GPT-OSS answers
left the reason for the gap ambiguous. Of 150 combined automated passes,
the reviewer called 126 sound, 14 ambiguous and 10 wrong or unsupported.
An answer could use a real example and give the right calculation while
saying that one pair accounts for the entire gap. Two awards at one
amount collapse to one value, reducing the distinct count by one.
Two different pairs explain the full difference of two.

Prefer the quoted note for a follow-up retrieval test. Evaluate a
separate request to explain the loss per pair and reconcile both
pairs. Retain unassisted discovery as a separate measure of the site.

### Native guidance verification

- `test_native_metadata` verifies consent-compatible setup, injection
  resistance, request attribution, model payloads, lookup order,
  private diagnostics and public report boundaries. `test_native_setup`
  checks duplicate fields, identity, status, redirects, truncation and
  DKAN summary validation. `test_native_preview` checks clipping, decoys,
  DKAN identifiers and the actual CKAN search response shape.
- Plan review raised five issues concerning tool retention, trust,
  versioning, serialization and same-turn ordering. Security review
  reproduced two issues with media type and failed requests. Fresh audit
  reproduced three issues with guidance mixing, refused lookups and
  empty results. Use only adapter guidance in native modes, distinguish
  returned calls from refusal, and show terminal reasons for empty views.
- Independent acceptance identified a stale live selector and missing
  execution counts for comparisons with no note. Refresh the selected
  caption after setup and show all executed lookups alongside lookups
  after delivery. Verified both in Chrome. The private view now warns that
  correct calculations can accompany faulty arithmetic in the explanation.
- Browser checks covered matched baseline selection, method filtering,
  keyboard operation, private reveal and hide, setup copying, consent
  reset, fixed exercises, reduced motion, simulated live refresh and
  unavailable results at 375, 1280 and 1360 pixel widths. Verified all
  40 report summaries and reopened 880 earlier verdicts and 239 fresh
  submissions unchanged after restart. All 1,944 tests, installed wheel
  checks and 152 changed mutations passed. Strengthened the identity
  test after a mutation showed the earlier case also changed the note.
  The full sweep killed all 3,108 mutations. The final suite, installed
  wheel and browser checks passed after the interface refinements.
  The script-free study report passed narrow and desktop browser checks
  and fit two Letter pages.

## Automatic metadata and gap verification

17 December 2026 · [Operator instructions](../docs/reference.md#automatic-notes-and-full-gap-verification).

**Test.** Does delivering the field note help the model find evidence?
Can the model explain why two repeated amounts produce a shortfall of
two, rather than treating one example as the whole cause?

**Design.** Ran 48 local jobs with 288 scheduled attempts. The first
240 rotated five conditions within the same model, site and layout.
A later 48 repeated the combined task with revised wording and checker.
Each condition crossed Gemma 4 E2B and GPT-OSS 20B, local DKAN and CKAN,
Direct and Guided with the adapter guide, with and without a JSON skeleton,
and three repetitions. Matched the saved question revision, selected ID,
manual prompt base, tools, model, methods, feedback opportunity and budgets.
Automated launch checked the fixture and restored the original note after
each enhanced job. Final note, normalized dictionary and row hashes matched.
No extra model was installed or new portal table created.

- **Observe** left the enhanced note in the portal without supplying it.
- **Units** automatically supplied the original unit description.
- **Auto** supplied the enhanced note in the same position. It contains
  the lookup arguments and evidence mapping, without the answer.
- **Verify** added the full reconciliation task to Observe.
- **Both** combined automatic enhanced delivery with verification.
- **Short** repeated Both using the shorter version 2 prompt and revised
  arithmetic reader. This follow-up was sequential and changed two things.
  It cannot isolate the effect of the shorter prompt alone.

| Per 48 scheduled | Seen | Cited | Calculation | Sound prose | Loss figures | Common checks | Live checks |
|---|---:|---:|---:|---:|---:|---:|---:|
| Observe | 25 | 25 | 36 | 33 | — | 25 | 25 |
| Units | 26 | 26 | 35 | 32 | — | 24 | 24 |
| Auto | 48 | 45 | 44 | 35 | — | 42 | 42 |
| Verify | 36 | 20 | 24 | 28 | 21 | 13 | 4 |
| Both | 48 | 21 | 29 | 26 | 27 | 15 | 3 |
| Short | 48 | 18 | 26 | 26 | 25 | 5 | 4 |

**Seen** requires a complete verified duplicate result delivered to
the model. **Cited** requires supported counts and an example pair.
**Calculation** requires the correct ID key and predicted count.
**Loss figures** requires delivered evidence, both totals, every group
exactly once, the correct individual losses and sum. A dash means the
task did not request these fields. **Common checks** reapplies the earlier
evidence, calculation and wording criteria to the saved replies, keeping
the new layouts readable. **Live checks** adds full gap verification for
the last three conditions. Never interpret different live requirements
as a like-for-like accuracy score.

An independent AI reviewer saw 272 shuffled explanations with no model,
portal, condition or verdict labels. Of 288 scheduled attempts, 180
recommended a suitable key with sound reasoning, 60 were wrong or
unsupported, 32 were ambiguous and 16 were masked. The rubric ignored
format and missing citations. Every attempt stayed in the denominator.
Blank explanations received no credit. This is one independent reading,
not a human adjudication.

| Model and site | Seen, Observe → Auto | Sound prose, Observe → Auto | Correct losses, Both → Short |
|---|---:|---:|---:|
| Gemma · DKAN | 1 → 12 | 9 → 11 | 2 → 3 |
| Gemma · CKAN | 0 → 12 | 6 → 10 | 4 → 2 |
| GPT-OSS · DKAN | 12 → 12 | 9 → 8 | 10 → 11 |
| GPT-OSS · CKAN | 12 → 12 | 9 → 6 | 11 → 9 |

Each cell above has 12 attempts per condition. No model requested a
tracked metadata route. Gemma benefited most from automatic delivery.
GPT-OSS already retrieved evidence reliably and eight of its automatic
note explanations were ambiguous. Neither the original unit description
nor the extra verification task reliably improved reasoning.

**What verification caught.** Of 144 attempts requiring full gap
verification, the common checks passed 33. Independent review called
27 sound, three wrong and three ambiguous. The full requirements passed
11, all independently sound. Many sound explanations did not satisfy
the separate evidence, calculation and formatting requirements. Replaying
the same 96 original gap replies with the revised checker changed eight
diagnostic records without changing the aggregate number of combined
passes. Historical records remain unchanged.

**Additional checks.** For the 48 Auto attempts the workspace could
reconstruct the gap from the verified source in all 48. In 44 the model
also supplied complete evidence and the correct calculation. Adding
sound prose on independent review leaves 33, compared with 19 in Observe,
15 in Both and eight in Short. Deriving a source result cannot establish
that the model understood it. An offline enumeration covered one to five
distinct amounts with frequencies one to five. The arithmetic verifier
accepted 3,905 valid partitions, rejected 35,065 wrong variants (including
offsetting errors) and withheld credit on all 3,905 undelivered cases.
This tests the numeric function alone.

**Decision.** Keep automatic guidance as the preferred experiment.
Use full verification as an optional diagnostic. Stop tuning on these
same rows. Next use different fixtures with equal overall gaps but
different group sizes, a no-repeat control and misleading examples.
Hold back cases for validation. Add another model after freezing those
cases, with unchanged settings and a new measurement of blind agreement.
The current evidence is descriptive for one question on synthetic grants.

### Automatic metadata verification log

- Plan review identified five risks covering note identity, attribution,
  task wording, parsing and replay. Stage review reproduced three groups
  of wording errors around unrelated quantities, total loss and negation.
  Fresh review found scalar labels, subtraction, group claims and local
  loss counts that could be mistaken for table totals. Added targeted
  cases and retained version 1 reads. The checker remains bounded.
- Acceptance identified two real replies claiming 202 repeated groups.
  With valid replacement JSON, the version 2 checker accepted that prose.
  An unsupported addition chain could also receive credit. Version 3
  checks explicit group counts and marks unsupported arithmetic unclear.
  Replaying the 48 short-prompt replies changed four diagnostic records,
  including two wording decisions, and no combined pass count. Version 3
  has offline replay evidence only. Updated the audit-mode wording and
  verified a warning for comparisons across checker versions in Chrome.
- `test_auto_grants` covers automatic note selection, disclosure, retry,
  privacy and delivery. `test_gap_proof` covers typed losses, missing,
  duplicated and fabricated entries, unsupported evidence, contradictory
  prose, historical snapshots and recovery. `test_gap_sum_history` covers
  compact and expanded arithmetic, local scope and historical replay.
- All 1,948 tests passed. The full sweep killed 3,124 mutations. Nine
  more were added during the follow-up. The final targeted run killed
  all 173 affected mutations. Installed wheel, CLI and browser checks
  passed. Chrome covered keyboard use, private review, consent reset,
  filtering, comparing runs and widths of 375, 1280 and 1360 pixels.
  Reopened 1,119 older and 288 new saved verdicts unchanged after restart.
  Verified 48 report summaries and the two-page study report.

## Five more grant questions

16 December 2026 · Full tier · Based on `6aa4735`.

The generator now adds sum, average, minimum, maximum and grouped counts
when an eligible field is present. These are generated questions with
stable template and input identities. The server rechecks membership,
complete paging and the answer before each job. The local grant tool
menu and both access methods are unchanged. Other sites can use the
questions through ordinary fetch. The ordered answer line is the workspace
default. Grouped grades retain separate factual and format diagnostics.

### Acceptance and review

| Acceptance | Evidence in `tests.test_workspace_calculations.Calculations` |
|---|---|
| Bounded arithmetic, rounding, exact grades and grouped alternate formats | `test_decimal_policy`, `test_numeric_and_group_grading` |
| Safe category selection and question file reconstruction | `test_categories`, `test_no_contact_labels`, `test_invalid_columns_and_inputs` |
| Calendar columns excluded, previous decimal lookups preserved | `test_calendar_columns_are_not_measures`, `test_decimal_lookup_probe` |
| All five prompts on both portals, tool eligibility, no key disclosure, first-page limits | `test_both_grant_tables` |
| Reread after changes, saved set restoration and grouped report scope | `test_reestablish`, `test_scripted_complete_and_restore` |

- Preflight **5 received / 5 reproduced / 0 dropped**. Checked the grouped
  recording contract, canonical question reconstruction, exact numeric
  tolerance, scripted distinct-count fallback and 15-question selection
  limit against the existing solver, comparator, probe and form.
- Security review **2 / 2 / 0**. Reproduced decimal lookups declining and
  contact labels entering grouping candidates. Restricted exact decimal
  parsing in the probe to calculations and automatic grouping to named
  category fields with safe labels and repeated values. Both regressions
  now pass. Independent fresh audit **0 / 0 / 0**.
- Acceptance review **1 / 1 / 0**. A mixed report placed overall eligibility
  under grouped counts. The render test failed before the fix. The grouped
  section now identifies the current run and checked and scheduled counts.
  The sample also exposed calendar quarters selected for sums. Excluding
  calendar columns now selects a spending amount for that table.
- Chrome verified keyboard selection, the 15-question limit, selected-only
  review, mixed selection, reset of consent and aggregate eligibility, and
  widths of 375, 1280 and 1360 pixels with reduced motion. The integrated
  suite passed 1,862 tests and an isolated wheel passed 41 workspace tests.
  The changed mutation run caught 267 of 267. A follow-up on the final
  calculation and reporting code, including two new mutations, brings
  coverage to all 269 affected IDs. The repository-wide mutation sweep
  remains a pre-merge gate.

### Real-model comparison · 16 December 2026

We ran 80 trials with local Gemma 4 E2B and GPT-OSS 20B through the
workspace. Each portal supplied one fresh question set. Each model ran
the same five FY 2025 grant calculations once each under Direct and Guided
with fetch alone and with seven dedicated operations alongside fetch.
DKAN Gemma and CKAN GPT-OSS used fetch alone first. CKAN Gemma and
DKAN GPT-OSS used the additional tools first. Each job allowed 120 portal
requests, 900 seconds and 600,000 tokens. Each trial kept the existing
eight-call limit and 4,096 tokens per reply. Private traces stayed off.

| Calculation | Verified answer | Fetch only | Fetch with tools |
|---|---|---|---|
| Sum | $96,494,500 | 0/8 | 8/8 |
| Average | $477,695.54 | 0/8 | 8/8 |
| Minimum | $13,000 | 0/8 | 8/8 |
| Maximum | $991,500 | 1/8 | 8/8 |
| Grouped counts | 45, 54, 45, 58 | 1/8 | 4/8 |

Counts follow Competitive, Continuation, Cooperative agreement and Formula.
The table above uses scheduled trials. The last column below includes only
the same questions and methods completed under both tool settings.

| Portal | Model | Direct before → after | Guided before → after | Shared completions |
|---|---|---|---|---|
| DKAN | Gemma | 0/5 → 4/5 | 0/5 → 4/5 | 0/7 → 6/7 |
| DKAN | GPT-OSS | 0/5 → 5/5 | 1/5 → 5/5 | 1/10 → 10/10 |
| CKAN | Gemma | 0/5 → 4/5 | 0/5 → 4/5 | 0/6 → 5/6 |
| CKAN | GPT-OSS | 0/5 → 5/5 | 1/5 → 5/5 | 1/9 → 9/9 |

Fetch alone produced 2 correct, 8 wrong, 22 unanswered and 8 interrupted
trials. With tools, 36 were correct, 3 unanswered and 1 interrupted.
On the 32 shared completions, 28 improved, two stayed correct and two
remained unanswered. Recorded tokens fell from 556,181 to 118,758 and
total job time from 511 to 107 seconds. Sent portal requests fell from
107 to 93 including the additional source verification reads.

The first operation requested matched the question in all 40 tool trials.
A verified result reached the next turn in 39. GPT-OSS recovered after
initially refused calls on three DKAN questions. Gemma's guided CKAN
grouped trial exhausted the call limit after eight refused calls. On
guided DKAN, Gemma supplied correct counts in a different format. Its
two Direct grouped responses could not be scored for facts or formatting.
The records omit raw arguments and replies, so a more specific diagnosis
of those failures would need a separate, consented experiment.

All eight saved result digests, admissions, reference fingerprints,
deliveries, tool settings, grades and shared completions were reconciled.
Reopened the four paired reports and checked rerun settings after restart.
These measurements cover one attempt per combination on two installations
of one synthetic dataset. PortalScope supplied the tool menu and scoped
fields. The comparison does not measure unaided API discovery.

## Six-table grant benchmark

**17 December 2026 · Driver Codex.** The original study used a single
202-award table. [Reproduce this extension](../docs/reference.md#six-table-grant-benchmark)
from a checkout. It uses the existing solver, local provider, adapter
guides and native metadata, with its own question and reference.
The original workspace grant tools and historical scores are unchanged.

**Design.** Six synthetic 202-row tables per portal × DKAN and CKAN ×
Gemma 4 E2B and GPT-OSS 20B × Direct and Guided × Auto and Observe ×
three repetitions gave 288 scheduled trials and 989 model requests.
Within each of 144 pairs only initial delivery of the verified native
field note changed. Each condition went first 72 times. Four fresh
contexts ran concurrently, with paired arms sequential. The same JSON
skeleton and at most one additional submission applied throughout.
The second attempt saw the prior tool history and a generic reminder.
It did not receive the first draft or a list of errors.

Each trial read and validated all 202 rows. A model had to request the
scope-aware summary for full evidence credit. The fetch tool exposed
only the selected native amount note. The question now specifies award
identity, year, currency, missing amounts and a complete example group
or explicit absence. This changes the task from the earlier one-table
study. Compare the directions within studies, not their absolute scores.
There was no requirement to give a structured loss for every group.

### All scheduled trials

| Measure | Observe / 144 | Auto / 144 | Auto gains | Auto losses |
|---|---:|---:|---:|---:|
| Full summary first among delivered results | 0 | 144 | 144 | 0 |
| Received full evidence | 97 | 144 | 47 | 0 |
| Both counts correct | 123 | 128 | 19 | 14 |
| Complete citation with evidence | 50 | 74 | 31 | 7 |
| Correct executed recommendation | 48 | 60 | 29 | 17 |
| Complete citation and calculation | 30 | 45 | 26 | 11 |
| Expected JSON shape and operation | 66 | 76 | 32 | 22 |
| Sound explanation | 44 | 47 | 24 | 21 |
| Complete citation, calculation and sound explanation | 15 | 24 | 16 | 7 |

Gains and losses count matched pairs changing verdict in opposite
directions. Unchanged pairs fill the remainder. The combined result
increased in all three repetitions (6 → 7, 4 → 9, 5 → 8 of 48 each).
Ignoring capitalization of operation names alone raised correct calculations
to 50 and 67. Strict evidence and calculation checks passed 24 and 29 on
first submission and 30 and 45 after the second submission opportunity. No matched
no-review arm was run.

| Scope | Trials per arm | Delivered | Citation | Calculation | Sound prose | All three |
|---|---:|---:|---:|---:|---:|---:|
| Gemma | 72 | 28 → 72 | 6 → 28 | 2 → 10 | 6 → 10 | 1 → 2 |
| GPT-OSS | 72 | 69 → 72 | 44 → 46 | 46 → 50 | 38 → 37 | 14 → 22 |
| DKAN | 72 | 50 → 72 | 27 → 39 | 27 → 29 | 23 → 20 | 11 → 10 |
| CKAN | 72 | 47 → 72 | 23 → 35 | 21 → 31 | 21 → 27 | 4 → 14 |
| Direct | 72 | 46 → 72 | 24 → 39 | 20 → 34 | 24 → 25 | 7 → 15 |
| Guided | 72 | 51 → 72 | 26 → 35 | 28 → 26 | 20 → 22 | 8 → 9 |

All arrows are Observe → Auto. GPT-OSS requested metadata in 56 of
72 Observe trials. Gemma requested it in none. Three GPT-OSS Direct
Observe responses were malformed (two CKAN, one DKAN). These stayed in
all denominators. The first interrupted the batch. Resume validated
existing records and ran only outstanding trials. Three preliminary
smoke trials before the retry fix were discarded as a batch.

### Results by fixture

| Scenario | Awards / distinct known amounts | Counts | Complete citation | Sound prose | All three |
|---|---|---:|---:|---:|---:|
| Unique amounts | 202 / 202 | 23 → 22 | 13 → 19 | 8 → 8 | 4 → 5 |
| Three awards share one amount | 202 / 200 | 22 → 19 | 11 → 8 | 7 → 8 | 2 → 1 |
| Groups of two, three and four | 202 / 196 | 22 → 21 | 1 → 0 | 5 → 4 | 0 → 0 |
| Two missing amounts | 202 / 200 | 22 → 19 | 14 → 19 | 9 → 15 | 6 → 10 |
| Two copied award IDs | 200 / 200 | 11 → 24 | 11 → 24 | 5 → 6 | 3 → 5 |
| Other years and currencies | 198 / 196 | 23 → 23 | 0 → 4 | 10 → 6 | 0 → 3 |

Each cell compares 24 attempts per arm. The same two-award gap arises
from a triple, two missing amounts or two pairs after filtering out four
records. The mixed case tested interpretation of a scope-aware result.
The tools already applied the filter.

On the three-group table, 43 of 48 answers gave both counts correctly.
Only one included a complete verified example. In 39 trials the model
had the evidence and both correct counts but returned a null amount.
Eighteen of those still listed IDs. In the mixed case, 36 replies with
full evidence and correct counts also supplied a null amount.

**Independent read.** One AI reviewer saw the case and shuffled prose
in three batches without the model, arm, site or grade labels. The rubric
required a defensible distinct-ID recommendation and the correct cause.
It ignored JSON compliance and missing citations. There were 91 sound,
178 wrong or contradictory, 16 unclear and three unavailable replies.
This single reading cannot establish reviewer agreement. Each synthetic
fixture has one realization. Treat apparent differences as descriptive.

**Decision.** Keep automatic delivery available. It reliably changed
which tool the models used first. Its small overall change in sound
explanations did not hold on both portals. The next comparison should
hold these inputs fixed and test a single linked example selected from
the returned groups, with the rest of the groups still visible. Measure
the explanation independently and keep the original benchmark as control.

### Six-table verification log

- The plan review separated scope, identity, missing amounts and repeat losses.
  SQLite independently confirmed counts and group sizes. A held-out example
  includes zero, a four-way repeat, a missing amount and a copied ID.
  See `Grants.test_oracle`, `test_held_out`, `test_export`, `test_grade`
  and `test_null` in `tests/test_grant_benchmark.py`.
- `test_wire`, `test_note`, `test_delivery`, `test_schedule`, `test_parity`
  and `test_replay` cover portal integrity, matched trials and stale evidence.
  The security review found three issues (3/3/0 received/reproduced/dropped).
  Fixed unsafe ID error reporting, credit after an unfinished retry and
  contradictory query echoes. The fresh audit found two further issues
  (2/2/0). Tightened query-string masking and schema/projection validation.
  All 285 submissions passed the stricter redaction replay without changes.
- The twelve resources and field notes matched before and after the run.
  Original DKAN and CKAN checksums remained unchanged. The six datasets
  remain installed on each local portal. Initial DKAN name collisions
  were resolved by using separate dataset and dictionary IDs.
- Independent acceptance reproduced the scheduled totals, subgroup counts
  and paired changes. Two findings (2/2/0) led to stricter replay checks
  for impossible first-answer credit and a clarification about the second
  submission. The 288 records replayed identically. The final 12 download
  URLs returned the generated DKAN CSV and CKAN JSON records.
- Verification passed 1,959 tests, 3,145 full reverse mutations and 13
  targeted mutations. The installed-wheel smoke test passed. The research
  tools run from a checkout. The aggregate HTML report fit two Letter
  pages, with no table overflow at 375 or 1,280 pixels. No raw replies
  are in the report or exported fixtures.

## Independent API discovery

17 December 2026 · Driver Codex. Freeze a screening run of six cases × two
local portals × five models × three access levels. One fresh trial per cell.
Start with the public dataset identifier and software. No table ID in the
question or tool schema. Keep the same grant question, response contract,
budgets and one review opportunity. Rotate condition order. Separate
route discovery, verified records delivered to the model, complete scope,
citation and calculation. No automatic prose grade. Preflight the native
routes before admitting each model. Use the first failed stage to decide
whether a follow-up should address the portal, guide or scoring.

### Main comparison

Completed 180 scored trials after five excluded pilot trials. A table
counts when its identity or a verified page reached the model. Evidence
requires every in-scope source row or the verified summary. A pass also
requires both correct counts, all IDs for one repeated amount or a correct
claim of no repeats, and an executable distinct-award-ID recommendation
with the correct prediction. It does not grade prose. See the
[protocol and replay commands](../docs/reference.md#independent-api-discovery).

| Access | Trials | Table | Full rows | Summary | Evidence | Passed |
|---|---:|---:|---:|---:|---:|---:|
| Native | 60 | 18 | 1 | 0 | 1 | 0 |
| Guided | 60 | 59 | 27 | 0 | 27 | 9 |
| Optimized | 60 | 60 | 9 | 44 | 44 | 25 |

Table discovery, evidence delivery and final passes for each group follow.
The two portal groups contain 30 trials per condition each. Each model
contributes 12 trials per condition.

| Group | Native | Guided | Optimized |
|---|---:|---:|---:|
| DKAN | 0 / 0 / 0 | 29 / 13 / 4 | 30 / 21 / 11 |
| CKAN | 18 / 1 / 0 | 30 / 14 / 5 | 30 / 23 / 14 |
| Gemma 4 E2B | 0 / 0 / 0 | 11 / 0 / 0 | 12 / 2 / 0 |
| Gemma 4 31B | 0 / 0 / 0 | 12 / 12 / 7 | 12 / 12 / 8 |
| GPT-OSS 20B | 6 / 0 / 0 | 12 / 1 / 0 | 12 / 8 / 0 |
| GPT-OSS 120B | 6 / 0 / 0 | 12 / 2 / 0 | 12 / 10 / 5 |
| Qwen3.8 27B | 6 / 1 / 0 | 12 / 12 / 2 | 12 / 12 / 12 |

**Where agents stopped.** All 240 proposed native DKAN calls fell outside
the supported paths or URL rules. They never reached the portal. On CKAN,
both GPT-OSS models and Qwen found the table in all six native trials each.
Just one native trial delivered every required record and its next model
request timed out. These results depend on the allowed API subset and the
known dataset starting point. They cannot rank portal software.

Guidance added 41 discoveries and 26 complete retrievals in matched cells.
In 19 guided trials the agent received exactly 200 of 202 required rows.
Ten other guided trials delivered every row and ended in a timeout, all
on Qwen. The 120-second deadline applies to one model request. A whole
trial can take longer.

Adding the summary produced 17 gains and zero losses in complete evidence,
and 16 gains and zero losses in passes. The nine optimized trials that
read the entire scope also received the summary. With complete optimized
evidence, 37 of 44 answers got the two counts right, 27 included a correct
citation with both counts and 25 also got the calculation right.
The multi-group and mixed-scope cases each produced just two optimized
passes in ten attempts. The copied-ID case produced six. The generic
review step added one guided and three optimized passes.

These are exploratory comparisons. Each cell has one observation and up
to one correction. Native and guided requests return checked compact
projections. The optimized lookup runs in PortalScope against the verified
snapshot. No native portal aggregate or portal configuration was changed.

### Next-page follow-up

The follow-up repeated the 60 guided tasks with a client-generated
`next` URL after each nonterminal page. The prompt and answer checks
were the same. Agents still had to make the next request. The original
guided trials serve as the baseline. The follow-up ran later and its
four-job batches contained only linked tasks.

| Measure | Guided | With link | Gained | Lost |
|---|---:|---:|---:|---:|
| All required rows | 27 | 26 | 0 | 1 |
| Verified answers | 9 | 7 | 2 | 4 |

The link did not rescue a single incomplete retrieval. DKAN went from
13 complete retrievals to 12 and stayed at four passes. CKAN held at
14 complete retrievals and went from five passes to three. Model
timeouts went from 10 to 11, all on Qwen. Keep the link available for
research. The small difference in passes is inconclusive.

### Qwen scheduling check

Repeat all 12 guided Qwen cells sequentially with the same 120-second
limit per model call. Both schedules retrieved every required row in
12 trials, timed out in 10 and passed two. Both passed one case per
portal. The original four-worker schedule passed the DKAN triple and
CKAN missing amounts. The single-worker run passed both copied-ID cases.
Changing concurrency alone did not improve the total. This comparison
does not separate sampling, load, output length and deadline effects.

**Next focus.** Move to matched multi-model runs in the workspace. Show
the last verified step, what was refused, how much data was delivered
and whether the model finished. Keep a timeout separate from an incorrect
claim. Record limits and concurrency before testing a longer deadline
against a compact answer contract. Carry the six grant tables forward
as regression cases before adding procurement data.

### Verification and limits

- `Access.test_routes`, `test_dkan`, `test_wire`, `test_identity` and
  `test_projection` exercise scope, query construction, response identity
  and cell checks. `test_independence`, `test_solver`, `test_coverage` and
  `test_timing` exercise prompt content, summary access, evidence and replay.
  `test_unicode` and `test_nested_keys` cover large multibyte replies and
  duplicate tool arguments. `test_schedule`, `test_next`, `test_serial`
  and `test_report` cover rotation, links, worker count, comparison
  matching and the export boundary.
- The plan review called out DKAN reference IDs, legacy tool guidance
  and evidence clipping. The security review (3 received, 3 reproduced,
  0 dropped) led to response model checks, stricter CKAN help projection
  and replay guards. The fresh audit (4/4/0) covered delivery timing,
  redaction and runtime validation, duplicate envelope keys and replay
  size limits. Acceptance (3/3/0) covered contradictory outcomes, request
  timing and duplicate nested arguments. The independent link review
  reported no defects in 3,600 generated cases or in reordered pairs.
- The model reply parser was hardened during the screening run. Earlier
  discarded wire envelopes and argument strings cannot be rechecked for
  duplicate keys. All retained records replay with the final grader.
  Conclusions refer to these local model builds, six synthetic inputs,
  constrained endpoints and fixed budgets. No unrestricted browsing or
  independent prose grading was attempted.
- SQLite independently checked all 252 scored trials against the source
  CSVs, including row coverage and passing answers. All 12 portal tables,
  field notes and filtered and unfiltered page checks matched at the end.
  LM Studio returned to its original two idle models. The final export
  reproduced byte for byte for HTML and matched the replayed JSON metrics.
- All 1,974 tests passed. The targeted run caught 24 of 24 mutations and
  the full run caught 3,168 of 3,168. The installed wheel smoke check passed.
  Headless Chrome verified keyboard expansion and no horizontal overflow
  at 375, 1,024 and 1,280 pixels with reduced motion. The combined report
  printed on three Letter pages. Private trial files remain untracked.

## Multi-model discovery workspace

Driver Codex · 17 December 2026. Bring the six-table study into the
authenticated local workspace. Reuse the CLI solver, endpoint constraints
and grader. Launch matched selections of registered models, exact portal
grants, cases and access methods with explicit consent. Group by model,
bound concurrency and deadlines, allow cancellation and leave prior runs
intact. Show live progress, per-cell evidence and failure reasons, matched
reruns, time and request costs. Support offline review of the existing
study through operator-only imports. Export aggregate findings without
replies or addresses. Check the package, browser and offline worker.

### Integrated workflow

The installed package owns the discovery protocol. Original checkout
commands forward to the same implementation. **Discovery** supports
one to five registered models, both local grant portals, six scenarios
and four methods. The launcher optionally opens the historical study.
The worker schedules one model at a time, snapshots settled trials and
shows progress without publishing replies. Reports use fixed terms,
known model labels and counts. Reruns start from a fresh confirmation.

- `Matrix.test_scope`, `test_worker`, `test_stop` and `test_verified` cover
  consent, exact grants, queue ownership, cancellation, live counters,
  scheduling, matched grades and report persistence. `test_import`,
  `test_restore_and_failure`, `test_links` and `test_deadline` cover
  read-only replay, projection integrity, link comparisons and deadlines.
  `test_model_errors` and `test_reopen_usage` exercise provider identity,
  unexpected stops, high cumulative usage and validation before publication.
- The independent plan review identified five areas (5/5/0 received,
  confirmed, dropped). Covered absolute budgets and stop checks,
  loopback-only registration, bounded no-follow archive reads, restart
  validation and explicit routing for the new run kind.
- Security review (3/3/0) reproduced unsupported provider stops and
  large usage totals that could prevent reopening, a provider identity
  failure reported as a portal error and ambiguous GET labels. New trials
  pass projection checks before persistence. Invalid envelopes count as
  malformed provider replies. The fresh audit verified the fixes and
  identified one reporting mismatch (1/1/0). UI and reports now count
  both call and whole-trial deadlines.
- Independent acceptance (3/3/0) found a frozen progress clock, lost
  baseline selection when reopening and incomplete history search.
  Browser checks exercised elapsed time, retained baselines, model
  search, single-cell repeat, stop, completion, filtering, matched
  gains and losses, report preview, save and reopen. At 375, 1,024,
  1,280 and 1,366 pixels Chrome reported no document overflow or errors.
- Both local portals passed all 16 smoke trials across the four access
  methods with two scripted model identities. No new inference results
  were collected. Replayed the 180 original, 60 link and 12 scheduling
  trials from the private archive. A clean installed wheel included all
  ten workspace assets, replayed all three groups and passed the existing
  fixture-based layer 5 and 6 smoke tests.
- Final verification on 18 December 2026 passed 1,984 tests, 167
  targeted reverse mutations and 3,188 full reverse mutations. An earlier
  surviving duplicate-envelope mutation exposed a test that could also
  fail on an unsupported finish reason. The control now accepts a valid
  response and changes only the duplicate key for the negative test.

## Discovery response limits

Driver Codex · 18 December 2026. Repeat Qwen3.8 27B Guided using 8,192
tokens per reply and 240 seconds per model call, then check the value
of the verified summary at both allowances. Keep the 32,768-token model
context, one worker, six cases per portal, grading and six-minute trial
deadline fixed. Use the same local model identifier. Compare all cases
including non-completions. The older serial controls remain read-only
inputs to the analysis.

- `Matrix.test_reply_bounds`, `test_reply_request`, `test_legacy_limit`
  and `test_import` cover exact integers, provider JSON on both turns,
  unchanged call deadline, launch identity, restart validation, export
  wording, historical settings and stable archive links. The original
  180, 60 and 12 trial groups reopened in the installed wheel.
- Independent threat review (1/1/0 received, reproduced, dropped) found
  the existing 12,000-character redacted submission limit can omit a
  trailing answer block. Keep it for comparability and document the
  limitation. Security review (1/1/0) and acceptance (2/2/0, one shared
  finding) reproduced a provider length stop below the requested limit
  and a preview calling planned trials matched. Label the signal without
  assuming its cause, show baseline settings and count actual pairs after
  launch. Fresh audit (0/0/0) verified the fixes and legacy digest.
- Chrome checked the 256–16,384 input bounds, keyboard navigation,
  reduced motion, baseline selection, single-cell repeat, fresh consent,
  length filters and matrix comparison at 375, 1,280 and 1,300 pixels.
  Both portals passed 16 scripted smoke trials. The installed wheel passed
  layers 5 and 6. All 1,987 tests, 42 targeted mutations and 3,195 full
  mutations passed. The model trials ran serially on a shared machine
  while some offline repository checks were active. Times are descriptive.

### Controlled comparisons

| Method | Tokens per reply | Call deadline | DKAN verified | CKAN verified | Length stops | Timeouts | Trial time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Guided, earlier | 4,096 | 120 s | 1/6 | 1/6 | 0 | 10 | 27m 31s |
| Guided, earlier | 4,096 | 240 s | 2/6 | 3/6 | 7 | 0 | 37m 05s |
| Guided | 8,192 | 240 s | 3/6 | 5/6 | 0 | 4 | 40m 12s |
| Optimized | 8,192 | 240 s | 6/6 | 6/6 | 0 | 0 | 13m 57s |
| Optimized | 4,096 | 240 s | 6/6 | 6/6 | 0 | 0 | 13m 35s |

All 36 fresh trials reached complete evidence. At 8,192 tokens Guided
retained five passes and gained DKAN Unique amounts, CKAN Missing amounts
and CKAN Mixed scope. The other four previous length stops became
timeouts. Each of the eight final answers passed on its first submission.
Both new CKAN passes used fewer than 4,096 output tokens across the
entire trial. A single observation in each condition cannot attribute
the change solely to the higher limit or establish a portal ranking.

For the follow-up, offer the existing PortalScope summary after table
discovery. Repeat all 12 Optimized cases at 8,192 and again at 4,096.
Both runs had 12 verified first submissions, including a correctly
formatted response in each. Qwen received the verified summary in 24/24
and still requested pages in 23/24. At 4,096 tokens the summary condition
used 39 agent GETs and 45 model calls, compared with 46 and 50 in Guided.
The operation was computed from verified local rows by PortalScope.
No native portal feature was installed. Prose remains ungraded.

Reopened the three new saved reports in the browser and matched their
HTML downloads to the stored projections. Keep 4,096 as the default.
Shift to the planned procurement domain and test whether a reusable
aggregation operation handles amendments without assuming one row per
contract. Include a held-out case and repeat observations before
generalizing from this grant-specific summary.

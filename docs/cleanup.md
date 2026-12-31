# PortalScope cleanup and deletion plan

[Roadmap](../ROADMAP.md) · [Current checkpoint](../PLAN.md#current-checkpoint) · [Review rules](../REVIEWERS.md)

**Original planning baseline · 31 December 2026.** See the [dependency register](cleanup-dependencies.md), [preserved findings](experiment-findings.md) and [cleanup record](../phases/verified-core.md) for progress. A capability needs a named operator task, an evidence or safety obligation, or a time-limited compatibility reason to stay. Otherwise schedule its removal. Being useful in an experiment is sufficient reason to preserve the finding.

## Baselines

Use the published 0.13.0 commit `9f66f2c` as the compatibility baseline. The roadmap merge `2d573e29` changes only documentation. The local 1A candidate is a separate comparison point. Pin the draft, local tip and proposed replacement individually before execution.

| Measured surface | Public base | Local 1A candidate |
|---|---:|---:|
| Root commands, including workspace | 14 | 14 |
| Workspace operations, including worker | 54 | 57 |
| Tracked paths under src | 217 | 235 |
| Within src, workspace / offline Observatory | 72 / 31 | 85 / 31 |
| Tracked tools / tests | 218 / 216 | 219 / 227 |
| Tracked docs / phases | 52 / 167 | 55 / 184 |

Counts come from the parsers and tracked trees. They measure surface area, not usage. Workspace and offline files are subsets of src. Recheck the built wheel and source distribution independently. Do not add together different units.

## 1B · Inventory and preservation

Fable owns the inventory. Astra traces integration and reproduces the baseline. Opus challenges hidden dependencies. No runtime edits during inventory.

Use the tables below as the starting decisions. For each removal, record the operator job, public or unreleased status, known callers and unknown external use, input and output versions, files, shared checks, retained test, replacement or **none**, owner, target release and rollback commit. Count an unknown published consumer as a compatibility obligation. Document any exception with a reason and expiry.

Trace each entry through help, capabilities, CLI parsing, API actions, UI routes, worker, saved plans, repeat, import, approval, storage, rendering, tests, documentation and packaging. Include secondary flags, templates, browser links, skill instructions and scripts. A hidden route still counts as shipped.

### Decision rules

- **Delete** the implementation if the only consumer is an obsolete study or duplicate interface. Remove its imports, data and packaging together. Do not build a plugin system to keep it.
- **Keep** a distinct operator task, shared check or supported read path. Name a test proving it is still needed. A filename alone never establishes ownership.
- **Consolidate** only if two paths produce equivalent evidence and preserve limits, grants and failure behavior. If they differ, state which task would be lost before deciding.
- **Preserve** original experiment provenance in place. If Git does not contain a required artifact, confirm a permitted durable copy exists before retiring the local source. Never put private records in public history.

### Root command disposition

| Action | Commands | Reason |
|---|---|---|
| Keep | `workspace` `serve` | Headless operation and optional interactive client. |
| Keep file workflows | `check` `questions` `tasks` `access` `compare` | Preserve standalone automation. Check actual arguments and output shape before claiming equivalence with workspace operations. |
| Consolidate | `observe` `trace` | Retain offline inspection and safe rendering. Remove bespoke presentation paths. Preserve the existing entry points until parity is demonstrated. |
| Sunset | `recover-format` `recover-grants` `agent-paths` `aggregates` | Retire grant-specific execution. Generic evidence of retries, calculations and source support survives. |
| Sunset | `suggest` | Remove specialized draft generation from diagnostics. Preserve observed readiness findings. No automatic replacement. |

### Workspace operation disposition

Each of the 57 candidate operations appears once. **Keep** protects a user task. **Consolidate** targets duplicate implementation where equivalent behavior already exists. **Sunset** removes the public execution path under the release policy. **Exclude** keeps an unreleased addition out of the next candidate.

| Action | Operations | Decision |
|---|---|---|
| Keep · primary | `capabilities` `scan` `questions` `build` `import` `grade` `trials` `watch` `show` `list` `stop` `repeat` `compare` `regression` `report` | Lead the operator guide with this path. Preserve approval previews, cancellation and headless use. |
| Keep · support | `guide` `skill` `review` `find-source` `worker` | Operator instructions, human grading, supplied candidate selection and job execution. Remove fixture-specific examples from these paths. |
| Keep · storage | `edit` `remove` `saved-report` `delete-report` | Maintain labels, access to old output and explicit owner-controlled cleanup. Preserve confirmations. |
| Keep · automation | `save-evaluation` `evaluations` `evaluate` `rebaseline` `retire-evaluation` | Reusable configurations and safe upgrade. Remove duplicate setup screens. Preserve separation between series. |
| Consolidate · configuration | `configure` `plan` `run` `export` `example` | Keep one recipe validator and permission path. Here export means a study recipe. Never reinterpret it as a report. Remove obsolete presets. |
| Consolidate · controls | `variation` `intervention` `decision` `plan-comparison` `planned-decision` | Keep the distinct calculations, coverage requirements and authorization. Remove duplicate orchestration and decision layouts. Retire a verb only after equivalent invocation and result checks. |
| Consolidate · suitability | `suitability` `profiles` `save-profile` `delete-profile` | Keep reusable requirements only where used by repeatable checks. Otherwise sunset profile creation and retain safe access and removal of stored profiles. |
| Sunset · grant research | `discover` `claims` `guidance` `grant-case` `compare-three` | Registered grant workflows. Preserve reusable source, guidance, claim and repeat evidence. No equivalent generic discovery command exists today. |
| Sunset · ledgers | `procurement` `payments` | Remove study launch, registered ledgers, inspection variants and fixed-model menus. |
| Sunset · study outputs | `impact` `optimize` `performance` | Retire specialized title blocks, proposal routing and profile-to-trial joins. Keep underlying observations and reproducible generic checks. |
| Sunset · bundled demo | `starter` | Remove the hardwired study path after retaining an offline installation check and preserving the frozen first-use protocol at its original version. |
| Exclude · candidate only | `metadata-plan` `summary-plan` `search-check` | Omit the proposed description workflow, annual publication design and separate two-phrase workflow. Preserve fixed-search assertions as tests. |

Based on the proposed cuts, the eventual target is **9 active root commands and 43 active workspace operations**, down from 14 and 57. These are planning estimates, not release criteria. That removes 5 published root commands, 11 published workspace operations and 3 proposed additions. Further consolidation requires proof of equivalence. The 15 primary operations describe the introductory workflow, not a claim that 42 operations disappeared. Count compatibility stubs separately.

### Preserve a lesson before deleting a study

Record each distinct finding once. Include the question, finding, negative or conflicting result, limits, source revision and path, original denominator where measured, smallest neutral regression case and remaining uncertainty. Check the reference resolves. Private studies stay in their original private history. Do not assume a release tag contains later experiments. For public material preserve reviewed links to immutable revisions. No private paths or transcripts in public notes.

| Source family | Lesson to preserve | Neutral control |
|---|---|---|
| Grant duplicates and citations | Counts, methods and supporting rows are separate claims. | Two identifiers share a value. A correct number with an unrelated example fails support. |
| Procurement, payments and inspections | A plausible number from the wrong table cannot verify the answer. | Two similar tables have equal counts but different entities or periods. |
| Pagination and guidance | A total, a page, a preview and a model request can contain different evidence. | A scripted first page returns 10 of 137. It supports the reported total and leaves distinct count unresolved. |
| Catalogue titles and metadata | A blocked query, an empty response and source selection have different owners. | Reuse a rejected proposal across paths. Count unique proposals and affected paths separately. |
| Annual summary and access studies | Scope, revision and missing periods can overturn an apparent improvement. | A missing month is unknown. A complete zero is a different observation. |
| Recovery and formatting | Assistance can change success and cost without improving the initial answer. | Preserve first response, retry, missing attempt, factual grade and formatting grade separately. |

### Findings already worth keeping

These are local, bounded results. Preserve the exact evidence at public revision `9f66f2c` even when pruning the original walkthroughs.

- [Distinct counts](gemma-distinct-count.md) rose from 1/16 to 16/16 with an optional tool on that fixture. Preserve a control distinguishing rows from distinct entities. This does not establish that an ordinary portal provides the tool.
- [Pagination guidance](grant-pagination.md) helped beyond the first page but hurt on the first page. Net gain was two correct answers in 144 attempts at 72 extra calls. Keep both positions and the cost in the record.
- [Format repair](format-recovery.md) corrected 23 eligible formatting failures without changing counts or making new portal requests. Preserve separate factual and format grades.
- [Catalogue summaries](../phases/catalogue-payments.md) produced 55/64 correct final JSON answers versus 50/64 for links alone. Keep the original question and distinguish the initial answer from recovery.

## 1C · Protect the evidence

Before cutting a writer, freeze synthetic old-format examples with that writer. Characterize kept CLI arguments, JSON and JSONL shapes, exit codes, approval scope, privacy, ordering, grades and comparable cohorts on the public build. Test the candidate separately. Use a small blind sample checked by a non-author. Log disagreements. Do not derive expected labels from the grader under test.

Document how current records express start, actor, call, dispatch, response, rows retained, next request written, reply, answer, grade and stop. Identify fields unavailable in older runs. A write followed by a provider error proves neither receipt nor use. A blank trace is not zero calls. A supplied table is not independent discovery. Preserve failures, truncated recordings and scripted refusals. This is a mapping and test exercise only.

## 1D · Reduce the release candidate

Start on the latest reviewed public base. Account for each candidate change as retained, omitted or split. Retain ordinary selection, resource coverage, safe storage, request protections and generic evidence fixes only with a reproducing test. Keep the underlying checks when a proposed UI is omitted. Leave the three candidate-only operations and their dedicated pages, report branches and assets out. Do not expand specialist Discovery or add another report layout. Keep a single integration path. Mark the earlier draft superseded only when authorized.

Retest the exact trimmed revision on disposable DKAN and CKAN installations. Include the pending guided retest, independent agent workflow and fresh operator checks. Record human acceptance separately. Recheck the installed artifact and full mutation set. Old results cannot certify this candidate.

### Compatibility policy

1. **Unshipped** — omit immediately from the proposed merge after preserving the finding. Verify no documented consumer is being broken.
2. **Published** — announce the affected command, flag, recipe or action in one owner-approved release while it still works. Name the removal release and replacement or explicitly state none. Keep normal machine output stable. Check scripts that parse stderr too.
3. **Removal** — in the next designated release remove execution. A minimal refusal for one release returns a tested nonzero exit with migration text on stderr and no success payload. API and plan requests fail through their existing error contracts before any write, grant, contact or job. Never silently ignore a flag or redirect to a different experiment.
4. **Expiry** — delete refusal-only stubs in the following release. Record a named owner and version for each. If no version is agreed, the removal is blocked. Never count a warning or a hidden control as deletion.

Previously supported results remain readable offline, with their original uncertainty. Prefer the existing generic reader. Retain only the minimum schema-specific validation required. Old plans cannot grant authority or restart retired work. Unknown versions fail explicitly without altering originals. Never delete or rewrite user workspaces, evidence or research history in a cleanup batch.

## Deletion batches

**1E · One reversible change per dependency group.** The rows below are independent where their dependencies permit. Prioritize unshipped cuts, obsolete material and duplication affecting the ordinary workflow. Continue published retirements on the release calendar. Use the release policy for public interfaces. Capture the old example, isolate the reader and exercise shared protections before removing the writer. In the same change strip registration, help, capabilities, options, dispatch, launch and retry paths, permissions used only by the retired action, UI, templates, assets and stale tests. Keep cross-cutting protections and mutation coverage. Do not create a second supported product under an archive directory.

| Order | Remove from the maintained product | Check before closing |
|---|---|---|
| E1 · Grants | Four grant research root commands, five grant operations, registered-case discovery, forced field aliases, grant-only evidence modes, special recovery prompts and launch examples. Inspect `aggregates.py`, `tasks/shown.py`, `discovery/`, `workspace/claims.py` and `grant_*` for shared logic first. | A non-grant table with coincidentally familiar column names behaves identically after renaming. Generic calculations, manual review, guidance visibility, source support and MCP still work where supported. |
| E2 · Ledgers | Remove procurement, payments and inspection execution, registered ledgers, study defaults, fixture JSON, model menus, scope guides and trial switches. Trace `payment_*`, `procurement*`, `inspections.py`, `studies.py` and `experiments.py`. | Unrelated tables can still be selected, read and graded. Old reports open. A retired recipe fails even through import, repeat, worker and saved evaluation paths. |
| E3 · Experiment controls | Remove fixture-only branches behind `--evidence`, `--aggregates` and the two scope guides. Require a current general task for fixed pages, running extrema, minimal count and page or count guidance variants. Retire the rest, specialized optimization, title and suitability joins, draft generation and the bundled starter workflow. | Ordinary fetch, guided and connected trials retain the same permissions and semantics. Keep neutral tests for partial pages and count reliability. Generic help and templates advertise only supported combinations. |
| E4 · Observatory and reports | Remove hardwired maximum, minimum, zero and grant stories, demo routes and corresponding CSS/JS. Remove Reports and Tools as primary destinations once retained controls have a home. Collapse duplicate planning screens, report-specific advice and comparison layouts. Keep a run-level export and access to old saved reports. | Launch and stop use the same checks as the CLI. Keep existing inspection, saved configurations, comparison and offline access. Preserve the evidence needed for a one-page finding without building a reporting hub. Verify keyboard, narrow and reduced-motion paths. A deep link cannot start a retired job. No replacement visualization yet. |
| E5 · Repository residue | Cut one-off generators, captures, score panels, historical launchers, duplicate sample assets and tests specific only to removed behavior. Review `tools/cms_*`, `catalogue_*`, `procurement_*`, `grant_*` and similar families by callers. Condense superseded phase narratives and duplicated README, guide, skill and reference instructions into a short operating path and findings index. | Preserve licenses, decision provenance, live links, reproducible checks and release records. Verify CI, build, fixtures, wheel checks, test imports and mutation inputs. Remove stale package-data rules. A prefix is a review lead, never a deletion pattern. |

Inspect `workspace/api.py` and `studies.py` before removing modules. They import specialist code directly. Also check `server.py`, `management.py`, `terminal.py`, `compact.py`, `reports.py`, `engine.py`, `pyproject.toml` and the installed operator skill. Keep safety checks even if their only original test was a specialist experiment. Test with the targeted modules absent. A removed module still required at import time blocks that cut.

### Evidence required for each change

Record the base and tested tip, expected and actual reductions, surviving callers, approved sunset, old-file sample, checks, owner and rollback. Count active public commands, executable API actions, options, shipped assets, runtime modules, research tools and maintained documentation separately. Compare the installed file list and sizes with the previous build. List removals, stubs and moved code separately. Retain or increase coverage of shared behavior. A smaller test count alone is never a win.

If an old record changes meaning, a denial becomes a success, a private field escapes, or a generic result changes unexpectedly, stop that batch. Revert its commit on the integration branch, preserve the failing example and isolate the dependency. Continue independent work. Do not reset repository history or restore retired authority to read a record.

## Exit checks

**1F decides whether the retained product is ready for development.** Use this checklist in the existing phase record. At the [readiness review](../ROADMAP.md#the-readiness-decision), Astra brings results for the exact revision, Fable checks the operator workflow and Opus assesses exclusions, measurement and safeguards. Apply [risk-based review](../AGENTS.md#development-workflow) to each affected boundary. Record pending human acceptance separately.

- [ ] Classify every public entry point. Remove the excluded candidate additions. Finish the safe cuts within the agreed scope. Show actual removed code, assets and interfaces separately from hidden, frozen and retained items. Record the reason and owner for each change of scope.
- [ ] Preserve a verified reference, limitations and a neutral control or explicit reason for each removed study. No private research data in the distribution.
- [ ] Install a clean artifact and upgrade a disposable copy of 0.13.0 data. Check exit codes, JSON and JSONL, old records, offline exports, and continued operation of published commands still under notice. No regrading, altered originals, implied permissions or unexpected network activity.
- [ ] On disposable DKAN and CKAN fixtures, a fresh operator using a short quickstart can run a headless check, trial, repeat, comparison and export without study-specific instructions. Confirm regression behavior, cancellation and consent. Inspect retained results in the existing Observatory and reopen them offline. Verify the reverse CLI handoff and neutral controls, including missing evidence.
- [ ] Run the applicable full suites with and without the validation extra, mutation checks, installed package and asset checks, operator tests and documentation checks on the trimmed revision. Resolve safety, compatibility, privacy and misleading-evidence defects. Record human checks truthfully.
- [ ] The owner accepts the retained scope and the outstanding retirement schedule. Every outstanding execution cut is now solely a published compatibility obligation with a named owner, notice release, removal release and migration guidance. Freeze it except for safety and compatibility fixes. Unclassified or unfinished internal cuts keep 1F open until resolved under the roadmap decision rules.

### Complete each published retirement

After 1F, Astra tracks the remaining published retirements alongside authorized development. Approval to develop does not authorize a release. Continue the [compatibility policy](#compatibility-policy) and repeat applicable checks on the exact release artifact. Never retire execution before upgrade verification.

- Before removal, test old synthetic records and active automation against the notice release. Keep the command usable through that release. Preserve documented migration paths.
- At removal, confirm the writer, job, recipe, retry, UI and permission paths are gone. Unsupported requests fail before side effects. Read supported evidence offline. A refusal stub counts as compatibility code.
- At expiry, verify the stub and obsolete assets are absent from the installed package. Close each item only after checking the supplied old files and new artifact. Report any variance from the 9/43 projection.

Reject new dataset-specific production logic. Apply the [product inclusion test](../INTENT.md#priority-rule) before expanding the surface.

## Planning review

Astra checked both command inventories and the tracked file counts. Claude Fable 5.2 and Claude Opus 5.6 independently ranked the cuts and challenged the proposed sequence in a second round. They reviewed screened technical summaries only, without repository access, datasets or transcripts. Both recommended excluding unshipped proposals, freezing old-format examples before writer removal and verifying the installed artifact. Fable called for expiring refusal handlers. Opus added an upgrade test on existing data.

Astra retained interactive launch and stop under the same permission checks as the CLI, and rejected an arbitrary 15-command parser cap. The operator workflow needs cancellation, access to old records and unattended repeat checks. These functions count even when they are absent from the main menu. The counts above are proposed outcomes for audit, not approved breaking changes. No acceptance test or deletion is claimed by this review.

### Verification roadmap review

Claude Fable 5.2 and Claude Opus 5.6 independently proposed revisions and then reviewed the roadmap draft. Both recommended separating published retirement timing from readiness, keeping 1F open for unresolved cuts, and declaring comparison rules in advance. Astra retained the cleanup-first checkpoint, moved minimal comparison and the shareable finding into 2A and made live observation conditional. The owner replaced the calendar checkpoint with a readiness decision. It cannot waive safety or evidence checks. These were static reviews of screened planning material. No user preference or release acceptance is implied.

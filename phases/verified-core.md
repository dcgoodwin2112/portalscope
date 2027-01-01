# Verified core · Cleanup record

Started 31 December 2026. Readiness and the owner's scope decision govern the next phase. Base 37665fde, identical product tree to published 0.13.0 at 9f66f2c. [Cleanup plan](../docs/cleanup.md) · [Caller inventory](../docs/cleanup-dependencies.md) · [Preserved findings](../docs/experiment-findings.md).

**Current status.** The owner accepted the [retained scope](#scope-review) at `c826ed4`. The [direct removal](#direct-removal) supersedes the earlier compatibility proposal.

## Scope and ownership

Astra integrates a local candidate. Independent Codex sessions traced callers, preserved evidence and rehearsed reversible developer-tool cuts. Claude Fable 5.2 reviewed the preservation plan and controls. Claude Opus 5.6 reviewed compatibility, failure modes and attribution. Both reviewed screened material without repository access. Treat installed artifacts, shared behavior and grading as separate review boundaries. No permission, network, model or grading change is planned. Keep draft PR 72 on hold. Do not pass an unreleased workspace to a released binary. Opening an active record can mark it interrupted.

## What stays observable

| Question | Evidence in 0.13.0 | Limit |
|---|---|---|
| Who started what? | Workspace record settings and state, source question set, trial number, condition and attempt in journey.asked | A supplied table and scripted run do not demonstrate model discovery. Missing provenance remains unknown. |
| What was attempted? | journey._call records tool, call, turn, state and request references. Join to the request log by seq and inspect sent, status and truncation. | A proposed call need not reach a server. A missing log does not mean zero calls. |
| What came back? | journey.ran records data and errors. Page, target and field tracking depend on method and recording version. Check shown and chars separately. | A total is not a complete page. A prepared result alone cannot prove receipt or understanding. |
| What came next? | Check the later request or trace only if present. A recorded write followed by a provider error is still a failed attempt. | Do not reconstruct missing prompts, chain of thought, rows or unrecorded actions. |
| What was concluded? | Link task trials, journeys and grade by trial identifier. Preserve original reason, stop, coverage and any later correction. Review evidence is reported separately. | Absent grade, refusal, wrong answer and malformed response have different meanings. Check period and source even for a correct number. |

Both reviewers independently classified five small cases before seeing each other's answers. Both withheld distinct counts on partial pages, consumption after a provider error, grades and call counts for missing evidence, support from the wrong period and first-pass formatting success after repair. A claim in a response is not independent proof of a duplicate. This is a review of interpretation, not empirical accuracy.

## Pre-cut verification

The published code passed 2,724 tests with validation. Each installed scripted DKAN and CKAN workflow exercised preview, study, repeat, comparison, completion, evaluation and offline export. A background shell ignored the worker interrupt on the first attempt. A foreground rerun passed both. The first upgrade rehearsal used two independent 0.13.0 installations to check the harness. Acceptance requires the actual candidate against the published writer.

- Freeze published option names from installed help, workspace protocol, recipes, imports, grading and error semantics in tests/test_compatibility.py. Preserve the distinction between missing calls and an empty recorded list. Existing tests for interrupted results, tampering, changed approvals and replay remain required.
- Build each tree separately. Run tools/wheel_workspace_check.py with the candidate bin directory alone and again with the old bin directory as second argument. The second run uses the old writer, stops the fixture and worker, then reads a disposable copy using the candidate. Check selected JSON records, saved exports and file contents. This does not certify arbitrary migrations, uninterrupted execution or external consumers.
- Verify source and package membership separately. Keep the two source-transfer JSON controls, assets, original report readers, task approvals and offline paths. No removal credit for unmerged features or hidden menu items.

## Initial candidate disposition

Use public main as the starting point. Exclude the three unshipped operations and their pages, draft-only search links, description completeness flags, specialized delivery instrumentation, grant comparisons, extra report branches and layouts. Do not backport the grant workflow. Keep published selection receipts, access limits, generic coverage and deletion guards. The unmerged question coverage and next-step presentation changes remain separate pending a demonstrated general gap. Retain historical measurements from their original revision.

The initial proposal to maintain all 16 paths through a notice period was superseded by the owner’s early-development decision. Old studies, licensed inputs and supported readers remain available. Roll back any failed group by reverting just that commit and rerun its compatibility controls. No integration with main, release or human acceptance is implied.

## Pre-retirement results and rollback

**Narrow. Keep 1F open.** Tested application and test sources at `867afe6`. Documentation cleanup at `621171c` reproduced every file in both distributions. Changes below are local. Revert the named group if its retained task breaks, then rerun the contract and upgrade checks against its parent.

| Group | Retired or changed | What still works |
|---|---|---|
| 1B–1C · `10c2b90`, `0b4997c`, `17ba041`, `867afe6` | Audited 14 root commands, 54 workspace operations and three draft additions. Froze 68 help surfaces, advertised protocol versions, invalid requests, old records and missing-call semantics. | Keep both installed names and every published operation. Recheck each writer and any companion flag before retirement. |
| 1D · `4df9c2e` | CKAN reports that the adapter could not verify a description. | The legacy failure and `description=none` remain compatible. They do not establish that the publisher lacks a description. Other adapters retain their findings. |
| 1E1 · `a303573` | Newly generated ordinary aggregate questions use the first eligible fields in source order. Review newly generated questions before comparing with old sets. | Registered cases require an exact platform, origin and table match. Renaming ordinary fields, swapping platforms and changing the site or resource are controls. Reuse saved questions for a matched repeat. |
| 1E5 · `4498365`, `d5d9ca9` | Removed `grant_boundary_analysis`, `grant_pagination_analysis`, `grant_retention` and `catalogue_calibration` from tools, 243 Python lines, ten dedicated tests and 31 dedicated mutations. | The [findings](../docs/experiment-findings.md), shared controls, original calibration digest and historical commands remain accessible. Five local evidence directories matched their original checksums across 11,642 files. |
| 1E5 · `ff4c2df`, `f5d673c`, `621171c` | Shortened the README from 1,009 to 166 lines. Removed three presenter artifacts and five superseded planning histories. | Verified all 883 tracked files in a local source archive of v0.13.0, the public tag and five public pages, incoming heading targets and 280 relative links within the originals. The [index](../docs/experiment-findings.md#historical-plans-and-study-records) includes offline recovery. |

From `37665fd` to `621171c`, tracked tools went from 218 to 214, test paths from 216 to 217, docs from 53 to 52 and phases from 167 to 163. The 217 application files remain, with six Python modules changed and no asset or command removed. The checked wheels went from 971,009 to 954,160 bytes. Uncompressed application content grew by 778 bytes. README metadata explains much of the wheel difference. No saving is attributed to omitted draft work.

### Checks and their limits

- Repeated both suites on the consolidated tree at `eec1d5a`. All 2,719 tests passed with validation. The bare run discovered the same suite with 12 optional skips. The baseline had 2,724 tests. Ten removed checks belonged only to removed helpers and five were added. The CLI and compatibility subset passed 73 checks after the historical link edits.
- The full sweep on the application code at `a303573` detected 5,685/5,685 reversals. Of those, 5,678 are unchanged and seven are new. Matched each ID to the registry. The four reversals affected by the final test refinements also failed as intended in a separate run. No subsequent runtime or mutation changes. Rerun on the integrated head before merging.
- Compared the installed package with the checkout and source distribution. All 403 source distribution files and 223 wheel files matched across the history cut. Installed workspace, MCP, task and protocol exercises passed. With both disposable portal fixtures and workers stopped, seven queries per platform reproduced the released writer's results and saved file hashes on copies.
- A separate Codex operator using the released CLI on disposable fixtures found three questions and one refused candidate per portal. Each scripted baseline and repeat passed 4/4 with four matched attempts, no gains or losses and zero model requests. Both scans finished with incomplete coverage. Reported item gaps still matter when check totals show no untested checks.
- On the candidate, automated browser checks covered the CLI handoff, keyboard inspection, report reopening and return to the CLI at desktop DKAN and narrow CKAN widths with reduced motion. These checks do not establish human usability, a real model effect or acceptance on provisioned installations.
- The [archived reports](0.11-validation.md#archived-research) required the exact earlier source. Replayed 24 reports and verification and reporting for two closeouts. In an isolated temporary directory with only 17,607 traced inputs, all 28 outputs matched by SHA-256 with network, writes and child processes blocked during reporting. The later checkout refused the column study as expected. This does not certify independent backup or arbitrary lab recovery.

### Previous recommendation

Astra originally recommended a staged deprecation cycle. The owner chose direct removal. Fable and Opus reviewed screened constraints and changes, including preserving the original calibration digest, offline recovery and the historical link checks. Both supported the bounded documentation cut. They did not approve a release.

Before changing navigation, identify a tested home for every retained action. Keep the archived CMS and catalogue dependencies under the [recovery conditions](../docs/cleanup-dependencies.md#disposition-after-rehearsal). Leave the draft and active stores untouched. No new development, publisher deployment or publication follows from these checks.

## Direct removal

The owner confirmed that the development project has no users and accepts breaking changes. No calendar or transition releases. Use [supported commands](../docs/reference.md#changes-to-supported-commands) and the [original caller map](../docs/cleanup-dependencies.md) together.

- **Entry points.** Removed five root commands and eleven workspace operations. Both installed names expose nine root commands and 43 workspace operations. No aliases or refusal handlers replace the retired commands. Removed the five Discovery overrides on repeat. The protocol envelope identifiers remain unchanged. Determine supported tasks from capabilities, never from the envelope version.
- **Enforcement.** Removed registrations, action keys, owner permissions, retired job entry points and proposal steps. Study validation checks every operation before resolving grants. A local CLI plan is checked before output creation, owner attachment or workspace initialization. Named evaluations require a finished agent run. Workers host the retained actions. No persistent execution queue exists. Opening an active record can still mark it interrupted, so test only copies.
- **Evidence.** Saved discovery and procurement runs support inspection, comparisons and reports. They cannot be exported as new recipes, repeated or saved as agent baselines. An archive contains no new authority. Existing incomplete recordings retain their limits. Reuse only the matching version for an original experiment.
- **What remains.** Keep discovery and payment readers for restoration and comparison. The payment grouping and procurement checks still serve existing agent tasks. The claim grader is also used by journey verification. Keep shared paths for offline trace projection and research tools. Experimental trial flags, dormant file helpers, offline viewer stories and report navigation are separate cleanup work. The historical CMS replay still needs its recorded source and local inputs.
- **Review.** Fable 5.2 and Opus 5.6 reviewed the plan and screened implementation excerpts independently without access to private artifacts. They supported local integration and raised questions about stale plans, old settings, capabilities, hidden launch paths and saved repeats. Follow-up tests cover the whole recipe, unsupported baseline fields, filtering of archived settings, explicit worker permissions, and both archived kinds. Manual review still requires explicit private access. The browser tests check unknown actions and archived histories. Neither review authorizes publication.

### Direct removal checks

Code and tests at `c7e98f6`, based on `dfc4a50`. These changes share parser, action, fixture, documentation and regression contracts. Revert the single integration commit on a separate branch to recover the old interface. Leave saved records and both 1A builds alone.

| Check | Observed result |
|---|---|
| Surface | Removed three workspace Python modules and three JavaScript assets. The application shrank by 3,215 lines net. Uncompressed packaged source fell from 3,091,890 to 2,858,733 bytes. The local wheel fell from 954,160 to 882,073 bytes. |
| Package | Rebuilt after two late browser edits. The 211 application files matched the checkout, installed wheel and source distribution. Both entry points rejected all 16 names without creating a store or output. This development wheel still uses the 0.13.0 version string. Give any future release a distinct version. |
| Tests | 2,700 with validation. The same suite passed with 12 optional skips in the bare environment. The new CLI tests opened synthetic saved discovery and procurement records, checked reports and rejected repeat, export and evaluation creation without altering the originals. |
| Reverse mutations | All 5,629 caught. Verified each ID. Retired 63 checks for deleted branches, retargeted 54, added seven and preserved 5,568 unchanged. The first snapshot preceded two extra archive tests and the last browser edits. The final snapshot caught all eight additional or affected reversals including the full-suite reversal. |
| Installed workflow | Both DKAN and CKAN scripted runs, worker attachment, MCP, task and protocol checks passed. Read disposable copies from 0.13.0 after shutdown without changing content. Repeated the 0.12.0 publisher upgrade checks on both fixtures. |
| Browser | Automated checks covered the empty store, retained tasks, archive comparisons, keyboard trial inspection, saving and offline reopening. Repeated the installed handoff at 1,280 pixels on DKAN and 375 pixels on CKAN with reduced motion. |
| Independent operator | A fresh Codex session used the first rebuilt candidate on disposable fixtures. It observed 4/5 and 5/5 sampled datasets respectively, incomplete scans and one refused question candidate per portal. All four scripted attempts paired on each portal with no gains or losses. The operator reopened both reports after shutdown. No real model, public site or human acceptance. |

## Scope review

**Recommendation.** Accept the smaller interface and retain [these four boundaries](../docs/cleanup-dependencies.md#retained-boundaries) for the next milestone. The owner accepted this scope at `c826ed4` on 31 December 2026. The scripted checks establish that an operator can inspect, repeat and compare a known task. They do not establish a benefit for a model, explain an agent's reasoning or measure human usability.

### What changed since 7f2f39b

| Local commit | Intent and result |
|---|---|
| `a2ea5cc` | Removed eight study options and seven demo options. Removed dormant launch implementations, fixed walkthroughs and uncalled grant-specific prose grading. Kept historical evidence and the ordinary grader. Runs, Journey and Compare replace the six primary destinations. |
| `44dc61e` | Removed three obsolete checkout launchers, kept shared checks in two modules and moved three research readers out of the package. Removed the unused catalogue sample. Added the call-to-request join to the CLI guide and help. |
| `b383851` | Separated read-only assessment from trial setup. Preserved previous pins, rejected retired starts early and displayed planned versus recorded attempts, including missing questions. |

Roll back in reverse dependency order on a separate branch if necessary. Use a copy of the original store with the matching writer. Keep the newer data separate. Recover study implementations from [0.13.0](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md) and [the findings index](../docs/experiment-findings.md). No store migration, private research or model download is part of this cut.

| Measure | Before | After |
|---|---:|---:|
| Root commands / workspace operations | 9 / 43 | 9 / 43 |
| Registered workspace API actions | 39 | 39 |
| Application files / Python modules | 211 / 132 | 180 / 118 |
| JavaScript / CSS / HTML files | 19 / 10 / 5 | 12 / 4 / 2 |
| Tools / test paths | 214 / 216 | 216 / 209 |
| Uncompressed application bytes | 2,858,733 | 2,381,084 |
| Development wheel bytes | 882,073 | 754,380 |

Application source shrank by 6,646 lines net, including the three moves. The checkout has two more tool files because a move out of the package is different from deletion. The earlier batch removed 16 commands and five repeat options. This batch removes 15 more options. It adds no commands or browser launch actions. The earlier batch reduced registered API actions from 49 to 39.

### Independent checks and fixes

Astra integrated the candidate. Separate Codex sessions worked on the offline viewer, browser navigation, orphan modules and procurement cut. Fable 5.2 and Opus 5.6 independently reviewed selected technical descriptions and code excerpts. Their reviews were static. Local tests and operator sessions supplied the execution evidence.

- Both reviewers flagged approval drift. The old preview contains two inactive defaults and the named pin contains three. Golden hashes matched. A separate check matched 144 combinations of serialized settings against the old writer, including omitted and explicit booleans. These are serialization checks, including combinations that are invalid for launch.
- A fresh review reproduced broken regression actions for archived named evaluations. A launch guard also blocked offline decisions. The fix uses the original settings for offline checks and applies the guard before current setup. A synthetic prior-build named study with a model double reproduced its regression verdict, fingerprint, methods, pairwise comparison, saved and regenerated reports. Six attempts to reuse retired settings failed. The reviewer who reproduced the issue independently rechecked offline assessment and refused launches. All 22 file hashes stayed unchanged.
- Opus identified the missing denominator on Journey. Fable flagged ambiguous review links, active settings on invalid plans and the order of the launch check. Tested partial and unmapped attempts, no manual review, malformed controls and early refusal. A missing or different run kind still fails the finished-agent check.
- The first upgrade check detected two obsolete empty menus on the ordinary question set. It now requires the old `aggregateIds` and `evidenceIds` to be empty and the new fields absent. All remaining fields in seven offline responses per platform matched the 0.13.0 writer. Saved file hashes matched on originals and copies.
- A fresh operator followed the installed CLI guide on disposable DKAN and CKAN fixtures. They generated 14 and 15 questions respectively, with one refused source each. Two scripted questions per method passed on both baselines and repeats, at full matched coverage and zero permitted losses. All 16 trace-free calls joined to sent HTTP 200 requests. Both comparison and both regression reports reopened byte-for-byte after shutdown.
- Installed workspace, 0.12.0 publisher upgrade, task, MCP and validation exercises passed. All 180 application files matched the checkout, installation and source distribution. Both entry points rejected the removed commands and options. Automated Chrome checks covered 320 and 1,280 pixels. Keyboard handoff from CLI to Journey and back to offline reports passed on DKAN at 1,280 pixels and CKAN at 375 pixels with reduced motion.

### Verification at `b383851`

- The validation-enabled suite passed all 2,586 tests. The bare run passed with 12 optional skips. The 73 CLI tests passed again after editing the reference. The runtime, tests, tools and packaging matched the isolated test copy.
- The full suite and 466 named test groups passed before mutation. All 5,364 reversals were detected. Each ID matched the manifest in order. Compared with `7f2f39b`, 5,175 were unchanged, 166 were retargeted or moved, 288 retired with their code and 23 were added.
- Checked 568 relative links, local headings and pinned references across 55 changed Markdown paths since `37665fd`. All resolved locally.

### Remaining scope decision

Keep the four application boundaries above. Separately, the checkout still contains research tools. The [tool audit](../docs/cleanup-dependencies.md#disposition-after-rehearsal) identifies shared validators and missing replay inputs. Before another cut, recover the inputs and demonstrate that the selected reports can still be verified without the launcher. These scripts have no place in the installed operator workflow.

No live sites, provisioned portals, real models, human acceptance, publication or release. No claim of compatibility with every possible historical record.

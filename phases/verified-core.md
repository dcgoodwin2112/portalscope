# Verified core · Cleanup record

Started 31 December 2026. Readiness and the owner's scope decision govern the next phase. Base 37665fde, identical product tree to published 0.13.0 at 9f66f2c. [Cleanup plan](../docs/cleanup.md) · [Caller inventory](../docs/cleanup-dependencies.md) · [Preserved findings](../docs/experiment-findings.md).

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

## Candidate disposition

Use public main as the starting point. Exclude the three unshipped operations and their pages, draft-only search links, description completeness flags, specialized delivery instrumentation, grant comparisons, extra report branches and layouts. Do not backport the grant workflow. Keep published selection receipts, access limits, generic coverage and deletion guards. The unmerged question coverage and next-step presentation changes remain separate pending a demonstrated general gap. Retain historical measurements from their original revision.

Keep all 16 published execution paths functional until a working notice release and explicit removal and expiry versions are agreed. No notice is issued here. Old studies, licensed inputs and supported readers remain available. Roll back any failed group by reverting just that commit and rerun its compatibility controls. No integration with main, release or human acceptance is implied.

# 0.35 · Search results in model requests

Critical · 7214e4a · Codex owns implementation, tests and integration.
Fable 5.2 and Opus 5.6 independently review the plan, trust boundaries
and integrated changes.

For known-ID grant Discovery only, join each verified search projection
to the first outgoing model request by issued call number and exact
serialized tool result. Record a completed client write separately from
a portal response, model receipt, interpretation or use. No new payloads
in storage, changes to scoring, new trials on live systems or deployment.

Check DKAN and CKAN with scripted transports, mixed and repeated calls,
limits, failed replies, incomplete workers, historical evidence and
malformed records. Reopen in the installed CLI, Observatory and exported
reports. Check operator interpretation, regressions and reversible faults.

## What a publisher can conclude

Use [the operator guide](../src/opendata_agent_check/workspace/guide.md#explain-a-discovery-search).
Open the saved comparison in the Observatory or run
`workspace show RUN` and inspect `data.run.searchReview`.
The compact view and reports use the same Python summary.

| Observation | Meaning and next check |
|---|---|
| Target recognized | A verified projection contained the supplied target. Check the write before investigating later actions. |
| Unmatched | The projection did not identify the target. This alone cannot establish an empty portal page. |
| Written | The client completed a model request containing the exact tool result. Check subsequent actions and answer evidence separately. |
| Not written | A local limit stopped the trial before the next model post. Inspect the named limit and turn boundaries. |
| Unknown | No conclusive write observation. Check client and transport history. |
| Unavailable | A diagnostic check failed. Preserve the portal evidence and grade. |
| Not recorded | No tracking for this result. Never reconstruct delivery from a score or table event. |

In a scripted trial the first call matched, six calls omitted a required
parameter, then call eight matched again. The ninth attempted call on
that same turn stopped the batch. Only the first result entered a
completed model request. In a second control, call nine came on a later
turn. The eighth result had already entered a request. Check the agent
and tool budget first. Neither example supports a portal edit.

## Evidence contract and limits

The optional `searchTrace.delivery` extension uses `search-delivery/1`.
Call positions include refusals and non-search tools. Model request
numbers count completed client writes including the initial question.
Each returned search projection is counted once. Multiple results can
share a request. Confirm one exact tool block for the client-issued ID
in the outgoing JSON and the transport's whole-request write flag.
A malformed reply or timeout after the write does not erase that fact.
An attempted post without confirmation stays unknown. The observer
uses the current solver's single correction, no retries and fixed limits.
Revisit the mapping before changing those assumptions.

Expected tool text stays in memory only until the post or trial exit.
The new stored evidence contains no search strings, reply text, hashes
or model identifiers. The existing grade and path use their original
rules. Partial snapshots are taken after a worker settles. They can
retain a confirmed write without contributing a trial or request total.
An abrupt process exit can leave no detail. Closed schemas and digest
checks establish consistency, not authenticity. An older reader may
reject new records. Keep a current reader with the workspace.

## Review and evidence

- Before implementation, Fable 5.2 and Opus 5.6 independently recommended
  checking serialized membership and the completed client write. Track
  both matched and unmatched results, with a separate denominator for
  tracked target matches. No new inference or changes to evaluation.
- Both reviewed the integrated code, fixes and a final screened diff.
  Their static reviews identified misleading historical zeros, ambiguous
  diagnostic failures and cleanup on local exits. New tests distinguish
  absent tracking from internal faults and keep incomplete evidence
  separate from confirmed stops. The base ledger is validated first.
  Codex executed the tests and verified the solver and provider contracts.
- On both adapters, 24 paired scripted runs against the previous and new
  installations agreed on all 60 outgoing model request bodies, search
  histories, portal attempt counts, trial states and existing score fields.
  No live portal or evaluated model was used. This checks behavior in
  controlled examples. It cannot estimate real failure rates or prove
  that any provider received, read or used a result.
- Additional tests covered a loopback socket failure before the write,
  a deadline just after writing, malformed replies, duplicate tool
  blocks, correction turns, data and time gates, cancellation, concurrent
  siblings, restored histories and oversized fields. Timing overhead can
  affect a trial very close to a deadline. No timing equivalence is claimed.
- Independent CLI operators correctly interpreted five cases per
  platform. Their feedback led to explicit partial-worker scope, a named
  limit in reports and clarification of table access. Automated checks
  repeated after those changes. Independent publisher acceptance is open.
- Both installed wheel exercises passed. All 229 installed package files
  matched the source and wheel. Chrome and CLI agreed on 27 comparisons,
  including two older histories and a paired run. HTML exports matched
  byte for byte and reopened offline without scripts. Keyboard, reduced
  motion and widths of 375 and 1330 pixels were checked.
- A separate check partitioned eight mixed table, search and refused
  calls into all 128 turn patterns, on both sites with three endings.
  All 768 histories matched the independent request index. The same
  call position stayed distinct from a CKAN table event.
- The isolated suite passed 2,792 tests. The affected mutation run
  caught 402 reversals. A focused run caught 65, including eight later
  additions. The union covers all 410 affected mutations, 21 new.
  Run the full mutation sweep and publication checks before any merge.

## Next question

What action followed a confirmed write? Compare first subsequent calls
against earlier and same-turn controls. A later request for a matching
table is observable. It cannot establish which evidence caused the choice.
Keep the release, pilot and new model studies separate.

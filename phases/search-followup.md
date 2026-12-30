# 0.36 · What followed a search?

Critical · base 28e08f4 · Codex owns implementation, tests, integration and
documentation. Fable 5.2 and Opus 5.6 independently review the plan,
trust boundaries, implementation and final corrections.

## Contract before implementation

Both reviewers recommended one observation per model request carrying
one or more newly written search projections. Bind only its immediate
reply. Show all recorded choices in order, including local refusals.
Separate calls proposed with the search from those proposed after it.
Show earlier and simultaneous table identifiers. The question supplies
the dataset ID. CKAN matches can add the table ID. DKAN matches cannot.
No claims about intent or causal use.

Preserve scores, request bytes and pre-existing evidence. Keep tool
arguments, IDs, raw text and errors out of the new evidence. Exercise
scripted DKAN and CKAN histories, partial workers, legacy and malformed
records, independent CLI operators, installed reports and browser parity.
No live studies, portal edits, publication or human acceptance.

## Reading the result

Use [the installed guide](../src/opendata_agent_check/workspace/guide.md#what-followed-a-written-search-result).
Start with `workspace show RUN --compact`. Use full `show` for the
ordered evidence, or open Discovery → Trial details → Search requests.
The same evidence goes to Markdown and HTML.

| Situation | What to check |
|---|---|
| Several search results in one write | One reply opportunity. Inspect all search call numbers together. |
| Refused call followed by a row request | Read both actions. A local refusal is not a portal error. |
| Table lookup before a search | A previous write may already have supplied the identifier. |
| Row request alongside a search | Both were proposed before the result. Never count the row request as a follow-up. |
| Reply with no tools | Its content is unclassified. A later correction cannot replace it. |
| Proposal count exceeds the recorded calls | Inspect the cap or interruption. Execution of the missing calls is unconfirmed. |
| Write without a usable reply | Check the model outcome. Keep interrupted workers separate. |
| No follow-up tracking | Older runs stay unmeasured. A failed internal check is marked unavailable. |

The optimized tool control illustrates the distinction. CKAN includes a
table ID in a matching search. The summary request passed the tool gate.
A DKAN search repeats the dataset ID. A summary request immediately
after that search was refused locally. With a separate table lookup the
summary request passed on both platforms. These are controlled behaviors
of the grant harness. They do not establish a difference in model skill
or suggest a publisher edit. Alternative datasets cannot be selected in
this known-ID benchmark.

## How the evidence is bounded

The optional `searchTrace.delivery.followup` block uses
`search-followup/1`. Each validated reply stores the issued call
count at entry, structural type and number of proposed calls. The next
boundary gives the end of that reply's recorded calls. There is one
attempt per model turn, no transport retries, at most one correction
and up to eight issued calls. Revisit the mapping before changing those
assumptions. Truncation takes precedence over tool processing. A reply
rejected by the parser has no usable action history.

Only exact completed writes qualify. A separate observation checks
table lookups through the same serialized-block comparison. The
dataset/index route records its call position. Earlier positions and
the positions proposed together are displayed separately. History
contains only bounded ordinals, counts and fixed codes. A failure in
the new observation leaves grades and the original delivery evidence
intact. A partial worker may preserve a reply even when its first tool
failed. There is no inference from a missing history or a later grade.

Observations describe supplied records. Schema and digest checks cannot
authenticate a rewritten record, particularly omissions of route or
table markers. Use the current reader with new workspaces. Older strict
readers can reject the optional extension. Trial totals exclude partial
workers. Follow-up totals include their recorded evidence.

## Independent review and verification

Fable 5.2 and Opus 5.6 separately reviewed the plan, integrated code,
disclosure limits and fixes, then audited the revised implementation.
Codex ran the checks. Both reviewers found an unguarded live diagnostic
hook. Fault injection now confirms that observer and page-marker
failures leave delivery, event order and score intact. A focused
reversal initially survived because a different check also caught the
fault. A missing final observation during interruption now tests that
specific failure. The schema checks reject unknown versions on import.

- The installed 0.35 and 0.36 builds agreed on all 92 model request
  bodies and the original states, portal call counts, delivery records
  and grade fields in 28 matched synthetic trials. No live portal or
  evaluated model participated. Timing equality is not claimed.
- Both platforms passed all 128 partitions of eight mixed tool calls
  with three endings, for 768 histories. Independent request indices
  and scripted batches agreed on reply boundaries, earlier table ID
  writes, concurrent calls and action order.
- Additional checks covered 32 injected first and middle tool failures,
  parser size and truncation limits, empty replies, corrections, a failed
  table render, request budgets and 66 invalid saved histories with
  recomputed digests. The workspace rejected all 66 before rendering.
  Direct internal validation of an incomplete dictionary can raise a
  missing-key error. The saved-workspace boundary translates validation
  errors into the same fixed diagnostic.
- Two fresh CLI operators interpreted seven saved cases each. Their
  feedback added earlier ID and multi-call context to compact results
  and exact navigation to the installed guide. Both withheld edits.
  Automated checks repeated after those changes. Human acceptance
  remains deferred.
- Both installed exercises passed. All 230 package files matched the
  wheel and source. Chrome and the CLI agreed on 31 saved comparisons,
  including a paired run and two 0.35 histories. HTML downloads matched
  byte for byte and opened offline without scripts. Verification included
  keyboard navigation, reduced motion and 375 and 1330 pixel layouts.
- The isolated final suite passed 2,807 tests. The changed mutation
  run caught 431 reversals. A separate focused run caught 95,
  including nine later additions. Together they cover all 440 affected
  mutations, 30 new. The full pre-merge sweep remains outstanding.

## Next decision

A row request can repeat the same page without adding evidence.
Measure the change in distinct in-scope coverage after each confirmed
write. Keep repeated rows, new rows, missing scope and a verified
summary separate. Begin with synthetic controls. Human sessions, live
studies, publication and deployment remain separate decisions.

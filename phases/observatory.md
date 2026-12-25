# PortalScope · AI Agent Observatory implementation plan

> **16 December 2026** — [Phases 5a through 5c](live-workspace.md) replace the proposed Watch and Ask sequence with a local testing workspace. The offline viewer stays independent.

**Phases 1 through 4 validated locally · 4a data visibility implemented locally · 16 December 2026 · Baseline 0.10.0**

Build a local, interactive way to read PortalScope runs. A portal team
should be able to find a problem, show a stakeholder what happened, and decide
what change to test next. A stakeholder should be able to ask “How do we know?”
and see the evidence without leaving the selected trial.

[PLAN.md](../PLAN.md) describes the first five offline increments and the follow-up work. The
[live-view brief](live-view.md) covers a separate future decision.

## One workspace

**Mission Control provides the structure. Living Network provides the visual
identity. Digital Twin links source rows to Evidence.** Keep the midnight blue
background, large serif question, legible labels, restrained motion and consistent
status words and symbols across all three.

| Place | Operator action | What a stakeholder sees |
|---|---|---|
| Portal checks | Select a layer, finding and affected item | What the checker could reach, what failed, and what it could not test |
| Agent tests | Select a question, attempt and condition in the results table | Which answers were correct, how much work each took, and where trials stopped |
| Journey | Select a call on the map or replay matching attempts | The routes a model actually tried, including dead ends and refusals |
| Evidence | Inspect the selected trial or call | What was requested, returned, sent to the model and verified independently |
| Digital Twin | Inspect duplicates, a preview boundary or eight consecutive pages | Why 202 awards have 200 distinct amounts, a small award was clipped on DKAN and a large one went unfetched on CKAN |
| Compare | Switch model sets, access methods and the baseline repeat, then open either trial | Common completions, the shared schedule and whether the example arrived in time |
| Present | Change the layout in place, then return to work | The same question, larger graphics, one explanation at a time and fewer controls |

Keep one selection across the table, map and evidence. Changing the question
resets the call. Changing runs clears any selection that cannot be matched.
Keep the run date, client or model, access method, important limits and missing
evidence visible in presentation mode. Every animation has a pause control and
a keyboard-accessible text equivalent. Respect reduced motion.

### What the existing files already support

On 15 December the existing readers opened five local check runs and four
task runs with traces. These observations inform the design. The recordings
are private, so recreate the cases with scripted fixtures for regression tests.

- One CKAN check left 19 checks untested. The dashboard needs to show why
  the checker stopped even when it never identified the platform.
- In a 52-trial run, nine calls ran but the client never sent their results
  to the model. Nine other calls were refused. A single “failed” marker
  would hide the distinction.
- Two runs used the same 13 questions with different models. The existing
  comparison rejected them because the model changed. Allow inspection of
  each run while reserving before-and-after claims for eligible comparisons.

## First useful release

**Deliver phases 1 and 2 together as a stakeholder demo.** Each phase can land
independently. Start with saved runs. A meeting should work offline, with the
portal down, no provider key and no chance of incurring charges.

Use both inputs for the full workspace. Either input also works alone.

```sh
portalscope observe --checks CHECK_DIR --tasks TASK_DIR --out observatory.html
```

Write a separate, self-contained page. Require an explicit new output file.
Keep the current script-free `trace` command, reports, run directories and
results schema unchanged. The browser never reads arbitrary files or contacts a
portal. The existing CLI continues to run tests.

### Phase 1 · Test results that can be presented

1. Build the first end-to-end example with one loopback CKAN check and one
   scripted task run. Repeat on DKAN using the existing fixture tools. Keep
   private recordings out of the repository. Label scripted answers throughout.
2. Add `observe` in [cli.py](../src/opendata_agent_check/cli.py). In a small
   `observatory` package, project validated results into a bounded set of display
   fields. Package the first-party CSS and plain JavaScript in the wheel via
   [pyproject.toml](../pyproject.toml). No build service or new dependency.
3. Show the check layers actually present, including optional MCP findings,
   sample coverage, item details and refusal reasons. Show task conditions,
   trials, attempts, usage and correct **of completed**, with cuts, skipped,
   ungraded and unavailable results visible. Display estimates as estimates.
4. Ship the shared shell and Present toggle here. With no trace, use question
   numbers and template labels. Explain why exact wording and replay are absent.

**Done when** an installed wheel generates a usable offline page from either
run type or both, on both platforms. Counts match the fixture tables and CLI
reports. A robots-blocked check shows untested work separately. Selecting a
trial survives entering and leaving Present. Invalid files, oversized output
and existing destinations leave no new or overwritten page.

### Phase 2 · Replay a question and inspect its evidence

1. Accept an explicit `--include-trace` for the named task run. Show a privacy
   warning before including text. Read the verified trace and its results
   together. Use the log only when available and verified. Never splice in
   separately loaded trial data.
2. Connect table rows and map nodes in both directions. Give each available
   condition a lane. A model without tools has a result and no invented route.
   Replay by call number, with play, pause, step, scrub and jump to outcome.
   Calls grouped in one reply stay grouped. State that aligned replays do not
   represent concurrent execution or elapsed time.
3. Select a node to see the client decision, linked request status if recorded,
   a bounded returned excerpt, whether it was sent on, and the recorded outcome.
   Distinguish a call refused locally from an HTTP error. Mark missing, masked
   and truncated material at the point it matters. Draw only recorded events.
4. Test the presentation with someone who has only the README. Can they explain
   why two correct answers took different amounts of work, then find the
   request behind a wrong answer? Record where they got stuck.

**Done when** a clean scripted example shows a short route and a detour,
and a second example shows a returned result that never reached the model.
The same trial stays selected in Journey, Evidence and Present. A missing log
removes HTTP detail, a marked cut stops replay, and mismatched files fail
closed. A demo can be completed using only the keyboard and no network.

## Guidance visibility

Make the question **“Did the right information reach the agent in time?”**
part of every agent test. Use three linked views of one attempt. A correct
answer and a failed delivery can coexist. Never collapse the three into a
readiness score.

| Stage | Question for the room | What to show | What the evidence can support |
|---|---|---|---|
| Discovery | How did the agent get to the data? | Draw the route from question to catalog, dataset or direct API request. Label supplied identifiers. | Distinguish a supplied resource, one located by a recorded search, an attempted but blocked request and an unknown route. A supplied table ID gives no evidence of independent discovery. |
| Delivery | Was the example available before the next decision? | Expand a call into a strip for the response. Mark the guidance and the end of the text sent to the model. Place the next request or answer beside it. | Separate returned, included in model input, cut before delivery, first delivered too late, never sent and unknown. Show “No example added” in a control. An HTTP 200 establishes only that the server answered. |
| Interpretation | What did the agent do next, and did it work? | Put the next observable action beside the submitted answer and the independently verified result. Link to the source where it is safe to do so. | Report a distinct query, another action or no observed follow-up. Preserve wrong answers, declines, limits, timeouts and ungraded attempts. Avoid claims about comprehension, intent or why a model acted. |

### Present one question

Keep the question fixed across Journey, Evidence and Present. In Journey,
three aligned positions sit on each trial lane. Select a position to open
its supporting event in Evidence. In Present, start with one attempt, reveal
each stage on demand, then let the presenter pin a comparison beside it.
Use text and distinct shapes with color. Provide keyboard control, a static
equivalent and a stacked reading order for narrow screens. A missing record
breaks the line and gives the reason. A blocked path may still lead to an
answer from another route.

For delivery, show a measured cutoff only when the input length and note
position are known in the same units. Otherwise use an ordered sequence of
events. Label a shortened saved excerpt separately from a shortened model
input. A recorder that kept 4,000 characters can omit a note that reached
the model inside a 20,000-character tool result. The first appearance in
the input to the turn issuing the relevant action counts as in time. One
response arriving after that action cannot explain it.

### Grant walkthrough

Ask how many different amounts appear in 202 awards. All examples supplied
the CKAN resource ID. An independent read establishes 200 distinct amounts.
Use the [local trials](../docs/ckan-guidance-results.md) as a design reference
and synthetic fixtures for automated tests.

| Recorded case | Delivery | Observable action and outcome | Presenter takeaway |
|---|---|---|---|
| GPT-OSS, original response order, example added | Example beyond the input limit in all four attempts | No distinct request, four declines | Check how the client presents long replies. |
| GPT-OSS, fields first, original note | No example added | Four declines | Moving fields alone did not resolve this case. |
| GPT-OSS, fields first, example added | Example present before the distinct query in all four attempts | Four distinct queries, four correct answers | Compare these two fields-first groups with the same model and settings. |
| Gemma, fields first, example added | Example present in all four attempts | No distinct request, two wrong answers and two reply limits | Delivery alone cannot establish correct interpretation. |

Show the row-count control alongside the harder question. Label the response
reordering as an exploratory client-side change. The site was unchanged.
Switching models changes the example, never the comparison baseline.

### Build in order

1. **Read the evidence we have.** Reuse matched request logs, trace events,
   grades and the path counts in [exposure.py](../src/opendata_agent_check/tasks/exposure.py).
   Exclude grader and setup requests. A recorded tool result marked as sent
   supports result-level delivery only. For older runs, show “Guidance visibility
   unknown” wherever a specific note cannot be verified. Start with a private
   offline view that works with existing files.
2. **Measure the specific note.** Before changing collection, review the
   privacy and schema implications under the Full workflow. Propose an opt-in,
   versioned record bound to the trial, call, guidance source and model turn.
   Compare a preselected note with the final bounded input in memory. Track
   removal by truncation or masking, actual dispatch and its timing separately.
   A failed or uncertain send stays unknown. Persist only bounded labels,
   ordinals and counts. Keep credentials, raw prompts, answers, note text
   and guessable content hashes out of the added record. Never treat portal
   text as instructions. No extra portal or model calls.
3. **Compare changes.** Compute the same results in Python for CLI and UI.
   Match question, sample, model, settings, access method and limits. Identify
   the one intended change and show exclusions. Count scheduled, completed,
   in-time deliveries and correct answers separately. Keep the existing
   correct-of-completed metric and show correct-of-scheduled beside it.
   Never infer an improvement from exposed trials alone.

**Acceptance.** Reproduce a supplied ID and a search-discovered dataset, an
unsent or blocked call, an excerpt cut only in the trace, a note cut from
the model input, a late note, a visible note followed by a wrong answer,
a correct answer without a note and a timeout. Test mismatched files and
a legacy run with no note evidence. Confirm that replay never invents a
route or discloses hidden text. In a stakeholder walkthrough, ask the viewer
to identify the first place evidence is missing and name one change to
test. Verify that CLI totals match the accessible table and Present view.

## Delivery status and next steps

| Phase | Deliverable | Done when |
|---|---|---|
| 3a · Guidance visibility | Implemented locally in Journey, Evidence and Present. New traces can measure an example in table or dataset fetch results. | The [guidance cases](#guidance-visibility) distinguish a missing note, a late note and an incorrect answer after delivery. The CLI and viewer agree on unknowns. |
| 3b · Source evidence | Implemented locally for the invented grant table in [fed_sample.py](../tools/fed_sample.py). The [walkthrough](../README.md#why-202-awards-have-200-distinct-amounts) links the independent source to the recorded requests. | Reproduce 202 awards and 200 distinct amounts. Identify both duplicate pairs outside the first page. A different source version, unknown row order or insufficient evidence suppresses row highlighting and explains why. |
| 4 · Compare changes | Implemented locally for [saved before, after and repeat runs](../docs/reference.md#compare-saved-runs). Show changed findings separately from coverage, common completed pairs beside scheduled trials, and whether the changed guidance arrived in time. | CLI and UI agree on comparable pairs and exclusions. A stale question, changed sample, different model and unread change each get the appropriate explanation. A viewer can switch between model runs without a claim of improvement across models. |
| 4a · Data visibility | DKAN minimum and [CKAN maximum](../docs/reference.md#ckan-maximum-digital-twin) demos available locally. [Capture, validation and presentation](#4a--data-visibility) implemented locally. | A viewer can distinguish a short page, a clipped preview and an unsent result with evidence for each. |
| 4b · Aggregate readiness | [Local operation inventory](../docs/reference.md#aggregate-inventory), [agent paths](../docs/aggregate-paths.md) and [reporting](../docs/reference.md#present-aggregate-paths) implemented locally. | Show native support, tool availability, selection, delivery and verified outcome separately. |
| 4c · Answer quality | [Factual and format diagnostics](../docs/reference.md#answer-quality) implemented locally for grant reports and the synthetic pilot. | Separate correct facts, formatting errors, missing answers and unavailable evidence without changing historical grades. |
| 4d · Evidence for grouped answers | [Zero-awards Digital Twin](../docs/reference.md#dkan-zero-awards-digital-twin) implemented locally. Grouped format selection implemented locally. [Evidence checks](../docs/verified-evidence.md), [query recovery](../docs/evidence-recovery.md) and [format recovery](../docs/format-recovery.md) tested locally. | Keep format choice explicit and test whether matching counts to a confirmed result reduces unsupported submissions. |
| 5a · Live workspace | Browser-launched portal checks and run history. | [Workspace acceptance](live-workspace.md#delivery-order-and-acceptance) |
| 5b · Compare and report | Reuse a sample, compare a live candidate with a baseline and export a printable report. | [Workspace acceptance](live-workspace.md#delivery-order-and-acceptance) |
| 5c · Live agent tests | Generate or reuse questions and run direct and guided trials. | [Acceptance evidence](live-workspace.md#phase-5c--live-agent-tests) |
| [5d · Evidence review](live-workspace.md#phase-5d--evidence-review) | Check claims against matched grant evidence, inspect tool choices and repeat baselines. | Private checks stay separate from grading. |

Phase 3b uses a pinned synthetic snapshot and an explicit match to the resource,
version, ordering and query. The present trace cannot supply a complete table
or prove which facts influenced the answer. Keep generic Evidence useful without
a snapshot. Wider capture of portal data needs a separate privacy decision.
Phase 4 builds on the delivery evidence in 3a and can proceed independently of snapshot support. Try the controlled
changes from [validation.md](../docs/validation.md) before designing a portal
editor. A request for a document alone does not prove the model used it.

Live agent trials use a single worker with bounded, cleaned progress snapshots.
The solver and request log confirm delivery. The worker compares the final
projection with the published task file and checks its digest on restart.
Reuse the solver, broker, fetcher and budgets. Require a short-lived local
session, Host and Origin checks, authenticated reads and protected state changes.
No hosted service, public ranking, portal writes or new provider integration.

## After Compare

Start with the [five-operation study](../docs/model-aggregates.md).
Use the existing check, task, comparison and offline export paths. These
increments preceded the live testing workspace.

### 4a · Data visibility

**Status, 16 December 2026.** The [DKAN minimum Digital Twin](../docs/reference.md#dkan-minimum-digital-twin)
and [opt-in data capture](../docs/tasks.md#tracking-data-visibility)
are available locally. Milestones 1 and 2 reproduce and measure the two
cases. Milestones 3 and 4 join the evidence for the shared CLI summary
and [interactive walkthrough](../docs/reference.md#table-data-visibility).

**Where did the missing data drop out?**
Start with the selected call. A small page, a response cut by the HTTP
client, a shortened tool result and a result never sent to the model
require different remedies. Several can happen on the same call.

| Case from the [grant study](../docs/model-aggregates.md) | Portal response | Prepared input | What to test next |
|---|---|---|---|
| Gemma, DKAN sum | 10 rows out of 202 reported | All 3,015 characters fit. A later reply was recorded. | Check whether the agent requests another page or a whole-table sum. |
| GPT-OSS, DKAN minimum | The retry for 500 returned 202 rows in the fixture replay | 20,000 of 35,213 characters fit. The reconstruction contains 113 complete amounts. | Check whether a smaller response or a direct minimum reaches the next turn. |

The first case concerns pagination. The second concerns PortalScope’s
per-field limit after guidance was added. The saved excerpt in the second
case is only 4,000 characters. Keep the reconstruction labeled and never
infer the 113 amounts from that excerpt. Neither case establishes why a
model chose its answer.

In Present, lead with two sentences a portal team can act on.

- **Short page.** “The portal reported 202 awards. The agent requested one
  page and all 10 returned rows fit.”
- **Clipped preview.** “The portal returned 202 awards. PortalScope’s preview
  included 113 complete amounts. A smaller grant was beyond the cutoff.”

Use the second sentence about the smaller grant only for a verified source.
On ordinary runs report the measured values and stop at the last known fact.

#### Milestones

| Order | Deliverable | Ready to move on when |
|---|---|---|
| 1 · Offline cases · implemented locally | Build deterministic DKAN and CKAN fixtures with the same 202 synthetic awards. Start with a short page and a full response that exceeds the preview limit. Use scripted replies and the production message builder. | Tests compare expected counts with the actual outgoing message for each platform. The DKAN study layout reproduces the 113 amounts and the row 188 boundary. Derive CKAN’s boundary independently. |
| 2 · Per-call capture · implemented locally | Add optional capture to the task trace. Record query scope, response counts and what fits in the prepared field. Keep guidance tracking independent. | With measurement off, on, and on alongside guidance, the same script produces identical requests, model messages, budgets charged and grades. No extra fetches. |
| 3 · Validate and report · implemented locally | Read the new observations, join them to the matching requests and turns, and produce one shared summary for the CLI and Observatory. | The reader rejects contradictory facts. Missing evidence stays unknown. Existing traces, the fixed demo and untracked runs still open. |
| 4 · Present the difference · implemented locally | Add the summary to Journey, Evidence and Present. Link Compare to the same selected call on either side. | A viewer can locate the first documented loss, point to its evidence and identify a change to test. The CLI, accessible text and chart agree. |

#### What a call can establish

- **Request.** Start with ordinary CKAN DataStore search and DKAN
  datastore query GETs in fetch and guided fetch. Match platform, base path,
  table and one numbered request. Record an explicit limit and offset when
  unambiguous. An omitted limit is unknown unless independently reported.
  Keep server-applied limits separate. A rejected request and its retry
  remain two calls.
- **Response.** Count the returned records in a complete, successful
  response. Read CKAN `result.records`, `result.total` and `total_was_estimated`,
  or DKAN `results`, `count` and `query.limit`. Label totals as reported,
  estimated, missing or inconsistent. A filtered result has its own scope.
  Suppress whole-table coverage for unknown scope, grouping, distinct
  queries, SQL and unmatched tables. Do not sum overlapping pages.
- **Preview.** Measure the exact cleaned tool data before outer JSON quoting.
  Count characters kept, complete row objects and complete values of the
  selected column separately. A value may fit before its row closes.
  Parse structural boundaries once in bounded input, respecting escapes,
  Unicode, nested objects and numeric tokens. Treat missing fields and
  nulls separately from values lost at the cutoff. Report when the total
  count itself falls after the cutoff. Never infer coverage from text length.
  The [fetch tool](../src/opendata_agent_check/tasks/fetchtool.py) decodes
  and rewrites JSON before capture. If that transformation loses information
  such as duplicate object keys, describe only the prepared representation.
  Require separate evidence for any stronger source claim.
- **Delivery.** Reuse the [guidance dispatch rules](../src/opendata_agent_check/observatory/guidance.py).
  Distinguish prepared but unsent, written without a confirmed reply,
  written with a later reply, and unknown. A trial budget can stop a
  prepared result before dispatch. A later reply cannot prove use.
- **Source and outcome.** Only label rows independently verified when
  the resource, version, order and query match a known snapshot. Otherwise
  show measured counts without identifying hidden rows or calculating
  missing answers. Keep the recorded grade separate. The cutoff slider
  remains a what-if control for the pinned demo.

#### Capture and reporting

1. Offer `tasks --trace --track-data FILE` independently of `--track-guidance`.
   The local CLI accepts a bounded configuration for
   one table and an optional public column. Use exact table and field
   identity, including for hand-written questions without structured
   fields. Never guess a column from the question’s prose. With no
   column, show row counts only.
2. In [Trace.ran](../src/opendata_agent_check/tasks/trace.py), use the
   live call, request log and [cleaned field](../src/opendata_agent_check/tasks/shown.py)
   while the complete prepared value is available. Share the production
   cutoff calculation. Store a separately versioned opt-in header and
   per-call facts with fixed labels, counts, flags and ordinals only.
   Bound work and storage per call within existing trace limits. Do not
   add raw URLs, identifiers, field names, values, source rows or expected
   answers. The ordinary trace still contains private excerpts.
   Keep the default 20,000-character field cap, 60,000-character trial
   budget and 4,000-character trace text cap unchanged. If measurement
   fails, keep the trial running and mark the missing facts unknown.
3. In [the trace reader](../src/opendata_agent_check/tracepage.py), check
   version, allowed keys, types, ranges, count relationships, recorded
   limit, request order, trial and condition. Reject impossible combinations
   and unsupported versions. Suppress unsupported claims on older traces,
   absent logs, ambiguous JSON or incomplete bodies. Avoid reconstructing
   past measurements using today’s limits. Keep the results schema intact.
4. Project the validated facts once through [replay](../src/opendata_agent_check/observatory/replay.py).
   Reuse `observe --tasks RUN --include-trace --out FILE`. Keep the summary
   export free of trace details. Show the first limitation on the Journey
   call and the full sequence in Evidence. In Present, step through request,
   response, preview and reply with a plain-language explanation at each
   step. Use separate rows for records, values and characters. Avoid a
   single percentage with changing units.

#### Acceptance checks

| Fixture or action | Required observation |
|---|---|
| 10 of 202 returned, all 10 fit | A partial page with a complete preview. A later 10-row page or repeated request cannot double the inferred coverage. |
| 202 returned, 113 amounts fit | Report the 89 amounts beyond the preview in the pinned case. Check 32,523 and 32,524 characters independently of the recorded 20,000 limit. No simulated grade. |
| Short page also clipped, or body cut at the byte cap | Preserve both known limitations. An incomplete HTTP body cannot establish a full response count. |
| Complete preview, only the saved excerpt cut | No model-input loss attributed to the trace. Test a total after the rows, an empty page, a missing total and an estimated total. |
| Boundary inside a string, number, final row or escape | Count only complete values. Test nulls, missing keys, redaction, repeated names in nested objects, duplicate keys and Unicode. Use unknown if positions cannot be established. |
| Multiple calls on one turn, budget stop or provider failure | Match each result to its dispatch state. Do not infer delivery from a successful portal request. |
| Missing log, older trace, stale source or changed order | Keep supported evidence visible. Withhold unverifiable delivery, source and location claims. |
| Swapped requests, forged counts, hostile content or oversized input | Reject contradictory observations, bound parsing and verify that no new portal text reaches the export. |
| Switch trials and Compare sides, enter and exit Present | Keep the selected call aligned. Check keyboard, reduced motion, projector and phone layouts, plus a text equivalent. |

Begin implementation with the independent threat review and scripted
fixtures. Follow the [Observatory workflow](../AGENTS.md#observatory-workflow)
for capture, disclosure, review and integration tests. Extend the guidance,
trace, minimum and replay regression suites. Record test names and results
in the work log as each milestone lands.

**Deferred.** New aggregate probes belong to 4b and grading diagnostics
to 4c. General source import, cross-page deduplication, MCP result parsing,
live portal trials and new model runs are separate decisions.

### 4a.5 · CKAN maximum Digital Twin

Use the fixed [four-question study](../docs/compact-operations.md) to
explain an unfetched page alongside the existing clipped-preview case.
The standalone export needs no saved run. Identify the selected trial,
step through the eight calls, distinguish its answer from a limit stop,
then explore rows 80, 87, 88, 90 and 202. Keep the four scheduled
attempts per setup fixed. Compare the warning-only and combined setups,
identifying the experiment's tools as a client change.

### 4b · Aggregate readiness

**Implemented locally.** Use the same question, model, table version and
budget on both sides. Record an offered tool separately from a native query.
Measure first choice, eventual successful choice, result delivered before
the answer and exactness. Record whether the table identifier was supplied.
A correct answer, a delivered example or an advertised tool alone cannot
establish discovery.

| Milestone | Acceptance evidence |
|---|---|
| 4b.1 · Operation inventory · implemented locally | Offline fixtures distinguish advertised, verified, unavailable, refused and untested per operation, including a disabled SQL endpoint. |
| 4b.2 · Agent paths · implemented locally | Compare native fetch, guidance and explicit tools. Include an initially wrong operation followed by a successful retry, an unreceived result and a direct maximum that bypasses all pages. Show unknown when the path is missing. |
| 4b.3 · Reporting · implemented locally | CLI, Journey and Compare agree on first choice, delivery, scheduled outcomes and request and token costs. Separate trials with and without a supplied table ID. |

- Include the [DKAN average miss](../docs/compact-operations.md#three-moments-to-show-in-the-observatory)
  as a regression case. GPT-OSS chose sum when average was available.
  Record the choice even when the query itself succeeds.
- Start with distinct count, sum, average, minimum, maximum and counts
  by category. Report each operation independently for each portal.
  Separate an advertised feature, a successful read-only query, an
  independently checked result and an operation offered to the agent.
  Treat unavailable SQL, refusal, an estimated total and an untested
  operation as different outcomes. Never enable an endpoint on a site.
- Use bounded, adapter-owned queries and existing access policy. Pilot
  on local DKAN expressions and CKAN DataStore with SQL both enabled
  and unavailable. Check totals across pages, null handling, ties,
  decimal rounding and incomplete groups against known source values.
- **Acceptance.** CLI and Observatory agree on the per-operation facts.
  In Journey and Compare show the first choice, retries, result delivery,
  grade, calls and tokens for matched questions and models. Distinguish
  an experimental wrapper from a native portal change. A direct aggregate
  may bypass the field note entirely. Include an unknown-table-ID trial
  before making discovery claims.

### 4c · Answer quality

**Two independent measures.** Pilot grouped responses with a fixed schema
alongside the existing answer line. Score facts against the source and
format against the declared contract. Keep protocol versions distinct
and do not pool unlike contracts into a before/after grade.

| Milestone | Acceptance evidence |
|---|---|
| 4c.1 · Diagnostic fixtures · implemented locally | Replay the [expanded experiment](../docs/compact-operations.md) using synthetic examples. All 32 tool replies have the right facts. Only 16 pass the answer contract. The other 16 include 15 labeled replies and one bare ordered vector. `test_study_shapes` `test_grouped` `test_numbers` `test_unavailable_and_contradictory` |
| 4c.2 · Presentation · implemented locally | Show strict grade, facts, format and unknown counts side by side with denominators in CLI, Evidence and Compare. A well-formed wrong answer and a correct malformed answer must look different. `test_offline_export` `test_grade_and_delivery_independent` `test_matched_setups_keep_separate_denominators` |
| 4c.3 · Structured pilot · implemented locally | Check a keyed count per category, exact labels, no missing or extra groups and no duplicate keys. Compare with the ordered answer line on matched fixtures before any new model study. `test_keyed_schema` `test_matched_protocols` `test_generated_integer_and_keyed_whitespace` |

- Preserve the recorded grade, scheduled denominator and limits. Add
  separate, versioned diagnostics for factual agreement, required format
  and whether a relevant result reached a confirmed turn. Start with
  deterministic numeric and grouped questions. Keep manual review labeled.
- **Acceptance.** Replay a correct vector without the answer marker,
  labeled counts in a different order, swapped unequal labels, a missing
  group, a one-cent error, an explicit decline and a stopped trial.
  Reject partial matches and extra claims. A missing or clipped final
  reply leaves factual agreement unknown. Distinguish a malformed response
  from a wrong value. Keep the original comparison totals unchanged.
- The [earlier study](../docs/model-aggregates.md) found nine formatting
  misses in 80 tool attempts. Use them
  as regression examples, then validate on fresh data with unequal group
  counts. Keep source text and model replies private by default.

### 4d · Evidence for grouped answers

The [format comparison](../docs/answer-formats.md) found 26 valid JSON
submissions out of 32. Three were wrong. Keep the scheduled denominator
and distinguish facts, format, receipt and the proposed acceptance rule.

**4d.1 · Zero-awards Digital Twin · implemented locally.** Reconstruct
Gemma on DKAN, round 3 attempt 2 and round 4 attempt 1. Show the valid
object, missing call, separate successful path and all 202 source rows.
Let a presenter switch between format alone and verified counts. Keep the
two paths independent and the decision hypothetical. Use only fixed data.

- `ZeroDemo.test_all_source_rows` pins the ordered category of every award.
  `test_attempts_and_limits` checks the two featured paths and eight trial
  summaries. `test_requires_both_checks` covers a lucky unsupported answer
  and a wrong submission after delivery.
- `test_exclusive_export` and `test_fixed_export_and_fallback` check
  isolation, owner-only output, no overwrite and the script-free version.

**4d.2 · Explicit answer formats · implemented locally.** Keep `answer-line/1`
as the default. Support `category-counts/1` as an opt-in for grouped
questions. Record the actual prompt version and chosen format at capture.
A JSON question must have no conflicting ordered-line instructions.
Handle duplicates, missing groups, extra control text and unknowns
consistently across CLI, Evidence and Compare. Keep manual review
separate. Existing recordings retain their original grades. Reject
comparisons that silently pool different protocols.

- `Formats.test_prompt_and_identity`, `test_grant_wording` and
  `Captures.test_default_and_mixed` cover both instructions, stable
  identities, mixed files, actual versions and comparison refusal.
- `test_strict_json`, `test_exact_labels_and_line_endings` and
  `test_reject_ambiguous_inputs` separate factual agreement from strict
  grading, with duplicate keys, missing groups, extra text and declines.
- `test_private_capture_and_rejection`, `test_results_only` and
  `GrantPaths.test_cleaning_and_missing_trace` check private traces,
  version binding, disclosure and missing evidence.
- `test_two_platforms` and `test_legacy_line_matches_only_line` exercise
  grant analysis on loopback fixtures and preserve old line grades.

**4d.3 · Evidence requirement · implemented locally.** First replay the 64 saved
attempts with a separate decision for each reply. Require a valid
submission, a matching source, table, field and operation, confirmed
delivery before the answer and agreement on all counts. Distinguish a
missing call, an unconfirmed delivery and a mismatch. Hold unsupported
answers for review, including a correct guess. Test a genuine zero count,
an incorrect value after delivery, a wrong table and a clipped result.
The eight DKAN Gemma JSON cases should move from eight accepted on format
alone to five accepted with evidence, without rewriting a grade.

Then compare the original setup with an evidence requirement within
each protocol on both local portals and models. Use the same questions,
tool availability and budgets, counterbalance order and include unequal
category sizes. Report wrong answers accepted, correct answers held,
unknowns, confirmed results, calls and tokens per scheduled attempt.
Report any retry separately. A replay cannot predict model behavior.
A live run requires separate authorization and review.

Acceptance evidence in [test_grouped_evidence.py](../tests/test_grouped_evidence.py)
and the [study](../docs/verified-evidence.md) covers the following cases.

- `test_zero_and_disagreement`, `test_no_call_is_not_a_receipt` and
  `test_same_call_and_retries` exercise true zero, swapped groups,
  unsupported correct guesses, ordering and repeated queries.
- `test_gemma_replay_and_unknowns` and `test_study_rejects_unbound_protocol`
  check the eight-to-five example and protocol provenance.
- `test_both_formats_both_portals`, `test_rejects_mismatched_and_clipped_evidence`,
  `test_binding_shared_with_journey` and `test_contradictory_native_limit`
  exercise all three setups, source identity, receipt and missing data.
- `test_cli_review_exit_and_export` and `test_published_attempts` check
  status codes, grade preservation, report parity and the 128 decisions.

**4d.4 · One recovery opportunity · implemented locally.** Offer one
grouped query after a recorded no-call answer. Keep the earlier reply,
the new evidence and the recovery outcome distinct. Count format failures
and correct facts separately. A controlled test with initial tools
withheld measures recovery when a model has no ordinary misses.

Acceptance evidence in [test_grant_recovery.py](../tests/test_grant_recovery.py)
and the [paired study](../docs/evidence-recovery.md) covers these cases.

- `test_original_binding`, `test_reject_before_network` and
  `test_model_binding` refuse mismatched recordings, tool histories
  and provider identity before accepting results.
- `test_recovered_on_both_portals`, `test_no_second_query_or_guess`,
  `test_disagreement_format_and_stop` and `test_mismatch_and_unsent`
  check both formats, bounds, delivery, format, source and counts.
- `test_paired_totals` checks the original denominators and every retry
  in the three panels, including unknowns and remaining holds.

**4d.5 · Format recovery · implemented locally.** Check the earlier
receipt and the entire submitted answer. Permit one reply from the same
model with no portal access. Preserve all four counts, check compliance
and grade, and keep the earlier decision.

Acceptance evidence in [test_format_recovery.py](../tests/test_format_recovery.py)
and the [study](../docs/format-recovery.md) covers these cases.

- `test_matching_receipt_and_saved_facts`, `test_recorded_receipt_on_each_portal`
  and `test_invalid_input_before_provider` check the original evidence and
  reject unverified, ambiguous or already valid answers.
- `test_both_formats_portals_and_models`, `test_all_checks_required`,
  `test_refuse_tool_and_truncation` and `test_trace_cut_cannot_pass` check
  zero portal access, prompt isolation, strict grading and failure cases.
- `test_recorded_and_controlled_results` checks the three sets of examples,
  per-case outcomes, token totals and request counts.

## Reuse and boundaries

| Existing code | Observatory responsibility |
|---|---|
| [compare.load and parse](../src/opendata_agent_check/compare.py) | Use bounded schema validation. Keep check and task runs separate, each with its own identity. Flag different origins, platform paths, times or uncertain matches. Never infer that a finding caused a trial outcome. |
| [results.py](../src/opendata_agent_check/results.py) and [tasks/record.py](../src/opendata_agent_check/tasks/record.py) | Read findings, conditions, counts, pairs, trials and skips. Use local ordinals for display. Never expose answer-derived IDs or fingerprints. |
| [tracepage.read](../src/opendata_agent_check/tracepage.py) and [tasks/trace.py](../src/opendata_agent_check/tasks/trace.py) | Reuse digest, ordering, request ownership, cut and delivery checks. Digests detect mixed files but cannot authenticate a supplied run. Preserve the static renderer. |
| [compare.compare](../src/opendata_agent_check/compare.py) and [tasks/exposure.count](../src/opendata_agent_check/tasks/exposure.py) | Calculate eligibility and exposure in Python. Keep matching, grading and scoring logic out of the browser. |
| [results.write](../src/opendata_agent_check/results.py) and [tasks/solver.py](../src/opendata_agent_check/tasks/solver.py) | Keep offline reporting independent of collection. Change the event path only if live viewing goes ahead. |

**Privacy starts in phase 1.** Treat imported files as untrusted. Use a field
allowlist, bounded strings and counts, existing redaction and visible-character
handling. Embed data in an inert, safely encoded payload. Render text through
text nodes. Permit only bundled, hash-approved code and styles under a restrictive
content security policy. Disable external loads, connections and form submission.
No input-controlled links or markup. Never include keys, raw headers, expected
answers, refused call arguments or unsent URLs. Use exclusive owner-only output.

**Present changes visibility, not file contents.** An HTML file containing a
trace remains private even with its details collapsed. A correct answer can
itself be sensitive. Start stakeholder demos with invented data. A shareable
export that strips sensitive fields at generation time is a separate feature.

## A lighter workflow for this work

[CLAUDE.md](../CLAUDE.md) imports [AGENTS.md](../AGENTS.md).
[REVIEWERS.md](../REVIEWERS.md) assigns independent roles and model seats.
Keep the common guide and the independent perspective. The [Observatory exception](../AGENTS.md#observatory-workflow) applies here.

| Change | Fast feedback while working | Before merging |
|---|---|---|
| Copy, spacing, motion, layout only | Render the affected states. Check keyboard, reduced motion, narrow screen and projector layout. | One visual walkthrough and relevant smoke checks. Skip unrelated mutation sweeps and repeated review rounds. |
| Display logic and navigation | Focused unit tests, browser interaction checks and changed Python mutations. | One fresh review against acceptance examples, suite and installed-wheel smoke test. Full mutation run once on the integrated phase head. |
| Import, disclosure, script isolation, network, MCP or model behavior | Short threat review first. Reproduce hostile and partial inputs. Reverse-mutate protections. | Keep Full review, independent security audit, suite and full mutations. The first offline renderer belongs here because it runs script beside untrusted data. |

Use one short phase checklist and one PR per independently usable increment.
Record the acceptance example, test or screenshot, and unresolved risk together.
Keep a dated decision entry for durable changes. Combine routine plan-versus-diff
and usability checks into one fresh pass. Assign reviewers by role and
independence. Preserve the rule
that a finding needs reproducible evidence. Keep CI manual until release as today.

The last [reply limit change](reply-tokens-option.md) illustrates the tradeoff.
Three reviews found the same defect. A security review then caught a disclosure
risk in the proposed fix. Consolidate overlapping reviews of routine UI work,
and have a fresh reviewer check security fixes after they land on the branch.

The [mutation runner](../tools/mutation_check.py) already works on temporary
copies, so a second worktree is unnecessary for mutation isolation. It compiles
Python and runs a baseline suite even for a nonempty changed subset. A passing
mutation run cannot establish that JavaScript interactions work. Exercise them
in a browser and record the result. No new test dependency is assumed.

## Phase 1 acceptance checklist

The first increment uses the loopback fixture portals and the installed wheel.

| Acceptance example | Evidence target |
|---|---|
| Generate a CKAN page, then repeat with DKAN | `test_check_and_task_counts_match_fixtures` in `tests/test_observatory.py` using [fixture_portal.py](../tools/fixture_portal.py) and [tasks_table.py](../tools/tasks_table.py) |
| Only a check, only tasks, blocked access, unavailable MCP, missing trace | `test_independent_inputs_and_coverage` and `test_summary_never_invents_a_route` |
| Malformed input, hostile markup, secrets, existing file and symlink | `test_rejects_invalid_input_without_output`, `test_payload_is_inert_and_minimal`, `test_private_exclusive_output` plus a browser check for zero outbound requests |
| Installed distribution produces the same page away from the checkout | Extend the wheel smoke test using [wheel_tasks_check.sh](../tools/wheel_tasks_check.sh). Verify bundled assets and the unchanged static trace. |
| A presenter selects a result, enters Present, returns to the same result | Browser walkthrough at 1280 × 720 and 360 px wide, with keyboard and reduced motion. Update the README and reference in the same PR. |

## Work log

- 15 December · Full plan review of both increments. 3 received, 3 reproduced,
  0 dropped. See `tracepage.py` lines 178–191, 224–280 and 306–325. Exclude
  log URLs, bound playback by actual calls and preserve rows beyond a trace cut.
  Test credential-like values in imported text. Implementation and merge checks pending.
- 15 December · Phase 1 working increment. `tests.test_observatory` covers the
  fixture counts, independent inputs, blocked discovery, inert payload, private
  output, malformed files, summary-only reads, quoted queries, totals and judge
  estimates. 82 tests passed over Observatory, package and CLI. All seven new
  mutations failed their tests as intended. Installed wheel smoke passed on both
  portals. Security stage review received 3, reproduced 3, dropped 0. Fixed
  quoted query leakage, impossible totals and omitted judge usage. Integrated
  suite, browser review, second audit and full mutations remain merge gates.
- 15 December · Phase 2 working increment. The installed wheel created both
  scripted pages and a one-call MCP allowance example. `test_replay_groups_calls_and_keeps_only_display_evidence`
  covers grouped calls, refusals, truncation and privacy.
  `test_returned_but_never_delivered` and `test_file_and_trial_cuts_and_missing_requests`
  cover interrupted runs. `test_mixed_files_and_invalid_call_order_fail_closed`
  and `test_unmarked_gaps_and_contradictory_delivery_are_rejected` cover
  mismatched and contradictory evidence. `test_nested_secrets_and_unverified_dispatch_are_masked`
  covers ambiguous imports. Tests are in `tests/test_observatory.py`.
- Security review received 4, reproduced 4, dropped 0. Fixed missing-log
  disclosure, escaped credentials, inconsistent trial events and scripted
  wording. Fresh second audit received 2, reproduced 2, dropped 0. Fixed
  whitespace in quoted queries and contradictions after a stopped trial or
  in its verdict. Tested against synthetic input and four saved runs.
- Acceptance review received 3, reproduced 3, dropped 0. Previous from Outcome
  now follows the selected trial. Missing logs suppress transport notes.
  Affected items have a selector and stay visible in Present. An independent
  reviewer inspected the README and two exports. A live walkthrough with a
  stakeholder unfamiliar with the project is still outstanding.
- Browser walkthrough on loopback. At 1280 × 720, tightened Present after its
  controls initially fell below the viewport. At 360 px the page fit without
  horizontal scrolling. Checked keyboard activation and scrubbing, pause,
  replay to Outcome, switching between tabs, call and item selection in Present,
  and the summary without a trace. CKAN question 1 gave the same correct
  scripted answer with two Direct fetch calls and three MCP attempts. Guided
  fetch answered incorrectly after request 26 returned HTTP 200. The limited
  example's first result was never sent on. Only HTML was requested. Checked
  the reduced-motion CSS in the files. An OS-level reduced-motion walkthrough
  remains open.
- Validation on the working branches. The suite passed 1,655 tests. After the
  last limit labels were added, the 112 Observatory, CLI, package and static
  viewer tests passed, as did the installed wheel and all 20 new reverse
  mutations. The changed run killed all 68 affected CLI mutations and 17
  Observatory mutations. It also flagged a broken address mutation after an
  overbroad edit to the test manifest. Restored the original definition, checked
  that all 2,542 existing definitions match main, and reran the affected
  address mutation successfully. All 88 current changed mutations are covered
  across these checks. No full mutation sweep or merge yet.
- Before merging, run the integrated suite and full mutation set on the exact
  phase heads. Keep the independent stakeholder walkthrough and the device
  motion check open. No remote publication, dependency, paid or public run.
- 15 December · PortalScope rename. The package, command help, both reports,
  static trace and interactive header use the new identity. The pre-change
  package and export checks failed as expected. All 1,656 tests passed and
  seven focused reverse mutations were killed. The installed wheel passed
  the task, MCP and validation scripts, opened an earlier CKAN recording and
  reported the same version under both commands. Checked keyboard entry to
  Present at 1280 × 720 and Evidence and Portal checks at 360 px with no
  horizontal overflow. The rename adds no motion. The full phase mutation
  sweep and device motion check remain open.
- 15 December · Integrated the PortalScope repository move. All 1,657 tests
  passed in the renamed checkout. The editable install and clean wheel both
  report the new source address. The new URL mutation failed as intended.
  The standalone branch review and tests are in [repository-move.md](repository-move.md).

- 15 December · Planned guidance visibility. Checked the eight groups of
  distinct-amount outcomes and delivery counts against the local experimental
  records. A separate offline design concept exercised both note settings and
  all 24 stage selections, keyboard access, the method dialog and 1280 × 720,
  1024 × 650 and 360 × 760 layouts. The concept is static between selections
  and contains no motion. All 1,661 tests passed. No affected mutations or
  stage review for this documentation change. The concept remains separate
  from the viewer. Measurement and stakeholder acceptance are still open.

### 15 December 2026 · Phase 3a local implementation

- **Discovery and interpretation.** `test_search_then_dataset_wrong_and_control`
  verifies a search match across replies, same-reply exclusion, a wrong answer
  after delivery and a correct control. `test_scope_and_ambiguity` covers
  blocked routes, supplied IDs, portal subpaths, unrelated queries and masking.
- **Delivery.** `test_grant_boundary_and_totals` checks both sides of the
  input cut, a shortened trace excerpt, late delivery, decline, control, and
  the CLI and static totals. `test_timing_dispatch_and_uncertainty` covers
  timeouts, provider errors, known unsent results and confirmed retries.
  `test_bad_or_missing_evidence` and `test_legacy_and_summary` cover mixed
  files, missing logs, mismatched actions, strict counts and unknowns.
  `test_walkthrough` checks the four scripted cases in the
  [reproducible demonstration](../tests/guidance_demo.py).
- **Reviews.** Threat review 5 received, 5 reproduced, 0 dropped. Security
  review 7 received, 7 reproduced, 0 dropped. Acceptance review 4 received,
  4 reproduced, 0 dropped. Fresh audit 3 received, 3 reproduced, 0 dropped.
  Fixed uncertain dispatch, incomplete evidence, retry handling, query scope,
  supplied ID lists, portal subpaths, plain-text matching, request chronology,
  outcome attribution, stage navigation and summary totals. The existing
  request log stays redacted. Tracking adds no model or portal requests.
- **Browser.** Checked keyboard selection, staged reveals, pinning, exact
  Evidence navigation, playback, summary-only totals and legacy unknowns.
  The two delivery strips fit in Present at 1280 × 720 and 1024 × 650.
  The 360-pixel layout stacks without horizontal overflow. The guidance
  components have no active animation. Device-level reduced motion and
  a live walkthrough with an unfamiliar stakeholder remain open.
- **Local checks.** Installed wheel smoke passed on CKAN and DKAN and
  generated a tracked grant replay away from the checkout. The affected
  mutation run killed 319 of 321 before a stale target and a weak boolean
  case were corrected. All 15 guidance mutations, including those two and
  two new audit cases, were then killed on the revised code. The full
  repository mutation sweep remains a pre-merge check.
  All 1,668 unit tests passed locally, including 83 focused checks.
  The stricter boolean fixture also passed its focused rerun. No real models
  or external portals were called.

### 15 December 2026 · Phase 3b local implementation

The [scripted walkthrough](../tests/guidance_demo.py) writes the original
Guidance export plus a separate source file and Digital Twin export. Only
the known synthetic FY 2025 fixture is supported. No new model requests,
runtime dependencies, real portal snapshots or changes to the grading path.

| Acceptance case | Evidence in [test_grant_twin.py](../tests/test_grant_twin.py) |
|---|---|
| 202 grants, 200 values, 100 unique on the first page, both pairs and links to the correct requests | `test_verified_counts_and_links` |
| CLI and static totals, owner-only output and opt-in | `test_opt_in_cli_and_static` |
| Reject stale or reordered sources, wrong resource, mixed recordings and hostile inputs | `test_version_order_resource_and_recording`, `test_malformed_source_is_not_echoed` |
| Keep replay available without a source or sufficient query evidence | `test_missing_log_or_wrong_query`, `test_missing_source_and_conflicting_question`, `test_query_projection_conflict` |
| Conflicting grade, question, transport, answer or verdict | `test_reserialized_snapshot_and_conflicting_grade`, `test_inconsistent_trace_and_transport`, `test_short_response`, `test_contradictory_reply`, `test_stale_question_or_decline`, `test_wrong_answer_link` |

- Threat review 4 received, 4 reproduced, 0 dropped. Use a single read of the
  recording, match actual task fetches separately from grading, check transport
  truncation and accept only the bounded fixture format.
- Security review 4 received, 4 reproduced, 0 dropped. Verify the exact question
  and grade fingerprint, projected fields, transport metadata and canonical
  column order. Acceptance review 2 received, 2 reproduced, 0 dropped.
  Verify the three fixture response sizes and give row count its own explanation.
  Fresh audit 1 received, 1 reproduced, 0 dropped. Require consistent question
  eligibility, numeric answer, final reply and verdict.
- Browser walkthrough covered the 100-row reveal, all 202 marks and both arcs,
  both pair selectors, grouping, condition and question changes, request links
  to Evidence, returning to the selected pair and missing-source fallback.
  Keyboard activation worked. The 360 px layout stacked without horizontal
  overflow. Present controls fit at 1280 × 720 and 1024 × 650. The Twin adds
  no animation. Device-level reduced motion and a live stakeholder walkthrough
  remain open.
- Installed-wheel smoke passed on DKAN and CKAN. The installed CLI built a
  byte-identical Twin away from the checkout. Of 152 affected mutations,
  151 were killed on the initial run. A stale field-check target was repaired.
  The focused rerun killed all 18 Twin mutations, including that target and
  six added after review. Together these runs cover all 158 affected cases.
  The full repository mutation sweep remains a pre-merge gate.
  All 1,681 unit tests passed locally, including 65 focused checks.

### 15 December 2026 · Phase 4 local implementation

[Compare saved runs](../docs/reference.md#compare-saved-runs) uses one
Python projection for the terminal, script-free text and interactive view.
[Run the stakeholder rehearsal](../README.md#show-a-portal-change-to-stakeholders)
with the synthetic fixture. A conditional test double implements the same
rule on all three runs. The example does not establish a model effect.

| Acceptance case | Evidence in `tests.test_observatory_comparison.Comparison` |
|---|---|
| Common pairs, delivery, cut example and whole-condition path totals agree with the CLI | `test_pairs_and_exposure_match_cli` |
| A repeat removes a completion without shrinking the original schedule | `test_repeat_dropout_changes_common_only`, `test_repeat_must_match` |
| Separate findings and differences in sampled datasets | `test_coverage_separate_and_inert`, `test_ambiguous_findings_refused` |
| Stale questions, changed answers and unknown fingerprints | `test_stale_changed_and_missing_answer_excluded` |
| Model mismatch and independent sets | `test_mismatch_and_independent_sets` |
| Unread paths, unrelated notes, missing labels and uncertain destinations | `test_unread_path_and_unrelated_note`, `test_verified_log_counts_parsed_fetches_and_rejects_ambiguous_paths`, `test_ambiguous_purpose_and_masked_version` |
| A completed abstention stays distinct from a wrong answer | `test_no_answer_stays_distinct` |
| Reject mixed options, prevent forged terminal lines | `test_fail_closed`, `test_cli_labels_stay_on_one_line` |

- Threat review 6 received, 6 reproduced, 0 dropped. Verified single reads,
  bounded projections, whole-log attribution, repeat eligibility and playback
  reset. The shared matcher now excludes missing fingerprints.
- Security review 6 received, 6 reproduced, 0 dropped. Count parsed log entries
  even with escaped keys or values. Withhold uncertain or masked path counts.
  Collapse terminal line breaks, reject duplicate check or item identifiers
  and empty snapshot options, and distinguish unsent requests.
- Acceptance and usability review 5 received, 5 reproduced, 0 dropped.
  Name roles in exclusion notes, label whole-condition requests, show dates
  and limits, give the navigation tab a unique ID and preserve abstentions.
- Fresh audit 2 received, 2 reproduced, 0 dropped. Suppress reformatted
  version strings in notes and treat missing request purpose as unknown.
- Browser checks covered matched answer links, keyboard activation, pin focus,
  model switching, a mismatched set with no score, direct and guided fetch,
  returning from Before, After and Repeat, and opening the checks separately.
  At 1024 × 650 the Present caption ended at 619 px. At 360 px the cards
  stack with no horizontal overflow. The comparison introduces no motion and
  retains the reduced-motion stylesheet. Device-level reduced motion and a
  live stakeholder rehearsal remain unverified.
- Installed wheel smoke passed for both DKAN and CKAN and the installed
  command produced a byte-identical three-run comparison outside the checkout.
  The first changed run killed 326 of 327 mutations. One matcher target needed
  a more specific anchor after review. A focused pass also exposed a weak
  terminal line test. After both fixes all 100 revised and related targets
  were killed. The combined runs cover all 336 affected mutations. The full
  repository sweep remains a pre-merge gate.
- Private spot check of the existing grant recordings used the first A, B
  and restored A runs (01, 02 and 04) for each completed model in each
  layout. The viewer preserves unknown delivery on those older recordings.
  For aggregate results use the [whole experiment](../docs/ckan-guidance-results.md).
- All 1,694 local tests passed, including 118 focused tests. The working
  increment stays local pending the integrated pre-merge checks.

### 15 December 2026 · Integrated validation of Phases 1 through 4

The local integration head `fd0a297` includes local `main` at `5976fc2`
and all four Observatory phases. Its tree matches `b2e5cae`. There were
no conflict resolutions or changes to the application, tests or schema.

| Gate | Evidence on the integrated head |
|---|---|
| Unit suite with validation extra | `python -m unittest discover -s tests -t .` passed all 1,694 tests |
| Full reverse mutation sweep | `python tools/mutation_check.py` killed 2,629 of 2,629 mutations with no broken targets |
| Installed package | Built from a clean archive offline. Both `tools/wheel_tasks_check.sh` and `tools/wheel_mcp_check.sh` passed for DKAN and CKAN |
| Export parity | The installed CLI outside the checkout and the source checkout produced byte-identical Guidance, Digital Twin and Compare pages |
| Browser | Tested the installed examples with keyboard navigation. Verified the CKAN refusal, DKAN checks, a stopped MCP trial, guidance cut and delivery, both repeated grant amounts, the grouping calculation, paired answer links, the baseline repeat and switching methods. No console errors were recorded |

The prior review tallies and device limitations remain applicable to the same
code. No hosted jobs, release or remote merge were part of this validation.

### 15 December 2026 · Tracked CKAN replication

[Results and presentation guide](../docs/ckan-guidance-tracked.md) for
the two local models. The wrapper changed the tool response in memory.
It left the application, CKAN and the grader unchanged.

- Protocol review received 3 findings, reproduced 3 and dropped 0. Checked
  all 202 rows in order, allowed 200 requests per block to cover setup and
  eight trials of up to eight tool calls, and tracked the same complete
  example in every block.
- Security review received 2 findings, reproduced 2 and dropped 0. Checked
  the model identifier on each parsed response and flagged blocks with
  no completed distinct-count trials. The fresh audit received 1 finding,
  reproduced 1 and dropped 0. Count replies only after provider validation.
  Rehearsed both orders with simulated replies against local CKAN.
- The 12 recordings contain both expected question fingerprints, one set of
  limits and 96 scheduled trials. All logged connections stayed on loopback.
  Verified guidance timing against the input seen on confirmed model turns
  and checked the reported model on all 287 replies. Rechecked the original
  rows and note after the last block.
- Both comparison pages agreed with the Python comparison on eligible pairs
  and exclusions. The installed CLI reproduced both pages byte for byte.
  Gemma had no matching completions across all three runs of either order.
  Keep the recordings and interactive replays private.

### 15 December 2026 · DKAN replication and comparison with CKAN

[Cross-portal results and limits](../docs/dkan-guidance-tracked.md).
The same local models, question templates, sampling settings and budgets
were used with each portal's adapter. No runtime or schema changes.

- Plan review received 2 findings, reproduced 2 and dropped 0. Keep
  `results` before `count` when moving `schema`. Measure the first matching
  grouped request separately from the CKAN-specific distinct flag.
- Security review received 2 findings, reproduced 2 and dropped 0. Retain
  the native label for audit, correct late delivery in the study summary
  and suppress a conflicting native export. Limit query claims to the
  indexed example syntax. DKAN accepts other forms.
- Fresh audit received 0 findings. The rehearsal used 16 simulated
  conversations against local DKAN. All eight records-first examples
  arrived after the grouping request and all eight fields-first examples
  arrived in time. The audit confirmed the export guard on simulated data.
- All 12 saved DKAN blocks matched the CKAN model and task settings.
  Rechecked the 202 rows in order, 200 grouped amounts and original
  dictionary after the run. The 96 recorded DKAN attempts include 42
  stops at the data limit. One additional launch stopped without a
  recording and was repeated in full. No timing conflicts were found
  in the real recordings. Both exports agreed with the paired CLI counts.
  The installed CLI reproduced both exports byte for byte. All 86 focused
  regression tests passed. Verified both questions and keyboard switching
  in the aggregate brief. Keep recordings private.

### 15 December 2026 · Gemma page-size study

[Results, controls and limits](../docs/gemma-page-size.md). Private local
experiment with the existing task runner. No changes to the runtime.

- Protocol review received 3 findings, reproduced 3 and dropped 0.
  Earlier explicit 100-row requests motivated a matched pair with the
  limit omitted from the guide. Validate original requests, keep the
  original arguments in history and distinguish server rows from
  delivery of the note and the count.
- Security review received 2 findings, reproduced 2 and dropped 0.
  Check the exact bounded result from the grant table before crediting
  a visible count. Reject skipped trials and provider errors on resumption
  as well as initial inspection.
- Fresh audit received 0 findings. The final rehearsal used 64 simulated
  trials against the two local fixtures. Verified omitted limits, explicit
  overrides, visible and clipped counts, and the transport error guard.
  All 251 focused tests passed.
- Recorded and audited 18 eight-attempt blocks. Kept four scheduled
  attempts per question visible even when there were no shared finished
  attempts for the paired view. Rechecked both fixtures after the runs.
  Verified the controls against actual limits and returned page sizes,
  and checked every result against the saved task and request logs.

### 15 December 2026 · Gemma distinct count

[Results and method](../docs/gemma-distinct-count.md). Private experiment
on the same two local fixtures. No change to the supported tool set.

- Protocol review highlighted two checks. Reproduced both in the earlier
  harness and tracker. The CKAN scalar requires an explicit non-estimated
  total. A separate check follows the named operation from model choice
  through delivery because field guidance tracking covers ordinary fetch.
  Received 2, reproduced 2, dropped 0.
- Security review received 0 findings. Fresh audit received 0 findings
  on the study design, audit script and first 16 trials. Tested a changed
  count, invalid fields, IDs, extra arguments, missing or estimated totals
  and malformed data. Rehearsed 32 trials with simulated replies, including
  recovery after an invalid call. All 305 focused tests passed.
- Checked all 64 scheduled trials and 140 replies against the recordings,
  log hashes, declared limits and questions. Verified 16 exact scalar
  deliveries and rechecked both fixtures after the study. All four
  private before/after exports matched the installed CLI byte for byte.
  Verified every attempt marker and score in the shareable brief, both
  questions, keyboard switching and the expanded round breakdown.

### 16 December 2026 · Five aggregate operations across models

[Results and methodology](../docs/model-aggregates.md). A private
experiment with two local models, two portal fixtures and five questions.
No change to the supported tools.

- Protocol review received 2 checks, reproduced 2 and dropped 0. Set
  numeric tolerance to zero for the rounded average. Match group labels
  before ordering the counts. Two categories have the same count.
- Security review received 1 reporting finding, reproduced 1 and
  dropped 0. The standard tracker follows the amount field. Verify
  delivery separately for the award type field in the bounded input.
- Fresh audit of the first 20 attempts received 1 additional reporting
  finding, reproduced 1 and dropped 0. Check the complete final reply
  for differently formatted counts even when no answer line was parsed.
  Keep that diagnostic apart from primary scores.
- Verified all ten native queries against the seeded grants. Corrected
  the expected DKAN source count and a guide assertion during rehearsal.
  Passed 40 scripted trials, including invalid arguments and recovery.
  Checked alternate returned values, group labels, malformed results,
  truncation and rounding. All 305 focused regression tests passed.
- Recorded all 160 attempts and checked all 452 model replies. All 80
  matching aggregate results reached the model. Both fixtures passed
  their post-run checks. Reconstructed the DKAN minimum preview with
  both observed request forms. Verified all four private comparison
  exports against the installed CLI. The aggregate-only brief passed
  checks for every outcome, score and tool diagnostic. Checked both
  scorecards and keyboard expansion in the browser.

### 16 December 2026 · 4a · DKAN minimum Digital Twin

The [standalone demo](../docs/reference.md#dkan-minimum-digital-twin)
covers the fixed visibility example. General visibility capture, aggregate
readiness checks and answer diagnostics remain planned.

| Acceptance example | Evidence |
|---|---|
| Reproduce all 202 amounts in ID order and the recorded limit | `MinimumDemo.test_amount_positions` checks every position against the pinned sample. Locally matched the four saved preview prefixes, lengths and outcomes plus the four separate tool outcomes. |
| Distinguish what the agent could read from a hypothetical longer input | `MinimumDemo.test_reconstructed_minima` and browser checks at zero, 20,000, 32,523, 32,524 and 35,213. Including the closing quote on row 188 changes the minimum from $16,500 to $13,000. The recorded grades stay 0/4 and 4/4. |
| Export a self-contained case with no private run | `MinimumDemo.test_standalone_export` and `test_isolation_and_fallback` cover all incompatible inputs, existing files, permissions, content hashes, restrictions and static evidence. The installed wheel outside the checkout produced a byte-identical page. |
| Present by keyboard, on a projector and on a narrow screen | Exercised steps, restart, Escape, presets, range keys, evidence and accessible status in the browser. Checked 1280 × 720 and 390 × 844 layouts. Verified the fallback with scripts blocked and the reduced-motion rules forced on a preview copy. |

Review tallies are received / reproduced / dropped.

- Threat review 0 / 0 / 0. Keep recorded events, reconstructed values and
  hypothetical cutoffs separate. One successful trial asked for the maximum first.
- Security 0 / 0 / 0. The static case reads no trace or run directory.
- Acceptance and usability 3 / 3 / 0. Removed the opening answer from the
  chart description, added the updated dollar value and row to the slider
  and live status, and verified the new reference link. Rechecked in the browser.
- Fresh audit 1 / 1 / 0. Verified the study’s serialization step. Label the
  35,213 characters as prepared tool data and the 1,003-character prefix as
  schema and field notes. No claim about the model’s internal reasoning.

All 31 focused tests and all 1,698 suite tests passed. The changed
mutation check killed all 84 affected mutations, including four new
cases. The full sweep remains an integrated pre-merge gate. This local
increment made no external requests and ran no models.


### 16 December 2026 · 4a · Planning reusable data visibility

Reviewed the two DKAN examples against the saved study and checked the
CKAN short page. Both platforms returned 10 of 202 on the selected short
requests. The saved CKAN excerpt and prepared tool data differed in length
even without a field cut. Capture at message preparation and verify dispatch
later. This entry records planning only. No new capture or CLI flag shipped.

Six existing minimum, dispatch and ambiguity tests passed. The trace reader
accepted all three saved runs and the new documentation links resolved.

### 16 December 2026 · Phase 4a.1 and 4a.2 · Scripted fixtures and capture

[Usage and field definitions](../docs/tasks.md#tracking-data-visibility)
cover the new opt-in measurement. Run `python -m unittest tests.test_data_visibility`
to exercise both fixtures. The script supplies a fixed answer. These are
tests of the data path and give no new model accuracy results.

| Scripted call | Rows returned | Prepared characters | Kept characters | Complete amounts | Total in preview |
|---|---:|---:|---:|---:|---|
| DKAN short page | 10 | 3,015 | 3,015 | 10 | Yes |
| DKAN full response | 202 | 35,213 | 20,000 | 113 | No |
| CKAN short page | 10 | 2,010 | 2,010 | 10 | Yes |
| CKAN full response | 202 | 36,038 | 20,000 | 112 | No |

The synthetic DKAN layout matches the study’s prefix and response lengths
with placeholder metadata. The CKAN layout includes a row ID and uses
different field ordering. These cutoffs depend on serialization, data and
guidance. Neither is a platform limit.

| Acceptance case | Passing evidence in [test_data_visibility.py](../tests/test_data_visibility.py) |
|---|---|
| Measure the actual prepared message | `test_scripted_boundaries` checks the exact input, two independent cutoffs, the DKAN row 188 amount ending at character 32,524 and the shorter saved excerpt. |
| Keep capture independent from guidance, prompts and grades | `test_tracking_parity` compares requests, histories, usage and trial outcomes with tracking off, rows only, a selected column and both trackers. |
| Preserve calls, timing and uncertainty | `test_retry_and_delivery`, `test_calls_on_same_turn_keep_separate_counts` and `test_failed_measurement_preserves_guidance` cover rejected requests, retries, sibling calls, provider failure, an unsent result and a failed observer. |
| Separate rows, complete values, nulls and totals | `test_structural_boundaries`, `test_totals_and_empty_page`, `test_unknown_bodies` and `test_request_scope` cover nested values, Unicode, cuts, totals, independent filters and malformed input. |
| Bound the new recording fields | `test_configuration`, `test_invalid_config_before_requests`, `test_reader_rejects_invented_facts`, `test_canonical_request_and_protected_counts` and `test_trace_owner_masks` cover opt-in, identity, count relationships, numeric secrets and owner-only redaction. |

Review tallies are received / reproduced / dropped.

- Threat review 0 / 0 / 0. Required independent measurement, strict
  matching, bounded facts and reader compatibility from the start.
- Acceptance 4 / 4 / 0. Reproduced canonical URL mismatches, conflicting
  paging parameters, contradictory DKAN envelopes and non-JSON constants.
  Reused the canonical fetch destination, refused ambiguous paging, checked
  response identity and limited parsing to prepared JSON.
- Security 2 / 2 / 0. The URL finding overlapped acceptance. Escaped
  digits in plain text could become a protected number. Reject unsupported
  media and recheck numbers after conversion.
- Fresh audit 2 / 2 / 0. A session ID could reappear in a count or mask
  the tool name needed by the reader. Apply the trace owner’s additional
  masks before attachment and omit observations for a masked fetch name.

The installed wheel passed all 14 new tests outside the checkout. Both
tracked samples opened through the replay reader. All 16 prior study
recordings (160 trials) opened without inferred measurements. New coverage
facts remain private in the trace. Cross-checks against the request log
and the common CLI and viewer summary belong to 4a.3. Presentation follows
in 4a.4. No portal deployments or real-model runs were made.

All 1,712 tests passed, including 132 focused tests. The first targeted
mutation check exposed a test gap. An invalid tracking file masked the
missing trace requirement. A valid file now exercises that case. The
changed run killed 315 of 315 mutations. The focused rerun killed all
31 new mutations, including the three later session guards, for 318
distinct affected mutations covered. The follow-up audit verified both
session fixes, including round trips for unrelated sessions. The full
mutation sweep remains an integrated pre-merge gate.

### 16 December 2026 · Phase 4a.3 and 4a.4 · Data visibility in the Observatory

Local implementation on `codex/observatory-data-visibility`. The trace
reader checks call order and corroborating requests. One projection supplies
the CLI, text fallback and viewer. **Journey → Data visibility** opens
the first measured call where possible. **Present** reveals Request,
Response, Preview and Delivery. **Evidence** keeps all four together.
**Compare** shows both previews for the selected ordinal and retains
**Answer quality** for the existing matched cohort.

| Acceptance item | Verified evidence in `tests/test_observatory_visibility.py` |
|---|---|
| Show the first loss and distinguish the saved excerpt | `test_separate_page_preview_and_reply` verifies 10 of 202 rows with 10 values intact, then 113 of 202 values. A compact response fits despite a shortened trace excerpt. |
| Compare the same attempt and preserve the grade | `test_matched_roles` checks 113, 202 and 113 values in Before, After and Repeat. The scripted reply stays wrong. |
| Keep each reply and call separate | `test_dispatch_and_retries` covers 112 CKAN values, same-turn calls, error and retry, budget stop, provider failure and rows alone. |
| Handle incomplete recordings and unsupported totals | `test_withheld_or_untracked`, `test_cut_has_no_invented_absence`, `test_cut_after_call` and `test_uncertain_totals_and_nulls` check the disclosure boundary, interrupted runs, filtered and aggregate queries, body cuts and nulls. |
| Reject mismatched logs and impossible evidence | `test_contradictory_request`, `test_contradictory_trace`, `test_scope_truncation_and_media` and `test_contradictory_table_media_and_density` exercise edited files with recomputed log digests. |

Review tallies are received / reproduced / dropped.

- Threat review 0 / 0 / 0. Check sequence, masked identifiers, missing
  logs, dispatch and call selection before presenting a count.
- Security 6 / 6 / 0. Reproduced misleading scope, clipped and oversized
  query handling, contradictory media, an invalid limit described as
  absent and a cut trace treated as evidence of absence. Bound parsing,
  check the visible parameters, withhold unverifiable measurements and use
  uncertainty labels.
- Acceptance and cold read 4 / 4 / 0. Suppress the page ratio for a
  one-row aggregate reporting 202 source rows. Restore all four stages
  and the guidance controls in Evidence. Label incomplete recordings in
  the walkthrough and CLI.
- Fresh audit 3 / 3 / 0 and follow-up 2 / 2 / 0. Check retained media
  against the tool note and the visible DKAN path against intact arguments,
  even when a query value is masked. Bound row and value counts by the
  shortest possible prepared representation. Regression tests cover
  all five examples.

Browser checks covered 1280 × 720 and 390 × 844, keyboard stepping across
calls, Escape, Present, a forced reduced-motion stylesheet, a script-disabled
frame, two questions and access methods, an unmeasured first call, missing
log, legacy replay and a budget stop. Checked both guidance and data in
Evidence. Selected call 2 across Before, After and Repeat, switched back
to Compare, then checked Answer quality and the restored baseline.

The installed wheel passed 38 tests outside the checkout. All three
scripted DKAN, CKAN and matched comparison HTML exports were byte-identical
to the browser-tested files. Checked both content security hashes. All
16 older study recordings (160 trials) opened without inferred counts.
The synthetic comparison changes the row projection while holding the
scripted reply fixed. No new model run, deployment or change to grading.

All 1,723 suite tests passed. The first mutation pass exposed an
unrelated guidance rejection masking a skipped request. The revised
fixture isolates that guard. The changed run killed 215 of 215 mutations.
A focused rerun killed 45 of 45, including both later audit guards.
The combined set covers all 217 affected IDs. The full project mutation
sweep remains an integrated pre-merge gate. Source identity, row order
and model reasoning still require evidence beyond these counts.

### 16 December 2026 · Real-model compact responses

[Findings, protocol and presenter notes](../docs/compact-responses.md).
The requested local comparison tested the smallest grant with both
trackers active. Full rows yielded 2/16 correct answers and compact
rows yielded 9/16. A separate fixed-history diagnostic yielded 0/8
and 7/8. All recordings and experiment scripts remain private.

- Verified the seeded tables, native queries and original metadata
  before each block and after testing. Checked trace digests, model
  identities, local origins, initial prompt hashes, counts, answer
  grades and delivery across 32 trials and 82 model replies.
- Checked both 10-row and 500-row histories against the prepared
  fields for 16 additional model answers. Confirmed the row 188
  boundary independently of the saved excerpt.
- Verified the scheduled scores and script and style hashes in four
  private comparison exports. Opened the DKAN and CKAN examples in
  the browser. Checked the standalone brief at projector and phone
  widths and opened its controlled results from the keyboard.
- No production portal, runtime code or grading changes. The real
  CKAN envelope fits 104 full-record amounts in the matched example.
  Keep the separate scripted fixture's 112-value boundary labeled.

### 16 December 2026 · Compact records, pagination and aggregate tools

[Study and presenter notes](../docs/compact-pagination.md). Both models
tested the minimum question on both local fixtures. Compact alone scored
7/16, a page warning 8/16, aggregate tools 16/16 and both changes 16/16.
In 16 separate checks with a first page already open, the models chose
the minimum operation next and answered correctly every time.

- Verified the grant fixtures and five native aggregate queries, model
  identities, loopback destinations, initial prompts, recorded delivery,
  grades and page counts across 64 trials and 153 model replies. Matched
  first-page inputs within each portal for 32 additional model replies.
- Checked 16 private Observatory exports against the scheduled scores
  and verified their script and style hashes. Opened both portal comparisons
  in a browser. Checked the standalone brief at 1280 and 390 pixels wide
  and expanded the follow-up results from the keyboard. All 38 focused
  visibility and comparison tests passed.
- The experiment changed only the private client. The page warning had
  no opportunity to help when models called the operation immediately.
  Avoid generalizing from one question or attributing the combined score
  to the warning. Experiment scripts and raw traces remain private.

### 16 December 2026 · Sum, average, maximum and grouped counts

[Findings and presenter notes](../docs/compact-operations.md). Across
both models and both local portals, dedicated tools raised strict numeric
scores from 35/96 to 95/96. With tools, 16/32 grouped answers passed and
the other 16 contained all four counts without the required answer line.

- Checked the fixtures, native queries, input hashes, local origins, model
  identities, tool delivery, grades and token totals across 256 attempts
  and 752 model replies. Kept all 15 limit stops in the denominators.
- Verified 64 private comparison exports, script and style hashes, replay
  links and 100 displayed scores. Checked the five brief views, keyboard
  interaction, projector and phone layouts, and DKAN and CKAN replays.
  All 38 focused visibility and comparison tests passed.
- A warning reached only one attempt with both changes. The combined
  result cannot isolate the warning's effect. Grouped content remains
  a separate diagnostic. No shipped code or portal changes.

### 16 December 2026 · 4a.5 · CKAN maximum Digital Twin

[Presenter guide](../docs/reference.md#ckan-maximum-digital-twin).
Verified the eight ten-row responses, all 80 delivered amounts, the
submitted answer and both sets of four trial outcomes against the saved
local study. Each warning suggested a full request. The featured attempt
answered after call eight. A separate attempt reached the tool limit.

- `MaximumDemo.test_source_and_pages` pins the ordered fixture and checks
  each running high. `test_unfetched_maximum` checks the $14,500 difference
  and the boundary at rows 80, 87, 88, 90 and 202. `test_standalone_export`
  and `test_isolation_and_fallback` check CLI isolation, private file modes,
  hashes, offline content and the text fallback.
- Browser checks covered all steps, buttons, slider keys, restart, Escape,
  reduced motion, scripts disabled and the existing DKAN minimum reveal.
  At 1024 × 650 the last two controls originally extended below the frame.
  After tightening the layout all four steps fit, with the lowest button
  ending at 616 px. Also checked 1280 × 720 and 390 × 844.
- Independent reviews (received / reproduced / dropped) were threat
  0/0/0, security 0/0/0, acceptance 2/2/0 and fresh audit 0/0/0.
  Present hid the attempt identity and call eight could confuse its
  $957,000 page high with the $977,000 running maximum. Verified the
  opening label and both named amounts in the corrected walkthrough.
- The source slider cannot predict a model reply. The four direct maximum
  calls used experimental client tools with the same CKAN fixture. No
  portal edits, new model calls, trace imports or grading changes.
- Verification passed for 22 focused tests, all 1,727 suite tests and
  89/89 affected mutations including six new cases. Eight demo tests
  passed against the installed wheel. Both installed exports matched
  the checkout byte for byte. The integrated full mutation run remains
  a pre-merge check.

### 16 December 2026 · 4b.1 · Native aggregate inventory

Driver: Codex. [CLI and findings](../docs/reference.md#aggregate-inventory).
Both local fixtures returned six verified results. DKAN advertised five
expression operators and a grouping route. CKAN advertised distinct
search and a general SQL route. Both returned 200 distinct amounts,
$96,494,500 total, $477,695.54 average, $13,000 minimum, $991,500 maximum
and the same four labeled counts. Each source check covered 100 + 100 + 2
awards. The CLI and installed wheel produced byte-identical reports.

- `Inventory.test_both_native_paths` checks fixed GETs, route evidence
  and exact values. `test_disabled_sql_independent_distinct` simulates a
  missing SQL action. One SQL request established unavailability for
  five operations. The distinct query still verified. No endpoint changed.
- `test_first_refusal_stops_followups`, `test_robots_and_redirects` and
  `test_estimated_and_unconfirmed_totals` distinguish refusals, untested
  calls and estimates. `test_query_success_is_separate_from_accuracy`
  preserves well-formed mismatches. Source, null, tie, rounding and group
  cases are in [the same suite](../tests/test_aggregates.py).
- Independent reviews (received / reproduced / dropped) were plan and
  threats 4/4/0, security 4/4/0, fresh audit 1/1/0, acceptance 2/2/0.
  The plan review identified redirect, parsing, SQL independence and
  advertisement risks. Verified loopback pinning, no redirects, strict
  JSON and independent operation and route evidence.
- `test_disagreeing_evidence` and `test_dkan_source_identity_and_grouping`
  guard the fixes for an impossible sample amount, conflicting SQL or
  table identifiers, an unrelated unknown action and an unrelated action
  name in help text. `test_conflicting_query_echoes` guards flags, scope
  and projections. Contradictory replies previously verified even when
  they explicitly disabled distinct selection or described joined data.
  The corrected checks rejected those examples and both fixtures passed.
- This pilot supplies the table and verifies the projected source before
  querying it. It cannot prove an atomic snapshot, unaided agent discovery
  or successful delivery to a model. Those trials remain separate. The
  DKAN fixture was returned to its stopped state. CKAN remained running.
- Validation passed for 160 focused tests and all 1,741 suite tests.
  The changed run killed 95/96 mutations. The running check had loaded
  the previous DKAN schema target before the single-resource fix.
  The final inventory run killed all 28 including that updated target.
  The union covers all 100 affected IDs with no survivors. The complete
  repository mutation run remains an integrated pre-merge check.

### 16 December 2026 · 4b.2 · Agent paths

Driver: Codex. [CLI](../docs/reference.md#aggregate-agent-paths) and
[measurements](../docs/aggregate-paths.md). The offline reader processed
320 compact trials and 32 earlier Gemma distinct-count trials. The
installed wheel reproduced all 352 records and both scripted reports.
In the compact studies, named tools yielded 156 direct successes, 159
confirmed receipts and 143 strict passes in 160 attempts. Guided fetch
yielded 39 confirmed receipts, 46 unknowns and 61 strict passes in 160.

- `AgentPaths.test_matched_routes` checks 42 scripted attempts on DKAN
  and CKAN. Each setup covers all six operations plus a maximum with the
  ID withheld. Checks include metadata receipt, a one-call maximum,
  a delivered sum followed by an average retry and an unconfirmed
  minimum. `test_wrong_operation_regression` covers the DKAN average
  miss. `test_unreceived_and_simultaneous_calls` separates turns.
- `test_missing_recordings_preserve_schedule` and
  `test_missing_call_cannot_prove_first_choice` preserve unknowns.
  `test_wrong_value_is_not_delivery` and
  `test_response_does_not_prove_a_final_answer` separate exactness,
  dispatch, final submission and grade. `test_cli_gives_only_bounded_facts`
  checks both output formats and rejects raw evidence in the export.
- Independent reviews (received / reproduced / dropped) were plan and
  threats 4/4/0, security 6/6/0, fresh audit 3/3/0 and acceptance 0/0/0.
  The plan review identified incomplete denominators, unrecorded offers,
  uncertain dispatch and ambiguous matches. Retained all scheduled
  outcomes, separated setup declarations and kept unsupported facts null.
- Security and audit fixes cover mismatched models, versions, questions,
  guidance and budgets, duplicate evidence, records with missing logs,
  contradictory query fields and invalid final answers. See
  `test_cannot_pair_different_budgets_models_guides_or_questions`,
  `test_duplicate_and_incomplete_runs`, `test_missing_log_still_checks_identity`,
  `test_native_identity`, `test_untrusted_call_evidence` and
  `test_rejects_mismatched_setups`. The auditor rechecked all three
  findings and a separate origin observation (1/1/0) after the fixes.
  `test_scripted_origin_must_be_a_loopback_origin` rejects a zero port
  and extra path that results-only scripted inputs previously accepted.
- All recorded model questions supplied the ID. The operator declares
  the client setup and matches warning settings from the experiment log.
  The script establishes how paths are measured. Unaided discovery by
  real models remains unmeasured. No new model calls, site changes or
  grade changes. Journey and Compare integration belongs to 4b.3.
- Validation passed for 15 focused tests and 1,756 suite tests. The
  affected run killed 108/108 mutations. The final reader check killed
  all 36 path mutations, including the later scripted origin guard.
  Verified the union against all 109 affected IDs. The full repository
  mutation run remains an integrated pre-merge gate.

### 16 December 2026 · 4b.3 · Journey and Compare

Driver: Codex. [Presentation guide](../docs/aggregate-paths.md#present-the-comparison).
The shared report covers six operations and separates the two maximum
questions by table ID access. One run opens Journey. Compare aligns up
to three setups on the same scheduled question and attempt. Present
reveals the first call, exact result, delivery and grade in sequence.

- `OperationReport.test_summary_matches_cli_and_excludes_recordings` and
  `test_replay_matches_same_snapshot` check CLI, fallback, CSP, private
  file permissions, costs and one read per recording. `test_single_journey`
  and `test_two_maximums_and_unconfirmed_minimum` cover the two modes,
  the retry, separate ID conditions and the failed provider turn.
  `test_no_trace_or_missing_costs` covers gaps and skipped attempts.
- Independent reviews (received / reproduced / dropped) were threats
  5/5/0, security 2/2/0, fresh audit 2/2/0 and acceptance 3/3/0.
  The threat review identified implicit trace access, positional joins,
  missing non-completions, incompatible setups and conflated costs.
  Verify eligibility jointly and key by question, setup and attempt.
  `test_explicit_disclosure_and_setup` checks trace opt-in and pairing.
- Excluded controls had entered private evidence and a provider POST
  could inflate portal costs. Missing links and uncertain dispatch could
  instead show zero. A mismatched URL could enter the private export.
  `test_excluded_control_never_enters_evidence`,
  `test_unrelated_requests_cannot_inflate_portal_costs`,
  `test_missing_link_never_becomes_zero`,
  `test_uncertain_dispatch_has_no_portal_count` and
  `test_unverified_arguments_and_dispatch_stay_private` cover the fixes.
- Chrome checks covered both platforms, switching setups and attempts,
  private call evidence, reduced motion, keyboard reveal and Escape,
  390 px phone, 1024 × 650 projector, 1280 × 720 and 1440 × 900.
  Fixed the three-way projector layout, verified exact but unsent
  wording and the named-tool outcome label. The fallback wraps at
  390 px without referring to a missing report file.
- The installed wheel matched five checkout exports byte for byte.
  All 352 previous model attempts preserved choices, delivery, grades
  and token counts in both projections. The ID-withheld cases remain
  scripted. No new model calls, external requests or portal changes.
- Validation passed for 26 focused tests and the final 1,767-test suite.
  The affected sweep killed 140 of 141 mutations. Its portal-count target
  changed during the audit fixes. The final path run killed all 57,
  including the revised target. The union covers all 146 affected IDs
  with no survivors. The full repository sweep remains a pre-merge gate.

### 16 December 2026 · 4c · Answer quality

- [Ten diagnostic tests](../tests/test_answer_quality.py) cover the three
  milestones above. The synthetic replay preserves 16 accepted answers
  and 32 factual matches. The earlier regression has seven accepted
  and 16 matches. The two contract totals for seven unequal-count
  fixtures stay separate. No study of model compliance is implied.
- Replayed 512 archived attempts from both platforms. The 352 previously
  measured paths preserved every existing trial field. The 160 earlier
  attempts reproduced the nine grouped formatting misses. Both projections
  agreed with the CLI reader. The installed wheel produced eight identical
  exports and the same archived results.
- Reviews received / reproduced / dropped were threat 5/5/0, security
  3/3/0, fresh audit 1/1/0 and acceptance 1/1/0. A missing marker can
  hide a correct reply. Check the complete final turn independently
  of request evidence, reject partial answers, require exact category
  sets, withhold private text and retain each scheduled denominator.
- Generated count questions require integer syntax. A cleaned saved
  answer can conflict with the grade, so suppress conflicting evidence.
  Keep JSON whitespace intact for decoding. Non-JSON padding is invalid
  and pretty-printed Windows line endings are valid. The whitespace and
  unavailable-evidence tests above exercise the fixes.
- Verified reduced motion, keyboard reveals, Escape, individual reply
  selection, all seven scenarios, attempt switching, private Evidence,
  missing traces and the no-script fallback in Chrome. Checked 390 px,
  1024 × 650, 1280 × 720 and 1440 × 900. The three-setup caption had
  extended to 686 px on the projector. It now fits at 614 px.
- The final suite passed all 1,777 tests.
- The affected sweep killed 179/179 mutations. The final focused sweep
  killed 38/38 including five new targets. Their union covers all 184
  affected IDs. The full repository sweep remains a pre-merge gate.
  No model calls, live prompt changes or portal modifications.

### 16 December 2026 · 4c follow-up · Ordered answers and JSON

[Results and method](../docs/answer-formats.md). All 64 attempts on the
two portals finished. Format passes rose from 18/32 to 26/32. Combined
passes rose from 18/32 to 23/32. Three valid objects were wrong.

- Verified both sources before every block and after each model. Checked
  all prompt hashes, 124 replies, delivery and scheduled outcomes.
  All 21 focused answer quality and operation report tests passed.
- Reviews received / reproduced / dropped were plan 4/4/0, security
  1/1/0 and fresh audit 0/0/0. Pin the actual instructions, preserve
  tool settings, score before trace cleaning and handle declines equally.
  A synthetic reply with preceding prose showed why the legacy grade
  can disagree with the diagnostics. No such disagreement stopped this
  run. Use independent scores for the two protocols in future runs.
- The private summary passed 48 displayed count checks across three
  views, keyboard navigation and 390 px, 1024 × 650 and 1366 × 800
  layouts. It includes no raw replies. Private experiment files stay
  local. No production code or portal configuration changed.

### 16 December 2026 · 4d.1 · DKAN zero-awards Digital Twin

- [Presenter guide](../docs/reference.md#dkan-zero-awards-digital-twin).
  Verified the reconstructed counts, calls and delivery against all eight
  local Gemma DKAN JSON traces and their common prompt digest. Five used
  one grouped query each. The three first-turn submissions summed to
  50, 2 and 0. No new model calls or portal requests were needed.
- Reviews received / reproduced / dropped were plan 3/3/0, security
  0/0/0, fresh audit 0/0/0 and acceptance 0/0/0. Use the actual JSON
  experiment instructions instead of the legacy question and grade.
  Distinguish the two recorded attempts from the simulated rule.
  Keep inputs fixed, with the existing policy hashes and text fallback.
- Checked keyboard navigation, Escape, restart, both paths, all four
  categories, both rules, all trial selections, reduced motion and the
  no-script summary in Chrome. Tested widths from 320 to 1440 px,
  including a 1024 × 650 projector. All four installed standalone
  demos matched their checkout exports byte for byte.
- All 23 focused tests and the 1,782-test suite passed. All 109
  affected mutations were killed. The full repository sweep remains
  a pre-merge gate. The live evidence experiment is still planned.

### 16 December 2026 · 4d.2 · Choose the grouped answer format

- Implemented `tasks --answer-format line|json`. The ordered line remains
  the default. The two published grant wordings on each platform and
  custom grouped counts share a question identity across protocols.
  Generated questions and ordinary hand-written questions keep prompt 1.
- Captured the actual prompt and format and two nullable checks before
  trace cleaning. The terminal, report, Evidence, Compare and grant
  paths distinguish factual agreement from compliance. Only grouped
  questions add metadata. Old readers with a closed schema may reject
  these new recordings. No existing results were rewritten.
- Reviewed findings received / reproduced / dropped were plan 5/5/0,
  security 4/4/0, fresh audit 2/2/0 and acceptance 4/4/0, including
  overlapping findings. Reject hidden or masked labels, preserve checks
  across cleaning, honor declines and reject contradictory metadata.
  Cover CRLF, Unicode and overlapping labels, long excerpts on small
  screens and matching old and new ordered-line grants.
- Replayed the final replies from all 64 private study attempts offline
  using the arm in the study manifest. Prompt text, diagnostic flags
  and combined decisions matched all 64 audited cases. Gemma passed
  2/16 with the line and 9/16 with JSON. GPT-OSS passed 16/16 and 14/16.
  This checks compatibility with the study. It adds no model trials.
- Checked Chrome at 360, 1024 and 1280 px, including reduced motion,
  keyboard reveal, Escape, the text fallback, private Evidence, results
  without traces, matched and blocked comparisons. Present kept the
  three-setup controls within a 1024 × 650 projector. The installed
  wheel reproduced both grant exports and private Evidence byte for
  byte, and ran both formats on loopback DKAN and CKAN.
- All 1,794 tests passed. The affected run killed 799/799 mutations,
  including 15 added here. The full repository sweep remains a
  pre-merge gate. Evidence requirements remain planned for 4d.3.

### 16 December 2026 · 4d.3 · Require evidence for grouped grant answers

- Added the offline decision to agent paths, JSON, private Evidence and
  the four-step Acceptance presentation. The optional `--require-evidence`
  exit status holds unsupported grouped replies without rewriting grades.
  Keep acceptance limited to the two known local grant fixtures. Masked
  requests need a recognized pattern and consistent call and result.
  Recordings cannot authenticate their own origin.
- Replayed all 64 original format trials first. The eight Gemma DKAN JSON
  replies went from eight accepted by format to five with evidence.
  The [authorized comparison](../docs/verified-evidence.md) then ran 64
  fresh attempts. Both wrong JSON answers skipped DKAN, one in each
  condition. The rule caught both on the same submissions and retained
  all 43 well-formed correct replies. CKAN had no such wrong submissions.
  Receipt fell from 30/32 to 28/32 with the instruction. Four trials
  per cell and two tied source counts limit interpretation. No retry,
  third model or portal edit was included.
- Review findings received / reproduced / dropped were plan 6/6/0,
  security 2/2/0, fresh audit 1/1/0 and acceptance 1/1/0. Checked
  counterbalancing before collection, rejected contradictory native
  limits and impossible turns after a truncated reply, and aligned
  Journey and Acceptance on requests without a verifiable source.
  Audited all 128 decisions and checked the published rows against them.
- Chrome exercised both decisions, changing questions, private Evidence,
  keyboard navigation, reduced motion, script-free fallback, 360 px and
  a 1024 × 650 projector with up to three setups. The installed wheel
  reproduced five exports byte for byte and returned review status 1
  on the DKAN example and 0 on CKAN.
- All 1,805 tests passed. The affected checks killed 152/152 mutations
  across the initial and follow-up runs, including 17 new ones. Rechecked
  all 71 evidence and path mutations on the final code. The full
  repository mutation sweep remains a pre-merge gate.

### 16 December 2026 · 4d.4 · One recovery opportunity

- Implemented `recover-grants` for a single explicit local follow-up.
  Validate the supplied-table grouped question, model, protocol and
  complete no-call history before any network activity. Recheck the
  pinned source and offer only the matching grouped operation. Preserve
  the original answer and require a separate verified outcome. Each
  invocation allows one query, two replies and no transport retries.
  Repeating the command is a separate experiment.
- Rechecked 64 earlier and 32 fresh first attempts with tools available.
  The eight eligible Gemma replies yielded four verified recoveries.
  No GPT-OSS attempt qualified. The separate 16 tools-withheld cases
  yielded 11 correct factual answers and seven verified submissions.
  Audited all 24 unique follow-ups against saved prompts, request logs,
  response delivery and decisions. The [results](../docs/evidence-recovery.md)
  separate agents' queries from source verification and first attempts
  from recovery costs. The small samples and change in available tools
  limit conclusions about the reason for improvement.
- Reviews received / reproduced / dropped were plan 5/5/0, security
  2/2/0, fresh audit 0/0/0 and acceptance 1/1/0. Tightened guidance,
  tracking, version and turn checks. Used the fetcher's task policy
  and counted only sent queries. Reworded the walkthrough question to
  avoid implying that raw replies were on screen. Browser checks covered
  all three views, keyboard, reduced motion, 360 px, 1024 × 650 and
  1280 × 720. The installed wheel passed all eight recovery tests and
  accepted and rejected the expected offline inputs. LM Studio and the
  fixtures returned to their starting state.
- 1,813 tests passed. The affected run killed 120/120 mutations.
  An early focused check missed the two-turn cap. Added a stop-reason
  assertion and verified the mutation fails. After aligning the internal
  trace question number with the runner's one-based numbering, reran
  33 focused tests, all 15 new mutations, the installed wheel checks
  and the complete recording audit. Prompts and decisions were unchanged.
  The full repository mutation sweep remains a pre-merge gate.

### 16 December 2026 · 4d.5 · Correct the format without a new query

- Implemented `recover-format` for the local FY 2025 grouped grant
  recording. Bind the saved submission and receipt to one snapshot.
  In a new conversation send the previous answer as a single untrusted
  field. Give the same local model one reply, no tools and a portal
  budget of zero. Preserve the original grade and receipt. Hold changes
  in values, incomplete replies and any failure of the original grader.
- All 19 eligible first submissions and four separately audited answers
  after evidence recovery were corrected. The matched test on deliberately
  malformed copies passed 32/32. Checked 55 prompt and input matches,
  55 loopback model requests, zero portal requests and all 26,479 tokens.
  The [study](../docs/format-recovery.md) reports separate denominators.
  These cases repeat a single category map with two tied counts.
- Reviews received / reproduced / dropped were plan 6/6/0, security
  0/0/0, fresh audit 0/0/0 and acceptance 1/1/0. Clarified that only
  eligible formatting failures were repaired. The installed wheel ran
  16 recovery tests and checked saved eligible and ineligible inputs.
  Checked the local standalone walkthrough in Chrome with keyboard,
  reduced motion, 360 px, 1024 × 650 and 1280 × 720. LM Studio returned
  to its original stopped state. Neither portal was started or queried.
- All 1,821 tests passed. The affected run killed 111 of 112 mutations
  with one stale CLI match. Corrected its target and reran all 30
  recovery mutations successfully, covering all 112 affected mutations.
  The full repository sweep remains a pre-merge gate.

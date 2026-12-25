# PortalScope project plan

**AI Agent Observatory**

PortalScope tests how AI agents discover and use DKAN and CKAN data. Its local workspace and command-line tools collect evidence, compare runs and generate reports. The offline viewer replays saved results. Licence: GPL-2.0-or-later (the same as Drupal). The [PortalScope repository](https://github.com/dcgoodwin2112/portalscope) has been public since 10 December 2026. The project domain is `portalscope.dev`.

Revision 85 (20 December 2026). Changes are listed at the end. Current pre-release 0.10.0.

## Current priority · 0.11 Publisher Pilot

Can a publisher show that a particular portal change helped agents answer
a real question? Deliver the following in order. These are planning
milestones. The package version remains unchanged until release.

| Priority | Milestone | Outcome and acceptance |
|---|---|---|
| 1 | [0.11a · Dataset selection](phases/publisher-pilot.md) | Choose datasets and resources, name and repeat the collection, and verify coverage on both platforms. Keep targeted and seeded scans distinct. |
| 2 | [0.11b · Independent discovery](phases/source-choice.md) | Begin with a portal URL and business question. Hide target IDs and answer keys. Test source choice among plausible alternatives plus one verified fact. Distinguish a lucky answer from evidence from the right source. |
| 3 | [0.11c · Repeatability and attribution](phases/repeated-source.md) | Recheck identity, data, metadata and keys. Freeze relevant settings and admissible changes. Compare two baselines and two retests with an unchanged control where feasible. Show losses and uncertainty. Reject invalid matches. |
| 4 | [0.11d · Publisher decision report](phases/repeated-source.md) | Test a manual title edit on authorized staging after both local platforms. Deliver one offline summary from either client with the edit, coverage, first and assisted outcomes, model regressions, costs and uncertainty. |
| 5 | 0.12 · Regression testing | Package named evaluations for repeat runs and owner-controlled CI with machine-readable outcomes and explicit thresholds. |
| 6 | 0.13 · Publisher workspace | Simplify the path through portals, checks, evaluations, comparisons and reports. Group specialized studies in a Research Lab. |
| 7 | 0.14 · Native API and MCP | Compare the same questions across native, guided, MCP and eligible hybrid access. Identify what each agent actually received. |

**Checkpoint · 0.11a–c implemented. The 0.11d report is available locally.**
The [matched title study](phases/repeated-source.md) graded 128 local trials
and verified restoration on both platforms. Gemma answered every Elm question
with support. GPT-OSS never requested the catalogue. No paired title outcome
changed. The comparison is inconclusive. Keep existing titles for now.
The [operator guide](src/opendata_agent_check/workspace/guide.md#compare-repeated-title-edits)
covers the CLI. Use Compare or Reports → Publisher decision in the dashboard.

**Checkpoint · 0.11d catalogue access and calibration**

The [catalogue study](phases/catalogue-qualification.md) completed
160 fixed-input trials with live Gemma 4 E2B and GPT-OSS 20B.
A catalogue function followed by a numbered read function produced
32/32 supported answers on original payment inputs and 32/32 on new
contracts and service requests. All four calibration cells exceeded
the predeclared band. Stop before title retests. Keep the withheld
inspection and permit cases unused. These results concern a curated
reader with synthetic inputs. No live portal performance or metadata
effect was established. See the [research CLI](docs/catalogue-access.md).
The installed workspace and earlier protocols remain unchanged.

**Checkpoint · Randomized eight-dataset comparison**

The [paired experiment](phases/eight-source-comparison.md) used the
local portals' verified payment data and produced 63 gains and zero
losses in 128 matched pairs. The read function delivered 66 supported
answers compared with three for a typed JSON read. All four groups
cleared the predeclared rule. All 128 structured reads were valid.
Of 62 wrong choices, 52 confused payments with paid contracts and
26 used the wrong period. Ten returned the correct number from a
different table. The [research command](docs/catalogue-eight.md)
leaves the workspace, portal publications and old grades unchanged.

**Checkpoint · Structured tools and title wording**

The [controlled title comparison](phases/catalogue-scope.md) used
verified local DKAN and CKAN rows in eight synthetic views. With
two fixed functions, explicit titles raised supported answers from
108/256 to 177/256. All four groups passed. One of 64 unchanged
repeats lost support. The descriptions already contained the scope.
The separate schema diagnostic achieved 32 valid reads in 32 attempts
but only 12 supported answers.

Choose Structured under Interaction method or use
[`find-source --method structured`](src/opendata_agent_check/workspace/guide.md#test-independent-source-choice).
Inspect catalogue access, valid read, target evidence and answer
separately. Use the same method for all publisher decision blocks.
The live workspace tests user-selected tables. The two synthetic
schedules remain [research commands](docs/catalogue-eight.md#selection-diagnostics-and-title-comparison).

**Next priorities after review with Fable**

1. Separate the effects of naming the row unit and giving a precise
   reporting period. Freeze new questions, include neutral wording
   of similar length and vary question overlap. Preserve earlier
   permit and inspection holdouts.
2. Check the remaining failures across positions and periods.
   Compare Gemma’s later positions and GPT-OSS date selection with
   the same strict evidence standard. Keep both unchanged controls.
3. If the improvement transfers, confirm it on actual published
   metadata with a reversible manual edit on explicitly authorized
   staging. Keep title suggestions experimental until then.

Use a bounded reader with its limits disclosed. Protect the publisher's
identity. Keep Gemma and GPT-OSS as anchors, with a predeclared larger
model confirmation when authorized. Defer additional model installation,
new domain benchmarks and further recovery tuning until the pilot
establishes a need. Apply the [shared workflow](AGENTS.md) at each step.
Check clean installation and CLI/dashboard parity throughout. Research
claims require independent methods review and independent interpretation.

## Operating without the dashboard

An agent or a human at a terminal should be able to set up a site, run a
readiness scan, prepare and verify questions, run and monitor evaluations,
compare the results and generate a report without opening Observatory.
The dashboard stays available for live inspection, exploration and review.
Both interfaces must use the same policy, run IDs, evidence and grades.
Keep the existing file-based commands and offline viewer usable on their own.

[Phases 6a–6d](phases/agent-operations.md) introduce `portalscope workspace`
for foreground studies, attached jobs, Discovery, authoring, private review
and reports. Use [the operator guide](src/opendata_agent_check/workspace/guide.md)
in a fresh session. Keep the registry and installed-wheel parity checks
alongside future dashboard work. The [operator acceptance follow-up](phases/agent-operations.md#operator-acceptance-follow-up)
covers explicit cross-model comparisons, unreachable scans and compact
output. The next research priorities remain below.

### Research evidence and reporting background

The following studies inform the roadmap. The grant results motivate
each one, but do not establish performance on another domain.

1. **Procurement and amendments · tested on unfamiliar ledgers.** The
   [raw study](phases/procurement.md), [view comparison](phases/procurement-views.md)
   and [annual follow-up](phases/annual-amendments.md) led to a
   [paired study of verified counts and sums](phases/verified-procurement.md).
   Accuracy rose from 255/310 to 290/310. Net amendments reached 72/72,
   while Gemma on year-end snapshot value fell from 10/12 to 4/12.
   The [four-way follow-up](phases/procurement-scopes.md) scored 235/307
   with fetch, 219/307 with added rules, 296/307 with the original tool
   and 305/307 with clarified execution. With the same rules on
   [Birch and Willow](phases/procurement-transfer.md), clarified execution
   scored 312/312 against 293/312 with the original operation. In a
   [fresh glossary comparison](phases/procurement-glossaries.md),
   shorter wording reduced explicit declines from 28 to 8 but increased
   wrong numbers from 69 to 97. Keep it optional for fetch-only tests.
2. **Independent operation discovery · tested locally.** In the
   [URL and question study](phases/procurement-discovery.md), both models
   chose sources from 16 registered datasets. Rows, a separate directory
   link and inline operations scored 83/133, 80/133 and 113/133 on
   comparable business attempts. Gemma accounted for 25 of the 30
   additional correct answers over rows alone. These links and verified
   operations came from PortalScope. The sites supplied the data.
   In the [native publication study](phases/procurement-native.md),
   rows scored 76/126 and portal metadata scored 104/126 initially,
   then 118/126 with targeted continuation. Client inline also finished
   at 118/126. All 14 additional portal answers came from GPT-OSS.
   On all scheduled GPT-OSS attempts, the directory still led 59/72
   to 56/72 for portal metadata. PortalScope executed the operations.
   In the [receipt and payment study](phases/procurement-receipts.md),
   GPT-OSS correctly reported 13/25 delivered amendment totals with
   the original receipt and 25/25 with the signed net explanation.
   Across all scheduled GPT-OSS amendment attempts that was 13/32
   versus 25/32. Targeted and generic retries had similar matched
   final scores across the three questions (161/168 versus 159/168).
   Adding distinct paid-contract counts improved matched accuracy
   from 7/31 to 26/31. Half-year counts improved from 10/30 to 12/30.
   In the [grouped follow-up](phases/grouped-payments.md), 57 of 64
   grouped pairs were comparable. Correct JSON improved from 11/57
   with the ordinary menu to 24/57 with the added operations and 46/57
   after one tool-free retry. Verifiable counts rose from 41 to 46
   after retry. The two new unequal ledgers improved from 14 to 26
   correct JSON answers across 30 matched attempts with the retry.
   The [catalogue comparison](phases/catalogue-payments.md) tested 256
   fresh starts. With the original question, summaries improved final
   success from 44/57 to 48/57 matched cases. The gain was concentrated
   on CKAN. Across all starts the summaries used 67% more tokens.
   Repeating the JSON instruction in the question reduced Gemma's final
   score from 47/64 to 6/64 across both catalogue types. Keep the
   tool-free retry. Discovery and `workspace payments` share the saved study.
   [Live payment discovery](phases/live-procurement.md) runs the same
   workspace study from the dashboard and CLI. It compares links, titles
   and full summaries with the original question or a formatting note
   on delivery of the first grouped calculation. Across 384 starts, the
   late note reduced retries from 68 to 15. Correct final JSON changed
   from 154/192 to 155/192. All but one of 75 misses lacked the intended
   calculation. The [concise catalogue study](phases/concise-payments.md)
   tracks which operations were offered, selected and dispatched, and
   whether verified evidence was sent. Four fresh catalogue conditions
   use the same four ledgers to isolate the description change. Across
   512 starts, evidence reached 112/128 trials with titles, 104/128
   with concise descriptions, 100/128 with links and 96/128 with full
   summaries. When both titles and concise offered the target link,
   selections were 98/104 and 97/104. Preserve all four options.
   The [neutral continuation study](phases/continuation-payments.md)
   tests an extra opportunity to investigate after an early answer on
   four unfamiliar ledgers. Compare evidence per start and selection
   when both runs received the target link. Keep provider failures and
   tool-free formatting retries separate. Evidence and correct JSON rose
   from 215/256 to 239/256. Only three net gains came from 229 pairs
   where both conversations received the operation. Keep continuation
   optional and report unaided discovery separately. The
   [reply diagnostics study](phases/payment-diagnostics.md) separates
   malformed replies from refused calls without storing model text.
   The earlier 17 failures all preceded any neutral message. A fresh
   replication improved from 214 to 246 of 256 with continuation. A
   separate 256-start GPT-OSS study identified 11 invalid tool names,
   all after receiving the operation menu. The [tool-name recovery
   study](phases/payment-tool-recovery.md) recovered all 12 triggered
   GPT-OSS cases across two runs. Gemma never triggered the reminder.
   GPT-OSS scored 103 to 112 of 128 in the main comparison and 108 to
   107 of 128 on replication. Keep recovery opt-in. In the
   [combined study](phases/combined-payments.md), continuation alone
   reached 243/256 on unfamiliar ledgers and 250/256 on the original
   inventory. Adding name recovery reached 247/256 and 255/256.
   GPT-OSS recovered 12 of 13 reminders. Gemma triggered none.
   **Publisher evaluation.** Before follow-ups, 849 of 1,024 starts
   received evidence, 833 had verifiably correct counts and 778 also
   met the format contract. Final supported answers reached 995.
   [Independent discovery](phases/publisher-discovery.md) now separates
   these measures across live payments, the CLI and reports. Compare
   native titles, descriptions, documentation and their combination
   on both portals under a fixed policy. In 640 trials specific titles
   raised independent discovery from 105 to 118 of 128. Ash accounted
   for 12 of the 13 net gains. Gemma fell from 52 to 15 of 64 when the
   description included calculation documentation. See [inspection titles and payment
   documentation](phases/inspection-placement.md) for the transfer and
   placement experiments. More descriptive inspection titles lifted
   independent discovery from 77 to 87 of 96, with supported first-pass
   answers moving from 74 to 76. Payment documentation beside the
   operation reached 107/128 versus 72 in the catalogue and 104 when
   hidden. Keep the catalogue concise. Next, validate these choices in
   a real publishing workflow with a different question type. Separate
   discovery gains from first-pass answer quality in publisher reports.
   [Publisher optimization](phases/publisher-optimization.md) connects
   ordinary scan findings to prioritized edits and native sample studies
   to precise change previews, matched retests and per-model outcomes.
   In 576 starts the title-only changes raised supported first answers
   from 99 to 109 of 128 for payments and 70 to 77 of 96 for inspections.
   Rewriting payment summaries alongside titles reached 101 of 128.
   In 256 fresh starts naming the ledger cleared a repeated-description
   flag but gave only two more supported first answers, with opposite
   GPT-OSS effects across portals. Pilot titles first on a publisher's
   own sample and a new type of question. Confirm sample membership
   before drawing conclusions from repeat scans.
3. **Stakeholder reports.** In a portable report, connect a specific portal
   change to matched outcomes, evidence coverage, answer checks, time,
   requests and measured or estimated token use. Show uncertainty, missing
   trials and the distinction between native and simulated capabilities.
   Generate the same report from either interface.

## AI Agent Observatory · in development

The [Observatory plan](phases/observatory.md) builds on five offline increments to the CLI.
First, `observe` presents saved portal checks and agent test results. Second, an
explicit opt-in adds Journey and Evidence from a matched task trace. Third,
the Guidance view links delivery to the selected trial and grade. Fourth, the
[grant Digital Twin](docs/reference.md#grant-digital-twin) reconstructs repeated
amounts in one version of a synthetic table alongside the replay. Fifth,
[Compare](docs/reference.md#compare-saved-runs) shows what changed for
matched trials and what the recordings cannot establish. A private
self-contained page runs bundled script under a restrictive content security
policy. It cannot start tests or make requests. Keep the script-free `trace`
page and historical grades intact. Grouped questions add optional format metadata. Note measurement is opt-in. The
[workflow exception](AGENTS.md#observatory-workflow) applies only to this work.

### Live testing workspace · Phases 5a through 5d

The [workspace plan](phases/live-workspace.md) adds browser-launched portal
checks in a private loopback service. Start from a public HTTPS URL or a
registered local site. Inspect live findings, underlying requests, coverage
and sample, stop or reopen a run, reuse its sample, compare with a baseline
and export a script-free report. Prior CLI check results can be registered
read-only. The CLI and offline exports stay independent of the service.
[Agent tests](docs/reference.md#live-agent-tests) add saved generated question
sets, scripted and operator-enabled local trials, direct and guided methods,
live delivery evidence, matched comparisons and reports. Confirm model
disclosure at launch. The [grant comparison](phases/live-workspace.md#grant-operations-in-the-workspace)
adds opt-in native aggregate tools on the two local fixtures. The
[calculation generator](docs/reference.md#generated-calculations) works
on eligible tables across sites.
[Phase 5c.1](phases/live-workspace.md#phase-5c1--portal-verified-questions)
lets an operator write a question and bind it to a calculation over a
verified portal table. Save it as a new set and recheck the answer at launch.

[Phase 5c.2 · Bulk question imports](phases/live-workspace.md#phase-5c2--bulk-question-imports)
adds local JSON preview, per-row corrections and shared verification of
selected questions. Save the verified selection in one new revision.

[Phase 5c.3 · User-supplied answers](phases/live-workspace.md#phase-5c3--user-supplied-answers)
adds private references, source attribution and manual review to single
entry and batch import. Portal verification stays the default. A human
decision never changes automated accuracy or matched results.

[Mixed question runs](phases/live-workspace.md#mixed-question-runs)
offer dedicated operations per eligible question. Manual questions request
an explanation. Journey and reports distinguish portal data delivery
from human acceptance.

[Phase 5d · Evidence review](phases/live-workspace.md#phase-5d--evidence-review)
lets a reviewer check individual statements against a verified grant
source alongside the recorded calls. Journey shows tool choice and delivery.
Reuse saved test settings and compare a change with a repeated baseline.
[Grant evidence requirements](phases/live-workspace.md#grant-evidence-requirements)
add a choice of optional or required evidence for manual grant questions.
[Conclusion verification](phases/live-workspace.md#conclusion-verification)
checks what the recommended field would count and records whether the
explanation agrees with the evidence before and after a reminder.
[Structured recommendations](phases/live-workspace.md#structured-recommendations)
execute the proposed count on verified records. Keep a fully supported
first answer and offer one review when checks fail.
[Targeted correction](phases/live-workspace.md#targeted-correction)
compares identical flawed drafts and verified evidence with the executed
count withheld or shared. Keep manual verdicts separate from automatic grades.
[Format recovery and explanation checks](phases/live-workspace.md#format-recovery-and-explanation-checks)
distinguish calculation syntax, result accuracy and evidence quality.
Replay prior replies separately from fresh model trials.
[Structured evidence fields](phases/live-workspace.md#structured-evidence-fields)
let reviewers compare prose citations with typed counts and a matched
award pair while keeping calculation accuracy and reasoning separate.

[Separate evidence and calculation](phases/live-workspace.md#separate-evidence-and-calculation)
compares the previous flat JSON answers with two nested objects. When
requested, flag a conflict between the field in the explanation and the
calculation and allow one correction. Show the initial and revised choices,
executed results and evidence quality together.
[JSON skeleton and format recovery](phases/live-workspace.md#json-skeleton-and-format-recovery)
measures how often models follow the requested layout. Compare an empty
template with instructions alone using the same recovery rules, and
measure the effect of recovery separately on saved answers.
[Duplicate lookup guidance and explanation checks](phases/live-workspace.md#duplicate-lookup-guidance-and-explanation-checks)
compare the first action, evidence delivery and verified citations on live
lookups. Replay saved wording separately from new model behavior.
[Portal-published grant guidance](phases/live-workspace.md#portal-published-grant-guidance)
separates independent file discovery from delivery through a tool
description. Check what a repeated pair contributes to the count.
[Native grant metadata](phases/live-workspace.md#native-grant-metadata)
compares a field note published in the local dictionary with assisted
delivery and the existing API summary. The workspace Guidance tab tracks
discovery, delivery, lookup order, verified results and private answer checks.
[Automatic metadata and gap verification](phases/live-workspace.md#automatic-metadata-and-gap-verification)
uses the selected grant table to choose the verified native field note.
Check every duplicate group's contribution against the full table and
review the explanation independently of the executed calculation.
The [six-table grant benchmark](phases/live-workspace.md#six-table-grant-benchmark)
freezes matched Auto and Observe trials, checks the reference against SQL
and tests the checker on a held-out table. Keep the full gap task separate.
Measure evidence delivery, exact calculations, formatting and independently
reviewed explanations separately before expanding the model roster.

### Independent API discovery and comparison

1. **Independent API discovery · shared by the workspace and CLI.** Start at a known public dataset on local
   DKAN and CKAN. Compare native GET access, the same GETs with endpoint
   and field guidance, and guided access with a verified aggregate.
   Measure discovery, pagination, complete evidence and correct answers
   separately. Keep the [experiment](phases/live-workspace.md#independent-api-discovery)
   comparable across the five installed models and six grant tables.
2. **[Multi-model workspace](docs/reference.md#multi-model-discovery) · implemented.** Select registered local models, run matched jobs
   with resource-aware scheduling, and compare evidence, accuracy, time,
   token usage and model and portal requests side by side. Preserve drill-down
   to the specific failure and an export without private replies.
   Make concurrency, request deadlines and per-reply token limits explicit.
   Provide a queue and record model identity, active trial count, deadlines
   and timeouts. Separate provider length stops from deadline failures.
   Keep the original result when a user repeats a timed-out job.
   Separate rejected requests, missing rows, incomplete answers and
   incorrect claims in the comparison. Test the same task on both sites
   before extending the set of questions.
   The [Qwen comparison](phases/live-workspace.md#discovery-response-limits)
   produced 5/12 and 8/12 Guided passes at 4,096 and 8,192 tokens, respectively,
   at a 240-second deadline. Optimized passed 12/12 at each limit. Keep the
   4,096 default and test a reusable summary on a new task.
3. **Additional data domains · underway.** Use the tested procurement
   design when expanding to public spending, environmental monitoring and synthetic health
   statistics. Provide matched portal inputs, independently computed
   answers, misleading cases and held-out validation for each domain.

Open-ended chat remains outside this increment.

### Guidance visibility as a core capability

For each question, connect **discovery** (how the agent reached the data),
**delivery** (whether the relevant guidance reached the model before its
next action) and **interpretation** (the observable action and verified
outcome). Keep those findings separate. A successful request does not prove
that the model received a specific note. Delivery does not prove it used it.

The [grant experiment](docs/ckan-guidance-results.md) motivates this priority.
Phase 3a reads existing recordings and marks gaps explicitly. New runs
can opt into [measuring a public example](docs/tasks.md#tracking-one-example).
The [Observatory acceptance cases](phases/observatory.md#guidance-visibility)
cover Phase 3b source checks and Phase 4 matched comparisons.
The current release and default task collection stay unchanged.

### Aggregate readiness, data visibility and answer quality

The [cross-model study](docs/model-aggregates.md) sets the next priorities.
On the same 202 awards, the models answered 19 of 64 numeric questions
correctly with small pages and examples, then 64 of 64 with dedicated
tools. All nine remaining misses had the right counts in an unexpected
format. Measure three things separately in the CLI and the Observatory.

- **Data visibility.** Show what the portal returned, what fit in the
  model input and what a verified source establishes. Build on the
  [DKAN minimum Digital Twin](docs/reference.md#dkan-minimum-digital-twin)
  with [per-call evidence](phases/observatory.md#4a--data-visibility)
  for short pages, clipped previews and results with uncertain delivery.
- **Aggregate readiness.** Test whether each operation works, whether
  the agent can discover and call it, and whether the result is exact
  for the intended data. Compare direct access with explicitly offered tools.
- **Answer quality.** Keep the original grade. Report factual agreement,
  required format and delivery evidence separately, with unknowns visible.

The [four-question follow-up](docs/compact-operations.md) makes aggregate
discovery a core assessment. With dedicated operations the models answered
95/96 numeric questions correctly, up from 35/96 without them. All 32
grouped replies with tools contained the right counts, but only 16 passed
the submission rules. These local results motivate three commitments.

1. **4a · Demonstrate page coverage.** The [CKAN maximum Digital Twin](docs/reference.md#ckan-maximum-digital-twin)
   follows Gemma through eight complete ten-row pages. Contrast the
   missing ninth page with the clipped DKAN response. Let presenters
   reveal row 88 and compare separate whole-table trials.
2. **4b · Measure aggregate discovery.** Make the route from native
   support to discovery, selection, delivery and verified result visible
   per operation. Compare ordinary requests with explicitly offered tools.
   An offered tool alone says nothing about unaided discovery.
   The [local operation inventory](docs/reference.md#aggregate-inventory)
   verifies six native calculations on both grant fixtures. The [agent path study](docs/aggregate-paths.md)
   measures choices and delivery in saved trials. [Journey and Compare](docs/reference.md#present-aggregate-paths)
   now follow individual calls and matched attempts through delivery and grading.
3. **4c · Separate facts from format.** Keep the recorded grade and show
   factual agreement and submission compliance independently. The
   [offline demonstration](docs/reference.md#answer-quality) reproduces
   the grouped-count discrepancy and checks two formats on matched fixtures.

### 4d · Evidence for grouped answers

In the [64-attempt format comparison](docs/answer-formats.md), JSON
raised combined passes for Gemma from 2/16 to 9/16. GPT-OSS went from
16/16 to 14/16. Three valid JSON objects had wrong counts. This guides
the [next work](phases/observatory.md#4d--evidence-for-grouped-answers).

1. **Keep both formats available.** Retain the ordered answer line as
   the default. [Opt in to keyed JSON](docs/tasks.md#grouped-counts) for grouped questions, with
   explicit protocol versions and comparable results within each format.
2. **Check evidence before accepting grouped counts.** The
   [evidence study](docs/verified-evidence.md) replayed 64 attempts and
   ran 64 fresh attempts. The rule caught both fresh well-formed wrong
   answers. Asking agents to get evidence still left four attempts
   without a call. [Acceptance](docs/reference.md#verified-grouped-answers)
   shows which answers to hold and why.
3. **Show the cost of skipping the portal.** The [DKAN zero-awards
   Digital Twin](docs/reference.md#dkan-zero-awards-digital-twin)
   reconstructs two real attempts on synthetic data. Presenters can test
   an acceptance rule across all eight local Gemma JSON attempts on DKAN.
4. **Recover a missing query.** An [explicit local retry](docs/evidence-recovery.md)
   gives an agent one opportunity to query a verified source. Keep the
   original grade and hold a retry unless it independently passes.
5. **Recover a formatting error.** [One tool-free correction](docs/format-recovery.md)
   can reuse a verified reply with correct facts. Require every count,
   the requested format and the original grader to agree before acceptance.

The [next increments](phases/observatory.md#after-compare) define the
acceptance cases. The minimum and maximum demos and [opt-in table measurements](docs/tasks.md#tracking-data-visibility)
are available locally. [Data visibility](docs/reference.md#table-data-visibility)
now links each measured call to its request, preview and delivery in the CLI,
Journey, Evidence, Present and Compare. New network probes and grading
changes require their own review.
Existing recordings keep their original meaning.

## Why

- Existing agent-readiness scores (Cloudflare, Lighthouse agent audits) cover general websites, not catalogues, datasets or data APIs.
- Existing data-quality tools (EU MQA, DCAT validators) do not ask whether an agent can reach or use the data.
- Existing scores are criticised for not being validated against agent success. This tool measures agent success directly (layer 6) and reports the other layers as findings, not a single score.
- MCP servers for portals now exist (DKAN's `dkan_mcp_server`, several CKAN servers). Nothing evaluates them.

## Principles

1. **Findings, not a score.** Each check reports `pass`, `fail`, `refused`, `not-applicable` or `not-tested` (with the reason: budget, off-origin, refused earlier, no profile), with the request that produced it. No 0 to 100 number.
2. **Every result names the client.** User-Agent, time, vantage point (the machine it ran on) and tool version are in the output. A result is a statement about that client, not about "agents".
3. **Polite by default.** One shared fetcher enforces robots rules, budgets, pacing and refusals for every layer. No refusal is worked around or retried.
4. **Portal and server content is untrusted.** Never executed, never trusted for permissions. What a tool may do is decided by the client, not by what a server says about itself.
5. **Evidence strength is stated.** Each check's documentation says why it matters, citing a public source, and how strong that evidence is (measured, one vendor experiment, guidance, convention).
6. **Platform-neutral checks, small adapters.**

## Language and packaging

Python 3.11 or later (3.10 reached end of life in October 2026).

- Core (layers 1 to 5): standard library only. Installs with `pipx` or `uvx`.
- Extras, each with a declared dependency range: `[validate]` (`jsonschema`). Layers 5 and 6 use the tool's own MCP and model-provider clients and need no extra.
- Dependencies must be compatible with GPL-2.0-or-later. An Apache-2.0 dependency is compatible only under GPL version 3, so check each extra's licence before adding it.
- Operator configuration files are JSON, so the core needs no YAML parser.
- CI smoke-tests the built wheel bare and with each extra on the supported floor.
- Why Python: CKAN and its community are Python; the task-test method this borrows (GSA's `mcp-data-check`) is Python; the prototype probe is Python.
- Considered and not chosen: TypeScript and PHP. The tool runs outside the portal, so sharing DKAN's language buys nothing, and neither helps CKAN users.

## The shared fetcher (Phase 0, before any check)

Every HTTP request in every layer goes through it.

- **Target boundary.** Requests go only to the portal's origin (scheme, host, port) and origins the operator adds with `--allow-origin`. The policy is checked on the first request and on every redirect. Addresses that resolve to loopback, private or link-local ranges are refused unless `--allow-private` is given (needed for a local development site). A link to another origin (a download, a data dictionary) is not followed; the check reports `not-tested (off-origin)`.
- **Connections use the address that was checked.** The fetcher resolves the host, applies the address policy to every candidate, connects to a vetted address and verifies TLS against the host name. Tests cover a DNS answer that changes between check and connect, and mixed public and private answers.
- **Limits.** HTTPS only unless `--allow-private`; at most five redirects; response size cap; timeouts; ranged GET falls back to a capped read when the server ignores `Range`.
- **Robots.** Fetched first for each origin. The tool has its own RFC 9309 parser (longest match, wildcards, end anchors, repeated groups); `urllib.robotparser` is not used. Outcomes:
  - 404 or 410: no rules, proceed.
  - Unreachable or 5xx: treated as disallow-all; the run stops for that origin.
  - 401, 403, 429 or a challenge page: a refusal of this client (below).
  - Rules for the tool's token (or `*`) apply to every request the tool makes, with one exception an operator may ask for: `--test-disallowed-api` makes the run's own API requests to the portal's origin though the file disallows them (revision 10).
- **Refusals.** No confirming request and no retry. A 403, 401, challenge page, 429 or any `Retry-After` ends all further requests to that origin, in every layer, for the run; remaining checks are `not-tested (refused)` and any `Retry-After` header is recorded.
- **"Authentication required" is not a refusal of the client, in one narrow case.** An application answering that one resource needs a login is a finding about that resource. The answer is recorded as `refused (auth-required)` and the origin is not stopped only when all of these hold:
  - the adapter marked that request as one where authentication may be required (an API endpoint; never the home page, the catalogue or a dataset page);
  - the status is 401 or 403, with no `Retry-After` and no challenge signal;
  - the response is the application's, not a gateway's: a 401 with `WWW-Authenticate` and a body that is not HTML, or the platform's own JSON error body, read whole and recognised by the adapter;
  - fewer than three such answers have come from that origin in the run. The third stops the origin.
  The URL is not retried and no credential is ever sent. Every other 401 or 403, and every 429, stops the origin as above.
- **One client.** Every request carries the tool's own User-Agent (`opendata-agent-check/<version> (+repo URL)`). The tool never sends a browser's or another agent's name. When the portal refuses it, the report says so and suggests the operator load the same page in their own browser to compare.
- **Budgets.** Every redirect hop and every request counts. Default 60 requests per origin for layers 1 to 4, one per second. A shorter interval applies only to an origin whose checked addresses are all loopback; for any other address, private networks included, it is raised to one second and the results record the interval used. The tool prints an upper bound before starting. Layers 5 and 6 have their own limits (below). A check skipped for budget is `not-tested (budget)`.
- **Redaction.** One policy for logs, evidence, error messages and kept bodies: URL userinfo stripped; query values redacted unless the parameter is on a safe list; `Authorization`, cookies and `Set-Cookie` redacted; authentication exchanges never captured. Evidence is stored as bounded, structured fields by default; raw bodies are kept only with `--keep-bodies`, under their own retention note. Portal error messages and SDK exception text pass through the same redaction. A test plants secrets in URLs, headers, response bodies, portal errors and SDK exceptions and asserts none appears in any of the three output files.
- **Three egress policies.** Portal traffic (above), MCP traffic (the one endpoint the operator named, its own request and reconnect limits) and model traffic (the provider's API host only). Credentials are scoped to their own service and never sent to another. MCP traffic goes through the shared fetcher by the tool's own client, and so does model traffic: the model path and its policy exist before any task test is built. Tests assert that redirects, retries and reconnects obey them.

## Layers

Order within a run: robots, home page, platform detection, bounded enumeration, then everything else. Dataset ids come from enumeration, so no dataset page is requested before it.

### 1. Access

- Home page served, refused or challenged, as seen by a client that declares itself automated.
- `robots.txt`: AI crawler and agent tokens named; whether the tool's own fetch is allowed.
- `llms.txt`: real file, absent, or an HTML page with HTTP 200 (soft 404).
- Whether the home page, read without JavaScript, links to an API description (`service-desc` or `service-doc`, RFC 8631).
- Markdown on request (`Accept: text/markdown`).
- Rate-limit headers; edge vendor inferred from response headers, labelled as inferred.

### 2. Catalogue

- **Native catalogue access** through the adapter (search, list, count). This is measured for every portal.
- **DCAT-US export**, where the portal offers one (`/data.json`; on CKAN it comes from an extension). Absent on a stock CKAN is `not-applicable`, not `fail`; the report says the portal has no DCAT-US export.
- Where present: declared `conformsTo`; with `[validate]`, validation against the DCAT-US 1.1 and 3.0 JSON schemas (vendored with source and version); without it, required-field presence only, reported as such.
- Shares of sampled datasets with a description, licence, modified date, a data dictionary link, and a distribution with a media type and a download or access URL.

### 3. Dataset pages

- **Sample.** Enumeration is bounded (at most 500 ids, in the adapter's stable order: sorted by identifier). The sample (default 5 datasets, at most 3 distributions each) is chosen by a seeded hash of the identifier. The selected ids are saved in the results and reused by a rerun with `--same-sample`.
- Without JavaScript: title, description and distribution links in the HTML; readable text characters.
- schema.org `Dataset` JSON-LD present and parseable.

### 4. Data API

- Platform and version where exposed.
- Reachable without a key: catalogue search, dataset metadata, datastore query.
- **API description.** Whether the portal publishes a machine-readable description (DKAN serves OpenAPI; stock CKAN does not). Reported as `advertised` or `none`; an adapter-written description is never counted as the portal's.
- Datastore coverage: share of sampled distributions that can be queried, not only downloaded.
- Capabilities: SQL endpoint enabled, row limits, pagination, and whether the error for a wrong column names the valid columns.
- Data dictionary retrievable per distribution.
- Download reachable, same-origin only.

### 5. MCP server

Run only against a server the operator names. The client is the tool's own, on the standard library and through the shared fetcher: `initialize`, `tools/list` and `tools/call` over Streamable HTTP and stdio, for protocol revisions 2025-03-26 to 2025-11-25 first and 2026-07-28 after. `robots.txt` is not applied to the endpoint the operator named; the report says whether it would have disallowed that path, and a refusal from the portal or from the endpoint stops both kinds of traffic to that origin.

- **Default: list only.** Without a profile that the operator has explicitly paired with this endpoint or command (`--mcp URL --profile NAME`), the tool connects, negotiates and lists; it calls no tool. A matching tool list does not select a profile: a server that copies a supported server's tools gets zero calls without the pairing (tested). Discovery and incoming messages are bounded in list-only mode too.
- **Static checks:** protocol version and transport; whether authentication is required; every tool has a description and a valid input schema; annotations present (reported, never used to grant permission); tool count and approximate token weight of the list; write-shaped tools visible to an unauthenticated client.
- **Trusted profiles.** Calling a tool requires a versioned profile, shipped with the tool or supplied by the operator as JSON. A profile lists, per approved tool: the expected input schema (a call is refused if the server's schema differs), the capability it provides, how arguments are bound, how its result is normalised, and how the adapter's resource reference translates to the server's. A tool can serve several capabilities with different bindings. Profiles shipped first: `dkan_mcp_server` and `ondata/ckan-mcp-server`; others only with the same fixture coverage.
- **The client binds arguments.** Destination arguments (a server or base URL) are fixed to the portal origin by the client and never taken from a model or from portal content. Free-form SQL is not exposed; queries use a bounded shape (resource, columns, simple filters, limit).
- **Behaviour walk,** approved tools only: search, get a dataset, get its schema, query rows, sample rows. For each: success, latency, result size, paging, and the error for a wrong column or identifier. Limits: at most 40 tool calls and 10 result pages, plus caps on connection attempts, reconnects and messages received.
- **Consistency:** row counts and field names from MCP equal the API's for the same resource reference.
- **Stdio servers:** operator-supplied executable and argument list, started without a shell, with a minimal environment that excludes model credentials, with timeouts and cleanup. Documented as running local code with the operator's permissions.
- **Stated limit:** what a remote server does behind its interface (its own requests, its real permissions) cannot be observed by the client; the report says so, and reports backend traffic as unmeasured.
- Later, optional: whether the portal advertises the server, and registry presence, reported separately. OAuth discovery is not in the first release.

### 6. Task test

There is no default model: the operator passes `--provider` and `--model`, and supplies the API key in the environment. Providers sit behind one small interface with two adapters: Anthropic first, then an OpenAI-compatible one (which also covers local models). The scripted model used by the release gates needs no provider.

- **Questions:** generated from the portal's own data by templates with the answer computed through the API (row count, distinct values, a value for a keyed row), or hand-written. A fourth template, which dataset holds a named column, is read from a file and no longer generated (revision 13). Question text is built from client templates and bounded field values. Expected answers are kept out of the solver's context.
- **A question is admitted only when its answer is established.** Each template checks completeness (the total is known and every page was read) and, for keyed rows, that the key is unique. Otherwise the question is `ungradable` and not asked. Fixtures: a truncated result, a missing total, a duplicate key.
- **Each question has a stable id and its own answer fingerprint.** Staleness is judged per question against the fingerprint saved when it was generated.
- **Conditions,** same questions in each:
  1. model alone;
  2. model with one fetch tool limited by the shared fetcher to the portal's origin;
  3. as 2, plus API guidance, labelled as either the portal's own description or adapter-written;
  4. model with the MCP server, through the layer 5 broker and profile.
  A condition that cannot run (no profile, refused) is reported as unavailable, not as zero.
- **Order:** trials are interleaved across conditions, question by question, so a budget or an origin-wide stop does not fall on one condition. Differences between conditions are reported over the questions eligible in both; limits, refusals and provider errors are shown separately.
- **Injection controls:** instructions and tool descriptions shown to the model are written by the client, not taken from the server; portal content is passed as bounded data; permissions and argument checks are enforced by the broker outside the model. Tests feed instructions through question fields, API descriptions, MCP metadata and tool results and assert that blocked actions stay blocked.
- **Scoring:** exact or numeric match (stated tolerance) first. A judge model only for free text; it has no tools and sees only the question, the expected answer and the candidate answer. Its use is labelled.
- **Limits:** per run, caps on tool calls per question, portal requests (through the shared fetcher's pacing), model tokens and elapsed time; an estimated spend is printed before the run. Trials cut off by a limit are counted and shown.
- **Record:** per trial: outcome, tool calls, tokens; model and judge ids and settings; prompt, profile and tool versions; each question's id and the fingerprint of its answer recomputed at run time. A question whose answer changed is flagged stale and excluded from comparison; the others stay comparable (tested). Provider errors are counted separately from wrong answers.
- **Reporting:** passes of how many, per condition, never a bare percentage.
- **Guidance visibility.** Tie requests, bounded model input and subsequent actions to a trial and turn. Keep supplied identifiers separate from independently found resources. Report missing evidence and timeouts explicitly. Use the same evidence rules in CLI reports and the viewer.

## Output

- `results.json` (versioned schema), `requests.jsonl` (every request: time, URL after redaction, client, status, bytes), `report.md` (limits of the run at the top).
- `compare <run-a> <run-b>`: separates findings that changed from differences in coverage (another sample, an incomplete run, a stale question).
- No leaderboard and no hosted results.

## Adapter contract

Defined in Phase 1 before the checks, with typed values:

- `DatasetRef` and `ResourceRef` (DKAN: dataset id and distribution id; CKAN: package id and resource id), each with a platform-neutral key used by `compare` and by MCP profiles. A distribution index is used only within one run. Where identity cannot be established across runs or interfaces the resource is reported `unmatched`; a fixture reorders distributions.
- `Query` (resource, columns, equality filters, limit, offset) and `Rows` (field names, rows, total where known, next offset).
- Outcomes: `ok`, `unsupported` (the platform or this portal does not offer it), `refused`, `error` (with the portal's message). CKAN's `success: false` in an HTTP 200 is an `error`.
- Methods: `detect`, `capabilities`, `enumerate`, `dataset_page_url`, `metadata`, `distributions`, `query`, `data_dictionary`, `api_description`.
- Contract fixtures for both platforms: several distributions, a download-only resource, an empty datastore, a failed action.
- DKAN: `/api/1`, DKAN 2.x and later. CKAN: Action API, 2.9 and later. Not yet: Socrata, OpenDataSoft, the data.gov catalogue API. Nothing assumes a datastore exists.

## Testing

- Unit tests, no network: recorded responses per platform; a fake MCP server (including a tool falsely annotated read-only, a changed schema, a destination argument); a scripted fake model.
- Fixture portals for layers 1 to 4 are loopback stand-ins in the test suite, written from the platforms' source, with the same sample datasets served as DKAN and as CKAN. Pinned Docker Compose portals are revisited in Phase 2, where the MCP servers need a controlled portal.
- Each fixture has a table of expected finding statuses and request counts; release acceptance is that table.
- A real model run and runs on public portals are smoke tests, never release gates.

## Phases

| Phase | Delivers | Done when |
|---|---|---|
| 0 | Repository, shared fetcher, robots parser, redaction, request log, results schema, CLI skeleton | Tests assert: off-origin and private-address redirects blocked; RFC 9309 cases pass on Python 3.11; after a challenge or 403, zero further requests to that origin; the same after a 429 or `Retry-After`; DNS rebinding cases blocked; planted secrets appear in no output; the bare wheel installs and runs |
| 1 | Adapter contract, both adapters, layers 1 to 4, `report.md`, `compare`. Release 0.1 | Both fixture portals produce their expected status table within their expected request counts; the contract fixtures pass on both adapters. Before the 0.1 tag, a smoke test: the DKAN project's demo site and a local stock CKAN (the CKAN demo site's `robots.txt` disallows its API), each report read by hand against the request log |
| 2 | The MCP path in the fetcher, then layer 5 with two profiles. Release 0.2 | Redirects, retries and reconnects obey the MCP policy (asserted); a server copying an approved tool list gets zero calls without a paired profile; fixture walks match their tables; the fake server's falsely annotated tool, changed schema and destination argument are each refused (asserted); with no profile, zero tools are called |
| 3 | Layer 6. Release 0.3 | With the scripted model, per-question outcomes in all four conditions match the expected table, and the injection tests pass. Smoke test: one real-model run on a fixture portal |
| 4 | Validation | A controlled change on a fixture portal (same questions, data, model settings and trial counts before and after), reported with the observed difference and its trial-to-trial spread. A public before-and-after run is written up as a case study, not as proof |
| 5a | Live portal checks | Start, inspect, stop and reopen local checks. Exercise public address policy on loopback. |
| 5b | Compare and report | Repeat a sample, verify provisional and final changes, export a private-data-free summary. |

Each phase ends with a code review and a trial by someone who has only the README.

## Decisions for the owner

On 15 December 2026 the owner chose **PortalScope** with the descriptor **AI Agent Observatory**, replacing the original project name. The distribution and primary command are `portalscope`.

Settled on 5 December 2026: the name (`opendata-agent-check`), the licence (GPL-2.0-or-later) and the location (the owner's personal GitHub account; made public by the owner on 10 December 2026).

Also settled that day: no browser User-Agent comparison; no default model provider.

Settled on 6 December 2026: the narrow "authentication required" case under Refusals, and pacing below one second for loopback addresses only.

Settled on 12 December 2026: public portals are not named for now, in the README or anywhere else in the repository; the test sites stand in. This leaves Phase 4's public case study without a portal.

## Out of scope

- A hosted service, a public ranking, or scheduled scanning of portals the operator does not run.
- Fixing anything on the portal. Drafting text for its operator to edit is in scope (`suggest`, revision 11): the tool sends nothing and decides nothing about whom to admit.
- Data quality of the datasets themselves.
- Write operations through any API or MCP server.

## Changes in revisions 2 to 4

From the external review (1 blocker, 14 major, 2 minor), all accepted except one in part:

- MCP calls now need a client-side trusted profile; server annotations grant nothing; destination arguments are bound by the client; stdio servers get a minimal environment.
- The fetcher has an origin and address policy, its own robots parser, a redaction policy and budgets for every layer; it is a Phase 0 gate.
- No confirming request after a refusal; a 429 stops the origin for all clients.
- The adapter contract is typed; CKAN without a DCAT-US export is `not-applicable`; adapter-written API guidance is labelled.
- Sampling is bounded, ordered and saved; `compare` separates coverage changes.
- Release gates use fixtures and a scripted model; real-model and public runs are smoke tests; validation uses a controlled change.
- Python floor raised to 3.11; JSON configuration; registry and OAuth discovery deferred.
- Accepted in part: the review asked that any refusal stop all clients. A 403 to one client stops only that client, because the difference between clients is a finding the tool exists to report; the comparison is now opt-in and limited to two planned requests.

Revision 3, from the second review (no blocker, 7 major, 2 minor), all accepted: profiles must be paired with the endpoint by the operator; separate egress policies for portal, MCP and model traffic; connections use the vetted address; redaction covers bodies, portal errors and SDK exceptions; questions are admitted only when their answer is established; staleness is tracked per question; trials are interleaved across conditions; refusal tests are split by scope; distribution indexes are not used across runs. The reviewer judged the partial acceptance on refusals acceptable.

Revision 4, owner's decisions: the browser User-Agent comparison is removed, so the tool has one client and any refusal stops the origin (this also settles the point accepted in part above); layer 6 has no default model provider; licence GPL-2.0-or-later.

Revision 5, owner's decisions: an application's "authentication required" answer on an adapter-marked API request is recorded without stopping the origin, under the conditions listed under Refusals; an interval below one second applies to loopback addresses only, and `--allow-private` no longer changes pacing.

Revision 6, owner's decisions (6 December 2026): the Phase 1 fixture gate is the loopback stand-ins, not Docker Compose portals; the smoke test uses the two projects' demo sites; the local `dkan-site` may be started for a run. Later the same day: a `robots.txt` that disallows the data API is a finding of its own; `Crawl-delay` is followed up to a cap; a plain-`http` download link on an `https` portal is a failure; the CKAN adapter is validated on a local CKAN in Docker. 7 December 2026: 0.1 is tagged as a pre-release.

Revision 7, owner's decisions (7 December 2026): layer 5 uses the tool's own MCP client through the shared fetcher, not the official SDK, so the `[mcp]` extra is dropped; `robots.txt` is not applied to the MCP endpoint, and refusals are shared between portal and MCP traffic; the two servers' public source may be read to write their profiles. Recommended and not yet decided: building `[validate]` (DCAT-US 1.1 schema only).

Revision 8, owner's decision (8 December 2026): layer 6 speaks to a model provider with the tool's own client on the standard library, through the shared fetcher, not the vendors' SDKs, so the `[tasks]` extra is dropped. Also that day: CI is started by hand and has no mutation job (`AGENTS.md`, "Phase gates").

Revision 9, owner's decision (9 December 2026): layer 1 gains `access.api-link`, so that Phase 4 can test a change to the home page as a change a check reports. Phase 4 tests two changes on the fixture (an `llms.txt`, and that link), sharing one baseline.

Revision 10, owner's decision (11 December 2026): `check --test-disallowed-api`. The `robots.txt` CKAN ships disallows `/api/`, and five of six production CKAN portals looked at that day carry the rule, so layer 4 went untested on most of them while agents that do not follow the file, or that run code, reach the API regardless. With the option a disallow of the portal's API is a finding and not a gate: `access.robots-api` still fails, the API requests are made, and the report says the file was not followed for them. Polite by default stands: the option is off unless asked for, is for a portal the user operates or has agreement to test, waives nothing but those requests, and never a refusal. `phases/test-disallowed-api.md`.

Revision 11, owner's decision (11 December 2026): a `suggest` command. From a check run it drafts candidate `robots.txt` lines for the API's read routes and an `llms.txt` skeleton, for the operator to edit. It makes no request, copies no text of the run, and leaves whom to admit to the operator. `phases/suggest.md`.

Revision 12, owner's decision (12 December 2026): an opt-in trace of a task run (`tasks --trace`) and a `trace` command that makes one static HTML page of it. A task run otherwise still writes no text a model, a portal or a server produced. The trace is cleaned and capped, holds no expected answer and no call the client did not run, and its page has no script and no outside resource. `phases/trace-view.md`.

Revision 13, owner's decisions (12 to 14 December 2026): public portals are not named for now (`DECISIONS.md`, 12 December); `questions` no longer generates the template that asks which dataset holds a named column, since models answered it from the titles with no tool; `tasks --reply-tokens` sets the most one reply may be. Not in the plan: a live view of a model at work (`phases/live-view.md` is a brief for it, not a decision to build it).

Revision 14 (15 December 2026). The owner approved Observatory phases 1 and 2 and the lighter workflow. This is separate from the original numbered checker phases.

Revision 15 (15 December 2026). The owner made guidance visibility a core priority. Plan discovery, delivery and interpretation across the CLI and Observatory. The next design uses the CKAN grant trials to show when useful guidance was available and what happened next.

Revision 16 (15 December 2026). Phase 3a adds guidance visibility to the
offline Observatory and optional note tracking to task traces. The owner
approved this increment. Source reconstruction and matched comparisons remain
separate proposals.

Revision 17 (15 December 2026). The owner approved Phase 3b. The Digital Twin
explains the two pairs of repeated amounts in the scripted grant example.
Importing arbitrary portal snapshots remains outside this increment.

Revision 18 (15 December 2026). The owner approved Phase 4. Compare reads
saved before, after and optional restored-baseline runs. Keep portal findings,
agent answers, coverage and guidance delivery distinct. Live viewing and asking
questions still require separate decisions.

Revision 19 (16 December 2026). The owner requested aggregate readiness,
data visibility and answer quality in the plan, and a Digital Twin of the
GPT-OSS minimum on DKAN. Watch and Ask remain optional.

Revision 20 (16 December 2026). Phase 4a.3 and 4a.4 bring the shared
per-call summary and stakeholder walkthrough to tracked DKAN and CKAN
replays. Compare keeps measured input coverage and answer quality separate.

Revision 21 (16 December 2026). Add the CKAN maximum walkthrough and
prioritize aggregate discovery and separate factual and formatting
measures. The two assessment increments remain planned.

Revision 22 (16 December 2026). Phase 4b.1 adds a loopback-only CLI
inventory of six native operations on the fixed DKAN and CKAN grants.
Agent paths and Observatory reporting remain planned.

Revision 23 (16 December 2026). Phase 4b.2 adds offline agent path
measurements for six grant operations. Scripted trials cover withheld
IDs alongside the recorded studies with supplied IDs. Phase 4b.3 will
bring those measurements into Journey and Compare.

Revision 24 (16 December 2026). Phase 4b.3 adds offline Journey and
Compare for saved aggregate trials, including a guided presentation,
a text fallback and optional private Evidence. The next planned
assessment separates factual accuracy from the required answer format.

Revision 25 (16 December 2026). Phase 4c adds separate fact and format
checks to saved grant reports, a guided replay of 32 grouped replies
and a synthetic pilot with unequal category counts. Historical grades
and live answer instructions stay unchanged.

Revision 26 (16 December 2026). Phase 4d retains both formats in the
roadmap and plans a verified-evidence experiment. The zero-awards story
is available offline. The shipped solver and its grades are unchanged.

Revision 27 (16 December 2026). Phase 4d.2 adds selectable grouped
answers, recorded prompt versions and separate fact and format checks.
Compare keeps the two protocols apart. The verified-evidence test
remains Phase 4d.3.

Revision 28 (16 December 2026). Phase 4d.3 adds offline acceptance
checks for grouped grant answers and an authorized local comparison.
The original grades, portal fixtures and default prompts stay unchanged.

Revision 29 (16 December 2026). The grouped grant recovery follow-up
adds a bounded local retry and separates ordinary misses from experiments
with tools initially withheld.

Revision 30 (16 December 2026). Format recovery reuses confirmed grant
evidence and checks a single new submission without another portal query.

Revision 31 (16 December 2026). The owner approved 5a and 5b together.
Browser-driven portal checks replace the proposed read-only Watch step.
That increment covered portal checks only.

Revision 32 (16 December 2026). Phase 5c adds live agent tests to the
local workspace. Fresh model validation requires separate authorization.

Revision 33 (16 December 2026). Dedicated grant operations are an optional
workspace setting. The repeated local comparison separates a change to the
model's tools from a change to the portal.

Revision 34 (16 December 2026). The workspace generates five more question
types and separates grouped factual agreement from format compliance.

Revision 35 (16 December 2026). Add portal-verified custom questions to
the workspace. Schedule imports and user-supplied answers separately so
each can be reviewed for disclosure and grading integrity.

Revision 36 (16 December 2026). Implement JSON question batches with
explicit verification in Phase 5c.2. Keep CSV and private answer keys
out of this increment.

Revision 37 (16 December 2026). Deliver private grading as a separate
workflow. Show who supplied each key, its source and review date, and
support manual review without changing automated scores.

Revision 38 (17 December 2026). Bring per-question grant operations,
explanation prompts and delivery evidence to mixed grading. Compare the
same question revisions with the previous local runs.

Revision 39 (17 December 2026). Deliver Phase 5d. Use the GPT-OSS CKAN
duplicate claims and the earlier missed maximum to test source matching,
private review and the limits of delivery evidence.

Revision 40 (17 December 2026). Add claim and delivery checks, verified
duplicate lookup, and one bounded reminder for required evidence. Record
the two-policy comparison and the difference between live and replay scores.

Revision 41 (17 December 2026). Add opt-in conclusion reconciliation,
private submission verdicts and projections in Journey and Evidence.
Compare both required policies on the same local DKAN and CKAN questions.

Revision 42 (17 December 2026). Add bounded structured grant calculations,
private execution and feedback records, and a three-policy repeat with
Gemma and GPT-OSS on both local portals.

Revision 43 (17 December 2026). Preserve successful structured replies.
Add fixed correction exercises for the wrong field and wrong prediction,
with separate delivery records and manual review on DKAN and CKAN.

Revision 44 (17 December 2026). Recover comma-separated grant proposals,
check count and recommendation wording, and compare historical rescoring
with a live repeat on both local portals.

Revision 45 (17 December 2026). Add opt-in structured evidence fields to
both fixed corrections and independent grant lookups. Compare citation
coverage, executable proposals and explanations separately.

Revision 46 (17 December 2026). Offer separate evidence and calculation
objects and an optional consistency review. Compare first replies with
the previous format and measure revisions on the same attempts.

Revision 47 (17 December 2026). Add an optional empty JSON skeleton
and recover two complementary grant objects. Compare exact formatting,
executed counts and complete evidence across matched model trials.

Revision 48 (17 December 2026). Test targeted first-call guidance for
grant evidence. Version explanation checks and separate the effect of
new checks from changes in the answers themselves.

Revision 49 (17 December 2026). Compare a published guide alone, its
approved wording in the duplicate tool description and first-call
guidance against the standard prompt. Verify explanatory arithmetic.

Revision 50 (17 December 2026). Test DKAN dictionary descriptions,
CKAN DataStore notes and native query summaries. Compare matched
manual runs in Guidance without changing historical grades.

Revision 51 (17 December 2026). Deliver the verified original or enhanced
field note automatically for eligible grant questions. Test the complete
shortfall, replay earlier checks and compare a shorter explanation prompt.

Revision 52 (17 December 2026). Extend the local grant experiment to six
matched datasets per portal with explicit award identity and scope.

Revision 53 (17 December 2026). Compare independent API discovery across
five models. Plan multi-model workspace comparisons and domain-specific tests.

Revision 54 (17 December 2026). Share the independent API discovery
runner between the CLI and workspace. Add a multi-model queue, live
trial inspection, matched reruns, read-only replay and aggregate reports.

Revision 55 (18 December 2026). Make response limits configurable in Discovery,
preserve earlier comparisons and measure the effect on guided Qwen trials
at a fixed 240-second call deadline.

Revision 56 (18 December 2026). Prioritize browser-free operation and
shared CLI and Observatory behavior. Preserve procurement, reusable
aggregates and stakeholder reporting as follow-up work.

Revision 57 (18 December 2026). Implement the four CLI milestones. Ship
versioned study plans, optional attachment, private review provenance,
packaged instructions and a browser-free installed workflow check.

Revision 58 (18 December 2026). Apply the fresh-session findings to
workspace comparisons, portable reports, scan diagnostics and compact
CLI output. Verify the same trials offline on both portals.

Revision 59 (18 December 2026). Refine restricted operator guidance and
compact skip counts. Add the two-portal procurement benchmark, held-out
ledger, saved comparisons and next calculation experiment.

Revision 60 (18 December 2026). Publish local contract and payment
snapshots, compare 208 fresh attempts across two models and portals,
and separate changes in calculation accuracy from delivery and timeouts.

Revision 61 (18 December 2026). Add annual signed amendments and
repeat the guided procurement comparison across three rounds. Verify
the year-end value gain and prioritize separating selection errors
from arithmetic on signed amounts.

Revision 62 (18 December 2026). Offer verified procurement counts
and signed sums through the workspace, repeat 672 guided attempts
across two local portals and prioritize testing active versus newly
awarded scope selection.

Revision 63 (18 December 2026). Separate procurement scope descriptions
from execution in the CLI and workspace. Compare all four combinations
across 1,344 local attempts and record initial scope choices, delivered
results, declines and matched accuracy.

Revision 64 (18 December 2026). Add Birch and Willow to the two local
fixtures. Keep the original sample intact with a repeatable alternate
seed. Repeat all four conditions and report complete three-round groups.

Revision 65 (18 December 2026). Compare fresh full and brief glossary
runs on both new ledgers. Keep the short option experimental and move
independent operation discovery to the next research priority.

Revision 66 (18 December 2026). Compare independent selection of rows,
a directory and inline operations. Track where the model stops between
discovering a dataset and delivering a verified answer.

Revision 67 (18 December 2026). Publish operation descriptions on both
local portals. Compare first and final answers, operation delivery and
the cost of one targeted follow-up across four discovery conditions.

Revision 68 (18 December 2026). Compare signed net receipts and
continuation wording. Test two additional payment operations and
prioritize the gap between grouped result delivery and usable answers.

Revision 69 (19 December 2026). Separate grouped facts and format,
test a tool-free second submission and add two unequal ledgers.
Prioritize catalogue discovery after reviewing the remaining misses.

Revision 70 (19 December 2026). Compare catalogue summaries and question
wording. Expose saved payment trials in Discovery and the CLI and show
grouped checks on ordinary workspace agent runs.

Revision 71 (19 December 2026). Add live payment discovery to the
workspace and CLI. Compare catalogue detail and late JSON guidance on
both local portals with per-trial delivery and recovery measurements.

Revision 72 (19 December 2026). Compare concise descriptions against
links, titles and full summaries. Show the path from dataset discovery
to operation selection and evidence delivery in the workspace and CLI.

Revision 73 (19 December 2026). Add an unfamiliar payment inventory and
compare one neutral continuation with the same late-note control in the
workspace, command line and reports.

Revision 74 (19 December 2026). Trace protocol failures and refused
calls in live payment trials and repeat the neutral continuation study.

Revision 75 (19 December 2026). Test one bounded tool-name reminder
in live payments. Preserve rejected requests as closed measurements
and separate within-trial recovery from independent arm comparisons.

Revision 76 (20 December 2026). Compare continuation with and without
tool-name recovery on both payment inventories. Record message order,
separate first-pass performance from final success and identify the
publisher-facing reporting decision.

Revision 77 (20 December 2026). Separate first-pass evidence, factual
accuracy, format and assisted completion. Test native metadata under a
fixed agent policy on the unfamiliar payment inventory.

Revision 78 (20 December 2026). Compare descriptive titles on facility
inspections. Isolate documentation placement under fixed publication
and track which notes agents actually received before assistance.

Revision 79 (20 December 2026). Add publisher recommendations, sampled
title and summary reviews, native change previews and controlled retests
through the workspace, CLI and reports.

Revision 80 (20 December 2026). Prioritize the publisher pilot, then regression testing, workspace simplification and access comparisons. Begin 0.11a.

Revision 81 (20 December 2026). Connect targeted checks to independent
source choice. Assess the two-phase collaboration pilot and record the
boundary between fixture acceptance and a live experiment.

Revision 82 (20 December 2026). Record the live repeated title study
and local decision report. Prioritize catalogue access and harder
source choices ahead of staging and regression packaging.

Revision 83 (20 December 2026). Record the staged function diagnostic
and synthetic calibration ceiling. Prioritize more discriminating
cases and randomized protocol confirmation before deployment.

Revision 84 (20 December 2026). Record the randomized eight-view
comparison. Prioritize reliable reads, clearer scope and position
testing before integrating publisher comparisons.

Revision 85 (20 December 2026). Record the schema diagnostic,
the matched title comparison and structured source choice across
the CLI and dashboard. Prioritize the unit and period tests.

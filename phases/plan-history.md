# Roadmap revisions

Historical record through revision 138. See the [current plan](../PLAN.md)
for priorities and the status of earlier proposals.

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

Revision 86 (20 December 2026). Separate record-type and date
effects, document position and question wording results, and
prioritize duration wording and access failures.

Revision 87 (20 December 2026). Record the period and catalogue
entry experiments and the workspace diagnostic. Prioritize testing
selection reliability before publisher recommendations.

Revision 88 (21 December 2026). Record shortlist retention and
discovery outcomes, add stage and position diagnostics, and
prioritize ranking with controlled ties before restricting results.

Revision 89 (21 December 2026). Record ranking, controlled competition,
native search, vocabulary and independent phrasing results. Prioritize
a scoped staging test with a no-edit comparator before recommending
a publisher change.

Revision 90 (21 December 2026). Record the isolated CKAN description
comparison, excluded DKAN run and separate DKAN exploration.
Prioritize additional controls and direct agent behavior.

Revision 91 (21 December 2026). Record equal-length and unchanged-save
controls, independent searches and supported answers. Prioritize a
no-edit recovery comparison on DKAN and CKAN display limits.

Revision 92 (21 December 2026). Record DKAN retries and metadata,
CKAN result limits and exploratory model rewrites. Prioritize
wrong-source safeguards and confirmation on unseen questions.

Revision 93 (21 December 2026). Record the held-out transfer question,
source checks, five-to-eight expansion and the excluded DKAN fixed
search. Prioritize ordering stability and constrained retries.

Revision 94 (21 December 2026). Record the four-subject recovery,
source omission and DKAN ordering studies. Prioritize invalid-query
recovery and stronger independent evidence before adoption.

Revision 95 (21 December 2026). Record the independent correction,
file and paging checks. Prioritize an authorized publisher collection
before adding more heuristics to the lab.

Revision 96 (21 December 2026). Prioritize a frozen public-data
collection and isolated local experiments before any publisher pilot.

Revision 97 (21 December 2026). Record verified local imports,
sequential operation and the next local evaluation checkpoint.

Revision 98 (21 December 2026). Record the original CMS baseline,
separate diagnostic and next local search and metadata comparisons.

Revision 99 (21 December 2026). Record paired query length and subject
guidance results and keep the local publisher comparison separate.

Revision 100 (21 December 2026). Record the enforced search comparison
and prioritize source verification before any change to defaults.

Revision 101 (21 December 2026). Record paired verification and native
publication results, CKAN ranking drift and the next held-out study.

Revision 102 (21 December 2026). Record fresh-question confirmation,
verifier tradeoffs and next tests for broad matches and early stopping.

Revision 103 (21 December 2026). Record verified first searches and
prioritize a fresh test of deterministic safeguards and outcome matching.

Revision 104 (21 December 2026). Record the fresh outcome study and
prioritize overlap confirmation and recovery after source rejection.

Revision 105 (21 December 2026). Record the targeted retry study.
Prioritize correct missing-file responses and procedure verification
on the unchanged local catalogue.

Revision 106 (21 December 2026). Record the paired file and procedure
study. Prioritize a file-specific response and validation on held-out
procedures and populations.

Revision 107 (21 December 2026). Record the file response format
and second source check. Separate reader availability from model
answers and prioritize explicit conflict warnings.

Revision 108 (21 December 2026). Record the reader availability
comparison and targeted source warnings. Prioritize verification
of uncertain proposals and a new search for explicit conflicts.

Revision 109 (21 December 2026). Record the uncertain-verdict
and additional-search study. Prioritize fresh local retrieval
controls and bounded malformed-only verification recovery.

Revision 110 (21 December 2026). Document transfer to unfamiliar
synthetic records on isolated portal copies. Separate observed
verification failures from forced controls and prioritize scope
coverage and harder positive and negative examples.

Revision 111 (22 December 2026). Record the competing-title
study, the loss of valid matches under hard scope checks and the
separate benefit on missing targets. Prioritize observable
contradictions and subject-only fallback with fresh controls.

Revision 112 (22 December 2026). Record semantic verification and
subject-only fallback on the original and reversed targets. Adopt
the semantic check as a local comparator and prioritize unfamiliar
series and answerable retrieval failures.

Revision 113 (22 December 2026). Record verification on unfamiliar
series and the separate subject-word comparison. Prioritize evidence
for requested breakdowns and distinguish age, timing and unknown
measurement families before any rollout.

Revision 114 (22 December 2026). Record the grouping and verifier
comparison and correct the previous study's numerical counts.
Prioritize answerable grouped data and independent validation of
the procedure exception before adoption.

Revision 115 (22 December 2026). Record matched grouped and unfamiliar
measure results, document the corrected reader transport and prioritize
evidence field choice and row verification.

Revision 116 (22 December 2026). Record the field list and recovery
comparison. Prioritize matched column names and types, followed by
guarded neutral recovery and explicit abstention.

Revision 117 (22 December 2026). Record the column and recovery
experiment. Prioritize evidence checks for replacement answers,
separate abstention decisions and harder paired questions.

Revision 118 (22 December 2026). Record row verification and refusal
outcomes. Prioritize independent evidence checks and recovery of
correct values with incomplete citations.

Revision 119 (22 December 2026). Record the verifier stress tests
and matched citation recovery results. Separate parsing from
selection and prioritize coverage of one cached real layout.

Revision 120 (22 December 2026). Close the two local verification studies,
consolidate the 0.11 evidence and move the Observatory workflow review
ahead of regression implementation. Preserve the external pilot hold.

Revision 121 (22 December 2026). Complete the first publisher workflow
increment. Carry the flat-total example into named evaluations before
adding owner-defined decisions or CI integration.

Revision 122 (22 December 2026). Complete the named evaluation workflow
on the local development sites. Next, evaluate owner-defined thresholds
and identify cases where incomplete coverage prevents a decision.

Revision 123 (22 December 2026). Complete the named repeat regression
check, report and opt-in gate. Prioritize identification of saved
decisions, then mobile navigation and specialist tools.

Revision 124 (22 December 2026). Complete 0.13a–c with publisher
navigation, durable decision summaries and specialist command discovery.
Next, plan matched native API and MCP comparisons. Keep the external
pilot on hold.

Revision 125 (23 December 2026). Start 0.14 with a common set of
graded attempts for all requested access methods, then add bounded
local MCP trials and evidence inspection. Keep the external pilot on
hold. Existing decisions and comparisons across runs remain unchanged.

Revision 126 (23 December 2026). Live local MCP trials join Direct and
Guided in the workspace and CLI. Keep connection registration on the
owner process. Next, inspect matched evidence before enabling hybrid
access. The external pilot stays deferred.

Revision 127 (23 December 2026). Complete the overnight reliability
review. Separate direct requests and MCP messages in agent reports,
preserve unknown delivery and improve incremental test selection.
The two complete local sweeps passed. Keep 0.14c next.

Revision 128 (23 December 2026). Add a [historical experiment review](historical-findings.md)
and matched aggregate counts. Keep 0.14c focused on evidence inspection.
Separate retrieval, completion and citation failures. No default change
or external pilot follows from the retrospective.

Revision 129 (23 December 2026). The [0.14c evidence inspector](access-evidence.md)
links changed outcomes to matched attempts. Test what MCP can measure
before introducing a combined access method. The shared HTTP budget
and dataset binding remain open.

## Revision 130 · 23 December 2026

[0.14d](mcp-visibility.md) extends data visibility to approved MCP row
calls in the workspace, CLI and offline viewer. Distinguish server
pagination from the client's row limit and later delivery. A publisher
walkthrough remains next. Hybrid access and external trials stay deferred.

## Revision 131 · 23 December 2026

[0.14e](grant-order.md) follows unique extrema from the admission snapshot
to the exact preview in the CLI and Observatory. [The paired study](../docs/grant-order.md)
compares the two grant orders with the same answer keys and controls.
Keep new model trials, additional access methods and publisher changes
separate from this measurement.

## Revision 132 · 23 December 2026

[0.14f](grant-boundary.md) repeats the count controls on unchanged
resources and compares position within and across a 100-row page.
Test an explicit next-page indication before changing access defaults.
Use identical-order copies to examine MCP total delivery and preserve
the within-page DKAN accuracy issue as a separate question.

## Revision 133 · 23 December 2026

[0.14g](grant-pagination.md) adds optional next-page guidance to the
Observatory and CLI. Local tests found higher accuracy after row 100
and lower accuracy on the first page. The [count replication](../docs/grant-pagination.md)
redirects investigation toward successful delivery of totals and the
different failure paths for Gemma on CKAN and GPT-OSS on DKAN.

## Revision 134 · 23 December 2026

[0.14h](grant-retention.md) adds running-value reminders, count-specific
MCP tool descriptions and private query diagnostics. [The study](../docs/grant-retention.md)
supports a simpler count interface experiment. The running reminder
changed continuation, so the next retention study should equalize page
delivery before attributing changes to memory.

## Revision 135 · 24 December 2026

[Minimal count and fixed pages](../docs/grant-fixed.md) completed
the proposed count and retention studies. The next questions cover
verified cross-page calculations, unfamiliar totals and explaining
CKAN program identity limits in comparisons. The publisher walkthrough
remains open. No change to defaults or public pilot approval.

## Revision 136 · 24 December 2026

Prioritize the publisher demo and pause new experiments. Prepare
a local rehearsal workspace, improve evidence inspection, and verify
the presenter path before the freeze. Adopt a standing three-model
review workflow with optional isolated coding assignments.

## Revision 137 · 24 December 2026

Complete the 0.15b publisher redesign. Separate observed failures from
coverage and make question selection, trial limits, saved baselines and
the next test in a report easier to review. The next checkpoint is an
independent rehearsal of the recorded walkthrough and fallback handouts.

## Revision 138 · 24 December 2026

Verify the installed CLI, recorded walkthrough and offline fallback.
Provide a separate publisher briefing and operator card. Keep the event
date, human rehearsal and freeze open. Studies and the pilot remain paused.

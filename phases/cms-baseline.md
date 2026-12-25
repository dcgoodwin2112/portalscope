# 0.11g · Local CMS baseline

21 December 2026 · Critical · base a0a976d. Codex owns checkout-only
tools, tests, local operation and results. Fable 5.2 independently
reviews design, trust boundaries, changes and aggregate results.
No live publisher access, metadata edits, installed changes or model
management. Use the [pinned lab](../docs/real-data-lab.md).

## Before inference

Hypothesis: natural-language search may lose the correct table before
a model can read it. Distinguish retrieval from choice and interpretation.
Use all six readable tables, eight numerical tasks (including one
two-row difference), one unavailable cell, two metadata-only topics
and one absent topic. Freeze exact questions, evidence coordinates,
fixed keyword controls and independently transcribed expected results
before inference. These are exploratory tasks chosen after inspecting
the data. Reserve new questions for confirmation.

Use Gemma 4 E2B and GPT-OSS 20B locally with the previous 32k runtime
pins, temperature 0, seed 41 and 2,048 output tokens per call, one
request per stage, 60s model channel limit. Repeat all twelve questions
twice with fresh calls in reversed seeded order. Following Fable's
review, generate one initial search per model, question and pass,
pair its validated terms across portals and also run fixed keywords
without inference. Thus 48 independent starts, 96 site paths, at most
288 calls including up to 48 paired repairs and 192 selection and
answer calls. DKAN, CKAN, CKAN, DKAN blocks. A single shorter query
is allowed only after invalid or zero-hit search, shared when both
sites qualify. No repair when a nonempty list misses the target.
Record initial and assisted outcomes separately.

Native anonymous search, first eight in returned order. Show original
titles and descriptions, local file availability and opaque numbers.
No known IDs, expected values or evidence hints in requests. Choose
one table or explicitly decline. Offer verified local CSV rows via a
common bounded reader limited to the state in the question or all
national rows. A state file without a named state shows no rows.
No answer-key filtering by measure, column or date. Compare each
download to the approved file. This tests search and use of a common
reader, not independent API discovery or native datastore syntax.

Score numeric value separately from evidence and response contract.
Require exact decimal result, right selection, row number(s) and
column for support. Missing cell requires correct evidence and
unavailable status. Missing file requires the corresponding entry
and explicit no-file response. Absence requires an explicit decline
after a valid zero-result query plus an empty fixed probe and prior
inventory check. Never count an invalid call or silence as restraint.
Report correct selection conditional on visibility and end-to-end
scores over all starts. Record wrong selections, first-search misses,
repeat flips and per-question results. Changes in either direction
are descriptive. No causal improvement or harm decision from two
unchanged repeats. Incomplete blocks, changed pins, provider failures
or missing usage invalidate comparisons. Preserve partial attempts
and count them separately. Stop on integrity errors.

Model outputs are untrusted. Use existing strict tools, plain validated
queries, pinned loopback endpoints via Fetcher and known file keys only.
Check site inventory, files and rows before and after each block.
No raw replies or portal text in result logs. Only validated terms,
structured grades and usage remain private. No arbitrary model URLs.

## Additional diagnostic · declared after DKAN pass 1

The first DKAN block had no correct target exposure on model searches.
It cannot diagnose interpretation. After completing and sealing all
four independent blocks, run a **separate exploratory replay** with
the fixed subject terms, unchanged ranked cards and verified CSVs.
Use all 11 present topics, including both catalogue-only questions.
Exclude only the intentionally absent subject. Do not add these scores
to the baseline. A short topic probe is privileged information.

Use the same prompts, scored stages, engine settings and seeded reversed
order per pass. Run serially. No retries. Count even unsuccessful calls
against 176 maximum. Preserve partial files on error and exclude an
incomplete diagnostic. Within one pass, reuse a complete continuation
only where the model, task and ordered CMS keys are identical. These
determine all prompt bytes under the fixed source and code, including
the complete possible table views. Never reuse between passes. Report
distinct continuations, control ranks, selection and answer support,
with separate results for the arithmetic, zero and unavailable cases.
No ranking, optimization or causal claims from this diagnostic.

## Independent results

All 48 initial proposals were paired across both local portals.
Two passes produced 96 site paths including eight for the absent
library topic. The table covers the other 88 paths with a corresponding
catalogue entry. Each row contains 16 numeric cases, two missing-cell
and four missing-file cases. The corrected search is cumulative.

| Site and model | First visible | After one retry | Right choice | Wrong choice | Supported by pass | Supported |
|---|---:|---:|---:|---:|---|---:|
| DKAN · Gemma 4 E2B | 0 | 0 | 0 | 0 | 0, 0 | 0/22 |
| DKAN · GPT-OSS 20B | 0 | 0 | 0 | 0 | 0, 0 | 0/22 |
| CKAN · Gemma 4 E2B | 4 | 4 | 4 | 1 | 1, 1 | 2/22 |
| CKAN · GPT-OSS 20B | 2 | 3 | 3 | 1 | 1, 2 | 3/22 |

The right source appeared in 7/88 cases, was chosen in 7/7 and yielded
5/7 supported answers. These are small, selected denominators. All
five were numeric (5/64). Both models cited the national Medicare
median on both CKAN passes. A shorter search recovered the California
spending score for GPT-OSS only on pass two. That was the only flip
in support on the 11 present topics. Both chose Unplanned Hospital
Visits for the national heart failure death rate on CKAN pass two.
The correct table was absent from those lists. Gemma found the state
infections entry on both CKAN passes but did not return the required
missing-file answer. The logs intentionally omit raw responses.

The initial tool contract rejected 3/22 Gemma and 14/22 GPT-OSS
proposals on present topics. They never reached either search API.
The validator accepts one to eight plain words or eligible years,
rejects Boolean operators, and enforces the tool-call format.
These failures cannot be attributed to portal ranking. The other
27 proposals produced 54 initial searches. A valid but empty query
permits a single rewrite. A nonempty irrelevant list does not.
Short control probes exposed every target, 88/88. For the separate
library case, 2/8 paths completed the required empty-search decline.
The schema only permitted zero on an empty list. This is a protocol
check, not a free choice to abstain.

### Where eligible searches ended

For each initial condition, cells show final rejected / empty /
nonempty without support / supported. Excludes the absent topic.

| Site and model | Initial rejection | Initial empty search | Initial hits, no retry |
|---|---|---|---|
| DKAN Gemma | 0 / 3 / 0 / 0 | 7 / 12 / 0 / 0 | 0 / 0 / 0 / 0 |
| DKAN GPT-OSS | 6 / 8 / 0 / 0 | 7 / 1 / 0 / 0 | 0 / 0 / 0 / 0 |
| CKAN Gemma | 0 / 3 / 0 / 0 | 6 / 8 / 0 / 0 | 0 / 0 / 3 / 2 |
| CKAN GPT-OSS | 6 / 6 / 2 / 0 | 5 / 0 / 0 / 1 | 0 / 0 / 0 / 2 |

A higher number of final rejections can follow a valid but empty
search. This does not establish that repair caused a loss of support.

## Diagnostic results

Every subject probe returned the target first (48 paths) or second
(40). Both models chose it on every path. The spending pair reversed
order between platforms. Nine other questions had byte-equivalent
inputs within a pass. The 88 site paths therefore represent 52
distinct continuations, 47 supported. The unit count is
(9 + 2 × 2) × 2 models × 2 passes. There were no failures on the
order-reversed spending questions. Repeats used fresh model calls
but are not independent samples. These data do not establish site
parity, model superiority or the effect of a publisher edit.

| Question | Gemma per site | GPT-OSS per site |
|---|---|---|
| National median | 2/2 | 2/2 |
| State spending score | 2/2 | 2/2 |
| National CT score | 2/2 | 2/2 |
| State recall score | 2/2 | 2/2 |
| Two-row difference | 1/2 | 2/2 |
| Mortality rate | 2/2 | 2/2 |
| Ulcer count | 2/2 | 2/2 |
| Fracture count of zero | 2/2 | 2/2 |
| Unavailable heart attack cell | 2/2 | 2/2 |
| Survey without local file | 0/2 | 2/2 |
| Infections without local file | 0/2 | 2/2 |

Per portal, Gemma supported 17/22, including 15/16 numeric results.
Its second difference response failed the answer contract, so a
calculation error cannot be inferred. It missed all four missing-file
responses while returning the required shape. GPT-OSS supported
22/22 including 16/16 numeric results. Of the 52 distinct diagnostic
continuations, Gemma supported 21/26 and GPT-OSS supported 26/26.
The independent study used 48 initial calls, 48 repair calls and
62 choice or answer calls. The diagnostic used 104 calls. The total
was 262 local model calls and 165,545 reported tokens.

## Integrity and review

Codex ran the installed resident models, portal checks and checkout
commands. Fable 5.2 independently reviewed the plan and threat model,
query generator, integrated runner, fixes, diagnostic, analysis code
and aggregate results. The operator evidence is from actual local
runs. Fable evaluated scoped excerpts without direct access to the lab.

- The initial generator freeze delimiter also matched a literal in
  the runner. Verified both generating files against commit f1d99f3
  and pinned their full sections separately before scoring. The
  baseline seal covers the entire assembled runner, protocol and
  all 48 proposals. This supplements the original partial freeze.
- Retries apply in the site blocks, after eligibility is known. Exclusive
  writes preserve partial attempts. No block was restarted. The
  diagnostic validates all ordered lists and possible reads before
  scoring, verifies the prior seals and binds its outcomes to its
  code and input hashes. One operator ran the stages serially.
- The reviewer highlighted that a missing-file status on an unrelated
  source could look correct. Require the right selection for missing
  evidence. Keep numeric coincidences separate from supported answers.
  Counts use one-based ranks and Boolean grades. The report splits
  final query failure from invalid choice and answer contract failure.
  It counts shared attempts once for calls and tokens.
- The absent task has a constrained decline and no diagnostic arm.
  No free-form explanation or general ability to abstain is assessed.
  Searches which returned unrelated records remained eligible for
  choice. No target was inserted into a model-generated search.
- Rechecked inventories, source bytes, paged row contents and model
  runtime around the four blocks. Both labs are stopped. Both original
  53-entry synthetic inventories and pinned records matched prior
  evidence. All model and portal operations were local. No CMS
  requests, live pilot, metadata changes or installed defaults.

The full isolated suite passed 2,380 tests. The final reporting
refinement adds one focused test. All 22 new reverse mutations
were detected. HTML passed narrow and desktop checks and printed to
two pages. Full mutation and installed-wheel checks remain before
merge. Run [the offline report](../docs/real-data-lab.md#phase-011g--baseline-commands)
from the original checkout.

## Recommendation

Freeze a local query-length comparison before optimizing metadata.
Compare unchanged queries with one-, two- and three-word probes and
a model-generated subject search. Track rejections, empty responses,
wrong choices and supported answers. Use held-out questions to
compare the agent-side change separately with a reversible publisher
edit and a no-edit repeat. Keep missing-file cases distinct. No
external pilot or refresh is required.

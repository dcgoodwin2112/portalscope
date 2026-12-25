# Catalogue scope and typed reads

20 December 2026 · Base 3f8c738 · Critical. Codex owns the checkout
research tools, workspace, tests and integration. Claude Fable 5.2
reviews design, threats, integrated changes, fixes and interpretation.
Owner requested continuation on both anchor models and local portals.
No publication, arbitrary targets or changes to prior grades.

## Protocol before inference

Use the [eight frozen questions and data sources](eight-source-comparison.md).
Read both local APIs at start and finish. Require identical pinned
metadata, identities, complete data, count keys and trust configuration.
Verify local installation and code. Send only synthetic URLs, questions,
public cards, canonical actions and one selected count to local LM Studio.
Never retain raw replies or call IDs. Allow at most three posts per trial,
60 seconds per post, 180 seconds total and 2,048 reply tokens per post,
temperature zero, seed 41 requested. No retries, replacements or assisted
exposure. Require all planned rows, stable inputs, successful exit and
summary. A provider fault invalidates that study. A response length stop
is an unsuccessful trial. Do not pool the two experiments.

### I · Can a typed selection be made reliably?

Seed 20261221. Each model/site cell gets eight questions once per
method. Balance target positions and which method comes first. Shuffle
pairs. 32 pairs, 64 trials, at most 192 posts. The reference is the
previous catalogue function then typed read. Add only a requested
JSON schema on the read turn. The schema requires a single integer
read field from 1 through 8. Both still get the same strict grader
and unconstrained final JSON answer. Classify read outcomes as absent,
length, unexpected call or stop, empty, accepted, fenced, non-JSON
text, malformed JSON, wrong shape or keys, noninteger, out-of-range
or other rejected encoding. Do not repair. A provider rejection is
an adapter failure. It cannot be interpreted as a model error.
Each comparator is rated separately and needs seven valid reads out of eight in each of the
four cells. Report selection per valid read and support per assigned
slot separately. No claim of equivalence to a tool or server enforcement.

### II · Does explicit title wording help?

Independent of I, fix the previously reliable staged two-function
interface and strict grading. Only the dataset title in the in-memory
cards changes. Replace a neutral mineral label with the responsible
office, unit and inclusive date range. Descriptions, table names,
data, questions, keys and tool definitions stay fixed. This tests
matching to a bundle of title cues, including length and lexical
overlap. It cannot isolate individual wording choices or measure
unconstrained API discovery.

Seed 20261222. Within each model/site, all eight questions appear
once at each position per condition. Retain distractor order within
each pair. Assign neutral first four times per question and per
position. Randomize sequence across blocks and pairs. Interleave a
second identical presentation of one neutral and one explicit input
per question per cell in a later block. Balance control positions.
Examine these 16 no-edit pairs per cell separately from the 64 primary
pairs. Total 576 trials and at most 1,728 posts.

A cell gain requires at least eight net additional supported answers
per 64, strictly exceeding the largest absolute within-title repeat
net rate scaled to 64, nonnegative net in each order subset, gains
on at least four questions and no question losing more than one net answer.
Apply the symmetric rule to harm. Report a general gain only if all
four pass. Otherwise report mixed or inconclusive. A baseline above
56/64 has insufficient room for that gain. Report gains and losses,
valid reads, correct source, tied counts, factual answers, support,
early and late positions and costs. Repetition is descriptive.

Fable's plan and threat review led to an explicit diagnostic taxonomy,
separate ceilings per cell, both kinds of unchanged controls and
a scaled repeat threshold. Freeze the shared protocol before the
metadata experiment. Preserve the previous withheld cases.

## Workspace boundary

Add an opt-in structured protocol. Leave existing shuffled and rotated
methods and records readable. Reject arbitrary tools, malformed or
mixed calls and duplicate keys. Bind the protocol to plans, consent,
results, reports and repeat runs. Never combine different protocols
into a matched comparison. Test scripted and local adapter paths,
private evidence boundaries, both interfaces and installed operation.

Fable's integrated review raised three issues. Report an explicit
insufficient-room designation for an otherwise inconclusive ceiling
cell, specify net losses per question and require strict parser and
category agreement. Both diagnostic arms receive independent ratings.
The overall diagnostic decision refers to the new schema variant.

## Frozen previews

The model files, runtime and local snapshot match the previous
eight-view study. Blind choice of the first table gave one supported
answer per eight diagnostic slots and eight per 64 title slots for
both methods in each model/site cell. All 21 initial reverse
mutations were detected. Freeze the source tree for both experiments
before workspace integration.

| Study | Approval digest |
|---|---|
| Typed read | `c4baf67ce77419c0d92657387d152f809b895b2bb5c7e839ccb11ba729a8b661` |
| Title change | `17dad90ceb4d878d070a1ca29341aca4b57645778334c5f6cd89eba4003a2d72` |

Explicit card snapshot
`a47cea0e550672744f3f3c7efc9a0090ec18ae585d4bd6704680cb09e1d04d68`.

## Implementation and review

Shared the staged reader between the research command and the opt-in
workspace method. Text stays the default. Rotations request fixed
decoding and record the comparison context. Shuffled runs are
ineligible for publisher impact. Local trial receipts bind the
protocol, instructions, function definitions, settings and results.
A reader sees public cards and one count. The private target and all
other counts stay with the operator. Compact output and printable
reports separate steps and suppress question text, cards and IDs.

Claude Fable 5.2 reviewed the integrated workspace diff against
af8b162. Three findings received, two behaviors reproduced and one
claim dropped.

- A tool call paired with a plain stop was being graded as a model
  miss. The adapter now rejects inconsistent envelopes without a
  grade. See `ProviderBoundary.test_inconsistent_stop`. A valid plain
  reply without the requested action remains an unsuccessful attempt.
  Length stops remain visible failures by design. No silent fallback.
- Earlier launches allowed a shuffled text baseline and rotated
  text retest. They were already incomparable under `compare`.
  Keep the new refusal at launch to prevent a misleading pairing.
  Previously saved text results remain readable. The terminal
  scenario verifies refusal across protocols.
- The text challenge already supplies `delivered`. Checked the
  original function and both text and structured result views in
  Chrome. No fallback based on a chosen number is needed.

The independent fix audit found no confirmed violations. Checked the
open questions in `Fetcher._model_post` (deadline outcomes),
`providers._read` (malformed envelopes become provider failures) and
`source_choice.compare` (protocol equality). A fresh Fable operator
session used the installed manual to propose a scripted rotation.
Codex executed that recipe on fresh installed DKAN and CKAN fixtures
with zero local interval. Compact scores use `data.run.score` while
full scores use `data.run.view.score`. Both repeats were comparable,
both supported the expected count and neither exported report
revealed the question, IDs, selected label or row count.

Installed wheel checks passed for both portals, attached commands,
MCP, tasks and validation. Desktop and 390px Chrome tests covered
keyboard selection, reduced motion, resetting consent, study preview,
both methods, rerun settings, milestone cards, printable report and
impact filters. An initial browser check found a missing version in
the preview. Added it and verified the rebuilt wheel. No inference
was used in these acceptance tests.

The isolated baseline suite passed. Of 107 affected reverse mutations,
106 initially failed their tests as expected. One substituted a
two-card schema in every receipt. The original check changed both
the size and the receipt data, so it could not detect that substitution.
Added `test_structured_proof` to change only the eight-card schema
and explicitly restore both earlier receipts. Reran all 37 mutations
naming the affected source tests and reconciled the IDs. All 107
were detected across these runs. The repository-wide mutation sweep
remains a pre-merge check.

## Results · 20 December 2026

Both studies completed with stable input checks. Replayed each
summary against the frozen source and independently checked the
assigned order, matched inputs, support definition, control pairs,
decision thresholds and totals. Each group uses Gemma 4 E2B or
GPT-OSS 20B and one local portal. No answers were repaired or
retried. Conditions use descriptive repeated measures of the same
eight questions.

### Typed reads · eight trials per row

| Model and portal | Condition | Read | Target | Factual | Format | Supported | Right number without target |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemma · DKAN | typed | 1 | 1 | 1 | 2 | 1 | 0 |
| Gemma · DKAN | schema | 8 | 1 | 1 | 6 | 1 | 0 |
| Gemma · CKAN | typed | 0 | 0 | 0 | 1 | 0 | 0 |
| Gemma · CKAN | schema | 8 | 1 | 1 | 5 | 1 | 0 |
| GPT-OSS · DKAN | typed | 0 | 0 | 0 | 0 | 0 | 0 |
| GPT-OSS · DKAN | schema | 8 | 5 | 5 | 7 | 5 | 0 |
| GPT-OSS · CKAN | typed | 0 | 0 | 0 | 0 | 0 | 0 |
| GPT-OSS · CKAN | schema | 8 | 6 | 5 | 8 | 5 | 0 |

161 local model requests and 96,039 reported tokens. 0 missing usage records and 0 length stops.

The reference returned 22 non-JSON selections, seven malformed JSON
selections, two wrong shapes and one valid read. The requested schema
cleared the 7/8 requirement everywhere. Of 32 successful reads,
13 selected the target. One GPT-OSS CKAN answer used the right source
but returned the wrong number. A schema is useful as an executable
comparator. It does not guarantee interpretation. This diagnostic
does not compare a schema directly with the staged reader.

### Structured selection · 64 assigned trials per row

| Model and portal | Condition | Read | Target | Factual | Format | Supported | Right number without target |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemma · DKAN | neutral | 64 | 17 | 25 | 64 | 17 | 8 |
| Gemma · DKAN | explicit | 64 | 35 | 42 | 64 | 35 | 7 |
| Gemma · CKAN | neutral | 64 | 16 | 23 | 63 | 15 | 8 |
| Gemma · CKAN | explicit | 64 | 39 | 45 | 64 | 39 | 6 |
| GPT-OSS · DKAN | neutral | 64 | 37 | 44 | 64 | 37 | 7 |
| GPT-OSS · DKAN | explicit | 64 | 51 | 57 | 64 | 51 | 6 |
| GPT-OSS · CKAN | neutral | 64 | 39 | 49 | 64 | 39 | 10 |
| GPT-OSS · CKAN | explicit | 64 | 52 | 58 | 64 | 52 | 6 |

1,728 local model requests and 1,108,036 reported tokens. 0 missing usage records and 0 length stops.

Costs above include repeats. Neutral and explicit refer to title
wording. Every question occupied each position once per condition.
Both groups of cards already described the correct scope in their
descriptions.

### Supported answer changes

| Group | Won | Lost | Net | Neutral first / explicit first | Neutral repeat W/L | Explicit repeat W/L | Decision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemma · DKAN | 22 | 4 | 18 | 10 / 8 | 0/0 | 0/0 | gain |
| Gemma · CKAN | 25 | 1 | 24 | 12 / 12 | 0/0 | 0/0 | gain |
| GPT-OSS · DKAN | 17 | 3 | 14 | 10 / 4 | 0/0 | 0/0 | gain |
| GPT-OSS · CKAN | 14 | 1 | 13 | 6 / 7 | 0/0 | 0/1 | gain |

Net change per question, in the fixed order in [catalogue_eight.py](../tools/catalogue_eight.py).

| Group | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemma · DKAN | 5 | 4 | 0 | 1 | 5 | 2 | 0 | 1 |
| Gemma · CKAN | 6 | 4 | 1 | 2 | 6 | 2 | 1 | 2 |
| GPT-OSS · DKAN | 1 | 0 | 0 | 3 | 2 | 2 | 5 | 1 |
| GPT-OSS · CKAN | 1 | 1 | 1 | 2 | 1 | 2 | 3 | 2 |

### Which cues and positions mattered?

Each half includes 32 per row. Errors overlap when the wrong
table differs on several dimensions. Comparisons by error type
and position are descriptive.

| Group | Title | Positions 1–4 | Positions 5–8 | Wrong unit | Wrong period | Wrong office |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemma · DKAN | neutral | 16 | 1 | 30 | 24 | 0 |
| Gemma · DKAN | explicit | 21 | 14 | 15 | 14 | 0 |
| Gemma · CKAN | neutral | 14 | 1 | 31 | 23 | 0 |
| Gemma · CKAN | explicit | 25 | 14 | 14 | 11 | 0 |
| GPT-OSS · DKAN | neutral | 20 | 17 | 16 | 12 | 0 |
| GPT-OSS · DKAN | explicit | 28 | 23 | 2 | 11 | 0 |
| GPT-OSS · CKAN | neutral | 23 | 16 | 11 | 14 | 0 |
| GPT-OSS · CKAN | explicit | 30 | 22 | 2 | 10 | 0 |

## Decision and limitations

The supported total rose from 108/256 (42.2%) to 177/256 (69.1%).
That is 78 wins, nine losses and a net 69 additional supported
answers. All four groups met the gain criterion. Of 64 identical
repeats, one lost support, on GPT-OSS CKAN explicit titles.
That series has eight observations, so its scaled floor is 8/64.
The paired gain was 13/64 in that group. This comparison is
descriptive and the repeat estimate is coarse.

Mistaking payments for contracts or vice versa fell from 88 to 33.
Wrong periods fell from 73 to 46. Neither condition produced a
wrong office. Gemma's later positions improved from 2/64 to 28/64
and still trailed its first four positions at 46/64. GPT-OSS went
from 26 to 21 period errors. Even with explicit titles, 25 correct
counts came from the wrong table.

Codex and Claude Fable 5.2 independently agreed on all four gains
and the diagnostic after checking the complete tables. The initial
review excerpt omitted the GPT-OSS CKAN explicit row and pooled
two repeat series in the interpretation. Supplied the missing row
and reapplied the frozen separate thresholds. No grades changed.
The result warrants a further controlled test. It does not warrant
automatic renaming, a platform ranking or a claim about unrestricted
navigation. Office, unit, dates, title length and lexical overlap
varied together. Next isolate the unit and period cues on new
questions and control wording length, overlap and position. Keep
the previous permit and inspection holdouts reserved.

Both read-only previews matched byte for byte after the experiment
using frozen revision af8b162. Verified 640 assigned records, 1,889
local model requests and 1,204,075 reported tokens, including repeats.
The final suite passed 2,284 tests. Verified the offline comparison
brief in Chrome at desktop, mobile and print widths and generated a
two-page PDF. The private trial CSV records the original block for
each repeat and the actual sequence separately. The [research
guide](../docs/catalogue-eight.md#selection-diagnostics-and-title-comparison)
covers reproduction. No portal changes, external staging or release.

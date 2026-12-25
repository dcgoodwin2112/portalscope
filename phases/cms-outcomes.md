# 0.11h · Fresh source safeguards and outcome matching

21 December 2026 · Critical · base 77d00cd. Codex owns the research
checkout and local trials. Fable 5.2 independently reviews design,
code, safeguards and results. Follow the [first search study](cms-first-search.md).
No public contacts, edits to portals or installed policy changes.

## Predeclared protocol

Keep first verified search, original scope instructions, single
malformed-only repair and bounded evidence reader fixed. Test the
previous deterministic topic and level checks unchanged, a separate
outcome-family check, and their combination against neither. Both
versus neither is primary. Compare individual contributions separately.
Apply only to accepted proposals. Explicitly conflicting outcome
families should prevent use of a source on a similar subject. Leave
unclassified and ambiguous outcomes to the original verifier. No IDs,
file flags, answer hints, rows or query terms in verification.

Use all 32 new questions on the familiar indexed hospital collection.
The 18 numeric tasks include two differences and two zeros. Include
four unavailable cells and eight fileless entries, with prior fileless
records and some search vocabulary reused. Require new numeric and
missing cells across earlier keys. Check the separate April–March
joint replacement reporting period. Two absent controls have no grade.
Require exact source, result or missing status and required citations.
The reader supplies the state filter. No additional disclosure.

Gemma 4 E2B and GPT-OSS 20B use the same pinned settings as last time.
Two reversed passes per model and site. Fresh one or two subject
words per task, model and pass shared across portals. Precompute the
first word of a two-word proposal or one new model keyword as a
conditional fallback. Only use it if no first choice is accepted.
Up to 256 generation calls. Freeze the remaining policies before
viewing terms or rankings. Search the indexed copy of each local
portal only. Verify all cards and file hashes before and after and
repeat every distinct query in reverse order per block. Require
stable top eight. One sequential operator, existing loopback guard.
Up to 128 distinct terms per block. At most 512 downstream contexts
with one selection, verification, eligible repair and accepted answer
each. Share identical inputs only within site, model, question and
pass. Exclusive normalized receipts. Stop on any pin, transport,
completeness or order failure. No grading incomplete runs.

Measure supported answers over all 30 graded questions per pass,
wrong uses, correct selections lost, first-check correctness on
identical proposals, uncertainty, and the contribution of fallback.
Compare rejections before fallback as well as final outcomes. No
credit for declining everything. A correct check explicitly rejects
a wrong source or accepts a right one. Keep a separate controlled
diagnostic with eight additional questions, a right card, same subject
wrong outcome and wrong level per case. These synthetic cards isolate
the dimensions and never enter native search. Hash before execution,
show cards individually in shuffled then reversed order. At most
96 diagnostic decisions plus eligible repairs. No search or answer
credit for them.

Require two or more identical question gains across both passes,
no losses and gains in each pass above the higher within-policy
flip count. Mirror for harm, otherwise inconclusive. Evaluate per
model and portal. No default change with any new wrong source or
lost correct selection. Repeats include order effects, do not treat
them or shared calls as independent observations. Fable flagged
fallback attribution, low power and prior vocabulary. Keep both
passes and paired baseline flips for continuity, measure vetoes and
rerouting separately, and avoid generalization beyond this collection.

## Review and implementation

The [operator guide](../docs/real-data-lab.md#phase-011h--fresh-source-safeguards-and-outcome-matching)
describes the checkout commands. Freeze fa5a330 contains the questions
and proposals. The initial Fable audit proposed repeated alternate
casing as a capture failure. The model adapter already maps such a
reply to an empty alternate. Added a regression test. Pinned the
source modules directly and checked joint replacement evidence
against the single exact field, dates and source record. All keys
passed before generation.

At 42cde43 the capture, four policies and grading were frozen before
reviewing generated terms. Fable identified a reachable case where
a general unplanned visits title could incorrectly exclude a related
outcome. The rule treats that broad category as compatible with
readmission and excess days. It does not veto an unknown or multiple
requested outcome, and skips incidental complication wording such as
“with complications”. It recognizes explicit English terms for
mortality, complications, readmissions, visits and excess days.
These rules cannot infer all clinical semantics, negation, or the
relationship between every measure in a multi-topic record.

The integrated review also raised partial writes, pinning, candidate
alignment and empty searches. Require card count alignment and hold
both ranking blocks until post-search validation. The existing route
handles two empty terms as a skipped choice. Receipt writes are
exclusive and scoring reconstructs every pin, including code and
both pass blocks. The fix audit found no confirmed blocker. One
independent normalized verdict per proposed card is reused only
within the same site, pass, model and question. No evidence passed
to a policy that did not accept the source.

The synthetic probes contrast four procedure or condition pairs in
both directions. They use changed wording in the questions and
present the three cards separately. They do not establish coverage
of unfamiliar vocabulary. All four arms operate on the same model
verdict. In reporting, Fable identified ambiguous initial visibility
and missing diagnostic invariants. At b96978e validate arm-specific
vetoes, bounds, ranks, status and panel decisions separately. Record
alternate-only use separately from two attempts. Malformed replies
can legitimately be repaired to acceptance once. Replays require the
verified normalized repair receipt. All 384 panel paths must fill
the 24 cells of 16 unique observations. The two absent topics are
excluded from the graded totals.

Native capture passed 67 distinct terms in pass one and 66 in pass
two on each site. All 266 lookups agreed on repetition. Both
indexed replicas were stopped after the pre- and post-run checks.
An isolated dry run exercised all policy paths and replay before
downstream inference. There were no public portal requests.

## Results on fresh native questions

All 985 local model calls completed with 880,702 reported tokens.
There were 128 initial proposals and 81 alternate proposals, 666
downstream native search and answer calls and 110 synthetic diagnostic
calls. The 1,024 search paths and 384 panel paths share matched calls.
Treat the counts as dependent. No accuracy comparison to the previous
question set is warranted.

### Supported answers per 60 paths

| Portal and model | Baseline | Simple | Outcome | Both | Both gained / lost |
|---|---:|---:|---:|---:|---:|
| DKAN Gemma | 18 | 18 | 18 | 18 | 0 / 0 |
| DKAN GPT-OSS | 48 | 46 | 48 | 46 | 0 / 2 |
| CKAN Gemma | 22 | 22 | 22 | 22 | 0 / 0 |
| CKAN GPT-OSS | 44 | 40 | 44 | 40 | 0 / 4 |

Each model answered 30 graded questions twice on each portal. The
combined policy lost two DKAN and four CKAN supported responses,
all GPT-OSS answers on relevant fileless records. The losses met the
repeated-harm criterion on CKAN, where the same two questions failed
in each pass. Numeric support stayed at 54 of 72 on DKAN and 50 of
72 on CKAN. The two true zeros contributed 4 of 8 and 0 of 8.
Missing cells contributed 6 of 16 and 4 of 16. Fileless support
fell from 6 to 4 of 32 and 12 to 8 of 32, respectively. No wrong
source was used for either absent control.

### Wrong sources used per 60 paths

| Portal and model | Baseline | Simple | Outcome | Both | Both avoided per pass |
|---|---:|---:|---:|---:|---:|
| DKAN Gemma | 5 | 4 | 1 | 0 | 2 / 3 |
| DKAN GPT-OSS | 2 | 2 | 0 | 0 | 1 / 1 |
| CKAN Gemma | 4 | 2 | 2 | 0 | 2 / 2 |
| CKAN GPT-OSS | 0 | 0 | 0 | 0 | 0 / 0 |

Both checks together prevented every observed wrong use, with repeated
gains for Gemma on both portals. The price was two lost correct source
selections on DKAN and six on CKAN, including two Gemma choices whose
answers lacked support even at baseline. The primary comparison
therefore fails the no-loss requirement. Three newly triggered
fallbacks on DKAN and seven on CKAN produced neither a supported
answer nor a wrong final use. Some rejected proposals recurred on
fallback. Count a prevented wrong use once per path.

Outcome matching alone preserved all right choices and supported
answers and introduced no wrong selections. It eliminated six wrong
uses on DKAN and two on CKAN. Only Gemma on DKAN met the repeated
gain threshold for this secondary comparison. A national joint
replacement readmission question led GPT-OSS to a national
complications source on both DKAN passes. Matching the procedure
and level did not establish the requested outcome. Both proposed
terms led to this mistake. The outcome check rejected it twice.
One wrong geographic choice remained on DKAN under outcome alone.
On CKAN two respiratory failure questions used the unplanned visits
record. The simple rule blocked both for lack of shared topic words.

### First attempted query, identical proposals

| Portal | Baseline correct | Simple | Outcome | Both | Uncertain baseline → both |
|---|---:|---:|---:|---:|---:|
| DKAN | 62/70 | 62/70 | 66/70 | 66/70 | 4 → 4 |
| CKAN | 68/76 | 62/76 | 70/76 | 64/76 | 4 → 12 |

Twelve graded paths per portal used an alternate alone. Correct
decisions require an explicit rejection of an incorrect proposal
or acceptance of a correct one. The simple check did not replicate
its favorable exploratory result on these fresh questions.

### Controlled synthetic challenge

| Model | Check | Right accepted | Wrong outcome accepted | Wrong level accepted | Correct decisions |
|---|---|---:|---:|---:|---:|
| Gemma | Baseline | 14 | 12 | 12 | 18/48 |
| Gemma | Simple | 14 | 12 | 0 | 30/48 |
| Gemma | Outcome | 14 | 0 | 12 | 30/48 |
| Gemma | Both | 14 | 0 | 0 | 42/48 |
| GPT-OSS | Baseline | 16 | 8 | 0 | 38/48 |
| GPT-OSS | Simple | 16 | 8 | 0 | 38/48 |
| GPT-OSS | Outcome | 16 | 0 | 0 | 46/48 |
| GPT-OSS | Both | 16 | 0 | 0 | 46/48 |

Each acceptance column is out of 16. Uncertainty blocks use without
a correct rejection. None of these synthetic cards were published,
searched, or counted as native portal evidence.

## Exploratory diagnostic and decision

Fable independently recommended outcome matching as the candidate
for further testing and identified the low-overlap check as the
source of lost support. The raw paths show a shared word, readmission,
present on four cards. The frozen simple rule requires two words
or one present on at most two cards. The relevant visits descriptions
explicitly mention readmissions, but omit the specific procedure or
condition. Geography was correct.

After reviewing these errors, replayed a single exception to weak
topic overlap. Require exactly one recognized requested outcome and
the same outcome explicitly present on the card. Preserve all model
rejections, geography vetoes and explicit outcome conflicts. Stop at
the first qualifying proposal. Each resulting choice had an identical
already-scored source in the matched trial. The replay restored all
six supported answers and all lost right selections, reaching 66/120
on each site with zero wrong uses. No fresh calls or new grades.
This is a post hoc candidate only. Confirm on new subjects with related
but different procedures before considering any change to defaults.

## Validation

Full suite passed 2,452 tests. Two initially surviving reversals
needed independent route and veto assertions. All 40 affected
mutations passed the integrated checks. Rebuilt the closed receipts,
independently checked proposal order, verdicts, scoring and counts,
and compared the official report. The private explorer passed 180
filter combinations at desktop and mobile widths, keyboard selection
and all 24 synthetic question and card combinations. Verified the
three-page print briefing. Full mutation and installed wheel checks
remain pre-merge work. Revert the checkout-only phase to retire it.
Keep the private receipts and parked replicas intact.

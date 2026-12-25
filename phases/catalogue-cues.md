# Which title cues help agents find the right table?

20 December 2026 · Critical · Based on 78f3f49. Codex owns the
checkout study, tests and report. Claude Fable 5.2 independently
reviews design, threats, code, fixes and interpretation. The owner
requested a fresh comparison on both local portals and anchor models.

## Before inference

Test whether naming the unit of observation or reporting the inclusive
dates helps more. Expect fewer payment/contract errors from unit labels,
fewer time window errors from dates, and more supported answers when
both appear. Check whether Gemma still struggles at positions 5–8
and GPT-OSS still picks the wrong reporting period.

Use the same eight verified payment views as [the earlier study](catalogue-scope.md).
Keep office, a neutral series name, card order within each comparison,
descriptions, table labels, facts, provider settings and functions fixed.
Cross an informative unit with informative dates in four conditions
(generic, unit, dates, both). Replace absent cues with similar length
neutral text. Vary lexical overlap using newly written direct and
paraphrased questions for each target. Keep earlier holdouts unused.

For each model and site assign all eight targets at each of eight
positions. Use four direct and four paraphrased queries per target
and per position. Counterbalance four presentation orders with a
Williams design. Randomize distractors and interleave groups. Repeat
one identical case per target per condition later in the schedule,
balanced over positions. 1,024 primary trials and 128 repeats.
Compare within the same target, position, question and permutation.

Reuse the staged local reader on the two synthetic DKAN and CKAN
fixtures. No writes to portals. Cap each attempt at three local
requests, 60 seconds each, 180 seconds total, 2,048 reply tokens
each. At most 3,456 requests. Temperature zero and seed 41 requested.
Disclose only synthetic URL, question, public cards, canonical actions
and one count. No raw replies. Recheck pinned inputs, code and local
model installation before and after. Reject incomplete schedules,
provider failure or drift. No repair, retries, replacements or assisted
turns. Score length stops as misses. Report cost including repeats.

## Decisions

Primary outcome is support (correct source, receipt, count and format).
Report target selection and factual accuracy separately, including right
numbers from wrong sources. For each cue calculate the average effect
across both levels of the other cue. Report the interaction, both vs
generic and unit vs dates directly. The latter equals the difference
of the two average effects. Keep position, question style and error
breakdowns descriptive. Tabulate paired gains and losses.

Apply the previous 8/64 minimum to both vs generic, individual edits
vs generic and unit vs dates. Require strict improvement over the
larger absolute repeat net rate of the compared arms, no order subset
losing ground, gains on at least four targets and no target falling
by more than one net answer. Symmetric rule for harm. Otherwise
inconclusive. Call a single cue the general winner only if it beats
the other cue and generic in every model/site group. Distinguish
largest observed effect from a reliable winner. No deployment.

## Review and fixed details

Seed 20261223. Use identical-length title slots (23 and 24
characters, token counts may differ). Change **all eight** titles
together. Scope already appears in every description, so this
measures the additional value of title wording. Each matched set
uses a fresh question for one view, with the wording assignment
balanced over target, position and presentation order. Style
comparisons are descriptive across different permutations.

Following Fable's review, pin the trusted CA and the prior verified
snapshot (which includes complete rows and metadata). The verified
dates are ISO calendar days. Keep tied counts because we observe
the actual chosen table separately. The static numbered reader
uses no model-directed requests. A provider fault or timeout voids
the whole schedule. No partial result is admissible. Require a new
file and disclose any full restart. Flag insufficient room above
56/64 where applicable. Each comparison uses the two possible
relative orders. Repeat rates are coarse, with eight observations
per arm. No significance claims.

Acceptance includes an offline first-card rehearsal (8/64 supported
in every condition), simulated perfect, wrong-source and invalid
responses, consent and drift refusal, and independent replay.
Report the two conditional increments for each cue, their mean
and the difference of increments. Apply the same supported-answer
rule to adding the second cue. A positive result throughout one
model's two sites is model-specific unless both models pass.

Integrated review caught a potential lexical advantage. The earlier
date format also appeared verbatim in descriptions. Use ISO date
ranges in titles and direct questions so neither title cue already
appears verbatim in the descriptions. For a general single-cue
winner also require nonnegative net support on paraphrased questions
vs generic and the rival in each group. Record ceiling for either
arm. Write a new, exclusive file with a flushed plan for every
attempt, then an exclusion marker on failure where possible.
Both local models must be resident before launching.

Frozen preview for 61f9fbe · `5f134a2c2c2826e770a710c1ae53d6e2a912f8e8cb0094434be062d2120ff161`.
The local snapshot matched the previous study. The offline first-card
rehearsal supported 8/64 across all arms and groups. All 34 new
reverse mutations were detected after strengthening the checks for
within-half position changes, source mismatch and interaction sign.
The length check was redundant with strict zip. Reverse the slot
identity check instead to exercise the actual scheduling contract.

## Engineering record

Review target 61f9fbe, test and protocol additions a4dcbfa. Historical
schedule and scoring paths remain unchanged. A checkout-only keyword
in `catalogue_scope.run` supplies a different public question for
this study. The existing staged model adapter enforces allowed
arguments, rebuilding call history locally. The provider cannot
choose another URL. Portal reads are separate from model actions.

Fable 5.2 reviewed the design and threats, then the integrated code
and a fresh audit of the fixes. The integrated review raised seven
points. Reproduced the asymmetric exact date match by comparing
`catalogue_eight.PERIOD` to the descriptions. The new dates use
ISO format. Also reproduced a one-sided ceiling flag and missing
exclusion footer on unexpected interruption. Fixed both. Tests now
check both ceilings, drift and provider exclusions. Added run-time
checks for title lengths and arm separation, froze the source,
verified the installation and documented the coarse repeat rule.
The independent audit found no remaining blocker. The old preview
includes the shared adapter and grader through `code_digest`.
Counts that happen to be equal remain useful tests of source
attribution. A unique-count requirement would remove that check.

The previous preview matched the previous study's data, runtime,
models and schedule. Its consent changed with the shared research
code. Two identical new previews preceded inference. A fresh Fable
operator review prompted clarification of resident and idle model
states, preview consent and matching the footer against the summary.
The operator command is in the [research guide](../docs/catalogue-eight.md#separate-record-types-from-reporting-periods).

## Results by title · 256 trials per condition

| Title | Catalogue | Valid read | Target | Correct count | JSON | Supported | Right count, wrong source |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Generic | 252 | 252 | 113 | 141 | 248 | 113 | 28 |
| Record type | 252 | 252 | 166 | 195 | 250 | 166 | 29 |
| Dates | 252 | 252 | 136 | 142 | 243 | 133 | 9 |
| Both | 252 | 252 | 177 | 196 | 251 | 176 | 20 |

Average effects in percentage points. Interaction measures the change in the value of adding one cue when the other is already present.

| Outcome | Record type | Dates | Interaction |
| --- | ---: | ---: | ---: |
| Correct table | +18.4 | +6.6 | -4.7 |
| Correct count | +21.1 | +0.4 | +0.0 |
| Supported answer | +18.8 | +5.9 | -3.9 |

### Detailed breakdown · 64 trials per row

Position halves and question styles show supported answers out of 32 each. Unit and period errors may overlap.

| Group | Title | Target | Factual | Supported | 1–4 | 5–8 | Direct | Paraphrase | Unit errors | Date errors | Office errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemma · DKAN | Generic | 19 | 29 | 19 | 17 | 2 | 10 | 9 | 26 | 30 | 0 |
| Gemma · DKAN | Record type | 31 | 40 | 31 | 25 | 6 | 19 | 12 | 16 | 21 | 0 |
| Gemma · DKAN | Dates | 25 | 26 | 24 | 18 | 6 | 17 | 7 | 28 | 19 | 0 |
| Gemma · DKAN | Both | 36 | 41 | 36 | 25 | 11 | 26 | 10 | 16 | 17 | 0 |
| Gemma · CKAN | Generic | 20 | 31 | 20 | 18 | 2 | 9 | 11 | 23 | 29 | 1 |
| Gemma · CKAN | Record type | 30 | 40 | 30 | 25 | 5 | 18 | 12 | 16 | 23 | 0 |
| Gemma · CKAN | Dates | 26 | 28 | 24 | 18 | 6 | 18 | 6 | 27 | 19 | 0 |
| Gemma · CKAN | Both | 34 | 39 | 33 | 23 | 10 | 24 | 9 | 17 | 18 | 0 |
| GPT-OSS · DKAN | Generic | 33 | 36 | 33 | 24 | 9 | 17 | 16 | 21 | 8 | 0 |
| GPT-OSS · DKAN | Record type | 51 | 56 | 51 | 27 | 24 | 28 | 23 | 0 | 9 | 0 |
| GPT-OSS · DKAN | Dates | 38 | 39 | 38 | 26 | 12 | 18 | 20 | 19 | 4 | 0 |
| GPT-OSS · DKAN | Both | 52 | 56 | 52 | 27 | 25 | 28 | 24 | 0 | 8 | 0 |
| GPT-OSS · CKAN | Generic | 41 | 45 | 41 | 25 | 16 | 23 | 18 | 16 | 9 | 0 |
| GPT-OSS · CKAN | Record type | 54 | 59 | 54 | 29 | 25 | 32 | 22 | 1 | 9 | 0 |
| GPT-OSS · CKAN | Dates | 47 | 49 | 47 | 27 | 20 | 23 | 24 | 12 | 5 | 0 |
| GPT-OSS · CKAN | Both | 55 | 60 | 55 | 29 | 26 | 32 | 23 | 0 | 9 | 0 |

### Paired support changes · 64 comparisons per row

The first three changes add a cue or both to generic. Unit vs dates favors the record type when positive. Add unit starts with dates and add dates starts with unit. Order shows reference first then alternative first. Floor is the larger scaled absolute net repeat change for that pair.

| Group | Change | Won | Lost | Net | Order | Question nets Q1–8 | Paraphrase net | Floor | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemma · DKAN | unitOnly | 12 | 0 | 12 | 8/4 | 3, 3, 1, 0, 1, 1, 1, 2 | 3 | 0 | gain |
| Gemma · DKAN | datesOnly | 9 | 4 | 5 | 5/0 | 1, 1, 1, 0, 0, 2, 0, 0 | -2 | 0 | inconclusive |
| Gemma · DKAN | combined | 18 | 1 | 17 | 12/5 | 2, 2, 2, 1, 1, 3, 3, 3 | 1 | 0 | gain |
| Gemma · DKAN | unitVsDates | 10 | 3 | 7 | 3/4 | 2, 2, 0, 0, 1, -1, 1, 2 | 5 | 0 | inconclusive |
| Gemma · DKAN | addUnit | 12 | 0 | 12 | 9/3 | 1, 1, 1, 1, 1, 1, 3, 3 | 3 | 0 | gain |
| Gemma · DKAN | addDates | 8 | 3 | 5 | 4/1 | -1, -1, 1, 1, 0, 2, 2, 1 | -2 | 0 | inconclusive |
| Gemma · CKAN | unitOnly | 10 | 0 | 10 | 2/8 | 3, 1, 2, 0, 1, 1, 0, 2 | 1 | 0 | gain |
| Gemma · CKAN | datesOnly | 9 | 5 | 4 | -1/5 | 1, 1, 1, 0, 0, 2, -1, 0 | -5 | 0 | inconclusive |
| Gemma · CKAN | combined | 15 | 2 | 13 | 7/6 | 2, 1, 2, 1, 1, 2, 2, 2 | -2 | 0 | gain |
| Gemma · CKAN | unitVsDates | 9 | 3 | 6 | 4/2 | 2, 0, 1, 0, 1, -1, 1, 2 | 6 | 0 | inconclusive |
| Gemma · CKAN | addUnit | 9 | 0 | 9 | 7/2 | 1, 0, 1, 1, 1, 0, 3, 2 | 3 | 0 | gain |
| Gemma · CKAN | addDates | 7 | 4 | 3 | 0/3 | -1, 0, 0, 1, 0, 1, 2, 0 | -3 | 0 | inconclusive |
| GPT-OSS · DKAN | unitOnly | 19 | 1 | 18 | 10/8 | 2, 1, 2, 1, 4, 2, 3, 3 | 7 | 8 | gain |
| GPT-OSS · DKAN | datesOnly | 6 | 1 | 5 | 2/3 | 0, 0, 0, 0, 1, 0, 2, 2 | 4 | 16 | inconclusive |
| GPT-OSS · DKAN | combined | 19 | 0 | 19 | 10/9 | 2, 1, 2, 2, 4, 3, 3, 2 | 8 | 8 | gain |
| GPT-OSS · DKAN | unitVsDates | 17 | 4 | 13 | 4/9 | 2, 1, 2, 1, 3, 2, 1, 1 | 3 | 16 | inconclusive |
| GPT-OSS · DKAN | addUnit | 18 | 4 | 14 | 6/8 | 2, 1, 2, 2, 3, 3, 1, 0 | 4 | 16 | inconclusive |
| GPT-OSS · DKAN | addDates | 2 | 1 | 1 | 0/1 | 0, 0, 0, 1, 0, 1, 0, -1 | 1 | 0 | inconclusive |
| GPT-OSS · CKAN | unitOnly | 15 | 2 | 13 | 6/7 | 3, 2, 1, 0, 4, 0, 1, 2 | 4 | 0 | gain |
| GPT-OSS · CKAN | datesOnly | 10 | 4 | 6 | 1/5 | 1, 1, 0, 1, 2, -1, 0, 2 | 6 | 0 | inconclusive |
| GPT-OSS · CKAN | combined | 16 | 2 | 14 | 6/8 | 3, 2, 2, 1, 4, 0, 1, 1 | 5 | 0 | gain |
| GPT-OSS · CKAN | unitVsDates | 10 | 3 | 7 | -1/8 | 2, 1, 1, -1, 2, 1, 1, 0 | -2 | 0 | inconclusive |
| GPT-OSS · CKAN | addUnit | 11 | 3 | 8 | 1/7 | 2, 1, 2, 0, 2, 1, 1, -1 | -1 | 0 | gain |
| GPT-OSS · CKAN | addDates | 2 | 1 | 1 | 0/1 | 0, 0, 1, 1, 0, 0, 0, -1 | 1 | 0 | inconclusive |

### Unchanged repeats · wins/losses per eight

| Group | Generic | Record type | Dates | Both |
| --- | ---: | ---: | ---: | ---: |
| Gemma · DKAN | 0/0 | 0/0 | 0/0 | 0/0 |
| Gemma · CKAN | 0/0 | 0/0 | 0/0 | 0/0 |
| GPT-OSS · DKAN | 1/0 | 0/0 | 2/0 | 0/0 |
| GPT-OSS · CKAN | 0/0 | 0/0 | 0/0 | 0/0 |

The question keys follow Ash then Alder. Within each office they cover six months of payments, six months of distinct contracts, twelve months of payments and twelve months of distinct contracts. Both periods end 30 June 2025. Each key has a direct and a paraphrased form.

The single-cue verdict is unresolved. Both details together cleared the rule against generic in all four groups.
Including controls, 3,420 model requests, 2,307,623 reported tokens, 0 missing usage records and 0 length stops.

## Interpretation

Name the unit of observation first. Both that edit and the combined
edit cleared the supported-answer rule against generic titles in
every group. Dates alone and the incremental effect of adding dates
after the unit were inconclusive everywhere. Both together had
the highest observed score in every group. Adding dates after the
unit gained 19 answers and lost nine. The net was ten per 256
and just one per 64 for GPT-OSS on each portal.

Record type had the largest average single-cue effect on selection,
correct counts and support. Head to head against dates it gained
46 and lost 13 supported answers. The four net gains were 7, 6,
13 and 7. Three missed the eight-answer minimum. The GPT-OSS DKAN
gain of 13 fell below the scaled repeat threshold of 16. With
only eight controls per arm these thresholds are coarse. Neither
cue won the predeclared head-to-head test.

- Gemma improved on late targets from 4/64 to 21/64 with both
  cues. Early targets still scored 48/64. Direct questions went
  from 19 to 50 supported answers, paraphrases from 20 to 19.
  Dates alone reduced support for paraphrases from 20 to 13.
- GPT-OSS confused record types 37 times under generic titles,
  once with unit alone and never with both. Its period errors
  fell from 17 to nine with dates alone but returned to 17 with
  both. Across all models dates alone reduced period mistakes
  from 76 to 47. Correct counts barely changed (141 to 142)
  while correct counts from a wrong table fell from 28 to nine.
- All 16 primary failures to request the catalogue came from
  GPT-OSS on DKAN, on the direct Ash six-month contracts question.
  All four conditions failed before exposure on the same four
  matched sets. They contribute zero paired difference. Two other
  access misses were repeats. The cause of the access failure is
  unknown. Raw responses were not retained.

Fable 5.2 independently recomputed the contrasts from synthetic
aggregates and agreed on the single-cue and combined verdicts.
The follow-up clarified the clustered access failures and the
registered incremental comparisons. The complete protocol above
controls where a reviewer excerpt was truncated. We agree to test
record type first, keep dates in descriptions, and compare duration
wording with ISO dates before making a stronger title recommendation.

This is a controlled test of eight synthetic views with repeated
question forms. Both portals supplied the same pinned rows.
Title lengths were matched in characters. Token counts may differ. The
results do not establish a platform difference or a general effect
on unrestricted browsing. No title was published or edited on either
site. No unused holdout was consumed.

## Verification

One attempt completed with status zero. The closing operator
preview matched the frozen plan byte for byte. Recomputed the
footer using the frozen code and checked it against stdout.
A separate calculation matched the assignment grid, order
balance, 128 repeat pairings, scores, interaction and contrast
rules. Checked that the deidentified CSV contains all 1,152
trials. Verified desktop, mobile and three printed pages in
Chrome. The isolated regression baseline passed (2,291 tests
discovered), as did all 50 affected reverse mutations. The full
mutation sweep remains a pre-merge check.

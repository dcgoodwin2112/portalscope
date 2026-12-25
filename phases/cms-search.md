# 0.11h · Short queries and subject-first discovery

21 December 2026 · Critical · base dfd435c. Codex owns local operation,
tools and tests. Fable 5.2 reviews design, safety, changes and results.
Checkout research only. Use the unchanged local CMS data and settings
from [0.11g](cms-baseline.md), never contact the publisher. No model
management, index changes, metadata edits or installed defaults.

## Frozen design

Hypothesis: asking for fewer terms improves retrieval. Separately,
asking for a broad dataset subject before applying row filters may
help more than brevity alone. Compare three fresh proposals per model,
question and pass. Plain uses the unchanged prompt. Short adds a
one-to-three-word request. Subject adds topic-first instructions
to short. No examples or vocabulary hints. The same validator applies
to all arms. Count longer accepted outputs in the primary analysis.
Report compliance and descriptive compliant-only outcomes separately.
One rewrite after rejection or no results. Never after unrelated hits.
Same prompt additions on rewrite, no repeat phrase. Pair each valid
query and eligible retry across platforms. No performance tuning.

Use all 12 prior questions, two resident models and two reversed passes.
These known questions provide a paired diagnostic, no held-out claims.
Rotate arm order, reverse the entire schedule and start every call
with fresh context. At most 144 initial calls, 144 repairs and 576
selection/answer calls. Keep the baseline prompts, 2048 tokens, seed
41, temperature 0, one request per stage. Do not infer independent
observations from repeats or shared queries. Use DKAN, CKAN, CKAN,
DKAN blocks. One active lab at a time. Verify all files, inventories,
datastore records and model pins. Use anonymous native search as
configured with no explicit operators. Do not infer parser settings
from outcomes. Check repeated native result order at fixed parameters
and report instability. No saved raw replies. Preserve partial attempts.
A provider or integrity failure invalidates the affected comparison.

Follow Fable's recommendation to distinguish truncation from generation.
On approved plain initial queries of at least three words, compare
the first one, two and three space-separated tokens with the full
query. Retain stopwords, original case and order. Same eligible set
for all lengths. This model-free native retrieval diagnostic uses top
eight exposure only. No dispatch of failed validation or hand-picked
keywords. Recheck exact query results within each site and pass.

Use the pinned CSV reader and answer rules. Count target visibility,
correct selection given visibility, wrong selections, factual numeric
matches and fully supported answers after recovery on 11 present
questions. Separate missing cell, missing file, and the constrained
absent-topic check. Record before and after search states. Primary
comparisons are short vs plain, subject vs plain and subject vs short.
Per model, site and outcome require gains on at least two identical
questions in both passes, no losses, and each pass's gains above the
larger within-arm flip count. Mirror for harm. Otherwise inconclusive.
No promotion with new wrong selections. Preserve per-question results
and record costs separately. Compare only completed matched blocks.

## Diagnostic addendum before viewing discovery/answer outcomes

In the 44 present-topic initial proposals per arm, 4 short and
9 subject outputs passed validation and were at most three words.
This is weak compliance. Keep the original prompts and analysis.
Additionally run the original selector, reader and grader on the
already planned plain prefix sweep. Compare first try only on 28
eligible validated starts of at least three tokens, each paired over
two sites. One, two, three and full give 224 paths. The full query
and three-word prefix coincide for four starts. Also show results on
the 24 longer starts. Report empty rates, exposure, choice, wrong
selections, value accuracy, support, gains and losses clustered by
matched proposal. This measures truncation of existing phrases only.

No new portal traffic. This separate offline diagnostic has a maximum
of 448 local model calls (28 × 2 × 4 × 2). Do not confuse this with
the separate native HTTP limit of 440 per capture block (72 initial +
72 potential rewrites + 24 × 3 prefix probes + one negative probe,
all repeated, at most 434). No model calls after an empty result in
the diagnostic. Such paths cannot support a correct answer. Share
identical nonempty selection inputs within model, pass and question
across diagnostic lengths and sites only. Never share with primary
trials. Blind the model and grader to strategy and length assignments.
No retries. Count invalid actions as failures. Preserve and exclude
incomplete diagnostic runs on transport, pin or integrity failure.

## Implementation and review

The original baseline code remains unchanged. The [operator guide](../docs/real-data-lab.md#phase-011h--search-strategy-comparison)
covers the checkout tools and exact commands. Runtime, source and
implementation pins are recorded privately. No production defaults,
database changes, external queries or publisher requests.

Fable 5.2 reviewed candidate methods, security and paired scoring
independently. Its planning feedback clarified advisory compliance,
counterbalancing, and the matched denominator. Native search uses
the configured defaults via DKAN fulltext and CKAN q. No parser
semantics were assumed or changed. Search results themselves were
repeated for each exact query at fixed parameters. Backend index
contents outside the pinned data were not inspected.

- Review identified the need to confirm each truncated term passes the
  shared validator. Added preflight, explicit same-pass site-pair
  checks, lab helper pins, a fresh client for reverse checks and a
  test that the initial wording is identical before the additions.
- The fresh audit questioned the HTTP budget and sharing of model
  costs. Only the 24 plain starts per block contribute prefixes.
  The other two strategies contribute no prefixes. The maximum is
  434, below 440. Usage sums each initial and repair once. The
  original evaluator tracks only selection and evidence answers.
  Ranks start at one, with zero for a target outside the list.
  Tests check sharing, arm isolation, missing evidence and outcome
  flips. No shared context spans a pass, model or question.
- Exclusive files prevent overwrites, with no automatic restart.
  A partial attempt cannot produce a complete report. The reviewer
  checked the checkout instructions independently from a scoped
  excerpt. Codex performed the actual runs. Keep the two studies
  separate and retain all individual path records, including failures.

## Local results

The comparison used 48 fresh question/model/pass combinations per strategy shared across sites. The counts below exclude eight paths per strategy for the absent topic. Right and wrong refer to selection. Numeric matches are out of 16 per row. Supported answers are out of 22 and include missing evidence tasks.

| Site | Model | Prompt | First visible | Final visible | Right | Wrong | Numeric | Supported | Pass 1 / 2 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| DKAN | Gemma 4 E2B | plain | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 |
| DKAN | Gemma 4 E2B | short | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 |
| DKAN | Gemma 4 E2B | subject | 2 | 2 | 2 | 0 | 2 | 2 | 1 / 1 |
| DKAN | GPT-OSS 20B | plain | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 |
| DKAN | GPT-OSS 20B | short | 0 | 1 | 1 | 0 | 1 | 1 | 1 / 0 |
| DKAN | GPT-OSS 20B | subject | 2 | 2 | 2 | 0 | 2 | 2 | 1 / 1 |
| CKAN | Gemma 4 E2B | plain | 4 | 4 | 4 | 2 | 2 | 2 | 1 / 1 |
| CKAN | Gemma 4 E2B | short | 3 | 3 | 3 | 2 | 2 | 2 | 1 / 1 |
| CKAN | Gemma 4 E2B | subject | 8 | 8 | 8 | 2 | 4 | 4 | 2 / 2 |
| CKAN | GPT-OSS 20B | plain | 2 | 4 | 4 | 2 | 4 | 4 | 2 / 2 |
| CKAN | GPT-OSS 20B | short | 6 | 6 | 6 | 1 | 4 | 6 | 3 / 3 |
| CKAN | GPT-OSS 20B | subject | 6 | 8 | 8 | 0 | 6 | 8 | 4 / 4 |

Each of the 415 distinct queries within blocks was checked a second time with stable order. DKAN blocks had 106 and 108 terms and CKAN had 100 and 101. The same phrase may occur in different blocks. All snapshot and runtime checks passed.

| Prompt | Rejected proposals / 44 | Accepted with 1–3 words / 44 | First visible / 88 | Final visible / 88 | Numeric match / 64 | Numeric support / 64 | Support / 88 |
|---|---:|---:|---:|---:|---:|---:|---:|
| plain | 16 | 4 | 6 | 8 | 6 | 6 | 6 |
| short | 6 | 4 | 9 | 10 | 7 | 7 | 9 |
| subject | 2 | 9 | 18 | 20 | 14 | 14 | 16 |

The counts of supported paths among valid 1–3 word starts, including any allowed repair, were plain 0/8, short 0/8, subject 8/18. These small, self-selected strata cannot isolate the effect of query length. On the absent question, constrained declines completed on plain 2/8, short 0/8, subject 4/8. No claim about unprompted abstention follows.

### Comparisons meeting the repeated-gain rule

| Model on CKAN | Comparison | Improved outcomes |
|---|---|---|
| Gemma | Subject vs plain and vs short | Initial and final discovery for state spending and survey |
| GPT-OSS | Short vs plain | Initial discovery for infections and state spending |
| GPT-OSS | Subject vs plain | Initial discovery for mortality and state spending. Final discovery and support for mortality and infections. |

All other comparisons, including every DKAN comparison, were
inconclusive under the rule above. No comparison met the harm rule.
Pooled counts are descriptive. Paired portal paths and repeats are
dependent.

### Actual prefix lengths

| Words | Empty | Visible | Wrong choice | Correct number | Supported / 56 | Gains / losses vs full | Support on longer starts / 48 |
|---|---:|---:|---:|---:|---:|---|---:|
| one | 24 | 23 | 0 | 11/36 | 15 | 11 / 0 | 15 |
| two | 38 | 16 | 0 | 12/36 | 12 | 8 / 0 | 12 |
| three | 35 | 17 | 4 | 15/36 | 15 | 11 / 0 | 15 |
| full | 49 | 6 | 1 | 4/36 | 4 | 0 / 0 | 4 |

The longer-start column omits the four three-word proposals. Prefix rows are on a different denominator from the prompt comparison. No recovery was offered here.

### Accounting

- selection · 146 local model calls, 81013 tokens.
- prefix · 123 local model calls, 99042 tokens.
- queries · 144 local model calls, 59281 tokens.
- repairs · 140 local model calls, 49612 tokens.

The isolated suite passed 2,393 tests. All 28 targeted reverse mutations were detected. The original 53-entry synthetic inventories and pinned records matched after shutdown. Full mutation and wheel checks remain before merge.

### Reading the prompt comparison

This is a fresh control. The earlier study had 5 supported paths
and the fresh control had 6, a reminder to compare within the same
run. The short instruction reduced rejected initial proposals from
16/44 to 6/44, but only 4/44 were valid and within the requested
length in either the plain or short group. The original tool still
allows eight words. The short prompt changed wording and compliance
with the tool even when the model exceeded the requested length.
Subject first reduced initial rejections to 2/44. Across its 88 paths
64 first searches were valid but empty. Finding the relevant record
remains difficult.

The subject instruction exposed 20 targets including two after repair.
The models selected all 20 correctly. The four unsupported selections
of correct sources were Gemma's two missing-file topics on CKAN,
each repeated twice. A correct source can coexist with an incorrect
or incomplete answer about an evidence gap. Wrong selections fell
from four to two across prompts. Both remaining errors were Gemma
choosing Unplanned Hospital Visits for heart failure mortality on CKAN.
Neither model made a new wrong choice under subject first.

GPT-OSS on CKAN gained the mortality question and the missing state
infections file on both passes. Its answer gains met the repeated rule
against plain but not against short. Gemma's extra CKAN discoveries
did not translate into enough additional supported answers to meet
the rule. On DKAN each model gained the national median twice, just
one question per model. This does not justify a general default change.
The next comparison should reserve unseen questions and isolate agent
guidance from changes to publisher metadata.

### Length diagnostic and next experiment

One word found 23 targets, 16 from the Medicare median or patient
survey. One and three words both yielded 15 supported paths. Compared
with the full phrase, one, two and three words gained support on 11,
8 and 11 site paths, spanning 8, 6 and 9 distinct proposals respectively,
with no lost support. Three words gave the most correct numbers, but
four wrong selections preclude adopting it by default. Terms and
length change together when truncating. The 28 eligible starts do
not represent all queries. Identical inputs produced 149 distinct
primary contexts (including invalid stops) and 67 nonempty prefix
contexts, with model usage counted once. Total local calls were 553.

Fable's independent reading also identified GPT-OSS on CKAN as the
clearest improvement. It proposed enforcing a two-word cap and a
one-word fallback. Test that policy on fresh questions alongside
subject-first guidance, with a separate field for the later filters.
Do not enforce it globally from this cohort. Rejection alone could
hide much of the data. Keep a wrong-source safety check, especially
on unavailable answers, and test any publisher edit separately.

# Payment discovery · empty searches and short result lists

21 December 2026 · Critical · base 18ceb8b. Codex owns the checkout
code, isolated operations, verification and reports. Claude Fable 5.2
reviews methods and threats, implementation, fixes and interpretation.
Local Gemma 4 E2B and GPT-OSS 20B. No original writes or external sites.

## Freeze before inference

All eight pinned synthetic payment ledgers per portal. Two wordings
per office, the first retained for comparison, the second held out.

1. How many individual payment transactions did {office} make across all currencies?
2. Counting every disbursement separately, how many payments did {office} issue in total across currencies?

Each model writes one plain query per question from the question
and URL, using the previous bounded search tool. Reuse the same
blind start across conditions. Repeats reverse order. One read,
then JSON count. Only right source, verified count and JSON earn
support. Also measure first place, target visibility, source, number,
format, empty searches, unsupported correct numbers, wrong reads,
extra searches, model calls and reported tokens. Never supply the
target, rank or answer. Count invalid or truncated model actions as
misses. Missing starts, runtime drift, provider errors, snapshot
mismatch or incomplete blocks invalidate the affected comparison.
No substituting or retrying errors. Reuse the previous installation,
seed, limits and guards. Retain only checked plain queries and
sanitized captures in private files. No raw model replies.

## DKAN

On a fresh memory-limited isolated copy test A1 T1 T2 A2.
A is original, T appends the prior topical sentence to Ash, Elm,
Spruce and Willow. The other four offices are controls. Restore
and verify the original before A2. Validate index, rows, timestamps,
inventory and runtime before and after blocks. Repeat native
requests. Compare first search with and without the edit. On A only,
if zero hits and the query has a standalone plural transactions,
automatically repeat it once changing that word to transaction.
A deterministic client policy, no model-suggested fallback. No
retry on a wrong or missing target in nonempty results. Carry all
other outcomes unchanged. Show the actual second query and results
to the model before its fresh choice. Compare edited and untouched
offices separately. Compare restored A2 with A1. No claim about
the effect of an ordinary save alone.

## CKAN

Use the unchanged local portal. Compare the first five vs first
eight of identical native results. Keep the full question and
identity check, never insert a missing target. In a separate stress
test simulate broad searches by using payments and payment transactions
for every office, paired to questions 2 and 1. No model wrote these
two fixed queries. Score every office including those beyond eighth,
and log actual rank by paging separately where possible. Compare
independent vs forced broad searches separately. Recheck the source
and each ordered result. No reindex or mutation of CKAN.

## Decision

For each site, model, cohort and contrast show paired gains and
losses in each pass. A consistent gain needs the same questions at
two or more offices improving twice, zero losses, and more gains than
the maximum number of support flips across repeats in either arm.
Apply the mirror rule for harm. Require stable first-attempt DKAN
controls for a metadata gain. Otherwise inconclusive. Report ties,
headroom and individual regressions. No equivalence from a tie.
Do not count repeated starts as independent. No publisher policy
claims from synthetic examples.
### Decisions after Fable review

Freeze DKAN first-search T vs A and recovery vs A separately.
Then compare recovery vs T directly. Distinguish a no-op from
recovery. Only exact whitespace-delimited tokens, ignoring case,
are changed to lower-case singular, all occurrences in one request.
Revalidate the resulting query. Return the automatic second search
as part of the first tool response with the retry query and zero
initial hits disclosed. No extra model call for rewriting. Capture
with the same original and edited descriptions as the prior run,
directly checking restoration. Require identical ordered results
between A passes and between T passes, including retries for A.
The repeated T block does not save again. Reject drift on CKAN
between reads. Check normalized public inventory, descriptions,
rows and ranks, using the existing GET-only client. Disk hashes of
running original databases would include unrelated writes and require
privileged access. Do not read those volumes.

Reverse the native query order on each successive block. Run the
second pass of model continuations in reverse order of the first,
interleaving conditions within each start and alternating which
condition is first. A visible target lost to distractors at eight
is a possible harm. Record two-way changes on common visible targets.
Disclose headroom if fewer than two offices can improve. Ties
between recovery and T describe these cases only. All query terms
must pass the previous plain-word and redaction filters. No retained
free responses. The model may see the office supplied in the question.

At most 64 first calls, 192 DKAN and 256 CKAN scored slots including
unchanged outcomes. At most two continuation calls per slot.
Separate CKAN broad fixed-query replay from independent searches.
No automatic re-entry after failed inference. Keep incomplete
attempts and log any separate follow-up explicitly.

## Separate exploratory test · model-written recovery

After reviewing the initial counts with Fable 5.2, freeze this
follow-up before any new requests. It addresses one question.
Can a model simplify its own unsuccessful query? Use only the 27
DKAN and seven CKAN independent empty searches already observed.
No metadata changes. Use the unchanged local portals via the same
read-only bounded GET client. Confirm all 34 searches are still
empty on both passes. Verify inventory, public text, pinned rows,
runtime and ordered results including exact matches to each first
pass for repeated queries. No ranking claims about new questions.

On each of two passes, ask the same model to write one simpler
query from the original question, portal and unsuccessful search.
No example, replacement term, office hint, target or result count
other than zero. No recursive rewrites. Reissue even an unchanged
valid query, flag unchanged, and reject invalid syntax as a miss.
Use the same staged reader with the new query as a fresh search
history. It sees the question, replacement query and returned
results. This is a separate rewrite call, not a continuous chat.
No model-controlled URL. Retain only validated words in private
inputs. Report dropped offices, empty results, wrong reads,
format, support, extra calls and tokens. DKAN shows eight results.
CKAN shows both five and eight with opposite order across passes.
Reverse task order on pass two. Count nonempty original outcomes
unchanged from their original pass. No invented extra attempts.

Show the model policy against first search and against deterministic
DKAN recovery. Also report a policy using the deterministic retry
where it triggers, otherwise the model rewrite on empty responses.
This uses observed choices and still permits only one retry.
Report amended-office and untouched outcomes separately. Apply the
same paired decision rule, treating new wrong reads as a reason
to withhold operational guidance. Handle failures as above.
No more than 68 rewrite calls and 164 selection or answer calls.
A third wording and broader confirmation are separate future work.

## Results · 21 December 2026

The primary run used 64 valid fresh query calls, 136 DKAN and
454 CKAN continuation calls. Usage was 51,039 and 235,745 tokens
respectively including the initial calls. There were 448 scored
slots across two passes, including 32 reused DKAN outcomes.
The follow-up added 68 rewrite and 42 reader calls, 31,663 tokens.
Repeated states, reused outcomes, fixed queries and derived policies
are not independent samples. All results are from local synthetic
ledgers with one seed and a bounded search and read interface.
[Offline replay](../docs/catalogue-eight.md#replay-recovery-and-result-windows)
uses the [paired flags](recovery-support.csv).

### DKAN · four edited offices

Supported counts per eight questions. Both passes agreed.

| Model | Original | Singular retry | Topical edit | Model rewrite | Combined |
|---|---:|---:|---:|---:|---:|
| Gemma 4 E2B | 3 | 7 | 7 | 6 | 8 |
| GPT-OSS 20B | 0 | 4 | 4 | 0 | 4 |

The first three columns are the primary comparison. The last two
are exploratory. Each intervention in the primary comparison
recovered the same four retained questions per model with zero
losses on each pass. Both cleared the threshold against the
original. Neither beat the other. The retry used 12 searches,
the edit eight. Each successful retry includes a disclosure of
the initial empty result and new query, so this compares whole
policies. The model did not choose the singular form.

At the four untouched offices the original and edit both scored
2/8 for Gemma and 0/8 for GPT-OSS. The rule reached 6/8 and 4/8.
The edit could not cover these offices. The rule can act on
any eligible query. Replacing that rule with a partial edit would
lose coverage without any evidence the edit hurt these controls.
The new disbursement wording gave three empty Gemma searches
and eight empty GPT-OSS searches across both sets. All included
“disbursement”. Neither primary intervention fixed them. The
prior 4/8 to 8/8 finding used a different second question.

### CKAN · all eight offices

Supported counts per 16 questions. Both passes agreed.

| Model | Independent 5 | Independent 8 | Broad 5 | Broad 8 |
|---|---:|---:|---:|---:|
| Gemma 4 E2B | 14 | 15 | 10 | 16 |
| GPT-OSS 20B | 10 | 10 | 10 | 16 |

Gemma chose the wrong table for one sixth-ranked target at five,
and found it at eight. One office falls short of the threshold.
It also had one empty search. GPT-OSS had six empty searches,
all on the new wording. More results could not help those.
No visible target was lost to distractors when widening the list.
The independent contrasts are inconclusive.

For the fixed broad queries three offices ranked sixth through
eighth twice each. Both models gained six answers, meeting the
threshold in that stress test. At five, Gemma made six wrong
reads in each pass. GPT-OSS made six then four, plus two invalid
read actions in the second pass. No wrong reads occurred at eight.
No target fell below eighth in a nonempty result. Do not attribute
the broad query choices to either model.

### Exploratory · one model-written query after zero hits

The same empty cases were eligible on both passes. The rewriter
could only add support when compared with these misses. Check
wrong reads and costs separately. The model received no suggested
replacement terms. Nonempty baseline choices carried forward.

- DKAN Gemma recovered 7/11 and 6/11. Wrong reads increased from
  zero to one and three respectively. All were retained-wording
  searches for untouched offices. Birch was wrong twice, Alder
  and Linden once each. These queries kept the office name.
  This rules out simply checking the office in the query as a
  sufficient guard. The intended table was absent.
- DKAN GPT-OSS recovered 0/16 in each pass. Ten rewrites repeated
  the query and six did not yield an admissible search. None of
  the six stopped on length. No finer reason was saved.
- CKAN Gemma recovered the single empty search in both windows.
  With eight results it reached 16/16. The wrong read with five
  remained. GPT-OSS repeated its six misses, staying at 10/16.
- Combining the observed DKAN choices brought Gemma from 13/16
  under the singular rule to 16/16 twice, with zero wrong reads.
  It used 27 searches and 51 model calls versus 24 and 42 for
  the rule. The additional gains were one office in the edited
  group (inconclusive) and two in the untouched group (gain).
  GPT-OSS stayed at 8/16 and spent eight additional model calls.
  These are derived outcomes from the same data. Withhold default
  changes until new wording tests the extra gains and wrong reads.

### Review and checks

Fable 5.2 reviewed design, adversarial cases, integration, reuse
and input checks and independently interpreted both comparisons.
We separated first attempts from assisted scores, required identical
ordered repeats, resolved reused scores within the same pass after
all calls and checked the full capture against the frozen schedule.
The fresh reviewer found no blocker. The private driver validates
the keys, card fields and counts before evaluation. The study
module expects that trusted input. The staged parser rejects
length stops, multiple calls and prose. Tests reproduced those
length limits. All office labels here are single words.

Fable flagged six improvements against three offices of headroom.
These are six questions on three offices, counted separately in
the report. Both analyses agree on the limited independent CKAN
effect and the risks of model-only DKAN retries. We used the two
observed wordings for the exploratory test to isolate recovery of
current misses. Keep a third independent wording for confirmation.

The DKAN copy passed preflight, index and timestamp checks,
both repetitions and restoration. The closed capture labels
the restored block S2, corresponding to A2 above. The isolated
containers, volumes and network were removed. Both original
inventories and pinned snapshots matched, as did all 48 original
fixed target ranks and totals per portal. The subsequent read-only
follow-up rechecked the inventories, metadata and all 28 pinned
table counts and row digests on each portal.

The full suite passed 2,338 tests on the primary change. After
adding the separate rewriter, 75 catalogue and 13 focused tests
passed, including staging, exposure, count collisions and reuse.
All 44 relevant mutations were killed. Independent recounts
verified support, costs and pairing. The two-page local report
passed desktop, narrow and print checks. Installed wheel and
repository-wide mutation checks remain pre-merge work.

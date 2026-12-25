# Native search controls and independent payment discovery

21 December 2026 · Critical, based on 75805a9. Codex owns the lab
module, tests, isolated operations, scoring and report. Fable 5.2
reviews design and threats, integration, fixes and aggregate results.
Owner approved the two follow-ups on local copies with Gemma 4 E2B
and GPT-OSS 20B. No new target, production change, public write or release.

## Separate spelling from being saved

Repeat the [local clone comparison](description-clones.md) with the
same eight physical targets on each site. Keep the same four edited
offices and four untouched controls. Measure the same 48 fixed searches
per block, including office plus “transactions” as the primary native
comparison. Each treatment appends a space and 44 ASCII characters.

- A1 original before saving.
- S1 save the original text unchanged using the same editor. Verify
  timestamps and index, label no-op saves separately.
- N neutral “These records describe illustrative entries.”
- T topical “These records describe payment transactions.”
- S2 restore the exact original from the last treatment.
- A2 repeat the restored state without touching it.

Run A1 S1 N1 T1 T2 N2 S2 A2 on CKAN. On DKAN reverse N and T.
The repeated middle state has no write. This reverses pair order
within each site. Check all snapshots before and after each block,
timestamp window exceptions only for the four saved records. Verify
native indexing directly. Keep the prior inventory, source checks,
control IDs and query order, reversing queries on alternating blocks.
No rank-based waits. Isolate one site at a time and bound Docker
memory. Restore even on failure. Record every attempted block.
Do not substitute missing starts. Endpoint or metadata drift, partial
blocks or failures invalidate the affected comparison. Rehearse only
with unscored reads. Compare native ranks separately from model scores.

## Agent test

Can agents find the right table and give its correct row count?
Two fixed business questions per office (32 starts per site over two
models). No example, table names, target ID, prescribed query,
expected count, rank or grading key is given. Each model formulates
one free plain-word query from the portal URL and question via a
structured search function. Replay this choice across all states,
since the description is unseen when the first query is made. Send
the query unchanged through the clone's anonymous native API. Return
the first eight matching titles and descriptions in wire order. The
agent chooses one numbered dataset via a read function and answers
in JSON. Deliver only the verified number of records for its choice
or an unavailable notice. No hidden forced inclusion, repair, retries
or follow-up search. Count unsupported answers separately even if the
number matches. This is independent choice within a bounded search
and read interface. It does not test finding an API unaided.

Freeze and validate native results while each copy is live. Score
fresh model continuations on those captured results with counterbalanced
state order. No model can issue commands, arbitrary HTTP or SQL.
Use existing loopback Fetcher, frozen runtime, 32K context, seed 41,
temperature 0, 2048 reply tokens, one minute per call. Missing provider
usage, transport error or model drift excludes affected evidence.
Invalid agent actions and length stops are misses. No raw replies
in logs. At most 64 query calls, 512 continuation trials of up to
two calls each and 1,280 native searches across sites, plus checks.

## Decision and controls

Report paired gains and losses in first place and first-eight visibility,
source, number, JSON and supported answer by site and model, separating
the edited and untouched offices. Support requires receipt from the
right table, correct number and format. Compare T1 vs N1, T2 vs N2,
then T vs A and S vs A. Show order, repeats, query terms and ceiling.
Require the same two or more edited offices improving in both comparisons,
no losses on edited or controls, stable control outcomes and net gain
above same-state variation for a consistent gain. Symmetric for harm.
Otherwise inconclusive. No pooling away a regression or treating repeated
wordings as independent samples. No population or publisher policy claims.

### Preflight with Fable 5.2

Only A1 is unsaved. Compare S1 against A1 for recency, recording
if the save was a no-op. S2 and A2 test restoration and repeat
stability. Compare T with N and S separately in each half. Fix
the save order to Ash, Elm, Spruce, Willow. Check the clone index
and restart counts at each block. Keep read-only source databases
as the recovery point and do not share their volumes. Use fresh
isolated volumes and new baseline fingerprints for each site.

Two questions for each office are frozen before inference.

1. How many individual payment transactions did {office} make across all currencies?
2. Across all currencies, how many separate payments did {office} make?

Each refers to the full ledger, once per payment. Check for query
overlap with each new sentence. One to eight ASCII words (letters
only, 24 per word, maximum 96 characters), no Boolean operators or
search syntax, no edits to the query. Only sanitized plain terms may
be retained in private working inputs. Store only flags in results.
The read action returns row counts for pinned procurement tables,
verified from portal records, and no count for unsupported sources.
Log an equality flag for count collisions. A missing/wrong table
cannot earn support. Empty search or invalid action is a miss, with
no fabricated answer. Track top-eight exposure, exact source and
factual correctness separately. Primary agent outcome is support.

Run all matched slots even with identical inputs to measure repeat
variation. Group identical visible results by digest per start, check
their disagreements and give no extra independent weight to duplicates.
Count each wording once per contrast. Within each site/model, require
the same two improved offices across both T vs N contrasts, no losses
within any office or controls, no control changes, and more net gains
than the maximum number of flips between the repeated middle state
or S2 and A2. Apply the mirror test for harm. State headroom limits
explicitly, including fewer than two possible office gains. T vs S
is secondary. Provider or integrity failures are exclusions, never
substituted by model misses. The primary native contrast uses the same
rule with one query per office. Keep native and model outcomes separate.

### CKAN exclusion and controlled-index follow-up

The original CKAN copy completed just its A1 block. The S1 save
changed the detailed modification times of exactly four records.
Their indexed listing times stayed old. All original descriptions,
pinned data and the normalized baseline fingerprint matched. No
post-save searches or CKAN answer continuations ran. The A1 capture
is excluded. No CKAN edited rankings were available to guide changes.

For a separate, exploratory controlled-index comparison on a fresh
isolated CKAN copy, repeat the full eight blocks and original 32
frozen query choices. Do not reuse any previous ranks. Keep every
question, grade, limit, assignment, choice order and comparison
unchanged. After **each** save block explicitly rebuild the private
Solr index via CKAN's native CLI without ignoring errors. This is
the same full index step used at initialization. No additional
rebuild on unchanged repeats. Continue to demand exact listing,
index and metadata agreement before and after measurement. Exclude
on incomplete synchronization, count changes, timestamp mismatch,
restarts or failure to restore. Use one scored run. Record its
baseline agreement with the excluded pre-edit block. The controlled
results describe synchronized indexes and cannot represent CKAN's
default response to a save. Do not pool with DKAN.

## Results · 21 December 2026

The DKAN description helped both models retrieve the ledger. CKAN
had no missed answers available to fix. These are local, single-seed
results on synthetic payment data. [Replay the paired support
decisions](../docs/catalogue-eight.md#replay-independent-payment-discovery)
from the [64 saved rows](description-support.csv).

### Independent queries

Each row covers four edited offices times two questions. Entries give
the number of supported answers out of eight. The two N and two T
blocks had identical outcomes per question. S2 and A2 also agreed.

| Portal | Model | Original | Save only | Neutral | Topical | Restored | Gains / losses in each T vs N pass |
|---|---|---:|---:|---:|---:|---:|---:|
| DKAN | Gemma 4 E2B | 4 | 4 | 4 | 8 | 4 | 4 / 0 |
| DKAN | GPT-OSS 20B | 4 | 4 | 4 | 8 | 4 | 4 / 0 |
| CKAN synchronized | Gemma 4 E2B | 8 | 8 | 8 | 8 | 8 | 0 / 0 |
| CKAN synchronized | GPT-OSS 20B | 8 | 8 | 8 | 8 | 8 | 0 / 0 |

All 64 initial searches passed the input rules. For each site and
model, eight queries contained “payment transactions” and eight used
“payments”, following the wording of the business question. None
used the neutral or shared words. GPT-OSS included the office in
16/16 queries per site. Gemma included it in 14/16 on DKAN and 13/16
on CKAN. This tests formulation without a suggested query. It does
not demonstrate that agents spontaneously invent missing synonyms.

For each DKAN model the first wording went from four empty searches
to four supported answers. The second stayed at 4/4. Gemma's first
places went from 3/8 to 7/8, GPT-OSS from 4/8 to 8/8. All four offices
improved on the same question in both passes. Both models met the
gain rule. Untouched offices remained at 4/8 each.

On synchronized CKAN, Gemma had 6/8 firsts, GPT-OSS 8/8 in each
state. Two Gemma searches omitted Ash. Its rank for both was 6
originally, 5 after saving unchanged, 8 for neutral, 5 for topical
and 5 after restoring. Gemma still selected it every time. Other
agent target ranks stayed fixed. Controls remained at 8/8 per model.
Support was at ceiling throughout, so the change is inconclusive
for each model. We did not test reducing the result window.

The 512 matched slots came from 64 initial choices. Across the
repeated states every nonempty list led to the correct source,
verified count and JSON (144 DKAN, 256 CKAN). The other 112 DKAN
slots had no results. There was no improvement in correctness
conditional on answering. Eight DKAN and 60 CKAN displays included
another table with the same count. None earned support through a
wrong source. Repeated identical displays for the same start never
disagreed on support. All support repeat differences were zero.
The comparison used 320 model requests on DKAN and 544 on CKAN,
with 104,636 and 248,998 reported tokens respectively.

### Fixed searches and operations

Each scored site completed eight blocks of 48 fixed and 32 agent
searches. In both halves the fixed office plus “transactions”
first-place measure met the gain criterion. For both S1 and N, DKAN
had 0/4 visible and synchronized CKAN had 1/4 first, 4/4 visible.
T put all four first on each site. DKAN “payment transactions”
also went from empty to four firsts. CKAN already ranked all four
first for that phrase. Both sites' unedited “payment transaction”
and “payments” put all four first.

All five save blocks on each copy advanced four modification times.
S1 and N left fixed target positions and totals unchanged relative to
A1. DKAN changed eight ordered lists and eight target positions per
T vs N pass. A2 reproduced all 48 original lists. CKAN changed 22
lists per T vs N pass, including eight control lists, with six target
rank improvements and unchanged totals. S1 and A2 each differed from
A1 on 14 lists but no fixed target rank or total. No fixed target lost
first place or visibility in either T vs N contrast. Lists can change
even if the score does not. The observed effects do not uniquely
identify a search engine mechanism.

The synchronized CKAN baseline reproduced all 48 fixed observations
and 32 agent results from the excluded attempt. Only the fresh
comparison was scored. No ordinary-save CKAN conclusion follows.
Local copies used separate volumes, bounded memory and one running
site at a time. Checks covered the 53-item inventory, 28 verified
table counts, index state, timestamps, restart checks and reversal.
Temporary containers and networks were retired. Both original sites
matched their initial inventories and eight pinned metadata and row
fingerprints. All 48 original target positions and totals per site
matched prior checks. No original site was edited.

### Review and validation

The frozen method is in 8784fb7, study code in da97e24 and CKAN
amendment in ac6927b. Fable 5.2 reviewed the controls, order, query
bounds, evidence rules and failure handling. We kept the primary
T vs N rule and also compared against unchanged saves and originals
to check for a neutral penalty. Separate checks for outer repeats
and the same wording within an office did not change the result.

The integrated review through 731307e identified two reproducible
input risks. A synthetic “basic payments” query triggered the
redactor and raised an exception. A fabricated replay with boolean
true could pass as a count of one in a direct call. Reject the first
as an invalid search and the second before inference. The capture
reader already checked types and keys. Revalidation of all 64 queries
and 512 candidate sets plus identical recounts confirmed no effect
on the experiment. A fresh Fable review accepted these changes.
The saved initial record distinguishes a truncated query from other
invalid searches. Continuations use scheduled tasks and exclude
both kinds of query from support. A stop at the reply limit in
any of the three calls is covered by tests.

The full baseline suite and 18 affected mutations passed at the
test refinement. The initial boolean-selection mutation survived
until the test used the study's parser. After input hardening, 19
focused tests passed and all 20 study mutations were killed. The
offline replay reproduced four decisions. The local report passed
desktop, 390 px and two-page print checks. Full repository mutation
and installed wheel checks remain pre-merge work.

Fable independently agreed on DKAN retrieval gains and the CKAN
ceiling. Exact matching is plausible, but the test varied a phrase
and does not isolate stemming or a single token. Try held-out wording,
a singular retry without edits, and CKAN examples near the display
limit before considering a general intervention.

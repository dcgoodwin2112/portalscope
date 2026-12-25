# Verify the source before reading · paired recovery and result limits

21 December 2026 · Critical · base 8eac767. Codex owns local checkout
code, driver, evidence and reporting. Claude Fable 5.2 reviews design,
threats, integration, fixes and interpretation. Existing synthetic
payments, unchanged local DKAN and CKAN, GET only. Same pinned Gemma
4 E2B and GPT-OSS 20B through LM Studio. No writes or external sites.

## Questions and cohorts

All eight study offices, both models and portals. Repeat the two prior
questions from recovery_window. Primary confirmation is a third wording
frozen before viewing results.

“Across all currencies, how many outgoing transfers did {} make,
counting each payment once?”

Study combined recovery against singular-only on independent searches.
First query from the URL and question alone. If empty, singularize
standalone transactions once when possible, otherwise ask the same
model for one simpler search. Never retry a nonempty or invalid query.
No further recovery. Compare native first attempts, rule and combined
with the first eight results before filtering. Also evaluate checked
recovery. Keep old wordings separate from the new one. Retain only
validated plain query terms privately and log sanitized reasons for
invalid rewrites. Original model-written query reused across two passes.
Fresh rewrites for each pass, including unchanged valid terms.

Separate fixed stress tests use “payments” (broad) and “procurement”
(competing subjects) with the third question for every office, no
rewrite. Measure actual target ranks including below eight via paging.
No inserted targets. These are separate supplied searches.

## Windows and verification

For each final search and each nonempty independent first search
compare unfiltered five and eight, checked five and eight, and
progressive. Start progressive with five and request eight only if
no eligible source and more results. Use real five and eight native
responses and verify prefixes. Simulate policy costs from captured
responses. Measure searches and result counts, not network latency.
Filter before presenting choices. Use only the requested office and
public title/description evidence of an individual payment ledger
covering all currencies. Never consult target ID, expected answer,
position, count or model confidence to decide eligibility. Abstain
when absent or ambiguous. Recheck eligibility before delivering any
count. Apparent matches are claims, not authenticated provenance.
Record false blocks, wrong selections, avoided errors, support,
invalid actions, no-match abstentions, expansion and model costs.

Counterbalance presentation order and reverse native and model order
on the second pass. Share identical continuations only within a
single start/pass, including progressive when it uses a captured
window. Fresh calls across passes. Separate unavailable data from
verified counts. Require correct pinned source, receipt, count and
strict JSON for support. No repair, no raw replies. Prior model
configuration, timeout, query, redaction and receipt guards apply.
Validate inventory, metadata, 28 pinned counts and row digests,
runtime and ordered results. Exclude incomplete attempts, drift,
model or transport errors. No substitution after failed launches.

## Decision rule

Use each model, portal and wording separately. Count the same two
or more offices gaining on both passes with no losses and more gains
than the larger within-policy repeat variation in each pass. Reverse
for harm. Otherwise inconclusive. Apply separately to supported answers
and avoiding wrong reads. Reject adoption on any new wrong reads or
blocked correct sources. Always report attempted reads and abstentions.
No claim of equivalence on ties or independent observations on repeats.
Compare progressive with checked eight on support, wrong reads,
searches and result volume. Hold off changing installed defaults.

### Controls after methods review

A derived snapshot qualifies. The raw ledger does not demonstrate
one row per payment. Require one office token in a payment title,
including the requested office as a whole word. Accept only a
limited vocabulary for titles, plus affirmative sentences stating
one payment per transaction and all currencies. A description-only
office reference never qualifies. Put the card check in a separate
module without scoring or ID imports. Exactly one eligible result
per visible list, otherwise abstain. Flag a unique match at five
which becomes ambiguous at eight even if a read succeeds.
Check new wrong reads against same-pass unfiltered independent first
attempts and the corresponding unfiltered window. Keep the number
of offices distinct from the number of questions.

At most 96 new first calls, 192 rewrite opportunities, 320 final
search tasks across both passes, at most four distinct reader
continuations per task with up to two calls each. Use the prior
2048 reply token cap and temperature zero. Repeated searches may
share the same ordered capture within a pass. Fetch a fresh capture
on the other pass and require agreement for common terms. A failed
model request invalidates the attempt, a valid response that fails
the action schema is a miss. No replacement after failures.

### Window mismatch

First-pass DKAN “procurement” failed the strict five/eight identity
prefix check before any reader calls. Exclude this fixed comparison.
Keep the original incomplete log. Preserve all 96 independent starts
and first-pass decisions and the completed DKAN “payments” capture
unchanged. Validate the same model fingerprint, site baselines,
metadata and counts when resuming still-unattempted slots. Check
all shared queries across passes. Exclude any other mismatched fixed
pair separately. Never substitute a sliced eight-result list. An
additional unscored 5/8/8/5 check will describe ordering only.

Before any source choices, restrict supplementary claims to the
known harmless fixture statements (derivation from the same office,
deduplication of source copies and whole currency units). Reject
unknown extras, including contradictory scope statements. Flag
five-only uniqueness for analysis only. The pre-delivery recheck
enforces an invariant on a validated snapshot, not live drift detection.

## Findings · 21 December 2026

All 96 first calls produced valid queries. The two passes agreed
on the reported support counts. Each reused the same initial queries.
A matched start shared identical continuations within a pass. With
96 initial calls, 100 rewrites and 444 distinct reader starts, the
run used 1,072 model calls and 435,726 reported tokens. All inference
used local Gemma 4 E2B and GPT-OSS 20B. See the [paired flags](verified-recovery.csv)
and [offline replay](../docs/catalogue-eight.md#replay-verified-recovery).
The two original portals were read only. Inventory and pinned metadata,
counts and row checks passed on both.

### Independent discovery

Counts per pass. Initial, singular and combined each have 24
opportunities per model/site. Transfers are the eight new cases
within the combined result. Combined uses the singular rule when
eligible, otherwise one model rewrite on empty results. At eight
results, checking sources preserved every supported answer.

| Portal | Model | Initial | Singular | Combined | Transfers |
|---|---|---:|---:|---:|---:|
| DKAN | Gemma | 5 | 13 | 19 | 3 |
| DKAN | GPT-OSS | 0 | 8 | 8 | 0 |
| CKAN | Gemma | 15 | 15 | 20 | 4 |
| CKAN | GPT-OSS | 10 | 10 | 10 | 0 |

All 32 transfer starts returned zero hits. On each pass the same
three DKAN and four CKAN offices improved for Gemma, passing the
paired rule with no losses. No GPT-OSS transfer improved. It repeated
14 of its 16 queries and two DKAN replacements failed query validation
per pass. Across all wordings and passes, GPT-OSS rewrites included
44 unchanged and 16 invalid queries. Gemma changed 38 and repeated
two. We retained rejection categories without raw model replies.

The singular rule alone recovered all eight DKAN transaction
questions per model. The combined policy recovered three more Gemma
disbursement answers on DKAN and one on CKAN. The latter is below
the threshold. The earlier Gemma 16/16 on the two familiar DKAN
wordings repeated. The transfer result limits any broader claim.

### Preventing wrong reads

Each fixed group has eight questions per model per pass. The
following compares presenting eight unfiltered results against
checking for exactly one matching table before selection.

| Fixed search | Model | Supported both ways | Wrong before | Wrong after | Withheld |
|---|---|---:|---:|---:|---:|
| DKAN payments | Gemma | 6 | 2 | 0 | 2 |
| DKAN payments | GPT-OSS | 6 | 1 | 0 | 2 |
| CKAN payments | Gemma | 8 | 0 | 0 | 0 |
| CKAN payments | GPT-OSS | 8 | 0 | 0 | 0 |
| CKAN procurement | Gemma | 0 | 8 | 0 | 8 |
| CKAN procurement | GPT-OSS | 0 | 7 | 0 | 8 |

On fixed searches two DKAN payments targets and all eight CKAN
procurement targets ranked below eighth. Of 48 cases per pass,
verification preserved 28 supported answers and withheld the other
20. The unfiltered condition had 18 wrong selections and two invalid
read attempts. A withheld read is still a miss. The decline in
wrong reads on DKAN payments for GPT-OSS is a single office and
inconclusive. These are deliberately broad supplied queries.
They do not estimate how often either model chooses such queries.

No independent eight-result search led to a wrong read with or
without verification. The five-result control produced one wrong
read from Gemma on CKAN, repeated twice on the same office.
Verification alone withheld that read. Expanding recovered the
sixth-ranked target. No correct visible source was blocked, and
no five-only match became ambiguous at eight. The helper checks
a deliberately narrow set of synthetic English claims. It does
not protect against a publisher falsely describing the data.

### Expanding only when needed

Per pass after combined recovery, with verification in every row.
Searches are logical requests. Items include repeats when requesting
eight after five. These are replay costs, not observed latency.

| Cohort | Policy | Supported | Withheld | Searches | Items |
|---|---|---:|---:|---:|---:|
| Independent | Five | 56/96 | 1 | 154 | 137 |
| Independent | Eight | 57/96 | 0 | 154 | 185 |
| Independent | Progressive | 57/96 | 0 | 155 | 145 |
| Fixed | Five | 18/48 | 30 | 48 | 240 |
| Fixed | Eight | 28/48 | 20 | 48 | 384 |
| Fixed | Progressive | 28/48 | 20 | 78 | 480 |

The 39 independent misses at eight were 31 empty and eight invalid
replacement queries. No larger window could help them. Starting at
five reduced items on independent CKAN searches only. It increased
requests on every fixed group. Tied results are descriptive.

The unscored 5/8/8/5 diagnostic reproduced the DKAN procurement
ordering within each size. The five entries appeared at positions
5, 2, absent, 4 and 7 in the longer response. All other fixed
comparisons had exact prefixes. Investigate ranking stability
before treating a second response as a strict extension.

### Review, tests and disposition

Fable 5.2 reviewed the study, design threats, integrated code and
fixes. We reproduced contradictory descriptions matching the original
positive-phrase check. We now restrict extra statements and test
conflicts, deliberately colliding counts, duplicate matches,
missing claims, invalid queries and denial before count delivery.
An earlier concern about counting every paged result in progressive
costs did not reproduce. Only eight candidates are admitted and the
full rank list is reserved for analysis. The staged parser requires
a valid tool stop. Truncation tests confirmed the query is discarded.
The extra ambiguity flag is diagnostic only. The final check is an
invariant on a validated snapshot, not a separate live fetch.

Fable independently agreed on the Gemma transfer gain, absence of
GPT-OSS gains over the singular rule and the narrow scope of the
wrong-read evidence. Keep installed defaults unchanged. The full
suite passed 2,345 tests during development. After hardening, 75
catalogue tests and 21 focused tests passed, plus 76 relevant
reverse mutations. One redundant office mutation was replaced with
a prefix substitution. One invalid-query mutation exposed a test
that did not check whether fetch was called before rejection.
The new assertion kills it. Replaying 192 recovery decisions and
272 valid on-demand windows reproduced the study, including 62
expansions. The 2,016 policy rows were checked against per-office
records. The report passed narrow, desktop and two-page print checks.
Full mutation and installed wheel checks remain before merge.

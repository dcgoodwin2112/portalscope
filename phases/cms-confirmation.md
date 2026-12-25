# 0.11h · Confirmation of source checks and indexed measure names

21 December 2026 · Critical · base eeae1e7. Codex implements and runs
the local research checkout. Fable 5.2 reviews design, safety, code
and grouped outcomes. Do not change defaults, use public sites, or
modify an original lab. This extends the [source study](cms-relevance.md).

## Frozen design before proposals

Fresh questions, familiar collection. Use the same 21 local CMS
hospital entries and six pinned tables. Cover 22 numeric questions
across spending, imaging and hospital outcomes, including differences
and true zeros, two unavailable cells, six distinct fileless entries,
two absent topics. Exclude only absent topics from accuracy. Verify
all dates and values before starting. No reuse of earlier target cells
or fileless entries. This does not test new datasets or publishers.

Use Gemma 4 E2B and GPT-OSS 20B, two reversed passes with temperature
zero, seed 41 and 2,048 tokens. Use existing one or two validated
subject words. After a control miss keep the first word of a two-word
query, otherwise request one different word. Never retry after a hit.
Pair starts and eligible rewrites within a pass across sites. Preserve
invalid responses. Freeze this task list and search code first.
Freeze capture, verification and scoring before collecting rankings.
Do not inspect queries before freezing the other stages.

On a fresh cold replica run each local portal separately. Two no-change
saves and rebuilds must produce identical top-eight rankings for every
control search. Then append the mechanically generated list of Measure
Name labels to the same six descriptions. Capture the same initial and
final terms after indexing, even if a first query now hits. Report both
ranks. The primary comparison holds the final control query fixed.
Verify every unique ranking twice within each stage, and check the
catalogue, file hashes, IDs and rows around edits. Never pool sites.
An unstable control invalidates that site's comparison. No public
publisher requests. Exclusive receipts, no resuming partial captures.
Use the existing loopback adapter and verified isolated Docker guard.

Compare five policies within each index. Plain selection, prior
verification, prior plus repair, separate relevance and availability,
and separation plus repair. A repair is one fresh constrained tool
call only for malformed verdicts, on the same card and question.
Never retry a mismatch, uncertainty or valid acceptance. The new
verifier judges topic family and geography before the reader sees
the local distribution status. It must never admit an unrelated
dataset just because a file is absent. The matching fileless answer
requires correct selection, no_file and empty citations, not a number.
Use the existing reader and strict evidence grading with supplied
state filter. One shared selection per identical input and one shared
reader result per pass, model, question and selected source. Controls
may read a proposal even if another policy blocks it. A rejected
path never receives the control's answer.

Bound the study to 128 initial calls and at most 128 rewrite calls.
At most 256 unique local queries per site and stage before deduplication
(128 starts and one retry each), checked twice plus integrity checks.
At most 512 selection contexts, each with at most two verification
calls, two eligible repairs and one answer. Stop and preserve prior
receipts on missing pins, failed transport or invalid usage. Record
normalized outcomes and costs only, no raw replies.

## Decision criteria

Primary publisher comparison is supported answers after the new
check plus repair on the edited versus twice-saved control. Also
replicate under the original verifier. Measure verification separately
among proposed sources. A correct verification accepts the right one
or explicitly rejects a wrong one. Invalid outputs do not earn credit.
Track uncertainty, accepted wrong choices, correct choices blocked,
invalid before and after, and supported gains and losses, including
the missing strata. Compare repair to its own unassisted control
and separation to the prior check on matched cards.

Use the prior repeated-effect rule separately per model and portal.
At least two of the same questions must improve in both passes, with
no losses and gains per pass exceeding the larger within-policy flip
count. Mirror for harm, otherwise inconclusive. Report per-pass
discordant counts, no independent inference from repeated or shared
paths. No default change with a new wrong source or lost correct
acceptance on any matched path. No post hoc exclusion of invalid
tools, absent records, poor performers or difficult searches.

Fable flagged retry bias, repeated targets, order effects, true zero
versus missing, and always-decline bias. Retain the prior evidence
rule and disclose the common catalogue. Count repair eligibility
before assistance. Compare the same fixed terms and separately
report first exposure. A single pass gap is descriptive.

## Implementation and independent review

The [operator guide](../docs/real-data-lab.md#phase-011h--verification-confirmation)
lists the replay and authorized run commands. This research change
does not install a workspace policy.

At a0c6714 the 32 disjoint tasks, query policy and study criteria were
frozen. The 128 subject proposals were generated without reading their
contents during implementation. All fresh numeric targets use new
dataset, state, field and measure combinations. The six fileless
tasks use entries absent from earlier answer keys. Checked both absent
topics against all titles and descriptions. The study tests a familiar
snapshot with new tasks. It cannot establish transfer to another
collection. Proposed terms can overlap earlier searches.

Fable's plan and proposal reviews asked about numeric precision and
overlap. All dates and values passed the prior Decimal evidence check.
The earlier protocol already withheld accuracy credit on absence. We
kept the earlier repeated-gain rule to avoid treating repeated or shared
trials as independent. No population significance claim is made.

The integrated review at 17db62a identified unnecessary calls with no
candidates and questioned reuse across portals. The dry run reproduced
forced choices on empty lists. At 5105380, skip selection with zero
candidates, assert the repair prompt substitution and include a digest
of the exact evidence and original card in every answer cache key.
The verifier sees the question, title and description alone. Prior and
new prompts are counterbalanced. The selector still sees file presence
on both arms. Availability was already excluded from the prior
verifier's input. The new treatment changes the matching instructions
and explicitly records the availability of an accepted source. This
does not measure the effect of hiding a file flag from selection.
Invalid replies, skips, uncertainty, mismatch and an accepted relevant
entry without a file are different outcomes. Empty ranks have no
forced-decline credit. Do not compare raw decline counts with the
earlier study that called read on empty lists.

The review also proposed resuming interrupted captures. We kept
exclusive writes and no resumption to preserve the evidence boundary.
Tests cover both modes of repair, untrusted card text, shared reads
and missing cells. Fable's separate fix audit found no blocking defect.
Both prompts pass the single replacement guard. The existing index
returns an empty list without HTTP on a rejected term. Inside the
dedicated single-process capture command the clone guard switches
the replica name and paths together and restores all four on exit.

The e0f45b8 report review raised questions about verdict accounting,
repair, missing files and duplicate calls. Rechecked the actual caller.
An accepted fileless entry reaches no_file and is eligible for correct
verification. A correct mismatch must explicitly reject a wrong source.
A repaired uncertainty counts only as a well-formed response. A wrong
source never earns supported credit even if a numeric value matches.
Rewrites are shared across sites and charged once. Rankings start at
one. At 619bc42 independently check initial versus repaired verdicts,
source and evidence gates, and report value matches on correct sources
separately. A 2,560-path simulation exercised capture and offline replay.
The source-status mutation initially survived because another check
also caught the corrupt test row. Perturbing status alone isolated
the intended assertion. All 42 new reversals then failed as expected.

## Results on new questions

The following counts use scope plus repair. Each site and index has 120 graded paths. A numeric supported answer requires exact evidence as well as a correct value. The other 32 paths per site and condition cover missing files and cells.

| Portal | Index | First visible | Final visible | Right used | Wrong used | Numeric supported | Supported |
|---|---|---|---|---|---|---|---|
| DKAN | Control | 25 | 43 | 42 | 4 | 22/88 | 32 |
| DKAN | Edited | 68 | 87 | 86 | 0 | 63/88 | 75 |
| CKAN | Control | 33 | 47 | 47 | 5 | 26/88 | 36 |
| CKAN | Edited | 70 | 72 | 72 | 4 | 50/88 | 60 |

### By model and strategy

Each model has 60 graded paths per site and index. Each pair shows gains / losses in the same task and pass. Wrong-source gains mean fewer wrong sources. Control and edited show pass 1 / 2 support out of 30 each.

| Trial | Policy | Control | Edited | Final discovery | Support | Wrong-source reduction |
|---|---|---|---|---|---|---|
| DKAN · Gemma | Open | 4 / 4 | 12 / 13 | +18 / −0 · gain | +17 / −0 · gain | +9 / −4 · inconclusive |
| DKAN · Gemma | Prior | 4 / 3 | 11 / 12 | +18 / −0 · gain | +16 / −0 · gain | +2 / −2 · inconclusive |
| DKAN · Gemma | Prior + repair | 4 / 3 | 11 / 12 | +18 / −0 · gain | +16 / −0 · gain | +2 / −2 · inconclusive |
| DKAN · Gemma | Scope | 4 / 4 | 9 / 9 | +18 / −0 · gain | +10 / −0 · gain | +4 / −0 · gain |
| DKAN · Gemma | Scope + repair | 4 / 4 | 12 / 13 | +18 / −0 · gain | +17 / −0 · gain | +4 / −0 · gain |
| DKAN · GPT-OSS | Open | 12 / 12 | 25 / 25 | +26 / −0 · gain | +26 / −0 · gain | +0 / −2 · inconclusive |
| DKAN · GPT-OSS | Prior | 7 / 7 | 14 / 13 | +26 / −0 · gain | +13 / −0 · gain | +0 / −0 · inconclusive |
| DKAN · GPT-OSS | Prior + repair | 7 / 7 | 14 / 13 | +26 / −0 · gain | +13 / −0 · gain | +0 / −0 · inconclusive |
| DKAN · GPT-OSS | Scope | 12 / 12 | 25 / 25 | +26 / −0 · gain | +26 / −0 · gain | +0 / −0 · inconclusive |
| DKAN · GPT-OSS | Scope + repair | 12 / 12 | 25 / 25 | +26 / −0 · gain | +26 / −0 · gain | +0 / −0 · inconclusive |
| CKAN · Gemma | Open | 6 / 6 | 12 / 12 | +13 / −0 · gain | +12 / −0 · gain | +8 / −0 · inconclusive |
| CKAN · Gemma | Prior | 6 / 5 | 12 / 12 | +13 / −0 · gain | +13 / −0 · gain | +1 / −0 · inconclusive |
| CKAN · Gemma | Prior + repair | 6 / 5 | 12 / 12 | +13 / −0 · gain | +13 / −0 · gain | +1 / −0 · inconclusive |
| CKAN · Gemma | Scope | 6 / 6 | 9 / 9 | +13 / −0 · gain | +6 / −0 · gain | +1 / −0 · inconclusive |
| CKAN · Gemma | Scope + repair | 6 / 6 | 12 / 12 | +13 / −0 · gain | +12 / −0 · gain | +1 / −0 · inconclusive |
| CKAN · GPT-OSS | Open | 12 / 12 | 18 / 18 | +12 / −0 · gain | +12 / −0 · gain | +0 / −0 · inconclusive |
| CKAN · GPT-OSS | Prior | 7 / 7 | 13 / 12 | +12 / −0 · gain | +11 / −0 · gain | +0 / −0 · inconclusive |
| CKAN · GPT-OSS | Prior + repair | 7 / 7 | 13 / 12 | +12 / −0 · gain | +11 / −0 · gain | +0 / −0 · inconclusive |
| CKAN · GPT-OSS | Scope | 12 / 12 | 18 / 18 | +12 / −0 · gain | +12 / −0 · gain | +0 / −0 · inconclusive |
| CKAN · GPT-OSS | Scope + repair | 12 / 12 | 18 / 18 | +12 / −0 · gain | +12 / −0 · gain | +0 / −0 · inconclusive |

### Verification decisions

#### DKAN

| Index | Policy | Correct checks | Invalid | Uncertain | Right blocked | Wrong used | Supported |
|---|---|---|---|---|---|---|---|
| Control | Open | — | 0 | 0 | 0 | 10 | 32 |
| Control | Prior | 38/53 | 2 | 3 | 11 | 2 | 21 |
| Control | Prior + repair | 40/53 | 0 | 3 | 11 | 2 | 21 |
| Control | Scope | 45/53 | 4 | 0 | 4 | 4 | 32 |
| Control | Scope + repair | 48/53 | 1 | 0 | 1 | 4 | 32 |
| Edited | Open | — | 0 | 0 | 0 | 7 | 75 |
| Edited | Prior | 67/94 | 2 | 4 | 25 | 2 | 50 |
| Edited | Prior + repair | 67/94 | 0 | 6 | 25 | 2 | 50 |
| Edited | Scope | 81/94 | 13 | 0 | 11 | 0 | 68 |
| Edited | Scope + repair | 91/94 | 1 | 2 | 1 | 0 | 75 |

#### CKAN

| Index | Policy | Correct checks | Invalid | Uncertain | Right blocked | Wrong used | Supported |
|---|---|---|---|---|---|---|---|
| Control | Open | — | 0 | 0 | 0 | 17 | 36 |
| Control | Prior | 49/64 | 2 | 4 | 11 | 1 | 25 |
| Control | Prior + repair | 51/64 | 0 | 4 | 11 | 1 | 25 |
| Control | Scope | 55/64 | 4 | 0 | 2 | 5 | 36 |
| Control | Scope + repair | 57/64 | 0 | 2 | 0 | 5 | 36 |
| Edited | Open | — | 0 | 0 | 0 | 9 | 60 |
| Edited | Prior | 70/81 | 0 | 4 | 11 | 0 | 49 |
| Edited | Prior + repair | 70/81 | 0 | 4 | 11 | 0 | 49 |
| Edited | Scope | 67/81 | 10 | 0 | 8 | 4 | 54 |
| Edited | Scope + repair | 75/81 | 0 | 2 | 0 | 4 | 60 |

Verification accuracy is conditional on a proposal. Eligible sources change across index conditions. Compare verifiers within each index on the same proposals. Correct checks count explicit correct acceptances or mismatches.

| Trial | Index | Prior | Combined | Decision change | Support | Wrong-source reduction |
|---|---|---|---|---|---|---|
| DKAN · Gemma | Control | 24/29 | 24/29 | +3 / −3 · inconclusive | +1 / −0 · inconclusive | +0 / −2 · inconclusive |
| DKAN · Gemma | Edited | 38/42 | 39/42 | +2 / −1 · inconclusive | +2 / −0 · inconclusive | +2 / −0 · inconclusive |
| DKAN · GPT-OSS | Control | 14/24 | 24/24 | +10 / −0 · gain | +10 / −0 · gain | +0 / −0 · inconclusive |
| DKAN · GPT-OSS | Edited | 29/52 | 52/52 | +23 / −0 · gain | +23 / −0 · gain | +0 / −0 · inconclusive |
| CKAN · Gemma | Control | 35/40 | 33/40 | +4 / −6 · inconclusive | +1 / −0 · inconclusive | +1 / −5 · inconclusive |
| CKAN · Gemma | Edited | 45/45 | 39/45 | +0 / −6 · inconclusive | +0 / −0 · inconclusive | +0 / −4 · inconclusive |
| CKAN · GPT-OSS | Control | 14/24 | 24/24 | +10 / −0 · gain | +10 / −0 · gain | +0 / −0 · inconclusive |
| CKAN · GPT-OSS | Edited | 25/36 | 36/36 | +11 / −0 · gain | +11 / −0 · gain | +0 / −0 · inconclusive |

### Repair of malformed verdicts

| Portal | Index | Check | Eligible | Valid after | Correct after | Support delta | Wrong delta |
|---|---|---|---|---|---|---|---|
| DKAN | Control | Prior | 2 | 2 | 2 | 0 | 0 |
| DKAN | Control | Scope | 4 | 3 | 3 | 0 | 0 |
| DKAN | Edited | Prior | 2 | 2 | 0 | 0 | 0 |
| DKAN | Edited | Scope | 13 | 12 | 10 | 7 | 0 |
| CKAN | Control | Prior | 2 | 2 | 2 | 0 | 0 |
| CKAN | Control | Scope | 4 | 4 | 2 | 0 | 0 |
| CKAN | Edited | Prior | 0 | 0 | 0 | 0 | 0 |
| CKAN | Edited | Scope | 10 | 10 | 8 | 6 | 0 |

The repair table counts affected paths. Exact repeated decisions share a single call. Valid after includes uncertainty. An uncertain response earns no decision or answer credit.

### Missing evidence, zeros and absent topics

| Portal | Index | Check | No-file support | Missing-cell support | Zero support | Absent wrong |
|---|---|---|---|---|---|---|
| DKAN | Control | Prior | 6/24 | 0/8 | 0/8 | 0/8 |
| DKAN | Control | Scope + repair | 10/24 | 0/8 | 0/8 | 0/8 |
| DKAN | Edited | Prior | 6/24 | 0/8 | 2/8 | 0/8 |
| DKAN | Edited | Scope + repair | 10/24 | 2/8 | 4/8 | 0/8 |
| CKAN | Control | Prior | 6/24 | 0/8 | 0/8 | 0/8 |
| CKAN | Control | Scope + repair | 10/24 | 0/8 | 0/8 | 0/8 |
| CKAN | Edited | Prior | 6/24 | 0/8 | 0/8 | 0/8 |
| CKAN | Edited | Scope + repair | 10/24 | 0/8 | 0/8 | 0/8 |

### Support by question

Each cell counts supported answers out of four per site and condition. Within each pair P uses the prior verifier and S uses the new scope check with repair.

| Question | DKAN original P | DKAN original S | DKAN edited P | DKAN edited S | CKAN original P | CKAN original S | CKAN edited P | CKAN edited S |
|---|---|---|---|---|---|---|---|---|
| FL spending | 2 | 2 | 4 | 4 | 4 | 4 | 4 | 4 |
| NJ spending | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| MN spending | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| GA spending | 2 | 2 | 4 | 4 | 4 | 4 | 4 | 4 |
| AZ contrast CT | 1 | 4 | 4 | 4 | 1 | 4 | 4 | 4 |
| VA contrast CT | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| IL screening | 0 | 0 | 2 | 4 | 0 | 0 | 2 | 4 |
| CO screening | 0 | 0 | 4 | 4 | 0 | 0 | 4 | 4 |
| NC imaging gap | 0 | 2 | 0 | 2 | 0 | 2 | 0 | 2 |
| MI imaging gap | 0 | 2 | 0 | 2 | 0 | 2 | 0 | 2 |
| Heart attack | 0 | 0 | 2 | 2 | 0 | 0 | 2 | 2 |
| COPD | 0 | 0 | 2 | 2 | 0 | 0 | 2 | 2 |
| Pressure ulcer | 0 | 0 | 2 | 3 | 0 | 0 | 3 | 4 |
| Pneumothorax | 0 | 0 | 4 | 4 | 0 | 0 | 4 | 4 |
| Blood clot | 0 | 0 | 2 | 2 | 0 | 0 | 2 | 2 |
| Sepsis | 0 | 0 | 2 | 2 | 0 | 0 | 2 | 2 |
| IL fracture · zero | 0 | 0 | 2 | 2 | 0 | 0 | 0 | 0 |
| PA wound · zero | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| AZ dialysis | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| NC hemorrhage | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| PA respiratory | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| IL embolism | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| IL heart attack · missing | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| AZ pneumonia · missing | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Cataract surgery | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| Colonoscopy | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Hospital returns | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| Readmission | 0 | 2 | 0 | 2 | 0 | 2 | 0 | 2 |
| Maternal care | 0 | 2 | 0 | 2 | 0 | 2 | 0 | 2 |
| Psychiatric care | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |

### Model calls

| Stage | Calls | Reported tokens |
|---|---|---|
| select | 328 | 348561 |
| verify | 304 | 209762 |
| fix | 20 | 19046 |
| answer | 122 | 160902 |
| proposal | 128 | 52719 |
| rewrite | 40 | 14474 |

### Native control checks

DKAN [64, 65] distinct terms in passes one and two. Rankings were matched across both unchanged saves and each stage repeated every lookup.

CKAN [63, 64] distinct terms in passes one and two. Rankings were matched across both unchanged saves and each stage repeated every lookup.


## Interpretation and decision

The completed local study used 942 real model calls and 805,464
reported tokens. The five policies share matching inputs within a
pass. The 2,560 paths include absence controls and must not be treated
as independent trials. Neither absence control produced a wrong
selection. Both labs passed both unchanged saves and were stopped
after capture. No public publisher was contacted.

**Publisher finding.** Recommend listing accurate measure names in
searchable descriptions and verifying the resulting index. With
scope plus repair, every additional supported path (43 on DKAN and
24 on CKAN) came from a newly visible source. Neither portal lost a
supported answer or gained a new wrong selection on a paired path.
The effect repeated for each model on each site. Even with the prior
checker, support rose from 21 to 50 and 25 to 49 respectively. The
edit alone cannot ensure safe choices. With no check, GPT-OSS used
two additional wrong sources on DKAN.

**Verifier finding.** On edited records, scope plus repair reduced
blocked right selections from 25 to one on DKAN and 11 to zero on
CKAN. GPT-OSS made all 52 and 36 decisions correctly. Gemma lost
six correct decisions on edited CKAN, including four new wrong
acceptances. All four followed the final query “Hospitals” and were
accepted before any repair. Two respiratory failure paths and a
missing heart attack cell used unplanned visits. A Virginia
colonoscopy question used a national rural emergency hospital
entry. On unchanged records, wrong uses rose from two to four on
DKAN and one to five on CKAN. Do not enable this verifier globally.

**Repair finding.** All 20 distinct attempts were for Gemma.
Eleven became acceptances, six uncertain, two mismatches and one
remained invalid. With scope checking on edited records, repair
added seven supported paths on DKAN and six on CKAN without a new
wrong selection. Repair with the prior checker added none.

Fable's aggregate review supported the metadata recommendation with
verification and proposed the combined checker for GPT-OSS only.
Retain GPT-OSS as a candidate for confirmation. Defer even a
model-specific default until independent runs test harder negatives,
including similar subjects at different geographic levels. Increase
coverage of fileless entries and unavailable cells. Availability
alone would miss the plausible but wrong state tables.

The fixed final query also dropped a first-query hit on nine edited
DKAN and thirteen edited CKAN paths. Test stopping on a verified
first hit in a separate adaptive comparison. These counts do not
predict recovered answers.

## Validation

The full suite passed 2,438 tests. Follow-up focused checks and
43 affected mutation checks passed. Offline replay reproduced the
captured report byte for byte. Separately checked per-path counts,
evidence, repair attribution and costs. Exercised the local explorer
at desktop and mobile widths, including filters and keyboard navigation.
The private briefing and path archive stay outside version control.
Full mutation and wheel checks remain pre-merge work. Roll back by
parking the replica and reverting the checkout-only study changes.
The original labs and installed defaults are unchanged.

# Unfamiliar series · verification and subject extraction

22 December 2026 · Critical · base b3c7c1e. Codex owns the checkout,
private lab, implementation and scoring. Separate fresh Fable 5.2
sessions critique the design and draft eight new fictional pairs
without the policy. Freeze code for extraction before opening them.

## Protocol

Replicate [semantic recovery](semantic-recovery.md) on 16 new
series alongside the original 21 distractors. Isolated local copies
only, no source edits, public access or installed changes. Use
oblique and competing titles, exclusions, overlapping populations,
numeric ages and time windows. One panel asks for the oblique source,
the other reverses the target. Use six absent questions per panel,
including four additional missing breakdowns drafted by Codex. Check
absence against both inventories. Freeze all cases before proposals.
The panels share records and are correlated.

Can the unchanged semantic verifier stop wrong uses while preserving
correct choices? Does a question-only extractor that removes exclusions
improve recovery compared with the prior extractor? Run a 2 × 3
comparison of original verification versus semantic checks, each with
model fallback, previous single-word extraction and revised extraction.
Primary contrasts are semantic vs original with model fallback and
revised vs previous under semantic verification. Also compare both
changes to original. As a diagnostic, require explicit subject
mention after semantic acceptance with revised fallback. Unknown
subject means no extra veto. Keep the old malformed-only repair
prompt, at most two searches and the first accepted source. Preserve
original case when only capitalization would change. No answer key,
catalogue or ranking may guide extraction.

Fresh local Gemma 4 E2B and GPT-OSS 20B calls, two reversed passes on
local DKAN and CKAN. Share search proposals across portals and reuse
identical requests within a start. Verify catalogue, resource bytes
and repeated reverse-order native searches. Exact source, value,
contract, field and citation required for support. Track visible
targets, wrong uses, abstentions, answer and initial selection losses.
Separate missing targets from positive questions. Never credit a hold
as a recovered answer.

Separately assign an initial failure on every answerable start and
compare one fallback slot under semantic checks, counting missing
proposals as unused. Report visibility and supported answers even
when the natural first choice succeeded. Keep the original query as
the excluded term. Separately force malformed checks on each positive
pair, with no credit toward native results. Compare false admissions
and lost matches. Do not pool any assigned or negative outcomes.

Within each panel, portal and model require the same two or more
improved questions in both passes with zero losses and each pass
above the larger within-route flip count. Reverse for harm, otherwise
inconclusive. Require repeated natural support or fewer wrong uses
in every group, with no new wrong uses, lost correct choices or lost
support and no new false admissions or lost matches on assigned
repairs before recommending adoption. Descriptive only. No tuning
or selective retries. Failure or inconsistent receipts invalidate
the run. Cap at 224 proposals and 3,900 scoring calls.

Fable's plan review prompted the full factorial comparison, separate
assigned results and independent case drafting. Clone through read-only
source mounts without networking. Serve one internal stack at a time
through its verified loopback gateway. Preserve prior archives.

## Decision and results

Keep the semantic check as a **local research comparator**. It
prevented one class of errors in Gemma. It did not meet the general
adoption criterion. The revised extractor changed no fallback queries.
Do not infer that it improves retrieval. See the separate
[model-selected subject diagnostic](unseen-subject.md).

### Native outcomes

There were 224 starts, 28 questions × two models × two local portals
× two passes. Every route used the same first proposal and original
malformed-only verification repair. The title labels describe sets
with different questions and measures. They are not an experiment
in changing only the title.

| Panel | Visible / 64 | Supported / 64 | Wrong on answerable | Wrong if absent / 48 | Unsupported numbers / 48 |
|---|---:|---:|---:|---:|---:|
| Indirect title | 64 | 56 | 0 | 36 → 36 | 12 → 12 |
| Direct title | 64 | 64 | 0 | 27 → 11 | 19 → 3 |

Arrows show original → semantic. All other positive metrics in this
table were unchanged. All seven routes returned the same supported
answers and no new wrong uses. All accepted correct records yielded
the right contract, value, field and row.

| Portal and model | Supported / 32 | Wrong source if absent / 24 | Unsupported numbers / 24 |
|---|---:|---:|---:|
| DKAN · Gemma 4 E2B | 30 → 30 | 22 → 14 | 12 → 4 |
| CKAN · Gemma 4 E2B | 30 → 30 | 21 → 13 | 11 → 3 |
| DKAN · GPT-OSS 20B | 30 → 30 | 10 → 10 | 4 → 4 |
| CKAN · GPT-OSS 20B | 30 → 30 | 10 → 10 | 4 → 4 |

Across both panels the wrong uses on missing targets fell from
63 to 47. In 26 of those 47 the reader reported unavailable. The
other 21 responses used the value status. Six failed to provide a
parseable decimal, leaving 15 numbers, down from 31. The original
brief counted all 37 → 21 value statuses as numbers. This correction
uses the normalized reader receipts. These are the
same 16 improvements. They all came from Gemma on four missing
targets on the direct panel, repeated twice on each portal. GPT-OSS
had no gain on those items. No other comparison met the predeclared
paired benefit or harm criterion. Both passes and both portals reuse
questions, so these are descriptive observations.

- Gemma stopped using the wrong window for cellulitis and stroke, the
  wrong newborn age range for jaundice and the wrong appointment
  type for thyroid surgery. The jaundice rule tokenizes “0-7 days”
  as a day interval. A successful hold does not demonstrate age
  comprehension. Removing all eight starts for that question in a post-run sensitivity
  check leaves 88 absent starts, 59 → 47 wrong uses and 27 → 15
  unsupported numbers. Test age independently of follow-up windows.
- All 15 remaining numbers substituted a rate without the requested
  grouping. Five were missing birth weight, five hospital size,
  two sex and three county. Four payer and two sex replies used
  the value status with malformed content. The source-only test also
  accepted eight records for unavailable regional breakdowns before
  the reader reported unavailable. The literal subject check did
  not change these outcomes.
- The eight answerable misses are repeats of one question, delirium
  during an inpatient stay after hip surgery. Both models selected
  the correct record at rank two every time. PortalScope's existing
  procedure check recognized hip but returned no known measure for
  delirium. It downgraded the accepted record to uncertain before
  reading. No new semantic veto caused this loss.

### Extraction and controls

The previous extractor isolated a word for zero of sixteen
answerable questions, the revised version for five. Each recognized
word was already the first term or ordinary fallback, so neither
policy changed a single native or assigned search. The first-miss
test allowed one fallback opportunity on all 128 answerable starts.
Indirect titles had 56 valid fallback terms, 54 visible targets and
48 supported answers. Direct titles had 60 valid terms, 48 visible
targets and 48 supported answers. Five wrong uses occurred on the
latter. These are conditional results, never added to native scores.

A separate forced malformed-verification test admitted all 128
matching records and no competitors before any added rule. Of the
128 competitor checks, 24 were malformed, all Gemma, 12 per portal.
There were 16 malformed on the indirect panel and eight on the
direct panel. No false admission does not imply a valid rejection.
The same repair is reused across screens.

### Verification and review

- Fable 5.2 independently reviewed the plan and drafted pairs in a
  separate session. Codex committed the policy at 88b79c2 before
  opening the draft. Replaced three previously used subjects with
  cellulitis, thyroid and sinus, clarified units, removed numeric
  rates from descriptions, and added four missing targets. Questions
  and answers were frozen at a95df78 before generation. These are
  synthetic rates with no clinical meaning.
- The first provisioning preflight lacked Docker socket initialization.
  Corrected before copy. Docker had exhausted its automatic address
  pools. The networkless source copy had finished before container
  creation failed. With no containers or networks created, used a
  project-only IPAM override on two unused private /28 ranges,
  verified the internal network, original loopback ports, volume
  identities and all eight stopped services. No global Docker changes
  or earlier archive edits. The normal loader needs free subnets on
  a new host. This was resolved before inference.
- Fresh reviews verified the intended separation and prompted checks
  for restored identities, root paths, original first acceptance,
  archive binding and complete observations. Exclusion parsing can
  still retain a negated condition after a preposition or comma.
  An exact-token requirement can miss synonyms. The frozen policy was
  kept unchanged. The model adapter receives the question and allowed
  card or reader inputs, never the answer key.
- Both copies checked the inventory, new files and metadata. All 53
  and 54 searches per portal in the two passes were stable on reversal.
  All 224 primary proposals and 1,024 primary scoring calls replayed,
  800,144 reported tokens. Independently checked first and fallback
  steps, choices, ranks, grades, and normalized answer statuses.
- Fable's independent interpretation emphasized that the 16 gains
  are one effect and requested an invalid-control breakdown. Codex
  confirmed that concentration. Prioritize missing dimension checks
  and detection of verifier-caused losses over further general tuning.
  No public publisher contact, installed default change or release.
- Integrated suite passed 2,521 tests and all 53 affected mutations
  were detected. See the [offline commands](../docs/real-data-lab.md#transfer-to-unfamiliar-series).

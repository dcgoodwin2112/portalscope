# 0.11h · File status and scope transfer

21 December 2026 · Critical · base aca162e. Codex owns implementation,
local models and receipts. Fable 5.2 reviews. Checkout-only extension of
[the paired procedure study](cms-file-procedure.md). No publisher
traffic, new dependencies, installed changes or portal writes.

## Protocol before probe selection or inference

Replay all sealed Rescue selections, including misses, from the two
local replicas. Each model and site has 30 graded questions plus two
absent controls in two reversed passes. Questions, cards, orderings,
source selections and state filters are fixed. Fresh inference measures
answer generation and an additional veto conditional on this routing.
No estimate of fresh retrieval or independent publisher performance.
Keep queries and numeric files local. Verify input closure, models,
code and normalized receipts. Stop on transport, seal or completeness
failure. Never replace a receipt or selectively rerun.

1. Compare the ordinary answer contract against a status-only schema
   on every selected fileless record. Use the same neutral instruction,
   tool name, description and status choices. No default response or
   retry. Grade exact keys, status, and the correct selected record.
   Separately run the original reader prompt for a practical baseline.
   On present files always share one fresh original reply in all
   end-to-end totals. A separate diagnostic uses the status tool on
   all selected present files to count false missing-file labels on
   numeric values, zeros and unavailable cells. Never substitute these
   probes for normal answers. Keep reader observation and a mechanical
   removal of an otherwise spurious field outside model credit.
   Primary contrast is fully supported missing-file answers per 28
   starts, same instruction with full versus compact schema. Secondary
   contrast is original reader versus conditional compact over 60.
2. Test the existing Guard on six new synthetic hospital questions
   with procedures outside its vocabulary and diverse sentence forms.
   Give each model a correct card and five alternatives separately.
   Include another procedure, wrong measure, wrong population, omitted
   procedure and a plausible subject with no target. Require acceptance
   of the correct record. Count accepted distractors, explicit refusals
   and unresolved decisions separately. Compare the existing check
   with an additional scope check, only on records it accepts. Both
   model checks permit one malformed-only repair. A veto can block
   but cannot rescue a rejected source. Primary diagnostic contrast
   is wrong acceptances on explicit conflicts by model, with correct
   losses a safety gate. Omitted procedures are separately ambiguous.
   Also apply the additional veto to every prior native selection.
   Report eliminated errors and lost right selections on both portals.
   No new search after a veto. Never pool synthetic and native paths.
   Treat an unavailable independent real snapshot as a transfer limit.

Use Gemma 4 E2B and GPT-OSS 20B on the existing local adapter. Reverse
question, site and answer order on pass two. Shuffle panel deterministically
then reverse. Up to 256 native starts with at most three answer calls
and two verification calls each. At most 144 synthetic contexts and
four verification calls each. Use exclusive storage of normalized
decisions only. Bind requests to schema, evidence, task, model, pass
and site. No model gets selection labels or gold answers.

Use the prior repeated-effect criterion per site/model. Require two
or more identical improved questions in both passes, zero losses and
each gain count above the larger within-arm flip count. Mirror for
harm. Otherwise inconclusive. For panel conflicts count questions
with fewer false accepts and report any newly introduced errors.
No default change on new false no-file labels, wrong uses, support
loss or lost correct selections. No independent-observation claims.

Fable's design review led to matched instructions, tool identity,
same repair budgets, present-file shadow probes and explicit
separation of automatic and conditional results.

## Implementation and review

Policy and design froze at `f28542f`. Native inputs are the exact
Rescue routes from the previous study with fresh answers and fresh
secondary verification. The 201 saved selections include 103 records with files
and 98 without. Of those 98, 96 came from missing-file questions
and two from incorrect choices on numeric questions. Check the evidence flag
against the reader and catalogue before branching. Expected answers
and source keys are confined to grading. The output of the compact
tool is a model choice among value, unavailable and no_file. No
model answer is created by the branch. The report applies no repairs
to answers. The only retry is for malformed verifier output.

Fable 5.2 reviewed the design and threats, integrated implementation
at `491c8c2` and fixes at `f968d62`. The report was frozen at
`51c6c3c` before fresh inference. Codex reproduced and resolved
these issues or checked the relevant contracts.

- Keep the scope instruction frozen before writing the cases.
  Initially only population distractors used “only”. Vary that cue
  on matching and conflicting descriptions, include measures beyond
  follow-up and specify expected decisions for each case. Procedure
  terms in the questions fall outside the existing named list.
  There is no geography-only contrast here. The previous panel
  tested that separately.
- The verifier uses the question text, title and description. State
  recognition comes from the text. A mocked acceptance test shows
  every matching state and national card reaches the additional
  verifier. The synthetic and native routes both require an accepted
  first check. Native acceptances are fixed upstream.
- Bind each call to the model, context, input, instruction or pinned
  reader and tool schema. Pin reader and verification dependencies
  explicitly and through existing closures. Require exclusive
  creation and exact directory membership. An interrupted or invalid
  run is retained but cannot be reported. No raw replies are retained.
- The secondary verifier range check runs on every initial and
  repair return. False missing-file labels in the present-file
  diagnostic remain visible even if malformed. They are a safety
  signal and do not replace the original answer.

See [operator notes](../docs/real-data-lab.md#conditional-file-status-and-scope-transfer)
for replay and scope.

## Results on fixed local selections

The comparison used 256 saved Rescue starts, 201 source selections
and 55 misses. The 16 absent controls were all unselected. This is
fresh model inference on earlier routes, not a new discovery test.
The conditional answer results exclude the separate second check.

### Supported missing-file replies

Each row has 14 fileless questions in two passes. All starts count,
including missed and wrong sources. The labels column counts correct
no-file status on the right record before checking the rest of the
full response. Full and status only share the same instruction.

| Site and model | Right record / 28 | Full labels | Full supported | Status only supported | All 60 original → conditional |
|---|---:|---:|---:|---:|---|
| DKAN Gemma | 22 | 20 | 0 | 12 | 18 → 30 |
| DKAN GPT-OSS | 22 | 22 | 22 | 22 | 52 → 52 |
| CKAN Gemma | 24 | 22 | 0 | 14 | 19 → 33 |
| CKAN GPT-OSS | 26 | 26 | 26 | 26 | 54 → 54 |

The same six DKAN questions and seven CKAN questions gained support
on both Gemma passes with no losses. No within-format missing-file
support flips occurred. Full-cohort original to conditional results
were 10 → 16 and 8 → 14 on DKAN, 9 → 16 and 10 → 17 on CKAN. The
within-format flip counts were two and one respectively. Both Gemma
contrasts passed the repeated-gain rule on both sites. GPT-OSS had
26 and 27 supported replies per pass on DKAN and CKAN respectively,
with no change under either contrast.

The aggregate 143 → 169 supported replies across 240 graded starts
came entirely from Gemma. Under the matched full instruction Gemma
reported the right status on 42/46 eligible choices but named a
field on all 42. Removing just that field would correct these replies
mechanically. We scored none as model successes. The compact format
produced 26/46 fully supported replies and 20 unavailable-cell labels.
It improved usable responses at a cost of 16 correct labels. The
ordinary reader had only 12/46 correct labels for Gemma.

The reader observed 98 selections without a file. Only 94 corresponded
to the required source. The other four received no credit, including
two CKAN numeric starts where Gemma selected a record without a
file and correctly described its local availability. The 103 present
file probes produced zero false missing-file labels on 65 numeric
selections including 16 zeros and 38 unavailable cells. Four missing
cells were labeled value. Diagnostic calls never replaced answers.
Numeric and unavailable support stayed at 61/80 and 34/48 because
the ordinary reader was shared. A missing file is a local snapshot
property. The results say nothing about availability at the publisher.

### Cost of the second check on native choices

| Site and model | Right | Right lost | Wrong | Wrong blocked | Supported before → after |
|---|---:|---:|---:|---:|---|
| DKAN Gemma | 44 | 8 | 2 | 0 | 30 → 23 |
| DKAN GPT-OSS | 52 | 20 | 0 | 0 | 52 → 32 |
| CKAN Gemma | 47 | 12 | 2 | 2 | 33 → 23 |
| CKAN GPT-OSS | 54 | 20 | 0 | 0 | 54 → 34 |

The extra check withheld 60 of 197 correct records to stop two of
four wrong choices. It lost 57 supported answers including 11 valid
zeros. All 20 correct losses for Gemma were uncertainty. All 40 for
GPT-OSS were mismatches. On both portals in both passes GPT-OSS
dismissed the correct Colorado state series despite its initial
supported answer of zero for postoperative sepsis. Gemma blocked
the wrong Minnesota source twice on CKAN but kept the restricted
psychiatric facility record twice on DKAN. The error sample is small.
No automatic veto is justified.

### Unfamiliar synthetic descriptions

Accepted cards out of 12 per model, before → after the additional
check. Each case was shown separately. A card with an absent target
names both terms without offering the requested combination.

| Candidate | Gemma | GPT-OSS |
|---|---|---|
| Correct | 12 → 10 | 12 → 12 |
| Other procedure | 6 → 2 | 0 → 0 |
| Other measurement | 4 → 2 | 2 → 2 |
| Other population | 4 → 0 | 2 → 0 |
| Requested combination absent | 10 → 6 | 3 → 0 |
| Procedure omitted | 12 → 6 | 6 → 2 |

Across the four explicit conflict types, false accepts fell from
24 to 10 for Gemma and seven to two for GPT-OSS. The same five and
two questions respectively showed fewer conflicts in both passes.
The larger within-check variation was zero and one. Gemma also lost
the correct tonsillectomy description twice. Only GPT-OSS passed
the synthetic safety gate. The separate native losses preclude
generalizing that finding. Omitted descriptions have a separate
uncertainty target. Synthetic base rates do not estimate prevalence.
No independent real snapshot was used. Transfer to another collection
remains open.

### Interpretation and verification

Fable 5.2 independently rejected the blanket veto. Its first reading
attributed Gemma’s supported gain to the full format. After reconciling
labels and contract credit, both reviews attribute all 26 gains to
status only and recommend keeping it experimental. Give the reader
its own availability result, keep model statements and corrections
separate and test warnings for explicit source conflicts. Require an
unfamiliar local collection before adoption.

Fresh local inference used 983 calls and 915,760 reported tokens.
Of those calls 201 used the ordinary reader, 98 the matched full
format and 201 status only including shadow probes. There were
418 initial verification calls and 65 repairs. Offline replay and
the separate receipt audit agreed with the CLI report on all 256
routes and 144 synthetic presentations. The entire suite passed
2,472 tests and all 37 affected mutations were detected. The offline
explorer passed 198 filter states at each of two widths, keyboard
navigation, panel checks and reduced-motion emulation. The print
briefing has three pages. Full mutation and wheel acceptance checks
remain pre-merge work.

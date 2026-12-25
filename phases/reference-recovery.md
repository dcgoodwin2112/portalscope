# Evidence stress checks and locked-value citation recovery

Critical checkout study based on 1f8c87b. Codex owns implementation,
local fixtures, trials, tests and integration. Claude Fable 5.2 reviews
methods, threats, code, fixes and anonymous results. Keep the frozen
archive, installed defaults and original portal volumes unchanged.
Local loopback copies and resident models only. No public refresh.

## Before inference

Challenge the previous annual checker with independently specified
proposals for duplicates, overlapping periods, competing measures,
wrong fields, scope, units, ambiguous extra dimensions, shifted values,
and valid controls including zero. Evaluate old and revised checks
against the same proposals. Also audit every prior archived proposal
against its CSV and grade, plus all six locally cached real table
schemas for eligibility. Unsupported layouts count as out of scope,
never as successful verification. Require zero false acceptances and
no lost valid citations on the declared suite before scoring. Reuse
the old parser only for the prequalified national legacy fixtures.
Fresh tables explicitly require national coverage and percent units.
No automatic conversion or inferred group correction.

Compare two one-shot reference requests after the same neutral retry
path as the prior study. Preserve both model-proposed labels and
decimal strings in the original order. Only a held response with
two distinct requested labels and two normalized numbers qualifies.
No answer-key condition. Include wrong answers, incomplete files and
both models. Do not change accepted replies, valid refusals or
ineligible holds. Give all rows, question and fixed claims to the
model, never the key or a correct position. Compare identical plain
JSON instructions with a strict schema listing all headers and
bounded row numbers. Allow an explicit unresolved sentinel. Never
invent references. Apply the same strict local parser, unchanged
independent value and citation grades, and revised evidence check.
A failed selection stays withheld. Report assisted citations as
separate from original model answers. Record raw incorrect proposals
before applying the release check.

Two separate panels. Replay the prior 128 citation paths exactly,
excluding the independent binary decisions. Ask only the new
reference questions on eligible cases. Count recovery of the 13
previously held, factually correct Gemma pairs. Fresh panel of eight
new subjects with one complete and one defective file each. Include
alternative numeric fields, unit and geographic conflicts, repeated
keys and time, measure or cell gaps. Give both local portals the
same verified tables. Check metadata and bytes twice. No search or
portal ranking. Fresh citation prompts explain scope, period, percent
and uniqueness. Same task for both arms. Use Gemma 4 E2B and GPT-OSS
20B, temperature 0, seed 41, 2,048 tokens, two reversed passes per
portal in DKAN, CKAN, CKAN, DKAN order. Shuffle cases once. Cross
reference order by case, model, site and pass. Each fresh start gets
one citation call plus one neutral retry only on the prior consistency
flags. Then both alternative reference calls only when eligible.
Maximum 768 scored calls, including at most 256 on prior paths. Count
transport probes and simulations separately. Missing calls, identity
or input drift void the comparison. Retain invalid and truncated
replies, no selective reruns.

Primary endpoint is additional fully supported pairs after checking,
per model and panel, with no lost support, no false acceptance on
any start and no changed values or labels. Compare each arm to no
repair and schema to plain on matched starts. Require net support
gains in every site/pass cell with opportunity in all four for a
repeatable gain. Report any matched losses and restrict conclusions
to the observed scenarios. No opportunity is inconclusive. Report
false holds, original versus assisted outcomes, incomplete attempts,
call cost per supported pair, order and repeat variation. These are
repeated observations of identical evidence. Do not pool panels.

## Clarifications before implementation

Freeze the challenge set in version control before writing the
checker and reserve an additional blind set from the independent
reviewer. On fresh tables require literal National and Percent on each
qualifying record. These percentage measures must lie in [0,100].
No unit conversion. Require one matching record per label even for
identical duplicates. Ignore unrelated periods or populations. Count
one-based data rows without the header. Require the full annual period,
the cited metric and exact labels. Keep the hand-graded positive and
defective keys independent of the checker. Only hash-verified prior
calls may supply the historical panel. It is descriptive. Fresh
cases are primary. Separate parse failures from incorrect selections.
All four cells use the same underlying evidence and are correlated.

## Results · 22 December 2026

Research branch `codex/reference-recovery`, scoring revision `e65083d`.
The checker improved on targeted stress tests. A schema helped recover
archived citations, but we found **no additional supported answers
on new questions**. Keep the extra call experimental.

### Fresh questions

Each model read eight complete and eight defective tables on both
local portals, twice. A pair counts only if both groups, values,
field and row positions agree with the evidence. The baseline already
includes one neutral recheck on flagged replies. Calls include both
complete and defective inputs for each policy separately.

| Model | First supported | Baseline correct values | Baseline supported | Plain supported | Schema supported | Calls baseline → either repair |
|---|---:|---:|---:|---:|---:|---:|
| Gemma 4 E2B | 20/32 | 26/32 | 24/32 | 24/32 | 24/32 | 105 → 121 |
| GPT-OSS 20B | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 68 → 76 |

The neutral step gained four supported Gemma pairs with no losses.
Repaired and baseline support stayed at 6/8 for Gemma and 8/8 for
GPT-OSS in each site and pass. Calls per supported pair increased
from 4.38 to 5.04 and from 2.13 to 2.38 respectively.

Only two correct Gemma pairs qualified for recovery. Both were the
same rehabilitation attendance question on the first pass. The neutral
step corrected the rates to South 54.9 and West 67.2 but left the
field unmatched and rows reversed. Plain replies contained Markdown
fences and failed parsing. Schema replies chose Region and rows 4
and 1. The source required Observed rate and rows 4 and 3. On both
reversed passes Gemma swapped the values. Four other complete
responses on stroke follow-up were malformed with no numbers. These
six starts cannot be solved by keeping the proposed numbers fixed.
GPT-OSS had no correct uncited pairs. Neither model had repairable
correct pairs across all four cells. The primary repeatability test
is inconclusive.

On the 32 defective inputs per model, Gemma proposed numbers 17
times and returned 15 other malformed replies. It never explicitly
declined. GPT-OSS declined 24 and submitted eight numeric replies,
all on duplicate or conflicting keys. No unsupported pair was
released. A hold differs from a model recognizing missing evidence.

| Fresh attempts | Recovered | Wrong selection | Invalid | Unresolved |
|---|---:|---:|---:|---:|
| Gemma plain | 0 | 0 | 14 | 2 |
| Gemma schema | 0 | 16 | 0 | 0 |
| GPT-OSS plain | 0 | 1 | 4 | 3 |
| GPT-OSS schema | 0 | 0 | 0 | 8 |

Of the 16 incorrect Gemma schema selections, 12 came from defective
tables. All eight GPT-OSS schema declines concerned defective tables.

### Replay of prior answers

The archived cases used different subjects, layouts and instructions.
These descriptive results reuse baseline citations. Only the reference
calls are new. Costs here include the archived citation calls.

| Model | First supported | Baseline correct values | Baseline supported | Plain supported | Schema supported | Calls baseline → either repair |
|---|---:|---:|---:|---:|---:|---:|
| Gemma 4 E2B | 6/32 | 32/32 | 19/32 | 19/32 | 31/32 | 122 → 153 |
| GPT-OSS 20B | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 | 72 → 80 |

Schema recovered 12 of Gemma's 13 held correct pairs, three in
every cell. DKAN moved from 4 to 7 on pass one and 5 to 8 on pass
two. CKAN moved from 5 to 8 both times. All gains came from cases
2, 5 and 8. Six occurred with schema first and six with schema
second. Case 4 still failed the row check on the first DKAN pass.
One Gemma support outcome differed between passes for each policy.
No other repeated support outcome changed in either panel.
Gemma calls per supported pair were 6.42 baseline, 8.05 plain and
4.94 schema. GPT-OSS went from 2.25 to 2.50 with either method.

All 31 plain Gemma attempts failed strict parsing with Markdown
fences present. Schema yielded 12 supported, 15 wrong and four
invalid selections. Each gain over plain followed invalid output.
This comparison cannot isolate better evidence selection from
improved formatting. GPT-OSS had only defective attempts, with
three wrong, two invalid and three unresolved in plain mode and
all eight unresolved in schema mode. The baseline proposed numbers
on 21 defective Gemma and eight defective GPT-OSS starts. The
checker withheld every one.

### Verification and review

The original checker had been scoped to prequalified tables.
Expanding it unchanged would have admitted 10 invalid citations
and held two valid ones on 36 declared examples. A further 12
independent examples exposed two more false acceptances. The
revised checker matched all 11 valid and 37 invalid judgments.
It preserved all 194 archived proposal judgments, including 51
supported pairs. None of six cached real tables (1,311 rows)
qualified. These checks establish no accuracy on real layouts.

The local copies passed two metadata and file checks each and
are parked. The simulation used 590 calls. A second start and
simulated input drift were rejected. The preflight covered 4,480
field and row combinations. Four transport probes were excluded.
The closed study used 299 new model calls and 402,901 tokens, with
173 fresh citation calls and 126 reference calls. No reference reply
was truncated. A separate CSV reconstruction matched the independent
keys, request receipts, locked labels and numbers, and all 768
policy outcomes on 256 starts. We saw no false releases, false holds
of fully supported proposals or losses of baseline support. These
observations share inputs. They are not independent samples.

Claude Fable 5.2 reviewed the design, threats, integrated implementation,
fixes, operator steps and anonymous aggregates. We froze the declared
cases in 700384f and checker in 05c4225 before revealing the reviewer
set. We added bounds for missing row positions, checked the 13 prior
opportunities before reserving an attempt, and separated invalid,
unresolved and wrong selections. Signed zero remains equivalent to
zero for numeric comparisons. We retained fixed diagnostic categories
and digests instead of unrestricted model text. We cannot retrospectively
test removal of Markdown fences on the stored replies.

The final regression run passed 2,581 tests. All 37 affected reverse
mutations were detected. The new report replayed byte for byte and
the original archive verified. The private explorer passed 432 filter
combinations at each of two widths, keyboard expansion, both example
shortcuts and single-page print review.

### Next decision

Keep verification and neutral recovery as local comparators. Fable
and Codex agree to separate formatting from selection and to avoid a
default repair call. Compare strict parsing with a narrowly defined
single JSON fence on the same future response. Test a numeric-field
selector with benchmark distractors. Include a separate, predeclared
citation challenge with known correct claims and defective controls
to ensure recovery opportunities. Keep natural starts separate.
Develop a verifier for one cached real layout before broadening
claims. No external refresh or installed policy change.

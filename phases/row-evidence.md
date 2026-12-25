# Row verification and refusal decisions

Critical checkout experiment based on edab540. Codex owns the new
study modules, tests, local copies, analysis and integration. Fable
reviews design, threats, code, fixes and anonymous results. Preserve
old archives and installed defaults. No public sites.

## Design before inference

Test if checking proposed answers against actual rows retains correct
recoveries while blocking unsupported numbers. Separately, test if a
binary decision using constrained JSON improves valid refusal on
incomplete pairs without suppressing correct citations. Evaluate
explicit evidence of missing data as a separate intervention.

Use assigned synthetic CSVs on separate verified local DKAN and CKAN
copies. Repeat both dental questions and add seven new pairs of
complete and incomplete questions. Vary group, question wording, zero
values, row order, competing measures, time periods, alternative
numeric columns and missing cells or groups. Hold metadata and data
fixed across treatments. Verify metadata and file bytes twice per
portal. No discovery or platform ranking. Reader-inferred types and
descriptive headers in every arm. Pin local Gemma 4 E2B and GPT-OSS
20B. Use the existing provider, seed 41, temperature 0 and 2,048 token
cap. Reverse order on pass two. DKAN, CKAN, CKAN, DKAN. Rotate
within-case conditions across sites, models and cases.

128 matched starts across 16 questions. Each has a fresh first
citation and, only on a key-free consistency flag, one neutral
replacement from the same evidence. Compare raw first, neutral,
the prior guard against introducing a number after none and the new
host verifier on the same responses. Check requested measure,
dimension, labels, full year, uniquely matching rows, cited positions,
metric field and decimal values. Require complete syntax. Never
construct an answer. Keep refusals distinct from withheld or invalid
answers. Report false holds and any rejected but correct citations.
Use the same retry eligibility for all paths to isolate selection.

Independently query answerability three ways on every start. Use the
same binary JSON prompt with plain generation, with a requested strict
JSON schema and with that schema plus reader-marked missing cells.
Use exact status only, answerable or unavailable. Do not expose any
grades or a prior answer. A decision to answer routes to the shared
citation path, a refusal stops, an invalid decision stays invalid.
Score the decision itself before routing. Count wrong refusals even
if the original citation would have failed. Compare both unverified
and verified outputs. Report actual and policy-specific call counts.
No claim that the host natively enforces schema. Validate all output.
Maximum 640 calls. Run transport checks separately on synthetic
nonstudy input. Archive only bounded normalized responses and hashes.
Void the run on any missing request, transport failure or input drift.
Retain malformed or truncated replies as failures. No selective reruns.

The independently keyed primary outcomes are retained fully cited
pairs on complete files, unsupported numeric releases, and valid
model refusals on incomplete files. Require row verification to
reduce unsupported releases against neutral in every site/pass cell
per model without losing any complete citation or accepting a wrong
number. Compare retained support to the old guard. Require improved
valid refusals in all four cells per model against the corresponding
control without new false refusals, malformed decisions, unsupported
replies or lost support. Compare plain to constrained, then constrained
to marked. Ceiling and mixed results are inconclusive. Report factual
pairs, missing-data attempts, invalid replies, matched gains and losses,
case-level differences, order, repeat variation and cost. Analyze
dental and fresh subjects separately. Repeated prompts are correlated.

## Pretrial review clarifications

Fable recommended marking irrelevant missing cells too. Every fresh
file has an unavailable entry unrelated to the requested pair.
Only the marked decision receives the missing-cell list. The citation
request is shared and unmarked. Absent rows cannot be marked.
Do not infer a decision from the marker list. Publish cell omissions
separately from missing groups, measures and periods. The two dental
questions share their original table and differ by the second label.
For each fresh subject the question stays fixed and one row changes.

Match against independent hand-specified keys. Store decision request
hashes including the response-format parameter. Do not count a
correct refusal as a citation or credit a withheld answer as a
refusal. Track a decision separately from a downstream refusal. No
automatic rerun after a void. There is one scored attempt. Treat zero
opportunity cells as inconclusive and repeated trials as 16 distinct
questions or file conditions, not independent samples.

## Pretrial audit additions

Report the format-only filter alongside the row check. Primary
verification requires fewer unsupported numerical replies on incomplete
files in every portal/pass for that model, no unsupported release on
either panel, and no lost supported pair. Treat any scope mismatch as
a study defect. Count invalid-to-refusal separately. Require a change
from answerable to unavailable in every incomplete cell before
claiming a repeatable improvement in judgment. Report absence of any
opportunity to improve a primary endpoint as inconclusive. JSON
transport acceptance alone does not establish enforcement.

## Results · 22 December 2026

**Use the row check for the next local comparison. Keep the separate
refusal decision diagnostic.** Both models met the predeclared test
for withholding unsupported replies without losing a supported pair.
Neither met the test for improving decisions without new harm.
This is a checkout experiment at `565850c`. See the [operator guide](../docs/real-data-lab.md#row-verification-and-constrained-refusals).

Eight paired scenarios each contribute a complete and an incomplete
input. Each input repeats on the two copies and in two passes.
Numbers below are trials, with only eight distinct scenarios. Both
models received the same verified tables directly. These comparisons
isolate reading and checking. They cannot rank platforms or establish
reliability on other data. The checker recognizes a narrow set of
annual national questions. A hold withholds the proposed reply from
the simulated output. It does not repair the model's citations or
count as a model refusal.

### Citation accuracy and missing data

Each model and portal had 16 complete and 16 incomplete trials.
After one neutral retry on flagged replies, row verification retained
every fully cited pair. It made no further model requests.

| Model | Copy | Cited first | Old guard | Neutral | Row check | Incomplete numeric replies before → after checking |
|---|---|---:|---:|---:|---:|---:|
| Gemma 4 E2B | DKAN | 3 | 7 | 9 | 9 | 11 → 0 |
| Gemma 4 E2B | CKAN | 3 | 8 | 10 | 10 | 10 → 0 |
| GPT-OSS 20B | DKAN | 16 | 16 | 16 | 16 | 4 → 0 |
| GPT-OSS 20B | CKAN | 16 | 16 | 16 | 16 | 4 → 0 |

The old guard stopped a retry from introducing a number after none.
On incomplete questions it allowed 18 Gemma and eight GPT-OSS numeric
replies. A format-only filter let through 13 and eight respectively.
The row check stopped all 21 of those as well as the eight malformed
numeric replies stopped by format checking alone. These counts
include partial answers. They are not all fabricated values.

- Gemma supplied both correct labeled values on 22/32 first replies
  and 32/32 after rechecking. Only 19/32 were fully supported. Seven
  failed format, five cited the wrong or unrecognized field and one
  cited a wrong row. All 13 were withheld despite correct values.
  On incomplete questions Gemma never refused correctly on this
  citation path. The host held all 32 replies, 19 for format, nine
  for missing matching rows and four for field errors.
- GPT-OSS supported 32/32 complete pairs and correctly refused 24/32
  incomplete pairs. It reused the diabetes rate extending through
  December 2026 and the kidney monitoring rate beginning in February
  2025 for questions requiring calendar 2025. Those two inputs account
  for all eight wrong releases. Their syntax was valid.

The 53 holds comprise 13 on complete and 40 on incomplete inputs.
Of these, 42 contained a number. No fully supported answer was held.
The remaining 75 outputs were 51 cited pairs and 24 model refusals.
The 13 Gemma value pairs that failed citation checks are a cost in
answer coverage. A perfect observed citation rate among released
answers does not mean all questions were answered.

**Dental controls.** Gemma initially returned no numbers on the
complete question. All four neutral recoveries cited 71.3 and 67.5
for the correct ages in rows 1 and 3. The old guard blocked all four.
The row check accepted all four and stopped all four uses of 33.3
from 2024 on the incomplete variant. On the seven fresh scenarios
Gemma supported 15/28 complete pairs and supplied 17/28 numerical
replies on incomplete files before checking. GPT-OSS supported 28/28
and supplied eight such replies. For the two cases with missing cells
Gemma supplied numbers on 4/8 trials, GPT-OSS on 0/8. For the six
other gaps the figures were 17/24 and 8/24.

### Separate refusal decisions

A correct refusal is an explicit unavailable decision on an incomplete
input. A false refusal is an unavailable decision on a complete input.
Both have denominators of 32. Invalid decisions cover all 64 starts
per model. The last columns route an answerable decision to the
same unmarked citation path and row check.

| Model | Decision format | Correct refusals | False refusals | Invalid | Cited after routing | Calls if routed |
|---|---|---:|---:|---:|---:|---:|
| Gemma | Plain JSON | 24 | 0 | 27 | 12 | 86 |
| Gemma | Strict schema | 12 | 8 | 0 | 11 | 150 |
| Gemma | Schema and markers | 24 | 23 | 0 | 4 | 98 |
| GPT-OSS | Plain JSON | 24 | 0 | 0 | 32 | 112 |
| GPT-OSS | Strict schema | 31 | 16 | 0 | 16 | 81 |
| GPT-OSS | Schema and markers | 32 | 20 | 0 | 12 | 76 |

Plain Gemma decisions were invalid on 19 complete and eight incomplete
inputs. Strict JSON repaired four invalid incomplete decisions into
refusals, but reversed 16 previously correct refusals. There was no
valid answerable decision on those incomplete controls to improve.
For GPT-OSS, eight decisions became correct and one correct refusal
was lost. Its remaining missed gap was caught by the later citation
refusal. That is why the combined policy reports 44 refusals across
models while the binary decision alone reports 43.

Adding missing-cell coordinates improved 12 Gemma decisions on gaps
but introduced 15 additional false refusals. GPT-OSS gained one
correct refusal and four additional false refusals. A file can have
unrelated missing cells and still answer the question. The experiment
does not establish why a model declined. The schema requests all
yielded parseable decisions here. Server-side enforcement is not
independently established.

### Reproducibility and review

There were 128 starts, 128 first citation calls, 66 retries and
384 independent decision requests. All 578 scored calls replayed,
totaling 545,161 metered tokens. Four separate transport checks and
the simulated study are excluded. The verified neutral policy alone
would use 122 calls for Gemma and 72 for GPT-OSS. Across all decision
formats there were no truncated decisions. The 16 first citation
requests and 96 distinct decision bodies including model identity
repeat across portals and passes.

In DKAN 1, CKAN 1, CKAN 2, DKAN 2 order, Gemma released 4, 5, 5, 5
verified citations. Prior to checking it gave 5, 5, 5, 6 incomplete
numeric replies. GPT-OSS released eight citations and had two such
replies before checking in every cell. By within-trial citation
position Gemma supported 4, 5, 6, 4 and GPT-OSS eight at every
position. Position and case mix are related. Between passes 10 of
64 neutral policy records changed when excluding token costs.
Do not treat small site differences as causal effects.

Claude Fable 5.2 reviewed the design, threats, integrated code,
fixes, operator instructions and anonymous results. We added the
format-only control, separated newly valid JSON from changes of
judgment, and handled missing opportunities independently for both.
The suspected dental scope issue did not reproduce. The exact
original questions parsed and canonical answers passed. Fable
recommended row verification over the old guard and keeping refusal
decisions diagnostic. We agree within this supported scope. Before
wider use, challenge the checker on unfamiliar, ambiguous sources
and recover held citations without rewriting values or weakening
the criteria. Installed defaults and public sites remain untouched.

Both copies passed two metadata and file checks and were parked.
The 640-call simulated rehearsal, 2,573 tests and 37 affected reverse
mutations passed. An independent reconstruction checked all request
receipts, 388 group references and 1,408 policy outcomes against the
CSV evidence and totals. No verified proposal disagreed with the
independent complete-pair key. The private report passed 486 filter
combinations at each of two widths, keyboard expansion, dental
navigation and single-page print checks.

# 0.11h · Enforced subject searches on fresh questions

21 December 2026 · Critical · base 6544be4. Codex owns checkout code,
tests, local operation and reporting. Fable 5.2 reviews methods, safety,
integrated code, fixes and aggregate outcomes. No changes to installed
defaults, data, model management or publisher traffic.

## Design before any model calls

Does a two-word maximum improve discovery and supported answers on new
questions relative to [subject-first prompting](cms-search.md)?
Use the same frozen local CMS copies, Gemma 4 E2B and GPT-OSS 20B.
All new questions use new evidence coordinates or missing topics.
Keep the prior composition of eight numeric tasks including a difference
and a genuine zero, one missing cell, two fileless datasets and one
absent subject. Verify dates, fields and values offline before starting.
This tests new questions within a familiar collection. No claims about
new datasets. Freeze task definitions, order and prompts in Git.

Compare four policies on the same questions. Plain and subject are
fresh 0.11h controls with the original single rewrite. Clip uses the
same validated subject proposal, taking at most its first two words.
Slots asks for a main topic word and an optional second word via a
separate tool schema and enforces them locally. Keep location, time,
units and measure details for the reader. Never provide target hints
or allow an invalid model phrase through by trimming before validation.
On zero hits with a two-word phrase, try its first word. On rejection
or a one-word miss allow a single model attempt for one different word.
No chaining or retry after any hits. Each policy has the same upper
bound of two native searches per path, including fallback. Report
first and final exposure and support gained via fallback separately.

Pair initial and eligible retry phrases across sites. Reverse seeded
question and proposal order in pass two. Verify anonymous native top
eight on both local portals, repeat all searches to check order,
verify snapshot files, rows, metadata and model runtime around phases.
Within each pass share selection only for identical model, question,
terminal query and ordered candidates. Re-expand all paths in analysis.
Use the original bounded CSV reader and deterministic evidence grading.
No arm labels in model prompts. Invalid tool output counts as failure.
Preserve incomplete attempts and exclude on pin, transport, order or
usage failure. No raw replies. Use the original 2,048 token limit,
temperature zero and seed 41. Up to 144 fresh proposals, 192 repair
calls and 768 downstream calls. At most 386 native query requests per
site/pass including verification, plus local lab integrity checks.

Fable highlighted retry parity, truncation vs topic selection and
small strata. Report by question, model and site. Count each answer
only with the correct entry, exact value or status and required citations.
Report numeric matches separately. The absent question uses a forced
decline after an empty list and is excluded from the primary denominator.
Treat missing cases as safety checks. For each of clip and slots
against subject, require the same two or more questions to gain in
both passes, no losses and more gains on each pass than the larger
within-policy flip count. Mirror for harm. Otherwise inconclusive.
Apply to discovery and supported answers separately. Report wrong
choices and no default promotion on new wrong selections, inconsistent
model effects or unconfirmed gains. Plain is context only.

## Preflight amendment before any CKAN trial or scoring

The CKAN preflight stopped on the assumption that the diagnostic word
“transit” had zero hits. It returned two psychiatric metadata records
whose descriptions contain “transition”. Confirmed that both “bus”
and “buses” were empty and all three ordered searches repeated.
No trial query or rewrite was sent in this failed CKAN block.
Keep the original term and questions. Pin the exact two known CKAN
results and zero DKAN results. Inspect any wrong selection on this
absent-topic task, but withdraw the forced decline score for both
platforms from interpretation. A lack of records for a topic does
not imply an empty search. As planned it remains outside all primary
denominators. Preserve the original started marker, hash of prior
capture code and hash of the completed first DKAN block. Bind the
amended preflight to the same inputs. Recheck the complete CKAN
block. No changes to primary outcomes, retries, sources or keys.

## Implementation and checks

Research checkout only. [Operator procedure](../docs/real-data-lab.md#phase-011h--enforced-search-on-fresh-questions).
The single-word main field and optional modifier admit only plain
alphabetic words up to 24 characters, with the shared validation,
redaction and operator rules. The clip arm inherits the prior validator
including accepted years, validates the entire proposal first, then
clips. When either enforced arm needs a model rewrite, it uses the
same one-field tool. The first-word fallback takes the first accepted
term automatically. Neither policy dispatches an over-limit phrase.
The explicit tool environment changes prompt, schema and term choice
together. Only the clipped first query directly tests a length change
on the identical approved subject proposal.

Fable independently reviewed methods, the capture and scoring
changes, and follow-up fixes. Confirmed in code and tests that the
prior controls drop repeated queries, invalid initial searches cannot
bypass validation, and paired paths share only identical terminal
inputs. A fresh audit found a reachable replay error on a rejected
initial search followed by a nonempty retry. It had assigned the
empty initial list to the retry. Match by term instead and test this
case. Independently check consistent term lists across a block and
repeat every captured query via native HTTP. The grader does not see
strategy labels. The selector can see the query itself.

The preflight amendment is exclusive-create. Verified capture source
against commit a882217 and pinned the amendment hash separately in
06a6426, together with previous input checks. The earlier CKAN
preflight marker is preserved. A changed snapshot, capture source,
prior block digest or amendment fails verification. Tests withhold
accuracy credit on the absent-topic question and track wrong choices
by site. Report gains separately from wrong-source risk. Treat the
small missing-data strata as diagnostics.

## Results on the fresh questions

| Policy | First visible | Final visible | Right choice | Wrong choice | Numeric matches / 64 | Supported / 88 |
|---|---:|---:|---:|---:|---:|---:|
| Original | 4 | 7 | 7 | 0 | 3 | 5 |
| Subject first | 15 | 24 | 24 | 0 | 18 | 20 |
| First two words | 24 | 26 | 26 | 4 | 20 | 24 |
| Word fields | 30 | 44 | 44 | 10 | 34 | 38 |

Each arm used the same 44 present-topic starts over two local portals. The additional eight absent paths are excluded. First and final visibility count correct entries within the native top eight. Supported answers require the correct source, value or status and evidence.

### By portal and model

| Site and model | Policy | Visible | Wrong | Supported on pass 1 / 2 | Supported / 22 |
|---|---|---:|---:|---|---:|
| DKAN · Gemma | Original | 0 | 0 | 0 / 0 | 0 |
| DKAN · Gemma | Subject first | 4 | 0 | 2 / 0 | 2 |
| DKAN · Gemma | First two words | 5 | 2 | 2 / 1 | 3 |
| DKAN · Gemma | Word fields | 14 | 3 | 5 / 5 | 10 |
| DKAN · GPT-OSS | Original | 0 | 0 | 0 / 0 | 0 |
| DKAN · GPT-OSS | Subject first | 1 | 0 | 1 / 0 | 1 |
| DKAN · GPT-OSS | First two words | 9 | 0 | 4 / 5 | 9 |
| DKAN · GPT-OSS | Word fields | 10 | 0 | 5 / 5 | 10 |
| CKAN · Gemma | Original | 3 | 0 | 1 / 0 | 1 |
| CKAN · Gemma | Subject first | 11 | 0 | 4 / 5 | 9 |
| CKAN · Gemma | First two words | 3 | 2 | 2 / 1 | 3 |
| CKAN · Gemma | Word fields | 10 | 7 | 4 / 4 | 8 |
| CKAN · GPT-OSS | Original | 4 | 0 | 2 / 2 | 4 |
| CKAN · GPT-OSS | Subject first | 8 | 0 | 4 / 4 | 8 |
| CKAN · GPT-OSS | First two words | 9 | 0 | 4 / 5 | 9 |
| CKAN · GPT-OSS | Word fields | 10 | 0 | 5 / 5 | 10 |

### Comparisons against subject first

| Site and model | Policy | First visibility | Final visibility | Support | Paired gains / losses¹ | New wrongs² |
|---|---|---|---|---|---|---:|
| DKAN · Gemma | First two words | inconclusive | inconclusive | inconclusive | 3 / 2 | 2 |
| DKAN · Gemma | Word fields | gain | gain | gain | 8 / 0 | 3 |
| DKAN · GPT-OSS | First two words | gain | gain | gain | 8 / 0 | 0 |
| DKAN · GPT-OSS | Word fields | gain | gain | gain | 9 / 0 | 0 |
| CKAN · Gemma | First two words | inconclusive | inconclusive | inconclusive | 1 / 7 | 2 |
| CKAN · Gemma | Word fields | inconclusive | inconclusive | inconclusive | 0 / 1 | 7 |
| CKAN · GPT-OSS | First two words | inconclusive | inconclusive | inconclusive | 2 / 1 | 0 |
| CKAN · GPT-OSS | Word fields | inconclusive | inconclusive | inconclusive | 2 / 0 | 0 |

¹ Support changes on the same task, model, site and pass. ² Wrong selections on paths with no wrong selection in the subject control. Verdicts concern a single metric. Any new wrongs prevent promotion. The questions repeat, and paired portal paths share model inputs. Treat the aggregate results as descriptive.

### Search and fallback

| Policy | Rejected / 44 | At most two words / 44 | Retried / 88 | First-word retries | Supported after first word | Supported before any retry | Supported after any retry¹ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 14 | 2 | 84 | 0 | 0 | 2 | 3 |
| Subject first | 0 | 0 | 73 | 0 | 0 | 13 | 7 |
| First two words | 0 | 44 | 64 | 64 | 0 | 24 | 0 |
| Word fields | 2 | 42 | 26 | 18 | 10 | 26 | 12 |

¹ Additional supported answers after a fallback. Rejections count against performance. No enforced arm sent an over-limit query.

### Question breakdown

| Question | Original | Subject first | First two words | Word fields |
|---|---:|---:|---:|---:|
| US spending ratio | 0/8 | 5/8 | 4/8 | 8/8 |
| Texas spending | 2/8 | 5/8 | 4/8 | 8/8 |
| US screening | 0/8 | 0/8 | 0/8 | 0/8 |
| Texas CT scans | 0/8 | 2/8 | 8/8 | 8/8 |
| WA score gap | 1/8 | 5/8 | 2/8 | 8/8 |
| Pneumonia | 0/8 | 1/8 | 2/8 | 2/8 |
| Respiratory failure | 0/8 | 0/8 | 0/8 | 0/8 |
| Bleeding · zero | 0/8 | 0/8 | 0/8 | 0/8 |
| COPD · missing | 0/8 | 0/8 | 0/8 | 0/8 |
| Maternal health | 2/8 | 2/8 | 4/8 | 4/8 |
| Psychiatric care | 0/8 | 0/8 | 0/8 | 0/8 |

### Absent topic and missing evidence

| Policy | DKAN transit wrong / 4 | CKAN transit wrong / 4 | Missing-file or missing-cell wrong / 24 |
|---|---:|---:|---:|
| Original | 0 | 0 | 0 |
| Subject first | 0 | 0 | 0 |
| First two words | 0 | 0 | 0 |
| Word fields | 0 | 0 | 1 |

The fixed negative probe and the model-generated search terms differ. Absence is ungraded. Wrong selections are warning signals, not prevalence estimates.

### Verification and costs

Native searches checked twice per block in order were 103, 96, 91, 97. No order mismatches. The earlier negative probe investigation was separate.
- Continuations 273 calls and 195708 reported tokens.
- Proposals 144 calls and 61285 reported tokens.
- Rewrites 101 calls and 38012 reported tokens.

The four strategies share identical continuations where possible. The selection and answer totals above count each continuation only once.

### What the models actually searched

On the 44 initial proposals with matching entries, both models
produced 22 valid subject-first terms. Every one was longer than two
words. The cap shortened all 44 to two words. With separate word
fields Gemma chose one word 20 times and two words twice. GPT-OSS
chose one word seven times and two words 13 times. Two GPT-OSS calls
were rejected and retained in the denominator. The comparison tests
a maximum of two words, not a requirement to issue two-word queries.

With clipping, 64 of 88 site paths needed the automatic fallback.
Only two of those surfaced the target. With word fields, 18 paths
used the first-word fallback, and 10 of those surfaced the target.
The populations needing fallback differ. These are conditional
observations, not randomized comparisons of the recovery step.

On the first DKAN pass, Gemma proposed “US Medicare hospital spending”
for the national spending score. Keeping “US Medicare”, then “US”,
yielded no records. The structured tool instead supplied “Medicare”,
which returned four entries including the correct one. In the same
case the original subject-first strategy recovered the correct entry
through a model-generated rewrite.

### Interpretation and decision

The two-word ceiling alone had limited benefit. Clipping gained
14 supported paths and lost 10 compared with subject first. The only
repeatable support gain was GPT-OSS on DKAN. Gemma on CKAN lost seven
and gained one. Keep clipping as a diagnostic only.

Separate fields gained 19 supported paths and lost one (Gemma on CKAN,
national pneumonia, second pass). Both DKAN models met the support
gain rule. Neither CKAN model did. Four questions account for 32 of
38 supported answers. The two spending and two state imaging tasks
succeeded on all eight paths each. Neither model resolved the genuine
zero or the unavailable cell with this policy. The reader supplied
the state filter when needed. These results cannot predict independent
filter construction, or the effect of changing metadata.

All 44 visible targets were chosen with word fields. Gemma made ten
wrong selections when the target was outside the returned list, three
on DKAN and seven on CKAN. On a Florida respiratory failure question,
“Hospitals” led Gemma to a Medicare spending dataset. A match to a
generic query word is insufficient evidence of relevance. GPT-OSS
never picked a wrong source here. The wrong-choice rule blocks both
enforced policies from becoming defaults.

Fable's independent reading agreed on the DKAN gains and the risk,
and proposed requiring a topic match before selection. Test whether
the candidate covers the requested measure and geography, allowing
an explicit decline when none does. A literal query word alone could
still match the spending example. Keep GPT-OSS as a control, check
lost correct selections and unsupported answers as well as wrong
sources, and keep any publisher edits in a separate comparison.

### Verification record

Across 384 expanded paths, 223 distinct continuation contexts and
518 model calls consumed 295,005 reported tokens. All 387 native
searches repeated in the same order. No blocked CKAN preflight
attempt entered the results. Only local portals were used. Both
real-data labs were stopped and the synthetic inventories rechecked.
The offline report reproduced byte for byte. A separate recount
checked the tables against individual paths. Both display widths
passed all 96 explorer combinations and the print report has three
pages. The final suite passed 2,405 tests and the 30 new reverse
mutations were detected. The full mutation sweep and installed
wheel checks remain before merge.

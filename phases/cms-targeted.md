# 0.11h · Explicit outcomes and targeted fallback

21 December 2026 · Critical · base 346ac72. Codex owns the checkout,
private receipts and local trials. Fable 5.2 reviews. Extend the
[previous test](cms-outcomes.md). No publisher traffic or installed
changes. Keep original lab and indexed copies unchanged.

## Protocol before choosing the questions

The exploratory exception may retain valid sparse records. Explicit
outcome fallback may recover evidence after a conflicting source.
Keep the indexed local catalogue, original scope check, one malformed
repair, verified first route and bounded reader. Freeze the exception
and fallback vocabulary before writing questions. Compare five arms.

1. Outcome conflict check from the last study.
2. Outcome and geographic level checks without topic overlap.
3. Full earlier combination including weak overlap.
4. Refined combination allowing one explicitly shared outcome to
   override weak overlap alone.
5. Refined plus targeted fallback. Replace the existing alternate
   on a rejected first proposal with an explicit outcome conflict,
   even if the model already rejected it. Use the question alone
   for the replacement word. No additional search beyond two. If
   the initial term is absent or the same word, keep existing routing.
   Count missing, duplicate and identical alternatives separately.

Primary recovery contrast is 5 versus 4 over all native graded tasks.
The planned safeguard check compares 4 with 3 for restored answers
and 4 with 1 for new errors or lost correct choices. Use arm 2 to
separate geographic and lexical effects. Other contrasts descriptive.
Break out changed retries, model versus rule rejection, repeat wrong
proposals, recoveries, losses, and calls. Two fresh reversed passes
per model and site. Require the same two or more task IDs to improve
in both passes, no losses and each pass above the larger within-arm
outcome flip count for that metric. Mirror for harm, otherwise
inconclusive. Also report initial proposal variation. No default
change with new wrong uses, lost correct selections or lost support.
Do not interpret repeated or shared decisions as independent trials.

Freeze 30 graded fresh tasks and two absent controls before inference.
Include outcome contrasts, real zeros, missing cells, fileless
entries and unfamiliar state, field and measure combinations. Retain
every graded start including invalid replies. Verify all numeric and
missing cells independently. Require exact source, result or status
and citations, with state filtering supplied. Track absent wrong uses
separately without awarding credit for a failed start. Vocabulary
and fileless sources may recur. The native collection aggregates
procedures on common cards. Use independent synthetic probes with
the same outcome on different procedures, matching sources, wrong
levels and sparse family descriptions. Do not imply that these
diagnostics measure native search, or that a sparse description
proves availability of a specific procedure.

Use the same pinned Gemma 4 E2B and GPT-OSS 20B on loopback. Up to
256 proposal calls. Precompute broad alternates as before. Reuse
terms across sites per task, model and pass. Freeze capture and
scoring before inspecting terms. Repeat each native lookup in reverse
order within each block, at most 133 distinct terms per block. Verify
catalogue and files before and after. Stop study copies in finally.
At most 768 native contexts, each with one selection, verification,
eligible repair and accepted answer. Separate diagnostic of eight
questions with four cards each, shuffled then reversed, two models,
at most 128 checks with one eligible repair each. Within task, site,
model and pass share identical model inputs only. Exclusive normalized
receipts, no raw replies. Stop on inconsistent pins, transport,
ordering or incomplete execution. Never selectively rerun or exclude
a failing arm.

Fable recommended a primary contrast, vocabulary freeze and separating
rejected proposals by cause. Adopted these. Preserve the repeated
effect rule and separate control reporting to maintain comparability.
The portal cannot test every same-outcome wrong-procedure combination.

## Implementation and review

Codex froze the protocol and policy at `39b3b27`, the tasks at
`f057b9d`, capture and inference at `82d1be6`, and the report at
`1713229`. [Operator instructions](../docs/real-data-lab.md#explicit-matches-and-targeted-retries)
cover offline checks and the private lab. The report is a separate
analysis of the sealed decisions. Use the matching report revision.

Fable 5.2 reviewed the plan, implementation and audit boundaries.
The following checks resolve the material questions from review.

- A missing initial term can leave one usable alternate. The trial
  and report tests exercise this route separately from genuine retries.
  The report requires the recorded term to be in the captured orders.
- Case folding affects duplicate detection. Capture retains exact
  query spelling, including EDAC. The selection context distinguishes
  the ordered results and query. Verification uses only the question
  context, prompt, title and description. A repeated card can reuse the
  same decision in one context. Unrelated cards cannot share it.
- Explicit agreement requires exactly one recognized requested family.
  A conflict requires disjoint families, so agreement cannot override
  that conflict. It also cannot overrule a geographic mismatch or a
  refusal. The synthetic panel tests whether the verifier still
  accepts the wrong procedure.
- A concern that changing the task module could leave the pin intact
  did not reproduce. `cms_targeted.pins()` includes its own file.
  This is an integrity check for a trusted local research archive.
  Neither the code nor the receipts are an authenticated publication.

## Results on the indexed local replicas

Across 21 catalogue entries with six local files, DKAN and CKAN each
returned stable rankings for 70 terms in pass one and 69 in pass two
on the repeated lookups. Both copies passed content checks and stopped.
Each model attempted 30 graded questions and two absent controls twice
on each portal. The controls had zero wrong uses in all strategies.
Each site had six graded alternate-only starts per strategy. A valid
alternate in this situation was the first actual search.

### Supported answers per 60 graded starts

| Site and model | Outcome | + Geography | Full | Refined | Targeted | Refined to targeted by pass |
|---|---:|---:|---:|---:|---:|---|
| DKAN Gemma | 21 | 21 | 21 | 21 | 21 | 11 → 11, 10 → 10 |
| DKAN GPT-OSS | 40 | 40 | 36 | 40 | 48 | 20 → 24, 20 → 24 |
| CKAN Gemma | 21 | 21 | 21 | 21 | 21 | 11 → 11, 10 → 10 |
| CKAN GPT-OSS | 33 | 33 | 27 | 33 | 37 | 17 → 19, 16 → 18 |

The main test passed for GPT-OSS on both sites. The same four DKAN
questions improved in both passes with zero within-strategy flips.
The same two CKAN questions improved in both passes with one flip
within each strategy. CKAN just cleared the threshold. Gemma had one
flip on each portal under each strategy and no supported gains.
No strategy change from refined to targeted lost a correct source or
supported answer or introduced a wrong selection. The results are
paired observations with repeated subjects. They do not estimate a
population success rate.

Every gain involved reporting a missing file in the snapshot. Across
both models, support for these 48 starts per portal went from 6 to 14
on DKAN and 14 to 18 on CKAN. All five strategies tied for numeric
support at 34/40 and 28/40 respectively, including 8/8 and 6/8 real
zeros. Unavailable cells stayed at 21/32 and 12/32. A missing local
file says nothing about availability at the original publisher.

### What changed at retry

| Site and model | Changed | Model already declined / blocked by rule | Target visible | Repeated wrong proposal | Right sources overall | Extra model steps | First proposal varied / 30 |
|---|---:|---:|---|---|---|---:|---:|
| DKAN Gemma | 9 | 6 / 3 | 2 → 9 | 5 → 0 | 29 → 34 | 9 | 6 |
| DKAN GPT-OSS | 12 | 12 / 0 | 0 → 12 | 12 → 0 | 42 → 50 | 8 | 1 |
| CKAN Gemma | 9 | 6 / 3 | 9 → 9 | 2 → 0 | 39 → 41 | 0 | 8 |
| CKAN GPT-OSS | 8 | 8 / 0 | 8 → 8 | 8 → 0 | 33 → 37 | 4 | 0 |

All 38 changes replaced an existing alternate. No missing, identical
or duplicate substitutions occurred. The other 202 graded starts were
ineligible. Both strategies used 201 searches on DKAN and 195 on CKAN.
Visibility and repeated wrong proposals cover changed retries only.
A repeated proposal can be blocked before reading. No wrong use
occurred among changed cases in either arm. The 21 additional model
steps count logical selection, verification, repair and answer work
before sharing and exclude keyword generation. The two passes varied
in first attempted proposal on 15 of 120 question/model/site pairs.

For the Louisiana joint replacement question, GPT-OSS proposed a
complications source after searching for `hip knee`. Retrying with
`hip` produced the same wrong proposal. Searching for `readmissions`
reached the expected state entry on both sites in both passes.
The DKAN search brought the target into view. CKAN already had
the target in the list and its rank changed from fourth to second.

### Verification and remaining failures

- The explicit match exception restored four DKAN and six CKAN
  GPT-OSS answers relative to full checks, clearing the repeated gain
  rule for both. It also restored two and four Gemma source choices
  respectively without recovering support. Compared with outcome
  alone, refined lost no correct choices or support and added no
  wrong uses. Outcome with geography matched its native totals.
- In the synthetic panel all strategies accepted 32/32 correct cards
  and 0/32 explicit wrong procedures. Two Gemma decisions on wrong
  procedures were unresolved. Geography blocked all ten Gemma
  wrong-level accepts. GPT-OSS accepted none. Full checks accepted
  10/32 unspecified procedures and refined accepted 18/32, as did
  outcome with geography. These incomplete descriptions are ungraded.
  The panel cannot establish safety on arbitrary descriptions.
- With the targeted retry Gemma chose the right missing-file source
  11 times on DKAN and 18 on CKAN. All 29 replies met the general
  format. In 25 the required status or empty value was incorrect.
  The other four failed the empty field or row requirement. GPT-OSS
  supported all 32 of its corresponding correct selections. Grades
  preserve these distinctions but cannot reconstruct the precise
  text of discarded replies.
- Each strategy had the same four DKAN wrong uses and zero on CKAN.
  Both models twice accepted national colonoscopy follow-up for a
  question about unplanned visits after colonoscopy. The intended
  national visits entry was absent from the attempted DKAN result
  lists and present on CKAN. Follow-up did not trigger the explicit
  disjoint outcome rule. The evidence supports a search and
  verification gap. It does not isolate the underlying index cause.

### Independent interpretation and next step

Fable 5.2 independently interpreted the reviewed aggregate counts.
We agree the repeatable improvement is specific to GPT-OSS and
missing-file reporting. Fable prioritized inspecting the failure
traces before gathering more data. The two audits above address
that recommendation. Keep outcome plus geography as the simpler
research comparator. The exception offers no additional native
support over that comparator. Neither handles vague descriptions
reliably. A targeted retry with the simpler comparator has yet to be
tested directly. Preserve an explicit uncertainty check for vague
procedure matches, repeat with more CKAN cases and distinguish
reader-provided file status from the model's own answer. Keep
installed behavior unchanged and the public pilot deferred.

### Validation

The study used 1,139 local calls and 986,613 reported tokens. These
include 193 initial and alternate term generations, 798 downstream
portal calls and 148 synthetic checks including repairs. Offline replay
matched all 1,280 native paths and 640 diagnostic decisions. A separate
local audit reconstructed routing and checked grades and counts from
normalized receipts. Its report matched the research command.
The offline explorer passed 216 filter combinations at each of two
widths, keyboard activation and panel navigation with reduced motion.
The print check produced three pages.

The isolated test suite initially exposed a dependency on a private
model pin in the test for task code changes. Stub only the preceding
study pin for that test. Two reverse mutations then exposed overlapping
test failures. Added a ranking edit that preserves the chosen result
and false right-source credit on a row with no citations. Both targeted
reversals failed as expected. These are test changes only.
The integrated suite passed 2,460 tests and the final isolated
baseline and all 42 affected reverse mutations passed. A full
mutation sweep and installed wheel acceptance remain pre-merge work.

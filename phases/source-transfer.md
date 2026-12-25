# Recovery across subjects and stable search windows

21 December 2026 · Critical · base e2939c4. Codex owns checkout
implementation, read-only local runs, analysis and reporting. Fable
5.2 independently reviews scope, threats, integration and results.
No original edits or installation changes.

## Ranking diagnostic

Compare default results for procurement, payments, contracts,
amendments and inspections on both portals at five and eight,
first and second pages, then reverse order. Check exact order,
missing IDs, prefix agreement and overlap. Separately on local
DKAN run equivalent Drupal Search API reads with relevance only
and then relevance plus ascending nid. Compare actual API order,
scores, ties, and rank preservation. Test a public ascending
nid-only order separately. Never treat field-only order as a
relevance-preserving fix. Keep default eight for all scored trials.

## Transfer test

Use all 13 additional pinned datasets on both local portals that
were not targets of verified-recovery. Two more payments (Cedar,
Maple), all four contract and all four annual amendment tables
(Cedar, Maple, Birch, Willow) and the three inspection editions
(fiscal years 2023 to 2025). These existing fixtures may have
appeared elsewhere. This is new to the recovery task, not training
holdout. Retain the prior eight payment offices as a separate
control. Keep each scope and model visible.

Two questions per additional table, one direct and one paraphrase.
One prior transfer question per control. Ask for counts of rows in
the intended scope. Gemma 4 E2B and GPT-OSS 20B each generate
one plain first query per task. Allow letters and the three
standalone fixture years only. At most eight terms, no syntax,
operators or marked secrets. Use the previous model runtime,
limits and safety boundaries. Same initial choice across arms
and both passes. On empty valid searches only compare the old
singular-then-free policy with a single deterministic simplification
using the requested office and normalized subject word, or fiscal
year and subject for inspections. The question supplies the scope.
Do not use portal IDs, titles or expected answers in the rewrite.
New policy is application assistance. No chaining. Keep invalid
and unchanged actions visible.

Compare all eight unchanged cards against verification before
selection. Check public metadata for subject, office or fiscal
year, unit, currency or time scope as applicable. Require unique
match and recheck before delivering the count. Keep independent
ID and verified record scoring. Count wrong choices, valid supported
JSON, abstentions, false blocks, visible targets and costs. Confirm
all rows via pinned digests. Separately replay paired public cards
with accurate paraphrases, real same-subject distractors, duplicate
claims and misleading or contradictory scope. No changes to live
metadata. Never infer publisher trust from text. Distinguish this
synthetic challenge from native results.

Counterbalance model continuations within matched cases, reverse
on pass two. Reuse identical input within a case and pass only.
Repeat native captures and verify shared ordered results. No
substitute for incomplete starts, provider failure or drift.
Report pooled counts only with each site and model visible and keep
question versions separate. A gain requires the same cases improving
for at least two different datasets on both passes, no losses, and
more gains than the maximum within-arm repeat flips each time.
Mirror for harm, otherwise inconclusive. Withhold adoption on new
wrong reads or blocked supported answers. No production guidance
from repeated synthetic questions alone.

## Frozen questions

```python
PAYMENTS = ("How many individual payment transactions did {} make across all currencies?",
            "Across all currencies, how many outgoing transfers did {} make, counting each payment once?")
CONTRACTS = ("How many contracts did {} award through the end of 2025, counting all currencies?",
             "Across currencies, how many agreements had {} awarded by the close of calendar 2025?")
AMENDMENTS = ("How many amendments did {} sign in calendar 2025, including those later cancelled?",
              "Count all signed revisions for {} during 2025, even if subsequently withdrawn. How many were there?")
INSPECTIONS = ("How many rows are in the facility inspections file for fiscal year {}?",
               "How many records are in the fiscal {} file about visits to regulated facilities?")
```

Controls use payment question two. For each empty search compare
the constrained retrieval to a same-topic query with a deliberately
different office (next in a fixed cyclic order) or fiscal year.
This is a retrieval-only negative control. Do not send its results
as an answer source. Check full identities even when counts match.

### Fable review and confirmation boundary

The study designer has seen the public synthetic metadata templates.
These are new targets for this comparison, not a blind metadata test.
Use a separate Fable session to author held-out English variants and
misleading cards without the verifier. Freeze the check before reading
them. Include absent and duplicate sources, wrong year, unit and
currency. Score these separately without training on failures.
Use observed title and description only. Verify the inspection file
subject and edition for a physical record count. The rewrite maps the
business task to payments, contracts, amendments or inspections. No
claim of learning those terms from the site. Keep first results when
nonempty. Pin all four policy combinations for each model and site.
Bound to 136 independent starts, at most 272 old retry model calls
and up to four reader continuations per task/pass of two calls each.
Use staged offline card comparisons as a separate diagnostic.

### Separate refinement

The first independent synthetic set exposed three false blocks.
Keep the frozen policy for all primary native comparisons. Separately
evaluate an opt-in revision covering compound amendment titles,
unit variants and stronger contradiction checks. Freeze before
opening fresh Maple and FY2023 examples. Compare both versions on
the new independent set without further tuning. Assess duplicate
and absent matches in offline candidate sets with real distractors.
These are verifier tests. The model study uses native site text.

### Supplemental source-choice test · separately planned after native results

Native searches rarely put the intended source below first place.
Test whether filtering prevents wrong reads when the intended choice
is missing, and costs supported answers when present. Use every new
scope on both sites with both models, paraphrase only. Read and verify
the same native inventory and pinned counts before and after. Build
offline lists of all the new same-subject cards, ordered cyclically
after the requested scope, target last. Compare the same list with
the target removed. Reverse presentation order on a second pass,
putting target first when present. Hold the generic subject query
fixed. This simulates candidate sets, without claiming native order,
model search, or prevalence of absent targets. No edits or new search
terms sent to the portals. Prior negative-control results stay excluded.

Use the unchanged primary verifier and compare all cards against its
unique choice before each read. Use fresh continuations per distinct
display within a matched case and pass. Alternate policy order across
cases and reverse on repetition. Abort on drift or incomplete evidence.
52 questions × present and absent × two passes × two policies, at most
832 model calls. Apply the original paired criterion to reductions
in wrong selections when absent, and supported answers when present.
Report any collisions, regressions and abstentions separately and
keep this evidence separate from all native counts.

Fable preflight clarification. Wrong means any selected ID different
from the pinned catalogue ID, independently of the filter. No selection
means no wrong read and no supported answer. Split withheld displays
from model abstentions. Zero tolerance for new wrong selections or
lost supported answers. Score once per question and pass. Order and
pass coincide, so report both without attributing differences to order.

## Results · local synthetic sites, 21 December

One first query per case and two matched passes. A supported
answer required a chosen ID matching the pinned dataset, receipt of
the verified count, numerical accuracy and strict JSON. The 13
datasets were new to this recovery study. Each model saw two
wordings per dataset and site. These are staged row counts. The
reader received native titles and descriptions and then the count
for the selected source. It did not independently compute counts
from files.

| Portal and model | First | Previous retry | Constrained retry | Valid empty starts |
|---|---:|---:|---:|---:|
| DKAN · Gemma 4 E2B | 14/26 | 19/26 | 26/26 | 12 |
| DKAN · GPT-OSS 20B | 11/26 | 13/26 | 26/26 | 15 |
| CKAN · Gemma 4 E2B | 22/26 | 24/26 | 26/26 | 4 |
| CKAN · GPT-OSS 20B | 20/26 | 20/26 | 22/26 | 2 |

Both passes gave these totals with and without filtering. All
33 empty valid searches recovered under the templated retry.
Nine recovered under the previous policy. On each pass that policy
used four singularizations, 15 different valid model rewrites,
11 unchanged queries and three invalid rewrites. The negative
control found the requested source 0/33 times. The four invalid
first queries concerned CKAN contracts with GPT-OSS, two per
wording. No retry was allowed. The exact rejected text was not
retained. No wrong selections, coincidental answers or false
blocks occurred on native responses. Under constrained recovery,
63 of 100 nonempty displays contained one card, and only two
targets ranked below first. This severely limits the evidence
for source verification.

| Wording | Previous pass 1 / 2 | Constrained pass 1 / 2 |
|---|---:|---:|
| Direct across all subjects | 50 / 50 of 52 | 50 / 50 of 52 |
| Payment paraphrase | 2 / 2 of 8 | 8 / 8 of 8 |
| Contract paraphrase | 6 / 7 of 16 | 14 / 14 of 16 |
| Amendment paraphrase | 12 / 11 of 16 | 16 / 16 of 16 |
| Inspection paraphrase | 6 / 6 of 12 | 12 / 12 of 12 |

Seven of 32 new comparisons met the gain rule. All were
paraphrases. DKAN gains were Gemma on contracts and inspections
and GPT-OSS on all four subjects. CKAN had a GPT-OSS payment gain.
The other 25 were inconclusive. No supported answer was lost.
All 32 verification contrasts per recovery policy were inconclusive.
These tiny comparisons include two to four datasets apiece. The
two passes reuse the initial search, so neither the two passes
nor the four policies count as independent replication.

The eight prior payment offices are separate. All 32 first
searches were empty. Gemma's previous policy recovered 5/8 on
DKAN both times and 5 then 6 on CKAN. GPT-OSS recovered none on
either site. Constrained recovery answered 8/8 in each combination
on both passes. All four met the gain rule. No placebo hit.

### Integrity and cost

On each site both snapshots matched, including 53 catalogue
entries and 31 verified tables. The 170 distinct site and query
pairs in each pass gave identical ordered results on repeats
within the study. The second pass reversed case order. Same query
and ordered display shared a continuation inside one matched case
only. Search captures were cached per portal and exact query per
pass. The model driver made 136 starting calls, 122 retry calls
and 808 reader calls. Total usage was 371,305 input and output
tokens across these calls. All usage was available.

For the new cohort per pass, previous unfiltered recovery cost
130 logical searches, 285 model calls and 116,712 then 117,018
tokens. The constrained equivalent cost 133 searches, 304 calls
and 119,963 then 119,989 tokens. More successes meant more read
and answer calls. Constrained filtering reduced this to 108,210
then 108,234 tokens at the same call count. These are costs to
run each policy separately. Do not sum them as actual usage.

The [compact outcomes](source-transfer.csv) and [offline replay](../docs/catalogue-eight.md#source-transfer-and-recovery-across-subjects)
reproduce the comparisons. Raw responses, per-site captures and
private drivers stay local.

### Verification and order

Both rules accepted all 13 original descriptions. In the
[first challenge](source-transfer-cards.json), accepted accurate
cards rose from 5/8 to 8/8 after refinement. This is development
evidence. On [fresh cards](source-transfer-confirmation.json) they
rose only from 5/8 to 6/8. The revised rule missed “whatever the
currency” and “cancelled afterwards remain listed”. Neither
accepted any of the eight misleading cards in either set.
Duplicate and absent matches were withheld. In an additional
same-office check both rules chose the intended subject in all
ten eligible groups. These are synthetic eligibility checks,
separate from model performance. Both rules yielded the same
native displays for all scored cases.

The [ranking diagnostic](../docs/dkan-search-order.md) confirmed
a ten-way top tie for DKAN procurement. Two repeated IDs crossed
the first two pages at both five and eight. The local relevance
plus ascending nid probe preserved descending scores with no
overlap or prefix disagreement across all five terms. No site or
installed setting was changed. A field sort alone drops relevance.
All scored native searches retained default order and size eight.

### Independent review and boundaries

Fable 5.2 challenged the design, authored separate synthetic cards,
reviewed the implementation and assessed the aggregate evidence.
The questions and confirmation rule were frozen in f1416e9 and
e377736 before reading their respective outcomes. The supplemental
protocol and zero-loss clarification were committed before its runs.
The first independent analysis called wording 1 direct. The frozen
question tuples and a separate review confirmed it is the second,
paraphrased wording. No direct gain claim survives this check.

The review identified a reachable false match. “One row per
amendment signed in calendar 2025, retained, excluding cancelled”
passed both frozen checks. A post-study veto now blocks that wording
and related verbs. See `test_post_study_veto`. Replaying all
candidate displays and challenge examples found no scored change.
It remains a conservative English heuristic. An exclusion expressed
as “apart from” can slip through, and harmless qualifications can
be rejected. Different editions, date formats, unit conventions
and claims contradicted by the file need independent testing.

The verifier intentionally offers at most one source. Rechecking
the same metadata before delivery is a consistency check, with
no independent corroboration. The release check is exercised with
a changed classification in `test_delivery`. Identity and count
come from separate pins. A missing target count invalidates the
fixture. A wrong source with a coincidental count never earns
support. Native ranks are computed on original results, separately
from positions shown to a filtered reader. The revised verifier
remains offline. Authorization covers the named local sites only.

### Supplemental results · constructed candidate lists

Both snapshots matched. Across the 13 paraphrased questions per
model and portal the primary filter withheld every missing source.
Here are the wrong selections without verification. An abstention
means no valid selection, regardless of intent.

| Portal and model | Target absent, first pass | Target absent, reversed | Coincidentally correct numbers each pass |
|---|---:|---:|---:|
| DKAN Gemma | 13 | 13 | 3 |
| DKAN GPT-OSS | 5 | 6 | 1 |
| CKAN Gemma | 13 | 13 | 3 |
| CKAN GPT-OSS | 5 | 5 | 1 |

In each pass eight wrong selections still produced the requested
number. For Cedar payments, only Maple was shown. Both datasets
had seven rows. Both models returned seven on both sites in both
passes. With the right source available both policies earned 52/52
on each pass. No losses. With it absent the primary filter blocked
52/52 on each pass, preventing 36 then 37 wrong choices. The
remaining 16 then 15 cases had no valid selection without filtering.
Eleven of 16 comparisons met the reduction rule. Five were
inconclusive. All 16 present-source contrasts were inconclusive.

Fable independently confirmed the findings and limitations. These
lists test application behavior under controlled source omission.
They say nothing about how often this happens on either portal.
Pass and order vary together. Withholding prevents a read and
cannot recover an answer. The 593 calls were 416 with the target
present and 104 selections plus 73 answer calls with it missing.
Blocked displays use zero model calls. Usage was 219,279 tokens.
See [per-case flags](source-transfer-control.csv).

### Validation and decision

2,355 tests passed, including 29 focused checks. All 107 targeted
reverse mutations were caught. Three initially surviving changes
to office, subject and unit requirements now have isolated tests.
The independent readout and fresh audit are scoped to lab behavior.
Offline replay reproduced the seven new and four control gains.
Local HTML, narrow layout and a two-page PDF were checked in
Chrome. Full mutation and installed wheel checks remain pre-merge
work. No change to installed tools, portal configuration or data.

Keep constrained retrieval experimental and require source identity
for grading. Next measure invalid-query recovery without relaxing
validation. Include harder cases where valid metadata has different
wording or an apparently valid label points to an incompatible file.
Avoid automatic deployment of the English filter or portal edits.

### Later correction to mutation evidence

The initial shortcut skipped the passing-copy baseline. Two fixture
files were absent in the temporary test tree. The [next phase](query-correction.md)
restored them and found 106 of 107 reversals caught. A regression
test now checks the original exclusion rule independently of the
post-study veto. All 107 then failed as intended from passing copies.
This affects test evidence only. The recorded trials are unchanged.

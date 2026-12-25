# 0.11h · Availability notices and targeted warnings

21 December 2026 · Critical · base 4d2953b · Codex owns the checkout,
private receipts and local inference. Fable 5.2 reviews. Extend the
[status study](cms-status-scope.md). No public access, portal writes,
new dependencies or installed behavior changes.

## Frozen design before new cases or trials

**Availability.** Recheck the original archive and local files.
Replay the 256 saved Rescue starts once, without new answer calls.
Keep the correct-source requirement for each graded result. Compare
unchanged full, status only, full with a labeled field-only correction,
and a reader notice in place of a missing-file reply. The reader sees
the selected record and its verified local evidence only. The
correction can remove a nonempty field only on a well-formed no_file
reply with an empty value and row list on a verified fileless record.
Apply before grading, keep raw model credit unchanged. The reader
cannot infer that a publisher lacks a distribution. A failed read is
an error. A present file is not a cell-level answer. Retain original
answers for present files. Audit unavailable cells and true zeros only
against the frozen matched benchmark cells, outside model inputs.
Simulate read failures separately. Report evidence provenance and
denominators including unselected and wrong records.

**Source choice.** Test a second choice with a reason versus an
equally budgeted neutral second choice on flagged starts. Only the
question and proposed title and description may trigger warnings.
Freeze vocabulary, instruction and grading before new examples.
No access to answer, target identifier, source position or file
presence for the trigger. Include the same candidate text and current
number for both arms. No new search. Keep, switch or decline once.
On malformed output retain the original, count invalid outcomes and
also score with invalid as failure. No model-credit claim for a
reader notice, adjusted answer, warning or changed selection.

Recheck previously accepted Broad and Rescue choices from the same
30 graded questions and two absent controls in each reversed pass by
site and model. Preserve native rank and shared identical inputs.
Report separately. The known failures informed the rules, so results
are descriptive. Rescue is primary, Broad a stress test with more
prior errors. Count unflagged failures and unnecessary flags. Take
one neutral reconsideration on up to four nonflagged accepted cases
per site, model, pass and route in fixed shuffled order. Keep these
diagnostics out of the deployed policy totals.

**Local challenge.** After the freeze author 20 new synthetic
questions and small catalogues. Eight start on a wrong source with a
correct alternative. Four lack any correct candidate. Eight have a
correct initial choice including four near misses. Include new
procedures, competing outcomes, specialized and unrestricted
populations, and mixed coverage. These are assigned initial choices,
not retrieval results. Shuffle order deterministically and reverse
on pass two. Run neutral on every case, additionally run warnings
only on triggers. The same author knows the rules, so this tests
behavior on designed cases only. No unfamiliar real collection
is available here.

Compare no change, neutral and warning. On targeted policies leave
unflagged cases untouched. A decline earns a correct decision only
when no target exists in the candidate list. Track target visible,
correct recovery, wrong use avoided, new wrong use, loss of a correct
source and explicit declines separately. Primary effect is fewer
wrong choices versus neutral without lost correct choices. For a
repeated gain require two identical improved IDs across passes with
no losses and each pass above the larger within-arm flip count.
Mirror for harm, otherwise inconclusive. Do not count repeated starts
as independent. A new wrong use, lost correct source or failed
integrity check rules out adoption.

Use the two pinned local models, reversed arm order and no repairs.
At most two calls per native or synthetic start, 512 native and
80 synthetic starts. Bind calls to inputs, model and pass. Verify
receipts, case membership, pins and closure. No raw replies or
external calls in the research commands. Stop on drift or partial
runs. Do not resume selectively. Require an independent local
collection before adoption.

Fable's plan review added untriggered controls, reversed synthetic
lists, near misses, explicit invalid scoring and comparison with
unchanged choices. Report token costs. Both retry arms see the same
list and task. Their short instructions differ in information content
and may differ in token length.

## Review and checks before scoring

Fable 5.2 reviewed the plan, the implementation through e9d06fa and
the report at 0b6ad04. The final fix audit covered the diff through
6ca9b00. Cases raised and checked included the following.

- Identical Broad and Rescue requests share a receipt within a model,
  task, portal and pass. This is intentional. Count each call once
  for usage and report routes separately. Controls come from the
  existing seeded schedule, with reversal on pass two. Record invalid
  control picks explicitly. No claim of random population sampling.
- The original reader path could encounter a failed read after
  opening the archive. The new preflight checks all 256 paths first.
  A duplicate measure or missing field now fails the explicit cell
  check. A failed read never becomes a missing file.
- Absent controls had no separate selection summary. Preserve their
  four positions per model, site and route outside the graded totals.
  The final audit questioned two tests for absence. We compared
  the stored kind with the task expectation on all 256 paths before
  inference. They agreed. An empty absent group on synthetic cases
  safely returns an empty dictionary. The call ceiling applies both
  before each unique call and at closure.
- The offline dry run reproduced the 256 reader, 512 native route
  and 80 synthetic paths. A surviving reversal showed that decline
  credit alone did not check the reported absent count. Added an
  explicit assertion for visible and absent targets. No default or
  installed workspace code changed.

## Findings · frozen analysis

Local Gemma 4 E2B and GPT-OSS 20B used the saved DKAN and CKAN
candidate lists. All 16 absent-subject controls per route ended
without selection. Denominators below exclude them. Two passes of
a question do not constitute independent observations.

### File availability

Supported results per 60 graded Rescue starts. The last two columns
are assisted. The first column is the unchanged model result. Each
method retains that answer when a file exists.

| Portal and model | Original | Compact | Field correction | Reader plus original |
|---|---:|---:|---:|---:|
| DKAN Gemma | 18 | 30 | 38 | 40 |
| DKAN GPT-OSS | 52 | 52 | 52 | 52 |
| CKAN Gemma | 19 | 33 | 41 | 43 |
| CKAN GPT-OSS | 54 | 54 | 54 | 54 |
| All | 143 | 169 | 185 | 189 |

The reader confirmed 98 selections with no local file, including
94 right and four wrong sources. It observed a file on 103 and
no accepted source on 39. Of the 103, the original model supplied
61 supported numeric and 34 supported unavailable-cell answers.
The independent cell audit found 57 nonzero values, 16 zeros and
38 unavailable cells. Some questions refer to multiple cells.

The matched full contract had the same support as the original.
The field-only rule adjusted 46 outputs. It resolved 42 cases and
left the four wrong-source cases unsupported. Gemma also mislabeled
four missing files as unavailable cells on the right records. The
reader resolves those four too. GPT-OSS already reported all 48
of its correct missing-file selections successfully. Gemma gained
11 DKAN and 12 CKAN results per pass with the reader. None of those
46 additional results is a new answer from the model.

### Decisions on portal lists

Each row has 60 starts. Numbers below apply to the initial, neutral
and warned policies alike. No flagged native choice changed and no
correct choice triggered a warning. No invalid retries or declines
occurred on those lists.

| Route | Portal and model | Correct | Wrong | No choice | Wrong flagged |
|---|---|---:|---:|---:|---:|
| Rescue | DKAN Gemma | 44 | 2 | 14 | 0 |
| Rescue | DKAN GPT-OSS | 52 | 0 | 8 | 0 |
| Rescue | CKAN Gemma | 47 | 2 | 11 | 2 |
| Rescue | CKAN GPT-OSS | 54 | 0 | 6 | 0 |
| Broad | DKAN Gemma | 24 | 10 | 26 | 8 |
| Broad | DKAN GPT-OSS | 38 | 4 | 18 | 4 |
| Broad | CKAN Gemma | 40 | 2 | 18 | 2 |
| Broad | CKAN GPT-OSS | 50 | 0 | 10 | 0 |

Rescue flagged two of four wrong choices. Broad flagged 14 of 16.
All flagged lists lacked the target. Both routes missed the same
Virginia heart failure readmissions question twice for Gemma on
DKAN. Its chosen title restricted the population to psychiatric
facilities. The word “including” introduced a list of measures in
the description. That word suppressed the population check despite
the restricted title. This is one distinct failure. No rule was
changed during the study.

In the unflagged neutral diagnostic, Gemma lost one of eight
originally correct DKAN Rescue choices. The other three Rescue
groups retained eight of eight. On Broad the four groups retained
31 correct and one incorrect choice. No invalid control replies.
Keep these overlapping controls out of the policy totals.

### Designed challenge

Each model saw 20 examples twice. All 24 wrong assigned choices
per model were flagged. All 16 correct choices remained unflagged
and were also retained under the separate neutral diagnostic.

| Model | Retry | Recovered of 16 visible | Declined of 8 absent | Wrong left | Strict decisions of 40 |
|---|---|---:|---:|---:|---:|
| Gemma | Neutral | 16 | 0 | 8 | 32 |
| Gemma | Warning | 16 | 1 | 7 | 33 |
| GPT-OSS | Neutral | 16 | 6 | 2 | 38 |
| GPT-OSS | Warning | 16 | 7 | 1 | 39 |

Gemma gained a decline on the wait-time example in pass two.
GPT-OSS gained one on the measurement example in pass one.
Neither gain recurred. Within-arm changes in wrong use reached
one for each model. The incremental effect of the warning was
inconclusive. Both retries improved over assigned wrong choices
when the right option existed. No answer generation was tested.
No invalid replies were observed. Do not extrapolate these designed
cases to real search results.

## Exploratory follow-up · where did the source go?

The following diagnostics were added after scoring. Use the last
list for each start and count only graded cases with no accepted
selection. A list that offers other candidates but lacks the target
is separated from an empty list.

| Route | Empty | Only other records | Target visible | Total |
|---|---:|---:|---:|---:|
| Rescue | 8 | 19 | 12 | 39 |
| Broad | 20 | 39 | 13 | 72 |

All 12 visible Rescue targets were proposed correctly and rejected
during verification. Eight were uncertain and four were called
mismatches. On Broad, eight of 13 were correctly proposed and then
rejected, and five proposals were wrong. The hidden target was used
only for this audit. No earlier list contained the target when a
no-choice path ended without it.

Replaying just the terminal decisions shows the cost of accepting
uncertainty. Rescue would admit eight right and zero wrong records.
Broad would admit four right and two wrong records. Both Broad errors
are the same DKAN GPT-OSS task repeated. The frozen conflict warning
caught both. Excluding flagged proposals still leaves two wrong
mismatches on each route alongside four correct ones. No automatic
override is justified. These counts describe selections only.

Applying the same warning to every visible target flagged none of
211 Rescue and 167 Broad appearances. This is a retrospective check
on repeated descriptions. A rule that held all flagged selections
would have stopped two wrong Rescue and 14 wrong Broad choices.
It could not have recovered their missing targets on the same list.

## Interpretation and handoff

Fable 5.2 independently recommended stopping use of a flagged record
and investigating visible targets and missing selections. Both
reviews agree on testing a narrow hold versus one additional search.
Keep the two routes separate. GPT-OSS already handled its eligible
fileless records, with other failures elsewhere. The field rule and
reader difference is an exact four-case accounting on fixed inputs.
It is not an estimate of future model performance. The missed
population conflict calls for a separate test on new wording.
Require independent local examples before adopting a policy.

1. Recheck uncertain proposals against public-facing evidence with a
   separate conflict check. Compare with keeping the original verdict
   and with accepting uncertainty unconditionally. Count right
   recoveries and wrong admissions by model, task and route.
2. On explicit conflicts compare stopping with one additional search.
   Include unrelated lists, records with broad coverage, lists of
   measures and genuinely restricted populations. Measure source
   recovery, declines and supported final answers separately.

The comparison used 198 local inference calls, 136 neutral including
diagnostics (83,654 reported tokens) and 62 warned (32,222). The
native portion used 70 unique calls and the challenge used 128.
No public requests, portal writes or fresh end-to-end answer calls.
Offline replay and a separate recount agreed on the 256 reader
results, 512 native paths and 80 challenge choices. The explorer
passed 783 filter states each at desktop and mobile widths, keyboard
activation and a rejected-target check. The decision PDF has three
pages. The suite passed all 2,479 tests. All 39 affected mutations
were detected. The current editable installation passed local DKAN
and CKAN workspace fixture checks including retries, detached repeats
and saved HTML and Markdown reports. The existing wheel differs from
the checkout and was excluded. A fresh wheel check and the complete
mutation set remain pre-merge work.

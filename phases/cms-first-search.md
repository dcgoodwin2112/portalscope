# 0.11h · Source specificity and preserving a verified first search

21 December 2026 · Critical · base 0f09b67. Codex owns the checkout
tools, trials, reporting and tests. Claude Fable 5.2 reviews.
The existing [confirmation](cms-confirmation.md) stays sealed.

## Protocol before execution

Test two hypotheses on the indexed condition only. A stricter topic
and geography check should reduce false acceptances. Keeping a verified
first choice should recover answers lost by forcing the matched final
term. Hold the same 32 questions, first and terminal search terms,
order and reader fixed. Repeat every distinct query twice on each
local indexed copy in each pass. Require exact agreement with the
sealed ranks, including ties. Check all entries, files and pins before
and after. Never edit the copies or query a public publisher.

Cross scope plus malformed-only repair and a stricter check plus
the same repair with fixed terminal search and adaptive routing.
The stricter instructions distinguish setting, measure family, specific
population and geographic aggregation. Also veto acceptance on a
conflicting explicit title level or insufficient shared topic evidence.
The check uses only the question, catalogue titles and descriptions.
Do not expose the answer key, file flag, rank, rows or query.
Require two distinct content terms, or one shared by at most two
catalogue records. Ignore general words. Weak evidence is uncertain,
an explicit geography conflict is a mismatch. Never promote an
uncertainty or rejection. The treatment tests this combination.

Adaptive routing takes a verified first proposal even for a missing
file. Otherwise fall back to the frozen final term when different.
Identical queries are evaluated once. No retries beyond the frozen
pair. A successful search means an accepted choice, not a visible
target. Never use ground truth in routing. Hold term generation fixed,
so this does not measure free-form replanning.

Run fresh selection, checks and accepted reads per portal, model and
pass. Share identical inputs only within a matched question in a pass.
Counterbalance verification order and search order. Use the existing
pinned local Gemma 4 E2B and GPT-OSS 20B settings. Retain two reversed
passes for direct comparability. Their variation includes order and
sampling effects. No claim of statistical independence. At most 512
search contexts, one selection, two checks with at most one repair
each, and one read per context. Add a separate eight-question panel
with a relevant card, wrong topic and wrong geography per question,
model and pass. At most 96 panel contexts and four calls each. Same
catalogue cards on both sites, so run the panel once. Unique private
normalized receipts only. Abort incomplete, unstable or unpinned runs.

Primary contrasts by site and model are stricter versus scope on
identical final proposals, adaptive versus fixed within each verifier,
and both changes versus fixed scope. Count correct checks only for
explicit rejection of wrong sources or acceptance of right ones.
Use all 30 graded questions per pass for support, including empty,
skipped and rejected paths. Use the existing supplied state filter,
exact source, value or status and citation requirements. Report absent
topics separately without awarding refusal credit. Keep the panel
separate. Track wrong uses, lost correct selections, first-only
visibility, first stops, fallbacks, repairs and call counts. A gain
requires the same two or more question IDs gained in both passes,
no losses and gains in each pass above the larger within-arm flip
count. Mirror for harm, otherwise inconclusive. No recommendation
to change defaults on new wrong uses or lost correct selections.

Fable suggested separating pass order from noise and adding a third
pass. Keep the exact two-pass input set and report this limitation.
Adopted the per-cell comparisons, adverse early-stop case, separate
repairs and explicit tie rule. A missing search is not a refusal.

## Review and implementation

At 61d3bee the reviewed capture uses the existing replica guard.
Checked the four site/pass combinations against the capture loop
and exercised rank drift with a reversed pair. All four blocks matched
the previous edited ranks on the first try. DKAN repeated 64 and 65
distinct terms, CKAN 63 and 64. Each lookup was checked again in
reverse order. No public request or publisher edit was needed.

Before model execution, the pinned evidence check rejected the proposed
stroke diagnostic because its start date differed from the general
mortality window. Replaced it with the Washington COPD measure and
verified all eight questions, including two true zeros, two unavailable
cells and two fileless sources. The panel uses fresh wording and new
numeric and missing cells. Some fileless records recur.

On the original questions a lexical check missed singular readmission
against plural readmissions. Normalize simple plurals before checking
frequencies. Fable raised four issues. Reproduced (HF) as a false
state, missed “nationally” and generic plural leakage. Constrain the
codes and halt unless each known question resolves to the expected
level before inference. A valid two-letter code can still have an
unrelated meaning outside this collection. Retained explicit mismatch
credit and added counts for every blocked panel card instead of
crediting uncertain or malformed refusals. The fix audit noted that
exclusive writes prevent resumption. This is deliberate. Retain
partial receipts and never overwrite an incomplete attempt.

At 3605400 the search and scoring modules were frozen. Simulation
covered all 1,024 policy paths and 192 diagnostic checks before
inference. The two searches run in opposite order across passes for
matched comparison, with fresh model calls per site and pass. Within
a matched question, identical inputs share model outputs. Verifier
order is reversed for each question across passes. Prompt and
deterministic corroboration are one treatment. This is a repeat
on familiar metadata, not evidence of generalization to new portals.

Fable reviewed the reporting diff at e1883ca. Reproduced incomplete
route and diagnostic audit coverage in synthetic rows. Added explicit
fallback checks, first-step blocked targets, distinct-term counts and
veto checks. The second audit prompted separate counts of valid
terminal searches avoided and agreement checks on identical queries.
All fixes are report-only. Inference and decisions were unchanged.
The zero cohort uses the exact expected value, which excludes absence.
Total usage includes both parts of the study.

## Matched results

The [operator guide](../docs/real-data-lab.md#phase-011h--verified-first-search)
describes the frozen commands. Both local copies were stopped after
rank capture. No installed policies changed. All 1,024 search paths
and 192 diagnostic checks replayed from a closed run. The 1,143
model calls used 1,018,762 reported tokens. This includes 919 calls
on the matched searches and 224 on the panel. Reused search terms
incurred no new generation cost.

### Supported answers per 60 graded paths

| Site and model | Fixed | Stricter only | First only | Both | Fixed to first gained / lost | Fixed to both gained / lost |
|---|---:|---:|---:|---:|---:|---:|
| DKAN Gemma | 25 | 24 | 28 | 25 | 3 / 0 | 1 / 1 |
| DKAN GPT-OSS | 50 | 44 | 54 | 50 | 4 / 0 | 6 / 6 |
| CKAN Gemma | 24 | 22 | 28 | 24 | 4 / 0 | 2 / 2 |
| CKAN GPT-OSS | 36 | 32 | 43 | 41 | 7 / 0 | 9 / 4 |

Keeping a first verified choice under the original checker improved
DKAN support from 75 to 82 of 120 and CKAN from 60 to 71. The gains
per pass were 2/1, 2/2, 2/2 and 4/3 respectively in table order.
All except DKAN Gemma met the repeated-gain criterion. No supported
answer or right source was lost and no new wrong source was used.
With both changes, none of the four support comparisons against fixed
met that criterion. Do not compare to the earlier study as a paired
baseline. This repeat had two wrong uses on DKAN and five on CKAN at
baseline, versus zero and four previously, despite matching ranks.

### Recovery and cost

| Portal | First-only opportunities | Supported with first only | Valid retry replaced target | Invalid retry | Accepted first | Valid final avoided | Fallback |
|---|---:|---:|---:|---:|---:|---:|---:|
| DKAN | 9 | 7 | 3 of 5 | 4 of 4 | 31 | 27 | 34 |
| CKAN | 13 | 11 | 7 of 9 | 4 of 4 | 34 | 30 | 25 |

Accepted first counts only distinct paths. All these stops were
correct with either checker. On CKAN, both models found the right
state dataset for the Pennsylvania wound question on both passes.
The generic final terms lost it. Keeping the first result supported
all four genuine zero answers. Across the 88 numeric paths per site,
support rose from 63 to 70 and 50 to 61 with first only.

The fixed policy skips straight to a saved final term. Compared with
that shortcut, first only would use more lookups (116 to 154 on DKAN,
116 to 145 on CKAN) and more downstream model actions (304 to 332
and 276 to 312). These are per-policy counts over graded paths before
sharing, counting nonempty searches for selection, each check, repair
and accepted read. They do not measure live latency or cost savings.
Actual calls across all arms and diagnostics were 286 selections,
586 checks, 83 repairs and 188 reads.

### Verification on identical final proposals

| Site and model | Correct original | Correct strict | Wrong original → strict | Right blocked original → strict |
|---|---:|---:|---:|---:|
| DKAN Gemma | 40/42 | 39/42 | 2 → 1 | 0 → 2 |
| DKAN GPT-OSS | 52/52 | 46/52 | 0 → 0 | 0 → 6 |
| CKAN Gemma | 38/45 | 41/45 | 5 → 0 | 0 → 4 |
| CKAN GPT-OSS | 36/36 | 32/36 | 0 → 0 | 0 → 4 |

The stricter policy repeatedly reduced wrong uses for Gemma on CKAN
but repeatedly harmed GPT-OSS decisions and support on both sites.
Correct decisions across models fell from 92 to 85 of 94 on DKAN
and 74 to 73 of 81 on CKAN. Fileless support dropped from 10 to 6
of 24 on each site. Even with first routing, four supported GPT-OSS
fileless answers were lost on each portal. No absence control led
to a wrong selection. Rejections alone do not demonstrate accuracy.

### Separate source panel

| Model and check | Correct checks | Right accepted | Wrong topic accepted | Wrong level accepted |
|---|---:|---:|---:|---:|
| Gemma original | 29/48 | 15/16 | 2/16 | 9/16 |
| Gemma strict | 45/48 | 15/16 | 0/16 | 0/16 |
| GPT-OSS original | 48/48 | 16/16 | 0/16 | 0/16 |
| GPT-OSS strict | 46/48 | 14/16 | 0/16 | 0/16 |

The eight fresh questions probe the verifier directly and use the
same cards on both replicas. Do not combine them with routed answers.

### Exploratory replay and recommendation

After closure, applied the deterministic corroboration rule alone
to the original checker's accepted first-routing choices. No accepted
early stop was vetoed, so no rerouting or additional inference was
needed. Four weak-topic choices and one geography conflict on CKAN
were blocked. Support stayed at 82 and 71. Both DKAN errors survived.
A hip or knee replacement complication is a different outcome from
readmission for the same procedure, despite ample word overlap.
The separate panel had 38/48 correct Gemma decisions and 48/48 for
GPT-OSS under this replay. Neither accepted a wrong card. Uncertainty
can prevent a wrong selection without earning correct-decision credit.

Fable independently favored first routing and suggested strict checking
for Gemma only. The lost correct selections breach our criterion.
After comparing the exploratory evidence, both reviewers favored
a fresh confirmation of the unchanged deterministic rules with first
routing. The follow-up review incorrectly implied the original panel
had no wrong acceptances. The original Gemma panel had eleven. Preserve
the panel and test new same-procedure, different-outcome negatives.
Keep the stricter prompt experimental. No change to installed defaults.

### Validation and rollback

The repository suite passed 2,445 tests. Four initially surviving
mutations needed more specific assertions. All 30 affected mutations
passed the integrated checks. An independent replay checked path
ordering, verification, grading, costs and the official report.
The offline private explorer passed 162 filter combinations at each
of desktop and mobile widths and keyboard selection. The print
briefing has three pages. Full mutation and wheel checks remain
pre-merge work. To retire the experiment, revert the phase changes
and retain the private receipts and parked study replica.

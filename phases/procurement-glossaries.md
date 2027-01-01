# Does shorter procurement guidance reduce declines?

> Historical procedure. The launch commands below require the [0.13.0 checkout](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/procurement-glossaries.md). See the [retained readers](../docs/cleanup-dependencies.md#retained-boundaries).

18 December 2026 · Driver Codex · Local DKAN and CKAN

## Findings

**Yes, but the shorter guidance yielded more wrong numbers.** Both
models declined fewer questions. Gemma gained one correct answer in
149 matched attempts, while GPT-OSS lost ten in 156. Keep the brief
option for controlled comparisons. The change does not justify
replacing the full definitions or the clarified calculation tool.

| Matched groups | Full correct | Brief correct | Full declines | Brief declines |
|---|---:|---:|---:|---:|
| Business attempts | 207/305 (67.9%) | 198/305 (64.9%) | 28 | 8 |
| Gemma 4 E2B · DKAN | 58/74 | 56/74 | 9 | 1 |
| Gemma 4 E2B · CKAN | 51/75 | 54/75 | 11 | 6 |
| GPT-OSS 20B · DKAN | 48/78 | 40/78 | 4 | 1 |
| GPT-OSS 20B · CKAN | 50/78 | 48/78 | 4 | 0 |
| Birch | 91/153 | 89/153 | 14 | 5 |
| Willow | 116/152 | 109/152 | 14 | 3 |
| Round 1 | 70/103 | 67/103 | 9 | 1 |
| Round 2 | 66/102 | 66/102 | 8 | 2 |
| Round 3 | 71/100 | 65/100 | 11 | 5 |

Rows regroup the same sample. Of 28 explicit declines with the full
wording, the brief version produced 17 wrong numbers, nine correct
answers and two declines. Across all pairs, wrong numbers rose from
69 to 97 and other unusable answers from one to two. Overall, 37 pairs
gained a correct answer and 46 lost one. Year-end value accounted for
the largest drop, from 27/44 to 19/44. Of 98 groups with three fully
graded rounds under both wordings, 50 were correct every time with the
full version and 45 with the brief version.

All 24 physical-row checks per condition passed. Seven of 312 business
pairs were incomplete, all for Gemma. The full glossary hit an output
limit once and a tool-call limit once. The brief glossary hit five
output limits. Neither condition requested a calculation. The 305
matched pairs used 1,822,683 and 1,818,532 measured tokens respectively,
a saving of about 0.2% with shorter wording.

The transfer study and this fresh comparison had different runs and
different common denominators. Compare conditions within each study.
The practical next question is whether agents can find the right
operation when the portal must advertise it and no benchmark menu
is supplied.

## Why repeat the glossary condition?

In the [transfer study](procurement-transfer.md), the full glossary
accompanied fewer wrong numbers but more explicit declines than ordinary
fetch. To see whether shorter wording helped, we repeated the full
glossary alongside a brief version in independent workspaces. We did
not reuse the earlier full-glossary answers.

## Method

Gemma 4 E2B and GPT-OSS 20B ran on the local DKAN and CKAN sites with
Birch and Willow. Three rounds of 13 business questions and one row
check per ledger, model, site and wording gave 48 jobs and 672 attempts.
For a given model and ledger, both wordings and both sites ran
concurrently. Each model had three blocks with full submitted first
and three with brief submitted first. Full was submitted first for the
first model of each block pair, brief for the second. Submission order
therefore coincides with model position. These jobs overlap and the
actual execution order can vary. Both arms used the same
verified setup reads, table assignments, question order, adapter
instructions, and limits as the transfer study.
Each attempt had a 4,096-token response limit. Each job had a
350,000-token budget, 200 portal requests and 1,200 seconds.

The only change to the model's initial request was the scope text at
the end of the fetch description. The brief option kept the scope
names and order. Character counts fell from 932 to 541 on raw events,
670 to 387 on contracts, 250 to 126 on payments and 209 to 99 on annual
amendments. Shortening removed some explicit reminders, such as which
transactions to count. This compares two wordings. It cannot isolate
the effect of length alone. Neither condition offered calculations.

A pair fixes model, site, ledger, round, question and representation.
A declined or unusable answer counts as a miss. A provider error or
exhausted limit removes both partners from the common graded comparison.
We report physical rows separately. Rounds share questions and source
data, so the observations are correlated.

## Run locally

In the dashboard, choose **Explain procurement scopes** then **Guidance
length**. Selecting **Brief glossary** clears execution. In the workspace
CLI, choose either `--scope-guide` or `--brief-scope-guide` with fetch
only. Review a fresh dry run and use the matching approval for each.

To reproduce the full matrix on the [registered local fixtures](procurement-transfer.md)
with the same models and local setup, run these commands from the checkout.

```sh
python -m tools.run_procurement_scopes --glossaries
python -m tools.run_procurement_scopes --glossaries --run-local-models
python -m tools.procurement_brief_results
```

The first command previews. The second runs the approved models locally.
The last checks stored trials and produces the static index, trial records
and 24 model comparisons in `dist`. Keep the full and brief stores under
`private/observatory/procurement-brief-v1` for replay. Completed jobs
are reused on restart.

## Verification and review

- Plan review received / reproduced / dropped · 5 / 5 / 0. Isolated
  the two fetch treatments and checked parity of their requests.
  See `Brief.test_menu`, `test_arms` and `test_pairs`.
- Security review · 4 / 4 / 0. Checked stored revision provenance,
  alias rejection, the physical-row exception and submission order.
  See `test_revision`, `test_alias`, `test_frozen` and `test_arms`.
  Second audit · 1 / 1 / 0. Require a separate study marker on resume
  in `test_fresh`.
- Acceptance · 2 / 2 / 0. Recorded the ordering caveat and pinned
  both versions of all four descriptions. A substituted payment year
  now fails `test_frozen`. `Terminal.test_brief` covers preview,
  consent, incompatible modes, plan export and reports.
- 2,059 tests passed. Detected 278/278 affected mutations. After
  correcting the alias test, the full run detected 3,329/3,329.
  Verified the installed workspace, MCP, task and validation commands
  in a clean environment. Exercised the dashboard on phone and desktop,
  including consent reset and disabled calculation controls.
- Rechecked both inventories, pinned rows and table assignments. Replayed
  all 144 jobs and 72 comparisons across the two studies without further
  inference. All job IDs were distinct. The glossary archive matched the
  26 exported files. Checked the 25 index links and opened a comparison
  by keyboard at 375 and 1,280 pixels.

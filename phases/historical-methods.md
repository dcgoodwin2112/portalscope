# Historical synthesis · Methods and checks

23 December 2026 · Base b38ff3d · Codex owns the analysis, review
materials and publication files. Claude Fable 5.2 reviews the design
and independently interprets aggregate counts. Major retrospective
with research integrity review. No change to the product or its graders.

## Scope before recomputation

Use completed local studies through 0.14b. This is a retrospective
selection made with published findings known. No new inference,
publisher traffic, scoring policy, workspaces or private data collection.
Exclude pilots, unexecuted designs, reserved subjects, scripted product
checks and duplicates. Inventory the study families, then choose panels
with recorded schedules or explicit denominators that answer the six
questions in the brief. Identify documentary context separately.

- Search and selection. Use generic, record type, dates and both on
  the fixed payment catalogue. Keep repeat controls separate. For
  native metadata use the payment crossover and fresh CMS confirmation
  with fixed scope and repair. Count all supported outcomes and numeric
  outcomes separately. Retain the prior CMS policy as sensitivity.
- Calculation. Compare the same four access conditions on original
  and transfer procurement ledgers with all four arms graded. Keep
  physical controls out. Show scheduled and excluded counts. Count
  delivered calculations only if they address the requested scope.
- Grant evidence and size. Separate assigned and discovery runs. Include
  all five configurations, six cases and both portals. Compare sizes
  within family on the same slots. Distinguish table discovery,
  verified delivery, completed submissions, citations and execution.
  Keep first answers separate from review. Timeouts stay in assigned
  denominators. Follow-ups have their own budgets.
- Citation checks. Compare the assigned complete and defective panels,
  and separately inspect the order challenge. Never combine alternate
  parsings or alternative verifier decisions as independent starts.

Use exact matched keys for paired movement. Check schedules before
contrasts. Preserve original endpoints and controls. Do not pool across
protocols or interpret repeated starts as independent samples.
A matched improvement is descriptive unless the original study's
declared test passed. Distinguish agreement on two local installations
from replication with new inputs and independent external replication.
Missing support or missing trace information cannot establish a cause.
The design review emphasized keeping shared attempts, target identity,
interrupted work and conditional denominators explicit.

## What was retained

Read the [findings](historical-findings.md) alongside the [aggregate CSV](historical-counts.csv). These 13 panels were selected for their relevance and recoverable comparisons. They are a subset of the work described in [workspace studies](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/live-workspace.md), [procurement](procurement-scopes.md) and the [0.11 evidence review](0.11-evidence.md). This is a retrospective synthesis with known results. It cannot provide an unbiased estimate across every intervention ever tried.

| CSV study | Analysis population and matching | Record |
|---|---|---|
| `assigned` | Six synthetic tables × two sites × five models × three rounds × Direct or Guided × Observe or Auto. Pair on everything except note delivery. 720 starts including three malformed responses. | [Original two-model design](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/live-workspace.md#six-table-grant-benchmark), [task reference](../docs/reference.md#six-table-grant-benchmark) and three archived extensions of 144 each |
| `discovery` | Six tables × two sites × five models × Native, Guided or Optimized. 180 starts, excluding five pilots and all later retests. Match on table, site and model. | [API study](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/live-workspace.md#independent-api-discovery) |
| `procurement`, `transfer` | In each, 96 jobs × 14 attempts. Two ledgers × two sites × two models × three rounds × four conditions. Match the same question and representation across arms, then set aside 24 physical controls per arm. | [Original](procurement-scopes.md), [transfer](procurement-transfer.md) |
| `measures` | 2,560 derived paths. 32 questions × two models × two passes × two sites × two indexes × five policies. Exclude two absent topics. Compare indexes with the same policy. | [CMS confirmation](cms-confirmation.md) |
| `recovery` | 1,280 derived paths. Same dimensions on different questions, with one index and five policies. Retain refined and targeted, exclude two absent topics. | [Targeted fallback](cms-targeted.md) |
| `payment wording` | 64 question, site and model combinations in each of eight states. Separate four edited offices from four untouched offices. Within each state use the two questions per office. | [Archived scores](description-support.csv), [crossover](description-discovery.md) |
| `titles`, `explicit`, `period`, `shortlist` | 256 matched slots per condition. Four, two, three and four alternatives respectively. Preserve target or question, position, model, site and any assigned style or order. Keep the 128 unchanged cue repeats out of the primary estimates. | [Cues](catalogue-cues.md), [scope](catalogue-scope.md), [period](catalogue-period.md), [shortlists](catalogue-shortlist.md) |
| `citations`, `order` | 384 strict assigned citation decisions, then 256 order observations with defined alignment. Pair by site, model, case and repetition, holding generation method fixed for order. Exclude natural starts and alternate scoring. | [Verification close](verification-close.md) |

The anchor models are Gemma 4 E2B (`gemma`) and GPT-OSS 20B (`oss`). Grant extensions include Gemma 4 31B (`g31`), GPT-OSS 120B (`o120`) and Qwen3.8 27B (`qwen`). All numbers refer to those local configurations. The assigned grant pass in this review is the original strict evidence-and-calculation metric. The earlier manual prose assessment is outside this comparison. The conditional groups and cross-portal overlap are additional retrospective cuts.

## Reading the CSV

Each row is uniquely identified by study, site, model, subset, measure and condition. `hits` counts the named event in `n` eligible slots. A hit may be a failure event such as a timeout. A zero denominator means no observation. Blank reference and movement cells mean the row has no paired comparison attached. A populated reference names the comparison arm, with these details.

- `gained` counts false → true and `lost` counts true → false for the **named event**. Hits equal reference hits plus gains minus losses. For `size pairs`, look up the reference model in `main` at the same site and condition. For `same wording`, use the `guide` row in `four arms`. This holds the rules available while adding execution. `two tools` varies the wording with execution available.
- `All` covers the relevant subgroups. Do not add it to them. `main` for measures is also `combined`. `Matched` compares the same 60 model–question combinations across portals, checking question text, reference and kind. “Both” requires a support gain in both passes on each portal. “Neither” includes partial gains and already-correct answers.
- For grants, `counts` is both numbers, `complete` adds delivered evidence and the correct example or absence, and `passed` adds the proposed calculation and prediction. Standalone `calculation` does not require evidence. Cases 1–6 are unique amounts, triple repetition, multiple groups, missing amounts, copied IDs and mixed scope in [generator order](../src/opendata_agent_check/discovery/grant_benchmark.py).
- In discovery, `full` means all rows. `evidence` also accepts the verified summary. `finished_with_evidence` requires a **finished submission** after evidence, like `before_final` in assigned grants. The suffixes both, neither, only earlier and only later describe membership in the reference and comparison conditions, independent of run order. Use `guided reference` to compare Optimized directly with Guided.
- For the wording crossover, A is original, S unchanged save or restoration, N neutral and T topical. Numbered states identify repeated observations. The order differed by site. In the order challenge, `flip` distinguishes original from reversed wording and `aligned` describes agreement with file order.

### Reconstructing three results

1. Filter `assigned / All / All / delivered submission` to condition `All`. Subtract successive counts 669, 611, 458 and 406 to get 58, 153 and 52 first misses. Use 669 as the denominator for a conditional miss rate, 720 for scheduled success.
2. For `discovery / All / All`, read Optimized passes in `finished_with_evidence only later` (15) and `evidence only later` (5). The second group is nested in the first. The difference is ten. Guided finished with evidence in 17 of 27 and timed out in the other ten. All ten were Qwen. The single additional pass in `finished_with_evidence both` completes the 16 gains.
3. In `measures / Matched / All / both repeats`, shared gains (11) plus DKAN-only (10) reproduce 21 DKAN repeat gains. Shared plus CKAN-only (1) reproduce 12 CKAN repeat gains. The remaining 38 bring the matched count to 60.

## Audit and review

Replayed archived grant records through the [assigned checker](../tools/grant_results.py) and [discovery reader](../src/opendata_agent_check/discovery/run_discovery.py). Checked assigned schedules and published site totals. Matched procurement jobs to completed runs and evidence digests, reconciled their saved results and journeys, audited verified calculations and used the [original matching rules](../tools/procurement_scope_results.py). For other panels, used archived study tables and recorded judgments, without inferring new verdicts from model text. Portal and provider traffic remained off. Later budget results, index controls, verifier errors, year-end scope breakdowns and native call rejections are contextual observations from the linked records.

The local replay and consistency check are retained with the private research artifacts in `private/observatory/historical-analysis`. From the original checkout with those archives, run `PYTHONPATH=src:. .venv/bin/python private/observatory/historical-analysis/replay.py` then the same command with `check.py`. The replay writes a local summary and the check compares it with the tracked CSV. The public counts support independent arithmetic checks without the restricted artifacts. They cannot reproduce model calls, individual judgments or schedules on their own.

- A second replay produced identical bytes. All 4,790 rows have unique keys and bounded counts. All 2,124 paired movements reconcile, including reference-model and four-arm lookups. Checked site subtotals, the headline counts and Markdown links. The CSV contains controlled labels and counts only. SHA-256 `89408acc176d72adcfb80c71dafaabfdf516eb18a395b9bd71af93d086cf55ee`.
- Fable 5.2 independently prioritized clarified execution and noted the risk of interpreting delivery-conditioned success as causal. For publishers editing existing metadata, Codex prioritized indexed measure names. We separate the two decisions because execution requires a service and a different endpoint. We also checked the suggestion that aligning fields would help against the reversal study. The 16 gains and 16 losses argue for an order challenge before any adoption.
- Fresh review prompted a check of the repeated 59/50 Gemma totals against all four site-by-treatment cells, explicit identification of the automatically delivered note, sensitivity to the checker and the model breakdown of discovery gains. Controls document index stability. Model variation remains possible. Fable’s publisher acceptance check also prompted an explicit finished_with_evidence label in the CSV. The brief was rendered on three pages and visually inspected. No production code, model configuration or grading behavior changed.

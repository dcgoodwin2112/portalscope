# Concise catalogue descriptions and operation selection

19 December 2026 · Driver Codex

## Results

**Titles alone led this run.** Concise descriptions improved evidence
discovery compared with links alone and full summaries. They fell short
of titles alone and did not consistently improve selection once the
operation was offered. Use titles plus the late format note as the
next baseline. Keep full descriptions available on the dataset page.

The new workspace ran 512 conversations in 17 minutes 48 seconds.
PortalScope sent the target calculation in 412. Every one of those
412 finished with correct counts in valid JSON, including 98 recovered
by the tool-free retry. No unsupported answer passed. No trial used
source rows, so this run's evidence count and correct final JSON count
coincide. These are separate measures in the tool.

### Catalogue comparison

The table combines original and late guidance. Each catalogue has
128 starts. Selection is conditional on receiving an offer. Evidence,
first-reply success and final success use all starts, including errors.

| Catalogue | Found and offered | Selected / offered | Evidence and final success | First correct JSON | Incomplete | Measured tokens |
|---|---:|---:|---:|---:|---:|---:|
| Links | 108 | 100/108 (92.6%) | 100/128 (78.1%) | 73 | 4 | 494,193 |
| Titles | 118 | 112/118 (94.9%) | 112/128 (87.5%) | 81 | 0 | 595,939 |
| Concise | 113 | 104/113 (92.0%) | 104/128 (81.3%) | 84 | 2 | 676,194 |
| Full summaries | 105 | 96/105 (91.4%) | 96/128 (75.0%) | 76 | 0 | 721,829 |

Relative to titles, concise descriptions used 13.5% more tokens and
produced eight fewer final successes. They produced three more correct
first replies and required 20 retries versus 31. Compared with full
summaries they used 6.3% fewer tokens and produced eight more successes.
The study used 2,006 model requests, 1,400 tool calls and 2,488,155
measured tokens. No token estimates were needed.

### Does the text change operation choice?

Pair each concise trial with its control at the same model, site,
ledger, round and timing. Restrict the selection comparison to pairs
where the target operation was offered on both sides. This checks
selection separately from getting to the dataset.

| Control | Pairs with both offers | Control selected | Concise selected | Concise gained / lost evidence across all 128 pairs |
|---|---:|---:|---:|---:|
| Links | 95 | 88 | 88 | 23 / 19 |
| Titles | 104 | 98 | 97 | 13 / 21 |
| Full summaries | 95 | 88 | 88 | 23 / 15 |

The model had little difficulty picking the operation when it used a
calculation at all. In all 412 trials with a dispatched calculation,
the first calculation was the intended one. The 100 remaining trials
had no dispatched calculation. Three had no catalogue, 65 stopped
after the catalogue without a qualifying dataset, and 32 had the
right link without selecting it. Six of those 32 were malformed
GPT-OSS responses, three on each site. No trial opened an unrelated
dataset or used a competing aggregate. The reader rejects unoffered
links. The path does not reveal what the model meant by a refused call.

### By model and portal

Each cell shows trials with evidence divided by trials offered the
target operation. There were 32 starts in each cell.

| Model | Portal | Links | Titles | Concise | Full summaries |
|---|---|---:|---:|---:|---:|
| Gemma 4 E2B | DKAN | 28/28 | 31/31 | 27/28 | 19/22 |
| Gemma 4 E2B | CKAN | 25/25 | 25/25 | 26/27 | 17/23 |
| GPT-OSS 20B | DKAN | 26/29 | 27/32 | 27/31 | 30/30 |
| GPT-OSS 20B | CKAN | 21/26 | 29/30 | 24/27 | 30/30 |

The biggest difference was between models. Gemma found evidence
53/64 times with concise descriptions and 36/64 with full summaries.
GPT-OSS moved the other way, 51/64 versus 60/64. Gemma missed the
dataset in 47 starts and skipped an offered link in 11. GPT-OSS had
21 misses at each stage, including its six incomplete responses.
Two valid but unsupported objects had incorrect counts, both from Gemma
on CKAN with Willow and full summaries without the late note.

### Timing and stability

Each condition had 64 starts. The arrows show first and final correct
JSON replies. Repeating the rule with the result can affect a reply
only after the model has already selected a grouped calculation.

| Catalogue | Original | Late note |
|---|---:|---:|
| Links | 26 → 48 | 47 → 52 |
| Titles | 29 → 55 | 52 → 57 |
| Concise | 33 → 50 | 51 → 54 |
| Full summaries | 28 → 47 | 48 → 49 |

In the 170 pairs that got the intended result under both timings,
the late note raised first successes from 100 to 158 and reduced
retries from 70 to 12. Both finished at 170/170. The difference in
how often trials reached a result cannot be attributed to that note.

Across the 58 of 64 cases graded in all eight conditions, final success
was 94/116 with links, 100/116 with titles, 96/116 with concise
descriptions and 84/116 with full summaries. In the smaller subset
where both titles and concise offered the operation, selections were
88/94 and 89/94 respectively. This one-trial difference reverses the
direction seen with all starts.

These repeated observations share four ledgers, two sites and two local
models. Treat them as descriptive. The previous run favored full
summaries. Gemma's evidence count with full summaries went from 51/64
to 36/64 across runs, while GPT-OSS went from 61/64 to 60/64.
Keep the catalogue formats configurable. Next, test a single neutral
continuation when a model stops at the catalogue or after a menu,
separating provider errors from graded stops. Validate the result on
unfamiliar ledgers before recommending a portal-wide change.

## Plan before execution

Run a fresh four-way catalogue comparison through the workspace. Keep
the same 20 links, title order, first question, verified operations,
portal grants, budgets and tool-free retry. Add one short, fixed
event-and-unit description per dataset kind, using the same mapping for
every ledger and distractor. Vary catalogue display only. No native
metadata edits or generated answers. Compare links, titles, concise
descriptions and full summaries with original and late JSON guidance,
four ledgers, both local portals, Gemma 4 E2B and GPT-OSS 20B, four
rounds and up to four workers. Rotate order. Check the approved preview
for 512 starts before inference.

Version the new measurements. Record only bounded action categories
and sent flags, never model text, supplied URLs or counts. Derive actual
menu availability from returned links for the requested ledger. A menu
is shown only on a written follow-up. A selection requires an exact,
previously offered link. Record selection before execution so a failed
read or unsent result is visible. Track alternate choices and distinguish
finding a dataset, seeing the right link, selecting it and sending
verified evidence. Leave older operation metrics unmeasured.

Verify grants, fixture integrity, controls, same-turn guesses, drift,
alternative actions, unsent and failed requests, restore, legacy runs,
matched denominators, CLI, browser and reports. Compare all starts and
matched cases, costs, retries and incomplete results. Check the installed
wheel, suite and mutations. Keep all services and artifacts local.

## What changed

The **Concise** condition adds one fixed description to each verified
title. The text describes the event and unit of observation. It uses
the same rule for every ledger, including distractors. Only the
PortalScope catalogue display changes. Neither portal was edited.

| Kind | Text added to the title |
|---|---|
| Ledger | Awards, amendments, cancellations and payments. Transaction IDs may repeat. |
| Payments | One row per payment transaction, across all currencies. |
| Contracts | One row per contract awarded through year end. |
| Amendments | One row per signed amendment during the year. |

Each conversation starts with the site URL and the same question about
2025 USD payment transactions in H1 and H2, including payments before
cancellation. The controls retain the previous links, titles and full
descriptions. All four conditions use the same 20 links in the same
order and the same verified dataset pages. PortalScope supplies the
reader and performs the calculations on verified data. This tests a
simulated catalogue change on real local portals. It cannot establish
how an unrestricted web agent would navigate a production site.

A trial counts once per stage. A qualifying dataset is the requested
ledger or its payment view. A target operation is the half-year
transaction count on either of those resources.

1. **Found** means PortalScope sent a qualifying dataset page.
2. **Offered** means that page contained the exact target operation
   link. This measures the contents of a written request. A timeout
   after transmission cannot establish what the model processed.
3. **Selected** means the agent asked to read an exact target link
   offered in a previous turn. Guessed and same-turn links do not count.
4. **Dispatched** means the reader started that call. An earlier call
   in the same reply can stop execution after the agent made a choice.
5. **Result sent** means a written follow-up carried the verified
   target calculation. **Evidence** also accepts source rows from a
   qualifying dataset.
6. **Correct JSON** requires both counts and the requested format.
   The late note repeats the JSON rule when the first grouped result
   is sent, even on a different ledger. One tool-free retry is available
   after a noncompliant answer with a grouped result.

The workspace stores bounded action categories, order, turn numbers,
delivery flags, usage and grades. It does not retain raw questions from
the wire, agent text, submitted values or URLs in the trial path. The
original 384-trial study remains readable with the new measurements
unavailable. This comparison uses fresh contemporaneous controls.

## Reopen the results

Run this command from the checkout and use **Runs** to open
`f6a135d13969f8ca`. The **Operation selection** view combines timings
by catalogue and shows each condition separately. Select a condition
and filter for **Offered but not selected**. Switch to **Answer quality**
to see the first and final replies' grades.

```sh
sh tools/serve_discovery.sh --workspace private/observatory/concise-payments-v1/store --attach-cli
```

An attached client can inspect the same results without new requests.

```sh
PYTHONPATH=src .venv/bin/python -m opendata_agent_check workspace \
  --workspace private/observatory/concise-payments-v1/store --attach \
  payments --id f6a135d13969f8ca --model gemma --site dkan --matched
```

For a fresh comparison, follow the [command reference](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#live-payment-discovery).
Select four rounds, four workers, both portals and both models. All
ledgers, timing options and catalogue formats are included by default.
The recipe has no grants or consent.

## Verification

Review counts are received / reproduced / dropped. Test names refer to
`tests/test_payment_live.py` unless noted.

- Threat review 5/5/0. Generate each menu once, derive offered links
  from the displayed data, separate choices from execution, distinguish
  target evidence from any grouped result and keep protocol versions
  and matched denominators separate. See `test_concise`, `test_wire`,
  `test_selection`, `test_matrix` and `test_delivery_pairs`.
- Security stage review 3/3/0. Require a separate turn for a completed
  answer, record exact choices before a sibling can block execution and
  accept a distinct-contract call when the grouped link is absent on
  a distractor. See `test_boundaries`, `test_versions` and
  `test_missing_other_link`.
- Second audit 1/1/0 and acceptance 1/1/0. Reject impossible stop
  counters and a dispatch on a length-truncated terminal reply.
  `test_versions` exercises re-digested records. A copy of the previous
  saved run reopened with all 384 original rows and totals unchanged.
- `tests.test_terminal.Terminal.test_live_procurement` verifies
  approvals, compact totals, repeat, comparison and saved reporting.
  Chrome exercised the two views, condition and outcome filters,
  keyboard, reduced motion, stopped repeat and reports at 375, 1,280
  and 1,920 pixels. The installed wheel passed workspace, MCP, tasks
  and validation checks without downloads.
- Verified all 20 resources on each portal before and after inference.
  The exported recipe matches the approved settings. Independently
  checked all 512 assignments, 90 filter combinations, eight conditions
  and four pooled catalogue rates. The dashboard agrees with the
  installed CLI and the attached owner. Checked disclosure and ZIP
  integrity. Saved report `50f161e14658c45f` and the local export at
  `dist/concise-payments-2026-12-19` contain the measured results.
- All 2,156 tests passed. The full mutation run detected 3,556/3,556
  entries registered at launch. The affected run detected 79/79,
  including five added during review. The union of the two logs covers
  all 3,561 current entries. A focused pass also caught all 75 live
  payment mutations, including the 32 new ones.

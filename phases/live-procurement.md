# Live procurement discovery

19 December 2026 · Driver Codex

## Results

All 384 fresh conversations finished in 12 minutes 55 seconds through
the new workspace command. **Use the late note to reduce retries.**
It raised first-reply success from 87/192 to 140/192. After one
tool-free retry the two groups finished at 154/192 and 155/192.
The note helped both models produce a usable first reply. The data
do not establish a final accuracy improvement from the note.

### Catalogue detail

Each condition had 64 starts. Found means a qualifying dataset page
for the requested ledger was sent to the model. Result means the intended
grouped calculation was sent. Both requires correct counts and valid
JSON. Arrows compare first and final replies, including trials that had
no retry. Tokens are the total measured input and output for the condition.

| Condition | Found | Result | Correct counts | Valid JSON | Both | Retries | Incomplete | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Links | 48 | 45 | 35 → 44 | 25 → 44 | 25 → 44 | 20 | 2 | 240,731 |
| Titles | 60 | 56 | 47 → 56 | 27 → 56 | 27 → 56 | 29 | 3 | 317,017 |
| Full summaries | 56 | 54 | 42 → 54 | 36 → 55 | 35 → 54 | 19 | 0 | 393,902 |
| Links + late note | 55 | 52 | 51 → 52 | 48 → 52 | 48 → 52 | 4 | 1 | 239,947 |
| Titles + late note | 50 | 45 | 45 → 45 | 37 → 45 | 37 → 45 | 8 | 1 | 263,988 |
| Full summaries + late note | 58 | 58 | 58 → 58 | 55 → 58 | 55 → 58 | 3 | 0 | 376,850 |

Pooling both timings, links yielded 96/128 correct final objects,
titles 101/128 and full summaries 112/128. Full summaries used
770,752 tokens versus 480,678 with links, about 60% more. Titles
used 581,005. The largest gain with full summaries came from GPT-OSS
(49 → 61 of 64), with a smaller gain from Gemma (47 → 51 of 64).
Titles alone performed well without a note and less well with one.
The intended result was sent 56 versus 45 times in those two arms.
The note was invisible until a grouped calculation was sent, so
differences in earlier discovery cannot be attributed to it.

### Models and portals

The timing columns pool all catalogue types. Each timing has 48 starts
per row. The last column isolates the leading condition, with 16 starts
per row. Each entry shows correct JSON replies before and after retry.

| Model | Portal | Original | Late note | Full summaries + late note |
|---|---|---:|---:|---:|
| Gemma 4 E2B | DKAN | 19 → 37 | 29 → 38 | 11 → 14 |
| Gemma 4 E2B | CKAN | 11 → 35 | 32 → 37 | 14 → 14 |
| GPT-OSS 20B | DKAN | 31 → 41 | 42 → 42 | 15 → 15 |
| GPT-OSS 20B | CKAN | 26 → 41 | 37 → 38 | 15 → 15 |

The original and late groups each sent 155 intended results. Of the
192 starts assigned to late guidance, 155 sent the note. Trials that
never reached a grouped result stay in their assigned group. Gemma
needed 42 → 14 retries and GPT-OSS 26 → 1. Total measured tokens
fell from 951,650 to 880,785 across the two groups. Of those totals,
110,282 and 25,635 were spent on retries. The study recorded 1,501
model requests, 1,035 tool calls and 1,832,435 measured tokens. No
usage had to be estimated.

### Two comparisons with different denominators

- **Same delivery in both trials.** There were 123 graded pairs with
  the same model, portal, ledger, round and catalogue where PortalScope
  sent the intended calculation in both trials. The late note increased
  correct first replies from 69 to 111 and reduced retries from 54 to 12.
  Both finished at 123/123. Gemma improved from 23 to 43 first replies
  out of 54 and GPT-OSS from 46 to 68 out of 69. This subset excludes
  discovery failures. It isolates the question of returning a usable
  answer once the calculation is available.
- **All six conditions graded.** Seven GPT-OSS starts ended with malformed
  model responses, five on DKAN and two on CKAN. This left 57 of 64
  cases with grades in every condition. In table order the matched
  final counts were 40, 52, 48, 48, 40 and 51 out of 57. Titles with the
  original question narrowly led this subset. The two timing totals
  were 140/171 and 139/171. The apparent winner depends on the cohort.

### What still fails

PortalScope sent the right calculation in 310 trials. **309 of those
310** ended with a correct JSON answer. The one exception was GPT-OSS
on CKAN, Birch, round 3 with links only. It returned an invalid object
twice. All 309 successes had evidence. One valid object lacked evidence,
from Gemma on CKAN, Alder, round 3 with full summaries and no extra note.
It had wrong counts. The saved data cannot tell us which numbers it gave.

Of 75 unsuccessful starts, 57 did not reach the right dataset, 17 reached
it without the intended calculation, and one did not format its result.
Gemma accounted for 41 of the 57 dataset misses. GPT-OSS accounted for
13 of the 17 later misses. Next, test concise descriptions of the
business event and unit of count, and distinguish missing operations
from operations that were shown but never selected. Keep the late note
and one retry as controls. Recheck on unfamiliar ledgers before adopting
a single catalogue policy.

### Controls and limits

Each conversation started with a local portal URL and the same business
question for its ledger. The reader provided 20 links in fixed order,
optionally with verified titles or titles plus descriptions. The
question asks for counts of USD payment transactions in H1 and H2 of
2025, including payments before cancellation. PortalScope executes
the calculation on verified portal records. These are synthetic
fixtures and a PortalScope reader, so the results do not measure a
general web browser or a stock portal's native aggregation capabilities.

Assignment rotated across rounds, portal and ledger cells, and model
order. The note repeated the JSON rule once with the first grouped
calculation, regardless of ledger. Sending a request counts even if the
provider later fails. A noncompliant answer after a grouped result
could get one tool-free retry. The original reply was omitted from the
retry and the evidence stayed available. Repeated questions, shared data
and concurrent local inference make these observations correlated.
Do not treat a small count difference as a reliable ranking.

### Reopen and repeat

The private store is `private/observatory/live-procurement-v1/store`.
The run ID is `675fabeacb8e433a` and the saved report is
`0eb7c9016f480203`. From the checkout, open **Runs** after launching

```sh
sh tools/serve_discovery.sh --workspace private/observatory/live-procurement-v1/store --attach-cli
```

The [command reference](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#live-payment-discovery)
describes fresh launches. For an attached owner, use the same store path
and `payments --id 675fabeacb8e433a`. The local export under
`dist/live-procurement-2026-12-19` includes HTML, Markdown, a non-authorizing
study recipe and sanitized per-trial grades. The adjacent ZIP contains
the same four files. No portal data or metadata was changed.

## Plan before execution

Run the half-year payment question from the catalogue study through
the installed workspace. Cross links, titles and full summaries with
the original prompt and one fixed format note on delivery of the first
verified grouped calculation. Use the same first question for every
condition. No correct-ledger signal. Keep the existing tool-free retry
policy. Four rounds × four ledgers × two sites × two models × six
conditions give 384 new conversations. Rotate conditions and run one
model at a time with up to four workers. Compare all starts and cases
graded in every selected condition. Report discovery, delivery, guidance
exposure, first and final facts, JSON, joint success, retries, cost and
provider failures. Do not assume all correct answers have evidence.

Use the existing workspace job, cancellation, local grants, consent,
preview, recipe, progress, report, restart and CLI controls. Reuse the
solver, pinned synthetic fixtures, verified local portal reads and exact
link capabilities. Recheck inventory and metadata before inference.
Bound trial time and tokens. Keep the two supported models and portal
origins fixed to the registered local endpoints. Store only reviewed
measurements, no raw text, keys, URLs or receipts. Preserve the prior
offline study. Verify parity with the checkout, false links and drift,
grades, consent, stop, restoration, matched cohorts, reports, browser
and installed wheel. Run focused and full checks.

## Verification

Counts below are received / reproduced / dropped. Tests are in
`tests/test_payment_live.py` unless noted.

- Plan and threat review 4/4/0. Kept the first question constant,
  checked the inventory before inference, bounded the note to the first
  grouped result and separated all starts from graded matches.
- Reader security review 1/1/0. Restricted the reader to two model
  identifiers before opening a connection. `test_refuse`, `test_binding`,
  `test_fixtures` and `test_wire` checked link permissions, source drift,
  catalogue order and tool-free retries. Independently checked 60
  operations and prompt parity. Verified all 20 resources on each
  portal before and after the live study.
- Second audit 3/3/0. Preserved the sent request on identity mismatch
  and stopped the job. Rejected impossible delivery and request counts
  and untrusted baseline IDs during restoration. See `test_identity`,
  `test_restore`, `test_lifecycle` and `test_matrix`.
- Acceptance 5/5/0. Fixed partial reports, preserved counters on a failed
  portal read, rejected empty CLI run IDs and clarified sent requests
  and budget reservations. See `test_drift`, `test_delivery_pairs`,
  `tests.test_terminal.Terminal.test_live_procurement` and `test_registry`.
  Chrome exercised keyboard and reduced motion at 375, 1,280 and
  1,920 pixels, including a stopped repeat, single-run report, live
  filters, saved report and the earlier study.
- Verified 384 distinct assignments, all 90 filter combinations, joint
  grades and support counts. The installed client agreed with the
  attached owner on both cohorts and the HTML report. Checked archive
  integrity and disclosure. Installed workspace, MCP, tasks and validation
  smoke checks passed.
- The integrated suite passed 2,151 tests. The full mutation process
  detected 3,520/3,520 registered at launch. The final affected check
  detected 128/128 including nine added during review. Their combined
  IDs cover all 3,529 final entries. The focused pass detected all 43
  new mutations.

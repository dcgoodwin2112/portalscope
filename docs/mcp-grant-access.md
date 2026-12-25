# Does MCP improve answers on the same grant questions?

23 December 2026 · PortalScope 75208c3 · Local DKAN over HTTP and CKAN
over stdio · Gemma 4 E2B and GPT-OSS 20B

**Guided and MCP both helped agents reach the data. The clearest gain
was counting rows.** On the 54 question attempts with a grade from all
three methods, MCP gained four correct answers over Guided and lost
three. Gemma favored Guided and GPT-OSS favored MCP. This single table
does not establish an overall winner.

## What we tested

We selected six generated operations on the same 202-row synthetic
fiscal 2025 grant table, matching the question wording and fields apart
from installation identifiers. We checked each portal's six answer
fingerprints against the frozen fixture in `tests.ckan_guidance.sample`
and verified that both portals admitted every question again at launch.
The three routes were Direct native fetch, Guided native fetch with
the adapter guide, and the approved MCP profile. Each route had the
same question, grading rule and per-trial limits. No additional aggregate
tools, manual grading or private text traces were enabled.

Three unedited repeats rotated each method through each position.
To stay within request limits we ran two blocks per site and model.
Count, sum and minimum ran first, in order Gemma DKAN, GPT-OSS CKAN,
GPT-OSS DKAN, Gemma CKAN. Average, maximum and grouped counts used
the reverse order. Each block scheduled 27 trials with 200 direct
requests, 84 protocol messages including setup, one-second portal
pacing, 3,600 seconds and two million run tokens. Each trial allowed
eight tools, 12 replies and 4,096 tokens per reply. Both models had
32,768-token contexts and used local sampling defaults.

## All 216 attempts

| Method | Correct | Wrong | No answer | Stopped | Matched correct |
|---|---:|---:|---:|---:|---:|
| Direct | 2/72 | 3 | 65 | 2 | 2/54 |
| Guided | 17/72 | 30 | 13 | 12 | 17/54 |
| MCP | 20/72 | 30 | 15 | 7 | 18/54 |

Every trial started. Of 195 graded attempts, 39 were correct.
Eighteen stops reached the reply token limit, two reached the tool
limit and one timed out. A no-answer grade counts as a miss. A stop
removes that question, model, site and repeat from the common comparison.
Only 20 of 36 Gemma triplets and 34 of 36 GPT-OSS triplets matched.
Two correct MCP maximum answers fell outside the matched set.

| Model and portal | Direct · Guided · MCP correct out of 18 each | Matched attempts | Matched correct in the same order |
|---|---|---:|---|
| Gemma · DKAN | 0 · 4 · 5 | 9 | 0 · 4 · 3 |
| Gemma · CKAN | 0 · 4 · 3 | 11 | 0 · 4 · 3 |
| GPT-OSS · DKAN | 0 · 4 · 6 | 17 | 0 · 4 · 6 |
| GPT-OSS · CKAN | 2 · 5 · 6 | 17 | 2 · 5 · 6 |

Guided gained 15 correct answers and MCP gained 16 against Direct
with zero losses each on matched attempts. Both met the predeclared
direction check for each model. Net gains were positive for all three
repeat numbers on both portal and transport pairs. By repeat, Guided
gained 4, 5 and 6 and MCP gained 5, 5 and 6. By first, middle and last
position, scheduled correct counts were 1, 0, 1 for Direct, 6, 7, 4
for Guided and 7, 7, 6 for MCP, each out of 24. Repeated answers on
fixed data are dependent. These numbers are descriptive.

## Where the gains came from

| Question | Verified answer | Direct | Guided | MCP |
|---|---|---:|---:|---:|
| Row count | 202 | 1/12 | 12/12 | 11/12 |
| Sum | $96,494,500 | 0/12 | 0/12 | 0/12 |
| Average | $477,695.54 | 0/12 | 0/12 | 0/12 |
| Minimum | $13,000 | 0/12 | 0/12 | 0/12 |
| Maximum | $991,500 | 1/12 | 4/12 | 9/12 |
| Grouped counts | 45, 54, 45, 58 | 0/12 | 1/12 | 0/12 |

Grouped order was Competitive, Continuation, Cooperative agreement,
Formula. Of 11 format-compliant grouped responses, ten had incorrect
facts. Only GPT-OSS with Guided on CKAN got both right. Some other
trials have no fact or format grade. Across all questions the two
assisted routes each produced 30 wrong answers, compared with three
on Direct. Their higher success counts came alongside many fewer
abstentions. Publishers should measure both behaviors.

## What the visibility counters establish

Direct recorded HTTP 404 on 104 of 116 sent fetch requests. Guided
recorded 89 HTTP 200 and four HTTP 400 responses. A nonempty successful
tool preview followed by another reply occurred in 9 of 72 Direct,
71 of 72 Guided and 70 of 72 MCP attempts. A later reply cannot establish
model attention or what survived context handling.

| Field-question trials, 60 per route | Direct | Guided | MCP |
|---|---:|---:|---:|
| At least one measured non-null target value delivered | 6 | 57 | 59 |
| Correct among those with a measured value | 1/6 | 5/57 | 9/59 |
| At least one measured preview clipped | 1 | 16 | 0 |
| At least one measured page with a positive offset | 0 | 4 | 2 |

No single measured preview contained all 202 target values. A missing
measurement is unknown. Pages can overlap. A filtered total or a sorted
response could support a calculation without returning every row.

GPT-OSS through MCP got the maximum right six times and the minimum
wrong six times. Each of these trials had one measured 100-row page
with 100 amounts. The frozen fixture places the maximum at position
88 and minimum at 188. The measurements do not identify individual
rows or verify portal ordering. On CKAN each Guided minimum attempt
with GPT-OSS returned 202 rows, but just 111 amounts fit. A short
response and a clipped response warrant different interventions.

## Decision

Claude Fable 5.2 reviewed the design before launch and independently
interpreted anonymized totals afterward. Its budget critique led to
smaller blocks. Both reviews favored counterbalancing row positions
before generalizing. Swap the two extremes in local copies, keep the
questions and answers fixed, verify actual return order, and record
whether each target reached the message using a local presence flag.
Keep the output limit fixed in this test. Study a larger limit
separately to avoid confounding the result. Compare against verified
whole-table operations in a separate experiment.

No production endpoints, portal edits or hosted model trials were used.
The eight private runs were reopened offline and checked against their
saved reports and the common comparison in the installed CLI. The
dashboard showed the corresponding MCP page evidence on each run.

The [follow-up experiment](grant-order.md) tested the two positions
with direct observations of target delivery on both portals.

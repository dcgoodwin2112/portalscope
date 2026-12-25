# Does grant order change what an agent can answer?

23 December 2026 · Local DKAN and CKAN · Gemma 4 E2B and GPT-OSS 20B

**Moving the target award from row 188 to row 88 produced 24 gains,
no losses and 46 ties in 70 graded comparisons.** Both models improved
on both portals. The move also crossed the usual first page and the
preview cutoff. We cannot isolate an effect of position within a page.

## What changed

In the [preceding study](mcp-grant-access.md), GPT-OSS with MCP got
the largest grant right six times and the smallest grant zero times.
The maximum was early in the table. We swapped both complete awards in
new local copies. The questions, answer keys and other 200 rows stayed
fixed. The original order puts the maximum at 88 and minimum at 188.
The exchanged order reverses both. Positions are one-based.

We verified the native order of all 202 rows before and after each
block. A 100-row request included position 88 alone of the two. When
requesting all 202, the 20,000-character preview kept 119 whole rows
on DKAN and 111 on CKAN. A later request can still reach position 188.
We measured each preview directly.

The [protocol](../phases/grant-order.md) pairs the same question,
method, model, portal and repeat. It alternates the starting order.
All 432 trials started, with three attempts per combination. In paired
accuracy, wrong and no answer count as misses. Both attempts must
have a grade. In paired delivery, both attempts must have a measured
preview followed by a reply. These populations differ. Each entry
below compares row 88 with row 188 on the stated denominator.

| Model and portal | Correct at 88 vs 188 | ID and value at 88 vs 188 | At least the value at 88 vs 188 |
|---|---:|---:|---:|
| Gemma · DKAN | 6 vs 0 of 17 | 6 vs 0 of 12 | 12 vs 0 of 12 |
| Gemma · CKAN | 3 vs 0 of 17 | 6 vs 2 of 12 | 11 vs 2 of 12 |
| GPT-OSS · DKAN | 5 vs 0 of 18 | 7 vs 0 of 11 | 9 vs 0 of 11 |
| GPT-OSS · CKAN | 10 vs 0 of 18 | 11 vs 0 of 12 | 12 vs 0 of 12 |
| **Both models** | **24 vs 0 of 70** | **30 vs 2 of 47** | **44 vs 2 of 47** |

The minimum gained 7 on each portal. The maximum gained 4 on DKAN and
6 on CKAN. Each operation had 35 graded pairs. The earlier target
gained 13 when tested first and 11 when tested second. Gains by attempt
were 10, 10 and 4. The three repeats are dependent.

## What reached the agent

| Method | Correct at 88 vs 188 | ID and value at 88 vs 188 | At least the value at 88 vs 188 |
|---|---:|---:|---:|
| Direct | 1 vs 0 of 23 | No measurable pairs | No measurable pairs |
| Guided | 10 vs 0 of 23 | 24 vs 2 of 24 | 24 vs 2 of 24 |
| MCP | 13 vs 0 of 24 | 6 vs 0 of 23 | 20 vs 0 of 23 |

MCP showed Gemma the early value in 11 of 12 measurable pairs.
None confirmed a complete row with its ID. Gemma still answered
6 of 12 early MCP questions correctly. GPT-OSS with MCP scored 4/6
on early maxima and 3/6 on early minima. Both models missed every
late MCP extreme. Direct had 45 unknowns in 48 scheduled attempts.

| Strongest observation per attempt | At 88 | At 188 | Correct across both |
|---|---:|---:|---:|
| Complete row with matching ID and value | 32 | 2 | 16/34 |
| Value only | 14 | 0 | 8/14 |
| Exact value beyond native preview cutoff | 0 | 5 | 0/5 |
| No match in measured previews | 3 | 42 | 0/45 |
| Unknown | 23 | 23 | 0/46 |
| **Scheduled** | **72** | **72** | **24/144** |

All 24 correct extrema answers had matching value evidence. Across
the 48 deliveries, 24 were correct, 23 wrong and one stopped. Only
13 of 27 graded pairs that gained a full ID match from a measured
miss also gained a correct answer. A match cannot establish use.
A page without a measured match cannot rule out an unmeasured call.
MCP drops whole rows before measurement, so their identities are
unknown. The strict native cutoff category is separate.

Two CKAN examples make the distinction concrete.

- In all three Guided minimum attempts with GPT-OSS on the original
  copy, the requested page included the value past the preview cutoff.
- On Guided maximum attempts 1 and 3 with Gemma on the exchanged copy,
  the agent requested 100 more rows at offset 100. Both second pages
  delivered the expected ID and amount. Both answers were wrong.

## Controls and uncertainty

Two controls crossed the predefined warning threshold of one correct
answer per 12 attempts. Row-count accuracy rose from 1 to 3 with
Direct and 6 to 11 with MCP. Guided stayed at 12. All seven gains went
from no answer to correct. Six lacked confirmed total delivery on the
original copy. All seven received a total on the exchanged copy.
Six were on CKAN, where the exchanged copy ran first for this block.
Three Gemma CKAN MCP gains followed unsuccessful row queries in the
original arm. The records do not establish why those queries failed.

Guided grouped counts rose from 3 to 4. Both other routes scored
zero. Sum and average had no successes, providing little information
about stability. Across controls, the exchanged copy won 8, lost 0
and tied 110 graded pairs. The control variation cautions against
attributing every improvement to the swap. Different resource IDs,
call choices and sampling variation remain possible contributors.
Both extrema improved in opposite copies, which a single favored
copy alone would not explain.

| All operations | Correct | Wrong | No answer | Interrupted |
|---|---:|---:|---:|---:|
| Direct | 5 | 4 | 134 | 1 |
| Guided | 41 | 58 | 25 | 20 |
| MCP | 30 | 62 | 38 | 14 |
| **Total** | **76** | **124** | **197** | **35** |

The 35 interruptions include 24 reply-token limits, 9 tool-call
limits, one data limit and one malformed provider reply on a Guided
grouped question. Two interrupted extrema pairs were excluded from
paired accuracy. We did not rerun trials based on their outcome.

## Decision

Codex and Fable independently found the planned descriptive signal
for both operations on both portals. Fable emphasized the boundary
crossing and the failed controls. We agree that the experiment
demonstrates sensitivity to row order under these access limits.
It does not isolate why a model missed a delivered value or rank
portals generally.

First repeat the count check with unchanged copies and reverse the
execution order on each site. Then compare positions 12 and 88 on the
same page and 95 and 105 across a 100-row page boundary. Keep the
preview and output limits fixed and verify actual page sizes.
Compare verified whole-table operations separately. Avoid optimizing
a portal by putting likely answers first.

The [follow-up study](grant-boundary.md) repeated the counts and compared
positions 12, 88, 95 and 105 with direct target evidence.

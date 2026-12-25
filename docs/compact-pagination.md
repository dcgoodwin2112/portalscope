# Can a page warning help agents find the smallest grant?

16 December 2026 · PortalScope AI Agent Observatory · Local DKAN and CKAN

**Both models chose the dedicated minimum operation on the first call
in all 32 attempts where it was available. All 32 answers were correct.**
The models skipped the page entirely, so the combined setup gave us
no evidence that a warning added anything to that result.

The first ten awards have a minimum of $299,000. The smallest award in
the full table is **$13,000**, at row 188 of 202 in source order.

## When agents chose their first request

| Model | Portal | Compact | + Page warning | + Tools | + Both |
|---|---|---:|---:|---:|---:|
| Gemma 4 E2B | DKAN | 0/4 | 0/4 | 4/4 | 4/4 |
| Gemma 4 E2B | CKAN | 0/4 | 0/4 | 4/4 | 4/4 |
| GPT-OSS 20B | DKAN | 3/4 | 4/4 | 4/4 | 4/4 |
| GPT-OSS 20B | CKAN | 4/4 | 4/4 | 4/4 | 4/4 |
| **Both** | **Both** | **7/16** | **8/16** | **16/16** | **16/16** |

Each column starts with compact rows. The two middle columns add one
change apiece. Scores count all four scheduled attempts per cell,
including a missing answer. These are fresh runs, separate from the
[earlier comparison of full and compact records](compact-responses.md).

### What changed for Gemma

With compact responses alone, Gemma answered $299,000 in all eight
attempts. Each answer matched the minimum of the first ten records.
The existing field example reached the model every time.

With the warning and no dedicated operations, Gemma received a warning
in all eight attempts. Six continued past the first ten awards.

| Portal | Records received across each attempt, in run order | Correct |
|---|---|---:|
| DKAN | 30, 202, 10, 10 | 0/4 |
| CKAN | 40, 20, 30, 60 | 0/4 |

The counts above measure distinct source positions. We checked each
page against the ordered fixture and counted overlapping positions
once. The 202-record case started with ten, then fetched the entire
table from offset zero. All 202 amounts fit within the preview.
Gemma produced no gradable answer. The other seven attempts ended
with incorrect numbers.

On CKAN, one answer was $58,250 after four pages. The lowest amount in
the first 40 rows was already $16,500. This example illustrates two
separate problems. The agent had yet to reach the actual minimum, and
its answer also missed the smallest amount in the data it had received.

### What changed for GPT-OSS

The warning configuration scored 8/8 against 7/8 for compact alone.
Only **one** of those eight warning-enabled trials delivered a warning.
It followed a one-row request on DKAN. The model then fetched a native
minimum, a path that also succeeded without the warning. In the other
seven trials the model fetched all 202 amounts. The score difference
does not establish a warning effect.

The compact-only miss on DKAN was $16,500. The model had received all
202 values, including $13,000. The same wrong number appeared in the
earlier study when the preview was cut short. The answer alone cannot
tell us where the failure occurred.

## How much work the models did

| Setup | Tool calls | Input tokens | Correct |
|---|---:|---:|---:|
| Compact | 21 | 50,216 | 7/16 |
| + Page warning | 36 | 104,858 | 8/16 |
| + Tools | 16 | 27,332 | 16/16 |
| + Both | 16 | 27,332 | 16/16 |

These are totals for 16 scheduled attempts per setup, summed across
all model turns. The combined setup used about **74% fewer input tokens**
than the warning alone and **46% fewer** than compact alone. Repeated
fetches carry prior pages into the next request. These figures describe
input volume, without assigning a dollar cost or a latency improvement.

## When the agent starts with the first page open

Because the agents bypassed the warning whenever tools were available,
we ran **16 additional checks**. Each conversation started with a
prepared fetch of ten actual records. We held the first page and tool
definitions fixed on each portal, changing only the warning. Both models
had all five operations and could make further requests or answer.

Each model chose `min` as its next action in all eight of its checks.
Both sites scored 4/4 with the warning and 4/4 without it. These checks
are separate from the main scores because the first fetch was supplied.
They show that an already-open page did not prevent either model from
using the operation in this test.

## What was tested

- We reused the [grant minimum question](model-aggregates.md), identical
  synthetic awards, exact whole-dollar grading and locally served
  `google/gemma-4-e2b` and `openai/gpt-oss-20b` with 32,768-token contexts.
  Each model ran two blocks of two attempts per portal and setup.
  The second round reversed the block order. The models started with
  different setups. The 64 main conversations were independent of the
  follow-up histories.
- The private client kept only `amount_usd` in ordinary grant records,
  preserving the envelope, order, existing field examples, ten-row API
  example and native defaults. It kept the 20,000-character field cap,
  eight-call budget and ordinary fetch tool. The field example already
  said that a page was a sample and described the native aggregate API.
- On a nonempty partial page with an exact total, the warning appeared
  first in the JSON data. The ten-record version read “10 of 202 records
  returned. This page alone cannot establish the minimum across all
  records. Request limit=202 and offset=0 to check all records.”
  This wording is specific to a minimum question and a small fixture.
- The tools exposed sum, average, minimum, maximum and grouped counts.
  The models chose which to call. The client checked the table and field
  and issued the corresponding native DKAN expression or CKAN SQL query.
  We verified all five operations against the fixture, and scored only
  the minimum question here.
- We matched tool messages to subsequent model replies, checked
  recorded page coverage and separately verified each dedicated
  minimum response. One scalar returned by the server counts as a
  whole-table calculation. It does not mean 202 rows reached the model.
  A delivered message cannot establish which values the model used.

## Presenting the evidence

In the private Observatory comparisons, select **Gemma**. Compare
the page warning alone with the warning plus tools. Both sides use
compact responses.

1. Open **DKAN, round 1, attempt 2**. On the left, check data visibility
   for the second fetch. All 202 amounts reached the model. The final
   response had no gradable answer. On the right, inspect the single
   `min` call and its $13,000 result.
2. Open **CKAN, round 1, attempt 1**. The four page offsets are 0, 10,
   20 and 30. Ask whether any of those pages could contain row 188.
   Switch to the aggregate call and show the returned value.

For whole-table questions, make the operation easy to discover before
the first fetch. Keep compact rows and explicit page counts for tasks
that need individual records. This small local test does not measure
general accuracy on other questions or production portals. Neither
portal nor the shipped client was modified.

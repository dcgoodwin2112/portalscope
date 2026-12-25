# Did the grant example reach the agent?

15 December 2026 · PortalScope AI Agent Observatory · Local CKAN and LM Studio

**GPT-OSS answered correctly in four of four attempts with the example
and fields first, up from zero of four without the example.** With records
first it went from zero to two. Gemma received the example in all eight
changed attempts on the same question. It returned three wrong answers and
hit a limit five times. For Gemma, no question and attempt finished
in all three runs of either order.

For this table, test a compact column description before long record lists.
Measure both delivery and completion before treating the change as a fix.

The [DKAN replication](dkan-guidance-tracked.md) compares the same two
questions and models on both portals.

## What changed

The test asked two questions about the same 202 synthetic grant awards.
The control asks how many awards the table holds. The harder question
asks how many different amounts were awarded. Two pairs of awards share
amounts, so the second answer is **200**.

We tried one piece of guidance in the `amount_usd` column. It explains
that amounts can repeat, gives an example of a distinct query and tells
the reader to use the exact total. We compared the original column note
with the expanded note, then tested the original note again. We did that
in two response orders.

- **Records first** preserves CKAN's response order on this fixture.
- **Fields first** moves the column definitions ahead of the records in
  the agent's tool result. The same reordering applies to the baseline,
  expanded note and repeat. Moving the definitions changes how many rows
  fit in the agent's preview. Compare the notes within each order.

All changes were applied in memory after the local fetch, before the
tool result was bounded. Nothing was written to CKAN. We verified all
202 rows in order and checked the original field description before each
run and after the last run. The grader read the unchanged portal.

## Results for distinct grant amounts

Each entry shows **correct / scheduled** with the number of completions
in parentheses. A wrong answer or an explicit decline counts as a completion.
A limit does not. The last column covers the four attempts with the example.

| Model | Order | Original note | With example | Restored note | In time |
|---|---|---:|---:|---:|---:|
| GPT-OSS 20B | Records first | 0/4 (4) | 2/4 (4) | 0/4 (4) | 2/4 |
| GPT-OSS 20B | Fields first | 0/4 (4) | 4/4 (4) | 0/4 (4) | 4/4 |
| Gemma 4 E2B | Records first | 0/4 (0) | 0/4 (0) | 0/4 (0) | 4/4 |
| Gemma 4 E2B | Fields first | 0/4 (1) | 0/4 (3) | 0/4 (2) | 4/4 |

**Row-count control.** GPT-OSS got 24 of 24 right. Gemma finished one
of 24 and got it right. Its other 23 attempts hit the data limit. This
makes the Gemma result inconclusive for accuracy, even on the simpler task.

## Why the requested page size mattered

In the two unsuccessful GPT-OSS trials with the example in the original
order, the model asked for 1,000 rows. The full example ended at character
37,022. The fetch tool retains only the first 20,000 characters of that
field. The service answered successfully, but the model never received
the example and declined to answer.

In the other two attempts GPT-OSS requested limits of 0 and 100. The
example ended at characters 1,223 and 18,881 respectively. Both times
the model then requested distinct amounts and answered 200. With the
definitions first, the example ended by character 1,212 on all four
initial responses. All four attempts produced the right answer. Neither
restored baseline produced a correct distinct count.

This differs from the [earlier test](ckan-guidance-results.md), in which
GPT-OSS missed the example on every original-order attempt. The new
recordings show why a given portal response order can work for one
request and fail for another. The model chose the page size on each
attempt.

## Where Gemma stopped

With the example in the original order, Gemma requested 100 rows at offset
zero four times per attempt. Each request received HTTP 200. The example
reached the model, but the fourth result exceeded the 60,000-character
cumulative data allowance. That limit is separate from the 20,000-character
limit on a single field.

With the example and fields first, Gemma finished three attempts and got
all three wrong. The fourth hit the data limit. Across all 24 distinct-count
trials it made no matching distinct request. It reached the data limit 15
times and the reply token limit three times. Six attempts ended in a wrong
answer. In neither order did the same attempt finish across the original,
changed and restored runs. These results do not support a comparison of
Gemma's matched accuracy.

## How to present the evidence

Start with **Records first**, GPT-OSS and the question about different
amounts. Compare attempts 1 and 2 in the changed run. Open the delivery
stage in **Evidence** to see the input limit and the end of the example.
Then open **Fields first** and check **Baseline repeat**. Finally switch
to Gemma. Each model has its own baseline.

The Observatory overview counts **both** questions. Its common-pair
denominator includes only question and attempt pairs completed in all
three runs. The table above isolates the harder question and keeps
all four scheduled attempts, even when a reply reached a limit.

## Protocol and limits

- We used the local models `openai/gpt-oss-20b` and `google/gemma-4-e2b`
  with default sampling, the built-in CKAN adapter guide and only the
  guided fetch condition. Each question supplied the resource identifier.
  These trials do not test independent dataset discovery.
- Each model ran six blocks in the same order. We tested the original
  note, then the expanded note, then fields first with the original and
  expanded notes. We restored the original note with fields first, then
  restored records first. Each block used four fresh attempts per question.
  The earlier test interleaved one-attempt runs. Do not pool the studies.
- Each block allowed 200 portal requests, 2,000,000 tokens and 1,200 seconds.
  Each trial allowed 12 turns and eight tool calls, with 4,096 tokens per
  reply and a 60-second model request limit. The question file, answer
  fingerprints, prompt version and settings stayed fixed.
- Each run used `tasks --trace --track-guidance` and the complete example
  from [the grant pilot](../tests/ckan_guidance.py) on the table source.
  We verified the response model name, checked delivered text at the model
  boundary and matched the trace to the results and request log.
  A saved excerpt alone can omit delivered text.
- An example was in time if it reached a confirmed model turn by the
  first matching distinct request, or before the final reply if there
  was no matching request. The tracker recognizes the specific grant
  resource, `fields=amount_usd` and literal `distinct=true`. The previous
  audit also accepted other true spellings. A recorded request does not
  establish a successful response, and delivery does not establish use.
- The 96 scheduled trials produced 287 local model requests and 979,429
  recorded tokens. All 287 replies passed the server-reported name check.
  No hosted model or production site was used. Across both questions
  the full example appeared in time on 30 of 32 changed trials. All 64
  original and restored trials recorded the example as absent.

These are repeated attempts on one table. A single restored baseline
helps show variation during this session. It cannot rule out that the
model's choices, timing or other factors affected the result.

# Do better CKAN field notes improve agent answers?

15 December 2026 · PortalScope AI Agent Observatory · Local CKAN and LM Studio

**Adding an example to the amount column alone produced no additional correct answers.**
When PortalScope showed field descriptions before the records, GPT-OSS 20B
answered correctly in four of four trials with the example and zero of four
without it. Gemma 4 E2B received the example in both layouts and never returned the correct count.

A [separate tracked replication](ckan-guidance-tracked.md) found that
GPT-OSS sometimes requested a smaller page and received the example even
in the original order. The study below retains its original results.

## What the models got right

The harder question asks how many different amounts were awarded. The answer
is **200**. Each cell includes all four scheduled trials, including unanswered
questions and replies that reached a limit.

| Model | Order in the response | Original note | Note with example | Example reached the model in time |
|---|---|---:|---:|---:|
| GPT-OSS 20B | Original CKAN order | 0/4 | 0/4 | 0/4 |
| GPT-OSS 20B | Fields first | 0/4 | 4/4 | 4/4 |
| Gemma 4 E2B | Original CKAN order | 0/4 | 0/4 | 4/4 |
| Gemma 4 E2B | Fields first | 0/4 | 0/4 | 4/4 |

“In time” means the example was in the input to a model turn before the
model issued its first distinct request, or before it finished if it never
issued one. The input to the turn that issued the request counts. A model
can receive the example and ignore it.

Both models got the control question right in **32 of 32 trials**. The table contains 202 awards, and two pairs of awards share amounts.

## What happened on the harder question

- **GPT-OSS, standard order.** Without the example it declined three times
  and gave a wrong answer once. With the example it declined four times.
  It asked for at least 1,000 rows each time. The records filled the
  20,000-character tool result before the amount note appeared.
- **GPT-OSS, fields first.** It declined all four times with the original
  note. With the example it made a second DataStore request for distinct
  values and answered 200 all four times. Each success took two tool calls,
  compared with one for each baseline attempt.
- **Gemma, standard order.** It gave four wrong answers with the original
  note. It received the example in all four revised trials, gave two wrong
  answers and reached the reply limit twice.
- **Gemma, fields first.** With the original note it gave three wrong answers and hit the reply limit once. With the example it gave two wrong answers and hit the limit twice. It never requested distinct values in either layout.

Qwen3.8 27B and Qwen3 Coder Next each timed out on both questions during
their first baseline run. The experiment stopped a model after an entire
run failed at the provider. These four timeouts are recorded separately.
There is no before-and-after comparison for either Qwen model.

## How the test worked

The [offline pilot](../phases/ckan-guidance.md) supplies the exact note and
the two questions. The local CKAN DataStore matched all 202 generated grants,
including their order. The grader re-established both answers through CKAN
for each run and the question fingerprints remained identical.

PortalScope used the normal guided fetch condition and left the built-in
CKAN guide alone. For the treatment, an experiment wrapper appended the
example to the existing `amount_usd` field's `info.notes` in matching
DataStore responses in memory. The live database and grader remained unchanged.
The note passed through the same untrusted-data handling and display limits
as other portal text. Delivery was checked at the model input because the
saved trace excerpt can be shorter.

The original comparison kept CKAN's response order. After observing that
GPT-OSS missed the example on large pages, we ran a separate exploratory
comparison. Where records came first, the wrapper moved the `fields` entry
ahead of `records` in both versions. It checked that parsing either ordering
gave identical data. Only the extra note differed between the arms of that
comparison. Reordering a long response changes which records fit in the
preview, so compare the notes **within** each order.

Each comparison ran original, revised, revised, original twice. Each run
used fresh conversations for both questions, one attempt each, up to 60
portal requests per run, eight tool calls per question, 4,096 tokens per
reply and 60 seconds per model request. Sampling used the local defaults.
The models were `openai/gpt-oss-20b` and `google/gemma-4-e2b`.
The 64 scheduled trials for these two models and four additional Qwen
timeouts ran locally. No paid API or production site was involved.

## What to test next

Give agents a compact view of the column definitions before long record
lists. Test that change on more tables and questions before recommending a
portal-wide change. These repetitions measure two models on one synthetic
table. The second comparison was prompted by the first result. Neither
comparison establishes a general improvement for CKAN sites.

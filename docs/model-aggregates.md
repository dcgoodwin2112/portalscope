# Can agents calculate across the whole table?

16 December 2026 · PortalScope AI Agent Observatory · Local DKAN and CKAN

**Correct answers rose from 29/80 to 71/80 when the models could call
dedicated aggregate tools.** In 160 fresh conversations, Gemma gained
the most, from 2/40 to 32/40. GPT-OSS started higher and went from
27/40 to 39/40. Both sites showed gains for both models.

| Question | Small pages and guidance | Same setup plus tools |
|---|---:|---:|
| Sum | 7/16 | 16/16 |
| Average | 4/16 | 16/16 |
| Minimum | 2/16 | 16/16 |
| Maximum | 6/16 | 16/16 |
| Grouped counts | 10/16 | 7/16 |

**One result needs special care.** The models got all 64 numeric
questions right with tools. The grouped score fell from 10 to 7.
After seeing the first formatting misses, we separately checked every
unsuccessful grouped reply for a complete set of correct counts. All
nine tool-condition misses contained the correct counts. Eight Gemma
replies gave labeled values. One GPT-OSS reply gave the ordered numbers.
All nine lacked the required answer line. The extra check accepted only
a complete list in the specified order or all four correct label-value
pairs without additional prose. It recovered no additional baseline
answer. The primary grades above remain unchanged.

The appropriate operation was the first choice in 78 of 80 tool trials
and its result reached the model in all 80. GPT-OSS corrected its
choice twice on DKAN. Once it asked for the maximum before the minimum.
Once it asked for the sum and tried regular fetch before asking for
the average. Tool calls fell from 208 to 85 across equal schedules.
Reported input tokens fell from 697,247 to 144,627, about 79% fewer.

For a stakeholder walkthrough, start with the DKAN minimum below. Then
show a grouped reply. These examples separate two decisions for a portal
team. The agent needs a way to compute across all the records, and the
receiving application needs a way to read the answer reliably.

## Why GPT-OSS kept reporting $16,500 on DKAN

Try the [interactive Digital Twin](reference.md#dkan-minimum-digital-twin)
to move the preview boundary and compare the recorded outcomes.

On all four baseline minimum questions, GPT-OSS first requested 10,000
rows. DKAN rejected that request with HTTP 400. The next request asked
for 500 rows. The site returned all 202, but PortalScope limited each
field in the model input to 20,000 characters. GPT-OSS answered
**$16,500** every time.

We repeated both observed 500-row request forms against the unchanged
fixture. The reconstructed responses matched the recorded lengths of
35,213 characters before clipping and 20,000 after. The first 113
amounts fit in the preview. Their minimum was exactly $16,500. The true
minimum of **$13,000** was on row 188. This reconstruction explains
how an accurate API response can lead to a plausible wrong answer.
It does not establish the model's reasoning.

## What happened in Gemma's conversations?

Gemma chose the right operation first and received the matching result
on all 40 attempts with the tools available. It needed one call each
time. Every sum, average, minimum and maximum earned credit. All eight
grouped replies named the correct categories and counts but included
labels and omitted the required answer marker. All eight remained
in the denominator as missing answer lines.

With the baseline, Gemma received the relevant field example in all
40 attempts. On DKAN it twice followed a ten-row page with a query
that returned all four groups and answered in the required format.
Those were its two baseline successes. On CKAN, the fetch tool refused
at least one request in ten of twenty baseline attempts. A refused
request never reached the site. Five CKAN attempts reached the
eight-call limit. One DKAN attempt hit the reply token limit.

### The page-size problem persisted

The first ten grants total **$4,829,500**. All 202 grants total
**$96,494,500**. Gemma reported the smaller number twice in the
first DKAN baseline round.

Across both sites, **27 of Gemma's 32 wrong baseline answers** matched
a calculation on a partial page the model received. In 25 cases the
recorded award IDs matched the first ten grants in order. We counted
matches only when a complete page could be read from the saved
excerpt and a later model reply confirmed delivery. A matching value
alone cannot establish how the model calculated it.

## Results by question

Each cell shows correct answers out of four scheduled attempts. The
baseline includes a small page and field examples. The tool condition
also offers all five functions. The same questions and grading rules
apply throughout.

### Gemma 4 E2B

| Question | DKAN baseline | DKAN tools | CKAN baseline | CKAN tools |
|---|---:|---:|---:|---:|
| Sum | 0/4 | 4/4 | 0/4 | 4/4 |
| Average | 0/4 | 4/4 | 0/4 | 4/4 |
| Minimum | 0/4 | 4/4 | 0/4 | 4/4 |
| Maximum | 0/4 | 4/4 | 0/4 | 4/4 |
| Grouped counts | 2/4 | 0/4 | 0/4 | 0/4 |
| All five | 2/20 | 16/20 | 0/20 | 16/20 |

### GPT-OSS 20B

| Question | DKAN baseline | DKAN tools | CKAN baseline | CKAN tools |
|---|---:|---:|---:|---:|
| Sum | 4/4 | 4/4 | 3/4 | 4/4 |
| Average | 3/4 | 4/4 | 1/4 | 4/4 |
| Minimum | 0/4 | 4/4 | 2/4 | 4/4 |
| Maximum | 3/4 | 4/4 | 3/4 | 4/4 |
| Grouped counts | 4/4 | 4/4 | 4/4 | 3/4 |
| All five | 14/20 | 20/20 | 13/20 | 19/20 |

## Where attempts ended

A missing answer means the grader found no usable answer line. A
limit means the attempt stopped at a configured budget. Each group
below has 20 scheduled attempts.

| Model | Site | Tools offered | Correct | Wrong | No answer | Limit |
|---|---|---|---:|---:|---:|---:|
| Gemma 4 E2B | DKAN | No | 2 | 17 | 0 | 1 |
| Gemma 4 E2B | DKAN | Yes | 16 | 0 | 4 | 0 |
| Gemma 4 E2B | CKAN | No | 0 | 15 | 0 | 5 |
| Gemma 4 E2B | CKAN | Yes | 16 | 0 | 4 | 0 |
| GPT-OSS 20B | DKAN | No | 14 | 6 | 0 | 0 |
| GPT-OSS 20B | DKAN | Yes | 20 | 0 | 0 | 0 |
| GPT-OSS 20B | CKAN | No | 13 | 2 | 3 | 2 |
| GPT-OSS 20B | CKAN | Yes | 19 | 0 | 1 | 0 |

## Tool choice and delivery

First means the first requested tool matched the question. Received
means the matching operation returned an independently verified
result that reached a subsequent model turn with a confirmed reply.
The example columns track the relevant field note, which only appears
on regular table responses. Each column counts attempts out of 20.

| Model | Site | Example in baseline | Example with tools | Matching tool first | Matching result received |
|---|---|---:|---:|---:|---:|
| Gemma 4 E2B | DKAN | 20/20 | 0/20 | 20/20 | 20/20 |
| Gemma 4 E2B | CKAN | 20/20 | 0/20 | 20/20 | 20/20 |
| GPT-OSS 20B | DKAN | 20/20 | 1/20 | 18/20 | 20/20 |
| GPT-OSS 20B | CKAN | 20/20 | 0/20 | 20/20 | 20/20 |

## Calls and tokens

Totals include all scheduled attempts. Input tokens include repeated
conversation history. Run time and token usage can vary by model.

| Model | Site | Tools offered | Tool calls | Model replies | Input tokens | Output tokens |
|---|---|---|---:|---:|---:|---:|
| Gemma 4 E2B | DKAN | No | 23 | 43 | 57,275 | 33,463 |
| Gemma 4 E2B | DKAN | Yes | 20 | 40 | 37,448 | 7,417 |
| Gemma 4 E2B | CKAN | No | 71 | 91 | 218,130 | 66,301 |
| Gemma 4 E2B | CKAN | Yes | 20 | 40 | 37,288 | 7,663 |
| GPT-OSS 20B | DKAN | No | 60 | 80 | 206,792 | 8,540 |
| GPT-OSS 20B | DKAN | Yes | 25 | 45 | 38,623 | 2,869 |
| GPT-OSS 20B | CKAN | No | 54 | 73 | 215,050 | 8,155 |
| GPT-OSS 20B | CKAN | Yes | 20 | 40 | 31,268 | 1,935 |

## What we tested

We reused the synthetic FY 2025 grants from the [distinct-count
study](gemma-distinct-count.md). This is a new set of questions. The
earlier scores are separate. Each new question named the table ID and
the field. All 202 awards count, including those that share an amount.

| Question | Independently computed answer |
|---|---:|
| Sum of award amounts | $96,494,500 |
| Average award amount, rounded to cents | $477,695.54 |
| Smallest award | $13,000 |
| Largest award | $991,500 |
| Counts by award type | Competitive 45, Continuation 54, Cooperative agreement 45, Formula 58 |

The grouped question required all four counts in the order shown.
The two 45s mean that swapping those two labels alone would be
undetectable. The four counts add up to 202.

### Two ways to answer

**Baseline.** The model could fetch URLs. PortalScope showed an API
example with a 10-row limit. A local wrapper added that limit to
requests for the grant table only when the limit was absent. The model
could override it. Field definitions appeared first. The amount field
included a native sum example and the names of the other functions.
The award type field carried a separate grouping example. These examples
were available in regular table responses, outside the initial prompt.

**Tools available.** We kept the same setup and offered five additional
functions from the start. Each took a table ID and field. The model
could choose freely among all six tools, including ordinary fetch.
A successful operation used one read-only request through PortalScope's
fetch tool and returned a field name plus the result. The grouped tool
returned a mapping of category names to counts. The average tool rounded
to cents. The prototype accepted only the study table and the relevant
field for each function.

| Tool | DKAN query | CKAN query |
|---|---|---|
| `sum` | Sum expression on amount | SUM(amount_usd) |
| `average` | Average expression on amount | AVG(amount_usd) |
| `min` | Minimum expression on amount | MIN(amount_usd) |
| `max` | Maximum expression on amount | MAX(amount_usd) |
| `grouped_counts` | Group by award type and count award IDs | COUNT(award_id) GROUP BY award_type |

DKAN used the datastore query endpoint. The scalar responses had
one result and a separate count of 202 source rows. The grouped query
returned four groups. CKAN used its locally enabled
`datastore_search_sql` action. The dedicated functions selected fixed
queries. Both APIs already supported the calculations on these fixtures.
The experiment added no permanent endpoint or runtime feature.

### Protocol and checks

We used local Gemma 4 E2B and GPT-OSS 20B through LM Studio with the
same guided-fetch prompt, per-trial budgets and default sampling.
Each of the 40 model, portal, operation and setup combinations had four
fresh conversations across two rounds. Each round had two attempts.
Gemma ran baseline, tools, tools, baseline on DKAN and the reverse on
CKAN. GPT-OSS used the opposite order on each portal. The models ran
sequentially. Each trial allowed 12 turns, eight tool calls, 4,096
tokens per reply and 60,000 data characters, with a 20,000-character
preview per field.

The primary score counts correct answers out of all scheduled attempts.
Limit stops and missing answers stay in the denominator. PortalScope
requires a final answer line. The numeric grader used zero tolerance,
including for the average rounded to the nearest cent. Group counts had
to appear as four space-separated numbers in the requested order.
A separate review of grouped replies checked for correct values in a
different format. It did not change the grades.

Before each block and after each model, we checked all rows against
the seeded data, verified the original metadata and compared all five
API results with independent calculations. We checked model identities,
request origins, trace hashes, tool names and arguments, results, and
the subsequent model replies. The standard tracker followed the amount
note. For each question a separate check looked for the relevant full
example in the bounded input on a turn that received a reply. A model
that chose an aggregate directly could succeed without seeing either
field example.

### Limits

These results describe two local models and one known table with no
missing values in the tested fields. They do not measure discovery,
unfamiliar schemas, hosted models, or production sites where SQL may
be disabled. Four trials per cell are useful for finding repeatable
failure modes. They give limited precision for estimating future
accuracy. The treatment combines tool names, descriptions, query
construction, rounding and compact results. The study cannot identify
the separate contribution of each.

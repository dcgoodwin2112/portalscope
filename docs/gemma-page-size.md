# Does a smaller page help Gemma answer grant questions?

15 December 2026 · PortalScope AI Agent Observatory · Local DKAN and CKAN

**Yes for counting awards. Counting distinct amounts remained unreliable.**
When Gemma left the page size to the portal and received a field example,
changing the default to ten rows raised correct award counts from 0/8 to 8/8. It got only one of eight distinct counts right with the smaller
default. The original responses led to a limit stop on every attempt.

The agent often specifies its own limit. When PortalScope's guide showed
ten instead of 100 and the default was also ten, Gemma got all 16 award
counts right across both sites, combining runs with and without the field
example. It got one right in the corresponding 16 initial attempts with
the original default and 100-row guide. On the harder question it often
gave the size of a single page.

For this workflow, show a small initial request in the API guide and check
the default separately. Before relying on the agent for aggregates, test a
direct distinct-count operation that returns a clearly named scalar. Use a
separate grading question for the full count and keep incorrect answers
visible alongside execution limits.

The 144 scheduled trials produced **30 correct answers**, 30 wrong answers,
one response without an answer and 83 stops at a limit. Of the stops,
77 exhausted the data allowance and six reached the reply token limit.
We verified 463 model replies against the saved trials. The complete field
example reached Gemma in all 96 attempts that included it. Only two of
the 48 distinct-count attempts with a note matched our check for the
suggested query. Both were on CKAN and both answered correctly.

The [follow-up experiment](gemma-distinct-count.md) repeats the 10-row
setup and adds an optional distinct-count tool on both portals.

## Distinct amounts · expected answer 200

Each score counts correct answers out of four scheduled attempts. Finished
includes wrong answers and nonanswers. The guide column gives the page
size in the sample URL. The field example is the separate note on how to
count distinct values.

| Default | Guide | Field example | CKAN correct | CKAN finished | DKAN correct | DKAN finished |
|---|---|---|---:|---:|---:|---:|
| Native | 100 | No | 0/4 | 1/4 | 0/4 | 0/4 |
| Native | 100 | Yes | 0/4 | 3/4 | 0/4 | 0/4 |
| 10 | 100 | No | 0/4 | 1/4 | 0/4 | 0/4 |
| 10 | 100 | Yes | 0/4 | 2/4 | 0/4 | 0/4 |
| 10 | 10 | No | 0/4 | 4/4 | 0/4 | 4/4 |
| 10 | 10 | Yes | 1/4 | 4/4 | 0/4 | 4/4 |
| Native | omitted | Yes | 0/4 | 0/4 | 0/4 | 0/4 |
| 10 | omitted | Yes | 1/4 | 4/4 | 0/4 | 4/4 |
| Native again | 100 | Yes | 0/4 | 2/4 | 0/4 | 0/4 |

## Award count · expected answer 202

| Default | Guide | Field example | CKAN correct | CKAN finished | DKAN correct | DKAN finished |
|---|---|---|---:|---:|---:|---:|
| Native | 100 | No | 0/4 | 0/4 | 1/4 | 1/4 |
| Native | 100 | Yes | 0/4 | 0/4 | 0/4 | 0/4 |
| 10 | 100 | No | 0/4 | 0/4 | 1/4 | 1/4 |
| 10 | 100 | Yes | 1/4 | 1/4 | 1/4 | 1/4 |
| 10 | 10 | No | 4/4 | 4/4 | 4/4 | 4/4 |
| 10 | 10 | Yes | 4/4 | 4/4 | 4/4 | 4/4 |
| Native | omitted | Yes | 0/4 | 0/4 | 0/4 | 0/4 |
| 10 | omitted | Yes | 4/4 | 4/4 | 4/4 | 4/4 |
| Native again | 100 | Yes | 0/4 | 0/4 | 0/4 | 0/4 |

## A default only applies when the request leaves room for it

On these sites, Gemma normally sees an example URL with `limit=100`.
When we changed only the default to ten and kept that URL, **none of
106 matching table requests used the default**. This covers both
questions on both portals, with and without a field example. Of those
requests, 105 specified 100. One specified a different limit. A small
difference in scores between those blocks cannot be credited to the
new default.

We also ran the same two questions with an example URL that specified
no limit, keeping the field example in both blocks. This lets us compare
the original default and ten rows without editing the example URL between
them.

**When the guide left the page size open, the default mattered.** With
the field example held fixed, Gemma omitted the limit on all 32 first
requests in this comparison. The two portals initially returned 100 and
202 records. All 16 attempts stopped at a limit. With the default set to
ten, all 16 finished. Gemma got **8 of 8** award counts and **1 of 8**
distinct counts right. Six distinct-count attempts returned 10, and one
gave no answer. The one correct answer followed a CKAN distinct request.

DKAN's original response placed the count after all 202 records, beyond
the preview. On the row-count question the verified input included 202
as the count in zero of four attempts under the original DKAN default and
four of four with the ten-row default. CKAN's total was visible in all
four attempts under both defaults. Visibility alone cannot explain CKAN's
change in performance.

There were no attempts that finished on both sides of this particular
comparison. A paired accuracy difference is therefore undefined. The
figures above report outcomes for all scheduled attempts, so the change
in completion remains visible.

### Which requests used the default?

The table below includes only runs with a field example. First requests
are the first matching grant-table requests across both questions. The last
column counts all matching requests, including follow-ups. Native means
the portal handled an omitted limit as usual.

| Portal | Default | Guide | First requests with no limit | First responses with 10 rows | All requests using the new default |
|---|---|---|---:|---:|---:|
| CKAN | Native | 100 | 0/8 | 0/8 | 0/26 |
| CKAN | 10 | 100 | 0/8 | 0/8 | 0/20 |
| CKAN | 10 | 10 | 0/8 | 5/8 | 1/12 |
| CKAN | Native | omitted | 8/8 | 0/8 | 0/29 |
| CKAN | 10 | omitted | 8/8 | 8/8 | 10/10 |
| CKAN | Native | 100 repeat | 0/8 | 0/8 | 0/24 |
| DKAN | Native | 100 | 0/8 | 0/8 | 0/32 |
| DKAN | 10 | 100 | 0/8 | 0/8 | 0/31 |
| DKAN | 10 | 10 | 0/8 | 8/8 | 0/8 |
| DKAN | Native | omitted | 8/8 | 0/8 | 0/24 |
| DKAN | 10 | omitted | 8/8 | 8/8 | 8/8 |
| DKAN | Native | 100 repeat | 0/8 | 0/8 | 0/32 |

## What the calls showed

On the award-count question, all eight attempts with the 10-row guide
and the field example made one table request apiece and answered 202.
The same number was visible to Gemma in every initial baseline attempt
with the field example. Those eight attempts continued to fetch data
and stopped at the cumulative data limit.

On DKAN, all four distinct-count attempts with the 10-row guide and
the field example returned **10** after one request. Each request
returned ten records. The note reached the model, but it never made
the suggested grouped request in those attempts. Removing the note
produced the same four answers.

On CKAN, the one successful attempt in that configuration initially
asked for 1,000 rows and got all 202 back from the server. Its next
request returned ten. The third request asked for distinct amounts and
omitted the limit. The small default supplied ten values and the API
gave a total of 200, which Gemma reported correctly. The other three
answers were 10, 10 and 18. One success in four tries is weak evidence
for improvement.

When we restored the original default and the 100-row guide with the
field example at the end, Gemma again got zero of eight award counts
and zero of eight distinct counts right. All eight control attempts
hit the data limit. The repeat checks variation on the same data within this study.

## How we tested it

We used local Gemma 4 E2B in LM Studio and the [same grant study](dkan-guidance-tracked.md)
on both portals. Both questions named the dataset and table. One asks for
the **200 distinct amounts**, the other for **202 awards**. Each setting
had four fresh conversations for each question. We fixed the outcome in
advance as correct answers out of four scheduled attempts on distinct
amounts. We also measured the row count, stops, page sizes and delivery.
Finished includes a correct answer, wrong answer or a response without an
answer. Trials that hit a limit remain in the scheduled denominator.

Both local fixtures served the same synthetic records in the same order.
The CKAN endpoint returned 100 rows when the limit was absent. DKAN
returned all 202 rows on this table. A request for ten rows on either
site still returned the full count. Separate grouped or distinct requests
with that limit returned ten amounts and the correct count of 200.

We kept field definitions ahead of records in every block. Where present,
the field example was identical to the prior experiment on that portal.
The [CKAN example](ckan-guidance-tracked.md) uses a distinct query.
The [DKAN example](dkan-guidance-tracked.md#what-differs-on-dkan) uses a
grouping. The controls retained the original field metadata. A separate
change varied only the page size in PortalScope's built-in example URL.
It usually shows a limit of 100. We tried 10 and also omitted the limit
entirely. The 10-row default was simulated by adding a limit only to
valid requests for the grant table that lacked one. The local API then
returned a real page. We preserved explicit limits, other parameters and
the model's original request in conversation history. No response was
sliced to simulate pagination. Neither portal's settings or data changed.

The sequence for each site was native defaults with the field example,
10 rows in both places with and without the example, native without it,
the smaller default with an unchanged guide without and with the example,
then native and small defaults with the limit omitted from the guide
and the example present. Finally we restored the initial condition.
We alternated which portal ran first in successive blocks. The restored
block is reported separately to show variation. We kept the adapter
guidance and the column note separate throughout.

We used the existing guided-fetch task runner, with four attempts per
question, default sampling, up to 12 turns, eight tool calls, 4,096
tokens per reply, 60 seconds per model request and 60,000 characters
of cumulative data. A single field could show up to 20,000 characters.
Each block allowed 200 portal requests, 1,200 seconds and two million
tokens. The grader read the unmodified portal. We checked the original
rows, field metadata and counts before every block and after the study.
All traffic stayed on loopback. All model calls used the local server.

### Evidence and limits

The study distinguishes the limit the model requested, the rows returned
by the server and the data sent on a turn with a verified model reply.
A first response can be longer than the agent's preview. We checked the
complete field example in the actual input and matched the text of the
bounded grant response before crediting visibility of the count. The
additional measurements retain fixed categories and counts, without
copying raw request strings into the study summary.

Query matching covers the specific CKAN distinct flag and DKAN indexed
grouping syntax used in the field examples. Other forms and manual
counting may be missed. Delivery alone cannot establish use. The tests
cover one model on a single synthetic table, with four repeats per
question and condition in a fixed sequence. Changes to the built-in guide
change the agent's input. Results from those blocks describe the combined
setup. Only comparisons with the same guide test a portal default alone.

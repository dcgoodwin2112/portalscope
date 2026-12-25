# Counting grant amounts on DKAN and CKAN

15 December 2026 · PortalScope AI Agent Observatory

**With field definitions first, GPT-OSS found the 200 distinct amounts
in all four attempts with the example on each portal.** It got none right
without the example, including when we removed it again. With records
first it got one right on DKAN and two on CKAN.

The practical next step is to test a short query example alongside the
field definition before returning a long list of rows. Check separately
whether the agent received it, what it requested next and whether it
finished. These four-attempt blocks on one synthetic table cannot establish
a platform ranking or a general improvement.

## How many different amounts were awarded?

There are 202 grant awards. Two pairs share amounts, leaving **200 distinct
amounts**. The numbers below are **correct / scheduled**. Parentheses
show how many attempts finished, including wrong answers and nonanswers.
The last column counts confirmed deliveries of the full example in the
changed block. Compare the three scores within each row.

| Model | Order | Portal | Before | With example | Restored | Delivered |
|---|---|---|---:|---:|---:|---:|
| GPT-OSS 20B | Records first | CKAN | 0/4 (4) | 2/4 (4) | 0/4 (4) | 2/4 |
| GPT-OSS 20B | Records first | DKAN | 0/4 (4) | 1/4 (4) | 0/4 (4) | 3/4 |
| GPT-OSS 20B | Fields first | CKAN | 0/4 (4) | 4/4 (4) | 0/4 (4) | 4/4 |
| GPT-OSS 20B | Fields first | DKAN | 0/4 (4) | 4/4 (4) | 0/4 (4) | 4/4 |
| Gemma 4 E2B | Records first | CKAN | 0/4 (0) | 0/4 (0) | 0/4 (0) | 4/4 |
| Gemma 4 E2B | Records first | DKAN | 0/4 (1) | 0/4 (2) | 0/4 (0) | 4/4 |
| Gemma 4 E2B | Fields first | CKAN | 0/4 (1) | 0/4 (3) | 0/4 (2) | 4/4 |
| Gemma 4 E2B | Fields first | DKAN | 0/4 (0) | 0/4 (0) | 0/4 (0) | 4/4 |

## What GPT-OSS did differently

With the DKAN schema first, the example ended at character **580**.
In all four attempts the model received it, then issued a matching grouped
request and got a count of 200. Two of those attempts also encountered an
HTTP 400 along the way. Both recovered.

With records first, three DKAN attempts received the example. One answered
correctly without issuing the exact indexed query we tracked. In two others
the example ended at character 17,360, inside the preview, yet the model
gave no answer. In the remaining attempt an HTTP 400 preceded a response
where the example ended at character 34,493. The preview stopped at 20,000.
The Observatory marked that attempt unknown because of the earlier error.
Checking the actual input on confirmed turns showed no delivery.

On CKAN with records first, both attempts that received the example
returned 200. The other two never received the complete example. This
small difference between sites is worth investigating on more tables.
It does not isolate a platform effect.

## What happened with Gemma

The complete example reached Gemma in **eight of eight** changed
distinct-count attempts on each portal. On DKAN with records first, it
answered 100 and 33 and stopped twice at the cumulative data limit.
With the schema first, all four attempts stopped at that same limit.
Each made four table requests that returned HTTP 200. In each case the
fourth result would have exceeded the data allowance, so the tool did
not pass it on. No changed attempt matched the indexed grouping request.

On CKAN, five of the eight attempts stopped at a limit and the other
three gave wrong answers. The high rate of unfinished trials makes a
comparison of Gemma's accuracy unreliable. Test a smaller first page
and a short query example together next, retaining a small-page control
without the example to separate the effects.

The [page-size follow-up](gemma-page-size.md) tested that change on both
portals with Gemma, including a control with the limit omitted from the guide.

## Row-count control

| Model | Portal | Correct / scheduled | Wrong | No answer | Stopped at a limit |
|---|---|---:|---:|---:|---:|
| GPT-OSS 20B | CKAN | 24/24 | 0 | 0 | 0 |
| GPT-OSS 20B | DKAN | 24/24 | 0 | 0 | 0 |
| Gemma 4 E2B | CKAN | 1/24 | 0 | 0 | 23 |
| Gemma 4 E2B | DKAN | 3/24 | 0 | 0 | 21 |

Across the 96 saved DKAN attempts, 32 were correct, 7 were wrong,
15 ended without an answer and 42 stopped at a limit.
The recordings contain 297 local model requests and 991,618 recorded tokens.

## How the tests match

We replicated the [tracked CKAN experiment](ckan-guidance-tracked.md) on
a local DKAN 4 fixture. The models were `openai/gpt-oss-20b` and
`google/gemma-4-e2b` in LM Studio. Each got the same question wording,
apart from the portal identifiers, and the built-in guide for that API.
The table identifier was supplied. Independent discovery was outside this test.

For each model we ran six blocks, in the same order as CKAN. First came
the original response and then the example. Next came fields first without
and with the example. Finally we removed the example, first with fields
first and then with records first. Each block had four fresh attempts at
each of two questions. We kept wrong answers, nonanswers and stops in the
scheduled totals. Pairing for the interactive comparisons happens within
one portal, model and response order. Only attempts completed in all three
blocks enter the paired view. For each order on each portal, GPT-OSS had
eight such pairs across both questions. Gemma had none.

Each trial allowed 12 turns, eight tool calls, 4,096 tokens per reply,
60 seconds per model request and 60,000 characters of cumulative tool data.
The preview of an individual field was 20,000 characters. Each block allowed
200 portal requests, 1,200 seconds and two million tokens. The standard
task runner used guided fetch, the adapter guide, default sampling,
`--trace` and `--track-guidance`. No hosted model or production portal
was used.

### What differs on DKAN

The DKAN dictionary describes the amount in whole dollars. On this
installation the table response itself gives the field type without
that description. CKAN returned an existing field note. We left the
DKAN dictionary alone and added an example as the description of
`schema[TABLE_ID].fields.amount_usd` in the successful table responses
that included this field. We used this wording.

> Two grants can have the same amount. For the number of different amounts,
> add properties[0]=amount_usd&groupings[0]=amount_usd to the table query
> and read count. Use an exact total only. The number of records on one page
> can be smaller.

We checked the grouped query with a one-row page and a 500-row limit.
Both returned a count of 200. The larger response contained exactly the
200 amounts in the source. DKAN rejected a 1,000-row request on this
installation. CKAN accepted one in its study. DKAN also serialized the
amounts as digit strings. After accounting for that representation and
CKAN's extra row identifier, the 202 rows matched the same seeded sample
in order, including both repeated amounts.

DKAN normally returned `results`, `count`, `schema`, then `query`. We moved
only `schema` to the front in the second layout. The count stayed after
the rows. Moving or extending the schema can change how much other data
fits in the preview. All transformations took place in memory after a
successful fetch and before the preview was cut. The grader and the site
remained unchanged. We checked the original rows, field type and dictionary
before every recorded block and after the study.

### How delivery was checked

We tracked the complete example rather than a keyword and checked whether
it appeared in the tool messages sent on a turn with a verified reply.
An HTTP success alone cannot confirm this. The saved replay excerpt can
also be shorter than the text the model received.

The Observatory recognizes CKAN's distinct parameter. For DKAN we
separately checked the first sent request to the grant table with the
example's indexed property and grouping parameters, allowing standard
paging and response options. We recorded the turn, response status and
whether the returned count was 200, without saving unmasked query strings.
Other spellings, SQL and manual counting are outside this check. A missing
match cannot rule out another valid method. A note first seen after the
matching request is late. If no matching request occurred, we can confirm
delivery before a reply, but cannot tell whether the model used the note.

One launch of the GPT-OSS fields-first example block stopped with CLI
status 2 before producing any recording. We reran that entire block with
unchanged inputs. The cause and any work done during the interrupted
launch could not be recovered. The totals cover the 12 saved DKAN blocks
only. The CKAN results come from the earlier 12 recordings. We ran the two studies separately
in a fixed order.

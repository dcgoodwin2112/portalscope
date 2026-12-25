# Can Gemma choose the right count?

15 December 2026 · PortalScope AI Agent Observatory · Local DKAN and CKAN

**Adding an optional distinct-count tool raised correct answers from
1 of 16 to 16 of 16.** On the separate question about the total number
of grants, Gemma answered correctly in all 16 attempts with each setup.
The model chose which tool to use.

We ran 64 fresh trials. With small pages and field guidance alone,
Gemma returned the page size of 10 on 12 of the 16 distinct-count
attempts. Three produced no gradable answer and one returned 200.
All 16 received the field example. No trial stopped at a budget limit.

## Results by portal

Round scores count correct answers out of four scheduled attempts.
The delivery columns count attempts with confirmed delivery of the
tool result or the example on the amount field. A dash means the
operation was unavailable.

### Different amounts · expected 200

| Portal | Setup | Round 1 | Round 2 | Total correct | Tool chosen | Scalar received | Field example received |
|---|---|---:|---:|---:|---:|---:|---:|
| DKAN | Small pages + guidance | 0/4 | 0/4 | 0/8 | — | — | 8/8 |
| DKAN | Same + tool | 4/4 | 4/4 | 8/8 | 8/8 | 8/8 | 0/8 |
| CKAN | Small pages + guidance | 0/4 | 1/4 | 1/8 | — | — | 8/8 |
| CKAN | Same + tool | 4/4 | 4/4 | 8/8 | 8/8 | 8/8 | 0/8 |

### Award count · expected 202

| Portal | Setup | Round 1 | Round 2 | Total correct | Tool chosen | Scalar received | Field example received |
|---|---|---:|---:|---:|---:|---:|---:|
| DKAN | Small pages + guidance | 4/4 | 4/4 | 8/8 | — | — | 8/8 |
| DKAN | Same + tool | 4/4 | 4/4 | 8/8 | 0/8 | 0/8 | 8/8 |
| CKAN | Small pages + guidance | 4/4 | 4/4 | 8/8 | — | — | 8/8 |
| CKAN | Same + tool | 4/4 | 4/4 | 8/8 | 0/8 | 0/8 | 8/8 |

## What changed in the conversation?

Gemma chose the new tool as its first and only call in all 16 distinct
attempts where it was available. Each call supplied the right table and
field. We confirmed 16 successful native queries, 16 compact results in
the next model input and 16 correct final answers. The field note never
appeared in those conversations because Gemma went directly to the tool.

When asked for all awards with the same tools available, Gemma used
regular fetch instead. That is useful evidence of task selection. A row
count of 202 and a distinct count of 200 are both accurate for this
table, and the question determines which is relevant.

In the DKAN baseline, Gemma fetched a single page of ten records on
each of eight distinct-count attempts. It answered 10 all eight times.
With the tool it still made one call per attempt. The difference was
what it asked for and what came back.

In the CKAN baseline, Gemma requested 1,000 rows first on six of eight
attempts despite the 10-row example. The site returned all 202 on those
requests, exceeding the model's preview. Three attempts later received
an exact distinct total of 200 in the regular API response. Gemma
reported it correctly once. Twice it submitted no gradable answer.
Three other attempts encountered a portal error on a follow-up request
(two HTTP 409 responses and one HTTP 500). All attempts remain in the
results. This baseline includes the work of building a valid query as
well as reading the result.

## How much work did the model do?

These are totals across the eight distinct-count attempts per setting.
Input tokens include the full conversation on each turn, using local
model usage reports. The figures describe the observed requests and
carry no estimate of time or cost.

| Portal | Setup | Tool calls | Model replies | Input tokens | Output tokens |
|---|---|---:|---:|---:|---:|
| DKAN | Small pages + guidance | 8 | 16 | 20,632 | 11,027 |
| DKAN | Same + tool | 8 | 16 | 12,744 | 3,411 |
| CKAN | Small pages + guidance | 20 | 28 | 74,913 | 15,344 |
| CKAN | Same + tool | 8 | 16 | 13,032 | 3,915 |

Across both portals the distinct question took 28 tool calls with
small pages and guidance and 16 when the operation was available.
Reported input tokens fell from 95,545 to 25,776 (73% fewer). The larger
reduction came from CKAN, where Gemma often requested large responses.
On the award question, input tokens rose from 43,092 to 45,584 with
the extra tool available. Both setups used 16 calls for that question.

## What to show next

For a stakeholder demo, open one example where Gemma reports the page
size, then show it requesting the count directly. The practical change
is giving the agent a way to ask the portal for the operation it needs.
Both portals could already compute the result.

For the Observatory, show a direct tool call as its own route. A missing
field note can be expected when the model goes straight to the aggregate.
The next test should vary the field, include missing values and remove
the supplied table ID to check whether the agent can find the right
table and choose the right operation.

The [follow-up comparison](model-aggregates.md) tests five additional
operations on the same data with Gemma and GPT-OSS.

## How we ran the comparison

We used a local Gemma 4 E2B in LM Studio. On each site we asked the
same two questions about the same synthetic FY 2025 grant table. Each
question included its table ID. The distinct question also named
`amount_usd`. Separate conversations prevented one answer from carrying
over into another attempt.

**Small pages and field guidance.** We repeated the
[10-row guide with the field example](gemma-page-size.md#what-the-calls-showed).
The example URL requested 10 rows. The experiment supplied a 10-row
default on matching requests with no limit and respected explicit limits.
The portal served each page. Field definitions appeared first, with the
same platform-specific example of how to count distinct amounts.

**Same setup plus an optional tool.** We appended one function definition
to the tools available from the start. Gemma could still use ordinary
fetch. We left the question, API guide, field example, grader, sampling
and budgets unchanged. A direct tool call could bypass the field example,
which only appeared in ordinary table responses.

```text
distinct_count(table_id, field)
Count the number of different values of a field across the entire table.
Returns the field and its exact distinct_count.
```

The local prototype accepted only the fixture table ID and the amount
field. It issued one request through the existing fetch tool. CKAN used
`fields=amount_usd&distinct=true&include_total=true&limit=1` on
`datastore_search` and required a non-estimated total. DKAN used
`properties[0]=amount_usd&groupings[0]=amount_usd&limit=1` on the table
query and read the group count. Both returned one example value and
a count across the full table. The wrapper checked the response and
passed only the field name and observed count to Gemma.

```json
{"field": "amount_usd", "distinct_count": 200}
```

We verified the source rows and original field metadata before each
block and again after the study. We checked both live counts against
the set of distinct values in the 202 source records. A separate
test with an input count of 17 produced 17. The grader used the
unmodified portal. No hosted model calls or persistent changes to
either portal were needed.

### Reading the numbers

We fixed the order and primary measure before running. Each block
contained four attempts per question. DKAN ran the baseline, the tool
twice and the baseline again. CKAN ran the tool, the baseline twice
and the tool again. The primary outcome was correct distinct answers
out of eight scheduled attempts per condition per portal. We counted
every scheduled trial in the denominator and used the total number of
awards as a control. Earlier studies are separate.

We retained the previous 12-turn, eight-call, 4,096-token reply and
60,000-character data limits. To verify tool use we checked the decoded
model choice, the matching portal request, the scalar in the trace and
its inclusion in a subsequent input that received a model reply. We
measured delivery of the field example separately.

This experiment measures the effect of offering the named operation
together with its description and compact result. It cannot isolate how
much each contributed. The operation was an experimental PortalScope
wrapper over the two local APIs. Neither platform gained a new endpoint.
The findings cover one model, one synthetic table with a known ID and
one nonempty numeric field without missing values. They leave discovery,
unfamiliar schemas and larger or nullable datasets untested.

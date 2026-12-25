# Can agents find the smallest grant when each row contains only the amount?

16 December 2026 · PortalScope AI Agent Observatory · Local DKAN and CKAN

**Correct answers rose from 2/16 to 9/16** when the test client kept
only the amount in each returned record. GPT-OSS accounted for six of
the seven additional successes. Gemma usually stopped at the first page.

The same 202 synthetic awards appear on both sites. The smallest award,
**$13,000**, is on row 188 in the verified source order. We asked for
the minimum across all awards in whole dollars.

## When agents chose their own requests

| Model | Portal | Full records | Amount only |
|---|---|---:|---:|
| GPT-OSS 20B | DKAN | 2/4 | 4/4 |
| GPT-OSS 20B | CKAN | 0/4 | 4/4 |
| Gemma 4 E2B | DKAN | 0/4 | 0/4 |
| Gemma 4 E2B | CKAN | 0/4 | 1/4 |
| **Total** | **Both** | **2/16** | **9/16** |

Each cell includes four scheduled attempts across two rounds. One GPT-OSS
full-record trial on CKAN reached the eight-call limit. It remains in
the denominator. The other 31 trials submitted numeric answers. The
tracked amount-field example reached a subsequent turn in all 32 trials.

### What the visibility measurements explain

- **A page can fit and still omit the answer.** In all 15 Gemma misses,
  the model asked for 10 rows, received all 10 amounts and answered
  $299,000. That is the first page's minimum. Its one success involved
  two requests for 1,000 rows on CKAN. Both delivered the same 202
  amounts. Repeated rows count only once when describing the table.
- **A complete response can lose the answer in the preview.** Five GPT-OSS
  full-record trials returned all 202 rows but included just 113 complete
  amounts on DKAN or 104 on CKAN in the prepared field. All five answers
  were $16,500, the minimum of each visible prefix. All five compact
  GPT-OSS trials that received 202 amounts answered $13,000.
- **A direct calculation can avoid the page entirely.** On DKAN, GPT-OSS
  used the native minimum expression successfully in two full-record
  trials and three compact trials. Each returned one result with a
  separate source count. These trials also contribute to the scores, so
  the overall improvement cannot be attributed entirely to clipping.

The models made 27 tool calls with full records and 23 with compact
records. Reported input tokens fell from 90,192 to 58,956 across the
two equal schedules, about 35%. Output tokens rose from 10,931 to
13,736. These totals include changes in the models' request paths.

## When both models received the same requests

To separate finding the data from reading it, we ran an additional
diagnostic after seeing different request paths. The test supplied
each model with a history of two real fetches, first 10 rows and then
a request for 500 rows at offset zero. The second response held all
202 awards. Each model produced a fresh final reply without further
tools. These 16 replies are separate from the 32 trials above.

| Model | Portal | Full records | Amount only |
|---|---|---:|---:|
| GPT-OSS 20B | DKAN | 0/2 | 2/2 |
| GPT-OSS 20B | CKAN | 0/2 | 2/2 |
| Gemma 4 E2B | DKAN | 0/2 | 1/2 |
| Gemma 4 E2B | CKAN | 0/2 | 2/2 |
| **Total** | **Both** | **0/8** | **7/8** |

Seven full-record answers were wrong and one lacked a gradable answer.
One compact DKAN reply from Gemma was wrong despite having all values.
Complete input gives the model a chance to answer correctly. It cannot
guarantee success.

| Portal | Full field length | Amounts that fit | Compact field length | Amounts that fit |
|---|---:|---:|---:|---:|
| DKAN | 35,213 characters | 113/202 | 6,556 characters | 202/202 |
| CKAN | 37,725 characters | 104/202 | 6,752 characters | 202/202 |

The cutoff was 20,000 characters per field. These CKAN measurements
include the local portal's metadata and the study guidance. The shorter
scripted CKAN example fits 112 amounts. Preview counts depend on the
actual response and its order.

## Presenter notes

In the private [Observatory comparisons](reference.md#table-data-visibility),
**Before** means full rows and **After** means amounts only. The order of
execution was counterbalanced. Use the comparison selector to switch models.

1. Open DKAN round 1, GPT-OSS, attempt 2, call 2. Both requests ask
   for 500 rows. Point to the change from 113 to 202 complete amounts
   and from a wrong answer to a correct one.
2. Open CKAN round 2, GPT-OSS, attempt 1, call 1. Both requests ask for
   1,000 rows. The full preview loses 98 amounts. The compact preview
   includes every amount.
3. Switch to Gemma on DKAN. All 10 amounts fit on both sides. Ask
   how an agent can tell that 192 awards remain outside its page.

For whole-table statistics, test a clearly documented, direct
[minimum operation](model-aggregates.md). For row-level questions,
make field selection and pagination easy to discover. Test the two
changes separately so the portal team can see which one helps.

## Protocol and limits

The question, zero-tolerance grade and amount-field notes came from the
[aggregate study](model-aggregates.md). The question named the table and
field. LM Studio served both models locally with a 32,768-token context
and default sampling. The guided-fetch example used 10 rows. Explicit
limits went to the portal unchanged and an omitted limit retained the
portal default. Both conditions offered only ordinary fetch. Native
aggregate expressions remained available through that tool.

A private experiment wrapper placed the same guidance first in both
conditions. In the compact condition it projected ordinary grant rows
to `amount_usd` after fetching and before preparing model input. It
retained the envelope, field metadata, record order and counts. Special
queries were left intact. Neither portal was edited. This tests a client
transformation and does not measure network savings from a native API.

Each block contained two fresh trials. GPT-OSS ran full, compact,
compact, full on DKAN and the reverse on CKAN. Gemma used the opposite
order on each portal. Each trial allowed 12 turns, eight tool calls,
4,096 tokens per reply and 60,000 data characters. We used
[`--track-data` and `--track-guidance`](tasks.md#tracking-data-visibility)
together, checked tool messages at the model boundary and matched them
to replies. The separate fixed-history check used the same preview
builder, data tracker and grader. The study verified source rows and
order against the seeded table before making claims about row 188.
Recorded delivery cannot establish which values informed a model's
decision. The sample covers one question, one table and two local models.

# Which differences survive controlled delivery?

24 December 2026 · PortalScope 0.14i · [Design and checks](../phases/grant-fixed.md)

## Counts on the local MCP profiles

**Give Gemma the smaller count tool when users opt in.** With the same
descriptions, removing the optional column selector eliminated all 127
refused row calls for Gemma. GPT-OSS saw the total on every attempt
with both tools and lost one correct answer per portal. Leave the
existing choices available and defaults unchanged.

We tested Gemma 4 E2B and GPT-OSS 20B through the local workspace. In
each cell below, both tools faced the same four 202-row grant tables
with three attempts in each of two waves. The second wave reversed
the order within each pair. Each arrow goes from count guidance v1
to minimal count v1. A refusal here is a tool call blocked by the
client. A model declining to answer is a separate outcome.

| Model and portal | Attempts with refusals / 24 | Refused calls | Confirmed total / 24 | Correct / 24 | Gained / lost |
|---|---:|---:|---:|---:|---:|
| Gemma · DKAN | 20 → 0 | 62 → 0 | 22 → 24 | 21 → 24 | 3 / 0 |
| Gemma · CKAN | 19 → 0 | 65 → 0 | 21 → 24 | 20 → 22 | 2 / 0 |
| GPT-OSS · DKAN | 1 → 1 | 1 → 1 | 24 → 24 | 24 → 23 | 0 / 1 |
| GPT-OSS · CKAN | 2 → 2 | 2 → 2 | 24 → 24 | 22 → 21 | 2 / 3 |
| Combined | 42 → 3 | 130 → 3 | 91 → 96 | 87 → 90 | 7 / 4 |

All 130 standard refusals included an empty column list. The three
remaining refusals used invalid limits. These came from GPT-OSS on
different attempts from the three standard refusals. There was one
returned tool error per arm. Four standard attempts hit the tool cap,
all with Gemma. All 192 trials started. None used another table.
A confirmed total requires a measured matching page reporting 202
followed by another model reply. It cannot prove use of that total.

The scheduled gain was three answers. On the 92 pairs that reached a
grade in both arms the gain was one (87 → 88, five gained and four
lost). After a refusal, agents still answered correctly on 34/42
standard and 2/3 minimal attempts. With the smaller schema all six
misses were non-answers despite delivery of the total. GPT-OSS
explicitly declined three times under minimal and once under standard.
Gemma never explicitly declined. We did not keep raw replies to
diagnose the other non-answers.

| Model | Attempts affected in waves 1 and 2 | Correct in waves 1 and 2 | Tool calls | Reported input + output tokens |
|---|---|---|---:|---:|
| Gemma | 17 → 0 and 22 → 0 | 20 → 23 and 21 → 23 | 172 → 50 | 246,158 → 96,308 |
| GPT-OSS | 2 → 2 and 1 → 1 | 23 → 22 and 23 → 22 | 66 → 78 | 104,570 → 153,638 |

The prespecified Gemma refusal target passed on both portals and in
both waves. GPT-OSS reached the exact two-answer loss boundary and
used more tokens. Across both models, running first yielded 44 → 46
correct and running second yielded 43 → 44. On the identical-order
original, left and right copies, Gemma scored 11 → 12, 8 → 11 and
11 → 11 out of 12. GPT-OSS scored 11 → 11, 12 → 10 and 11 → 11.
On the exchanged copy both models scored 12/12 with minimal, after
11/12 for Gemma and 12/12 for GPT-OSS. The same underlying grants
appear repeatedly. Small differences in accuracy need fresh data
before we generalize.

### Why the CKAN comparison can be blank

The portable comparison reader omits CKAN MCP pairs because the
stdio program arguments and environment are deliberately withheld.
The model comparison may say there are no shared graded completions.
The study used the private local launch schedule and records. All
32 CKAN runs shared the same approved configuration and binding.
We checked identical settings outside the intervention and identical
admissions in every pair. The generic reader still withholds those
pairs. The DKAN MCP and both fixed-page comparisons were available.

## What happened when every page was supplied?

**The running-value reminder did not preserve early evidence.** Even
with every earlier value still present, the answer often changed
incorrectly. The reminder helped in some cases where a *new* extreme
arrived on page two. The overall difference of two more correct
answers hides that distinction.

We exchanged the complete rows holding the unique minimum and maximum
between positions 95 and 105. We checked the full native order and
the digest of each cumulative numeric input across sites, arms and
questions. At row 95, the first correct answer must stay unchanged.
For the row 105 tasks, the first 100 rows have a different, unique
extreme at row 14 or 20. At 200 rows the answer must change.
The last two rows never change the key.

Each checkpoint was an independent tool-free request with all numeric
pages supplied so far. Only the reminder changed within a pair.
The model saw neither its previous answers nor grades. Each prefix
used exact numeric grading. Every full-table checkpoint agreed with
the normal workspace grader. The exercise measures whether the model
can find the right value again when the context grows. It cannot
establish internal memory or independent browsing ability.

| Position and instruction | Correct at 100 | At 200 | At 202 | Correct start and finish / correct starts | Correct finish / correct at 200 |
|---|---:|---:|---:|---:|---:|
| 95 · Neutral | 17/24 | 6/24 | 6/24 | 6/17 | 4/6 |
| 95 · Reminder | 14/24 | 6/24 | 5/24 | 4/14 | 5/6 |
| 105 · Neutral | 23/24 | 23/24 | 17/24 | 16/23 | 17/23 |
| 105 · Reminder | 19/24 | 18/24 | 20/24 | 17/19 | 17/18 |

Of 13 early pairs with both starts correct, 5 neutral and 4 reminder
finals were correct. The early target of three additional correct
finals and better paired retention failed. At 105, both starts were
correct in 18 pairs and a successful update lasted to the final reply
in 12 → 17. Among pairs correct at 200 in both arms, final accuracy
was 4 → 4 of 5 at 95 and 14 → 16 of 17 at 105. These are selected
subsets. Each arm had 20/48 attempts correct at all three checkpoints.

| Model and portal | Correct at 95 / 6 | Correct at 105 / 6 | Total / 12 | Gained / lost |
|---|---:|---:|---:|---:|
| Gemma · DKAN | 0 → 0 | 4 → 4 | 4 → 4 | 1 / 1 |
| Gemma · CKAN | 0 → 0 | 3 → 4 | 3 → 4 | 2 / 1 |
| GPT-OSS · DKAN | 2 → 3 | 4 → 6 | 6 → 9 | 3 / 0 |
| GPT-OSS · CKAN | 4 → 2 | 6 → 6 | 10 → 8 | 0 / 2 |

There were 96 scheduled trials and 288 replies. Of those replies,
174 were correct, 77 wrong, seven non-answers and 30 truncated.
All truncations were Gemma's. We kept later checkpoints after a
truncated response. With neutral instructions 38/48 sequences
avoided truncation at every checkpoint, versus 32/48 with the reminder.
Five neutral and eight reminder final replies hit the output cap.
Including those as scheduled misses gives 23 → 25 of 48, six gains
and four losses. The 36 pairs with completed finals scored 22 → 23,
four gains and three losses. No scheduled attempt was rerun.

Gemma missed all 24 early finals, with 14 wrong and ten truncated.
GPT-OSS got 23/24 early starts and 11/24 early finals correct without
any truncations. Its 23 correct starts produced ten correct finals.
An output cap alone cannot account for the pattern. Section totals
are repeated observations of the same grants on two local profiles.
They cannot rank the two platforms or establish a general advantage.

## Reproduction and next steps

Use the [workspace guide](../src/opendata_agent_check/workspace/guide.md)
with the local grant fixtures, the [historical count schedule](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/tools/grant_retention.py)
and the [two-arm page schedule](../tools/grant_pagination.py).
For counts, C/D select count guidance and X/Y select minimal count.
For BA/BZ, off selects fixed pages and on adds the reminder. Three
attempts per question and condition, local models with 32,768 context
and 4,096 output tokens, no raw traces. No public calls or server edits.

1. For table-wide extrema, compare a verified aggregate with a
   deterministic reduction of page-level results. Record coverage
   and how many locally correct page answers survive the reduction.
   Keep a separate arm for independent browsing.
2. Test the smaller count signature on unfamiliar tables with different
   totals. Track GPT-OSS invalid limits, explicit declines and token
   use separately before considering any default change.

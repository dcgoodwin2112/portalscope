# Did explicit pagination help agents find the right grant?

23 December 2026 · PortalScope 0.14g · Local synthetic data

**Keep next-page guidance optional.** It helped both models find a
grant after the first 100 rows. It also hurt accuracy when the grant
was already on that page. Across both positions the change was two
extra correct answers in 144 attempts, with 72 extra tool calls.
The separate MCP count experiment found no consistent advantage for
one copy of the data. The most useful diagnostic was whether a
confirmed total reached the agent.

## What changed

We used the two 202-award copies from the [previous study](grant-boundary.md).
The minimum and maximum trade places at rows 95 and 105. Each question
ran three times with each of Direct, Guided and MCP, on local DKAN
and CKAN with Gemma 4 E2B and GPT-OSS 20B. Both arms were fresh.
We reversed which arm went first across model, portal and copy.
The [protocol](../phases/grant-pagination.md) specifies the schedule,
criteria, controls and limits. All 288 scheduled trials started.

For the intervention, PortalScope asked the agent to check all pages
and supplied the next offset on eligible page responses. The instruction
comes from the client. It changes neither server and never requests
the next page automatically. Guided is the existing API guide and
can run with or without page hints. All arms kept the same budgets.
The [operator guide](../src/opendata_agent_check/workspace/guide.md#test-next-page-guidance)
covers the opt-in switch.

## Correct answers with hints off and on

Each entry counts all scheduled attempts. Interruptions count as
misses. Each section groups the same trials a different way.

| Group | 95 off | 95 on | 105 off | 105 on |
|---|---:|---:|---:|---:|
| All | 28/72 | 19/72 | 5/72 | 16/72 |
| Gemma · DKAN | 4/18 | 4/18 | 0/18 | 3/18 |
| Gemma · CKAN | 7/18 | 4/18 | 0/18 | 2/18 |
| GPT-OSS · DKAN | 5/18 | 2/18 | 1/18 | 6/18 |
| GPT-OSS · CKAN | 12/18 | 9/18 | 4/18 | 5/18 |
| Direct | 1/24 | 0/24 | 0/24 | 0/24 |
| Guided | 14/24 | 6/24 | 5/24 | 7/24 |
| MCP | 13/24 | 13/24 | 0/24 | 9/24 |
| Minimum | 17/36 | 10/36 | 4/36 | 7/36 |
| Maximum | 11/36 | 9/36 | 1/36 | 9/36 |

**Row 105 met the planned accuracy criterion.** DKAN improved from
1 to 9 of 36, CKAN from 4 to 7 of 36. The pooled net gain of 11
exceeded the six-answer threshold. There were 14 gains and three
losses. The result held among 68 pairs with both answers graded
(5 to 16) and in both launch orders (3 to 8 and 2 to 8 out of 36).
MCP contributed nine of the eleven net gains. Both models improved
on MCP across the two positions combined on each site.

**Row 95 lost ground.** Five gains and 14 losses left nine fewer
correct answers. Interruptions rose from one to six at this position.
The decline persisted among 65 pairs graded both ways (25 to 19),
and when hints ran first (14 to 9) or second (14 to 10). In Guided,
the target amount reached the agent in all 24 attempts per arm.
Correct answers still fell from 14 to 6. Four Guided attempts with
hints stopped at the output limit, compared with one without hints.
Both models lost four correct Guided answers at this position.
The data do not establish whether the agent lost track of the
earlier value, made an arithmetic mistake or struggled with the extra
context.

Overall, Gemma moved from 11 to 13 of 72 and GPT-OSS stayed at 22
of 72. DKAN moved from 10 to 15 of 72 and CKAN from 23 to 20 of 72.
Tool calls rose from 227 to 299. The controls had five interruptions
and the intervention had seven. These are repeated attempts on two
questions and two closely related copies. The observed thresholds are
decision rules for this local study.

## Did the data reach the agent?

| Evidence per attempt | 95 off | 95 on | 105 off | 105 on |
|---|---:|---:|---:|---:|
| Confirmed later page with offset at least 100 | 1/72 | 23/72 | 1/72 | 22/72 |
| Target amount, both sides measurable | 44/45 | 43/45 | 8/49 | 27/49 |
| Target amount and matching row ID, same pairs | 28/45 | 27/45 | 8/49 | 16/49 |
| Unknown target delivery | 25/72 | 24/72 | 21/72 | 23/72 |

At row 105, MCP delivered the amount in 14 of 24 attempts with
hints, up from zero. Three included a verified matching row ID and
11 verified only the unique amount. A field projection can omit IDs.
Direct accounted for 89 of 93 unknown observations. Unknown evidence
cannot establish that data were missing.

The client prepared 135 hints across 84 attempts. All 135 were
followed by a model reply. There were 56 later page returns at a
suggested offset and 50 independently confirmed deliveries at that
offset. The corresponding control had three matching deliveries at
the computed next offset. Matching uses the same question, resource
and tool on a later turn. Multiple hints can share an offset and a
matching request can change columns. This is a count of events,
not a measure of intent. One interrupted Gemma CKAN trial had six
matching one-row returns, then a stopped ninth call. The stricter
MCP validator withheld that journey from page delivery. Target
delivery remained unknown. No confirmed foreign reads were found.

## MCP counts on identical data

We repeated 96 additional MCP-only count attempts in two waves,
without page hints. Each wave reversed the other’s launch order.
Each model and portal contributed three attempts per resource per
wave. The existing pair differed by the order of two records. New
copies A and B had the same records, order and descriptive metadata
as the original, with separate identifiers. The expected count
remained 202. All attempts finished grading.

| Resource | Wave 1 | Wave 2 | Combined | Same-attempt correctness flips |
|---|---:|---:|---:|---:|
| Original | 11/12 | 8/12 | 19/24 | 3/12 |
| Swapped | 9/12 | 10/12 | 19/24 | 3/12 |
| Identical A | 9/12 | 9/12 | 18/24 | 2/12 |
| Identical B | 10/12 | 9/12 | 19/24 | 5/12 |

The previous swapped-copy advantage reversed in wave one and returned
in wave two. Neither resource pair cleared the same directional
threshold twice. First vs second tied in both original-pair waves.
On the new copies first trailed second by one, then two, below
the replication rule. Correctness changed in 13 of 48 unchanged
repeats. These results leave no consistent evidence of an order or
identifier advantage. They do not exclude a smaller effect.

| Model and site | Confirmed 202 | Correct | Dominant failure path |
|---|---:|---:|---|
| Gemma · DKAN | 23/24 | 23/24 | One sample-only miss |
| Gemma · CKAN | 17/24 | 17/24 | Seven trials hit tool errors on the selected resource |
| GPT-OSS · DKAN | 15/24 | 15/24 | Seven sample-only misses, one wrong resource, one without a row call |
| GPT-OSS · CKAN | 22/24 | 20/24 | Two trials with refused row queries, two misses despite a total |

**75 of 77 attempts with a confirmed total were correct. None of 19
without one were correct.** Of those 19, sixteen produced no answer
and three gave a wrong count. GPT-OSS on CKAN gave one wrong answer
and one no-answer despite receiving the total.

Across 173 row calls, 81 successful queries reported 202 and 18
successful samples supplied no total. Clients refused 34 calls. The
remaining 40 were tool errors, including 37 from Gemma on CKAN and
three wrong-resource calls within one GPT-OSS DKAN attempt. No
protocol error or successful foreign read was observed. Some agents
recovered after earlier errors. Repeated calls are not independent
failures. The diagnostic distinguishes failure categories without
storing arguments, response text or error messages. It cannot isolate
a server defect or prove that adding a total would eliminate all misses.

## Next studies

1. Compare the current hint with a shorter instruction to keep a
   running minimum or maximum across pages. Keep the unassisted
   control. Require first-page accuracy to hold up as well as later
   accuracy and compare tool cost. Keep a separate DKAN within-page
   study and investigate Direct coverage gaps.
2. Test a count-specific tool description that distinguishes a sample
   from a total. Separately reproduce the CKAN query errors with
   controlled inputs and fixed diagnostic categories before proposing
   a portal or model fix. Retain both independent copies and the
   reversed launch order.

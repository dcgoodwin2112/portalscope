# Can agents retain an earlier grant amount and find a reliable count?

23 December 2026 · Local DKAN and CKAN · PortalScope 0.14h

**Count guidance improved accuracy. The running-value reminder did
not establish a retention gain.** Keep both optional. The next
count experiment should address an empty column list before wider
use. Test retention with identical page delivery across arms.

[Protocol and validation](../phases/grant-retention.md) ·
[Previous study](grant-pagination.md) ·
[Operator instructions](../src/opendata_agent_check/workspace/guide.md#test-running-extrema-or-mcp-counts)

## One table count, two ways to describe the tools

The four local copies each contain 202 synthetic awards. Two differ
in the order of the largest and smallest awards and two have identical
record order. Gemma 4 E2B and GPT-OSS 20B each ran three MCP attempts
per site, copy and condition in each of two waves. We reversed the
order between waves. Both arms are fresh. The intervention changes
only PortalScope's descriptions of existing MCP tools. It distinguishes
examples from a table total and suggests a one-row query without column
selection. The agent still chooses the tool and arguments.

| Correct counts | Untreated | Count guide | Net | Confirmed total, off → on |
|---|---:|---:|---:|---:|
| Gemma · DKAN | 24/24 | 19/24 | −5 | 24 → 22 |
| Gemma · CKAN | 6/24 | 21/24 | +15 | 6 → 21 |
| GPT-OSS · DKAN | 17/24 | 24/24 | +7 | 17 → 24 |
| GPT-OSS · CKAN | 22/24 | 22/24 | 0 | 24 → 24 |
| **All** | **69/96** | **86/96** | **+17** | **71 → 91** |

The change from 71.9% to 89.6% met the planned criterion. DKAN gained
two correct counts and CKAN gained 15. There were 24 paired gains and
seven losses. Among 91 pairs graded both ways, there were 24 gains
and five losses, moving from 67 to 86 correct. The other five guided
attempts reached the tool-call limit and count as misses.

- Wave one improved from 36 to 43 correct out of 48, wave two from
  33 to 43. Each copy gained four or five correct counts out of 24.
- By launch slot, the original descriptions scored 32/48 when first
  and 37/48 when second. The new guide scored 43/48 in each slot.
- Repeating the same combinations across waves changed correctness
  in 13/48 untreated and 10/48 guided attempts. The Gemma DKAN
  regression matters even with the positive pooled result.

**Every correct count had a confirmed total.** Without a confirmed
total, 0/25 untreated and 0/5 guided attempts succeeded. With one,
69/71 untreated and 86/91 guided attempts succeeded. No successful
foreign reads were observed. These associations cannot establish
whether a model used the total in its reasoning.

### Why CKAN improved and what still failed

In scripted probes on two copies per site, a resource-only query,
a one-row query, explicit offset zero, valid one- and two-field
projections and a full 100-row page all reported 202. A missing
column caused a tool error on both sites. The single-element
projection `["*"]` failed on CKAN and succeeded on DKAN. Omitting
the projection worked on both.

All 34 row-tool errors in the untreated model runs came from Gemma
on CKAN with a single-field projection and a matching resource. Six
other single-field requests there succeeded. The category does not
reveal which field was requested. It cannot identify a particular
wildcard or missing column as the cause. With the new descriptions,
all returned count queries omitted the projection. Sample calls fell
from 21 to zero and row-tool errors fell from 34 to zero.

**Client refusals rose from 40 to 152 row calls.** All 152 guided
refusals came from Gemma, affecting 41/48 attempts. Gemma recovered
to a correct answer in 33 of those attempts. GPT-OSS had no guided
row refusals. Across all tools, Gemma used 133 calls without the guide
and 195 with it. GPT-OSS used 144 and 62. The combined fall from 277
to 257 hides the extra work for Gemma. The client never sent refused
calls to the portal.

### Separate Gemma diagnostic

After the primary results we added a private, fixed-category argument
check. The original 192 count attempts had no such label on refused
calls. A separate 48-attempt Gemma comparison repeated one balanced
wave across all four copies, with unchanged prompts, tools and limits.

| Site | Untreated correct | Guided correct | Guided row refusals | First issue was an empty column list |
|---|---:|---:|---:|---:|
| DKAN | 10/12 | 11/12 | 40 | 40 |
| CKAN | 6/12 | 12/12 | 27 | 27 |

All 67 guided refusals carried the `empty-columns` label. The
untreated arm had 11 such refusals and one unlabelled row refusal.
The client accepts an omitted `columns` parameter. Its validator
rejects `columns=[]`. The label identifies the first issue in a
fixed check order. We did not record raw arguments, infer the exact
cause of earlier refusals or change validation.

Gemma improved by six on CKAN. The DKAN result had two gains and
one loss. The prior decline did not recur, and this small sample
cannot establish a reliable DKAN gain. One guided DKAN attempt
ran out of tool calls. The diagnostic results stay outside the primary
comparison.

## Can agents keep the earlier value?

The 432 extrema attempts used the same two resources with their
minimum and maximum at rows 95 and 105, exchanged between copies.
We ran three attempts per model, portal, question, resource and method
under each of three conditions. The original hint supplies the next
offset. The shorter variant asks the agent to keep a running minimum
or maximum and compare across all pages. No calculation or automatic
fetch was added. Both hints require an intact, eligible page.

| Correct answers | Untreated | Original offset | Running value |
|---|---:|---:|---:|
| Row 95 | 30/72 | 20/72 | 23/72 |
| Row 105 | 6/72 | 18/72 | 15/72 |
| **Overall** | **36/144** | **38/144** | **38/144** |
| Direct | 1/48 | 0/48 | 2/48 |
| Guided API | 21/48 | 18/48 | 17/48 |
| MCP | 14/48 | 20/48 | 19/48 |

| Model and site | Row 95, off → offset → running | Row 105, off → offset → running |
|---|---:|---:|
| Gemma · DKAN | 4 → 5 → 5 | 0 → 2 → 5 |
| Gemma · CKAN | 6 → 5 → 3 | 1 → 5 → 4 |
| GPT-OSS · DKAN | 8 → 4 → 5 | 2 → 3 → 1 |
| GPT-OSS · CKAN | 12 → 6 → 10 | 3 → 8 → 5 |

Each entry in the second table is out of 18. At row 95 the running
hint gained ten and lost seven against the original hint. The net
gain of three missed the required gain of more than six. It remained
seven below untreated, outside the six-answer allowance. At row 105
it gained nine and lost twelve against the original hint, while
still beating untreated on both portals. Among pairs graded both
ways the respective changes were 19 to 21 of 59 and 17 to 14 of 66.
Both hints incurred ten interruptions, compared with one untreated.

In 43 matched row 95 pairs the amount reached the model under both
hints. **Each hint scored 20/43**, with seven gains offset by
seven losses. Where both received the amount on a complete initial
100-row page, correct answers moved from 15 to 14 of 35. In only
five pairs did both versions deliver the amount and then a later
page at a higher offset in a subsequent turn. Both scored zero.
This small selected subset does not establish what agents remembered.

The running hint also changed how far agents read. Delivery of pages
at offset 100 or greater fell from 49 to 23 attempts out of 144.
At row 105 the target amount reached 29 of 46 mutually measurable
pairs with the original hint and 18 with the new one. Three gained
and 14 lost delivery. Unknown target delivery occurred in 46, 47
and 47 attempts across the three arms. Direct accounts for 135 of
these 140 unknowns. Missing observations are not proof of absence.

Hints reached 87 attempts with the original wording and 89 with
the new wording. The totals were 46 and 44 on DKAN, 41 and 45 on
CKAN. Tool calls moved from 240 untreated to 327 with the original
hint and 275 with the running hint. When the original ran before
the new hint, row 95 scores moved from 15 to 13 of 36. When it ran
after the new hint, the corresponding comparison was 5 to 10.
The comparison bundles wording and brevity, and continuation varies.
Avoid attributing the result to memory alone.

## Recommended next tests

1. Compare the current count descriptions with a count-only
   `query_rows` signature that omits the optional column selector.
   Keep the original validation boundary and measure refusals, total
   delivery, calls and accuracy on fresh attempts for both models.
2. Give each model the same controlled sequence of pages with the
   target early or late, then test the running-value instruction.
   Keep this distinct from agent-directed browsing and investigate
   unmeasured Direct calls separately.

Results describe repeated local synthetic tasks. No changes were made to publisher metadata or servers.

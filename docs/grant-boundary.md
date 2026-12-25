# Do agents get past the first page of grants?

23 December 2026 · Gemma 4 E2B and GPT-OSS 20B · Local DKAN and CKAN

**The 100-row boundary mattered for delivery on both portals.** In 44
matched comparisons, moving the award from 95 to 105 reduced confirmed
delivery of its amount from 43 to 5. A much larger move within the
first page, from 12 to 88, reduced delivery from 43 to 41.

The effect on correctness differed by portal. CKAN showed a larger
drop across the page boundary. DKAN accuracy already fell sharply
within the first page, even though agents received the relevant amount.

## What we held fixed

The [previous study](grant-order.md) compared 88 and 188. That swap
crossed both the first 100 records and the native preview cutoff.
Here all four target positions fit in the 20,000-character native
preview when the client requested 202 rows. The preview kept 119
whole records on DKAN and 111 on CKAN.

We first repeated the count question on the two unchanged resources.
We then added two pairs of isolated local copies per portal. Within
each pair we exchanged the complete minimum and maximum awards.
Both versions had the same 202 records and answers. We verified
the actual order, exact answers, page lengths, first and second page
delivery, and full native response before the model trials.

We ran Direct fetch, Guided fetch with adapter instructions and MCP
with three unassisted attempts per combination. The [protocol](../phases/grant-boundary.md)
sets out eligibility, timing and thresholds. The earlier count runs
provide historical context only. No evidence recovery, aggregate
tools or raw model transcripts were used.

## Repeating the count discrepancy

Each cell gives correct answers on the original and exchanged copies,
in that order. Each copy had 12 attempts per method per wave.
The reversed wave flipped the previous order of the two resources
on each portal. The restored wave put it back.

| Method | Previous | Reversed | Restored | Same-copy changes between new waves |
|---|---:|---:|---:|---:|
| Direct | 1 vs 3 | 3 vs 1 | 0 vs 1 | 5/23 graded pairs |
| Guided | 12 vs 12 | 12 vs 12 | 12 vs 12 | 0/24 |
| MCP | 6 vs 11 | 8 vs 11 | 7 vs 9 | 7/24 |

MCP met the planned threshold for an association with the exchanged
copy. It gained three answers and lost none in the reversed wave.
It gained four and lost two in the restored wave. Going first scored
9 vs 10, then 8 vs 8. Direct changed direction and Guided was at
ceiling. The seven historical count gains recurred in only three
of their original slots in the reversed wave and two in the restored
wave. Repeats on unchanged resources also fluctuated.

| MCP, two new waves | Original correct | Exchanged correct | Confirmed total on original | Confirmed total on exchanged |
|---|---:|---:|---:|---:|
| DKAN | 9/12 | 11/12 | 10/12 | 11/12 |
| CKAN | 6/12 | 9/12 | 6/12 | 9/12 |

Across all methods, **88 of 89** attempts with a confirmed total of
202 were correct. None of 55 without that evidence were correct.
Of the 12 MCP attempts without a confirmed total, eight had CKAN
row-query errors, one had refusals and three returned DKAN samples.
All eight CKAN error cases involved Gemma. The records cannot tell
us which arguments caused the errors. Gemma on DKAN was a counterexample
to the overall MCP trend, scoring 6/6 on the original and 5/6 on the
exchanged copy.

The counts support prioritizing reliable delivery of totals. They
cannot show that changing row order caused the copy difference.
Resource IDs, tool choices and timing also varied.

## Separating row position from the page boundary

Each column below uses the same model, portal, method, operation and
repeat at all four positions. Wrong answers and no answer are misses.
Accuracy requires four grades. Delivery requires four measured
observations with a subsequent reply. A complete row match needs
the exact amount and a matching ID. Agents could request the amount
alone. Unmeasured calls and unknown delivery are not confirmed misses.

| Matched outcome | Row 12 | Row 88 | Row 95 | Row 105 |
|---|---:|---:|---:|---:|
| Correct | 34/63 | 24/63 | 26/63 | 4/63 |
| Complete row with matching ID | 25/44 | 25/44 | 24/44 | 5/44 |
| Amount with or without verified ID | 43/44 | 41/44 | 43/44 | 5/44 |
| Correct across all scheduled attempts | 37/72 | 28/72 | 28/72 | 4/72 |

The primary delivery measure lost 19 of 44 matches across the
boundary and none within the page. By portal, the extra gap was
11/24 on CKAN and 8/20 on DKAN. Both clear the planned 1/12 margin.
Direct had no four-way measurable sets. Of the 44 sets, Guided and
MCP each supplied 22. Only Guided ever delivered the amount at 105.

| Graded comparison | Row 12 | Row 88 | Row 95 | Row 105 | Extra loss across the boundary |
|---|---:|---:|---:|---:|---:|
| CKAN | 19/32 | 17/32 | 20/32 | 3/32 | +46.9 percentage points |
| DKAN | 15/31 | 7/31 | 6/31 | 1/31 | −9.7 points |
| Gemma | 17/29 | 11/29 | 10/29 | 0/29 | +13.8 points |
| GPT-OSS | 17/34 | 13/34 | 16/34 | 4/34 | +23.5 points |
| Minimum | 17/32 | 14/32 | 18/32 | 3/32 | +37.5 points |
| Maximum | 17/31 | 10/31 | 8/31 | 1/31 | 0 points |

The extra loss is the 95–105 difference minus the 12–88 difference.
The pooled accuracy gap grew by 12/63, or 19.0 points. The per-portal
accuracy criterion failed. DKAN reversed direction for this contrast.
It still lost correct answers at 105. GPT-OSS on DKAN fell from 8/17
to 3/17 within the first page and from 3/17 to 1/17 across pages.
On CKAN the same model went from 9/17 to 10/17 and from 13/17 to
3/17. Counting interrupted attempts as misses leaves the same
portal split. The pooled extra accuracy loss came entirely from
minimum questions. Repeats 1, 2 and 3 contributed 3, 5 and 4 net
additional losses.

In the broader two-position comparisons, moving from 88 to 12
gained 16 correct answers and lost seven across 67 graded pairs.
Moving from 105 to 95 gained 24 and lost one across 67. Starting
with the earlier target and starting with the later target both
favored earlier placement in the scheduled comparisons.

## How row 105 reached agents

Six of 72 scheduled attempts at row 105 had a confirmed match,
including five in the four-position delivery comparison. All six
came from GPT-OSS using Guided fetch. The portal returned 202
records in a single response. Four of the six answers were correct.
No measured, delivered page recorded a positive offset. Some calls
omitted offsets, and unmeasured calls remain possible.

In the 13 sets with a confirmed, unclipped 100-row page at explicit
offset zero in every attempt, the complete-row match counts were
13, 12, 13 and 0. Only Guided qualified, including 11 Gemma sets.
The agents chose their own calls. This subset is diagnostic.

Across the 288 extrema attempts, 89 full matches yielded 57 correct
answers, 27 wrong and five interrupted. Another 55 amount-only matches
yielded 40 correct and 15 wrong. All 97 correct answers had target
evidence. Delivery was unknown in 95 attempts. No measured attempt
placed the exact target beyond the native preview cutoff.

| Study | Correct | Wrong | No answer | Interrupted |
|---|---:|---:|---:|---:|
| Repeated counts | 88 | 5 | 50 | 1 |
| Minimum and maximum | 97 | 88 | 93 | 10 |
| Total | 185 | 93 | 143 | 11 |

Nine interrupted attempts reached the output limit and two reached
the tool-call limit. On one MCP attempt a stopped ninth request and
eight counted calls caused the workspace to withhold otherwise
visible page measurements. A sensitivity check using the earlier
nonmatch did not change the four-way comparison.

## Decision and next tests

Codex and Claude Fable 5.2 independently found the delivery signal,
the mixed accuracy result and the repeated MCP copy difference.
The evidence covers one synthetic table, unequal move distances and
dependent attempts. It cannot separate all effects of model attention,
resource identifiers, sampling, page size and elapsed time.

1. Compare an explicit next-page indication with current responses
   using the same resources and limits. Measure positive offsets,
   delivery of the expected row and correctness separately.
2. Repeat MCP counts on identical-order copies with fresh identifiers.
   Distinguish query errors, refusals and samples without totals.
3. Keep the full first page fixed in size and vary position within
   it on DKAN. Check whether late values are still missed when
   their delivery is confirmed.

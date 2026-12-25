# How well do agents answer four questions about 202 grants?

16 December 2026 · PortalScope AI Agent Observatory · Local DKAN and CKAN

**With dedicated operations available, 95/96 numeric answers
were correct**, compared with 35/96 using ordinary fetch alone.
This pattern follows the [minimum experiment](compact-pagination.md).
Grouped counts exposed a separate issue. Only **16/32** passed
the submission rules, although 16 additional replies contained
all four correct counts.

## Correct answers by question

Compact rows and native field guidance were present throughout.
The two middle columns add a single change to that baseline.

| Question | Compact | + Warning | + Tools | + Both |
|---|---:|---:|---:|---:|
| Sum | 7/16 | 9/16 | 16/16 | 16/16 |
| Average | 2/16 | 6/16 | 16/16 | 15/16 |
| Maximum | 4/16 | 7/16 | 16/16 | 16/16 |
| Grouped counts | 4/16 | 7/16 | 8/16 | 8/16 |
| **All four** | 17/64 | 29/64 | 56/64 | 55/64 |

## Correct answers by model and portal

| Model | Portal | Compact | + Warning | + Tools | + Both |
|---|---|---:|---:|---:|---:|
| GPT-OSS 20B | DKAN | 8/16 | 12/16 | 16/16 | 15/16 |
| GPT-OSS 20B | CKAN | 9/16 | 15/16 | 16/16 | 15/16 |
| Gemma 4 E2B | DKAN | 0/16 | 2/16 | 12/16 | 12/16 |
| Gemma 4 E2B | CKAN | 0/16 | 0/16 | 12/16 | 13/16 |

Across 128 attempts with dedicated operations, the strict score was
111/128, compared with 46/128 without them. Gemma went from 2/64
to 49/64 and GPT-OSS from 44/64 to 62/64. Summing across all turns,
the models used 230,252 input tokens with tools and 1,071,379 without
them, a reduction of about 79%.

## What the agents actually received

In the 128 attempts with tools, the first call selected the requested
operation 124 times. The matching result reached a subsequent
model turn in 127 attempts. In the combined setup, just
one of 64 attempts received a page warning. Direct aggregate calls
bypass the page, so the combined score alone does not tell us whether
a warning helped.

**Gemma** missed all 32 compact-only attempts. For each of the eight
maximum questions, its answer matched the largest value in the subset
it received. We checked page offsets and order against the source rows
before calculating the maximum for each subset.

Gemma received a warning in 30 of its 32 warning-only attempts.
It got two answers right. Both followed a native DKAN calculation.
In seven attempts Gemma received a full page with all 202 field values
and still failed to submit a correct answer.

**GPT-OSS** improved from 17/32 with compact rows alone to 27/32
with warnings enabled. Yet only nine of those latter attempts received
a warning. Native API queries returned the expected result in 15 of the
compact attempts and 22 of the warning attempts. The models controlled
which requests they made. These counts describe the paths taken,
without isolating a causal effect of the warning.

For the native query check we counted successful DKAN expression or
CKAN SQL responses whose visible result matched the independent answer
in full. We did not reconstruct redacted SQL or infer what the model
used in its reasoning.

## Why grouped answers need a second measure

The primary score requires a final `ANSWER:` line with the four counts
in the exact order asked. We also checked the entire final reply for
either the ordered list or all four correct label-value pairs, allowing
no other prose. We established this diagnostic before the runs using the
[earlier aggregate study](model-aggregates.md). It never changes the grade.

| Model with tools | Strict passes | Additional correct content | Total with correct content |
|---|---:|---:|---:|
| GPT-OSS 20B | 15/16 | 1 | 16/16 |
| Gemma 4 E2B | 1/16 | 15 | 16/16 |

In the 15 additional Gemma replies the model labeled each correct count.
In the additional GPT-OSS reply it supplied the right ordered numbers.
All 16 lacked the required answer line. This check recovered no additional
grouped answers without tools.

## Requests and input volume

| Setup | Tool calls | Input tokens | Warnings received, by attempt |
|---|---:|---:|---:|
| Compact | 157 | 415,421 | 0/64 |
| + Warning | 205 | 655,958 | 39/64 |
| + Tools | 66 | 113,762 | 0/64 |
| + Both | 68 | 116,490 | 1/64 |

The combined setup used 82% fewer input tokens than warnings
alone and 72% fewer than compact alone. Totals cover every model
turn in 64 attempts per setup. This measures input volume, with no
assumed dollar cost or latency savings.

## Three moments to show in the Observatory

1. **CKAN maximum, Gemma, round 2, attempt 1.** Compare warning alone
   with both changes. Eight calls covered rows 1 through 80. Gemma's
   $977,000 was the maximum in that subset. The actual maximum,
   $991,500, was on row 88. The next page would exceed the eight-call
   budget. The warning included a way to request the entire table.
   [Present the CKAN Digital Twin](reference.md#ckan-maximum-digital-twin)
   to step through the calls and reveal row 88.
2. **DKAN average, GPT-OSS, round 2, attempt 2.** Compare tools alone
   with both changes. With both changes,
   the agent used `sum`, then made a failed fetch and received the
   first row twice. It submitted $477,992.57 instead of $477,695.54.
   Having the right operation available still leaves a choice to make.
3. **DKAN grouped counts, Gemma, round 1, attempt 1.** Compare compact
   alone with both changes. With tools,
   the result contained all four counts. The final reply included the
   correct values with labels, but the application required the answer
   line and the four numbers alone. Show the operation result and final
   reply separately.

For these questions, make whole-table operations easy to discover.
For grouped output, test a structured response contract next and
measure calculation accuracy and format compliance separately.

## How we ran the comparison

We used local DKAN and CKAN fixtures containing the same 202 synthetic
grant awards. We verified the source records and all five native aggregate
queries before each two-attempt block and after each model finished.
The locally served models were `google/gemma-4-e2b` and
`openai/gpt-oss-20b`, both with 32,768-token contexts.

We reused the [four questions and exact grading rules](model-aggregates.md)
and the [minimum study's four setups](compact-pagination.md). The minimum
question is excluded from this experiment. The table below gives the verified answers.

| Question | Expected answer |
|---|---|
| Total awarded | $96,494,500 |
| Average to the nearest cent | $477,695.54 |
| Largest award | $991,500 |
| Counts by award type | 45 competitive, 54 continuation, 45 cooperative agreement, 58 formula |

Each model answered each question four times per portal and setup,
split into two rounds. We reversed block and question order in round two.
The two models started with different setups. All scheduled attempts
count. The 256 attempts included 157 correct answers, 58 wrong answers,
26 without a gradable answer and 15 stops at a limit (11 for tool calls
and four for output tokens).

- **Compact** kept just `amount_usd` for numeric questions or
  `award_type` for grouped counts in ordinary table records. It retained
  the original response envelope, order, requested page sizes, ten-row
  API example and field guidance. The fetch tool could still call native
  DKAN expressions or CKAN SQL.
- **Warning** added a message at the beginning of nonempty partial
  pages with an exact total. It identified the operation the page could
  not establish and gave the parameters for requesting every record.
  For example, “10 of 202 records returned. This page alone cannot
  establish the average across all records. Request limit=202 and
  offset=0 to check all records.”
- **Tools** added sum, average, minimum, maximum and grouped counts.
  Each tool checked the table and field, queried the local portal, and
  returned the calculation. The model chose the operation.
- **Both** enabled the warning and all five operations together.

We recorded the relevant field guidance and data visibility, matched
prepared messages to subsequent model replies, and checked dedicated
results separately against the fixture. A received result establishes
what the model had available. It cannot show how the model used it.
The per-field preview cap stayed at 20,000 characters, with up to
eight tool calls per attempt.

These are repeated measurements on four questions and one dataset.
Small differences between setups may reflect variation between runs.
The private test client supplied the changes. Neither portal nor the
shipped PortalScope client was modified.

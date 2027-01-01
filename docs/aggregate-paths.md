# How agents chose a calculation across 202 grants

16 December 2026 · PortalScope AI Agent Observatory · Local DKAN and CKAN

**When the client offered named operations, agents chose the requested
calculation on their first call in 156 of 160 attempts.** In all 156
they received the verified result in one call, bypassing ordinary pages.
Another three reached it later. This matters for publishers who put
essential instructions only on the first page of records.

## What reached the model?

Each row covers 40 attempts per setup. The guided columns show confirmed
receipt of an exact native result and the number of unresolved paths.
The tools columns include the same guidance plus named operations.
Grades count strict passes across all 40 attempts, including any stops.

| Portal | Model | Guided confirmed | Guided unknown | Guided passed | Tools first call matched | Tools confirmed | Tools passed |
|---|---|---:|---:|---:|---:|---:|---:|
| DKAN | Gemma 4 E2B | 4 | 1 | 2 | 40 | 40 | 32 |
| DKAN | GPT-OSS 20B | 20 | 19 | 27 | 36 | 39 | 39 |
| CKAN | Gemma 4 E2B | 0 | 19 | 0 | 40 | 40 | 33 |
| CKAN | GPT-OSS 20B | 15 | 7 | 32 | 40 | 40 | 39 |
| **Both** | **160 per setup** | **39** | **46** | **61** | **156** | **159** | **143** |

The remaining tools attempt has unknown receipt for the requested
operation. Guided agents often read pages. Some answered correctly
without an identifiable aggregate. Masked queries can hide a choice,
so the confirmed counts are lower bounds.

## Where guidance reached the agent

The tracked field example reached a subsequent model turn in **159/160**
guided attempts. For all 39 confirmed native results, the example was
available by the time the agent issued its first matching request. This
sequence alone cannot tell us whether the example caused the choice.

With named tools, the field example reached the model in **2/160**
attempts. In one, it arrived after the model had already chosen sum for
an average question. If field definitions or exclusions matter to the
answer, put them where the agent chooses the operation and test whether
they reach it there. A page-only note can be skipped entirely.

The guided runs used 419 tool calls and 1,226,453 input tokens across all
turns. The named-tool runs used 166 calls and 284,916 input tokens.
All 159 confirmed tool results reached a later turn, including 143 with
a recorded final submission and 16 without a valid answer line.

## By operation

Each cell gives **confirmed receipts / strict passes** out of 16 attempts
per setup and portal. These are separate counts. An agent can submit
a correct answer from pages, or receive a correct result and fail to
submit it as requested.

| Question | DKAN guided | DKAN tools | CKAN guided | CKAN tools |
|---|---:|---:|---:|---:|
| Sum | 8 / 8 | 16 / 16 | 8 / 8 | 16 / 16 |
| Average | 5 / 4 | 15 / 15 | 5 / 4 | 16 / 16 |
| Minimum | 2 / 7 | 16 / 16 | 0 / 8 | 16 / 16 |
| Maximum | 2 / 5 | 16 / 16 | 0 / 6 | 16 / 16 |
| Counts by award type | 7 / 5 | 16 / 8 | 2 / 6 | 16 / 8 |

The earlier **distinct count** study tested Gemma alone with a different
setup. On DKAN, guided fetch yielded zero confirmed receipts and zero
passes out of eight. All eight paths were unresolved. On CKAN it yielded
one confirmed receipt and one pass, with seven unresolved. With the
named operation, all eight attempts on each portal selected it first,
received 200 and passed. These 32 attempts are separate from the 320 above.

## Two moments to show stakeholders

1. **A correct calculation can answer the wrong question.** In the second
   round on DKAN, GPT-OSS chose sum for an average question despite having
   an average tool. The sum was correct. A failed fetch and two single-row
   pages followed. The submitted answer was wrong. In a separate guided
   attempt, the model received a sum on call four and the correct average
   on call six, then passed. The path distinguishes recovery from a miss.
2. **Delivery can succeed even when grading fails.** All 32 grouped-count
   trials with tools received the four verified counts. Sixteen passed.
   The [complete-reply check](compact-operations.md#why-grouped-answers-need-a-second-measure)
   found all four counts in the other 16 replies, which lacked the
   required `ANSWER:` line. The original grades stand.

## What the comparison establishes

We reanalyzed the saved [minimum](compact-pagination.md) and
[four-question](compact-operations.md) studies. Each question paired
guided compact fetch with the corresponding named-tool setup, separately
with and without a page warning. Each combination ran twice with two
attempts per round, on two portals with two models. The analysis retained
every scheduled attempt and used the experiment records for tool offers.
The named operations were supplied by the experimental client. Neither
portal changed.

All of these model trials supplied the table ID. They measure selection
once the table is known. They cannot establish how often an agent finds
an unfamiliar table or isolates the effect of guidance alone. The
unguided and withheld-ID controls below are scripted.

## Reproduce the scripted walkthrough

This historical walkthrough requires the [0.13.0 checkout](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/README.md)
and its matching installation. The current CLI omits the standalone path
analysis command. In that earlier environment, choose a new output directory.
The test driver starts a loopback fixture for each platform and records
21 scheduled paths per platform. Its agent follows a fixed script.

```bash
PYTHONPATH=src:. python -m tests.aggregate_paths --out grant-paths
for portal in dkan ckan; do
  portalscope agent-paths --native "grant-paths/$portal/native" \
    --guided "grant-paths/$portal/guided" --tools "grant-paths/$portal/tools" \
    --out "grant-paths/$portal.html"
done
```

Compare the direct maximum with the second maximum that needs metadata
first. Follow the wrong sum through a successful average retry. For the
minimum, the provider fails after dispatch and receipt remains unknown.
Add `--json` to inspect the [ordered calls and evidence](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#aggregate-agent-paths).

## Present the comparison

Start with **Compare** and choose **Present**. Pause at each reveal.
The first column describes call one. The next two columns separate
an exact result returned by a service from a result known to have
reached the next model turn. The last column shows the recorded grade.

- **Largest grant on CKAN.** In the second recorded Gemma round with
  page warnings, select attempt 1. Guided fetch made eight calls and
  missed the maximum. A named maximum tool returned it in one. The
  field note reached the guided attempt on turn two. The named-tool
  attempt bypassed the pages. The client changed and the portal stayed
  the same.
- **Average on DKAN.** In the second GPT-OSS round with page warnings,
  open attempt 2 and select **Named tools**. In Journey, select call
  one. The sum was exact for the wrong operation. Walk through the
  failed request and two pages, then switch to attempt 1 and Guided
  fetch to show a successful recovery.
- **How much help did the agent have?** In the scripted exports, switch
  between the maximum questions with the ID supplied and withheld.
  Point out the metadata call and the turn when the ID arrived.
  These examples demonstrate measurement. The recorded model studies
  supplied the ID throughout.

Use [the private Evidence option](reference.md#present-aggregate-paths)
for an internal investigation. The stakeholder export excludes raw replies.

## When the facts match and the format fails

Replaying saved replies from both platforms reproduced the two earlier
manual reviews. Each row below covers only the named-tool attempts for
grouped counts. All attempts in these rows had a confirmed result and
assessable facts and format.

| Study | Scheduled | Strictly correct | Facts matched | Valid format | Missing answer line |
|---|---:|---:|---:|---:|---|
| [Compact responses](compact-operations.md) | 32 | 16 | 32 | 16 | 15 labeled replies and one bare list |
| [Earlier aggregates](model-aggregates.md) | 16 | 7 | 16 | 7 | 8 labeled replies and one bare list |

For a useful contrast, show the compact study's guided fetch attempts on
the same grouped questions. Of 32 scheduled, 11 matched the source and
eight supplied a valid line with wrong counts. The remaining 13 had
unknown facts and format after eight limits, four declines and one empty
reply. Keep those unknowns visible.

Open the [offline demonstration](reference.md#answer-quality) and reveal
the four measures in turn. The original grade answers whether the
application accepted the submission. Ask what the team would change
when every count is right but the application rejects the answer.
Then choose **Format pilot → Swapped values**. Both submissions are
well formed and both get the facts wrong. The pilot checks seven
designed cases with unequal counts. It cannot tell us whether a model
will follow a new format more often.

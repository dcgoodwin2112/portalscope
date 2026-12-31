# Does one more portal query help?

16 December 2026 · PortalScope AI Agent Observatory · Local synthetic grant fixtures

**Gemma recovered four of eight answers after skipping a portal query.**
Two were wrong, and two could not previously be assessed. On each of
those four retries Gemma called the portal and submitted all four counts
correctly. It skipped the query again on the other four. Those replies
stayed on hold, including two well-formed wrong answers.

GPT-OSS queried the portal on every ordinary first attempt. A separate
test temporarily withheld tools to see what each model did when access
became available. The two sets of results answer different questions.

## When the agent could have queried the portal

We ran 32 new attempts with the [previous evidence instruction](verified-evidence.md)
on both local portals, with Gemma 4 E2B and GPT-OSS 20B. Each model had
four attempts per portal per answer format. We also identified all six
no-call attempts in the earlier 64 recordings and gave each a **fresh**
recovery opportunity. The earlier sample included both original and
evidence-specific guidance. We applied the same evidence rule to every
first answer and every retry.

| First attempts | No query | Facts correct before → after | Verified before → after | Extra agent queries | Extra tokens |
|---|---:|---:|---:|---:|---:|
| 32 new trials | 2 | 30 → 31 | 25 → 26 | 1 | 2,128 |
| 64 earlier trials | 6 | 57 → 60 | 43 → 46 | 3 | 5,903 |
| **96 total** | **8** | **87 → 91** | **68 → 72** | **4** | **8,031** |

Only eligible answers change in the after column. The denominator retains
every first attempt. Across the 96, 12 additional model replies cost about
84 extra tokens per scheduled question, or 1,004 per recovery opportunity.
The earlier 64 used 127,769 tokens originally. The 32 new first attempts
used 65,230 tokens.

| Model and portal | First attempts | Recovered / eligible | Verified before → after |
|---|---:|---:|---:|
| Gemma on DKAN | 24 | 3/5 | 11 → 14 |
| Gemma on CKAN | 24 | 1/3 | 10 → 11 |
| GPT-OSS on DKAN | 24 | None eligible | 24 → 24 |
| GPT-OSS on CKAN | 24 | None eligible | 23 → 23 |

All eight misses were Gemma JSON replies. Five were on DKAN in the
earlier study. One earlier and two fresh misses were on CKAN. No ordered
line reply qualified. The counts are too small to rank the portals.

**A case to present.** In the second new CKAN block, Gemma's first
JSON object passed the format check with wrong counts and no query.
The retry called CKAN, received the result on turn two and submitted a
verified answer. In the next attempt Gemma again skipped the query even
after the reminder. The answer remained on hold. In another earlier CKAN
case the retry changed an unclear answer into an incorrect one. Keeping
the acceptance check on the retry matters.

## When tools became available after the first response

In a separate set of 16 fresh attempts, we withheld tool definitions
for the first answer. No answer could pass the receipt check. We then
offered the same recovery used above. Each row covers two JSON and two
ordered line replies. GPT-OSS and Gemma each started with zero verified
answers and zero confirmed factual matches here.

| Model and portal | Queries on retry | Correct facts | Verified | Extra tokens |
|---|---:|---:|---:|---:|
| Gemma on DKAN | 3/4 | 2/4 | 1/4 | 4,621 |
| Gemma on CKAN | 2/4 | 2/4 | 0/4 | 3,705 |
| GPT-OSS on DKAN | 4/4 | 4/4 | 4/4 | 4,592 |
| GPT-OSS on CKAN | 4/4 | 3/4 | 2/4 | 4,513 |
| **Total** | **13/16** | **11/16** | **7/16** | **17,431** |

Four additional answers contained the right counts but missed the required
ordered line. Three replies had wrong facts and two had unknown facts.
All five stayed on hold. The 16 first attempts used 14,244 tokens. The
retries used 29 model replies. This test measures recovery with newly
available access. It cannot tell us how often an agent normally skips a tool.

## How to interpret the test

- The question asked for counts by award type across the same 202 FY 2025
  awards. We used LM Studio with `google/gemma-4-e2b` and
  `openai/gpt-oss-20b`, a 32,768-token context and 4,096 reply tokens.
  The fresh first attempts used the existing compact, guided grant setup,
  with two attempts per block and the portal and format order reversed
  for the second round. The separate tools-withheld test used one block
  per model, portal and format.
- We evaluated the original answer first. We started an isolated follow-up
  only when the complete attempt made no call. The model received the same
  question and output protocol, fixed feedback and one available operation.
  No prior answer, source counts or arbitrary recorded instructions entered
  the prompt. This tests the combination of a new conversation, focused
  guidance and a single available tool. It cannot isolate their effects.
- The [recovery command](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#recover-a-missing-grant-query) checked
  the pinned source and allowed one grouped query and a final reply.
  Each follow-up made three independent source checks and a robots request.
  These four overhead requests are separate from agent queries. Tokens
  include input and output. Each accepted result had a complete matching
  response delivered before the new answer. No agent or transport retry
  followed the second opportunity.
- The [attempt records](evidence-recovery.json) contain bounded outcomes
  and costs. The key is panel, model, portal, format, original instruction
  mode, block and attempt. A null retry means no recovery was attempted.
  A null factual or formatting check means unknown. The private audit
  matched all 24 retries to unique original recordings, checked the prompt
  and tool received by the model, and reconciled the source, requests,
  receipts and decisions. No original grade changed.

The [format recovery follow-up](format-recovery.md) tested all 23 eligible
format failures with verified counts, including the four above. It checked
each corrected answer without querying the portal again.

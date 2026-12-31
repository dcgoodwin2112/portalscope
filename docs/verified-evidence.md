# Can an application catch an unsupported grant answer?

16 December 2026 · PortalScope AI Agent Observatory · Local DKAN and CKAN

**Yes, before release. An instruction alone did not stop the guesses.**
In 64 fresh attempts, Gemma returned two valid JSON objects with wrong
counts without calling DKAN. One came **after** we told it to get evidence.
Checking the same submissions against the recorded portal results caught
both and retained all 43 correctly formatted answers with matching facts.
CKAN produced no well-formed wrong answer in this sample.

For a walkthrough, open **Group counts → Acceptance** in an
[agent paths report](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#verified-grouped-answers). Ask whether
the application should use a readable answer. Reveal the portal receipt,
then check each count before showing the decision. A hold sends the answer
to review. No model gets a second try automatically.

## Did the instruction change what agents did?

We asked for the number of grants by award type. The control used the
existing prompt and tested acceptance on format alone. In the second
condition we added the following instruction to the client guidance and
required verified evidence when evaluating the submitted answer.

> Before submitting counts, call grouped_counts for the requested table and field. Only submit counts that agree with the complete result you receive. Without verified evidence your submission will be held for review.

The two conditions each had 32 scheduled attempts. These are descriptive
counts across equal numbers of line and JSON questions. The rule for
acceptance differs between conditions. A correct answer can be held for
bad formatting. Unknown means that the automated check could not establish
the facts.

| Outcome | Original guidance, format alone | Added instruction, evidence required |
|---|---:|---:|
| Complete result delivered | 30 | 28 |
| No portal call | 2 | 4 |
| Correct facts submitted | 29 | 28 |
| Wrong facts submitted | 1 | 1 |
| Facts unknown | 2 | 3 |
| Valid format | 22 | 23 |
| Correct answers accepted | 21 | 22 |
| Wrong answers accepted | 1 | 0 |
| Correct answers held | 8 | 6 |
| Calls per attempt | 0.94 | 0.88 |
| Input + output tokens per attempt | 1,998 | 1,995 |

Both conditions accepted 22/32. On DKAN the number accepted stayed at
11/16, with one wrong acceptance under the original rule and none under
the evidence rule. CKAN accepted 11/16 in both conditions, all correct.
All 14 correct answers held across the two conditions failed the format
check. No delivery was indeterminate. Every missing receipt was a no-call
attempt. The instruction did not increase retrieval in this sample.

## Where did the effects differ?

Each arrow goes from the original condition to the evidence condition,
with **four scheduled attempts on each side**. Calls and tokens are
averages per scheduled attempt. Received means a complete verified result
was delivered before submission. Unknown refers to the submitted facts.

| Portal | Model | Format | Received | Accepted | Wrong accepted | Correct held | Unknown | Calls | Tokens |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| DKAN | Gemma | Line | 4 → 4 | 1 → 3 | 0 → 0 | 3 → 1 | 0 → 0 | 1 → 1 | 2,401 → 2,494 |
| DKAN | Gemma | JSON | 2 → 1 | 2 → 0 | 1 → 0 | 1 → 1 | 1 → 2 | 0.5 → 0.25 | 1,777 → 1,552 |
| DKAN | GPT-OSS | Line | 4 → 4 | 4 → 4 | 0 → 0 | 0 → 0 | 0 → 0 | 1 → 1 | 1,765 → 1,828 |
| DKAN | GPT-OSS | JSON | 4 → 4 | 4 → 4 | 0 → 0 | 0 → 0 | 0 → 0 | 1 → 1 | 1,753 → 1,822 |
| CKAN | Gemma | Line | 4 → 4 | 0 → 0 | 0 → 0 | 4 → 4 | 0 → 0 | 1 → 1 | 2,296 → 2,282 |
| CKAN | Gemma | JSON | 4 → 3 | 4 → 3 | 0 → 0 | 0 → 0 | 0 → 1 | 1 → 0.75 | 2,556 → 2,378 |
| CKAN | GPT-OSS | Line | 4 → 4 | 4 → 4 | 0 → 0 | 0 → 0 | 0 → 0 | 1 → 1 | 1,728 → 1,807 |
| CKAN | GPT-OSS | JSON | 4 → 4 | 3 → 4 | 0 → 0 | 0 → 0 | 1 → 0 | 1 → 1 | 1,704 → 1,797 |

Ordered line acceptance went from 9/16 to 11/16 and JSON from 13/16 to
11/16. Gemma on CKAN received the exact result on every line attempt
and never passed the line format. That problem needs a different remedy
from a missing portal call. The four attempts per condition cannot establish
a reliable model ranking, a portal effect or a change in agent behavior.

## What happens if we change only the decision?

We scored every reply twice, holding the agent's words and actions fixed.
The earlier [format study](answer-formats.md) was replayed first. The fresh
rows below include **both** conditions above. These are the same 64 new
attempts, with no extra model calls.

| Recordings | Scheduled | Format alone | With evidence | Wrong acceptances prevented | Confirmed | Correct held | Facts unknown |
|---|---:|---:|---:|---:|---:|---:|---:|
| Earlier line | 32 | 18 | 18 | 0 | 32 | 14 | 0 |
| Earlier JSON | 32 | 26 | 23 | 3 | 28 | 2 | 4 |
| Fresh line | 32 | 20 | 20 | 0 | 32 | 12 | 0 |
| Fresh JSON | 32 | 25 | 23 | 2 | 26 | 2 | 5 |

For the original eight Gemma JSON attempts on DKAN, acceptance fell from
eight to five. The three holds include the [zero-awards example](reference.md#dkan-zero-awards-digital-twin).
The original line grader recorded all historical JSON attempts as
`no-answer`. We verified the study instructions from its manifest and
input hashes and kept those grades intact. Manual interpretations of
unusual prefixes play no part in these counts.

## What was verified?

- Both local portals held the same 202 synthetic FY 2025 awards. We
  checked the source and native calculations around the trial blocks.
  Counts were 45, 54, 45 and 58. A swap of the two 45s is invisible.
  An offline test with 0, 12, 31 and 57 separately checks a genuine
  zero and a swap between unequal groups.
- Each model ran on both portals with both protocols in LM Studio.
  We used `google/gemma-4-e2b` and `openai/gpt-oss-20b`. Each combination
  used two rounds of two attempts per condition. We reversed which
  condition ran first in the second round and balanced order across models.
  The question, table ID, guided fetch, compact responses, field guidance,
  page warning, five aggregate operations and budgets were matched within
  each protocol. Context was 32,768 tokens with a 4,096-token reply limit,
  eight tool calls and twelve turns per attempt.
- We checked model identity, prompt and tool hashes, local request ownership,
  table, field, operation, complete counts and delivery to a later model
  turn. A receipt establishes delivery only. Matching counts are checked
  against the same pinned reference independently. The experiment evaluates
  a decision after capture. It cannot prove how an agent used its inputs.
- There were 122 fresh model replies, 58 grouped calls and 127,769 tokens.
  Input/output totals were 54,522/9,400 for control and 54,771/9,076 with
  the instruction. No fresh or historical attempt repeated a grouped query
  on a later turn. The earlier 64 attempts used 63 calls and 125,670 tokens
  in their original runs. A batch of parallel calls counts as one turn.
- The [128 attempt records](verified-evidence.json) omit raw text, URLs,
  IDs and traces. `policy` identifies the earlier replay, fresh control
  (`base`) or fresh evidence condition (`require`). `format_only` and
  `with_evidence` give both decisions for each row. `reason` explains the
  evidence decision. Null checks are unknown. Model keys are `gemma` and
  `gpt`. The [offline reader](../tools/replay_grouped_study.py) requires
  the unchanged private format study and refuses a different corpus.

The [evidence recovery study](evidence-recovery.md) followed up on all six
no-call attempts and repeated the test on fresh trials. It reports extra
queries, token use and remaining holds separately from format repair.

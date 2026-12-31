# Can the agent fix the format without querying the portal again?

16 December 2026 · PortalScope AI Agent Observatory · Local LM Studio

**All 23 eligible formatting failures were corrected in one model reply
each.** Every count stayed the same. The request logs show zero new portal
requests. In a separate matched test, Gemma and GPT-OSS each corrected
16 of 16 deliberately malformed examples.

The records come from the same 202 synthetic FY 2025 awards on DKAN and
CKAN. Each case already had verified evidence and the right facts.
This measures whether the model can deliver a usable answer once it has
the facts. It says nothing about its ability to find those facts.

## Which recorded answers qualified?

We screened the [previous evidence recovery study](evidence-recovery.md).
Of 96 first attempts with tools available, 19 had a verified result,
correct counts and invalid format. All 19 were Gemma replies. Seventeen
listed categories where an ordered line was required. Two put Markdown
fences around an otherwise correct JSON object.

The separate 16-attempt test with tools initially withheld produced four
more eligible formatting failures **after** the evidence retry. Three were Gemma
lists. GPT-OSS gave the right sequence without the required answer marker.

| Recorded failure | DKAN repaired | CKAN repaired | Extra tokens |
|---|---:|---:|---:|
| Gemma first answer | 8/8 | 11/11 | 9,748 |
| GPT-OSS first answer | None eligible | None eligible | 0 |
| Gemma after evidence retry | 1/1 | 2/2 | 1,927 |
| GPT-OSS after evidence retry | None eligible | 1/1 | 363 |

For the 96 ordinary attempts, applying the successive decisions to the
same recordings gives **68 verified initially, 72 after evidence recovery
and 91 after format recovery**. The remaining five had incorrect or
unknown facts. For the separate tools-withheld group, verified answers
went from 7 to 11 of 16 after format recovery. These are cumulative
decisions on saved cases. They do not replace historical grades.

### One example for a portal team

Gemma had already received the CKAN result. Its first response listed
the four categories beside 45, 54, 45 and 58. That is readable to a person.
The application expected one ordered line.

```text
ANSWER: 45 54 45 58
```

The second response supplied that line without asking CKAN again. The
client checked every category against the verified counts before accepting
it. Reformatting the reply did not improve factual accuracy. The counts
were correct from the start.

## How did both models handle the same mistakes?

Because GPT-OSS had no first-answer cases, we introduced four formatting
errors into copies of accepted answers from both portals. Each model saw
each error twice per portal. We used labeled counts in reverse category
order, ordered counts missing the answer marker, JSON inside a Markdown
fence and JSON with an extra answer marker. The first two required a line,
the last two a JSON object. Each variant was checked for correct facts
and invalid format before the model saw it.

| Model | Portal | Ordered line | JSON | Counts changed | Extra tokens |
|---|---|---:|---:|---:|---:|
| Gemma 4 E2B | DKAN | 4/4 | 4/4 | 0 | 4,265 |
| Gemma 4 E2B | CKAN | 4/4 | 4/4 | 0 | 3,914 |
| GPT-OSS 20B | DKAN | 4/4 | 4/4 | 0 | 3,133 |
| GPT-OSS 20B | CKAN | 4/4 | 4/4 | 0 | 3,129 |

These are 32 controlled corrections, separate from the observed errors.
The portal column identifies the original source. The model received no
portal identity, address, source response or tools. Repeated examples
share the same four counts. A swap between two categories with 45 awards
would be invisible. Wider testing should vary the values and number of
categories before drawing conclusions about other datasets or models.

## How the checks worked

- We ran `google/gemma-4-e2b` and `openai/gpt-oss-20b` in LM Studio with
  a 32,768-token context, 4,096 reply tokens and no sampling override.
  A new conversation received the requested format, the fixed category
  names and the prior submission as one quoted, untrusted data field.
  It received no independent answer key. The model generated freely.
- The [command](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#recover-a-submission-format) requires the
  original trace, matching model and protocol, a complete verified result
  delivered before submission, and agreement between recorded and newly
  checked facts and format. The same correction code handled the four
  separately audited evidence follow-ups and the controlled inputs in
  the study runner. Those cases are outside the CLI's recording reader.
- A correction had to pass the factual check, format check and original
  grader. Because both replies must match the same verified category map,
  a change in any count fails. A tool request, truncation, refusal or
  ambiguous answer stays on hold. The prior receipt belongs to the first
  attempt. There is no new receipt.
- We matched the 55 scheduled inputs to 55 distinct corrections and
  checked each saved request, supplied text, response and decision.
  Each request was a single loopback model POST. There were **zero tool
  calls and zero portal requests**. The 23 recorded cases used 12,038
  tokens, about 523 per correction. The 32 controlled cases used 14,441.
  All costs are input plus output tokens.
- The [bounded results](format-recovery.json) omit prompts, raw replies
  and request logs. For recorded cases, match panel, model, portal, format,
  instruction mode, block and attempt to the [earlier records](evidence-recovery.json).
  For controlled cases use model, portal, shape and repeat. The three
  values of `case` are `observed`, `after-query` and `controlled`.

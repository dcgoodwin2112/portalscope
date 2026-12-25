# Does JSON improve grouped grant answers?

16 December 2026 · PortalScope AI Agent Observatory · Local DKAN and CKAN

**JSON improved submission compliance in this sample.** The number of
replies with the correct format rose from 18 to 26 out of 32. The number
that also had the right counts rose from 18 to 23. All three well-formed
wrong answers came from Gemma on DKAN without a tool call.

## What changed for each model?

We asked how many of the 202 grants belonged to each award type.
Each cell below gives the number of passes out of eight scheduled
attempts. The arrow goes from the existing ordered answer line to a
JSON object with named counts. The table uses the automated checks.

| Model | Portal | Facts matched | Format valid | Both passed | Exact result received |
|---|---|---:|---:|---:|---:|
| Gemma 4 E2B | DKAN | 8 → 5 | 2 → 8 | 2 → 5 | 8 → 5 |
| Gemma 4 E2B | CKAN | 8 → 6 | 0 → 4 | 0 → 4 | 8 → 7 |
| GPT-OSS 20B | DKAN | 8 → 6 | 8 → 6 | 8 → 6 | 8 → 8 |
| GPT-OSS 20B | CKAN | 8 → 8 | 8 → 8 | 8 → 8 | 8 → 8 |
| **All 32 per format** | | **32 → 25** | **18 → 26** | **18 → 23** | **32 → 28** |

Of 32 JSON attempts, the automated fact check found 25 matches, three
mismatches and four unknowns. The format check found 26 valid submissions,
five invalid and one unknown. A missing determination stays in the denominator.

**Manual review** confirmed that two GPT-OSS DKAN replies had the four
correct values inside an object preceded by extra control text. The
observed text alone cannot establish which part of the model or serving
stack introduced it. Counting those values gives **27 correct, three
wrong and two unknown** under JSON. Neither reply was valid JSON as
submitted. No automated score was changed.

## What a stakeholder should see

- **Gemma on DKAN.** Every JSON reply passed the format check. Three
  had wrong counts and made no tool call. One reported zero for every
  category. The five that received the verified result all passed both
  checks. The absence of a request matters even when the reply looks ready
  for an application.
- **Gemma on CKAN.** Four JSON replies passed both checks. Two more
  had the right counts inside Markdown code fences. One wrote a tool
  call as text and one returned an empty final reply after receiving
  the grouped result. Neither supplied assessable counts.
- **GPT-OSS.** The ordered line passed both checks in 16/16 attempts.
  The two extra prefixes on DKAN account for the drop to 14/16 under
  JSON. On CKAN, GPT-OSS passed all eight attempts under each format.

Across both portals, Gemma gave 14 correct labeled lists that failed the
ordered format. JSON raised its combined passes from 2/16 to 9/16.
The [verified-evidence follow-up](verified-evidence.md) held all three
wrong objects on replay. It also tested whether an explicit instruction
changed agent behavior in 64 fresh attempts.

## How we ran the comparison

We ran 64 fresh local attempts on the [same synthetic grant fixtures](compact-operations.md).
Four rounds contained two attempts for every combination of portal, model
and format. Each combination occupied each position once within a model.
The two local models ran sequentially, Gemma first. All trials completed.
These are repeats of one question. They cannot establish a general
difference between platforms or models.

Both setups provided the table ID, adapter guidance, compact rows,
field examples, a warning on qualifying partial pages, ordinary fetch
and five dedicated aggregate tools. Both models used a 32,768-token
context, a 4,096-token reply limit and up to eight tool calls. Sampling
was left to the local server. Only the system and question instructions
for the answer format changed. There was no server-enforced schema.

- **Ordered line.** The original prompt asks for a final `ANSWER:` line
  with four space-separated counts in the order Competitive, Continuation,
  Cooperative agreement and Formula.
- **JSON.** The prompt asks for just one object with those four exact
  keys, each appearing once with a nonnegative integer value. Key order
  is free. Extra prose, wrappers and duplicate or unexpected keys fail.
- **Facts.** The verified counts were 45, 54, 45 and 58. For either
  format, we checked the entire reply for a complete ordered list, all
  four labeled counts or an exact keyed object. We also allowed a single
  Markdown fence or answer marker around an object for facts only. Empty
  or ambiguous content yields unknown facts. Two categories have equal
  counts, so exchanging those values would be invisible here.
- **Evidence.** We verified both sources and native calculations before
  each two-attempt block and after each model. We checked prompt and tool
  hashes, model identity, local requests and delivery to a subsequent
  turn. The 64 attempts used 124 model replies. Delivery cannot tell us
  why an agent chose its answer.

The private runner retained the original question and grade for trace
compatibility. Its experiment manifest and recorded input hashes identify
the actual instructions. The JSON arm uses the separate
[answer quality checks](reference.md#answer-quality). Its legacy line
grade has no role in the comparison. No portal configuration, shipped
prompt or historical grade changed.

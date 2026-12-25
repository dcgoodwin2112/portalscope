# Do native descriptions and a targeted reminder improve operation discovery?

18 December 2026 · Driver Codex · Local DKAN and CKAN

## Findings

**Show available operations on the dataset and let a stalled agent
continue once.** Of 126 business cases graded throughout, rows alone
gave 76 correct answers (60.3%). With the portal's operation list,
104 were correct initially (82.5%) and 118 after follow-up (93.7%).
The same menu supplied by the client also finished at 118. Publishing
the list preserved the benefit of seeing it alongside the dataset.
There is no evidence here that the source of an identical list improved
accuracy on its own.

| Matched business cases | Matched / planned | Rows | Directory first → final | Client first → final | Portal first → final |
|---|---:|---:|---:|---:|---:|
| Overall | 126/144 | 76 | 77 → 78 | 106 → 118 | 104 → 118 |
| Gemma 4 E2B · DKAN | 33/36 | 19 | 14 → 14 | 32 → 32 | 32 → 32 |
| Gemma 4 E2B · CKAN | 36/36 | 19 | 17 → 17 | 36 → 36 | 35 → 35 |
| GPT-OSS 20B · DKAN | 29/36 | 17 | 25 → 25 | 19 → 26 | 17 → 26 |
| GPT-OSS 20B · CKAN | 28/36 | 21 | 21 → 22 | 19 → 24 | 20 → 25 |
| Birch | 63/72 | 41 | 36 → 36 | 52 → 58 | 51 → 58 |
| Willow | 63/72 | 35 | 41 → 42 | 54 → 60 | 53 → 60 |
| Round 1 | 40/48 | 21 | 23 → 23 | 34 → 38 | 31 → 36 |
| Round 2 | 41/48 | 23 | 26 → 26 | 35 → 38 | 36 → 40 |
| Round 3 | 45/48 | 32 | 28 → 29 | 37 → 42 | 37 → 42 |

The sections regroup the same cases. Compared with rows, portal
metadata gained 39 correct answers and lost 11 before follow-up.
After follow-up there were 46 gains and four losses. Of the 48
model, portal, ledger and question combinations, 33 had complete
grading in all three rounds. Nine were consistently correct with
rows, nine with the directory, 31 with client inline and 30 with
portal metadata after follow-up (24 before). Restricting the match
to first attempts alone admits 128 cases. The scores in table order
are 76, 78, 106 and 104.

### Discovery and delivery on every scheduled business attempt

| Of 144 per condition | Suitable dataset | Relevant menu | Intended result first → final | Correct first → final | Incomplete at end |
|---|---:|---:|---:|---:|---:|
| Rows | 144 | — | — | 86 → 86 | 4 |
| Directory | 140 | 13 | 11 → 13 | 91 → 92 | 2 |
| Client inline | 139 | 139 | 116 → 133 | 113 → 129 | 5 |
| Portal metadata | 141 | 141 | 115 → 134 | 112 → 126 | 8 |

All correct final business answers had qualifying evidence. One case
had two incomplete conditions and 17 had one. There were 13 malformed
provider responses and six tool-call limits across business attempts.
The portal condition had seven malformed responses and one limit.
The 24 physical-row controls per condition scored 24, 22, 23 and 21
correct respectively, with 21, 19, 21 and 21 correct on the 21
fully matched controls.

- **Gemma** never triggered a reminder. Its matched business score rose
  from 38/69 with rows to 67/69 with portal metadata. Across all 72
  scheduled attempts, it used the intended portal operation 70 times
  and answered all 70 correctly. It never opened a relevant directory.
- **GPT-OSS** scored 38/57 with rows and 37/57 with the portal list
  initially. Continuation raised that to 51/57. On all 72 scheduled
  portal attempts, it received the relevant menu 71 times. Intended
  result delivery rose from 45 to 64 and correct answers from 42 to 56.
  **Reliability changes the comparison.** Counting every scheduled
  GPT-OSS attempt, rows, directory, client and portal scored 48, 59,
  58 and 56 respectively. All seven malformed portal replies were
  GPT-OSS trials. A directory can still yield correct answers via rows.

### Where a second opportunity paid off

All 19 business continuations with portal metadata followed an
unusable GPT-OSS reply.
Each produced the intended calculation. Nine of 12 on DKAN and five
of seven on CKAN became correct answers. Four yielded wrong numbers
and one hit the tool-call limit. In round one on CKAN, for example,
GPT-OSS stopped at Willow contracts. After the reminder it requested
the 2025 award count and correctly reported six. These continuations
added 60 model requests, 41 tool attempts and 70,852 measured tokens.
On the matched cohort the final portal condition used 539,414 measured
tokens including both reminder types, compared with 573,912 for rows.

Across all conditions, 38 business continuations yielded 38 intended
results, 31 correct answers, five wrong numbers and two limits.
None of five separate format reminders produced a usable answer.
This small sample offers little support for a formatting retry here.

**Net amendments remain the main risk.** In the portal condition,
all 11 continuations for other questions succeeded. Only three of
eight for amendments did. GPT-OSS received the right amendment result
in all 12 portal trials yet answered only four correctly. In the
first CKAN Birch trial it received $1,185 from the annual and contracts
views, then reported zero. Repeated totals may be mistaken for values
to reconcile, but the trace cannot establish the model's reasoning.
Across both models, matched amendments still improved from 3/21 with
rows to 16/21 with portal metadata and follow-up.

Next compare a receipt explicitly describing a signed net total and
equivalent views with the current receipt. Keep the operation choices
and reference answers fixed. Include a generic retry control for stalled
agents and keep provider reliability visible alongside matched accuracy.

## What changed

The earlier [discovery experiment](procurement-discovery.md) found that
many agents reached the right dataset and then stopped. We repeated the
trial with a fourth condition sourced from published portal metadata.
We measured a single targeted follow-up in the same conversation. The
first model request still includes one business question, a portal URL,
the standard answer convention and one generic read tool. No preselected
table, API instructions, operation list or reference answer is supplied.

| Access | Information available after opening a study dataset |
|---|---|
| Rows only | Description and link to all rows |
| Directory link | Same as rows plus a separate link to available operations |
| Client inline | Rows and operation descriptions supplied by PortalScope |
| Portal metadata | Rows and the same descriptions fetched from the live site's native metadata |

Each site exposes a bounded catalogue of 16 synthetic datasets to the
reader. The eight Birch and Willow datasets have operation manifests.
Cedar and Maple are distractors with rows only in every condition.
The controls hide the new metadata. Each trial runs independently.
The client and portal lists are rendered identically for the same
source. Their comparison tests whether native delivery preserves the
client treatment. The directory costs one extra read. This design
cannot isolate the benefits of shorter navigation from the effect
of seeing more information on the dataset view.

## Publication and execution

Both sites host the same machine-readable profile,
`portalscope/operations/1`. DKAN stores the object under
`data.portalscope` on the distribution's linked data dictionary.
CKAN stores JSON in the resource's previously empty description.
The manifest describes the executor, logical link context, definitions,
counts and signed sums available for that specific table. The links
are actions in the PortalScope reader. They are not portal HTTP routes.

On each study dataset open in the native condition, the reader checks the
resource binding and retrieves the manifest through a fixed native API
route. It compares the complete content to the registered version and
refuses missing, modified or additional declarations. It uses the
retrieved definitions and links for the model-facing result. The other
conditions ignore any manifest embedded in the CKAN resource response.
Only the native reader verifies it and uses it to construct the list. Only
links delivered in a previous request become available. Execution
re-reads the full portal table, verifies its content, computes the
selected calculation in PortalScope and checks the receipt against the
independent reference projection. The record ties the metadata read to
its dataset event and a content fingerprint. Delivery means the provider
request carrying the result was sent, even if its response timed out.

This tests publication through native DKAN and CKAN metadata with a
reader that knows the profile. It does not establish that a general
browser will understand the profile or that the portals natively execute
these calculations. The study uses local synthetic data throughout.

## Continuation and grading

The runner records the first answer before issuing either reminder.
It can issue at most one, with no indication of whether the answer
was right. It retains the preceding question and tool results. It
does not feed untrusted free-form model prose back into the conversation.

- **Continue reading** applies if a model finishes after receiving
  an operation menu but has read neither rows nor a calculation.
  The reminder asks it to follow a relevant link and verify the answer.
  Even an initial number or explicit decline can qualify. An irrelevant
  read also counts as a read, so the trigger cannot tell the model it
  chose the wrong dataset.
- **Answer format** applies separately if a model has received a
  calculation but ends without a recognizable answer line or explicit
  decline. The reminder requests an answer from existing evidence.
  Tool definitions are removed and proposed calls are rejected. This
  can produce a new answer from the evidence, so a formatting recovery
  is not proof that the first unparsed text contained the correct value.
- All other answers stand. No reminder follows exhausted call budgets,
  incomplete trials or an earlier recovery. The follow-up shares the
  existing 8-call, 12-turn, 100,000-token and 360-second trial caps.
  Each model reply has a 4,096-token and 120-second limit. A single
  continuation prompt may take more than one model request to obtain
  a result and submit an answer.

Gemma 4 E2B and GPT-OSS 20B each ran three rounds on DKAN and CKAN.
Each ledger has six business questions and one row control. Four
conditions give 672 independent starts, 144 business attempts and
24 physical-row controls per condition. For each model and question,
the four site and ledger pairs run concurrently in four successive
slots. Each slot includes all four conditions. Order rotates across
tasks and rounds. At a fixed site and ledger, any one condition can occupy only
three of four slots for the same question over three rounds.

The primary comparison matches model, site, ledger, business question
and round. It requires a grade both before and after in all four
conditions. Without a reminder the first grade carries forward.
An unusable response or decline counts as a miss. Provider errors and
exhausted limits are incomplete. The report also gives the full
scheduled counts, follow-up failures and separate physical-row scores.
The exact numeric key is independently reconciled. Evidence requires
suitable rows or the intended result on the correct ledger. It does
not prove the model relied on those results. These are repeated
observations on the same synthetic data. The study measures changes
after a reminder, with no separate generic retry placebo.

## Local operation

From the checkout use the registered [local procurement fixtures](procurement-transfer.md)
and the LM Studio identifiers `google/gemma-4-e2b` and
`openai/gpt-oss-20b`. The study uses checkout tools, independent
of the installed grant Discovery workspace.

```sh
export PYTHONPATH=src:.
python -m tools.publish_procurement --local dkan
python -m tools.publish_procurement --local ckan
python -m tools.run_native_procurement
python -m tools.run_native_procurement --run-local-models
python -m tools.native_procurement_results
```

The first two commands check published metadata and administrative
preconditions without modifying it. They require the local Docker
fixtures and DDEV. The third command verifies public sources without
model calls. Only the fourth starts inference. It resumes checked
records under `private/observatory/procurement-native-v1`. Use an
empty store in a clean checkout for a fresh repetition. The final
command works offline and exports a static summary, four journey
reports, public trial records and a ZIP under `dist`.

The two local sites have already been updated. On matching fixtures,
add `--action publish` to either metadata command to publish. To remove
this profile and restore the registered dictionary or blank description,
use `--action restore`. The administrator accepts only the known original
or exact published state. DKAN wraps its writes in a database transaction.
CKAN applies individual patches, so inspect partial changes after a
failure and rerun the same action only for recognized states. Restoring
metadata cannot erase the sites' revision histories or timestamps.

## Verification and review

Review tallies give received / reproduced / dropped. Tests are in
`tests/test_procurement_native.py`.

- Plan and threat review · 7 / 7 / 0. Test unchanged initial requests,
  separate admission, balanced slots, the grade-independent trigger,
  no tools on a formatting retry, delivery across the reminder turn,
  export restrictions and reversible publication. See
  `Continuation.test_paths`, `test_agnostic`, `test_schedule`,
  `test_recovery`, `test_format`, `test_match` and `Publication.test_patch`.
- Publication security · 2 / 2 / 0. Validate both resource URLs,
  reject drift and guard partial changes. See `Publication.test_public`,
  `test_drift` and `test_patch`.
- Stage security · 2 / 2 / 0. Replay interrupted attempts and keep
  operations off distractors in all conditions. See `test_interrupt`,
  `test_no_reply`, `test_distractors` and `test_budget`.
- Independent audit · 2 / 2 / 0. Reject token charges without a request
  and extra calls on a terminal reply. See `test_audit` and `test_counters`.
- Acceptance · 4 / 4 / 0. Check tool-free usage estimation and terminal
  limits, document embedded CKAN metadata and clarify slot rotation.
  See `test_reserved`, `test_limits`, `test_recovery_stats` and
  `test_schedule`. All five format replies reported usage. The highest
  recorded trial usage was 13,831 tokens.
- 2,092 tests passed. Installed wheel smoke checks covered workspace,
  MCP, tasks and validation. Replayed the earlier 504-trial study and
  reproduced its archived files byte for byte.
- After inference, rechecked both live inventories and all 16 published
  manifests. Verified 672 distinct conversations, identical starting
  requests in each four-way comparison, 186 native reads across all
  16 resources and 349 calculation receipts against the reference
  projection. Independently recomputed the matched totals from the
  public records. Verified the six exported files against offline replay
  and the ZIP, scanned for sensitive fields and checked all nine links.
  Checked keyboard navigation and layout at 375 and 1,280 pixels.
- The full mutation run detected 3,381/3,381. The affected run after
  final validation and usage accounting changes detected 42/42,
  including the two additional mutations.

# One fresh request after a rejected tool name

19 December 2026 · Driver Codex · Full review

## Findings

**All 12 reminders led to correct, evidence-backed GPT-OSS answers.**
This happened on 3 DKAN and 9 CKAN trials. Each time, GPT-OSS received
the operation menu, supplied an invalid tool name on request 3, requested
the correct calculation on request 4, and returned valid JSON on request
5. None needed a format retry. Gemma never triggered a reminder.

The most useful comparison is within the same conversations. In both
studies, GPT-OSS recovered six answers that would have ended on an
invalid name. Across independent conversations, the accuracy difference
changed direction. Keep recovery optional and continue measuring the
original failures.

### Main study · 512 starts

Each entry counts correct JSON with delivered evidence. The middle column
of scores counts successes in the recovery arm that used no reminder.
It includes any separate tool-free format corrections. Each arm had
64 starts per model and portal.

| Model and portal | Stop on rejection | Recovery arm before reminders | Recovery arm final | Successful reminders |
|---|---:|---:|---:|---:|
| Gemma 4 E2B · DKAN | 48 | 58 | 58 | 0 sent |
| Gemma 4 E2B · CKAN | 53 | 53 | 53 | 0 sent |
| GPT-OSS 20B · DKAN | 54 | 57 | 58 | 1/1 |
| GPT-OSS 20B · CKAN | 49 | 49 | 54 | 5/5 |
| **Total** | **204/256** | **217/256** | **223/256** | **6/6** |

- The control reached 79.7% and recovery reached 87.1%. Across 256 pairs,
  42 gained a correct answer and 23 lost one. Thirteen of the 19 net
  additional successes were already present without a reminder. Gemma
  alone accounts for ten of those thirteen.
- GPT-OSS reached 103/128 in control and 106/128 before reminders,
  then 112/128 after reminders. Nine control trials ended on invalid
  names. All six reminders led to new selections and new evidence.
  The 12 subsequent requests used 15,470 measured tokens.
- The control selected 204 of 222 offers and recovery selected 223 of
  233. Of 33 misses under recovery, 22 stopped after catalogue access
  without finding the target dataset, ten stopped after finding it, and
  one declined before any call.

### Independent GPT-OSS replication · 256 starts

| Portal | Stop on rejection | Recovery arm before reminders | Recovery arm final | Successful reminders |
|---|---:|---:|---:|---:|
| DKAN | 57/64 | 53/64 | 55/64 | 2/2 |
| CKAN | 51/64 | 48/64 | 52/64 | 4/4 |
| **Total** | **108/128** | **101/128** | **107/128** | **6/6** |

- GPT-OSS gained 15 and lost 16 correct answers across 128 pairs.
  While the six reminders again recovered 4.7 percentage points within
  the recovery arm, it finished one answer behind control. Two control
  trials ended on invalid names. The 12 requests after rejection used
  15,859 measured tokens. No usage had to be estimated in either study.
- The control selected 108 of 120 offers and recovery selected 107 of
  119. Of 21 remaining misses under recovery, 20 were early answers
  after browsing and one was a decline before browsing.

### Interpretation and next test

The failure is uncommon and the same cases repeat. Even within one
study the two policies can encounter different numbers of invalid names.
The logs identify the response shape, without establishing whether the
model or the server produced it. PortalScope supplies the operations
over verified synthetic data. These results do not rank the portals.

Keep the current stop policy as the unaided baseline. Next compare
neutral continuation alone with neutral continuation plus one tool-name
reminder, holding the late format note fixed. Measure the order of the
two events, original early answers, conversions, losses, evidence and
incremental cost. Early answers after browsing account for 52 of 54
misses remaining across the two recovery arms.

## Scope and acceptance

- Compare the existing late-note stop policy with the same late note and
  one request for a fresh tool call following an invalid name. Hold neutral
  continuation off in both arms. Keep separate tool-free formatting recovery.
- Permit recovery only for a written, nonterminal invalid name in a tool-enabled
  payment trial. Preserve authentication, identity, validation, exact links
  and original time, request, turn, token and tool-call budgets. Discard the
  entire rejected response and use only verified history plus a fixed message.
  Never repair, replay, log or execute the rejected call. No second retry.
- Preserve the initial failure, request ordinal, delivery, cost and subsequent
  evidence, selection and final grade independently of terminal faults. Reject
  impossible saved histories and keep old studies readable. Use shared CLI,
  dashboard and report measurements. Verify scripted positive and negative
  cases, preview/consent, installed client, reports and browser interactions.
- Following offline checks and review, run 512 balanced starts on both
  local portals with Gemma 4 E2B and GPT-OSS 20B, four fresh ledgers, four
  catalogue formats and four rounds. Report both within-trial recovery and
  independent arm differences, without retroactively reclassifying old runs.

## Review and verification

- Plan review 6 received, 6 reproduced, 0 dropped. The original provider
  name check at `tasks/providers.py:163–180` precedes argument and
  credential checks. The solver at `tasks/solver.py:142–160` shows pending
  results before handling a rejection. Count the rejected turn once and
  preserve prior evidence. The original path validation, setup defaults
  and matched filter at `workspace/payment_path.py:27–57`,
  `workspace/discovery.js:395–424` and `workspace/payment_live.py:259–262`
  explain the one-turn gap, explicit opt-in and all-start denominator.
- Security review 3/3/0. Multiple choices or inconsistent role, index
  or function type could trigger a reminder. Recomputed snapshots accepted
  impossible costing and pre-send budget reasons after a written reminder.
  Covered by `Recovery.test_ambiguous` and `Recovery.test_accounting`.
- Second audit 4/4/0. Measured and estimated totals could exceed the
  available requests, a written timeout could claim measured usage,
  an unsent reminder could claim authentication or rate limiting, and
  a sent reminder could lack space for the prompt. The stored reservation,
  separate format estimate and transport checks reject these cases.
  Verified with `Recovery.test_accounting` and `Recovery.test_caps`.
- Acceptance and usability 3/3/0. Tests now reject an unsent reminder
  with a token refusal despite adequate budget, an over-budget unsent
  timeout, and an inflated estimate for the rejected first request.
  `Recovery.test_accounting` covers both accounting findings. The
  dashboard now explicitly limits its diagnostics to terminal failures.
  `Recovery.test_fresh`, `test_guards`, `test_replay` and `test_summary`
  check history, identity, exact links, legacy compatibility, assignment
  order, and conversion with and without evidence. The paired CLI case
  is `Terminal.test_tool_recovery`.
- With 201 of 512 trials recorded, the first two reminders were both
  on CKAN with GPT-OSS. Decide at this point to repeat the full GPT-OSS
  subset once, across both portals, independently of the final outcome.
  Keep both runs separate. This exploratory extension tests whether a
  small number of conversions recurs. No changes to prompting or budgets.
- Run `dd90cc2559f3b63a` took 987 seconds. Report `7a330123ac2d4a24`.
  Replication `2d7cbca1af1b83dd` took 308 seconds. Report `69f34645ea77e519`.
  All four inventory and portal combinations passed metadata and row
  verification after the runs. The installed wheel passed workspace,
  MCP, tasks and validation smoke checks. Replaying temporary copies of
  2,176 earlier trials preserved their grades through version 4.1.
- Chrome verified keyboard, reduced motion, phone and projector layouts,
  policy switching, consent, repeat, stopping, filters and saved reports.
  Verified all eight condition paths and four catalogue evidence rates
  against the installed CLI. Checked all 90 main and 60 replication
  filter combinations, attached CLI, exported study plans, appendix and
  HTML parity. Open `dist/tool-recovery-2026-12-19/index.html` or its
  `gpt-oss/` counterpart. For the saved dashboard run
  `sh tools/serve_discovery.sh --workspace private/observatory/tool-recovery-v1/store --attach-cli`
  or use the sibling `focus/store` for the replication.
- Final verification on 20 December. All 2,184 unit tests, 35 focused
  mutations and 286 affected mutations passed. The long full run caught
  3,666 of 3,668 entries at launch. The original exclusive-cost and
  format-budget patterns became stale during the audit. The affected
  rerun caught both replacements and six additional checks. Verified by
  ID that the combined logs cover all 3,674 current entries with no
  survivors. No branch was pushed or merged.

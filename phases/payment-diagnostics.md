# Diagnosing incomplete payment trials

19 December 2026 · Driver Codex · Full review

## Findings

**All 11 malformed responses in the dedicated GPT-OSS run failed tool-name
validation.** In every case the model had already received a link to
the correct calculation. Five failures were on DKAN and six on CKAN.
PortalScope rejected the response before dispatching a call. No neutral
continuation or tool-free retry had been sent in any of these 11 trials.

This finding applies to the new 256-start follow-up. The historical
17 failures and the 16 failures in the two-model replication cannot be
assigned that precise label from their saved measurements. The new
result suggests a specific failure to test. It cannot tell us whether
the model, the serving software, or their interaction caused it.

### Two-model replication

Run `21ffdd9edeb39f1b` repeated all 512 assignments in 17 minutes 37 seconds.
Each condition used four rounds, the same Ash, Elm, Oak and Spruce
ledgers and four catalogue formats. Both conditions used the late JSON
note. Only the continuation arm allowed one neutral follow-up after an
early answer. These are fresh conversations with correlated cases.
All starts are included, even if the final reply was incomplete.

| Model and site | Correct with evidence, control → continuation | Correct after follow-up | Malformed replies |
|---|---:|---:|---:|
| Gemma 4 E2B · DKAN | 51 → 64 of 64 | 6/6 | 0 |
| Gemma 4 E2B · CKAN | 54 → 63 of 64 | 14/15 | 0 |
| GPT-OSS 20B · DKAN | 57 → 59 of 64 | 4/5 | 7 |
| GPT-OSS 20B · CKAN | 52 → 60 of 64 | 7/8 | 9 |
| Total | 214 → 246 of 256 | 31/34 | 16 |

- Evidence-backed accuracy rose from **83.6% to 96.1%**. Across 256
  paired assignments, 38 gained evidence and six lost it. The result
  agrees in direction with the earlier 215 → 239 of 256. The two arms
  used 1,187,150 and 1,334,688 measured tokens, a 12.4% increase.
- Target offers rose from 233 to 254. In the 232 pairs with both links
  offered, selections went from 213 to 226. The size of that change
  varied across runs. In this replication, the agent obtained evidence
  after 21 of 24 catalogue stops and all ten dataset stops.
- All 16 malformed replies failed validation after the target menu.
  Eight occurred in each arm. Fifteen preceded any continuation, one
  followed it. The first diagnostic version could identify the validation
  step but could not distinguish tool names from other validation errors.
- The reader separately refused 16 unavailable links and two unknown
  tools across 17 trials. All 17 ended with correct JSON. A refusal
  permits further work within the existing budget. Malformed responses
  end the trial. Grouping them together would obscure that difference.
- The matched view retained 52 of 64 cases. It excludes incomplete trials
  by construction, so use All starts when inspecting failures.

### GPT-OSS follow-up

Run `e993bef1be72423d` repeated just the 256 GPT-OSS assignments in a
fresh workspace in 5 minutes 13 seconds. The more detailed classifier
changed no model input, retry policy or acceptance rule.

| Portal | Correct with evidence, control → continuation | Malformed | Correct after follow-up |
|---|---:|---:|---:|
| DKAN | 56 → 61 of 64 | 5/128 | 5/6 |
| CKAN | 55 → 59 of 64 | 6/128 | 11/11 |
| Total | 111 → 120 of 128 | 11/256 | 16/17 |

The 11 invalid tool names represent 4.3% of all starts and 11 of 25
unsuccessful starts. Ten occurred on request three after the catalogue
and target menu. One followed an earlier refused link and occurred on
request four. All eleven occurred on Ash or Elm. The reader refused
25 unavailable links in 18 trials, 17 of which ended correctly.
The trial that ended with an invalid tool name also had a link refusal,
so the two groups overlap.

An invalid tool name means a supplied name failed the existing string
and syntax checks. Empty names, valid but unregistered tools, and
unusable argument objects have separate labels. The diagnostic retains
no name or arguments. The study cannot recover a model's intended
operation from a rejected response.

### Next experiment

Compare the current stop policy with one bounded request for a fresh
tool call after an invalid name. Keep the verified history and the
existing tool definitions. Never repair, execute or echo the malformed
call. Measure first-pass failures, recovered evidence and correct JSON,
additional tokens and failures introduced by retrying. Keep this
separate from neutral continuation after a completed answer. Include
all four ledgers to test whether the Ash and Elm pattern persists.

## Scope and acceptance

- Determine what the previous measurement can show. Keep old workspaces
  readable without inferring missing observations.
- Classify failures by a bounded set of protocol observations inside the
  live payment model adapter. Distinguish missing calls, malformed envelopes,
  unusable tool arguments, unexpected stop reasons and calls during a
  tool-free retry. Track refused calls separately. Do not save or display
  raw model content, identifiers, exception text or arguments. Preserve
  rejection, identity, delivery, budgets, scoring, and recovery behavior.
- Surface counts and trial details in Discovery, CLI and saved reports,
  including when the reply failed relative to a continuation or format
  retry. Require closed validation on restored trials. Exercise scripted
  positive and adversarial cases and installed CLI and browser parity.
- After review repeat the 512-trial continuation benchmark unchanged on
  the two registered local portals. Report observations across all starts
  and distinguish protocol failures from early answers. No automatic
  repair, provider changes or remote actions. Recommend a separate
  experiment only if the observations warrant it.

## Follow-up scope

The first seven malformed starts in the replication were rejected during
provider validation. Add finer labels for the existing checks in protocol
4.1 and run a separate 256-start GPT-OSS replication with the same cases
and budgets. Keep the initial observations under version 4. Do not infer
which detailed label would have applied to a prior run.

## Verification

- Plan review 4 received, 4 reproduced, 0 dropped. The original
  `discovery/run_discovery.py` lines 102–128 and `tasks/providers.py`
  lines 149–180 and 256–265 establish the parsing order. Preserve
  identity and safety checks before classifying rejected finishes.
  `tasks/solver.py` lines 161–202 shows why the reader should count only
  refused calls already processed. `payment_live.py` lines 127–164,
  248–265 and 298–318 established the need for explicit legacy replay,
  a closed schema and an all-start denominator.
- Security review 0/0/0 for the initial implementation. The incremental
  check raised one compatibility issue, reproduced in the shared
  version string and resolved with protocol 4.1 and a fresh owner.
  The reviewer compared 2,304 offline response combinations and found
  the same provider decisions. No new inference input or outside service.
- Acceptance walkthrough 4/4/0 and second audit 3/3/0, with overlap.
  Swapping the rounds of two failed starts originally left the report
  unchanged. The appendix now identifies each affected start and its
  phase. Both UI views show refusal reasons. Fixed ambiguous empty
  non-list call containers and the README reference. Replay rejects
  an identity or overload failure that also dispatched a call on the
  same turn. A scripted 512-start stress report preserved 3,584 refusals.
- `tests.test_payment_diagnostics.Diagnostics` covers protocol categories,
  mixed refusals, recovery order, saved-trial validation and appendix
  detail. `tests.test_terminal.Terminal.test_payment_diagnostics` checks
  the CLI, compact counts and saved reporting. Temporary copies of 1,408
  earlier trials retained their original grades. Both inventories on
  both sites passed post-run metadata and row checks.
- The installed wheel passed workspace, MCP, tasks and validation checks.
  Chrome exercised keyboard navigation, reduced motion, phone and
  projector layouts, scripted and live filters, stopped runs, repeat,
  report preview and reopening. Verified 90 and 60 filter combinations
  respectively, all eight condition paths, the exported plans, the two
  trial appendices and agreement with the attached CLI.
- Saved reports `6f9a5a625a2397b8` and `48313e2d95ed8f76`. Open the
  local exports in `dist/payment-diagnostics-2026-12-19/` and its
  `gpt-oss/` subdirectory. To inspect live results without further
  inference, use `sh tools/serve_discovery.sh --workspace private/observatory/payment-diagnostics-v1/store --attach-cli`
  or substitute `private/observatory/payment-diagnostics-v1/focus/store`.
- Passed 2,176 tests and 40 focused diagnostic mutations. The full
  mutation run caught 3,623 of 3,626 launch-time entries. Three original
  search patterns became stale during the 4.1 refinement. The affected
  run caught all 173 entries, including the three updated patterns and
  13 additions. Verified the combined logs cover all 3,639 current
  entries with no survivors. No branch was pushed or merged.

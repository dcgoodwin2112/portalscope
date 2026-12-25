# Combining neutral continuation and tool-name recovery

20 December 2026 · Driver Codex · Full review

## Findings

**Combined follow-ups returned 502 correct answers with evidence in
512 starts (98.0%). Continuation alone returned 493 (96.3%).** The
difference was four answers on the unfamiliar ledgers and five on the
original inventory. The policy is useful for completing this task.
Final accuracy alone conceals how often the agent needed help.

### Where the agent succeeded

These are the same 1,024 starts, pooled descriptively. Each row shows
a different requirement. The first three use only evidence and answers
before any continuation, name reminder or tool-free format correction.
The standard late JSON note and PortalScope calculation are available
in both conditions throughout.

| Measure | Unfamiliar | Original | Total |
|---|---:|---:|---:|
| Received evidence before follow-ups | 419 | 430 | 849 (82.9%) |
| Verifiably correct counts with evidence before follow-ups | 409 | 424 | 833 (81.3%) |
| Correct counts in valid JSON with evidence before follow-ups | 378 | 400 | 778 (76.0%) |
| Final correct JSON with evidence | 490 | 505 | 995 (97.2%) |
| All starts | 512 | 512 | 1,024 |

- Among the 849 that received evidence directly, 55 Gemma answers
  had correct counts in an unacceptable format. The checker could not
  establish the counts in 16 GPT-OSS replies. These are unknowns.
- Of the 995 final successes, 778 needed no follow-up, 71 needed only
  a format correction, 134 used continuation without a name reminder,
  11 used a name reminder without continuation, and one used both.
  Four of the continuation successes also used format correction.
  Each start appears once in this breakdown.
- Continuation reached evidence and correct JSON in 135 of 147 uses.
  No initially correct early answer was lost. The early answers in
  these runs were all unsuccessful, so this does not establish that
  continuation always preserves an initially correct answer.
- The combined policy encountered 15 GPT-OSS trials with an initial
  tool-name failure. In 13, a reminder was sent. Twelve led to the
  correct operation and a supported answer. The other two initial
  failures did not qualify for a reminder. We do not retain the raw
  response or have evidence for the specific failed guard. Gemma
  triggered no tool-name reminders.
- The 13 reminders led to 31 further requests and 43,585 measured
  tokens, including subsequent tool use. Across both policies, the
  union of all follow-up and format-retry requests used 790,195 of
  5,538,127 tokens (14.3%). No usage was estimated.

### Independent policy comparisons

Each score is correct JSON with evidence out of 64 starts. Each pair
matches model, portal, ledger, round and catalogue. The two conversations
in a pair are independent. Repeated trials on the same tasks are
correlated. The observed difference is descriptive.

| Inventory | Model | Portal | Continuation | Combined | Successful reminders |
|---|---|---|---:|---:|---:|
| Unfamiliar | Gemma 4 E2B | DKAN | 64 | 61 | None sent |
| Unfamiliar | Gemma 4 E2B | CKAN | 63 | 64 | None sent |
| Unfamiliar | GPT-OSS 20B | DKAN | 59 | 60 | 2/3 |
| Unfamiliar | GPT-OSS 20B | CKAN | 57 | 62 | 3/3 |
| Original | Gemma 4 E2B | DKAN | 62 | 64 | None sent |
| Original | Gemma 4 E2B | CKAN | 64 | 64 | None sent |
| Original | GPT-OSS 20B | DKAN | 62 | 63 | 3/3 |
| Original | GPT-OSS 20B | CKAN | 62 | 64 | 4/4 |

- Unfamiliar inventory, Ash, Elm, Oak and Spruce. Continuation scored
  243/256. Combined scored 247/256, including five successes after a
  reminder. There were 12 paired gains and eight losses. Ten control
  trials and three combined trials were incomplete. All 74 attempted
  continuations and six attempted reminders were delivered. Both
  inventories verified again before starting the transfer check.
- Original inventory, Birch, Willow, Alder and Linden. Continuation
  scored 250/256. Combined scored 255/256, including seven successes
  after a reminder. There were six paired gains and one loss. Three
  control trials were incomplete. All 73 attempted continuations and
  seven attempted reminders were delivered.
- The nine-answer difference across policies came from GPT-OSS
  (240/256 to 249/256). Gemma finished at 253/256 in each policy.
  Reminder conversions and differences across arms answer different
  questions. Twelve conversions in the same conversations do not imply
  twelve extra correct answers relative to separate control starts.

### Two trial paths worth inspecting

1. CKAN, Alder, links, round 4. GPT-OSS declined after the catalogue.
   Continuation led to the target menu. The next reply used an invalid
   tool name. After the reminder, GPT-OSS requested the half-year
   calculation and returned correct JSON. This was the only live trial
   with both messages. Its four extra requests used 4,345 tokens,
   counted once. The opposite sequence is covered by scripted trials.
2. DKAN, Spruce, concise, round 4. After the menu and a rejected
   name, GPT-OSS requested unavailable links six times and exhausted
   the eight-call limit. The failed trial remains in the denominator.
   No rejected call was replayed and no new link was granted.

### Decision point

A publisher needs to distinguish portal access from agent assistance.
The catalogue comparison makes this visible. Titles delivered evidence
before follow-ups in 234/256 starts, compared with 198/256 for concise
descriptions. After all help, those results were 255/256 and 247/256.
The first gap was 36 starts and the final gap was eight. This is
exploratory evidence for these particular catalogues, models and
questions. It does not rank DKAN against CKAN or prove that shorter
descriptions work better elsewhere.

**Recommendation.** Keep both follow-ups opt-in. Make first-pass
evidence, first-pass factual accuracy and final supported answers
separate headline measures in portable reports and the workspace.
Next, test a publisher-controlled change on a different dataset using
native portal capabilities. Keep the agent policy fixed. Show discovery
and answer quality before rescue alongside any added model cost.
Decide on that direction before further tuning the payment benchmark.

## Scope and acceptance

- Compare neutral continuation with the same continuation plus one fresh
  request after a rejected tool name. Both keep the same late JSON note
  and separate tool-free format retry. Default policies remain unchanged.
- Preserve the current eligibility checks and fixed messages. Permit either
  order once each under the original caps. Never replay rejected content.
  Verify prior evidence, disclosure, chronology, terminal and unsent events,
  and token accounting in scripted trials and restored histories.
- Expose both policies in setup, previews, CLI, compact reads, filters and
  reports. Record the order, original early answer, first name failure,
  new selections, evidence, conversions and losses, and incremental cost
  without double counting. Keep older studies readable.
- Following offline checks and independent review, run 512 balanced starts
  with local Gemma and GPT-OSS on local DKAN and CKAN, four catalogue
  formats, four unfamiliar payment ledgers and four rounds. If delivery
  works reliably, test transfer on the original four ledgers with both
  models and portals. Keep results separate. Decide whether the next
  question calls for a different benchmark or product direction.

Proceed to the original inventory with four rounds if all 512 starts
settle, both event types occur, every attempted message is written,
both inventories verify, and there are no transport or storage errors.
Judge feasibility independently of grades. Keep all starts for the
main comparison and use matched-only as a sensitivity check.

## Implementation and verification

- Plan review 7 received, 7 reproduced, 0 dropped. The previous
  `payment_path.py:27–57`, `payment_live.py:117–178` and
  `payment_recovery.py:15–67` assumed one gap or a fixed order. The
  two old cost summaries overlapped. The scheduler and report selected
  different baseline names. `discovery.js:417–429,571–578` needed
  explicit policy selection and chronological insertion. Terminal
  diagnostics needed the last written intervention. The transfer
  criterion above was set before examining live outcomes.
- Security review 6/6/0. Replayed forged blocked requests with no
  preceding action, impossible opening and format reservations, retry
  costs that ignored earlier estimates, a fabricated selection after
  refusal and a token component over the provider bound. Also checked
  correct early answers followed by a rejection or blocked message.
  Fixed and tested in `Combined.test_reservations`, `test_prior_correct`,
  `test_blocked` and `test_validation`.
- Separate audit 3/3/0. The prior charge validator accepted extreme
  tool growth, independent rounding of adjacent fixed messages and an
  empty list for an unsent first request. Replay now bounds each tool
  step and carries possible history sizes through fixed prompts.
  `Combined.test_growth` covers all three.
- Acceptance and usability review 3/3/0. A later refusal appeared before
  earlier messages, a catalogue allowed an impossible change in size,
  and a written tool-free deadline could claim measured usage. Replayed
  the exact failure examples after fixing them. See `test_chronology`
  and `test_written_deadline`. The catalogue size is derived offline
  from the pinned inventory. Other tool payloads have size bounds, so
  validation cannot prove the exact size of every model request.
- `Combined.test_orders` exercises both event orders, gaps at the
  beginning and end, no replay of rejected content and separate
  formatting. `test_pairs` checks balanced assignment and incomplete
  cohorts. `Terminal.test_combined_payments` checks preview, changed
  consent, execution, compact output, repeat and the saved report.
- The installed wheel passed workspace, MCP, tasks and validation checks.
  Reopened temporary copies of 2,944 earlier starts across six protocols
  without changing their grades. Chrome exercised scripted paths for
  both orders, lost answers, keyboard use, narrow and wide viewports,
  reduced motion, consent, preview, stopping, repeating and reports.
- Local run `aedc817dbeec66a6` took 1,129 seconds and generated report
  `d8133fdf41b7408e`. Transfer run `350c7ad7775da0f9` took 1,206 seconds
  and generated report `cc9fe198d3fbda7b`. All four metadata and row
  checks passed before, between and after the studies. Verified 90
  filter combinations per study, including all starts, matched cases,
  per-request costing, ordering, per-trial report appendix, exported
  plan, attached CLI and saved HTML. Both Chrome sessions matched
  eight condition paths and four catalogue totals in the installed CLI.
- Local exports are under `dist/combined-payments-2026-12-20/` and its
  `original/` folder. For the dashboard run
  `sh tools/serve_discovery.sh --workspace private/observatory/combined-payments-v1/store --attach-cli`.
  Substitute the sibling `original/store` for the second inventory.
- Passed 2,196 unit tests and 30 focused mutations. Nine older guards
  initially survived because newer charge checks rejected the same
  malformed histories first. Added independent version 5 fixtures in
  `test_pre_charge_guards` and `test_pre_charge_diagnostics`. All 220
  affected mutations passed on rerun. The full run caught 3,699 of
  3,700 entries from launch. The format reservation pattern changed
  during the rounding audit. The final affected run caught its
  replacement and four additions. The combined logs cover all 3,704
  current entries by ID with no survivors. The verified local ZIP
  includes both reports, study definitions, measurements, screenshots
  and `summary.html`. No branch was pushed or merged.

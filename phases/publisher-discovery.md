# Publisher changes and independent discovery

20 December 2026 · Driver Codex · Full review

## Findings

**Specific titles were the strongest change.** Independent evidence
receipts rose from 105/128 (82.0%) to 118/128 (92.2%). First-pass
supported answers rose from 95/128 (74.2%) to 114/128 (89.1%).
The effect is much harder to see after assistance, when 125/128
and 128/128 succeeded. Title changes reduced successful trials that
needed help from 30 to 14 and measured token use from 842,180 to
812,197. These results cover all 640 assigned trials. Every trial
returned a final grade. Initial failures remain in the denominator.

| Native dataset change | Independent evidence | Correct counts | Valid JSON | First-pass supported | Assisted success | Final supported |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 105 | 104 | 95 | 95 | 30 | 125 |
| Specific titles | 118 | 118 | 114 | 114 | 14 | 128 |
| Coverage descriptions | 100 | 99 | 98 | 97 | 28 | 125 |
| Calculation documentation | 69 | 68 | 68 | 67 | 43 | 110 |
| All three | 78 | 78 | 78 | 77 | 29 | 106 |

Each row covers 128 trials. Correct counts and valid JSON are
independent first-pass checks. Supported answers require both with
evidence. Assistance includes only trials that succeeded after at
least one follow-up. None of the final correct answers lacked evidence.

### Independent evidence by model and site

Each cell covers 32 starts. The last two columns compare the 128 starts
with the corresponding baseline cases. Counts are paired changes in
independent evidence receipt.

| Change | Gemma DKAN | Gemma CKAN | GPT-OSS DKAN | GPT-OSS CKAN | Gained | Lost |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 27 | 25 | 27 | 26 | — | — |
| Titles | 28 | 30 | 30 | 30 | 21 | 8 |
| Coverage | 21 | 21 | 31 | 27 | 17 | 22 |
| Documentation | 11 | 4 | 27 | 27 | 12 | 48 |
| All three | 12 | 7 | 29 | 30 | 13 | 40 |

- **Titles helped in both blocks.** The changes were 52 → 60 and
  53 → 58 out of 64. Across blocks the target menu reached 121 trials
  instead of 112. Selections rose from 105 to 118. For supported
  first-pass answers, 30 matched cases improved and 11 regressed.
- **Most of the net gain came from Ash.** Evidence receipts per 32 starts
  were Ash 19 → 31, Elm 25 → 30, Oak 32 → 29 and Spruce 29 → 28.
  Without Ash, the change was 86 → 87 in 96 starts. The two ledgers with
  high initial discovery had little room to improve. The data do not
  support a universal renaming rule.
- **Coverage had opposite effects.** GPT-OSS improved from 53 to 58 of
  64. Gemma declined from 52 to 42. Documentation in the description
  had a larger downside. Gemma reached evidence in 15/64, with 38 early
  answers before the target menu and 11 more after the menu but before
  evidence. GPT-OSS reached evidence in 54/64. With all three changes
  the split was 19/64 and 59/64. These observations describe stopping
  points, not the models' internal reasons.
- **Recommendation.** Pilot titles that lead with the subject and
  distinguish the raw ledger from the transaction view. Prioritize
  collections with low baseline discovery. Compare keeping the calculation
  note on the detail page against repeating it in catalogue summaries,
  controlling for length. Test on new data before recommending a default.

## Study design

One question asks how many USD payment transactions occurred in each half
of 2025, including payments before cancellation. Each conversation starts
from a portal URL. The reader lists the same 20 native catalogue entries
and links in the same order for every profile on each portal. It verifies
public metadata and row pins before dispatch, uses that public snapshot
for summaries, checks metadata on dataset access and recalculates from
verified source rows. PortalScope supplies the read tool and calculations.
No API or selected operation changed.

On each site, only the four unfamiliar synthetic ledgers (Ash, Elm, Oak
and Spruce) and their four payment views vary. For the Ash view, for
example, the changes are as follows.

| Profile | Published change |
|---|---|
| Published baseline | Keep “Distinct payments Ash” and the original description. |
| Specific titles | Rename the view “Ash procurement payments by transaction” and the ledger “Ash procurement ledger including payments”. Keep descriptions. |
| Coverage | Keep original titles. Describe the event, unit, date span, currencies and treatment of duplicate IDs or cancellations. |
| Reference | Keep the original text and append documentation naming the PortalScope half-year calculation, payment date, year, currency and counting rule. |
| Bundle | Use specific titles and coverage descriptions with the same calculation note appended. |

Gemma 4 E2B and GPT-OSS 20B ran on the same local provider. Use four
parallel trials, one model at a time, four rounds per block. Every
profile has eight starts per ledger, model and portal across two blocks.
Run the table top to bottom and then bottom to top. Align each profile
with its block's control by model, site, ledger and round. Each profile
has 128 starts. The model never receives the profile name or expected
counts. Timing, limits, question, original tools, follow-up triggers
and grading are fixed. Each study starts with a fresh conversation per
trial. The ledgers have appeared in earlier tests.

**Primary measure.** Count target rows or half-year counts sent to the
model before any continuation, tool-name reminder or format retry. A
target offer, link selection and result delivery are distinct observations.
Grade the answer at the earliest interruption or before a format retry
when no earlier intervention occurred. An invalid name gives no initial
answer. Count facts and JSON independently, then require both plus
evidence for a supported success. The configured late JSON note remains
available with the first grouped result. “Independent” is relative to
this fixed reader and policy.

**Limits.** These are repeated observations of two local models on four
related payment ledgers. Timing, provider variability and correlated
observations preclude broad causal claims. Catalogue and dataset text
change together, so the experiment does not isolate text length, placement
or each term's effect. Reversing order reduces one source of bias. It
does not create independent replications on new data.

## Scope and acceptance

Measure evidence received, factual accuracy, formatting and supported
completion before follow-ups on every started live payment trial. Attribute
final results separately. Preserve unknowns and interrupted trials. Show
the same measures in the CLI, workspace and saved reports.

Compare publisher-controlled title, scope and documentation changes under
one fixed discovery protocol on the four unfamiliar synthetic ledgers. Use
only local DKAN and CKAN fixtures with Gemma and GPT-OSS. Check public
metadata and data against pinned expectations. Keep any temporary changes
to synthetic assets local, reversible, guarded against drift and outside
the workspace service. Restore and verify before closing. No external
publication, new dependencies or changes to model permissions.

Done when matched trials and all starts are reported separately, the
installed workflow and browser have been exercised, and the reviews,
tests, safety checks and limitations are recorded.

## Operation and safety

The [reference](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#independent-discovery-and-native-metadata)
covers setup and recovery. The installed CLI and dashboard remain read-only
on both portals. The separate, checkout-only helper limits publication
to pinned local Docker projects, synthetic owners, known public IDs,
one resource per record and exact current text. DKAN also compares
public and draft data. CKAN uses a guarded package patch. The helper
rechecks original data after each block of trials for a profile and
attempts both restorations even after a partial failure. The guarded
restore command handles a hard interruption. Native edit timestamps
and revision history can persist. Use exclusive access to the two
disposable sites during publication.

## Review and verification

- Full plan review, 5 received / 5 reproduced / 0 dropped. The cached
  summary and metadata checks in `payment_reader.catalogue_page` and
  `metadata` would have omitted or refused changed content. Public
  summaries now use verified native fields. `payment_sequence.catalogue_size`
  includes the profile via the mode key. The pre-format grade in
  `payment_reader.trial` can include two earlier interventions, and
  old snapshots lost pending jobs. Use chronological observations and
  durable batch assignments. The previous publication tool had no
  cross-site rollback. Use a separate guarded context.
- Security review, 2/2/0. Reproduced mixed-round pending identities
  in a rehashed interrupted record and an unwritten assignment on
  failed storage. Reject non-prefix histories and persist the full
  assignment before dispatch. A failed initial save launches no job.
- Fresh audit, 3/3/0. A dispatch-first attempt exposed an unrecorded
  start on storage failure. A settled-only partial record could omit
  round one. Zero-start reports could claim verified publication.
  The final worker, replay and report tests cover all three.
- Acceptance, 4/4/0. Confirmed the zero-start claim, hidden first-pass
  failures in matched reports, a correct guess missing from the
  unsuccessful filter, and lost attempts on partial worker submission.
  The UI now filters by supported success. Reports label pre-format
  grades and include first-pass measures for matched and model/site
  groups. Settled results survive worker failure. Other assigned jobs
  remain visible as unknown.
- `Publisher.test_fields`, `test_limits`, `test_restoration`, `test_storage`,
  `test_partial_submit` and `test_partial` cover native projections,
  admission, rollback, versioning, interrupted histories and reports.
  `test_cutoff` and `test_pair` test both event orders, missing replies,
  independent grading, evidence and all-start pairing.
  `Terminal.test_publisher` covers CLI preview, consent, execution,
  comparison, compact output and saved reporting.
- The installed wheel passed workspace, MCP, task and validation checks.
  Chrome exercised the installed dashboard with real local run copies,
  keyboard activation, reduced motion, consent reset, comparison by model
  and portal, individual trial filters, matched cases, repeat, reports
  and the older saved study at 390, 1280 and 1440 pixels.
- Nine historical studies across versions 1–6 retained their original
  trials and scores. The previous 1,024 starts reproduced 849 initial
  evidence receipts, 833 supported factual answers, 778 first-pass
  supported JSON answers, 217 assisted successes and 995 final successes.
- The complete suite passed all 2,205 tests. All 17 new mutation cases
  passed. The new chronology check caught a missing first job before
  the older completion check ran, so the latter initially survived.
  Added a missing-last-job example to `Runs.test_restore` in
  `tests/test_payment_live.py`. The final changed-file run detected
  175/175 mutations. The full run detected 3,720/3,721. Its
  `publisher-pending` search string became stale as the audit tightened
  replay validation. The corrected mutation passed the final affected
  run. The union covers all 3,721 current IDs, with unique search
  strings verified for the current tree.

## Local evidence

All ten runs finished. Each verified full public admission before the
models started. Both original site inventories and both unfamiliar
inventories passed metadata and row checks after all temporary changes.
The installed CLI reproduced every study, all 40 model/site groups and
eight paired comparisons. Ten saved reports, ten exported setups and ten
trial files are in `dist/publisher-discovery-2026-12-20/` alongside
`index.html` and `metrics.json`. Verified links, desktop and mobile
layouts, and all 46 files in the sibling ZIP.

| Profile | Block 1 run | Block 2 run |
|---|---|---|
| Baseline | `78cced84a6045921` | `de270103923a3072` |
| Titles | `4ff559df90ca566a` | `8e1cf8e7e35d2fc5` |
| Coverage | `b9a4309111ed981d` | `5e19687a35a3a03a` |
| Documentation | `9eaef10b986504a1` | `261e29ce162e0f8f` |
| Bundle | `9ec8708e84aee964` | `d2e1bb74eaeac59f` |

Open the saved studies locally with
`sh tools/serve_discovery.sh --workspace private/observatory/portal-optimization-v1/store --attach-cli`.
In Compare, pair each profile with the baseline from the same block.
The workspace contains the measured data. No model or portal calls
are required to inspect saved comparisons.

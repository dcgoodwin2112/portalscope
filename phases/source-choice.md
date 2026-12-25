# 0.11b · Independent source choice

Base `0122b67` · Critical · Codex integrates the reader, workspace,
CLI, UI, verification and reports. Fable 5.2 proposes one isolated pure
scorer without write access. Codex independently tests its implementation.
Fresh Fable reviews the plan, integration and fixes.

## Contract before implementation

An operator nominates 2–8 resources across at least two datasets in a
targeted 0.11a scan. Include plausible alternatives. Choose one target and
an unambiguous question about the number of records, with no filter or
numeric hints. Verify this interpretation manually. Preselect the pool
and target before outcomes. Only the operator sees the key.

Recheck the full selection on both platforms. Verify every row count via
the existing bounded whole-table reader before starting a trial. Stop on
drift, unavailable data, duplicate cards or an unverified total. Freeze
counts and record the protocol, presentation and table fingerprints.
Keep these private. The model can request one curated catalogue, read
one candidate and answer once. It receives no grader feedback, IDs from
the selection, example answer or arbitrary network access. Distinguish
source choice, target count delivery, numerical accuracy, format and
supported success. A correct answer on a same-count rival fails support.
A scripted first-choice control exercises the flow without inference.

## Independent review and controls

Fable agreed on 0.11b followed by 0.11c. Adopt its recommendation to split
verification into a core review and an integrated review. Use fresh
target-independent permutations, disclose chance, freeze counts, reject
indistinguishable cards and retain private fingerprints now. Do not
attribute changes to a title without stronger repeated evidence in 0.11c.
Do not infer a model effect from a scripted control or a single trial.

- A · Test strict scoring, protocol failures, same-count rivals, receipt
  binding and both CLI fixtures. Ensure blocked runs make no model calls.
- B · Verify local model boundaries using stubs, operator consent, CLI
  preview, export, repeat, compact and attached execution. Test keyboard,
  narrow layout, result inspection and printable reports. Check the
  installed wheel and supply a fresh operator with published guidance.
- Only the coordinator runs commands. Never forward raw portal records,
  credentials, private questions or model output to reviewers. Withhold
  free text and identifiers from portable reports. Existing network,
  pacing and local grant rules apply. No live benchmark or staging edits.

## Review evidence

The coordinator sent scoped source and synthetic examples to fresh
`claude-fable-5-2` sessions without tools. Fable proposed the parser and
scorer in text. Codex inspected them, wrote the truth table and integrated
them. There were no simultaneous writes. See the
[two-phase assessment](../REVIEWERS.md#assessment-after-011a-and-011b).

**Core review** · Eight findings received. Five reproduced, one partially
reproduced, two raised design risks. The script already refused live
models. Consent is mandatory on the live path. Full operator records are
private. The original view exposed the grading snapshot during progress,
so the implementation now waits until completion. The proof is an
accidental-edit check that includes the protocol prompt, run ID, settings
and view. It cannot authenticate an operator or identify model weights.

| Case | Result |
|---|---|
| A label would disappear after cleaning | Block missing, unsafe or indistinguishable labels. The two adapters handle null resource titles and descriptions when the remaining labels distinguish the cards. |
| Missing reply, timeout, provider error or cancellation | No score. A cancelled request that also failed to parse used to get marked failed. Recheck cancellation before mapping provider errors. |
| Number embedded in a question | Check individual digit sequences and grouped forms against verified counts. Operators still check words, scope and clues in metadata. |
| Negative zero, duplicate key, bare count or same-count rival | Strict unsigned JSON for the required format. The separate factual and support tests prevent accidental credit. |
| Different question, target, model or selection on a repeat | Reject conflicting baselines. Recheck current metadata before starting. Bind the target to both dataset and resource. |

**Integrated review** · Tree `a82ef392800a`. Six principal findings,
one reproduced, two addressed defensively and three dropped after
verification. Requiring identical presentation made fresh-order repeats
rarely comparable. `ProviderBoundary.test_order` now checks for the same
pool with order flagged and rejects data changes. The resource ownership
guard and numeric hint check were strengthened. Existing API guards
reject unfinished and cross-kind baselines, the fetcher has a 60-second
per-call limit and the terminal tests reopen the workspace between every
command. Test coverage was also extended for report exclusions and stop
during a request.

**Fresh audit** · No confirmed blocker. Six verification requests covered
staging the tested code, safe rendering, null labels, source kind, malformed
arguments and both report formats. The direct action now explicitly rejects
unknown fields. The authenticated full comparison includes private baseline
records by design. Compact comparison and printable reports exclude the
private question, target IDs, card text, answer and seed.

## Acceptance

- `tests.test_source_choice` covers the scoring truth table, strict parsing,
  premature guesses, turning down malformed reads, progress privacy,
  cancellation, changed order, drift, model consent and delivery. A local
  provider double records the three requests for inspection. An unreadable
  rival and ambiguous cards prevent any model request.
- `tests.test_terminal.Terminal.test_source_choice` runs both adapters,
  checks saved and compact results, reopens and alters a saved record,
  repeats, compares and checks Markdown and HTML. A same-count rival is
  deliberately present. The scripted first choice can be right or wrong.
- A fresh operator received the installed guide and produced six CLI
  argument lists. Codex reviewed and ran them on both disposable platforms
  with the corresponding handles. Scan, source test, compact inspection,
  repeat, compact comparison and HTML report succeeded. An earlier harness
  invocation that omitted the guide was discarded.
- Chrome covered keyboard selection, disclosure gating, plan preview,
  results and report at 1,300 and 390 pixels with reduced motion. A radio
  input initially occupied the entire row. A width check verifies the fix.
  A second pass on both fixtures rendered literal image markup as text
  and handled null descriptions and resource labels.
- Two mutations exposed weak assertions for provider retry and omission
  of the second report section. Test the actual request count and require
  a separate support result for each run.

## Checkpoint

Fable and Codex agree to review the first two phases together before
starting live trials. This is a curated source test. It does not establish
open-web discovery or publisher impact. Next, predeclare and independently
review a paired order schedule on fixed data with plausible rivals and a
same-count distractor. Keep both scripted controls and unsuccessful starts
visible. Do not compare model performance from the acceptance fixtures.

## Verification on cf7a3be

The changed-mutation runner passed its clean-copy baseline (2,238
discovered tests) and all 131 affected mutations against `0122b67`,
including the 40 new ones. A fresh wheel passed the workspace, task,
MCP and validation checks. The six-command operator walkthrough passed
on both installed loopback fixtures. The full repository mutation sweep
remains a pre-merge gate. No live model benchmark or publisher change
was made.

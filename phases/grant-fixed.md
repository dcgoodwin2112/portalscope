# 0.14i · Minimal count schema and controlled page delivery

24 December 2026 · Critical · Base bb13cfd. Codex owns implementation
and verification. Claude Fable 5.2 reviews the plan, threats, changes,
fixes and aggregate results.

## Before observations

Reuse the local 0.14h questions, controls, portals and models. Never
alter a server or fixture. No public targets. Freeze client protocols
before each experiment. Verify fingerprints, question IDs, full native
row order, addresses, bounds, recipients and admission. Stop on drift,
retain all interruptions and never retry an outcome. No raw traces,
assisted recovery or additional operation. Same local Gemma 4 E2B and
GPT-OSS 20B at 32768 context, 4096 reply tokens, 12 turns, 8 tool
calls, 200 native requests, 1 s spacing, 2M tokens and 3600 s per block.

### Count experiment

Reuse the prior two-wave schedule with reversed arm order. Compare
the existing count descriptions with the same descriptions and a
query_rows schema without optional columns. Reject explicit columns
locally, including an empty array. Do not silently remove an argument.
Use four resources, both sites and models, three attempts per arm and
wave, 192 fresh attempts. Primary outcome is Gemma attempts with a
refused row call. Check raw call counts, empty lists, confirmed totals,
grades and cost separately. Look for at least five fewer affected Gemma
attempts out of 48 with reductions on both portals and in both waves,
no more than two net correct lost for either model and no increase
in tool-limit stops. Report same-copy variation and first vs second.

### Fixed pages

Use the BA/BZ grant exchange with the unique min and max at 95 and
105. Give models exactly the ordered numeric column in pages of
100, 100 and 2 through a local, versioned, tool-free workspace mode.
Send cumulative prefixes as independent requests without prior replies,
feedback or an answer key. Record whether each response answers the
visible prefix correctly and whether the last answer is correct.
Use the normal grader for the complete table. Check identical input
values across sites and arms, not internal memory. Compare neutral
and running-value instructions. Reverse order across copy and model/site.
Three attempts, two copies, two questions, two arms, both models and
sites, 96 trials with up to 288 checkpoint replies. Test first-to-final
preservation at row 95 and updating to the new extreme at 105. Also
check second-to-final preservation for both positions. Count interrupted
trials as scheduled misses and report incomplete sequences separately.
Require at least three additional correct early finals of 24, higher
retention among paired correct starts and no late decline for a positive
signal. Report sparse or conflicting evidence as inconclusive.

Match by site, model, question, copy, method, attempt and wave where
applicable. Show scheduled, paired graded, gain/loss and unknowns. Exclude
foreign reads from clean pairs. These are repeated synthetic tasks.

## Implementation and checks

The count study used the original 12-turn, eight-call caps. The
fixed-page path reserves at most three independent replies and has
zero tools. Its preflight checks size, redaction and numeric data
during admission. Dry-runs describe disclosure without portal reads.
It uses the same complete table as the grader with no extra network
path. Private journey data contain cumulative sizes, input digests
and grades. Portable reports omit the values, digests and replies.
The script exercises all checkpoints and supplies no answer.

Claude Fable 5.2 reviewed the protocol, threats, integrated changes,
fixes, installed operator examples and anonymized results in fresh
sessions. Its design feedback kept count descriptions identical,
separated all refused calls from empty-list refusals and prompted
unique-extreme checks. Its review prompted independent continuation
after a truncated checkpoint, digest comparison across portals,
explicit completion disclosure and clearer commands. The fix audit
found no blocking issue. Existing solver validation excludes
non-dictionary tool inputs. Both extrema graders use exact numeric
keys. The data-character check reserves space conservatively for the
sequence. Reported token costs come from actual replies.

All 64 count and 16 fixed-page batches finished. The launchers
checked approved targets, model and settings, native order, keys and
admission. The two waves reversed count treatment order. The original
and duplicate resources had identical row order. The two extrema copies
exchanged rows 95 and 105. Each prefix was checked against independent
expected digests on both portals. All 288 checkpoint replies were
recorded including 30 truncated replies. There were no replacement
attempts. [Results and limitations](../docs/grant-fixed.md).

Fable independently found a positive Gemma refusal result and
inconclusive preservation, with GPT-OSS at the count loss boundary.
It favored a longer-output replication. We retain that diagnostic
but prioritize verifiable calculations given the GPT-OSS losses
without truncation. No automatic model-specific behavior.

- 2,668 tests passed. All 576 affected reversals were caught after
  isolating per-value masking from page masking. The full reversal
  sweep is still a pre-merge step.
- Installed wheel smoke tests passed on DKAN and CKAN. Reopened
  all 80 runs and verified saved HTML and Markdown reports. Checked
  the paired settings and admissions across 40 treatment pairs and
  exercised model comparisons. The generic reader withheld CKAN
  stdio comparisons as documented in the results.
- Chrome at 1,360 and 390 pixels with reduced motion and keyboard
  controls passed for both variants, both portals, results and report
  dialogs. The local summary and linked report archive passed at
  both widths. Private launch records and reports remain outside Git.
